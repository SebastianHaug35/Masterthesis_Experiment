# Fall 1 – MVP-Plan für H1 bis H6

Stand: 15.12.2026. **Einzige aktuelle Priorität: einen vollständigen ersten Durchlauf für Fall 1 mit dem OpenAI-Modell `gpt-6-luna` dokumentieren.** Weitere Fälle, Modellvergleiche und Wiederholungen folgen erst danach.

## Ziel und Abgrenzung

Fall 1 ist das Berufungsverfahren. Für den ersten vollständigen Durchlauf werden vorhandene Phase-A-Ergebnisse wiederverwendet, nicht unnötig erneut berechnet. Fehlende Teile werden ergänzt. Die Ergebnisse sind eine vorläufige Fallstudie (n=1), keine statistisch abgesicherte Hypothesenentscheidung.

## Status und Restarbeiten

| Hypothese | Vorhandene Fall-1-Ergebnisse | Was für den MVP noch zu tun ist | Status |
|---|---|---|---|
| **H1 – Anwendbare Regelwerke** | Phase A, GPT-6 Luna, Konfiguration A, n=1: Recall **0,90**, Precision **0,69**. Der vorläufige Recall-Referenzwert 0,84 wird erreicht. | Vorhandenen Lauf und Referenzmenge prüfen; übersehene Norm (BeamtStG) und zusätzliche Regelwerke dokumentieren; Werkzeuglimit (9 Task-/Recherche-Limits) als Einschränkung ausweisen. Keine neue Modellrunde nötig, sofern der Lauf vollständig und reproduzierbar ist. | Vorhanden – prüfen und dokumentieren |
| **H2 – Zuordnung zu Tasks** | Phase A, GPT-6 Luna, Konfiguration B, n=1: Task-Recall **0,96**, Precision **0,34**. Ergänzend Konfiguration A: Task-Recall **0,92**. | Zusätzliche und falsch zugeordnete Funde stichprobenartig prüfen; niedrige Precision prominent ausweisen; festlegen, welche Konfiguration die Hypothese tatsächlich prüft (B ist die primäre, da die Regelwerke vorgegeben werden). | Vorhanden – Fehlerprüfung |
| **H3 – Fehlende Prozessschritte** | Phase A, GPT-6 Luna, n=1: F1 A **0,50**, F1 B **0,75**; A: Recall 0,45 / Precision 0,56; B: Recall 0,73 / Precision 0,78. | Die neun Referenzlücken und die Modellmeldungen abgleichen; Fehlmeldungen (insbesondere Falle/Kontrollschritt) prüfen; Konfiguration A als End-to-End-Wert und B als isolierte Stufe-2-Kontrolle klar trennen. | Vorhanden – Referenzabgleich |
| **H4 – Reihenfolge** | Phase A, GPT-6 Luna, n=1: **10/15** Präzedenzpaare erfüllt (PPSR 0,667); bedingt 1,00 bei 10 Paaren mit beiden Schritten. Phase B enthält zusätzlich einen Claude-Lauf mit 14/15 (0,933). | H4-Zuordnung der 15 Paare und die ausgegebene Reihenfolge manuell kontrollieren. Für den GPT-MVP PPSR verwenden; fehlende Schritte und Duplikate separat berichten. Keine Kendall-τ-Aussage. Den Schwellenwert erst nach methodischer Begründung festlegen. | Vorhanden – manuelle Prüfung nötig |
| **H5 – Fine-Tuning / Transfer** | Fall-1-Test mit drei Trainings-Seeds vorhanden: untrainiertes MRR **0,644**, trainierte Modelle **0,132–0,317**; Training verbessert GerLayQA-Validierung, verschlechtert aber den Transfer auf Fall 1. | Vorhandene Auswertung und Rohdaten/Checkpoints auf Reproduzierbarkeit prüfen; den negativen Transferbefund als vorläufiges Ergebnis übernehmen. Stichprobendifferenz klären: Ergebnisdatei nennt 34 Testschritte, die Thesis beschreibt an anderer Stelle 35 Schritte bzw. 34 mit Vorschriften. | Ergebnis vorhanden – Konsistenzprüfung |
| **H6 – Runtime Verification** | Implementierung, Fall-1-Eingaben und 40 Testaktionen (unzulässig/zulässig) sind im Code vorhanden. Noch kein dokumentierter Live-Lauf für Fall 1. | Phase A: ein GPT-6-Luna-Pilotlauf; Phase B: ein Claude-Opus-5.5-Vergleichslauf; Phase C: fünf unabhängige vollständige Läufe. Je Lauf werden Regeln erzeugt und die 40 Szenarien ausgeführt. Vor Phase C Kosten aus B auswerten und Budget freigeben. | **Vorbereitet – Live-Lauf noch nicht gestartet** |

