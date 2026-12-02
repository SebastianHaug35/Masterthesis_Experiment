# H5 Schritt 4 – erster Trainingslauf mit mMiniLM (02.12.2026)

Modell: cross-encoder/mmarco-mMiniLMv2-L12-H384-v1 (das Ausgangsmodell der Basislinie C), CPU, Saat 42,
lr 2e-5, Batch 16, max. 384 Token, Klassengewicht für relevante Paare. Kandidaten im Testfall wie Basislinie A
(multi-qa-mpnet, Top 100). Einstellungen am zurückgehaltenen Teilprozess 2 des Trainingsfalls.
bge-reranker-v2-m3 wurde nicht trainiert: auf der CPU etwa 0,1 Paare/s im Training (mehrere Stunden je Epoche).

## Test auf dem jeweils anderen Fall (Task-Ebene, Makro-Mittel je Task)

| Richtung | Regel | trainiert P / R | untrainiert P / R | Sai P / R |
|---|---|---|---|---|
| Versicherung → Bank | so viele Absätze je Task wie Sai (≈11) | 0,07 / 0,07 | 0,19 / 0,37 | 0,13 / 0,24 |
| Versicherung → Bank | Schwelle aus Hold-out (0,8) | 0,05 / 0,01 | 0,21 / 0,03 | |
| Bank → Versicherung | so viele Absätze je Task wie Sai (≈11) | 0,10 / 0,24 | 0,12 / 0,29 | 0,13 / 0,35 |
| Bank → Versicherung | Schwelle aus Hold-out (0,75) | 0,23 / 0,16 | 0,22 / 0,12 | |

Hold-out im Trainingsfall (Teilprozess 2, bestes Makro-F1): Versicherung trainiert 0,25 / untrainiert 0,25;
Bank trainiert 0,64 / untrainiert 0,47. Innerhalb der Bank hilft das Training also, über die Branche hinweg nicht.

## Einordnung
- Mit diesem kleinen Modell und einer Saat ist H5 in beiden Richtungen nicht gestützt; Versicherung → Bank
  verschlechtert sich deutlich (Recall 0,07 statt 0,37 bei gleicher Ausgabemenge).
- Die Schwellen-Zeilen des untrainierten Modells nutzen die Schwelle des trainierten Modells und sind nur
  Orientierung; fair vergleichbar ist die Zeile mit gleicher Ausgabemenge.
- Offen: weitere Saaten, kleinere Lernrate / 1 Epoche, Training von bge-reranker-v2-m3 auf einer Grafikkarte.

## Runde 2: weitere Saaten und vorsichtigeres Training (gleiche Ausgabemenge ≈11 je Task, P / R)

| Lauf | Versicherung → Bank | Bank → Versicherung |
|---|---|---|
| untrainiert | 0,19 / 0,37 | 0,12 / 0,29 |
| Saat 42 (lr 2e-5, bis 3 Ep.) | 0,07 / 0,07 | 0,10 / 0,24 |
| Saat 1 | 0,07 / 0,07 | 0,09 / 0,22 |
| Saat 2 | 0,11 / 0,22 | 0,09 / 0,22 |
| Saat 42, lr 1e-5, 1 Epoche | 0,15 / 0,33 | 0,11 / 0,28 |

In keinem Lauf schlägt das trainierte mMiniLM das untrainierte bei gleicher Ausgabemenge. Je weniger trainiert wird,
desto näher liegt es am untrainierten Modell. Mit der Schwelle aus dem Hold-out ist Bank → Versicherung in drei von
vier Läufen beim F1 leicht besser (0,14–0,15 gegen 0,08–0,12), das hängt aber an der Schwelle und nicht am Ranking.
Ergebnis für mMiniLM: H5 nicht gestützt. bge-reranker-v2-m3 (Colab) steht aus.
