# H5b-Wiederholung mit TETRA – Vorab-Festlegung (Entwurf zur Freigabe, 23.12.2026)

Noch nicht freigegeben. Nach Sebastians Freigabe werden Testschritte, Training und Auswertung nicht mehr geändert; der Kaggle-Lauf findet genau einmal statt, und sein Ergebnis zählt in jedem Fall.

## Zweck

H5b ist am STM32-Handbuch (RM0090) gestützt (DECISIONS 127). Die Wiederholung prüft, ob das Ergebnis auch für ein zweites technisches Regelwerk gilt, nämlich die TETRA-Normen von Fall 4. Verfahren, Modell, Saaten und Kennzahl bleiben unverändert; neu sind nur Korpus, gesperrte Abschnitte, Trainingsanweisungen und Testschritte.

- Ergebnis p < 0,05: Die Wiederholung stützt H5b in einem zweiten Bereich.
- Ergebnis p ≥ 0,05: Die Wiederholung stützt H5b nicht; die Thesis berichtet H5b dann als gestützt für RM0090 und nicht bestätigt für TETRA.

## Aufbau

- Korpus: ETSI EN 300 392-5 V2.7.1 (PEI, 856 Abschnitte) und ETSI TS 100 392-18-1 V1.7.2 (LIP, 252 Abschnitte), zusammen 1 108 Abschnitte (`src/h5/tetra/split.py`, Grundlage ist das Inhaltsverzeichnis). Die PDFs liegen nicht im Repository.
- Für das Training gesperrt (Testbereich, 478 Abschnitte): PEI 6.11 (Identitäten, Registrierung), 6.12 (Nachrichtenspeicher), 6.13 (SDS senden/empfangen), 6.14 (TETRA-Steuerbefehle), 6.16 (Fehler), 6.17 (Parameter); LIP 5.2 (Abläufe), 5.3 (Verfahren), 6.2 (PDUs), 6.3 (Kodierung der Informationselemente).
- Training: 665 Anweisungen zu 531 Abschnitten aus dem übrigen Text (`trainingsanweisungen.txt`), von Claude in der Sitzung geschrieben (keine API). Je Anweisung 1 Positiv, 5 schwierige und 5 zufällige Negative (7 315 Paare), bge-reranker-v2-m3, 2 Epochen, lr 2e-5, Batch 16, max_len 384, Saaten 42, 1, 2. Alles wie bei H5b.
- Offen gelegt: LIP 5.1 (Beschreibung der Informationselemente, etwa „Maximum reporting interval“) liegt im Training und behandelt dieselben Begriffe wie die gesperrte Kodierung in LIP 6.3. Weil nur gesperrte Abschnitte als Referenz zählen, kann das die trainierten Ränge eher verschlechtern als verbessern.
- Anders als bei STM32 gibt es keinen Vortest auf TETRA. Die 13 Schritte aus Fall 4 werden für H5 nicht verwendet.

## Testschritte

- 37 neue Schritte in `src/h5/tetra/testschritte_tetra.json` (Abfrage = Name + Beschreibung, Referenz = Abschnitte in `vorgaben`, nur gesperrte Abschnitte; das Skript bricht ab, wenn eine Referenz im Training liegt).
- Herkunft: AT-Befehle und LIP-Dekodierung aus vier offenen PEI-Umsetzungen auf GitHub (ftl/tetra-pei, Techwolf12/tetra_pei, PhilTec-Philip/MTPControl, gagarinlg/pei_test). Abgedeckt: Identitäten und Gruppen (4), SDS (6), Dienstprofile (6), Betriebsart und DMO (7), Neustart und Rufdienst (2), Fehler (2), Nachrichtenspeicher (2), LIP-Ortsmeldung (8).
- Formuliert und zugeordnet hat sie Claude. Die Zuordnung sollte eine Fachperson prüfen.
- SHA-256 der Datei: `8dc70c578c21b770a50a06266a6fba6bfa5f891d034d99e87bb7448ae42323b3` (jeder Lauf schreibt die Prüfsumme in seine Ausgabe).

