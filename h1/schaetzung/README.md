# SCHÄTZUNG – Platzhalterwerte für Kapitel 5 (keine Messwerte)

> **Alle Zahlen in diesem Ordner sind geschätzt.** Sie dienen nur dazu, Kapitel 5 (Results) der englischen Thesis
> vorzuformulieren, bevor Phase C (Claude Opus 5.5) gelaufen ist. Sie dürfen nicht als Ergebnis zitiert werden.
> Echte Ergebnisse liegen ausschließlich in `h1/results/` (z. B. `results/phase_c/`).

`python schaetzung/erzeuge.py` (im Ordner `h1/`) schreibt nach `schaetzung/ausgabe/`:

| Datei | Format wie | Inhalt |
| --- | --- | --- |
| `kennzahlen.csv` | `results/phase_c/kennzahlen.csv` (`src.phase_auswertung`) | Fall 1, H1–H3, je 5 Läufe Konfig. A und B |
| `zusammenfassung.md` | `results/phase_c/zusammenfassung.md` | Mittelwert und Spannweite je Kennzahl, dazu Fall 2 |
| `kennzahlen_fall2_sai.csv` | (noch kein Auswerteskript) | Fall 2 (Sai et al.), H2 Konfig. B, je 5 Läufe je Fallstudie |
| `experimente.json`, `experimente.md` | `results/phase_c/experimente.*` (`src.experiment_auswertung`) | H3 Fall 3/4, H4 Fall 1/3/4, H6 Fall 1/3/4 |

Jede run_id beginnt mit `SCHAETZUNG_`, das Modell heißt `SCHAETZUNG claude-opus-5-5`.

## Ableitung

Läufe wie in `phasen/phase_c.yaml`: je 5 Läufe für A, B, H3, H4; H6 Fall 1 fünf Läufe (PHASEN.md), Fall 3 und 4 je ein Lauf
(EXPERIMENTE.md). Referenz Fall 1 nach PR #18 (33 Schritte, 23 Tasks, 51 Soll-Zeilen, 10 Regelwerke, 11 Lückenzeilen).

| H | Bezugswerte | Annahme für die Schätzung |
| --- | --- | --- |
| H1 | Phase A (gpt-6-luna) 0,90 / Genauigkeit 0,69, BeamtStG übersehen | Opus findet BeamtStG in 3 von 5 Läufen → 0,96 (0,90–1,00), Genauigkeit 0,76 |
| H2 Fall 1 | Phase A B 0,96, Genauigkeit 0,34, Werkzeuglimit 30 oft erreicht | Limit 40, Opus gezielter → 0,95 (0,92–0,98), Genauigkeit 0,42 |
| H2 Fall 2 | Sai et al. GPT-4 0,69 / 0,77 | knapp darüber: 0,74 / 0,80 |
| H3 Fall 1 | Phase A F1 0,50 (A) / 0,75 (B), Falle gemeldet | 0,65 (A) / 0,81 (B), Falle in 2 von 5 Läufen |
| H3 Fall 3/4 | keine | RM0090 gut dokumentiert → 0,79; PEI/LIP seltener → 0,63 |
| H4 | Phase B (Opus, Fall 1) 14/15 = 0,93 | Fall 1 0,96, Fall 3 0,95, Fall 4 0,91 |
| H6 | AgentSpec 0,71 (erzeugte Regeln), C-Trace 0 falsch blockiert | Fall 1 0,88 (Feldregeln 0,75, Declare 0,97), 0,10 falsch blockiert; Fall 3 0,97; Fall 4 0,90 |
| H5 | echt (Commit 0666213, gerlayqa) | nicht geschätzt |
| Kosten | Phase B ≈ 9 USD je A/B-Lauf | A/B ≈ 9 USD, H3 2 USD, H4 0,4 USD, H6 3–4 USD je Lauf |

Die Feldregel-/Declare-Aufteilung bei H6 folgt aus den Referenzregeln: Fall 1 U2, U6, U7, U10 Feldregel, Rest Declare;
Fall 3 U2, U4, U6, U7, U9 Feldregel; Fall 4 U3, U4, U6, U7 Feldregel.

## In der Thesis

Jeder geschätzte Wert steht in `thesis/latex_en/chapters/05_results.tex` als `\est{…}`, jeder davon abhängige Satz in
`\begin{estimated} … \end{estimated}`. Beides erscheint im PDF farbig mit „EST“. Mit `\finalversiontrue` in
`thesis/latex_en/preamble.tex` bricht der Build ab, solange noch eine Schätzung im Text steht.
