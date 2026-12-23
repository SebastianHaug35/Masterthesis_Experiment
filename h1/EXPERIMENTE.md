# Experimente aller Fälle und Hypothesen

Stand 22.12.2026, passend zur englischen Thesis (`thesis/latex_en`, Kapitel 4). Die Hypothesen werden an **Fall 1**
entschieden, H2 zusätzlich an **Fall 2** (Sai et al.); Fall 3 und 4 sind Befehlsfälle und werden beschreibend
berichtet, weil die Schwellen aus Studien zu Geschäftsprozessen stammen. Für Fall 2 gibt es nur H2 und H5, weil die
Referenz von Sai et al. keine fehlenden Schritte, keine Reihenfolge und keine Befehle enthält.

| | Fall 1 Berufungsverfahren | Fall 2 Sai et al. | Fall 3 STM32F407 (Register) | Fall 4 TETRA-PEI (AT-Befehle) |
| --- | --- | --- | --- | --- |
| H1 Regelwerke | `src.run --konfig A` | – | `src.experiment --hypothese H1` | `src.experiment --hypothese H1` |
| H2 Zuordnung | `src.run --konfig B` (und A) | `src.experiment --fall fall2 --hypothese H2` | `src.experiment --hypothese H2` | `src.experiment --hypothese H2` |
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
for f in fall3 fall4; do for h in H1 H2; do python -m src.experiment --config phasen/phase_c.yaml --fall $f --hypothese $h --trocken --laeufe 1; done; done
python -m src.experiment --config phasen/phase_c.yaml --fall fall2 --hypothese H2 --trocken --laeufe 1
for f in fall3 fall4; do python -m src.experiment --config phasen/phase_c.yaml --fall $f --hypothese H3 --trocken --laeufe 1; done
for f in fall1 fall3 fall4; do python -m src.experiment --config phasen/phase_c.yaml --fall $f --hypothese H4 --trocken --laeufe 1; done
for f in fall1 fall3 fall4; do python -m src.experiment --config phasen/phase_c.yaml --fall $f --hypothese H6 --trocken --laeufe 1; done
for f in fall1 fall3 fall4; do python -m src.experiment --config phasen/phase_c.yaml --fall $f --hypothese KETTE --trocken; done
python -m src.experiment_auswertung --config phasen/phase_c.yaml --trocken

# Tests (Regelkern, Fallformat, Auswertung, Claude-Client mit simulierter API)
python -m pytest tests

# Echte Läufe (kostenpflichtig, budget.yaml und budget_usd_auftrag beachten)
python -m src.experiment --config phasen/phase_c.yaml --fall fall2 --hypothese H2          # laeufe_h2 = 5, beide Fallstudien
python -m src.experiment --config phasen/phase_c.yaml --fall fall4 --hypothese H1          # laeufe_h1 = 5
python -m src.experiment --config phasen/phase_c.yaml --fall fall4 --hypothese H2
python -m src.experiment --config phasen/phase_c.yaml --fall fall4 --hypothese H3          # laeufe_h3 = 5
python -m src.experiment --config phasen/phase_c.yaml --fall fall1 --hypothese H4          # laeufe_h4 = 5
python -m src.experiment --config phasen/phase_c.yaml --fall fall3 --hypothese H6          # Regeln + 40 Durchläufe
python -m src.experiment --config phasen/phase_c.yaml --fall fall3 --hypothese H6 --referenzregeln   # Kontrolle
# Kettenlauf nach H2/H3/H4/H6 (je Fall ein Lauf, beschreibend; Laufordner aus runs/phase_c/ einsetzen)
python -m src.experiment --config phasen/phase_c.yaml --fall fall1 --hypothese KETTE \
    --aus-h2 runs/phase_c/<Stufe-2-Lauf Konfiguration A> --aus-h4 runs/phase_c/<fall1_H4_1> --aus-h6 runs/phase_c/<fall1_H6_1>
