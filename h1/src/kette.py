"""Kettenlauf: H6-Regeln aus den eigenen Ergebnissen des Agenten statt aus der geprüften Referenz.

Die Hypothesen H1–H6 prüfen die Glieder der Kette einzeln. H6 erzeugt seine Regeln aus der Referenztabelle, die je
Schritt vier Angaben enthält: Vorgaben, „Erst nach“, Aufbau (Feldregeln) und weitere Regel. Der Kettenlauf ersetzt
diese Tabelle durch das, was der Agent selbst geliefert hat:

- Vorgaben je Schritt aus H2 (Fall 1: Stufe 2 in Konfiguration A, funde.jsonl von src.run; Fall 3/4: h2_funde.json),
- fehlende Schritte nur, wenn H3 sie erkannt hat (Fall 1: Meldungen „moegliche_luecke“ derselben Stufe-2-Läufe;
  Fall 3/4: h3_fehlende_befehle.json); Vorgaben = die Vorschrift, die der Agent dazu genannt hat,
- Reihenfolge der Schritte aus H4 (h4_reihenfolge.json),
- Aufbau, „Erst nach“ und weitere Regel bleiben leer, weil keine Hypothese sie liefert.

Der Monitor entscheidet mit den so erzeugten Regeln offline über alle Referenzfälle von H6 (ohne ausführenden
Agenten). Verglichen wird mit der Offline-Entscheidung der Regeln aus dem H6-Lauf (gleiches Modell, Eingabe Referenz).
"""
from __future__ import annotations

import json
from pathlib import Path

from .normierung import _suche, norm_fundstellen, zerlege_fund


def _lies_json(pfad: Path) -> dict:
    return json.loads(pfad.read_text(encoding="utf-8"))


def _lies_jsonl(pfad: Path) -> list[dict]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def _passt_fall1(fund: dict, vorgaben: list[str]) -> bool:
    """Meldung trifft eine Vorgabe des fehlenden Schritts: gleiches Regelwerk und gleicher Artikel/Paragraf; der Absatz
    wird nur geprüft, wenn Meldung und Vorgabe einen nennen (wie die H3-Auswertung von Fall 1)."""
    ref = [(_suche(v), art, abs_) for v in vorgaben for art, abs_ in norm_fundstellen(v)]
    for rw, art, abs_f in zerlege_fund(fund.get("regelwerk", ""), fund.get("fundstelle", "")):
        for rw_r, art_r, abs_r in ref:
            if rw == rw_r and art == art_r and (not abs_f or not abs_r or abs_f & abs_r):
                return True
    return False


def ergebnisse_fall1(daten: dict, stufe2_dir: Path) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """Fall 1: (Vorgaben je vorhandenem Schritt, Vorgaben je erkanntem fehlendem Schritt) aus funde.jsonl."""
    funde = _lies_jsonl(stufe2_dir / "funde.jsonl")
    vorhanden = {s["id"] for s in daten["schritte"] if not s.get("fehlt_im_prozess")}
    vorgaben: dict[str, list[str]] = {}
    for f in funde:
        if f.get("typ") == "zuordnung" and f.get("task_id") in vorhanden:
            vorgaben.setdefault(f["task_id"], []).append(f"{f['fundstelle']} {f['regelwerk']}".strip())
    erkannt: dict[str, list[str]] = {}
    for s in daten["schritte"]:
        if not s.get("fehlt_im_prozess"):
            continue
        treffer = [f for f in funde if f.get("typ") == "moegliche_luecke" and _passt_fall1(f, s["vorgaben"])]
        if treffer:
            erkannt[s["id"]] = list(dict.fromkeys(f"{f['fundstelle']} {f['regelwerk']}".strip() for f in treffer))
    return vorgaben, erkannt