## Konkrete Reihenfolge

1. **Daten sichern und prüfen:** Phase-A-Runs A, B und H4 vollständig öffnen; Rohantworten, Metadaten, Kosten und Auswertungen sichern.
2. **H1–H3 prüfen:** Referenztreffer, zusätzliche Funde, übersehene Einträge und Fehlmeldungen kontrollieren. Die bestehenden GPT-Läufe sind der erste Durchlauf; nicht ohne Grund neu starten.
3. **H4 prüfen:** `h4_zuordnung.csv` und die 15 Präzedenzpaare fachlich kontrollieren. PPSR berichten, nicht Kendall-τ.
4. **H5 übernehmen:** vorhandene drei Seeds und Fall-1-Transferwerte prüfen; 34/35-Schritte-Abweichung auflösen.
5. **H6 ausführen:** mit der Phase-A-Konfiguration und einem Lauf:
   ```bash
   docker compose run --rm ma-h1 python -m src.experiment \
     --config phasen/phase_a.yaml --fall fall1 --hypothese H6 --laeufe 1
   ```
   Vorher API-Key und verbleibendes Phase-A-Auftragsbudget prüfen. Falls das Laufbudget von 0,40 USD nicht reicht, Budgetgrenze nach Kostenschätzung gezielt anpassen – nicht stillschweigend abbrechen lassen.
6. **Fall-1-Ergebnismatrix erstellen:** pro Hypothese Modell, Konfiguration, Fall, n, Metrik, Wert, Referenz/Schwelle, Fehler und Einschränkungen eintragen.
7. **Thesis absichern:** Kapitel 5 für H1–H6 mit den Fall-1-Werten befüllen; jede Aussage als vorläufig kennzeichnen, wo nur ein Lauf oder ungeprüfte Ground Truth vorliegt.

## Nicht Teil dieser Priorität

- Wiederholung mit fünf Läufen/Seeds und statistische Absicherung
- Fall 2 (Sai et al.) sowie weitere Domänen/Fälle
- zusätzliche Modellvergleiche
- ColBERT-Implementierung
- umfangreiche Abstract-/Outlook-/Sprachpolitur

## ColBERT

ColBERT ist fachlich passend als Late-Interaction-Retrievalansatz für feingranulare Passage- bzw. Vorschriftenretrieval-Aufgaben. Es gehört **nicht** in den ersten Fall-1-MVP: H1 untersucht die Ermittlung anwendbarer Regelwerke, H5 den Transfer eines trainierten Rerankers. ColBERT kann später als Related-Work-Ergänzung und optionaler H5-Vergleich aufgenommen werden, sofern Datensatz, Kandidatenmenge und Laufzeit einen fairen Vergleich erlauben. Es darf den H6-Durchlauf und die Ergebnissicherung nicht verzögern.

## Wissenschaftliche Mindestregeln für den MVP

- Phase-A-Werte sind Pilot-/Vorabergebnisse, keine endgültige Hypothesenbestätigung.
- H1–H3 müssen Konfiguration A (End-to-End) und B (Stufe 2 bei vorgegebenen Regelwerken) auseinanderhalten.
- H4 ist eine Präzedenzpaar-Erfüllungsrate, keine Kendall-τ-Korrelation.
- H6 muss sowohl Sensitivität gegenüber unzulässigen Aktionen als auch Fehlblockierung zulässiger Aktionen berichten.
- Ungeprüfte Expertenreferenzen, fehlende Rohdaten und nicht reproduzierbare Ergebnisse ausdrücklich als Limitation kennzeichnen.


### H6-Phasen

Die Konfigurationen und der Ablauf sind in [PHASEN.md](PHASEN.md) dokumentiert. Phase A und B sind Pilot-/Vergleichsläufe und entscheiden keine Hypothese. Phase C sieht fünf unabhängige vollständige H6-Läufe vor. Ein H6-Lauf umfasst einen Regelerzeugungsdurchgang plus 40 simulierte Aktionsszenarien; die 40 Szenarien sind keine 40 unabhängigen Wiederholungen. Phase C bleibt budgetseitig gesperrt, bis die tatsächlichen Kosten aus Phase B bekannt sind.
