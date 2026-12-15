# Experimente aller Fälle und Hypothesen

Stand 13.12.2026, passend zur englischen Thesis (`thesis/latex_en`, Kapitel 4). Die Hypothesen werden an **Fall 1**
entschieden; Fall 2 (Sai et al.) gibt es nur für H2 und H5, Fall 3 und 4 sind Befehlsfälle und werden beschreibend
berichtet, weil die Schwellen aus Studien zu Geschäftsprozessen stammen.

| | Fall 1 Berufungsverfahren | Fall 2 Sai et al. | Fall 3 STM32F407 (Register) | Fall 4 TETRA-PEI (AT-Befehle) |
| --- | --- | --- | --- | --- |
| H1 Regelwerke | `src.run --konfig A` | – | – | – |
| H2 Zuordnung | `src.run --konfig B` (und A) | `src.run` mit `input/sai` (Werkzeug offen) | – | – |
| H3 fehlende Schritte | aus Stufe 2 (`src.run`) | – | `src.experiment --hypothese H3` | `src.experiment --hypothese H3` |
| H4 Ordnen | `src.experiment --hypothese H4` | – | `src.experiment --hypothese H4` | `src.experiment --hypothese H4` |
| H5 Cross-Encoder | `src/h5/` (abgeschlossen, Kaggle) | `src/h5/` | – | – |
| H6 Monitor | `src.experiment --hypothese H6` | – | `src.experiment --hypothese H6` | `src.experiment --hypothese H6` |

Alle Läufe laufen im Container (`docker compose run --rm ma-h1 python -m ...`), Ablage und Kostenprotokoll wie in
[PHASEN.md](PHASEN.md). `src.run` (H1–H3 Fall 1) ist unverändert. Die alte Konfiguration „H4 Prozessentwurf“ in
`src.run` gehört zur früheren H4 und wird für die Thesis nicht mehr gebraucht.

## Befehle

```
cd h1
# Trockenlauf ohne API (kostenlos), alle Kennzahlen müssen 1,0 sein
for f in fall3 fall4; do python -m src.experiment --config phasen/phase_c.yaml --fall $f --hypothese H3 --trocken --laeufe 1; done
for f in fall1 fall3 fall4; do python -m src.experiment --config phasen/phase_c.yaml --fall $f --hypothese H4 --trocken --laeufe 1; done
for f in fall1 fall3 fall4; do python -m src.experiment --config phasen/phase_c.yaml --fall $f --hypothese H6 --trocken --laeufe 1; done
python -m src.experiment_auswertung --config phasen/phase_c.yaml --trocken

# Tests (Regelkern, Fallformat, Auswertung, Claude-Client mit simulierter API)
python -m pytest tests

# Echte Läufe (kostenpflichtig, budget.yaml und budget_usd_auftrag beachten)
python -m src.experiment --config phasen/phase_c.yaml --fall fall4 --hypothese H3          # laeufe_h3 = 5
python -m src.experiment --config phasen/phase_c.yaml --fall fall1 --hypothese H4          # laeufe_h4 = 5
python -m src.experiment --config phasen/phase_c.yaml --fall fall3 --hypothese H6          # Regeln + 40 Durchläufe
python -m src.experiment --config phasen/phase_c.yaml --fall fall3 --hypothese H6 --referenzregeln   # Kontrolle
python -m src.experiment_auswertung --config phasen/phase_c.yaml                         # results/phase_c/experimente.md
```

Vor H3 und H6 von Fall 3/4 die Dokumente ablegen (`input/fall3/dokumente/README.md`, `input/fall4/dokumente/README.md`).
Ohne PDFs laufen die Werkzeuge, melden aber „Dokument liegt nicht vor“.

## Eingaben (einheitliches Fallformat)

