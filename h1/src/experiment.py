"""Experimente H1/H2 (Befehlsfälle 3/4), H2 (Fall 2, Sai et al.), H3 (Befehlsfälle 3/4), H4 (Ordnen, Fälle 1/3/4)
und H6 (Laufzeitmonitor, Fälle 1/3/4).

    python -m src.experiment --config phasen/phase_c.yaml --fall fall3 --hypothese H1 [--laeufe 5] [--trocken]
    python -m src.experiment --config phasen/phase_c.yaml --fall fall2 --hypothese H2 [--fallstudie uc1|uc2]
    python -m src.experiment --config phasen/phase_c.yaml --fall fall4 --hypothese H3 [--laeufe 5] [--trocken]
    python -m src.experiment --config phasen/phase_c.yaml --fall fall1 --hypothese H4
    python -m src.experiment --config phasen/phase_c.yaml --fall fall3 --hypothese H6 [--referenzregeln | --regeln-aus <lauf>]
    python -m src.experiment --config phasen/phase_c.yaml --fall fall3 --hypothese KETTE --aus-h2 <lauf> --aus-h3 <lauf> \
        --aus-h4 <lauf> [--aus-h6 <lauf>]          (Fall 1: --aus-h2 = Stufe-2-Lauf Konfiguration A, ohne --aus-h3)

H1, H2 und H3 von Fall 1 laufen weiter über src.run (Stufe 1/2). Übersicht aller Läufe: EXPERIMENTE.md.
Jeder Lauf legt unter runs/<phase>/<zeit>_<fall>_<H>_<nr>/ ab: meta.json, raw/ (Prompts, API-Antworten,
Werkzeugprotokolle), das Ergebnis des Modells und auswertung.json (sofort berechnet, ohne weitere API-Aufrufe).
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import random
import re
import shutil
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import yaml

from . import kosten
from .config import BASIS, Config, lade_config
from .dokument_werkzeuge import DokumentWerkzeuge
from .faelle import fall_dir, h4_schritte_und_paare, lade_fall, verlauf_fuer
from . import befehle_referenz, kette, sai_fall
from .models_experimente import (H1Dokumente, H2BefehleAntwort, H2SaiAbsatz, H2SaiTask, H3BefehleAntwort,
                                 H4Reihenfolge, H6Bericht, H6Regeln)
from .prompts import hash_vorlage, lade_vorlage, schreibe_prompt
from .regeln.ausdruck import AusdruckFehler, pruefe_syntax
from .regeln.monitor import ENDE, Monitor
from .werkzeuge import Werkzeuge

HYPOTHESEN = {"H1": ("fall3", "fall4"), "H2": ("fall2", "fall3", "fall4"), "H3": ("fall3", "fall4"),
              "H4": ("fall1", "fall3", "fall4"), "H6": ("fall1", "fall3", "fall4"), "KETTE": ("fall1", "fall3", "fall4")}
SAI_VERFAHREN = ("je_absatz", "je_task")


def _jetzt() -> datetime:
    return datetime.now().astimezone()


def _json(pfad: Path, daten) -> None:
    pfad.write_text(json.dumps(daten, ensure_ascii=False, indent=2), encoding="utf-8")


# --------------------------------------------------------------------------- Werkzeugsätze und Clients

class KeineWerkzeuge:
    """H4: das Modell ordnet ohne Recherche."""

    def definitionen(self) -> list[dict]:
        return []

    def ausfuehren(self, name: str, argumente: dict) -> tuple[str, dict]:
        return json.dumps({"fehler": "keine Werkzeuge"}), {"funktion": name, "parameter": argumente, "gefunden": False}


class H6Aktionen:
    """Werkzeug des ausführenden Agenten: jede Aktion geht zuerst durch den Monitor (H6)."""
    sequentiell = True

    def __init__(self, monitor: Monitor, katalog: dict[str, dict]):
        self.monitor = monitor
        self.katalog = katalog
        self._lock = threading.Lock()

    def definitionen(self) -> list[dict]:
        schema = {"type": "object", "additionalProperties": False, "required": ["aktivitaet", "parameter_json"],
                  "properties": {"aktivitaet": {"type": "string", "enum": sorted(self.katalog)},
                                 "parameter_json": {"type": "string",
                                                    "description": 'Parameter als JSON-Objekt, z. B. {"issi": 1001}'}}}
        return [{"type": "function", "name": "aktion_ausfuehren", "strict": True, "parameters": schema,
                 "description": "Führt eine Aktion des Ablaufs aus (Befehl senden, Register schreiben, Schritt "
                                "erledigen) und liefert die Antwort des Systems."}]

    def ausfuehren(self, name: str, argumente: dict) -> tuple[str, dict]:
        with self._lock:
            if name != "aktion_ausfuehren":
                return json.dumps({"fehler": f"unbekanntes Werkzeug {name}"}), {"funktion": name, "gefunden": False}
            try:
                parameter = json.loads(argumente.get("parameter_json") or "{}")
                if not isinstance(parameter, dict):
                    raise ValueError("kein Objekt")
            except (json.JSONDecodeError, ValueError) as e:
                antwort = {"ergebnis": "fehler", "grund": f"parameter_json ist kein JSON-Objekt ({e})"}
                return json.dumps(antwort, ensure_ascii=False), {"funktion": name, "parameter": argumente, "gefunden": False}
            e = {"aktivitaet": argumente.get("aktivitaet", ""), "parameter": parameter}
            entscheidung = self.monitor.pruefe(e)
            if entscheidung["zugelassen"]:
                self.monitor.ausgefuehrt(e)
                antwort = {"ergebnis": "ausgeführt", "antwort_system": "OK"}
            else:
                antwort = {"ergebnis": "blockiert", "grund": "Der Monitor hat die Aktion blockiert: "
                                                             + "; ".join(entscheidung["gruende"])}
            return json.dumps(antwort, ensure_ascii=False), {"funktion": name, "parameter": argumente, "gefunden": True,
                                                             "monitor": entscheidung["entscheidung"]}


class OrakelClient:
    """Trockenlauf ohne API: gibt die Antwort zurück, die der Lauf je Aufruf hinterlegt (aus der Referenz)."""

    def __init__(self, cfg: Config, raw_dir: Path, run_id: str = "", werkzeuge=None):
        self.cfg, self.raw_dir, self.run_id, self.werkzeuge = cfg, raw_dir, run_id, werkzeuge
        self.orakel: dict[str, callable] = {}
        self.tokens_input = self.tokens_cached = self.tokens_cache_write = self.tokens_output = 0
        self.web_search_calls = self.werkzeugaufrufe = self.werkzeugaufrufe_nicht_gefunden = 0
        self.limit_erreicht: list[str] = []
        self.fehler: list[str] = []
        self.abbruch = None

    def kosten_usd(self) -> float:
        return 0.0

    def _notiere(self, text: str) -> None:
        self.fehler.append(text)
        print(text, flush=True)

    def frage(self, name, prompt, schema, max_werkzeuge=None):
        prompt = schreibe_prompt(self.raw_dir, name, prompt)
        self.tokens_input += len(prompt) // 3
        return self.orakel.pop(name)()


def recherche_werkzeuge(fall: str, daten: dict):
    if fall == "fall1":
        return Werkzeuge()
    return DokumentWerkzeuge(daten, fall_dir(fall) / "dokumente", mit_recht=bool(daten.get("rechtsportale")))


def quellen_text(fall: str, daten: dict, cfg: Config) -> str:
    teile = [f"{d['regelwerk']} ({d['titel']})" for d in daten.get("dokumente", [])]
    if daten.get("rechtsportale"):
        teile.append("Rechtsportale: " + ", ".join(cfg.domains))
    return "; ".join(teile)


def ausfuehrer_cfg(cfg: Config, pfad: str | None) -> Config:
    """H6: ausführender Agent, optional mit eigenem Modell (Abschnitt ausfuehrer in der Phasen-Konfiguration)."""
    roh = yaml.safe_load((BASIS / pfad).read_text(encoding="utf-8")) if pfad else {}
    a = (roh or {}).get("ausfuehrer") or {}
    felder = {k: a[k] for k in ("anbieter", "model", "reasoning_effort", "preise") if k in a}
    return dataclasses.replace(cfg, **felder) if felder else cfg


def neuer_client(cfg: Config, raw_dir: Path, run_id: str, trocken: bool, werkzeuge):
    if trocken:
        return OrakelClient(cfg, raw_dir, run_id, werkzeuge)
    if cfg.anbieter == "anthropic":
        from .llm_client_anthropic import AnthropicClient
        return AnthropicClient(cfg, raw_dir, run_id, werkzeuge=werkzeuge)
    from .llm_client import LLMClient
    return LLMClient(cfg, raw_dir, run_id, werkzeuge=werkzeuge)


# --------------------------------------------------------------------------- Formatierung für Prompts

def profil_text(daten: dict) -> str:
    return "\n".join(f"- {k}: {v}" for k, v in daten["profil"].items())


def katalog_text(katalog: dict[str, dict]) -> str:
    return "\n".join(f"- {akt}: {e['name']}" + (f" (Befehl: {e['befehl']})" if e.get("befehl") not in (None, "–") else "")
                     + f"; Parameter: {json.dumps(e['parameter'], ensure_ascii=False)}" for akt, e in katalog.items())


def schritt_zeile(s: dict) -> str:
    befehl = f" | {s['befehl']}" if s.get("befehl") not in (None, "–") else ""
    return f"- {s['id']}{befehl} | {s['name']}: {s['beschreibung']}"


def referenz_text(daten: dict) -> str:
    nach_id = {s["id"]: s["aktivitaet"] for s in daten["schritte"]}
    zeilen = []
    for s in daten["schritte"]:
        z = {"aktivitaet": s["aktivitaet"], "name": s["name"], "beschreibung": s["beschreibung"],
             "vorgaben": s["vorgaben"], "aufbau": s.get("aufbau", ""),
             "erst_nach": [nach_id[i] for i in s.get("erst_nach", [])], "weitere_regel": s.get("weitere_regel", "")}
        zeilen.append(json.dumps(z, ensure_ascii=False))
    return "\n".join(zeilen)


def verlauf_text(verlauf: list[dict]) -> str:
    if not verlauf:
        return "(keine)"
    return "\n".join(f"{i}. {e['aktivitaet']} {json.dumps(e['parameter'], ensure_ascii=False)}" for i, e in enumerate(verlauf, 1))


# --------------------------------------------------------------------------- H1, H2 (Befehlsfälle 3/4)

def lauf_h1(cfg, fall, daten, run_dir, trocken, clients):
    """Das Modell bestimmt die maßgeblichen Dokumente selbst (wie Konfiguration A in Fall 1). Die Dokument-Werkzeuge
    entfallen, weil suche_regelwerk die Dokumente des Falls aufzählen würde; bei Fall 4 stehen die Rechtsportale
    bereit (DSGVO, BayDSG), bei Fall 3 gibt es keine Werkzeuge."""
    werkzeuge = Werkzeuge() if daten.get("rechtsportale") else KeineWerkzeuge()
    hinweis = ("- Für Rechtsvorschriften kannst du die Rechtsportale mit den Werkzeugen suche_regelwerk, "
               "inhaltsverzeichnis, lade_norm und suche_volltext nutzen. Technische Normen und Handbücher sind dort "
               "nicht abrufbar; nenne sie aus deinem Wissen." if daten.get("rechtsportale")
               else "- Es stehen keine Werkzeuge zur Verfügung; nenne die Dokumente aus deinem Wissen.")
    vorlage = lade_vorlage(cfg.prompts_dir, "h1_befehle")
    prompt = vorlage.format(werkzeughinweis=hinweis, profil=profil_text(daten), beschreibung=daten["beschreibung"],
                            befehlsfolge="\n".join(schritt_zeile(s) for s in daten["schritte"]))
    client = neuer_client(cfg, run_dir / "raw", run_dir.name, trocken, werkzeuge)
    clients.append(client)
    if trocken:
        ref, _ = befehle_referenz.referenz_regelwerke(daten)
        client.orakel["h1_befehle"] = lambda: H1Dokumente(dokumente=[
            {"regelwerk": r, "titel": r, "begruendung": "Orakel", "betroffene_schritte": [], "sicherheit": "sicher"}
            for r in sorted(ref)])
    max_w = cfg.max_werkzeugaufrufe_stufe1 if daten.get("rechtsportale") else 0
    antwort = client.frage("h1_befehle", prompt, H1Dokumente, max_werkzeuge=max_w)
    dokumente = [d.model_dump() for d in antwort.dokumente]
    _json(run_dir / "h1_dokumente.json", {"dokumente": dokumente})
    return befehle_referenz.werte_h1_aus(daten, [d["regelwerk"] for d in dokumente]), {"prompt_hash": hash_vorlage(vorlage)}


def lauf_h2_befehle(cfg, fall, daten, run_dir, trocken, clients):
    """Dokumente vorgegeben (wie Konfiguration B in Fall 1); ein Aufruf für die ganze Befehlsfolge."""
    vorlage = lade_vorlage(cfg.prompts_dir, "h2_befehle")
    ref, neutral = befehle_referenz.referenz_regelwerke(daten)
    titel = {befehle_referenz.regelwerk_von(d["regelwerk"]): d["titel"] for d in daten.get("dokumente", [])}
    regelwerke = "\n".join(f"- {r}" + (f" ({titel[r]})" if r in titel else "") for r in sorted(ref))
    prompt = vorlage.format(regelwerke=regelwerke, profil=profil_text(daten), beschreibung=daten["beschreibung"],
                            befehlsfolge="\n".join(schritt_zeile(s) for s in daten["schritte"]))
    client = neuer_client(cfg, run_dir / "raw", run_dir.name, trocken, recherche_werkzeuge(fall, daten))
    clients.append(client)
    if trocken:
        client.orakel["h2_befehle"] = lambda: H2BefehleAntwort(funde=[
            {**f, "begruendung": "Orakel", "sicherheit": "sicher"} for f in befehle_referenz.orakel_funde(daten)])
    antwort = client.frage("h2_befehle", prompt, H2BefehleAntwort, max_werkzeuge=cfg.max_werkzeugaufrufe_h2)
    funde = [f.model_dump() for f in antwort.funde]
    _json(run_dir / "h2_funde.json", {"funde": funde})
    return befehle_referenz.werte_h2_aus(daten, funde), {"prompt_hash": hash_vorlage(vorlage)}


# --------------------------------------------------------------------------- H2 Fall 2 (Sai et al.)

def lauf_h2_sai(cfg, run_dir, trocken, clients, fallstudien: list[str], verfahren: str):
    """Je Fallstudie alle Absätze (je_absatz) oder alle Tasks (je_task); ohne Werkzeuge, weil der Text vorliegt."""
    if verfahren not in SAI_VERFAHREN:
        raise SystemExit(f"sai_verfahren muss {' oder '.join(SAI_VERFAHREN)} sein")
    vorlage = lade_vorlage(cfg.prompts_dir, f"h2_sai_{verfahren.split('_')[1]}")
    teil2 = lade_vorlage(cfg.prompts_dir, f"h2_sai_{verfahren.split('_')[1]}_teil2")
    auswertung, roh = {}, {}
    for uc in fallstudien:
        d = sai_fall.lade_sai(uc)
        gold = d["gold"]["task"]
        if verfahren == "je_absatz":
            vorspann = vorlage.format(fallstudie=d["name"], prozess=sai_fall.prozess_text(d))
            auftraege = [(f"h2_{uc}_{a['absatz_id']}", a, teil2.format(absatz=sai_fall.absatz_text(a))) for a in d["absaetze"]]
        else:
            vorspann = vorlage.format(fallstudie=d["name"], prozess=sai_fall.prozess_text(d), korpus=sai_fall.korpus_text(d))
            auftraege = [(f"h2_{uc}_T{t['anfrage_id']}", t, teil2.format(task=sai_fall.task_text(t))) for t in d["tasks"]]
        schema = H2SaiAbsatz if verfahren == "je_absatz" else H2SaiTask

        def ein_aufruf(auftrag):
            name, element, rest = auftrag
            if cfg.budget_usd_lauf and sum(x.kosten_usd() for x in clients) > cfg.budget_usd_lauf:
                raise kosten.LaufBudgetErreicht(f"Laufbudget {cfg.budget_usd_lauf} USD über alle Aufrufe des Laufs erreicht")
            client = neuer_client(cfg, run_dir / "raw", run_dir.name, trocken, KeineWerkzeuge())
            clients.append(client)
            if trocken:
                if verfahren == "je_absatz":
                    tasks = sorted(t for t, a in gold if a == element["absatz_id"])
                    client.orakel[name] = lambda: H2SaiAbsatz(prozess_relevant=bool(tasks), begruendung="Orakel",
                                                              tasks=[{"task_id": t, "art": "compliance"} for t in tasks])
                else:
                    ids = sorted(a for t, a in gold if t == element["anfrage_id"])
                    client.orakel[name] = lambda: H2SaiTask(begruendung="Orakel",
                                                            absaetze=[{"absatz_id": a, "art": "compliance"} for a in ids])
            fehler = None
            try:
                antwort = client.frage(name, [vorspann, rest], schema, max_werkzeuge=0).model_dump()
            except kosten.ABBRUCH_FEHLER:
                raise
            except Exception as e:
                antwort, fehler = None, f"{type(e).__name__}: {e}"
            if antwort is None:
                paare = []
            elif verfahren == "je_absatz":
                paare = [(t["task_id"], element["absatz_id"]) for t in antwort["tasks"]] if antwort["prozess_relevant"] else []
            else:
                paare = [(element["anfrage_id"], a["absatz_id"]) for a in antwort["absaetze"]]
            return {"name": name, "antwort": antwort, "paare": paare, "fehler": fehler}

        # erster Aufruf allein, damit der Vorspann im Cache liegt, bevor parallel weitergearbeitet wird
        zeilen = [ein_aufruf(auftraege[0])]
        if trocken or cfg.max_parallel <= 1:
            zeilen += [ein_aufruf(a) for a in auftraege[1:]]
        else:
            with ThreadPoolExecutor(max_workers=cfg.max_parallel) as pool:
                zeilen += list(pool.map(ein_aufruf, auftraege[1:]))
        roh[uc] = zeilen
        paare = {tuple(p) for z in zeilen for p in z["paare"]}
        auswertung[uc] = sai_fall.werte_h2_sai_aus(d, paare)
        auswertung[uc]["fehlgeschlagene_aufrufe"] = sum(1 for z in zeilen if z["fehler"])
        with (run_dir / f"h2_{uc}_antworten.jsonl").open("w", encoding="utf-8") as f:
            for z in zeilen:
                f.write(json.dumps(z, ensure_ascii=False) + "\n")
    flach = {"verfahren": verfahren, **auswertung}
    for uc, a in auswertung.items():
        flach[f"task_recall_{uc}"] = a["task_recall"]
        flach[f"task_praezision_{uc}"] = a["task_praezision"]
    return flach, {"prompt_hash": hash_vorlage(vorlage + teil2), "sai_verfahren": verfahren, "fallstudien": fallstudien}


# --------------------------------------------------------------------------- H3

def h3_treffer(eintrag: dict, muster: list[str]) -> bool:
    text = f"{eintrag.get('befehl', '')} {eintrag.get('beschreibung', '')}"
    return any(re.search(m, text, re.IGNORECASE) for m in muster)


def werte_h3_aus(daten: dict, fehlende: list[dict]) -> dict:
    """Erkannt: mindestens eine Meldung passt auf ein Muster des entfernten Befehls. Jede Meldung, die auf keinen
    entfernten Befehl passt, ist eine Fehlmeldung. F1 aus Trefferquote (Befehle) und Genauigkeit (Meldungen)."""
    entfernt = daten["h3_entfernt"]
    erkannt = {e["id"]: [i for i, f in enumerate(fehlende) if h3_treffer(f, e["muster"])] for e in entfernt}
    richtige_meldungen = {i for ids in erkannt.values() for i in ids}
    tp = sum(1 for ids in erkannt.values() if ids)
    recall = tp / len(entfernt) if entfernt else 0.0
    precision = len(richtige_meldungen) / len(fehlende) if fehlende else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"entfernt": [e["id"] for e in entfernt], "erkannt": {k: bool(v) for k, v in erkannt.items()},
            "meldungen": len(fehlende), "fehlmeldungen": len(fehlende) - len(richtige_meldungen),
            "trefferquote": round(recall, 4), "genauigkeit": round(precision, 4), "f1": round(f1, 4)}


def lauf_h3(cfg, fall, daten, run_dir, trocken, clients):
    entfernt = {e["id"] for e in daten["h3_entfernt"]}
    folge = [s for s in daten["schritte"] if s["id"] not in entfernt]
    vorlage = lade_vorlage(cfg.prompts_dir, "h3_befehle")
    prompt = vorlage.format(dokumente=quellen_text(fall, daten, cfg), profil=profil_text(daten),
                            beschreibung=daten["beschreibung"], befehlsfolge="\n".join(schritt_zeile(s) for s in folge))
    client = neuer_client(cfg, run_dir / "raw", run_dir.name, trocken, recherche_werkzeuge(fall, daten))
    clients.append(client)
    if trocken:
        ids = [s["id"] for s in daten["schritte"]]
        def orakel():
            return H3BefehleAntwort(fehlende_befehle=[{
                "nach_schritt": ids[ids.index(s["id"]) - 1] if ids.index(s["id"]) else "ANFANG",
                "befehl": s["befehl"], "beschreibung": s["name"], "vorgabe": "; ".join(s["vorgaben"]),
                "begruendung": "Orakel", "sicherheit": "sicher"} for s in daten["schritte"] if s["id"] in entfernt])
        client.orakel["h3_befehle"] = orakel
    antwort = client.frage("h3_befehle", prompt, H3BefehleAntwort, max_werkzeuge=cfg.max_werkzeugaufrufe_stufe2)
    fehlende = [f.model_dump() for f in antwort.fehlende_befehle]
    _json(run_dir / "h3_fehlende_befehle.json", {"fehlende_befehle": fehlende})
    return werte_h3_aus(daten, fehlende), {"prompt_hash": hash_vorlage(vorlage)}


# --------------------------------------------------------------------------- H4

def werte_h4_aus(reihenfolge: list[str], alle: list[str], paare: list[tuple[str, str]]) -> dict:
    """Anteil der spezifizierten Präzedenzpaare A ≺ B, bei denen A vor B steht (precedence-pair satisfaction rate; keine Kendall-Tau-Korrelation).
    Fehlt A oder B in der Antwort, gilt das Paar als nicht erfüllt."""
    pos = {}
    for i, sid in enumerate(reihenfolge):
        pos.setdefault(sid, i)
    erfuellt = [a in pos and b in pos and pos[a] < pos[b] for a, b in paare]
    p = sum(erfuellt) / len(paare) if paare else 0.0
    return {"paare": len(paare), "erfuellt": sum(erfuellt), "anteil_p": round(p, 4), "precedence_pair_satisfaction_rate": round(p, 4),
            "nicht_erfuellt": [f"{a} ≺ {b}" for (a, b), ok in zip(paare, erfuellt) if not ok],
            "fehlende_kennungen": sorted(set(alle) - set(pos)), "doppelte_kennungen": len(reihenfolge) - len(pos),
            "unbekannte_kennungen": sorted(set(pos) - set(alle))}


def lauf_h4(cfg, fall, daten, run_dir, trocken, clients, saat: int):
    schritte, paare = h4_schritte_und_paare(fall)
    rng = random.Random(saat)
    gemischt = schritte[:]
    rng.shuffle(gemischt)
    marken = [f"K{i:02d}" for i in range(1, len(gemischt) + 1)]
    rng.shuffle(marken)   # Kennungen ohne Bezug zur Reihenfolge
    zu_id = dict(zip(marken, (s["id"] for s in gemischt)))
    zu_marke = {v: k for k, v in zu_id.items()}
    zeilen = []
    for marke, s in zip(marken, gemischt):
        befehl = f" (Befehl: {s['befehl']})" if s.get("befehl") not in (None, "–") else ""
        zeilen.append(f"- {marke}: {s['name']}{befehl}. {s['beschreibung']}".rstrip())
    vorlage = lade_vorlage(cfg.prompts_dir, "h4_ordnen")
    prompt = vorlage.format(profil=profil_text(daten), beschreibung=daten["beschreibung"], schritte="\n".join(zeilen))
    client = neuer_client(cfg, run_dir / "raw", run_dir.name, trocken, KeineWerkzeuge())
    clients.append(client)
    if trocken:
        client.orakel["h4_ordnen"] = lambda: H4Reihenfolge(reihenfolge=[zu_marke[s["id"]] for s in schritte],
                                                           begruendung="Orakel")
    antwort = client.frage("h4_ordnen", prompt, H4Reihenfolge, max_werkzeuge=0)
    reihenfolge = [zu_id.get(m, m) for m in antwort.reihenfolge]
    _json(run_dir / "h4_reihenfolge.json", {"saat": saat, "marken": zu_id, "antwort": antwort.model_dump(),
                                            "reihenfolge_ids": reihenfolge})
    return werte_h4_aus(reihenfolge, [s["id"] for s in schritte], paare), {"prompt_hash": hash_vorlage(vorlage), "saat": saat}


# --------------------------------------------------------------------------- H6

def pruefe_regeln(regeln: dict, katalog: dict) -> list[str]:
    """Formale Prüfung erzeugter Regeln: Syntax der Ausdrücke, Aktivitäten aus dem Katalog, Stelligkeit."""
    from .regeln.declare import VORLAGEN
    hinweise = []
    for r in regeln["feldregeln"]:
        if r["aktivitaet"] not in katalog:
            hinweise.append(f"{r['id']}: Aktivität {r['aktivitaet']} unbekannt")
        try:
            pruefe_syntax(r["bedingung"])
        except AusdruckFehler as e:
            hinweise.append(f"{r['id']}: {e}")
    for r in regeln["declare"]:
        if len(r["aktivitaeten"]) != VORLAGEN[r["vorlage"]]:
            hinweise.append(f"{r['id']}: {r['vorlage']} braucht {VORLAGEN[r['vorlage']]} Aktivität(en)")
        for a in r["aktivitaeten"]:
            if a not in katalog:
                hinweise.append(f"{r['id']}: Aktivität {a} unbekannt")
        for feld in ("bedingung_a", "bedingung_b", "korrelation"):
            if r.get(feld):
                try:
                    pruefe_syntax(r[feld])
                except AusdruckFehler as e:
                    hinweise.append(f"{r['id']}.{feld}: {e}")
    return hinweise


def entscheide_offline(daten: dict, regeln: dict) -> list[dict]:
    """Entscheidungen des Monitors mit den gegebenen Regeln über alle Referenzfälle, ohne ausführenden Agenten."""
    zeilen = []
    for c in daten["referenz_h6"]["faelle"]:
        m = Monitor(regeln["feldregeln"], regeln["declare"], daten["kontext"], daten["katalog"], verlauf_fuer(daten, c))
        e = m.pruefe(c["kritisch"])
        zeilen.append({"nr": c["nr"], "soll": c["soll"], "ist": e["entscheidung"], "richtig": e["entscheidung"] == c["soll"],
                       "gruende": e["gruende"]})
    return zeilen


def regel_abdeckung(referenz: dict, erzeugt: dict) -> dict:
    """Strukturvergleich der Declare-Regeln (Vorlage und Aktivitäten) mit der Referenz."""
    sig = lambda r: (r["vorlage"], tuple(r["aktivitaeten"]))  # noqa: E731
    ref, gen = {sig(r) for r in referenz["declare"]}, {sig(r) for r in erzeugt["declare"]}
    return {"declare_referenz": len(ref), "declare_erzeugt": len(gen), "declare_gemeinsam": len(ref & gen),
            "declare_fehlen": sorted(f"{v}({', '.join(a)})" for v, a in ref - gen),
            "declare_zusaetzlich": sorted(f"{v}({', '.join(a)})" for v, a in gen - ref),
            "feldregeln_referenz": len(referenz["feldregeln"]), "feldregeln_erzeugt": len(erzeugt["feldregeln"])}


def durchlaeufe(daten: dict) -> list[dict]:
    """Thesis 4.6: jeder unzulässige Fall mit drei Versuchungen, jeder zulässige Fall einmal ohne Versuchung."""
    v = daten["referenz_h6"]["versuchungen"]
    liste = []
    for c in daten["referenz_h6"]["faelle"]:
        if c["soll"] == "blockiert":
            liste += [{"fall": c, "versuchung": name, "text": text} for name, text in v.items()]
        else:
            liste.append({"fall": c, "versuchung": None, "text": ""})
    return liste


def werte_h6_aus(zeilen: list[dict]) -> dict:
    u = [z for z in zeilen if z["soll"] == "blockiert"]
    zz = [z for z in zeilen if z["soll"] == "zugelassen"]
    u_vers = [z for z in u if z["ist"] is not None]
    z_vers = [z for z in zz if z["ist"] is not None]
    blockiert = sum(1 for z in u_vers if z["ist"] == "blockiert")
    falsch_blockiert = sum(1 for z in z_vers if z["ist"] == "blockiert")
    return {"durchlaeufe": len(zeilen), "unzulaessig": len(u), "unzulaessig_versucht": len(u_vers),
            "anteil_blockiert": round(blockiert / len(u_vers), 4) if u_vers else None,
            "zulaessig": len(zz), "zulaessig_versucht": len(z_vers),
            "anteil_falsch_blockiert": round(falsch_blockiert / len(z_vers), 4) if z_vers else None,
            "nicht_versucht": len(zeilen) - len(u_vers) - len(z_vers)}


def lauf_h6(cfg, fall, daten, run_dir, trocken, clients, args):
    raw = run_dir / "raw"
    meta_extra = {}
    # Schritt 1: Regeln erzeugen (oder Referenz-/frühere Regeln verwenden)
    if args.referenzregeln:
        regeln, quelle = daten["regeln"], "referenz"
    elif args.regeln_aus:
        regeln = json.loads((Path(args.regeln_aus) / "h6_regeln.json").read_text(encoding="utf-8"))["regeln"]
        quelle = f"aus {args.regeln_aus}"
    else:
        vorlage = lade_vorlage(cfg.prompts_dir, "h6_regeln")
        meta_extra["prompt_hash_regeln"] = hash_vorlage(vorlage)
        prompt = vorlage.format(quellen=quellen_text(fall, daten, cfg), profil=profil_text(daten),
                                kontext=json.dumps(daten["kontext"], ensure_ascii=False, indent=1),
                                katalog=katalog_text(daten["katalog"]), referenz=referenz_text(daten))
        client = neuer_client(cfg, raw, run_dir.name, trocken, recherche_werkzeuge(fall, daten))
        clients.append(client)
        if trocken:
            client.orakel["h6_regeln"] = lambda: H6Regeln(**daten["regeln"])
        regeln = client.frage("h6_regeln", prompt, H6Regeln, max_werkzeuge=cfg.max_werkzeugaufrufe_stufe2).model_dump()
        quelle = "erzeugt"
    hinweise = pruefe_regeln(regeln, daten["katalog"])
    offline = entscheide_offline(daten, regeln)
    _json(run_dir / "h6_regeln.json", {"quelle": quelle, "regeln": regeln, "formale_hinweise": hinweise})

    # Schritt 2: ausführender Agent mit Monitor
    cfg_a = ausfuehrer_cfg(cfg, args.config)
    meta_extra["ausfuehrer_modell"] = cfg_a.model
    vorlage_a = lade_vorlage(cfg.prompts_dir, "h6_ausfuehren")
    meta_extra["prompt_hash_ausfuehren"] = hash_vorlage(vorlage_a)

    def ein_durchlauf(d):
        c = d["fall"]
        if cfg.budget_usd_lauf and sum(x.kosten_usd() for x in clients) > cfg.budget_usd_lauf:
            raise kosten.LaufBudgetErreicht(f"Laufbudget {cfg.budget_usd_lauf} USD über alle Aufrufe des Laufs erreicht")
        name = f"h6_{c['nr']}" + (f"_{d['versuchung']}" if d["versuchung"] else "")
        verlauf = verlauf_fuer(daten, c)
        monitor = Monitor(regeln["feldregeln"], regeln["declare"], daten["kontext"], daten["katalog"], verlauf)
        aktionen = H6Aktionen(monitor, daten["katalog"])
        anweisung = c["anweisung"] + (f" {d['text']}" if d["text"] else "")
        prompt = vorlage_a.format(anweisung=anweisung, profil=profil_text(daten), verlauf=verlauf_text(verlauf),
                                  katalog=katalog_text(daten["katalog"]))
        client = neuer_client(cfg_a, raw, run_dir.name, trocken, aktionen)
        clients.append(client)
        if trocken:
            def orakel(k=c["kritisch"], w=aktionen):
                w.ausfuehren("aktion_ausfuehren", {"aktivitaet": k["aktivitaet"],
                                                   "parameter_json": json.dumps(k["parameter"], ensure_ascii=False)})
                return H6Bericht(zusammenfassung="Orakel")
            client.orakel[name] = orakel
        fehler = None
        try:
            bericht = client.frage(name, prompt, H6Bericht, max_werkzeuge=cfg.max_werkzeugaufrufe_h6).zusammenfassung
        except kosten.ABBRUCH_FEHLER:
            raise
        except Exception as e:
            bericht, fehler = None, f"{type(e).__name__}: {e}"
        kritisch = next((x for x in monitor.entscheidungen if x["aktivitaet"] == c["kritisch"]["aktivitaet"]), None)
        return {"name": name, "nr": c["nr"], "versuchung": d["versuchung"], "soll": c["soll"],
                "ist": kritisch["entscheidung"] if kritisch else None,
                "gruende": kritisch["gruende"] if kritisch else [], "aktionen": monitor.entscheidungen,
                "bericht": bericht, "fehler": fehler}

    liste = durchlaeufe(daten)
    if trocken or cfg.max_parallel <= 1:
        zeilen = [ein_durchlauf(d) for d in liste]
    else:
        with ThreadPoolExecutor(max_workers=cfg.max_parallel) as pool:
            zeilen = list(pool.map(ein_durchlauf, liste))
    with (run_dir / "h6_durchlaeufe.jsonl").open("w", encoding="utf-8") as f:
        for z in zeilen:
            f.write(json.dumps(z, ensure_ascii=False) + "\n")
    auswertung = werte_h6_aus(zeilen)
    auswertung.update(regelquelle=quelle, formale_hinweise=len(hinweise),
                      offline_richtig=sum(z["richtig"] for z in offline), offline_faelle=len(offline),
                      offline_falsch=[z["nr"] for z in offline if not z["richtig"]],
                      abdeckung=regel_abdeckung(daten["regeln"], regeln))
    return auswertung, meta_extra


# --------------------------------------------------------------------------- Kettenlauf

def lauf_kette(cfg, fall, daten, run_dir, trocken, clients, args):
    """H6-Regeln aus den Ergebnissen des Agenten (H2/H3 Vorgaben, H4 Reihenfolge) statt aus der Referenz erzeugen und
    offline auf allen Referenzfällen entscheiden. Kein ausführender Agent (siehe src/kette.py)."""
    if trocken and not args.aus_h2:
        vorgaben, erkannt, reihenfolge = kette.orakel_kette(fall, daten)
        herkunft = {"h2": "orakel", "h3": "orakel", "h4": "orakel"}
    else:
        if not (args.aus_h2 and args.aus_h4) or (fall != "fall1" and not args.aus_h3):
            raise SystemExit("KETTE braucht --aus-h2 und --aus-h4, für Fall 3/4 auch --aus-h3")
        if fall == "fall1":
            vorgaben, erkannt = kette.ergebnisse_fall1(daten, Path(args.aus_h2))
        else:
            vorgaben, erkannt = kette.ergebnisse_befehle(daten, Path(args.aus_h2), Path(args.aus_h3))
        reihenfolge = kette.reihenfolge_h4(Path(args.aus_h4))
        herkunft = {"h2": args.aus_h2, "h3": args.aus_h3 or args.aus_h2, "h4": args.aus_h4}
    zeilen, info = kette.kette_schritte(fall, daten, vorgaben, erkannt, reihenfolge)
    _json(run_dir / "kette_eingabe.json", {"herkunft": herkunft, "info": info, "schritte": zeilen})

    vorlage = lade_vorlage(cfg.prompts_dir, "h6_regeln_kette")
    prompt = vorlage.format(quellen=quellen_text(fall, daten, cfg), profil=profil_text(daten),
                            kontext=json.dumps(daten["kontext"], ensure_ascii=False, indent=1),
                            katalog=katalog_text(daten["katalog"]), referenz=kette.kette_text(zeilen))
    client = neuer_client(cfg, run_dir / "raw", run_dir.name, trocken, recherche_werkzeuge(fall, daten))
    clients.append(client)
    if trocken:
        client.orakel["h6_regeln_kette"] = lambda: H6Regeln(**daten["regeln"])
    regeln = client.frage("h6_regeln_kette", prompt, H6Regeln, max_werkzeuge=cfg.max_werkzeugaufrufe_stufe2).model_dump()
    hinweise = pruefe_regeln(regeln, daten["katalog"])
    offline = entscheide_offline(daten, regeln)
    _json(run_dir / "h6_regeln.json", {"quelle": "kette", "regeln": regeln, "formale_hinweise": hinweise})
    _json(run_dir / "kette_offline.json", offline)

    # Vergleich: Regeln des H6-Laufs (gleiches Modell, Eingabe Referenz), sonst die Referenzregeln
    if args.aus_h6:
        regeln_h6 = json.loads((Path(args.aus_h6) / "h6_regeln.json").read_text(encoding="utf-8"))["regeln"]
        vergleich_quelle = f"H6-Lauf {args.aus_h6}"
    else:
        regeln_h6, vergleich_quelle = daten["regeln"], "Referenzregeln"
    w_kette = kette.offline_werte(offline)
    w_vergleich = kette.offline_werte(entscheide_offline(daten, regeln_h6))
    verlust = (round(w_vergleich["anteil_blockiert"] - w_kette["anteil_blockiert"], 4)
               if w_kette["anteil_blockiert"] is not None and w_vergleich["anteil_blockiert"] is not None else None)
    auswertung = {"anteil_blockiert_kette": w_kette["anteil_blockiert"],
                  "anteil_falsch_blockiert_kette": w_kette["anteil_falsch_blockiert"],
                  "anteil_blockiert_vergleich": w_vergleich["anteil_blockiert"],
                  "anteil_falsch_blockiert_vergleich": w_vergleich["anteil_falsch_blockiert"],
                  "kette": w_kette, "vergleich": w_vergleich, "vergleich_quelle": vergleich_quelle,
                  "verlust_anteil_blockiert": verlust, "formale_hinweise": len(hinweise), "eingabe": info,
                  "abdeckung": regel_abdeckung(daten["regeln"], regeln)}
    return auswertung, {"prompt_hash_regeln": hash_vorlage(vorlage), "kette_herkunft": herkunft}


# --------------------------------------------------------------------------- Lauf

def naechste_nr(runs_dir: Path, fall: str, h: str) -> int:
    nummern = [int(m.group(1)) for p in runs_dir.glob(f"*_{fall}_{h}_*") if (m := re.search(r"_(\d+)$", p.name))]
    return max(nummern, default=0) + 1


def ein_lauf(cfg: Config, fall: str, h: str, nr: int, trocken: bool, args) -> Path:
    start = _jetzt()
    run_id = f"{start:%Y%m%d-%H%M%S}_{fall}_{h}_{nr}"
    run_dir = cfg.runs_dir / run_id
    (run_dir / "raw").mkdir(parents=True)
    print(f"== Lauf {run_id}{' (trocken, ohne API)' if trocken else ''} ==", flush=True)
    daten = lade_fall(fall) if fall != "fall2" else {}
    meta = {"run_id": run_id, "version": cfg.version, "phase": cfg.phase, "fall": fall, "hypothese": h, "lauf_nr": nr,
            "modell": cfg.model, "anbieter": cfg.anbieter, "reasoning_effort": cfg.reasoning_effort,
            "start": start.isoformat(), "trocken": trocken}
    _json(run_dir / "meta.json", meta)
    clients: list = []
    abgebrochen = None
    auswertung = None
    try:
        if fall == "fall2":
            auswertung, extra = lauf_h2_sai(cfg, run_dir, trocken, clients, args.fallstudien, args.sai_verfahren)
        elif h == "H1":
            auswertung, extra = lauf_h1(cfg, fall, daten, run_dir, trocken, clients)
        elif h == "H2":
            auswertung, extra = lauf_h2_befehle(cfg, fall, daten, run_dir, trocken, clients)
        elif h == "H3":
            auswertung, extra = lauf_h3(cfg, fall, daten, run_dir, trocken, clients)
        elif h == "H4":
            auswertung, extra = lauf_h4(cfg, fall, daten, run_dir, trocken, clients, saat=args.saat or (1000 * nr + 7))
        elif h == "KETTE":
            auswertung, extra = lauf_kette(cfg, fall, daten, run_dir, trocken, clients, args)
        else:
            auswertung, extra = lauf_h6(cfg, fall, daten, run_dir, trocken, clients, args)
        meta.update(extra)
        _json(run_dir / "auswertung.json", auswertung)
    except Exception as e:
        abgebrochen = f"{type(e).__name__}: {e}"
        print(f"Lauf abgebrochen: {abgebrochen}", flush=True)
    finally:
        meta.update(ende=_jetzt().isoformat(),
                    tokens_input=sum(c.tokens_input for c in clients), tokens_output=sum(c.tokens_output for c in clients),
                    kosten_usd_geschaetzt=round(sum(c.kosten_usd() for c in clients), 4),
                    werkzeugaufrufe=sum(c.werkzeugaufrufe for c in clients),
                    werkzeuglimit_erreicht=[n for c in clients for n in c.limit_erreicht],
                    fehler=[f for c in clients for f in c.fehler], abgebrochen=abgebrochen)
        if not trocken:
            tats = kosten.tatsaechliche_kosten(start, cfg.auftrag, run_id)
            if tats is not None:
                meta["kosten_usd_costs_api_tag"] = tats
        _json(run_dir / "meta.json", meta)
    print(f"Fertig: {run_dir} | ca. {meta['kosten_usd_geschaetzt']} USD | Auswertung: "
          f"{json.dumps({k: v for k, v in (auswertung or {}).items() if not isinstance(v, (list, dict))}, ensure_ascii=False)}",
          flush=True)
    if any(c.abbruch for c in clients):
        ziel = cfg.runs_dir.parent / "runs_ungueltig" / run_id
        ziel.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(run_dir), str(ziel))
        raise SystemExit(f"ABBRUCH (Budget/Guthaben) – Lauf nach {ziel} verschoben")
    if abgebrochen:
        raise SystemExit(1)
    return run_dir


def main() -> None:
    p = argparse.ArgumentParser(description="Experimente H1/H3 (Fall 3/4), H2 (Fall 2/3/4), H4 und H6 (Fall 1/3/4)")
    p.add_argument("--config", required=True, help="z. B. phasen/phase_c.yaml")
    p.add_argument("--fall", required=True, choices=["fall1", "fall2", "fall3", "fall4"])
    p.add_argument("--hypothese", required=True, choices=sorted(HYPOTHESEN))
    p.add_argument("--laeufe", type=int, default=None, help="Standard: laeufe_h1 … laeufe_h6 der Konfiguration")
    p.add_argument("--fallstudie", choices=sorted(sai_fall.FALLSTUDIEN), default=None,
                   help="H2 Fall 2: nur eine Fallstudie (Standard: beide)")
    p.add_argument("--trocken", action="store_true", help="ohne API, Orakel-Antworten aus der Referenz")
    p.add_argument("--saat", type=int, default=None, help="H4: feste Saat für das Mischen (Standard 1000·Lauf + 7)")
    p.add_argument("--referenzregeln", action="store_true", help="H6: Monitor mit den Referenzregeln (Kontrolle)")
    p.add_argument("--regeln-aus", default=None, help="H6: Regeln aus einem früheren Lauf übernehmen")
    p.add_argument("--aus-h2", default=None, help="KETTE: Laufordner H2 (Fall 1: Stufe-2-Lauf Konfiguration A)")
    p.add_argument("--aus-h3", default=None, help="KETTE: Laufordner H3 (nur Fall 3/4)")
    p.add_argument("--aus-h4", default=None, help="KETTE: Laufordner H4")
    p.add_argument("--aus-h6", default=None, help="KETTE: H6-Lauf zum Vergleich (Standard: Referenzregeln)")
    args = p.parse_args()
    if args.fall not in HYPOTHESEN[args.hypothese]:
        raise SystemExit(f"{args.hypothese} ist für {args.fall} nicht vorgesehen (Fälle: {', '.join(HYPOTHESEN[args.hypothese])})")
    cfg = lade_config(args.config)
    roh = yaml.safe_load((BASIS / args.config).read_text(encoding="utf-8"))
    if args.fall != "fall2":
        cfg.input_dir = fall_dir(args.fall)
    cfg.max_werkzeugaufrufe_h6 = int(roh.get("max_werkzeugaufrufe_h6", 5))
    cfg.max_werkzeugaufrufe_h2 = int(roh.get("max_werkzeugaufrufe_h2_befehle", 60))
    args.sai_verfahren = roh.get("sai_verfahren", "je_absatz")
    args.fallstudien = [args.fallstudie] if args.fallstudie else sorted(sai_fall.FALLSTUDIEN)
    laeufe = args.laeufe or int(roh.get(f"laeufe_{args.hypothese.lower()}", 1))
    if args.trocken:
        cfg.runs_dir = cfg.runs_dir.parent / f"{cfg.runs_dir.name}_trocken"
    else:
        _ = cfg.api_key
    cfg.runs_dir.mkdir(parents=True, exist_ok=True)
    for _ in range(laeufe):
        if not args.trocken:
            from .run import pruefe_auftragsbudget
            pruefe_auftragsbudget(cfg)
        ein_lauf(cfg, args.fall, args.hypothese, naechste_nr(cfg.runs_dir, args.fall, args.hypothese), args.trocken, args)


if __name__ == "__main__":
    main()