| Nr | Schritt | Abschnitte | Befehl / Feld | Quelle |
|---|---|---|---|---|
| C01 | Einbuchung im Netz prüfen | PEI 6.11.3.4, 6.11.3.5 | `AT+CREG?` | PhilTec-Philip/MTPControl (github.com/PhilTec-Philip/MTPControl), app/src/main/java/com/mtpcontrol/model/AtCommand.kt: „Einbuchung – Verbindungsstatus (TMO)“ |
| C02 | Feste Gesprächsgruppen lesen | PEI 6.11.5.2.4, 6.11.5.2.5 | `AT+CNUMS?` | ftl/tetra-pei (github.com/ftl/tetra-pei), ctrl/command.go: RequestTalkgroups() |
| C03 | Anzahl der Gesprächsgruppen ermitteln | PEI 6.11.5.2.6, 6.11.5.2.7 | `AT+CNUMS=?` | ftl/tetra-pei (github.com/ftl/tetra-pei), ctrl/command.go: RequestTalkgroupRange() |
| C04 | Dynamisch zugewiesene Gruppen lesen | PEI 6.11.5.3.4, 6.11.5.3.5, 6.11.5.3.2 | `AT+CNUMD?` | gagarinlg/pei_test (github.com/gagarinlg/pei_test), tetra_pei_test/simulator/radio_simulator.py: AT+CNUMD? |
| C05 | Maximale Länge einer Kurznachricht ermitteln | PEI 6.13.2.5 | `AT+CMGS=?` | ftl/tetra-pei (github.com/ftl/tetra-pei), sds/command.go: RequestMaxMessagePDUBits() |
| C06 | Textnachricht senden | PEI 6.13.2.2, 6.13.2.3 | `AT+CMGS=<ISSI>,<Bits><CR><LF><Hex><Ctrl-Z>` | ftl/tetra-pei (github.com/ftl/tetra-pei), sds/command.go: SendMessage() |
| C07 | Statusnachricht senden | PEI 6.14.6.2, 6.17.3, 6.13.2.2 | `AT+CTSDS=13,0; AT+CMGS=<ISSI>,16` | Techwolf12/tetra_pei (github.com/Techwolf12/tetra_pei), commands.go: SendStatus() |
| C08 | Kurznachricht verschlüsselt senden | PEI 6.14.6.2, 6.17.21 | `AT+CTSDS=12,0,0,0,1` | ftl/tetra-pei (github.com/ftl/tetra-pei), sds/command.go: SwitchToSDSTL |
| C09 | Kurznachricht mit vollständiger Kennung adressieren | PEI 6.14.6.2, 6.17.11 | `AT+CTSDS=12,1` | Techwolf12/tetra_pei (github.com/Techwolf12/tetra_pei), commands.go: sendText(…, group=true) |
| C10 | Eingestellten SDS-Dienst auslesen | PEI 6.14.6.4, 6.14.6.5 | `AT+CTSDS?` | gagarinlg/pei_test (github.com/gagarinlg/pei_test), tetra_pei_test/simulator/radio_simulator.py: AT+CTSDS? |
| C11 | Statusnachrichten an die Anwendung leiten | PEI 6.14.4.2, 6.14.4.3, 6.17.55 | `AT+CTSP=1,2,20` | Techwolf12/tetra_pei (github.com/Techwolf12/tetra_pei), commands.go: EnableSDSRouting() |
| C12 | Textnachrichten an die Anwendung leiten | PEI 6.14.4.2, 6.14.4.3, 6.17.53 | `AT+CTSP=1,3,130` | PhilTec-Philip/MTPControl (github.com/PhilTec-Philip/MTPControl), app/src/main/java/com/mtpcontrol/model/AtCommand.kt: „SDS an PEI aktivieren“ |
| C13 | Textnachrichten wieder dem Funkgerät überlassen | PEI 6.14.4.2, 6.17.53 | `AT+CTSP=0,3,130` | PhilTec-Philip/MTPControl (github.com/PhilTec-Philip/MTPControl), app/src/main/java/com/mtpcontrol/model/AtCommand.kt: „SDS an PEI deaktivieren“ |
| C14 | Rufsteuerung an Funkgerät und Anwendung melden | PEI 6.14.4.2, 6.17.53, 6.17.54 | `AT+CTSP=2,0,0` | PhilTec-Philip/MTPControl (github.com/PhilTec-Philip/MTPControl), app/src/main/java/com/mtpcontrol/model/AtCommand.kt: „Call-Control-Registrierung“ |
| C15 | Gruppenverwaltung an die Anwendung leiten | PEI 6.14.4.2, 6.17.54, 6.17.55 | `AT+CTSP=1,1,11` | PhilTec-Philip/MTPControl (github.com/PhilTec-Philip/MTPControl), app/src/main/java/com/mtpcontrol/model/AtCommand.kt: „Mobility-Management“ |
| C16 | Dienstprofile auslesen | PEI 6.14.4.4, 6.14.4.5 | `AT+CTSP?` | gagarinlg/pei_test (github.com/gagarinlg/pei_test), tetra_pei_test/simulator/radio_simulator.py: AT+CTSP? |
| C17 | Betriebsart auslesen | PEI 6.14.7.4, 6.14.7.5 | `AT+CTOM?` | ftl/tetra-pei (github.com/ftl/tetra-pei), ctrl/command.go: RequestOperatingMode() |
| C18 | Repeaterbetrieb einschalten | PEI 6.14.7.2, 6.17.4 | `AT+CTOM=6` | PhilTec-Philip/MTPControl (github.com/PhilTec-Philip/MTPControl), app/src/main/java/com/mtpcontrol/model/AtCommand.kt: „Auf DMO (Repeater) schalten“ |
| C19 | Statustexte auslesen | PEI 6.14.3.2, 6.14.3.3 | `AT+CTSTR=<AI-Dienst> (MTPControl: AT+CTSTR?)` | PhilTec-Philip/MTPControl (github.com/PhilTec-Philip/MTPControl), app/src/main/java/com/mtpcontrol/model/AtCommand.kt: „TETRA Status Text lesen“ |
| C20 | Rundsendeinformationen der Zelle lesen | PEI 6.14.2.2, 6.14.2.4 | `AT+CTBCT?` | PhilTec-Philip/MTPControl (github.com/PhilTec-Philip/MTPControl), app/src/main/java/com/mtpcontrol/model/AtCommand.kt: „TETRA Broadcast abfragen“ |
| C21 | Kommunikationsart im Direktmodus lesen | PEI 6.14.8.3, 6.14.8.4 | `AT+CTDCT?` | PhilTec-Philip/MTPControl (github.com/PhilTec-Philip/MTPControl), app/src/main/java/com/mtpcontrol/model/AtCommand.kt: „Direct Mode Communication Type“ |
| C22 | Sichtbare Gateways und Repeater lesen | PEI 6.14.10.3, 6.14.10.5 | `AT+CTDGR?` | PhilTec-Philip/MTPControl (github.com/PhilTec-Philip/MTPControl), app/src/main/java/com/mtpcontrol/model/AtCommand.kt: „Sichtbare Gateways/Repeater (DMO)“ |
| C23 | Trägerfrequenz im Direktmodus lesen | PEI 6.14.11.3, 6.14.11.5 | `AT+CTDCS?` | PhilTec-Philip/MTPControl (github.com/PhilTec-Philip/MTPControl), app/src/main/java/com/mtpcontrol/model/AtCommand.kt: „Direct Mode Carrier Selection“ |
| C24 | Funkgerät neu starten | PEI 6.14.12.2, 6.14.12.3 | `R (MTPControl: AT+R)` | PhilTec-Philip/MTPControl (github.com/PhilTec-Philip/MTPControl), app/src/main/java/com/mtpcontrol/model/AtCommand.kt: „Funkgerät neu starten“ |
| C25 | Dienst für Sprachrufe festlegen | PEI 6.14.5.2, 6.14.5.3 | `AT+CTSDC=<AI-Dienst>,<Adressart>,…` | gagarinlg/pei_test (github.com/gagarinlg/pei_test), tetra_pei_test/simulator/radio_simulator.py: AT+CTSDC= |
| C26 | Ausführliche Fehlermeldungen einschalten | PEI 6.16.2.2, 6.16.2.3, 6.17.22 | `AT+CMEE=2` | PhilTec-Philip/MTPControl (github.com/PhilTec-Philip/MTPControl), app/src/main/java/com/mtpcontrol/service/SdsService.kt: AT+CMEE=2 |
| C27 | Fehlercode auswerten | PEI 6.16.3.3, 6.17.23 | `+CME ERROR: 3 / +CME ERROR: 4` | Techwolf12/tetra_pei (github.com/Techwolf12/tetra_pei), commands.go: cmeText() |
| C28 | Gespeicherte Nachricht lesen | PEI 6.12.4.2, 6.12.4.3 | `AT+CMGR=<AI-Dienst>,<Index>` | gagarinlg/pei_test (github.com/gagarinlg/pei_test), tetra_pei_test/simulator/radio_simulator.py: AT+CMGR= |
| C29 | Gespeicherte Nachricht löschen | PEI 6.12.2.2, 6.12.2.3 | `AT+CMGD=<AI-Dienst>,<Index>` | gagarinlg/pei_test (github.com/gagarinlg/pei_test), tetra_pei_test/simulator/radio_simulator.py: AT+CMGD= |
| C30 | Kurze Ortsmeldung erkennen | LIP 6.3.61, 6.2.1 | `PDU-Typ = 0` | Techwolf12/tetra_pei (github.com/Techwolf12/tetra_pei), sds.go: DecodeLIP() |
| C31 | Längengrad dekodieren | LIP 6.3.50, 6.2.1 | `lon = raw · 360 / 2^25` | Techwolf12/tetra_pei (github.com/Techwolf12/tetra_pei), sds.go: DecodeLIP() |
| C32 | Breitengrad dekodieren | LIP 6.3.30, 6.2.1 | `lat = raw · 180 / 2^24` | Techwolf12/tetra_pei (github.com/Techwolf12/tetra_pei), sds.go: DecodeLIP() |
| C33 | Positionsfehler auswerten | LIP 6.3.63 | `2 m, 20 m, 200 m, …` | Techwolf12/tetra_pei (github.com/Techwolf12/tetra_pei), sds.go: posErrorTable |
| C34 | Alter der Position auswerten | LIP 6.3.78 | `Time elapsed (2 Bit)` | Techwolf12/tetra_pei (github.com/Techwolf12/tetra_pei), sds.go: Location.TimeElapsed |
| C35 | Geschwindigkeit auswerten | LIP 6.3.17 | `v = 16 · 1,038^(K−13)` | Techwolf12/tetra_pei (github.com/Techwolf12/tetra_pei), sds.go: decodeLIPVelocity() |
| C36 | Bewegungsrichtung auswerten | LIP 6.3.5 | `Richtung = K · 22,5°` | Techwolf12/tetra_pei (github.com/Techwolf12/tetra_pei), sds.go: DecodeLIP() |
| C37 | Grund der Ortsmeldung auswerten | LIP 6.3.64, 6.3.87 | `Reason for sending (8 Bit)` | Techwolf12/tetra_pei (github.com/Techwolf12/tetra_pei), sds.go: Location.Reason |

