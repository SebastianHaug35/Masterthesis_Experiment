"""H5 Schritt 3: Trainingsdaten für den Cross-Encoder zusammenstellen.

Umsetzung der fünf Entscheidungen vom 02.12.2026 (DECISIONS.md, H5):
1. Nur Task-Ebene.
2. Alle relevanten Paare (Urteil der Fachleute) plus je relevantem Paar 10 nicht relevante:
   5 "harte" (vom Bi-Encoder der Basislinie hoch eingestuft, aber nicht relevant) und
   5 zufällige. Tasks ohne relevanten Absatz liefern keine Paare.
3. Einstellungen werden später an einem zurückgehaltenen ganzen Teilprozess des Trainingsfalls
   gewählt. Dafür trägt jedes Paar seinen Teilprozess (erste Stelle der Task-Kennung);
   das Trainingsskript filtert danach. Der Testfall bleibt unberührt.
4. Eingabe = Task-Beschreibung und Absatztext, ohne Dokumenttitel (wie bei Sai et al.).
5. Für Fall 1 wird auf beiden Sai-Fällen zusammen trainiert (Datei paare_beide.csv).

Harte Negative stammen vom Bi-Encoder der Basislinie (multi-qa-mpnet-base-cos-v1, gespeicherte
Werte aus results/h5/basislinie/werte/). Er ist untrainiert, sieht also kein Urteil der Fachleute.

Ausgabe: results/h5/training/
- paare_uc1.csv, paare_uc2.csv, paare_beide.csv
    fall, teilprozess, anfrage_id, absatz_id, art (relevant|hart|zufaellig), label, anfrage, absatz
- statistik.json

Aufruf: python -m src.h5.trainingsdaten
"""
from __future__ import annotations

import csv
import json
import random

import numpy as np

from .basislinie import WERTE, WURZEL, lade_daten

AUS = WURZEL / "results" / "h5" / "training"
BI_HART = "multi-qa-mpnet-base-cos-v1"
JE_POSITIV_HART = 5
JE_POSITIV_ZUFALL = 5
SAAT = 42
FELDER = ["fall", "teilprozess", "anfrage_id", "absatz_id", "art", "label", "anfrage", "absatz"]


def paare(fall: str, daten: dict, bi: np.ndarray, ids_abs: list[str], rng: random.Random) -> list[dict]:
    dd = daten[(fall, "task")]
    zeilen = []
    for i, qid in enumerate(dd["ids"]):
        gold = dd["gold"][i]
        pos = np.flatnonzero(gold).tolist()
        if not pos:
            continue
        neg = np.flatnonzero(~gold)
        rang = neg[np.argsort(-bi[i, neg], kind="stable")]           # nach Bi-Encoder-Ähnlichkeit
        hart = rang[: JE_POSITIV_HART * len(pos)].tolist()
        rest = sorted(set(neg.tolist()) - set(hart))
        zufall = rng.sample(rest, min(JE_POSITIV_ZUFALL * len(pos), len(rest)))
        for art, idx, lab in (("relevant", pos, 1), ("hart", hart, 0), ("zufaellig", sorted(zufall), 0)):
            for j in idx:
                zeilen.append({"fall": fall, "teilprozess": qid.split(".")[0], "anfrage_id": qid,
                               "absatz_id": ids_abs[j], "art": art, "label": lab,
                               "anfrage": dd["anfragen"][i], "absatz": dd["absaetze"][j]})
    return zeilen


def absatz_ids(daten: dict) -> dict[str, list[str]]:
    """Absatz-Kennungen je Fall in derselben Reihenfolge wie lade_daten() (absaetze.csv)."""
    with open(WURZEL / "results" / "h5" / "daten" / "absaetze.csv", encoding="utf-8") as f:
        zeilen = list(csv.DictReader(f))
    out = {}
    for fall in ("uc1", "uc2"):
        sel = [z for z in zeilen if z["fall"] == fall]
        assert [z["text"] for z in sel] == daten[(fall, "task")]["absaetze"]
        out[fall] = [z["absatz_id"] for z in sel]
    return out


def _schreibe(name: str, zeilen: list[dict]):
    with open(AUS / name, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FELDER)
        w.writeheader()
        w.writerows(zeilen)


def main():
    AUS.mkdir(parents=True, exist_ok=True)
    daten = lade_daten()
    ids = absatz_ids(daten)
    z = np.load(WERTE / f"bi__{BI_HART}.npz")
    rng = random.Random(SAAT)
    alle, stat = [], {}
    for fall in ("uc1", "uc2"):
        zeilen = paare(fall, daten, z[f"{fall}__task"], ids[fall], rng)
        _schreibe(f"paare_{fall}.csv", zeilen)
        alle += zeilen
        je_tp = {}
        for r in zeilen:
            je_tp.setdefault(r["teilprozess"], {"relevant": 0, "hart": 0, "zufaellig": 0})[r["art"]] += 1
        stat[fall] = {"paare": len(zeilen),
                      "relevant": sum(r["label"] for r in zeilen),
                      "tasks_mit_paaren": len({r["anfrage_id"] for r in zeilen}),
                      "je_teilprozess": dict(sorted(je_tp.items()))}
    _schreibe("paare_beide.csv", alle)
    stat["beide"] = {"paare": len(alle), "relevant": sum(r["label"] for r in alle)}
    stat["einstellungen"] = {"bi_encoder_hart": BI_HART, "je_positiv_hart": JE_POSITIV_HART,
                             "je_positiv_zufall": JE_POSITIV_ZUFALL, "saat": SAAT}
    (AUS / "statistik.json").write_text(json.dumps(stat, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(stat, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
