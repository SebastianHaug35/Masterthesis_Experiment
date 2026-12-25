# H5a-Zusatz: GerLayQA → 23 Tasks von Fall 1 (endgültig, Kaggle 23.12.2026)

Beschreibend (DECISIONS 129); die Entscheidung zu H5a (34 Schritte, MRR) bleibt. 22 der 23 Tasks haben eine Referenz (Soll-Liste, typ zuordnung). Rangfolge über 1 169 Normen, Wert einer Norm = höchster Wert ihrer Absätze.

- Recall@k = Anteil der Referenznormen eines Tasks unter den ersten k, gemittelt über die Tasks.
- Treffer@k = Anteil der Tasks mit mindestens einer Referenznorm unter den ersten k (Kennzahl für die Vorauswahl).

| Kennzahl | untrainiert | Saat 42 | Saat 1 | Saat 2 |
|---|---|---|---|---|
| GerLayQA-Val-MRR | 0.547 | 0.955 | 0.962 | 0.950 |
| recall@10 | 0.462 | 0.129 | 0.136 | 0.129 |
| recall@20 | 0.500 | 0.250 | 0.265 | 0.235 |
| treffer@10 | 0.545 | 0.227 | 0.227 | 0.227 |
| treffer@20 | 0.591 | 0.409 | 0.409 | 0.318 |
| mrr | 0.557 | 0.129 | 0.093 | 0.136 |
| rang_erste | 89.000 | 96.273 | 130.227 | 120.455 |
| p einseitig (MRR, trainiert besser) | – | 0.995 | 0.997 | 0.996 |

Zum Vergleich mit H5b (gleiche Regel, nur beschreibend): Median-Rang der ersten Referenz untrainiert 1, trainiert (Median über Saaten) 56.5; besser 6, gleich 1, schlechter 15; einseitiger Wilcoxon p = 0.939.

Befund: Wie auf den 34 Schritten verschlechtert das Training auf GerLayQA die Vorauswahl auf den 23 Tasks in allen drei Saaten deutlich (Treffer@10 0,55 → 0,23).

## Rang der ersten Referenz je Task

| Task | untrainiert | Saat 42 | Saat 1 | Saat 2 |
|---|---|---|---|---|
| T1.1 | 1 | 74 | 104 | 34 |
| T1.2 | 1 | 76 | 102 | 94 |
| T1.3 | 1 | 16 | 18 | 15 |
| T1.4 | 1 | 15 | 85 | 31 |
| T2.1 | 38 | 7 | 18 | 6 |
| T2.2 | 26 | 98 | 108 | 67 |
| T2.3 | 24 | 12 | 7 | 5 |
| T3.1 | 32 | 59 | 69 | 44 |
| T3.2 | 15 | 46 | 72 | 54 |
| T3.3 | 314 | 502 | 671 | 686 |
| T3.4 | 292 | 129 | 15 | 290 |
| T4.1 | 1 | 511 | 688 | 594 |
| T4.2 | 1081 | 287 | 288 | 370 |
| T4.3 | 100 | 11 | 6 | 46 |
| T5.1 | 1 | 117 | 272 | 145 |
| T5.2 | 1 | 71 | 80 | 38 |
| T5.3 | 1 | 10 | 9 | 4 |
| T6.1 | 1 | 33 | 72 | 23 |
| T6.2 | 1 | 33 | 165 | 84 |
| T6.3 | 1 | 1 | 4 | 1 |
| T7.2 | 24 | 1 | 1 | 1 |
| T7.3 | 1 | 9 | 11 | 18 |