python -m src.experiment --config phasen/phase_c.yaml --fall fall3 --hypothese KETTE \
    --aus-h2 runs/phase_c/<fall3_H2_1> --aus-h3 runs/phase_c/<fall3_H3_1> --aus-h4 runs/phase_c/<fall3_H4_1> --aus-h6 runs/phase_c/<fall3_H6_1>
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
| H1 (Fall 3/4) | Befehlsfolge mit allen Schritten; das Modell nennt die maßgeblichen Dokumente selbst (Fall 4 mit Rechtsportalen, Fall 3 ohne Werkzeuge) | Recall und Präzision über die Regelwerke der Spalte `vorgaben`; nicht genannte Fall-Dokumente neutral |
| H2 (Fall 2) | `je_absatz`: je Absatz ein Aufruf wie GPT-4 bei Sai et al.; `je_task`: je Task ein Aufruf mit allen Absätzen im Vorspann (`sai_verfahren`) | Task-Recall/-Präzision je Fallstudie (Schwelle 0,69 / 0,77), dazu Teilprozess- und Prozessebene |
| H2 (Fall 3/4) | Regelwerke vorgegeben, Dokument-Werkzeuge, ein Aufruf für die ganze Folge | Recall über die Referenzzeilen aus `vorgaben` (Fundstelle genau oder genauer), Präzision über die Funde, `recall_regelwerk` |
| H3 | Befehlsfolge ohne die entfernten Befehle; das Modell sucht mit den Dokument-Werkzeugen, was fehlt | erkannt = Meldung passt auf ein Muster des entfernten Befehls; F1 aus Trefferquote und Genauigkeit |
| H4 | alle Schritte (auch die für H3 entfernten) gemischt, mit Kennungen K01… ohne Bezug zur Reihenfolge; ohne Werkzeuge | Anteil erfüllter spezifizierter Präzedenzpaare (PPSR; keine Kendall-τ-Korrelation) |
| KETTE | Regelerzeugung wie H6 (1), aber aus den Ergebnissen des Agenten: Vorgaben je Schritt aus H2, fehlende Schritte nur, wenn H3 sie erkannt hat, Reihenfolge aus H4; Aufbau, Erst nach und weitere Regel leer (`src/kette.py`, `prompts/h6_regeln_kette.md`). Kein ausführender Agent | offline blockiert/falsch blockiert auf allen 20 Referenzfällen, verglichen mit den Regeln des H6-Laufs (`--aus-h6`, sonst Referenzregeln); `verlust_anteil_blockiert`; Eingabe in `kette_eingabe.json` |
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
| H1 Fall 3, 4 | 2 × 5 | 0,1–0,5 USD | 1–5 USD |
| H2 Fall 2 `je_absatz` (Voreinstellung) | 5 (beide Fallstudien, 795 Aufrufe je Lauf) | 6–14 USD | 30–70 USD |
| H2 Fall 2 `je_task` (Alternative) | 5 (50 Aufrufe je Lauf) | 2–3,5 USD | 10–17 USD |
| H2 Fall 3, 4 | 2 × 5 | 2–5 USD | 20–50 USD |
| H3 Fall 3, 4 | 2 × 5 | 1–3 USD | 10–30 USD |
| H4 Fall 1, 3, 4 | 3 × 5 | 0,2–0,5 USD | 3–8 USD |
| H6 Fall 1, 3, 4 | 3 × 1 (Regeln + 40 Durchläufe) | 3–6 USD | 10–20 USD |
| Kettenlauf Fall 1, 3, 4 | 3 × 1 (nur Regelerzeugung, Monitor offline) | 1–2 USD | 3–6 USD |

Dazu kommen die Läufe von Fall 1 und 2 aus [PHASEN.md](PHASEN.md). Ein günstigeres Modell für den ausführenden
Agenten (Abschnitt `ausfuehrer` in `phase_c.yaml`) senkt H6 deutlich.