## Kennzahl und Entscheidung (programmiert in `src/h5/tetra/auswertung_tetra.py`, wie H5b)

1. Je Schritt: Rang des am besten platzierten Referenzabschnitts unter allen 1 108 Abschnitten.
2. Trainiert: Median dieses Rangs über die drei Saaten. Untrainiert: ein Lauf.
3. Einseitiger Wilcoxon-Vorzeichen-Rang-Test (trainiert < untrainiert) über die 37 Schritte, Grenze p < 0,05.
4. Zusätzlich berichtet, ohne Einfluss auf die Entscheidung: Test je Saat, MRR, R@10, Median-Rang.

## Durchführung

Kaggle-Notebook `colab/h5_tetra_kaggle.ipynb` (Basislinie + 3 Saaten, ~4–5 h; beide PDFs als privater Kaggle-Datensatz), danach `python -m src.h5.tetra.auswertung_tetra --ordner <ergebnisse_tetra>`. Trockenlauf ohne Modell (Platzhalter-Modelle) am 23.12. erfolgreich: alle Referenzen gefunden, Auswertung läuft durch.

## Ergebnis (Kaggle-Lauf 23.12.2026, Stand 66a7d88, Prüfsumme in allen vier Läufen unverändert)

Die Wiederholung stützt H5b nicht: Median-Rang 4 → 5, 16 Schritte besser, 6 gleich, 15 schlechter, einseitiger Wilcoxon p = 0,2588. Je Saat p = 0,161 / 0,093 / 0,427; MRR 0,374 → 0,319 / 0,468 / 0,390. Einzelheiten: `laeufe_kaggle/auswertung_tetra.md`.

Hinweis: Eine ausdrückliche Freigabe dieser Festlegung ist im Repo nicht vermerkt (Kopfzeile oben unverändert „Entwurf“). Testschritte, Training und Auswertung wurden vor dem Lauf nicht mehr geändert, wie die Prüfsumme zeigt; das Ergebnis zählt trotzdem wie vorab festgelegt.
