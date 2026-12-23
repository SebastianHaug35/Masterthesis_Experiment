#!/usr/bin/env bash
# Probelauf 22.12.2026 (ca. 30 USD, Sebastian): je ein echter Lauf je neuem Versuchsaufbau, danach Rest von Phase B.
# Auf dem Rechner mit h1/.env (ANTHROPIC_API_KEY) im Ordner h1/ ausführen:   bash probelauf.sh
# Voraussetzung: budget.yaml budget_usd ≥ 36 (bisher 5,16 USD verbraucht). Die Budgetprüfung im Code bricht
# jeden Aufruf ab, der budget.yaml, budget_usd_auftrag (30 USD) oder budget_usd_lauf (10 USD) überschreiten würde.
# Ein Schritt, der abbricht, hält das Skript nicht an; die übrigen Schritte laufen weiter, solange Budget da ist.
set -u
C="docker compose run --rm ma-h1 python -m"
K="--config phasen/probelauf.yaml"
schritt() { echo; echo "=== $1 ==="; shift; "$@" || echo "!!! Schritt nicht vollständig (siehe Ausgabe)"; }

docker compose build
schritt "Trockenlauf (kostenlos)" $C src.experiment $K --fall fall2 --hypothese H2 --trocken --fallstudie uc2

# Neue Aufbauten, billig zuerst (Schätzung je Lauf)
schritt "H1 Fall 3 (0,1–0,5 USD)"              $C src.experiment $K --fall fall3 --hypothese H1
schritt "H1 Fall 4 (0,1–0,5 USD)"              $C src.experiment $K --fall fall4 --hypothese H1
schritt "H2 Fall 2, nur Bank (2–5 USD)"        $C src.experiment $K --fall fall2 --hypothese H2 --fallstudie uc2
schritt "H2 Fall 3 (2–5 USD, RM0090 nötig)"    $C src.experiment $K --fall fall3 --hypothese H2
if ls input/fall4/dokumente/*.pdf >/dev/null 2>&1; then
  schritt "H2 Fall 4 (2–5 USD)"                $C src.experiment $K --fall fall4 --hypothese H2
else
  echo; echo "=== H2 Fall 4 übersprungen: ETSI-PDFs fehlen in input/fall4/dokumente/ ==="
fi
schritt "H6 Fall 1 (3–6 USD)"                  $C src.experiment $K --fall fall1 --hypothese H6

# Rest von Phase B, soweit das Auftragsbudget reicht (je ca. 9 USD)
schritt "Fall 1 Konfiguration A"               $C src.run $K --konfig A
schritt "Fall 1 Konfiguration B"               $C src.run $K --konfig B

schritt "Zusammenfassung"                      $C src.experiment_auswertung $K
echo; echo "Fertig. Kosten: kosten/verbrauch.csv (auftrag probelauf). Bitte runs/probelauf, results/probelauf und kosten/ committen."
