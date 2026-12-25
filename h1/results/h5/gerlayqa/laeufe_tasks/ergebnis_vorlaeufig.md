# H5a-Zusatz: GerLayQA → 23 Tasks von Fall 1 (vorläufig, aus dem Kaggle-Log vom 25.12.2026)

Quelle: von Sebastian kopierte Log-Ausgabe (Notebook colab/h5a_tasks_kaggle.ipynb). Saat 42 und die Ränge je Task fehlen noch (Zip ausstehend). 22 der 23 Tasks haben eine Referenz. Beschreibend (DECISIONS 129), die Entscheidung zu H5a bleibt.

| Kennzahl | untrainiert | Saat 1 | Saat 2 |
|---|---|---|---|
| GerLayQA-Val-MRR | 0,547 | 0,962 | 0,950 |
| Recall@10 (Anteil der Referenznormen) | 0,462 | 0,136 | 0,129 |
| Recall@20 | 0,500 | 0,265 | 0,235 |
| Treffer@10 (mind. eine Referenz unter den ersten 10) | 0,545 | 0,227 | 0,227 |
| Treffer@20 | 0,591 | 0,409 | 0,318 |
| MRR | 0,557 | 0,093 | 0,136 |
| Rang der ersten Referenz (Mittel) | 89,0 | 130,2 | 120,5 |
| besser/schlechter (MRR), p einseitig | – | 6/16, 0,997 | 6/15, 0,996 |

Zuordnung der Saaten: Der erste Block im Log steht vor „[bge-reranker-v2-m3__s2] Training“ und ist nach der Reihenfolge im Notebook Saat 1.

Befund: Wie auf den 34 Schritten verschlechtert das Training auf GerLayQA die Vorauswahl auf den Tasks von Fall 1 deutlich (Treffer@10 0,55 → 0,23).
