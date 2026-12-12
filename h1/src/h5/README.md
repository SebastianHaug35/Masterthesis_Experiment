# H5 – Skripte und Modelle

Alle Skripte werden aus `h1/` mit `python3 -m src.h5.<skript>` gestartet. Sie rufen keine API auf und verursachen keine Kosten.
Training mit bge-reranker-v2-m3 braucht eine Grafikkarte (Kaggle, 2× T4). Die Notebooks in `h1/colab/` klonen den Branch und rufen die Skripte auf.

## Modelle

| Modell | Art | Größe | Rolle |
|---|---|---|---|
| `sentence-transformers/multi-qa-mpnet-base-cos-v1` | Bi-Encoder, Englisch | ≈110 Mio. | Vorauswahl der Kandidaten bei Sai (Top 100), schwierige negative Paare Variante 1 |
| `sentence-transformers/paraphrase-multilingual-mpnet-base-v2` | Bi-Encoder, mehrsprachig | ≈280 Mio. | schwierige negative Paare Variante 2, Bezugswert Fall 1 |
| `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` | Cross-Encoder, mehrsprachig | ≈120 Mio. | trainiert in Variante 1 (CPU) |
| `BAAI/bge-reranker-v2-m3` | Cross-Encoder, mehrsprachig | ≈570 Mio. | trainiert in Variante 1 und 2 (GPU) |
| weitere nur in der Basislinie | all-MiniLM-L6-v2, all-mpnet-base-v2, ms-marco-MiniLM-L-6-v2 | | Nachbau Sai |

## Skripte

| Schritt | Skript | Eingabe | Ausgabe |
|---|---|---|---|
| 1 Daten Sai | `daten.py` | `h1/input/sai/` | `results/h5/daten/` |
| 2 Basislinie Sai (untrainiert) | `basislinie.py` | Schritt 1 | `results/h5/basislinie/` |
| 3 Trainingspaare Sai | `trainingsdaten.py` | Schritt 1 | `results/h5/training/paare_*.csv` |
| 4 Training Variante 1 | `training.py --train uc1 --test uc2 [--modell … --saat …]` | Schritt 3 | `results/h5/training/laeufe/`, `ergebnis_*.md` |
| 5 Testdaten Fall 1 | `fall1_daten.py` | `thesis/latex/appendix/anhang_a_fall1_ablauf.tex`, Gesetzestexte über `src/werkzeuge.py` | `results/h5/fall1/` |
| 6 Trainingspaare GerLayQA | `gerlayqa.py [--json GerLayQA.json]` | GerLayQA (Hugging Face), BGB | `results/h5/gerlayqa/paare.csv` |
| 7 Training Variante 2 | `training_gerlayqa.py --saat 42` (`--nur_untrainiert`, `--schnelltest`) | Schritte 5 und 6 | `results/h5/gerlayqa/laeufe/`, `ergebnis_gerlayqa.md` |

Notebooks: `h5_bge_training_kaggle.ipynb` (Schritt 4 mit bge, 3 Saaten × 2 Richtungen), `h5_gerlayqa_kaggle.ipynb` (Schritte 5–7, 3 Saaten). `h5_bge_training.ipynb` ist die Colab-Fassung von Schritt 4.

## Trainingseinstellungen

- Verlust: binäre Kreuzentropie mit Gewicht für relevante Paare, AdamW, lineares Aufwärmen, Gradienten-Begrenzung.
- Variante 1: lr 2e-5, bis 3 Epochen (Wahl am zurückgehaltenen Teilprozess 2), Batch 16, max. 384 Token, Saaten 42/1/2.
- Variante 2: lr 2e-5, 1 Epoche, Batch 16, max. 512 Token, Fragen auf 800 Zeichen gekürzt, Saaten 42/1/2.
- Auf der T4: Mikro-Batches à 4 mit Gradientenakkumulation, fp16, Gradient-Checkpointing (DECISIONS 78).

Ergebnisse: `results/h5/training/ergebnis_mminilm.md`, `ergebnis_bge.md`, `results/h5/gerlayqa/ergebnis_gerlayqa.md`.
