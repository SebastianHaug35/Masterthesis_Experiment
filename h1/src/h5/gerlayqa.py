"""H5 Variante 2: Trainingsdaten aus GerLayQA (Büttner & Habernal 2024, Apache-2.0).

GerLayQA: Laienfragen zum BGB mit den Paragraphen, die eine Anwältin oder ein Anwalt in der Antwort
zitiert (Hugging Face: ViolaCamille/GerLayQA, Datei GerLayQA.json).

Paare: Frage ↔ Paragraph (Überschrift + Text, BGB über src/werkzeuge.py).
- relevant: die zitierten Paragraphen (höchstens 3 je Frage)
- hart: 3 nicht zitierte Paragraphen, die ein untrainierter Bi-Encoder am ähnlichsten findet
- zufällig: 2 nicht zitierte Paragraphen
Stichprobe: 6 000 Fragen Training, 500 Fragen Validierung (feste Saat). Fall 1 wird nicht benutzt.

Ausgabe: results/h5/gerlayqa/
- bgb_normen.csv   norm, text
- paare.csv        teil (train|val), frage_nr (Index in GerLayQA.json), norm, art, label
- statistik.json
Die Fragetexte stehen nicht im Repo; das Trainingsskript lädt GerLayQA.json selbst.

Aufruf: python -m src.h5.gerlayqa [--json PFAD]
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import urllib.request

import numpy as np

from ..werkzeuge import Werkzeuge
from .basislinie import WURZEL

AUS = WURZEL / "results" / "h5" / "gerlayqa"
URL = "https://huggingface.co/datasets/ViolaCamille/GerLayQA/resolve/main/GerLayQA.json"
BI = "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
N_TRAIN, N_VAL, MAX_POS, N_HART, N_ZUFALL, SAAT = 6000, 500, 3, 3, 2, 42


def lade_fragen(pfad: str | None) -> list[dict]:
    if pfad:
        return json.load(open(pfad, encoding="utf-8"))
    with urllib.request.urlopen(URL) as r:
        return json.loads(r.read().decode("utf-8"))


def bgb_normen() -> dict[str, str]:
    dok = Werkzeuge().dokument("bund:bgb")
    out = {}
    for key, n in dok.normen.items():
        if n.text.strip() and "weggefallen" not in n.ueberschrift.lower():
            kopf = " ".join(n.ueberschrift.split())
            out[key] = f"{kopf}: {' '.join(n.text.split())}" if kopf else " ".join(n.text.split())
    return out


def schluessel(p: str) -> str:
    return "§ " + p.replace("§", "").strip().lower()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    a = ap.parse_args()
    AUS.mkdir(parents=True, exist_ok=True)
    fragen = lade_fragen(a.json)
    normen = bgb_normen()
    with open(AUS / "bgb_normen.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(["norm", "text"]); w.writerows(normen.items())

    rng = random.Random(SAAT)
    geeignet = [i for i, q in enumerate(fragen)
                if q["Paragraphs"] and all(schluessel(p) in normen for p in q["Paragraphs"])]
    auswahl = rng.sample(geeignet, N_TRAIN + N_VAL)
    teil = {i: ("val" if k < N_VAL else "train") for k, i in enumerate(auswahl)}

    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer(BI, device="cpu")
    keys = list(normen)
    e_n = m.encode([normen[k] for k in keys], batch_size=64, normalize_embeddings=True, convert_to_numpy=True)
    e_q = m.encode([fragen[i]["Question_text"] for i in auswahl], batch_size=64, normalize_embeddings=True,
                   convert_to_numpy=True, show_progress_bar=True)
    aehnl = e_q @ e_n.T

    zeilen = []
    for z, i in enumerate(auswahl):
        pos = sorted({schluessel(p) for p in fragen[i]["Paragraphs"]})
        rng.shuffle(pos); pos = pos[:MAX_POS]
        alle_pos = {schluessel(p) for p in fragen[i]["Paragraphs"]}
        rang = [keys[j] for j in np.argsort(-aehnl[z]) if keys[j] not in alle_pos]
        hart = rang[:N_HART]
        zufall = rng.sample([k for k in keys if k not in alle_pos and k not in hart], N_ZUFALL)
        for art, ks, lab in (("relevant", pos, 1), ("hart", hart, 0), ("zufaellig", zufall, 0)):
            for k in ks:
                zeilen.append({"teil": teil[i], "frage_nr": i, "norm": k, "art": art, "label": lab})
    with open(AUS / "paare.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["teil", "frage_nr", "norm", "art", "label"]); w.writeheader(); w.writerows(zeilen)
    stat = {"fragen_gesamt": len(fragen), "fragen_geeignet": len(geeignet), "train": N_TRAIN, "val": N_VAL,
            "paare": len(zeilen), "paare_train": sum(r["teil"] == "train" for r in zeilen),
            "relevant": sum(r["label"] for r in zeilen), "bgb_normen": len(normen),
            "einstellungen": {"bi_encoder_hart": BI, "max_pos": MAX_POS, "hart": N_HART, "zufaellig": N_ZUFALL,
                              "saat": SAAT}}
    (AUS / "statistik.json").write_text(json.dumps(stat, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(stat, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
