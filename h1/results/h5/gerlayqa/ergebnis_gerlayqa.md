# H5 Variante 2: bge-reranker-v2-m3 auf GerLayQA trainiert, auf Fall 1 getestet

Stand 06.12.2026. Läufe auf Kaggle (T4), Werte aus der kopierten Kaggle-Ausgabe (DECISIONS 86).

## Aufbau (kurz)

- Training: 6 000 GerLayQA-Fragen (BGB-Laienfragen), 1 Epoche, lr 2e-5, Batch 16, max. 512 Token, drei Saaten.
- Test: 34 Schritte von Fall 1 mit Referenz, je Schritt Rangfolge über 1 169 Normen (Wert einer Norm = höchster Wert ihrer Absätze).
- Vergleich: trainiert vs. untrainiert, Wilcoxon-Test einseitig (trainiert besser) auf dem Reziprokrang je Schritt.

## Ergebnis

| Modell | Val-MRR GerLayQA | Recall@5 | Recall@10 | Recall@20 | MRR Fall 1 | besser/schlechter (MRR) | p |
|---|---|---|---|---|---|---|---|
| untrainiert | 0,547 | 0,598 | 0,632 | 0,672 | 0,644 | – | – |
| trainiert s42 | 0,954 | 0,250 | 0,348 | 0,382 | 0,212 | 8/23 | 1,000 |
| trainiert s1 | 0,962 | 0,162 | 0,275 | 0,348 | 0,132 | – | – |
| trainiert s2 | 0,956 | 0,289 | 0,377 | 0,412 | 0,317 | 9/18 | 0,998 |

Bezug: untrainierter Bi-Encoder Recall@10 0,35, MRR 0,27.

## Deutung

Das Training lernt GerLayQA fast vollständig (Val-MRR 0,55 → 0,96), verschlechtert aber die Zuordnung auf Fall 1 in allen drei Läufen deutlich (MRR 0,64 → 0,13–0,32). Fall 1 betrifft öffentliches Recht (BayHIG, SGB IX, DSGVO, KI-Verordnung), GerLayQA nur das BGB und den Stil von Laienfragen. Das Modell passt sich an Rechtsgebiet und Fragestil an und fällt auf Fall 1 etwa auf das Niveau des Bi-Encoders zurück.

**H5 ist auch in dieser Variante nicht gestützt.** Zusammen mit Variante 1 (Sai, branchenübergreifend, `../training/ergebnis_bge.md`) gilt: Training auf fremden Daten hilft nur innerhalb desselben Gebiets und schadet beim Übertrag.
