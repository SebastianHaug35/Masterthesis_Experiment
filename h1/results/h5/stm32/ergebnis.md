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

## Runde 2, Kontrolllauf mMiniLM auf der CPU (775 Anweisungen, 8 525 Paare, Saat 42, alle 1 237 Abschnitte)

| Test | untrainiert | trainiert | Wilcoxon |
|---|---|---|---|
| 16 echte Schritte, MRR | 0,082 | 0,070 | p = 0,57 (MRR) |
| 16 echte Schritte, Rang der ersten Referenz (Median) | 96 | 24 | p = 0,011 (Rang, einseitig) |
| 16 echte Schritte, Referenz unter den ersten 50 | 0,50 | 0,69 | – |
| 42 erzeugte Tests, MRR | 0,417 | 0,454 | p = 0,29 |

Besser bei 10 von 16 Schritten (z. B. A02 564 → 39, A06 971 → 107, A09 866 → 82), schlechter bei den USART-Schritten,
die schon vorn standen (A14 7 → 22, A15 4 → 20). Die Rang-Auswertung ist NACH Sicht der Daten gewählt
(nachträglich); sie muss vor dem bge-Lauf festgelegt werden.

## Runde 2, bge-reranker-v2-m3 auf Kaggle (21./22.12.2026, eine T4, 8 525 Paare, 2 Epochen, alle 1 237 Abschnitte)

Entscheidende Kennzahl (DECISIONS 119, vor diesem Lauf festgelegt): Rang der ersten Referenz je Schritt, einseitiger Wilcoxon.

| Saat | echte Schritte: Median-Rang | besser / schlechter | p (Rang) | MRR | R@10 | erzeugte Tests: p (Rang) | MRR |
|---|---|---|---|---|---|---|---|
| untrainiert | 16 | – | – | 0,277 | 0,38 | – | 0,547 |
| 42 | 10 | 9 / 4 | 0,017 | 0,272 | 0,53 | 0,22 | 0,543 |
| 1 | 7,5 | 8 / 3 | 0,016 | 0,289 | 0,53 | 0,15 | 0,616 |
| 2 | 6,5 | 10 / 3 | 0,004 | 0,254 | 0,66 | 0,028 | 0,625 |

Ergebnis: In allen drei Saaten rückt die richtige Stelle signifikant nach vorn (p < 0,05), der Anteil der Schritte mit
Referenz unter den ersten 10 steigt von 0,38 auf 0,53–0,66. Der MRR ändert sich kaum, weil Schritte, die untrainiert
schon auf Rang 1–5 standen, teils etwas zurückfallen (z. B. A12 3 → 28, A13 2 → 14 in Saat 42), während weit hinten
stehende stark aufholen (A05 238 → 29, A07 25 → 4, A10 57 → 16).

## Hinweis zu den Recall-Kennzahlen (23.12.2026)

- `r10` in den Lauf-JSONs und in allen bisherigen Tabellen = Anteil der Referenzabschnitte eines Schritts unter den ersten 10, gemittelt über die Schritte (16 Schritte: 0,38 → 0,53–0,66).
- Für den Vergleich mit H2 (Vorauswahl) zusätzlich: Anteil der Schritte, bei denen mindestens eine Referenz unter den ersten k steht (aus der Rangliste nachgerechnet). 16 Schritte, k = 10: 0,38 → 0,56 / 0,56 / 0,69; k = 20: 0,62 → 0,94 / 0,81 / 0,81 (Saaten 42 / 1 / 2).
- In der Thesis werden beide Kennzahlen getrennt benannt.
