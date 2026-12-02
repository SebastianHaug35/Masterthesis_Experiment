# H5 Schritt 2: untrainierte Embedding-Basislinie nach Sai et al. (2024)

Stand: 02.12.2026. Code: `src/h5/basislinie.py`, Aufruf aus `h1/`: `python3 -m src.h5.basislinie`. Nur CPU, keine API-Aufrufe, keine Kosten. Entscheidungen: `DECISIONS.md` Nr. 63–69.

## 1. Was das Paper festlegt und was offen bleibt

Festgelegt (Sai et al., arXiv:2401.02986, Abschn. 3.2 und Tabelle 3, „BI-E.+CE“): Anfrage = Beschreibung des Tasks / Teilprozesses / Prozesses; Bi-Encoder (Kosinus) wählt Kandidaten vor, Cross-Encoder ordnet sie neu; Kennzahlen Accuracy, Präzision, Recall über das Urteil der Fachleute.

Offen: welche Modelle; wie viele Bi-Encoder-Kandidaten (top-k); nach welcher Regel die Rangliste abgeschnitten wird (feste Zahl, Schwelle o. Ä.); ob über alle Paare (gepoolt) oder je Anfrage (Makro) gemittelt wird. Alles davon ist hier als Variante gerechnet (`ergebnisse.csv`, 3 640 Zeilen).

Rückrechnung aus Sais P und R (`sai_abgeleitet.csv`): Sai gibt etwa das 1,9- bis 2,8-Fache der Gold-Anzahl aus, je Anfrage rund 11 Absätze (Task), 23–24 (Teilprozess) und 69 bzw. 112 (Prozess, je 22–23 % aller Absätze). Eine feste Zahl über alle Ebenen passt also nicht; eine Schwelle auf dem Cross-Encoder-Wert oder eine Menge proportional zur Gold-Anzahl passt besser.

## 2. Gerechnete Varianten

- Bi-Encoder: all-MiniLM-L6-v2, all-mpnet-base-v2, multi-qa-mpnet-base-cos-v1, paraphrase-multilingual-mpnet-base-v2; k_bi ∈ {32, 100, 200, alle}.
- Cross-Encoder: ms-marco-MiniLM-L-6-v2, mmarco-mMiniLMv2-L12-H384-v1 (beide alle Paare), BAAI/bge-reranker-v2-m3 (nur Top-100-Kandidaten, s. DECISIONS Nr. 67); dazu „ohne“ (nur Bi-Encoder).
- Abschneideregeln: feste Zahl je Anfrage (3–50), Schwelle auf dem Cross-Encoder-Wert (0,9–0,001); außerdem vier Vergleichsregeln mit Kenntnis der Gold-Anzahl bzw. von Sais Ausgabemenge (`k_gold`, `k_faktor`, `menge_sai`, `k_sai_je_anfrage`) – nicht einsetzbar, nur zum Einordnen.
- Nähe zu Sai: mittlere absolute Abweichung von P und R über 2 Fälle × 3 Ebenen (`naechste_konfigurationen.csv`, sortiert).

## 3. Nächstliegende Konfigurationen im Vergleich zu Sai

**A – ohne Kenntnis der Gold-Anzahl, am nächsten:** multi-qa-mpnet-base-cos-v1, k_bi = 100, bge-reranker-v2-m3, Schwelle 0,01. Mittlere Abweichung (Makro) 0,095; Task-Ebene allein 0,019.

| Fall | Ebene | Sai P / R | gepoolt P / R | Makro P / R | Accuracy (Sai) | Ausgabe |
|---|---|---|---|---|---|---|
| uc1 | task | 0,13 / 0,35 | 0,09 / 0,37 | 0,13 / 0,32 | 0,96 (0,97) | 572 |
| uc1 | teilprozess | 0,18 / 0,39 | 0,21 / 0,38 | 0,15 / 0,27 | 0,95 (0,95) | 136 |
| uc1 | prozess | 0,18 / 0,41 | 0,27 / 0,51 | 0,27 / 0,51 | 0,82 (0,75) | 91 |
| uc2 | task | 0,13 / 0,24 | 0,33 / 0,42 | 0,17 / 0,25 | 0,97 (0,97) | 139 |
| uc2 | teilprozess | 0,11 / 0,31 | 0,26 / 0,38 | 0,20 / 0,35 | 0,95 (0,94) | 88 |
| uc2 | prozess | 0,13 / 0,29 | 0,50 / 0,52 | 0,50 / 0,52 | 0,90 (0,74) | 32 |

