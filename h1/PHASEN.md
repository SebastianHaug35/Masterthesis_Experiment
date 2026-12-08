# Phasen der Agent-Läufe (H1–H4)

| | Phase A | Phase B |
| --- | --- | --- |
| Zweck | Testdurchlauf: Ablauf, Eingaben, Prompts, Kosten und Auswertung prüfen; Einstellungen für Phase B festlegen | finale Läufe der Thesis, entscheiden die Hypothesen |
| Modell | günstiges OpenAI-Modell, Standard `gpt-6-luna` (austauschbar) | Claude Opus 5.5 (`claude-opus-5-5`) |
| Fall | Fall 1 (Berufungsverfahren) | Fall 1 (Hypothesen), Fälle 2/3 explorativ, Fall 4 nur H2 |
| Läufe | je Konfiguration 1 (A, B, H4), bei Bedarf mehr | je Kombination 5, zusammen 40 |
| Konfiguration | `phasen/phase_a.yaml` | `phasen/phase_b.yaml` (noch nicht lauffähig) |
| Läufe liegen in | `runs/phase_a/` | `runs/phase_b/` |
| Ergebnisse in | `results/phase_a/` | `results/phase_b/` |
| Kosten in `kosten/verbrauch.csv` | Spalte `auftrag` = `phase_a` | `phase_b` |
| In der Thesis | offen (Entscheidung Sebastian) | Kapitel 6 |

Phase-A-Ergebnisse entscheiden **keine** Hypothese. Sie zeigen nur, ob alles läuft, was ein Lauf kostet und wo der Agent
an Grenzen stößt (z. B. Werkzeuglimit). Die alten Läufe v1–v3 (`runs/`, `config.yaml`, WiMi-Stelle) bleiben unverändert.

## Was in Phase A geprüft wird

| Hypothese | Lauf | Kennzahl (Thesis 4.x) | Schwelle für Phase B |
| --- | --- | --- | --- |
| H1 Regelwerke | Konfig. A, Stufe 1 | Trefferquote der Regelwerke (10 in der Referenz) | ≥ 0,84 (Etezadi et al.) |
| H2 Zuordnung | Konfig. B (A ergänzend), Stufe 2 | Trefferquote auf Task-Ebene (25 Zeilen der Art Zuordnung), dazu Teilprozess- und Prozess-Ebene | ≥ 0,69 (Sai et al.) |
| H3 fehlende Schritte | Konfig. A und B, Stufe 2 | F1 aus erkannten fehlenden Schritten (11 Zeilen) und Fehlmeldungen (inkl. Kontrollschritt und Falle) | ≥ 0,38 (Grohs et al.) |
| H4 Reihenfolge | Konfig. H4, Prozessentwurf ohne Vorlage | strenger Wert über 15 Reihenfolge-Paare | ≥ 0,93 (Kourani et al.) |

## Eingaben Fall 1

`input/fall1/` wird aus der Thesis erzeugt (eine Quelle für Thesis und Experiment):

```
python -m src.fall1_eingabe            # schreibt input/fall1/
python -m src.fall1_eingabe --pruefen  # meldet, ob input/fall1/ zum aktuellen Thesis-Stand passt
```

Quelle: `thesis/latex/appendix/anhang_a_fall1_berufung.tex` (Profil, Kurzbeschreibung) und `anhang_a_fall1_ablauf.tex`
(Ablauf, Vorschriften, „Erst nach“). Nach jeder Änderung der Ablauftabelle (z. B. nach der Prüfung durch Prof. Böhm)
neu erzeugen. Inhalt:

| Datei | Inhalt |
| --- | --- |
| `firmenprofil.json` | Profil aus Tabelle `tab:fall1_profil` |
| `prozess.json` | 7 Teilprozesse, 25 Tasks mit Name und Beschreibung; die 10 Schritte „fehlt“ sind nicht enthalten |
| `soll_liste.csv` | Referenz: 25 Zuordnung (B), 11 fehlender Schritt (L), 14 neutral (N), 1 Falle (F); Spalte `kontrolle` = Kontrollschritt |
| `reihenfolge_paare.csv` | 15 Paare „A vor B“ aus der Spalte „Erst nach“ |
| `aufgabe_h4.txt` | Aufgabe für den Prozessentwurf |

