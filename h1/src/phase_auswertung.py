"""Auswertung H1–H4 für eine Phase (A: Testdurchlauf, B: finale Läufe) nach den Definitionen in Thesis-Kapitel 4.

    python -m src.phase_auswertung --config phasen/phase_a.yaml
    python -m src.phase_auswertung --config phasen/phase_a.yaml --trocken          # Orakel-Läufe, Erwartung 1,0
    python -m src.phase_auswertung --config phasen/phase_a.yaml --ohne-existenz    # ohne Abruf der Normtexte

Ausgabe in results/<phase>/ (bzw. results/<phase>_trocken/):
- kennzahlen.csv        eine Zeile je Lauf
- funde_bewertet.csv    jeder Fund aus Stufe 2 mit Bewertung (H2/H3), manuell_pruefen = zusätzlicher Fund
- h3_meldungen.csv      fehlende Schritte, je Lauf dedupliziert nach (Regelwerk, Vorschrift)
- uebersehen.csv        Referenzzeilen, die ein Lauf nicht getroffen hat
- h4_paare.csv          Reihenfolge-Paare je H4-Lauf
- zusammenfassung.md    Mittelwert und Spannweite je Konfiguration, Vergleich mit den Schwellen

Regeln (siehe DECISIONS.md, Phase A):
- Vorschrift = Artikel/Paragraf; der Absatz wird zusätzlich ausgewiesen (Trefferquote "mit Absatz").
- H2 auf drei Ebenen wie Sai et al.: Task, Teilprozess, Prozess. Zeilen "GESAMT" zählen auf jeder Ebene bei jedem Task.
- H3: Meldungen je Lauf dedupliziert; Absatz nur geprüft, wenn Meldung und Referenzzeile einen nennen. Meldungen, die nur
  neutrale Zeilen treffen, zählen weder als richtig noch als Fehlmeldung. Kontrollschritt und Falle zählen als
  Fehlmeldung und werden gesondert gezählt.
- H4: Paar erfüllt, wenn alle Tasks zu A vor dem ersten Task zu B stehen (strenger Wert: fehlender Schritt = nicht
  erfüllt; bedingter Wert: nur Paare, deren Schritte beide vorkommen). Zuordnung von Hand in h4_zuordnung.csv.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pandas as pd

from .config import Config, lade_config
from .evaluate import _abs_passt, _abs_passt_luecke, _art_passt, lade_lauf, lade_soll, pruefe_fund
from .normierung import fundstelle_text, norm_regelwerk, zerlege_fund

SCHWELLEN = {  # Thesis 4.x, abgesegnet am 23.11.2026 (Fall 1)
    "h1_trefferquote": ("H1", 0.84, "Etezadi et al."),
    "h2_trefferquote_task": ("H2", 0.69, "Sai et al. (GPT-4, Task-Ebene)"),
    "h3_f1": ("H3", 0.38, "Grohs et al."),
    "h4_streng": ("H4", 0.93, "Kourani et al."),
}


def tp_von(task_id: str) -> str:
    m = re.match(r"T(\d+)\.", task_id or "")
    return f"TP{m.group(1)}" if m else "GESAMT"


def _tps(tasks: list[str]) -> set[str]:
    return {tp_von(t) for t in tasks}


def _passende_zeilen(soll: pd.DataFrame, typ: str, rw: str, art) -> list:
    return [z for _, z in soll[(soll["typ"] == typ) & (soll["rw"] == rw)].iterrows() if _art_passt(z, art)]


# --------------------------------------------------------------------------- H1

def h1(lauf: dict, soll: pd.DataFrame) -> dict:
    if lauf["stufe1"] is None:
        return {}
    ref = set(soll[soll["typ"].isin(["zuordnung", "luecke"])]["rw"])
    nur_neutral = set(soll[soll["typ"].isin(["neutral", "falle"])]["rw"]) - ref
    genannt = {norm_regelwerk(e["regelwerk"], e.get("vollstaendiger_titel", "")) for e in lauf["stufe1"]}
    bewertbar = genannt - nur_neutral
    return {"h1_trefferquote": len(genannt & ref) / len(ref),
            "h1_genauigkeit": len(genannt & ref) / len(bewertbar) if bewertbar else None,
            "h1_gefunden": ", ".join(sorted(genannt & ref)), "h1_uebersehen": ", ".join(sorted(ref - genannt)),
            "h1_zusaetzlich": ", ".join(sorted(bewertbar - ref)), "h1_neutral": ", ".join(sorted(genannt & nur_neutral))}


# --------------------------------------------------------------------------- H2

def bewerte_zuordnung(fund: dict, soll: pd.DataFrame) -> dict:
    """Ein Fund mit typ = zuordnung: getroffene Referenzzeilen je Ebene."""
    task, tp = fund["task_id"], tp_von(fund["task_id"])
    ebenen = {"task": set(), "task_abs": set(), "tp": set(), "prozess": set()}
    neutral = falle = falscher_task = False
    for rw, art, absaetze in zerlege_fund(fund["regelwerk"], fund["fundstelle"]):
        if art is None:
            continue
        for z in _passende_zeilen(soll, "zuordnung", rw, art):
            gesamt = "GESAMT" in z["tasks"]
            ebenen["prozess"].add(z["soll_id"])
            if gesamt or tp in _tps(z["tasks"]):
                ebenen["tp"].add(z["soll_id"])
            if gesamt or task in z["tasks"]:
                ebenen["task"].add(z["soll_id"])
                if _abs_passt(z, absaetze):
                    ebenen["task_abs"].add(z["soll_id"])
            else:
                falscher_task = True
        neutral |= any(_abs_passt(z, absaetze) for z in _passende_zeilen(soll, "neutral", rw, art))
        falle |= bool(_passende_zeilen(soll, "falle", rw, art))
    if ebenen["task"]:
        bewertung = "treffer" if ebenen["task_abs"] else "treffer_falscher_absatz"
    elif falle:
        bewertung = "falle"
    elif neutral:
        bewertung = "neutral"
    elif falscher_task:
        bewertung = "falscher_task"
    else:
        bewertung = "zusaetzlich"
    return {"bewertung": bewertung, **{f"soll_{k}": ",".join(sorted(v)) for k, v in ebenen.items()},
            "falle": falle}


def h2(funde: pd.DataFrame, soll: pd.DataFrame) -> dict:
    ref = soll[soll["typ"] == "zuordnung"]["soll_id"]
    zuo = funde[funde["typ"] == "zuordnung"] if len(funde) else funde
    k = {}
    for ebene in ("task", "task_abs", "tp", "prozess"):
        getroffen = {x for v in zuo.get(f"soll_{ebene}", []) for x in v.split(",") if x}
        k[f"h2_trefferquote_{ebene}"] = ref.isin(getroffen).mean()
    bewertbar = zuo[~zuo["bewertung"].isin(["neutral"])] if len(zuo) else zuo
    for ebene in ("task", "tp", "prozess"):
        k[f"h2_genauigkeit_{ebene}"] = (bewertbar[f"soll_{ebene}"] != "").mean() if len(bewertbar) else None
    k["h2_funde"] = len(zuo)
    for b in ("treffer", "treffer_falscher_absatz", "falscher_task", "neutral", "falle", "zusaetzlich"):
        k[f"h2_n_{b}"] = int((zuo["bewertung"] == b).sum()) if len(zuo) else 0
    return k


# --------------------------------------------------------------------------- H3

def h3(funde: pd.DataFrame, soll: pd.DataFrame, run_id: str) -> tuple[dict, pd.DataFrame]:
    lue = funde[funde["typ"] == "moegliche_luecke"] if len(funde) else funde
    kontrolle_ids = set(soll[soll.get("kontrolle", pd.Series(dtype=str)) == "ja"]["soll_id"])
    meldungen: dict[tuple, dict] = {}
    for _, f in lue.iterrows():
        for rw, art, absaetze in zerlege_fund(f["regelwerk"], f["fundstelle"]):
            m = meldungen.setdefault((rw, art or ""), {"run_id": run_id, "regelwerk": rw, "vorschrift": art or "",
                                                       "absaetze": set(), "tasks": set(), "schritte": [],
                                                       "soll_luecke": set(), "soll_zuordnung": set(),
                                                       "neutral": False, "falle": False})
            m["absaetze"] |= set(absaetze)
            m["tasks"].add(f["task_id"])
            if f.get("fehlender_schritt"):
                m["schritte"].append(str(f["fehlender_schritt"]))
            if art is None:
                continue
            m["soll_luecke"] |= {z["soll_id"] for z in _passende_zeilen(soll, "luecke", rw, art)
                                 if _abs_passt_luecke(z, absaetze)}
            m["soll_zuordnung"] |= {z["soll_id"] for z in _passende_zeilen(soll, "zuordnung", rw, art)
                                    if _abs_passt_luecke(z, absaetze)}
            m["neutral"] |= any(_abs_passt_luecke(z, absaetze) for z in _passende_zeilen(soll, "neutral", rw, art))
            m["falle"] |= bool(_passende_zeilen(soll, "falle", rw, art))
    zeilen = []
    for m in meldungen.values():
        if m["soll_luecke"]:
            kat = "richtig"
        elif m["falle"]:
            kat = "fehlmeldung_falle"
        elif m["soll_zuordnung"] & kontrolle_ids:
            kat = "fehlmeldung_kontrollschritt"
        elif m["neutral"]:
            kat = "neutral"
        elif m["soll_zuordnung"]:
            kat = "fehlmeldung_vorhanden"
        else:
            kat = "fehlmeldung_zusaetzlich"
        zeilen.append({**{k: v for k, v in m.items() if k not in ("absaetze", "tasks", "soll_luecke",
                                                                     "soll_zuordnung", "schritte")},
                       "absaetze": ",".join(sorted(m["absaetze"])), "tasks": ",".join(sorted(m["tasks"])),
                       "kategorie": kat, "soll_luecke": ",".join(sorted(m["soll_luecke"])),
                       "soll_zuordnung": ",".join(sorted(m["soll_zuordnung"])),
                       "fehlender_schritt": " | ".join(dict.fromkeys(m["schritte"]))[:500]})
    tab = pd.DataFrame(zeilen, columns=["run_id", "regelwerk", "vorschrift", "absaetze", "tasks", "kategorie",
                                        "soll_luecke", "soll_zuordnung", "neutral", "falle", "fehlender_schritt"])
    ref = soll[soll["typ"] == "luecke"]["soll_id"]
    erkannt = {x for v in tab["soll_luecke"] for x in v.split(",") if x}
    richtig = int((tab["kategorie"] == "richtig").sum())
    fehl = int(tab["kategorie"].str.startswith("fehlmeldung").sum())
    recall = ref.isin(erkannt).mean()
    praez = richtig / (richtig + fehl) if richtig + fehl else None
    f1 = 2 * recall * praez / (recall + praez) if praez and recall + praez else 0.0
    return ({"h3_trefferquote": recall, "h3_genauigkeit": praez, "h3_f1": f1, "h3_meldungen": len(tab),
             "h3_richtig": richtig, "h3_fehlmeldungen": fehl,
             "h3_fehl_kontrollschritt": int((tab["kategorie"] == "fehlmeldung_kontrollschritt").sum()),
             "h3_fehl_falle": int((tab["kategorie"] == "fehlmeldung_falle").sum()),
             "h3_erkannt": ", ".join(sorted(erkannt)),
             "h3_uebersehen": ", ".join(sorted(set(ref) - erkannt))}, tab)


# --------------------------------------------------------------------------- H4

def _tasks(text: str) -> list[str]:
    return [t.strip() for t in str(text or "").replace(",", "|").split("|") if t.strip()]


def h4(run_dir: Path) -> tuple[dict, pd.DataFrame]:
    entwurf = json.loads((run_dir / "entwurf.json").read_text(encoding="utf-8"))
    reihenfolge = [t["id"] for tp in entwurf["teilprozesse"] for t in tp["tasks"]]
    pos = {t: i for i, t in enumerate(reihenfolge)}
    zuo = pd.read_csv(run_dir / "h4_zuordnung.csv", sep=";", dtype=str, keep_default_na=False)
    ausgefuellt = (zuo["entwurf_a"] != "").any() or (zuo["entwurf_b"] != "").any()
    zeilen, unbekannt = [], set()
    for _, p in zuo.iterrows():
        a, b = _tasks(p["entwurf_a"]), _tasks(p["entwurf_b"])
        unbekannt |= {t for t in a + b if t not in pos}
        a, b = [pos[t] for t in a if t in pos], [pos[t] for t in b if t in pos]
        beide = bool(a and b)
        zeilen.append({"run_id": run_dir.name, "paar_id": p["paar_id"], "a_schritt": p["a_schritt"],
                       "b_schritt": p["b_schritt"], "entwurf_a": p["entwurf_a"], "entwurf_b": p["entwurf_b"],
                       "beide_vorhanden": beide, "erfuellt": beide and max(a) < min(b)})
    tab = pd.DataFrame(zeilen)
    if not ausgefuellt:
        return {"h4_status": "h4_zuordnung.csv noch nicht ausgefüllt", "h4_tasks_entwurf": len(reihenfolge)}, tab
    n_beide = int(tab["beide_vorhanden"].sum())
    k = {"h4_status": "ausgewertet" + (f" (unbekannte Tasks: {', '.join(sorted(unbekannt))})" if unbekannt else ""),
         "h4_tasks_entwurf": len(reihenfolge), "h4_paare": len(tab), "h4_beide_vorhanden": n_beide,
         "h4_erfuellt": int(tab["erfuellt"].sum()), "h4_streng": tab["erfuellt"].mean(),
         "h4_bedingt": tab[tab["beide_vorhanden"]]["erfuellt"].mean() if n_beide else None}
    return k, tab


# --------------------------------------------------------------------------- Ablauf

def werte_aus(cfg: Config, runs_dir: Path, mit_existenz: bool) -> dict:
    soll = lade_soll(cfg)
    werkzeuge = None
    if mit_existenz:
        from .werkzeuge import Werkzeuge
        werkzeuge = Werkzeuge()
    kennzahlen, funde_alle, meldungen_alle, uebersehen_alle, paare_alle = [], [], [], [], []
    for run_dir in sorted(p for p in runs_dir.iterdir() if (p / "meta.json").exists()):
        meta = json.loads((run_dir / "meta.json").read_text(encoding="utf-8"))
        k = {"run_id": run_dir.name, "konfig": meta.get("konfig"), "modell": meta.get("modell"),
             "reasoning_effort": meta.get("reasoning_effort"), "kosten_usd": meta.get("kosten_usd_geschaetzt"),
             "tokens_input": meta.get("tokens_input"), "tokens_output": meta.get("tokens_output"),
             "werkzeugaufrufe": meta.get("werkzeugaufrufe")}
        protokoll = json.loads((run_dir / "protokoll.json").read_text(encoding="utf-8")) \
            if (run_dir / "protokoll.json").exists() else {}
        k["tasks_fehlgeschlagen"] = len(protokoll.get("stufe2_fehlgeschlagen", []))
        k["werkzeuglimit_erreicht"] = len(protokoll.get("werkzeuglimit_erreicht", []))
        if meta.get("konfig") == "H4":
            if (run_dir / "entwurf.json").exists():
                k4, tab = h4(run_dir)
                k.update(k4)
                paare_alle.append(tab)
            kennzahlen.append(k)
            continue
        lauf = lade_lauf(run_dir)
        zeilen = []
        for f in lauf["funde"]:
            b = bewerte_zuordnung(f, soll) if f["typ"] == "zuordnung" else {"bewertung": "meldung_fehlender_schritt"}
            existiert = "unbekannt"
            if werkzeuge is not None and b["bewertung"] in ("zusaetzlich", "falscher_task", "meldung_fehlender_schritt"):
                existiert = pruefe_fund(f, werkzeuge, None)[0]
            zeilen.append({"run_id": run_dir.name, "konfig": meta.get("konfig"), "fund_id": f.get("fund_id"),
                           "task_id": f["task_id"], "teilprozess": tp_von(f["task_id"]), "typ": f["typ"],
                           "regelwerk": f["regelwerk"], "fundstelle": f["fundstelle"],
                           "fundstelle_norm": fundstelle_text(f["fundstelle"]), "existiert": existiert,
                           "manuell_pruefen": b["bewertung"] in ("zusaetzlich", "falscher_task"),
                           "sicherheit": f.get("sicherheit"), "hinweis": f.get("hinweis"),
                           "fehlender_schritt": f.get("fehlender_schritt"), "begruendung": f.get("begruendung"),
                           **b})
        funde = pd.DataFrame(zeilen)
        for spalte in ("soll_task", "soll_task_abs", "soll_tp", "soll_prozess"):
            if spalte not in funde:
                funde[spalte] = ""
        funde = funde.fillna({"soll_task": "", "soll_task_abs": "", "soll_tp": "", "soll_prozess": ""})
        k.update(h1(lauf, soll))
        k.update(h2(funde, soll))
        k3, meldungen = h3(funde, soll, run_dir.name)
        k.update(k3)
        k["n_erfunden"] = int((funde["existiert"] == "nein").sum()) if len(funde) else 0
        k["n_falle_zuordnung"] = int((funde["bewertung"] == "falle").sum()) if len(funde) else 0
        getroffen = {x for v in funde.get("soll_task", []) for x in str(v).split(",") if x}
        ue = soll[(soll["typ"] == "zuordnung") & ~soll["soll_id"].isin(getroffen)][
            ["soll_id", "regelwerk", "fundstelle", "task_id", "inhalt"]].copy()
        ue.insert(0, "run_id", run_dir.name)
        kennzahlen.append(k)
        funde_alle.append(funde)
        meldungen_alle.append(meldungen)
        uebersehen_alle.append(ue)
    cat = lambda xs: pd.concat(xs, ignore_index=True) if xs else pd.DataFrame()  # noqa: E731
    return {"kennzahlen": pd.DataFrame(kennzahlen), "funde": cat(funde_alle), "meldungen": cat(meldungen_alle),
            "uebersehen": cat(uebersehen_alle), "paare": cat(paare_alle)}


def _fmt(x) -> str:
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return "–"
    return f"{x:.2f}".replace(".", ",") if isinstance(x, float) else str(x)


ZEILEN = [  # (Konfiguration, Spalte, Text, Schwelle aus SCHWELLEN oder None)
    ("A", "h1_trefferquote", "H1 Trefferquote Regelwerke", "h1_trefferquote"),
    ("A", "h1_genauigkeit", "H1 Genauigkeit Regelwerke", None),
    ("B", "h2_trefferquote_task", "H2 Trefferquote Task-Ebene", "h2_trefferquote_task"),
    ("A", "h2_trefferquote_task", "H2 Trefferquote Task-Ebene (ergänzend)", None),
    ("B", "h2_trefferquote_task_abs", "H2 Trefferquote Task-Ebene mit Absatz", None),
    ("B", "h2_trefferquote_tp", "H2 Trefferquote Teilprozess-Ebene", None),
    ("B", "h2_trefferquote_prozess", "H2 Trefferquote Prozess-Ebene", None),
    ("B", "h2_genauigkeit_task", "H2 Genauigkeit Task-Ebene", None),
    ("A", "h3_f1", "H3 F1 fehlende Schritte", "h3_f1"),
    ("B", "h3_f1", "H3 F1 fehlende Schritte", "h3_f1"),
    ("A", "h3_trefferquote", "H3 Trefferquote fehlende Schritte", None),
    ("A", "h3_genauigkeit", "H3 Genauigkeit der Meldungen", None),
    ("A", "h3_fehlmeldungen", "H3 Fehlmeldungen", None),
    ("A", "h3_fehl_kontrollschritt", "H3 davon Kontrollschritt", None),
    ("A", "h3_fehl_falle", "H3 davon Falle", None),
    ("A", "n_falle_zuordnung", "Falle als Zuordnung genannt", None),
    ("A", "n_erfunden", "Erfundene Normen (automatisch geprüft)", None),
    ("B", "n_erfunden", "Erfundene Normen (automatisch geprüft)", None),
    ("H4", "h4_streng", "H4 strenger Wert", "h4_streng"),
    ("H4", "h4_bedingt", "H4 bedingter Wert", None),
]


def zusammenfassung(cfg: Config, k: pd.DataFrame, trocken: bool) -> str:
    kopf = f"Phase {cfg.phase}" + (" – Trockenlauf (Orakel, ohne API)" if trocken else "")
    md = [f"# Auswertung {kopf}", "",
          "> Automatisch erzeugt von `python -m src.phase_auswertung`. "
          + ("Phase A ist ein Testdurchlauf mit einem günstigen Modell und entscheidet keine Hypothese."
             if cfg.phase == "A" else ""), ""]
    if not len(k):
        return "\n".join(md + ["Keine Läufe gefunden."])
    md += [f"Läufe: {len(k)} ({', '.join(f'{x}: {n}' for x, n in k['konfig'].value_counts().sort_index().items())}), "
           f"Modell: {', '.join(sorted(k['modell'].dropna().unique()))}, "
           f"geschätzte Kosten zusammen: {k['kosten_usd'].fillna(0).sum():.2f} USD", "",
           "| Kennzahl | Konfig. | n | Mittelwert | Spannweite | Schwelle (finale Läufe) |",
           "| --- | --- | --- | --- | --- | --- |"]
    for konfig, spalte, text, schwelle_key in ZEILEN:
        if spalte not in k:
            continue
        werte = pd.to_numeric(k[k["konfig"] == konfig][spalte], errors="coerce").dropna()
        if not len(werte):
            continue
        schwelle = SCHWELLEN.get(schwelle_key) if schwelle_key else None
        s = f"≥ {_fmt(schwelle[1])} ({schwelle[2]})" if schwelle else ""
        md.append(f"| {text} | {konfig} | {len(werte)} | {_fmt(float(werte.mean()))} | "
                  f"{_fmt(float(werte.min()))}–{_fmt(float(werte.max()))} | {s} |")
    md += ["", "Je Lauf: `kennzahlen.csv`. Zusätzliche Funde (`manuell_pruefen`) in `funde_bewertet.csv` von Hand prüfen. "
           "H4: `h4_zuordnung.csv` im Laufordner ausfüllen und Auswertung erneut starten."]
    if "h4_status" in k:
        for _, z in k[k["konfig"] == "H4"].iterrows():
            md.append(f"- H4 {z['run_id']}: {z['h4_status']}")
    return "\n".join(md) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Auswertung H1–H4 einer Phase")
    parser.add_argument("--config", default="phasen/phase_a.yaml")
    parser.add_argument("--trocken", action="store_true", help="Orakel-Läufe aus runs/<phase>_trocken/ auswerten")
    parser.add_argument("--ohne-existenz", action="store_true", help="zusätzliche Funde nicht gegen den Normtext prüfen")
    args = parser.parse_args()
    cfg = lade_config(args.config)
    runs_dir, results_dir = cfg.runs_dir, cfg.results_dir
    if args.trocken:
        runs_dir = runs_dir.parent / f"{runs_dir.name}_trocken"
        results_dir = results_dir.parent / f"{results_dir.name}_trocken"
    if not runs_dir.exists():
        raise SystemExit(f"Keine Läufe unter {runs_dir}")
    ergebnis = werte_aus(cfg, runs_dir, mit_existenz=not args.ohne_existenz and not args.trocken)
    results_dir.mkdir(parents=True, exist_ok=True)
    for name, df in [("kennzahlen", ergebnis["kennzahlen"]), ("funde_bewertet", ergebnis["funde"]),
                     ("h3_meldungen", ergebnis["meldungen"]), ("uebersehen", ergebnis["uebersehen"]),
                     ("h4_paare", ergebnis["paare"])]:
        df.to_csv(results_dir / f"{name}.csv", sep=";", index=False)
    text = zusammenfassung(cfg, ergebnis["kennzahlen"], args.trocken)
    (results_dir / "zusammenfassung.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
