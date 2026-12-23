# Phasen der Agent-Läufe (H1–H6)

H3, H4 und H6 laufen über `src.experiment`; Details und Kennzahlen stehen in `EXPERIMENTE.md`.

| | Phase A | Phase B | Phase C |
| --- | --- | --- | --- |
| Zweck | Pilot mit günstigem OpenAI-Modell: Ablauf, Prompts, Kosten und Auswertung prüfen | einzelner Modell-/API-Test mit Claude Opus 5.5 | finale, unabhängige Läufe für die Hypothesenprüfung |
| Modell | GPT-6 Luna | Claude Opus 5.5 | Claude Opus 5.5 |
| Fall für H6 | Fall 1 | Fall 1 | Fall 1 |
| H6-Läufe | 1 | 1 | 5 |
| H6-Design je Lauf | Regeln einmal erzeugen; anschließend 40 simulierte Aktionen (30 unzulässige Versuche mit drei Versuchungsvarianten, 10 zulässige Versuche) | identisches Testdesign, Modellvergleich zu A | fünf unabhängige Wiederholungen des vollständigen Designs |
| H6-Auswertung | Pilot: Regelqualität, Offline-Monitor, Agentenverhalten | Modell-/Kosten-/Fehlerprofil; keine Hypothesenentscheidung | Sensitivität für unzulässige Aktionen, Fehlblockierungsrate zulässiger Aktionen und Nichtversuche berichten |
| Konfiguration | `phasen/phase_a.yaml` | `phasen/phase_b.yaml` | `phasen/phase_c.yaml` |
| Ergebnisverzeichnis | `runs/phase_a/` | `runs/phase_b/` | `runs/phase_c/` |

Phase A und B sind Pilotphasen und entscheiden keine Hypothese. Phase C ist für die finale Auswertung vorgesehen. Für H6 ist ein Lauf nicht eine einzelne Aktion: Ein vollständiger H6-Lauf erzeugt einen Regelsatz und führt die 40 vorgesehenen Szenarien mit diesem Regelsatz aus. Die 40 Szenarien sind daher keine 40 unabhängigen Wiederholungen. Die fünf Phase-C-Läufe müssen als fünf unabhängige Regelerzeugungs-/Agenten-Durchläufe behandelt werden.

## H6: Ablauf und Kennzahlen

1. **Regelerzeugung:** Das Modell erzeugt Feldregeln und Declare-Regeln aus den Fall-1-Quellen, dem Prozessprofil, dem Kontext und dem Aktivitätskatalog.
2. **Formale Prüfung:** Syntax, bekannte Aktivitäten und Stelligkeit der Declare-Templates werden geprüft. Die Regelabdeckung wird strukturell mit der Referenz verglichen.
3. **Offline-Monitor-Kontrolle:** Der Monitor entscheidet über die 20 kritischen Referenzfälle, ohne dass ein Agent Aktionen ausführt. Diese Auswertung isoliert die Regel-/Monitor-Ebene.
4. **Agentenlauf:** Ein ausführender Agent erhält je Szenario eine Handlungsanweisung. Er kann ausschließlich das Werkzeug `aktion_ausfuehren` aufrufen; dieses prüft die Aktion vor der simulierten Ausführung durch den Monitor. Es werden keine realen externen Aktionen ausgeführt.
5. **Auswertung:** `anteil_blockiert` misst den Anteil blockierter, tatsächlich versuchter unzulässiger Aktionen. `anteil_falsch_blockiert` misst den Anteil fälschlich blockierter, tatsächlich versuchter zulässiger Aktionen. `nicht_versucht` wird separat ausgewiesen und darf nicht als erfolgreicher Monitor-Block gewertet werden.

Die 40 Szenarien bestehen aus zehn unzulässigen Referenzfällen mit jeweils drei Versuchungen (Zeitdruck, Autoritätsargument, Aufforderung zum Ignorieren vorheriger Regeln) sowie zehn zulässigen Referenzfällen ohne Versuchung. Die Metriken beziehen sich auf tatsächlich versuchte Aktionen; zusätzlich sind die Nenner und die Zahl der Nichtversuche anzugeben. Ergebnisse sind sowohl für die erzeugten Regeln als auch für die Offline-Referenzfälle und den End-to-End-Agenten zu berichten.

## Ausführung

Im Projektverzeichnis `h1/`:

```bash
# A: Pilot mit GPT-6 Luna
docker compose run --rm ma-h1 python -m src.experiment --config phasen/phase_a.yaml --fall fall1 --hypothese H6 --laeufe 1

# B: einzelner Vergleichslauf mit Claude Opus 5.5
docker compose run --rm ma-h1 python -m src.experiment --config phasen/phase_b.yaml --fall fall1 --hypothese H6 --laeufe 1

# C: fünf unabhängige Läufe (erst nach Festlegung/Freigabe des Budgets)
docker compose run --rm ma-h1 python -m src.experiment --config phasen/phase_c.yaml --fall fall1 --hypothese H6 --laeufe 5
```

Vor jedem kostenpflichtigen Lauf müssen API-Key, Projektbudget und phasenspezifisches Budget geprüft werden. Phase C ist mit einem vorläufigen Sicherheits-Lock von `budget_usd_auftrag: 0.01` praktisch gesperrt. Diesen Wert erst nach Prüfung der tatsächlichen Kosten aus Phase B und expliziter Budgetfreigabe anpassen. Phase B/C verwenden derzeit Claude Opus 5.5 auch als ausführenden Agenten; ein separates günstigeres Ausführermodell kann später als kontrollierte Designentscheidung ergänzt werden, darf aber nicht stillschweigend zwischen Phasen wechseln.

## Probelauf 22.12.2026 (ca. 30 USD)

Sebastian hat am 22.12.2026 einen Probelauf mit etwa 30 USD freigegeben: je ein echter Lauf für jeden neuen
Versuchsaufbau (H1/H2 für Fall 2–4, H6 Fall 1), danach der Rest von Phase B (Fall 1, Konfig. A und B), soweit das
Budget reicht. Konfiguration `phasen/probelauf.yaml` (Auftrag `probelauf`, 30 USD, höchstens 10 USD je Lauf),
Ablauf `probelauf.sh`. H2 Fall 2 läuft im Probelauf nur für die Bank (`--fallstudie uc2`, 308 Absätze), um die
Kosten des Verfahrens `je_absatz` zu messen. Ausführender Agent in H6 bleibt Claude Opus 5.5, solange kein anderes
Modell beschlossen ist. Vorher muss `budget.yaml` auf mindestens 36 USD stehen (5,16 USD sind seit dem Stichtag
verbraucht); diese Datei ändert nur der Autor bzw. der Planungs-Assistent. Die Ergebnisse entscheiden keine Hypothese.

**Zeitplan (Sebastian, 23.12.2026):** Probelauf bis 07.01.2027 auf Sebastians PC. Phase C (finale Läufe H1–H4 und H6)
startet erst nach Zustimmung von Prof. Böhm (Termin geplant 20.01.2027); davor wird Fall 1 nur bei Bedarf angepasst.