## Ablauf Phase A

Voraussetzung: `.env` mit `OPENAI_API_KEY` (siehe `README.md`). Ohne Key läuft nur der Trockenlauf.

```
cd h1
docker compose build

# 1. Trockenlauf ohne API (kostenlos): prüft Eingaben, Prompts, Ablage und Auswertung
docker compose run --rm ma-h1 python -m src.run --config phasen/phase_a.yaml --konfig A --trocken
docker compose run --rm ma-h1 python -m src.run --config phasen/phase_a.yaml --konfig B --trocken
docker compose run --rm ma-h1 python -m src.run --config phasen/phase_a.yaml --konfig H4 --trocken
docker compose run --rm ma-h1 python -m src.phase_auswertung --config phasen/phase_a.yaml --trocken
#    -> alle Kennzahlen 1,00 (der Trockenlauf antwortet mit der Referenz); Prompts unter runs/phase_a_trocken/*/raw/

# 2. Echte Läufe (kostenpflichtig, geschätzt zusammen unter 0,50 USD mit gpt-6-luna)
docker compose run --rm ma-h1 python -m src.run --config phasen/phase_a.yaml --konfig A
docker compose run --rm ma-h1 python -m src.run --config phasen/phase_a.yaml --konfig B
docker compose run --rm ma-h1 python -m src.run --config phasen/phase_a.yaml --konfig H4

# 3. H4 von Hand zuordnen: runs/phase_a/<lauf>_H4_1/h4_zuordnung.csv
#    je Paar in entwurf_a / entwurf_b die Task-Kennungen aus entwurf.md eintragen (mehrere mit |, leer = fehlt)

# 4. Auswertung
docker compose run --rm ma-h1 python -m src.phase_auswertung --config phasen/phase_a.yaml
```

Ohne Docker geht dasselbe mit `python -m ...` im Ordner `h1/` (Pakete aus `requirements.txt`).

## Modell wechseln

In `phasen/phase_a.yaml` `model` und `preise` gemeinsam ändern, sonst stimmt die Budgetprüfung nicht. Preise am
08.12.2026 (USD je 1 Mio. Tokens, Eingabe / Cache / Ausgabe):

| Modell | Eingabe | Cache | Ausgabe | geschätzt je Lauf A (25 Tasks) |
| --- | --- | --- | --- | --- |
| `gpt-6-luna` (Standard) | 0,10 | 0,01 | 0,50 | ca. 0,10–0,20 USD |
| `gpt-6.1-terra` | 1,00 | 0,05 | 5,00 | ca. 1–2 USD (dann `budget_usd_lauf` und `budget_usd_auftrag` erhöhen) |

Schätzung aus den v3-Läufen (19 Tasks, 15 Werkzeugaufrufe je Task: 0,04–0,06 USD mit `gpt-6-luna`), hochgerechnet auf
25 Tasks und 30 Werkzeugaufrufe je Task.

## Kostenkontrolle

Wie bisher (CLAUDE.md): vor jedem API-Aufruf Prüfung gegen `../budget.yaml` (5 USD seit 21.10.2026, davon ca. 0,51 USD
verbraucht) und gegen `budget_usd_lauf`/`budget_usd_auftrag` aus `phasen/phase_a.yaml`; jeder Aufruf wird in
`kosten/verbrauch.csv` mit `auftrag = phase_a` protokolliert.

## Was nach Phase A für Phase B zu tun ist

- Client für die Anthropic-API (Messages API mit Werkzeugen, gleiche Werkzeuge und Schemas), Preise und Budget in
  `phasen/phase_b.yaml`; `budget.yaml` reicht für Phase B nicht (Planungs-Assistent).
- Einstellungen aus Phase A übernehmen: Werkzeuglimit je Task, Denkaufwand, Parallelität.
- Fälle 2 und 3 als `input/fall2/`, `input/fall3/` aus den Ablauftabellen erzeugen; Fall 4 (Sai, nur H2) mit eigenem
  Werkzeug für die Absätze der Studie.
- Eingaben, Prompts, Werkzeuge und Einstellungen vor Phase B einfrieren (eigene Version im Repository).
