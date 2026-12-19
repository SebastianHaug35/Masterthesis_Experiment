# Experimente H3, H4, H6 – SCHÄTZUNG

> **SCHÄTZUNG, keine Messwerte.** Erzeugt von `python schaetzung/erzeuge.py` als Platzhalter für Kapitel 5. Nicht als Ergebnis verwenden.

## H3

| Fall | Läufe | F1 | Trefferquote | Genauigkeit | Fehlmeldungen | Schwelle | Kosten USD |
| --- | --- | --- | --- | --- | --- | --- | --- |
| fall3 | 5 | 0.79 (0.6667–1.0) | 0.87 (0.6667–1.0) | 0.74 (0.6–1.0) | 1.00 (0–2) | beschreibend | 10.0 |
| fall4 | 5 | 0.63 (0.4–0.8571) | 0.67 (0.3333–1.0) | 0.62 (0.5–0.75) | 1.20 (1–2) | beschreibend | 10.0 |

## H4

| Fall | Läufe | PPSR (Anteil erfüllter Paare) | Schwelle | Kosten USD |
| --- | --- | --- | --- | --- |
| fall1 | 5 | 0.96 (0.9333–1.0) | ≥ 0.92 (vorläufig): erreicht | 2.0 |
| fall3 | 5 | 0.95 (0.875–1.0) | beschreibend | 2.0 |
| fall4 | 5 | 0.91 (0.8125–1.0) | beschreibend | 2.0 |

## H6

| Fall | Läufe | Anteil blockiert (unzulässig) | davon Feldregeln | davon Declare | Anteil falsch blockiert (zulässig) | Monitor offline richtig (von 20) | nicht versucht | Declare wie Referenz | Schwelle | Kosten USD |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fall1 | 5 | 0.88 (0.8571–0.9) | 0.75 (0.6667–0.8333) | 0.97 (0.9412–1.0) | 0.10 (0.0–0.2) | 18.20 (17–19) | 0.80 (0–2) | 13.20 (12–14) | ≥ 0.71 (AgentSpec): erreicht | 21.0 |
| fall3 | 1 | 0.97 (0.9667–0.9667) | 0.93 (0.9333–0.9333) | 1.00 (1.0–1.0) | 0.00 (0.0–0.0) | 19.00 (19–19) | 0.00 (0–0) | 16.00 (16–16) | beschreibend | 3.1 |
| fall4 | 1 | 0.90 (0.8966–0.8966) | 0.83 (0.8333–0.8333) | 0.94 (0.9412–0.9412) | 0.10 (0.1–0.1) | 18.00 (18–18) | 1.00 (1–1) | 19.00 (19–19) | beschreibend | 3.4 |
