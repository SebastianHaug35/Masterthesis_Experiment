# H5 Schritt 4 – bge-reranker-v2-m3 trainiert (Kaggle, 2× T4, 03.12.2026)

Code-Stand 244429b; je Lauf eine T4, Mikro-Batches à 4 (effektiv 16), fp16-Autocast, Gradient-Checkpointing,
lr 2e-5, bis 3 Epochen, Hold-out Teilprozess 2, Saaten 42/1/2. Kandidaten wie Basislinie A (multi-qa-mpnet, Top 100).
Die Ergebnisdateien gingen beim Neustart der Kaggle-Sitzung verloren; die Zahlen stammen aus der Notebook-Ausgabe,
die Sebastian in den Thread kopiert hat (Makro-Mittel je Task, P / R).

## Gleiche Ausgabemenge wie Sai (≈11 Absätze je Task)

| Richtung | Saat | gewählt (Epochen, Schwelle) | trainiert | untrainiert | Sai |
|---|---|---|---|---|---|
| Versicherung → Bank | 42 | 1, 0,10 | 0,15 / 0,34 | 0,19 / 0,45 | 0,13 / 0,24 |
| Versicherung → Bank | 1 | 1, 0,50 | 0,11 / 0,19 | 0,19 / 0,45 | |
| Versicherung → Bank | 2 | 3, 0,45 | 0,11 / 0,14 | 0,19 / 0,45 | |
| Bank → Versicherung | 42 | 2, 0,10 | 0,10 / 0,22 | 0,13 / 0,30 | 0,13 / 0,35 |
| Bank → Versicherung | 1 | 1, 0,45 | 0,11 / 0,26 | 0,13 / 0,30 | |
| Bank → Versicherung | 2 | 1, 0,20 | 0,11 / 0,26 | 0,13 / 0,30 | |

## Schwelle aus dem Hold-out (trainiert / untrainiert mit derselben Schwelle, P / R)

| Richtung | Saat 42 | Saat 1 | Saat 2 |
|---|---|---|---|
| Versicherung → Bank | 0,11/0,19 vs 0,12/0,08 | 0,04/0,01 vs 0,20/0,05 | 0,06/0,03 vs 0,20/0,05 |
| Bank → Versicherung | 0,17/0,11 vs 0,21/0,15 | 0,15/0,16 vs 0,26/0,09 | 0,17/0,19 vs 0,24/0,11 |

## Hold-out im Trainingsfall (bestes Makro-F1 je Epoche 1/2/3)
- Versicherung (TP 2): Saat 42 0,28/0,26/0,24 · Saat 1 0,22/0,22/0,20 · Saat 2 0,21/0,19/0,26
- Bank (TP 2): Saat 42 0,58/0,58/0,54 · Saat 1 0,53/0,45/0,48 · Saat 2 0,56/0,52/0,51

## Einordnung
- In allen 6 Läufen liegt das trainierte bge bei gleicher Ausgabemenge unter dem untrainierten bge (Recall
  0,14–0,34 statt 0,45 bzw. 0,22–0,26 statt 0,30). Gleiches Bild wie bei mMiniLM.
- Gegen Sais veröffentlichte Werte übertrifft nur Versicherung → Bank, Saat 42, die Schwelle (R 0,34 > 0,24).
  Das untrainierte bge liegt in unserem Nachbau dort aber schon bei 0,45; der Vorsprung gegenüber Sai kommt also
  aus dem Nachbau, nicht aus dem Training.
- H5 wird mit diesem Aufbau nicht gestützt. Die Bank-Hold-outs (F1 0,53–0,58) zeigen, dass innerhalb einer Branche
  gelernt wird; die Übertragung auf die andere Branche schadet.