**B – leichtgewichtig (Rechenzeit ≈ 7 min statt ≈ 55 min auf 4 CPU-Kernen):** multi-qa-mpnet-base-cos-v1, k_bi = 32, ms-marco-MiniLM-L-6-v2, Schwelle 0,001. Mittlere Abweichung (Makro) 0,099; Task 0,026.

| Fall | Ebene | Sai P / R | gepoolt P / R | Makro P / R | Accuracy (Sai) | Ausgabe |
|---|---|---|---|---|---|---|
| uc1 | task | 0,13 / 0,35 | 0,07 / 0,39 | 0,10 / 0,34 | 0,95 (0,97) | 715 |
| uc1 | teilprozess | 0,18 / 0,39 | 0,19 / 0,38 | 0,15 / 0,28 | 0,95 (0,95) | 144 |
| uc1 | prozess | 0,18 / 0,41 | 0,41 / 0,27 | 0,41 / 0,27 | 0,89 (0,75) | 32 |
| uc2 | task | 0,13 / 0,24 | 0,29 / 0,29 | 0,14 / 0,18 | 0,97 (0,97) | 110 |
| uc2 | teilprozess | 0,11 / 0,31 | 0,27 / 0,37 | 0,19 / 0,32 | 0,95 (0,94) | 83 |
| uc2 | prozess | 0,13 / 0,29 | 0,44 / 0,45 | 0,44 / 0,45 | 0,89 (0,74) | 32 |

**C – Ausgabemenge wie bei Sai (Vergleich, nutzt Sais Menge):** alle Absätze, mmarco-mMiniLMv2-L12-H384-v1, je Anfrage so viele Absätze wie Sai im Mittel ausgab (Task 12/11, Teilprozess 23/24, Prozess 112/69). Mittlere Abweichung (Makro) 0,082; Task 0,023. Am nächsten insgesamt ist mit 0,066 `k_faktor` (2,3 × Gold je Anfrage, multi-qa k_bi = 200, mmarco), das aber die Gold-Anzahl je Anfrage kennt.

| Fall | Ebene | Sai P / R | gepoolt P / R | Makro P / R | Accuracy (Sai) | Ausgabe |
|---|---|---|---|---|---|---|
| uc1 | task | 0,13 / 0,35 | 0,12 / 0,33 | 0,13 / 0,31 | 0,97 (0,97) | 372 |
| uc1 | teilprozess | 0,18 / 0,39 | 0,11 / 0,23 | 0,11 / 0,23 | 0,94 (0,95) | 161 |
| uc1 | prozess | 0,18 / 0,41 | 0,24 / 0,55 | 0,24 / 0,55 | 0,78 (0,75) | 112 |
| uc2 | task | 0,13 / 0,24 | 0,16 / 0,31 | 0,16 / 0,22 | 0,96 (0,97) | 209 |
| uc2 | teilprozess | 0,11 / 0,31 | 0,08 / 0,23 | 0,08 / 0,21 | 0,91 (0,94) | 168 |
| uc2 | prozess | 0,13 / 0,29 | 0,23 / 0,52 | 0,23 / 0,52 | 0,78 (0,74) | 69 |

Befund:
- Auf der **Task-Ebene** treffen mehrere Konfigurationen Sais Werte bis auf ±0,04 (Makro). Die Größenordnung (P ≈ 0,1–0,2, R ≈ 0,25–0,35) ist robust gegen die Modellwahl.
- Makro-Mittelung passt auf der Task-Ebene durchweg besser als gepoolt (gepoolt weicht bei Schwellenregeln stark ab, weil wenige Anfragen sehr viele Absätze bekommen). Vermutlich hat Sai je Anfrage gemittelt.
- Auf der **Prozessebene** (eine Anfrage, 487 bzw. 308 Absätze) liegen unsere Werte fast immer über Sais (P 0,22–0,50 statt 0,13–0,18). Bei gleicher Ausgabemenge (C) ist P 0,24/0,23 statt 0,18/0,13. Sais Prozesswerte lassen sich mit keiner der gerechneten Varianten gut treffen.
- Accuracy ist wegen der vielen nicht relevanten Paare wenig aussagekräftig (Varianten A–C: 0,78–0,97; Sai 0,74–0,97).

