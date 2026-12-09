# Auswertung Phase A

> Automatisch erzeugt von `python -m src.phase_auswertung`. Phase A ist ein Testdurchlauf mit einem günstigen Modell und entscheidet keine Hypothese.

Läufe: 3 (A: 1, B: 1, H4: 1), Modell: gpt-6-luna, geschätzte Kosten zusammen: 0.32 USD

| Kennzahl | Konfig. | n | Mittelwert | Spannweite | Schwelle (Phase B) |
| --- | --- | --- | --- | --- | --- |
| H1 Trefferquote Regelwerke | A | 1 | 0,90 | 0,90–0,90 | ≥ 0,84 (Etezadi et al.) |
| H1 Genauigkeit Regelwerke | A | 1 | 0,69 | 0,69–0,69 |  |
| H2 Trefferquote Task-Ebene | B | 1 | 0,96 | 0,96–0,96 | ≥ 0,69 (Sai et al. (GPT-4, Task-Ebene)) |
| H2 Trefferquote Task-Ebene (ergänzend) | A | 1 | 0,92 | 0,92–0,92 |  |
| H2 Trefferquote Task-Ebene mit Absatz | B | 1 | 0,96 | 0,96–0,96 |  |
| H2 Trefferquote Teilprozess-Ebene | B | 1 | 0,96 | 0,96–0,96 |  |
| H2 Trefferquote Prozess-Ebene | B | 1 | 1,00 | 1,00–1,00 |  |
| H2 Genauigkeit Task-Ebene | B | 1 | 0,34 | 0,34–0,34 |  |
| H3 F1 fehlende Schritte | A | 1 | 0,50 | 0,50–0,50 | ≥ 0,38 (Grohs et al.) |
| H3 F1 fehlende Schritte | B | 1 | 0,75 | 0,75–0,75 | ≥ 0,38 (Grohs et al.) |
| H3 Trefferquote fehlende Schritte | A | 1 | 0,45 | 0,45–0,45 |  |
| H3 Genauigkeit der Meldungen | A | 1 | 0,56 | 0,56–0,56 |  |
| H3 Fehlmeldungen | A | 1 | 4,00 | 4,00–4,00 |  |
| H3 davon Kontrollschritt | A | 1 | 0,00 | 0,00–0,00 |  |
| H3 davon Falle | A | 1 | 1,00 | 1,00–1,00 |  |
| Falle als Zuordnung genannt | A | 1 | 0,00 | 0,00–0,00 |  |
| Erfundene Normen (automatisch geprüft) | A | 1 | 0,00 | 0,00–0,00 |  |
| Erfundene Normen (automatisch geprüft) | B | 1 | 0,00 | 0,00–0,00 |  |
| H4 strenger Wert | H4 | 1 | 0,67 | 0,67–0,67 | ≥ 0,93 (Kourani et al.) |
| H4 bedingter Wert | H4 | 1 | 1,00 | 1,00–1,00 |  |

Je Lauf: `kennzahlen.csv`. Zusätzliche Funde (`manuell_pruefen`) in `funde_bewertet.csv` von Hand prüfen. H4: `h4_zuordnung.csv` im Laufordner ausfüllen und Auswertung erneut starten.
- H4 20261209-125514_H4_1: ausgewertet
