"""H5 Variante 2: Testdaten für Fall 1 (Berufungsverfahren).

- Schritte und Referenz-Vorschriften aus der Ablauftabelle der Thesis
  (thesis/latex/appendix/anhang_a_fall1_ablauf.tex, Entwurf, fachliche Prüfung durch Prof. Böhm offen).
- Absatzsammlung: alle Normen der zehn Regelwerke aus Fall 1, in Absätze zerlegt. Texte über die
  Werkzeuge aus Konfiguration B (src/werkzeuge.py, Cache unter h1/cache/).

Ausgabe: results/h5/fall1/
- schritte.csv   nr, task, text, vorschriften (Rohtext)
- referenz.csv   nr, regelwerk, norm (Norm-Ebene: "Art. 66", "§ 164", "Anhang III")
- absaetze.csv   absatz_id, regelwerk, norm, absatz, text   (text = Überschrift + Absatztext)
- statistik.json

Aufruf: python -m src.h5.fall1_daten
"""
from __future__ import annotations

import csv
import json
import re

from ..werkzeuge import Werkzeuge, norm_schluessel
from .basislinie import WURZEL

TEX = WURZEL.parent / "thesis" / "latex" / "appendix" / "anhang_a_fall1_ablauf.tex"
AUS = WURZEL / "results" / "h5" / "fall1"

KENNUNG = {"BayHIG": "bayern:BayHIG", "SGB IX": "bund:sgb_9_2018", "AGG": "bund:agg",
           "DSGVO": "eu:32016R0679", "AI Act": "eu:32024R1689", "BayPVG": "bayern:BayPVG",
           "BayDSG": "bayern:BayDSG", "BeamtStG": "bund:beamtstg", "BayBesG": "bayern:BayBesG",
           "GG": "bund:gg"}


def _tex(s: str) -> str:
    s = re.sub(r"\\textit\{([^}]*)\}", r"\1", s)
    s = s.replace("~", " ").replace("\\,", " ").replace("--", "–")
    return " ".join(s.split())


def lies_tabelle() -> list[dict]:
    zeilen = []
    for z in TEX.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(\d+) & (.*?) & (.*?) & (.*?) & (.*?)\\\\", z.strip())
        if m:
            nr, task, text, vor, _ = m.groups()
            zeilen.append({"nr": int(nr), "task": _tex(task), "text": _tex(text), "vorschriften": _tex(vor)})
    return zeilen


def zerlege_vorschriften(s: str) -> list[tuple[str, str]]:
    """'Anhang III Nr. 4, Art. 26 AI Act; § 7 AGG' -> [('AI Act','Anhang III'), ('AI Act','Art. 26'), ('AGG','§ 7')]."""
    out = []
    for gruppe in s.split(";"):
        gruppe = gruppe.strip()
        regelwerk = next((r for r in sorted(KENNUNG, key=len, reverse=True) if gruppe.endswith(r)), None)
        if not regelwerk:
            continue
        for teil in re.split(r",\s*(?=(?:Art\.|§|Anhang))", gruppe[: -len(regelwerk)]):
            k = norm_schluessel(teil)
            if k:
                out.append((regelwerk, k))
    return sorted(set(out))


def _absaetze(text: str) -> list[tuple[str, str]]:
    t = re.sub(r"▼[A-Z0-9]+|►[A-Z0-9]+|◄", " ", text)
    t = re.sub(r"^\s*(Artikel|ANHANG)\s+[0-9IVXL]+[a-z]?\s*\n[^\n]*\n", "", t)   # EU-Kopf (Nummer + Titel)
    teile = re.split(r"(?m)^\s*\((\d+[a-z]?)\)\s*", t)
    if len(teile) < 3:
        return [("", " ".join(t.split()))]
    out = []
    if teile[0].strip():
        out.append(("0", " ".join(teile[0].split())))
    for i in range(1, len(teile), 2):
        out.append((teile[i], " ".join(teile[i + 1].split())))
    return [(n, x) for n, x in out if x]


def main():
    AUS.mkdir(parents=True, exist_ok=True)
    schritte = lies_tabelle()
    w = Werkzeuge()
    absaetze, normen = [], set()
    for regelwerk, kennung in KENNUNG.items():
        dok = w.dokument(kennung)
        for key, n in dok.normen.items():
            if not n.text.strip() or "weggefallen" in n.ueberschrift.lower():
                continue
            normen.add((regelwerk, key))
            roh = n.text
            if kennung.startswith("bayern:"):      # Satznummern ("1Zur Erfüllung …") entfernen
                roh = re.sub(r"(^|[\s(])(\d{1,2})(?=[A-ZÄÖÜ])", r"\1", roh, flags=re.M)
            for nr, txt in _absaetze(roh):
                kopf = " ".join(n.ueberschrift.split())
                absaetze.append({"regelwerk": regelwerk, "norm": key, "absatz": nr,
                                 "text": f"{kopf}: {txt}" if kopf else txt})
    for i, a in enumerate(absaetze):
        a["absatz_id"] = f"F1-{i + 1:05d}"
    referenz, fehlend = [], []
    for s in schritte:
        for regelwerk, key in zerlege_vorschriften(s["vorschriften"]):
            (referenz if (regelwerk, key) in normen else fehlend).append(
                {"nr": s["nr"], "regelwerk": regelwerk, "norm": key})
    with open(AUS / "schritte.csv", "w", encoding="utf-8", newline="") as f:
        dw = csv.DictWriter(f, fieldnames=["nr", "task", "text", "vorschriften"]); dw.writeheader(); dw.writerows(schritte)
    with open(AUS / "referenz.csv", "w", encoding="utf-8", newline="") as f:
        dw = csv.DictWriter(f, fieldnames=["nr", "regelwerk", "norm"]); dw.writeheader(); dw.writerows(referenz)
    with open(AUS / "absaetze.csv", "w", encoding="utf-8", newline="") as f:
        dw = csv.DictWriter(f, fieldnames=["absatz_id", "regelwerk", "norm", "absatz", "text"])
        dw.writeheader(); dw.writerows(absaetze)
    stat = {"schritte": len(schritte), "schritte_mit_referenz": len({r["nr"] for r in referenz}),
            "referenz_paare": len(referenz), "nicht_gefunden": fehlend, "normen": len(normen),
            "absaetze": len(absaetze),
            "absaetze_je_regelwerk": {r: sum(a["regelwerk"] == r for a in absaetze) for r in KENNUNG}}
    (AUS / "statistik.json").write_text(json.dumps(stat, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(stat, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