## 4. Kandidaten-Recall des Bi-Encoders (Obergrenze für den Recall nach dem Cross-Encoder, gepoolt)

| Bi-Encoder | k_bi | uc1 Task | uc2 Task | uc1 Teilpr. | uc2 Teilpr. | uc1 Prozess | uc2 Prozess |
|---|---|---|---|---|---|---|---|
| all-MiniLM-L6-v2 | 32 | 0,43 | 0,47 | 0,35 | 0,57 | 0,22 | 0,52 |
| all-MiniLM-L6-v2 | 100 | 0,58 | 0,88 | 0,59 | 0,93 | 0,53 | 1,00 |
| all-MiniLM-L6-v2 | 200 | 0,71 | 0,98 | 0,74 | 1,00 | 0,63 | 1,00 |
| all-mpnet-base-v2 | 32 | 0,44 | 0,65 | 0,38 | 0,57 | 0,29 | 0,52 |
| all-mpnet-base-v2 | 100 | 0,62 | 0,85 | 0,69 | 0,83 | 0,61 | 1,00 |
| all-mpnet-base-v2 | 200 | 0,71 | 0,98 | 0,74 | 1,00 | 0,71 | 1,00 |
| multi-qa-mpnet-base-cos-v1 | 32 | 0,44 | 0,53 | 0,46 | 0,50 | 0,27 | 0,45 |
| multi-qa-mpnet-base-cos-v1 | 100 | 0,64 | 0,79 | 0,69 | 0,80 | 0,53 | 0,90 |
| multi-qa-mpnet-base-cos-v1 | 200 | 0,80 | 0,95 | 0,85 | 1,00 | 0,76 | 1,00 |
| paraphrase-multilingual-mpnet-base-v2 | 32 | 0,35 | 0,65 | 0,28 | 0,58 | 0,18 | 0,68 |
| paraphrase-multilingual-mpnet-base-v2 | 100 | 0,49 | 0,94 | 0,58 | 0,92 | 0,43 | 0,97 |
| paraphrase-multilingual-mpnet-base-v2 | 200 | 0,68 | 1,00 | 0,73 | 0,98 | 0,69 | 1,00 |

Mit k_bi = 32 bleibt auf der Task-Ebene uc1 höchstens 44 % Recall erreichbar; Sais 0,35 liegt knapp darunter. Mit k_bi = 100 ist die Grenze 0,49–0,64 (uc1) bzw. 0,79–0,94 (uc2). Makro-Werte stehen in `kandidaten_recall.csv`.

## 5. Vorschlag für Sebastian (keine endgültige Wahl)

Als untrainierte Basislinie für H5 schlage ich **A** vor (multi-qa-mpnet-base-cos-v1 → top-100 → bge-reranker-v2-m3, Schwelle 0,01, Makro-Mittel): ohne Kenntnis der Gold-Anzahl am nächsten an Sai, auf der Task-Ebene praktisch gleich (uc1 0,13/0,32 vs. 0,13/0,35; uc2 0,17/0,25 vs. 0,13/0,24), und der Cross-Encoder ist mehrsprachig, also auch für deutsche Texte später brauchbar. Wenn Rechenzeit wichtiger ist, ist **B** fast gleich nah. Zu entscheiden ist außerdem, ob die Arbeit Sais Werte (aus Tabelle 3) oder unsere nachgerechneten Werte als Vergleichsgröße für den trainierten Cross-Encoder nimmt; ich empfehle, beide zu nennen und den Vergleich mit dem trainierten Modell auf denselben Datenschnitt mit unserer Basislinie zu stützen.

## 6. Dateien

- `ergebnisse.csv` – alle Varianten mit TP/FP/FN, Accuracy, P/R/F1 gepoolt und Makro, Sais Werte
- `naechste_konfigurationen.csv` – Konfigurationen nach Abstand zu Sai
- `kandidaten_recall.csv` – Recall der Bi-Encoder-Kandidaten
- `sai_abgeleitet.csv` – aus Sais P/R zurückgerechnete Ausgabemengen
- `werte/` – zwischengespeicherte Bi-/Cross-Encoder-Werte (`*.npz`), Modellrevisionen und Rechenzeiten (`modelle.json`), Umgebung (`umgebung.json`), gesperrte Downloads (`fehler.json`, leer)