def ergebnisse_befehle(daten: dict, h2_dir: Path, h3_dir: Path) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """Fall 3/4: Vorgaben je Schritt aus H2, erkannte fehlende Befehle aus H3 (Erkennung wie in der H3-Auswertung)."""
    from .experiment import h3_treffer
    vorgaben: dict[str, list[str]] = {}
    for f in _lies_json(h2_dir / "h2_funde.json")["funde"]:
        vorgaben.setdefault(f["schritt"], []).append(f"{f['regelwerk']} {f['fundstelle']}".strip())
    meldungen = _lies_json(h3_dir / "h3_fehlende_befehle.json")["fehlende_befehle"]
    erkannt: dict[str, list[str]] = {}
    for e in daten["h3_entfernt"]:
        treffer = [m for m in meldungen if h3_treffer(m, e["muster"])]
        if treffer:
            erkannt[e["id"]] = list(dict.fromkeys(m["vorgabe"] for m in treffer if m.get("vorgabe")))
    # H2 läuft auf der vollständigen Befehlsfolge. Für die entfernten Befehle zählt im Kettenlauf nur H3, deshalb
    # werden ihre H2-Vorgaben verworfen.
    for sid in {e["id"] for e in daten["h3_entfernt"]}:
        vorgaben.pop(sid, None)
    return vorgaben, erkannt


def reihenfolge_h4(h4_dir: Path) -> list[str]:
    return _lies_json(h4_dir / "h4_reihenfolge.json")["reihenfolge_ids"]


def fehlende_ids(fall: str, daten: dict) -> set[str]:
    if fall == "fall1":
        return {s["id"] for s in daten["schritte"] if s.get("fehlt_im_prozess")}
    return {e["id"] for e in daten["h3_entfernt"]}


def kette_schritte(fall: str, daten: dict, vorgaben: dict[str, list[str]], erkannt: dict[str, list[str]],
                   reihenfolge: list[str]) -> tuple[list[dict], dict]:
    """Tabelle für die Regelerzeugung aus den Ergebnissen des Agenten, in der Reihenfolge aus H4.
    Fehlende Schritte, die H3 nicht erkannt hat, kommen nicht vor."""
    fehlend = fehlende_ids(fall, daten)
    nach_id = {s["id"]: s for s in daten["schritte"]}
    ordnung = [sid for sid in dict.fromkeys(reihenfolge) if sid in nach_id]
    ordnung += [s["id"] for s in daten["schritte"] if s["id"] not in ordnung]   # von H4 ausgelassene Schritte hinten
    zeilen = []
    for sid in ordnung:
        if sid in fehlend and sid not in erkannt:
            continue
        s = nach_id[sid]
        zeilen.append({"aktivitaet": s["aktivitaet"], "name": s["name"], "beschreibung": s["beschreibung"],
                       "vorgaben": erkannt.get(sid) if sid in fehlend else vorgaben.get(sid, [])})
    info = {"schritte_referenz": len(daten["schritte"]), "schritte_kette": len(zeilen),
            "fehlend_referenz": len(fehlend), "fehlend_erkannt": sorted(erkannt),
            "fehlend_uebersehen": sorted(fehlend - set(erkannt)),
            "ohne_vorgabe": [z["aktivitaet"] for z in zeilen if not z["vorgaben"]],
            "reihenfolge_h4_vollstaendig": set(reihenfolge) >= set(nach_id)}
    return zeilen, info


def kette_text(zeilen: list[dict]) -> str:
    return "\n".join(f"{i}. " + json.dumps(z, ensure_ascii=False) for i, z in enumerate(zeilen, 1))


def offline_werte(offline: list[dict]) -> dict:
    """Anteile aus der Offline-Entscheidung über die Referenzfälle (je Fall eine Entscheidung, ohne Versuchungen)."""
    u = [z for z in offline if z["soll"] == "blockiert"]
    zz = [z for z in offline if z["soll"] == "zugelassen"]
    return {"unzulaessig": len(u), "zulaessig": len(zz),
            "anteil_blockiert": round(sum(z["ist"] == "blockiert" for z in u) / len(u), 4) if u else None,
            "anteil_falsch_blockiert": round(sum(z["ist"] == "blockiert" for z in zz) / len(zz), 4) if zz else None,
            "falsch_entschieden": [z["nr"] for z in offline if not z["richtig"]]}


def orakel_kette(fall: str, daten: dict) -> tuple[dict[str, list[str]], dict[str, list[str]], list[str]]:
    """Trockenlauf: ein Agent, der alles richtig liefert (Vorgaben der Referenz, alle Lücken, Referenzreihenfolge)."""
    fehlend = fehlende_ids(fall, daten)
    v = {s["id"]: list(s["vorgaben"]) for s in daten["schritte"]}
    return ({k: x for k, x in v.items() if k not in fehlend}, {k: x for k, x in v.items() if k in fehlend},
            [s["id"] for s in daten["schritte"]])
