"""H5 Schritt 1: Daten von Sai et al. aufbereiten.

Quelle (unverändert, MIT-Lizenz): h1/input/sai/
- korpus/Input_corpus_uc{1,2}.xlsx      Absatzsammlung, die Sai et al. dem Embedding-Verfahren gaben
                                        (uc1: 489 Absätze inkl. Produktinformation, uc2: 311 Absätze)
- korpus/Input_queries_{low,medium}_*   Anfragen (Beschreibungen der Tasks bzw. Teilprozesse)
- gold_standard/gs_uc*_{event,subprocess,process}_level.xlsx
                                        Urteil der Fachleute: Paare (Anfrage, relevanter Absatz)
- MASTER_data.xlsx                      Kennungen (1, 1.1, ...) und Namen der Teilprozesse/Tasks,
                                        Dokumenttitel der Absätze

Ausgabe: h1/results/h5/daten/
- anfragen.csv   fall, ebene, anfrage_id, name, text
- absaetze.csv   fall, absatz_id, dokument, text
- relevant.csv   fall, ebene, anfrage_id, absatz_id   (alle übrigen Paare gelten als nicht relevant)
- statistik.json Kennzahlen je Fall und Ebene

Aufruf: python -m src.h5.daten
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import openpyxl

WURZEL = Path(__file__).resolve().parents[2]
SAI = WURZEL / "input" / "sai"
AUS = WURZEL / "results" / "h5" / "daten"

FAELLE = {"uc1": "Versicherung", "uc2": "Bank"}
EBENEN = {"task": "event", "teilprozess": "subprocess", "prozess": "process"}


def _norm(t: str) -> str:
    return " ".join(str(t).split())


def _zeilen(pfad: Path) -> list[tuple]:
    ws = openpyxl.load_workbook(pfad, read_only=True).active
    return [r for r in ws.iter_rows(values_only=True) if r and any(c is not None for c in r)]


def _beschreibungen(fall: str) -> dict[str, dict[str, tuple[str, str]]]:
    """Liest Kennung, Name und Beschreibung je Ebene aus MASTER_data.xlsx.

    Rückgabe: {ebene: {normierter_text: (anfrage_id, name)}}
    """
    blatt = {"uc1": "1_descriptions", "uc2": "2_descriptions"}[fall]
    ws = openpyxl.load_workbook(SAI / "MASTER_data.xlsx", read_only=True)[blatt]
    out: dict[str, dict[str, tuple[str, str]]] = {"prozess": {}, "teilprozess": {}, "task": {}}
    abschnitt = None
    for r in ws.iter_rows(values_only=True):
        zellen = [c for c in r if c is not None]
        if not zellen:
            continue
        kopf = str(zellen[0])
        if kopf.startswith("Top-level"):
            abschnitt = "prozess"; continue
        if kopf.startswith("Medium-level"):
            abschnitt = "teilprozess"; continue
        if kopf.startswith("Low-level"):
            abschnitt = "task"; continue
        if abschnitt == "prozess" and r[2] and r[3] and r[2] != "name:":
            out["prozess"][_norm(r[3])] = ("P", str(r[2]).strip())
        elif abschnitt == "teilprozess" and r[1] and r[2] and r[3] and r[2] != "name:":
            out["teilprozess"][_norm(r[3])] = (str(r[1]).strip(), str(r[2]).strip())
        elif abschnitt == "task" and r[1] and r[3] and r[4] and r[3] != "name:":
            out["task"][_norm(r[4])] = (str(r[1]).strip(), str(r[3]).strip())
    return out


def _dokumente(fall: str) -> dict[str, str]:
    """Dokumenttitel je Absatztext aus MASTER_data.xlsx (nur veröffentlichte Rechtstexte)."""
    blatt, kopf = {"uc1": ("1_matching", 0), "uc2": ("2_matching", 1)}[fall]
    ws = openpyxl.load_workbook(SAI / "MASTER_data.xlsx", read_only=True)[blatt]
    zeilen = list(ws.iter_rows(values_only=True))[kopf + 1:]
    return {_norm(r[8]): str(r[4]).strip() for r in zeilen if r[8]}


def aufbereiten() -> dict:
    AUS.mkdir(parents=True, exist_ok=True)
    anfragen, absaetze, relevant, statistik = [], [], [], {}

    for fall, fallname in FAELLE.items():
        # Absatzsammlung in der Reihenfolge des Korpus
        korpus = [_norm(r[0]) for r in _zeilen(SAI / "korpus" / f"Input_corpus_{fall}.xlsx")[1:] if r[0]]
        doks = _dokumente(fall)
        absatz_id = {}
        for i, text in enumerate(korpus, 1):
            if text in absatz_id:
                continue  # doppelte Absätze nur einmal führen
            aid = f"{fall}-A{i:03d}"
            absatz_id[text] = aid
            absaetze.append({"fall": fall, "absatz_id": aid,
                             "dokument": doks.get(text, "nur im Korpus (ohne Angabe in MASTER_data)"),
                             "text": text})

        beschr = _beschreibungen(fall)
        statistik[fall] = {"name": fallname, "absaetze": len(absatz_id),
                           "absaetze_mit_dokumenttitel": sum(1 for t in absatz_id if t in doks)}

        for ebene, gs in EBENEN.items():
            gold = _zeilen(SAI / "gold_standard" / f"gs_{fall}_{gs}_level.xlsx")[1:]
            gold = [(_norm(q), _norm(t)) for q, t, *_ in gold if q and t]
            # alle Anfragen der Ebene (auch solche ohne relevanten Absatz)
            for text, (qid, name) in beschr[ebene].items():
                anfragen.append({"fall": fall, "ebene": ebene, "anfrage_id": qid, "name": name, "text": text})
            fehlend_q = {q for q, _ in gold if q not in beschr[ebene]}
            fehlend_a = {t for _, t in gold if t not in absatz_id}
            if fehlend_q or fehlend_a:
                raise SystemExit(f"{fall}/{ebene}: {len(fehlend_q)} Anfragen, {len(fehlend_a)} Absätze "
                                 "aus dem Gold-Standard nicht zuordenbar")
            paare = sorted({(beschr[ebene][q][0], absatz_id[t]) for q, t in gold})
            for qid, aid in paare:
                relevant.append({"fall": fall, "ebene": ebene, "anfrage_id": qid, "absatz_id": aid})
            n_q = len(beschr[ebene])
            statistik[fall][ebene] = {
                "anfragen": n_q,
                "anfragen_mit_relevantem_absatz": len({q for q, _ in paare}),
                "paare_gesamt": n_q * len(absatz_id),
                "paare_relevant": len(paare),
                "verschiedene_relevante_absaetze": len({a for _, a in paare}),
                "anteil_relevant": round(len(paare) / (n_q * len(absatz_id)), 4),
            }

    for name, zeilen in [("anfragen", anfragen), ("absaetze", absaetze), ("relevant", relevant)]:
        with open(AUS / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(zeilen[0]))
            w.writeheader(); w.writerows(zeilen)
    (AUS / "statistik.json").write_text(json.dumps(statistik, ensure_ascii=False, indent=2), encoding="utf-8")
    return statistik


def alle_paare(fall: str, ebene: str = "task"):
    """Erzeugt alle Paare (anfrage_id, anfrage_text, absatz_id, absatz_text, label) eines Falls und einer Ebene."""
    lies = lambda n: list(csv.DictReader(open(AUS / f"{n}.csv", encoding="utf-8")))
    anfr = [a for a in lies("anfragen") if a["fall"] == fall and a["ebene"] == ebene]
    abs_ = [a for a in lies("absaetze") if a["fall"] == fall]
    rel = {(r["anfrage_id"], r["absatz_id"]) for r in lies("relevant") if r["fall"] == fall and r["ebene"] == ebene}
    for a in anfr:
        for b in abs_:
            yield a["anfrage_id"], a["text"], b["absatz_id"], b["text"], int((a["anfrage_id"], b["absatz_id"]) in rel)


if __name__ == "__main__":
    print(json.dumps(aufbereiten(), ensure_ascii=False, indent=2))