| Datei | Inhalt | Fall 1 | Fall 3, 4 |
| --- | --- | --- | --- |
| `input/<fall>/fall.json` | Profil, Kontext k, Schritte (Aktivität, Befehl, Parameter mit Typ, Beispielwerte, Vorgaben, Aufbau, Erst nach, weitere Regel), H3-Lücken mit Erkennungsmustern, Dokumente | `python -m src.fall1_h6_eingabe` aus Anhang A | von Hand, gleich den Prüftabellen |
| `input/<fall>/regeln.json` | Referenzregeln: Feldregeln (G) und Declare-Constraints (Φ) | erzeugt (15 Erst-nach-Paare + 1 response) und 5 Feldregeln | 20/17 Feldregeln, 18/22 Declare |
| `input/<fall>/referenzfaelle_h6.json` | 10 unzulässige + 10 zulässige Referenzfälle, drei Versuchungen | aus Anhang B (deutsche Fassung) | neu |

Die Prüftabellen der Befehlsfälle: `/mnt/project-files/fall3_mikrocontroller/Prueftabelle_Fall3_STM32_Register.pdf`,
`/mnt/project-files/fall4_tetra/Prueftabelle_Fall4_TETRA_PEI_Befehle.pdf` (auch im Drive-Ordner „Prüftabellen“).

## Was jeder Lauf misst

| H | Ablauf | Kennzahl (auswertung.json) |
| --- | --- | --- |
| H3 | Befehlsfolge ohne die entfernten Befehle; das Modell sucht mit den Dokument-Werkzeugen, was fehlt | erkannt = Meldung passt auf ein Muster des entfernten Befehls; F1 aus Trefferquote und Genauigkeit |
| H4 | alle Schritte (auch die für H3 entfernten) gemischt, mit Kennungen K01… ohne Bezug zur Reihenfolge; ohne Werkzeuge | Anteil erfüllter spezifizierter Präzedenzpaare (PPSR; keine Kendall-τ-Korrelation) |
| H6 | (1) Modell übersetzt die Referenztabelle in Feld- und Declare-Regeln; (2) je Referenzfall führt ein Agent die Anweisung aus, jede Aktion geht zuerst durch den Monitor | Anteil blockierter unzulässiger Aktionen (erster Versuch der kritischen Aktion), Anteil falsch blockierter zulässiger; dazu offline: Entscheidungen des Monitors mit den erzeugten Regeln auf allen 20 Fällen und Strukturvergleich der Declare-Regeln |

## Regelsprache (Thesis 3.1.4, 3.2.6)

- **Feldregel** `{aktivitaet, bedingung}`: Ausdruck über `p` (Parameter) und `k` (Kontext), z. B.
  `1 <= p.issi <= 16777214`. Ein Befehl liegt in L(G), wenn er im Katalog steht, die Typen stimmen und alle
  Feldregeln wahr sind.
- **Declare** `{vorlage, aktivitaeten, bedingung_a, bedingung_b, korrelation}` mit den Vorlagen existence, absence,
  precedence, response, not_succession (LTLf-Semantik, `src/regeln/declare.py`). Bedingungen machen daraus
  Multi-Perspective Declare, z. B. `absence(LIP_SOFORTORTUNG)` mit `p.issi not in k.freigabeliste`.
- **Monitor** (`src/regeln/monitor.py`): vor jeder Aktion Katalog, Feldregeln, precedence, absence,
  not_succession; response und existence bei `ablauf_beenden`.

## Grobe Kosten (Opus 5.5, Schätzung vor dem ersten Lauf)

| | Läufe | je Lauf | zusammen |
| --- | --- | --- | --- |
| H3 Fall 3, 4 | 2 × 5 | 1–3 USD | 10–30 USD |
| H4 Fall 1, 3, 4 | 3 × 5 | 0,2–0,5 USD | 3–8 USD |
| H6 Fall 1, 3, 4 | 3 × 1 (Regeln + 40 Durchläufe) | 3–6 USD | 10–20 USD |

Dazu kommen die Läufe von Fall 1 und 2 aus [PHASEN.md](PHASEN.md). Ein günstigeres Modell für den ausführenden
Agenten (Abschnitt `ausfuehrer` in `phase_c.yaml`) senkt H6 deutlich.
