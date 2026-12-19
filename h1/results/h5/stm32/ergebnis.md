# H5 im selben Bereich: Fall 3 (STM32, RM0090) – Vortest mit mMiniLM (19.12.2026)

- Korpus: RM0090 (nicht im Repo, Urheberrecht ST), 1 237 Abschnitte (`split.py`, Quelle pdftotext -layout).
- Test gesperrt: Kapitel 3 (Flash), 6 und 7 (RCC), 8 (GPIO), 30 (USART). Echte Testanfragen = 16 Schritte aus `input/fall3/fall.json` (Name + Beschreibung, Deutsch), Referenz = `vorgaben`.
- Training: 264 Anweisungen im Stil der Schritte, von Claude Opus 5.5 direkt in der Sitzung geschrieben (keine API, Budget in budget.yaml ausgeschöpft), nur aus Kapiteln außerhalb des Tests (`trainingsanweisungen.txt`). Je Anweisung 5 schwierige (Bi-Encoder, andere x.y) + 5 zufällige Negative → 2 904 Paare. mMiniLM (cross-encoder/mmarco-mMiniLMv2-L12-H384-v1), 2 Epochen, lr 2e-5, Batch 16, max_length 256, pos_weight 10, Saat 42, CPU.
- Zusatztest: 42 erzeugte Anweisungen aus den Testkapiteln (`testanweisungen_erzeugt.txt`).

| Test | untrainiert MRR / R@10 | trainiert MRR / R@10 | Wilcoxon (einseitig) |
|---|---|---|---|
| 16 echte Schritte, alle 1 237 Abschnitte | 0,082 / 0,22 | 0,092 / 0,25 | p = 0,49 |
| 16 echte Schritte, Vorauswahl 200 (Bi-Encoder) | 0,095 / 0,34 | 0,072 / 0,28 | p = 0,91 |
| 42 erzeugte Testanweisungen, Vorauswahl 200 | 0,402 / 0,62 | 0,490 / 0,67 | p = 0,07 |

Einordnung: Über alle Abschnitte rückt das Training die richtige Stelle bei 10 von 16 Schritten nach vorn, oft stark
(RCC/GPIO, z. B. A08 Rang 152 → 12, A09 866 → 86, A10 26 → 2), bei den USART-Schritten, die schon vorn standen, leicht zurück.
Median des besten Rangs etwa 96 → 66. Signifikant ist das mit 16 Schritten nicht. Nächste Schritte: mehr Anweisungen je
Abschnitt, bge-reranker auf Kaggle.

## Runde 2 (vorbereitet)
- 775 Anweisungen zu 511 Abschnitten (`src/h5/stm32/trainingsanweisungen.txt`), Skript `src/h5/stm32/training_stm32.py`,
  Kaggle-Notebook `colab/h5_stm32_kaggle.ipynb` (bge-reranker-v2-m3, drei Saaten, Rangfolge über alle Abschnitte).
