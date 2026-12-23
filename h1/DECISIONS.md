# Entscheidungen (H1)

Stand 20.10.2026. Alles, was `ANWEISUNG_H1.md` offen lässt, ist hier mit Begründung festgehalten.

## Modell und API

1. **Modell-Snapshot `gpt-6-luna`.** Die OpenAI-Modellseite (developers.openai.com/api/docs/models/gpt-6-luna,
   abgerufen 20.10.2026) listet für GPT-6 Luna keinen datierten Snapshot; einziger Snapshot ist `gpt-6-luna`.
   Sobald ein datierter Snapshot erscheint, in `config.yaml` eintragen. Der tatsächlich verwendete Modellname
   steht zusätzlich in jeder Rohantwort (`raw/*.json`, Feld `model`).
2. **Preise** (config.yaml): 0,10 USD/Mio. Input, 0,01 USD/Mio. Cached Input, 0,50 USD/Mio. Output
   (Modellseite); Cache-Write 0,125 USD/Mio. (Drittquelle); Websuche 10 USD/1000 Aufrufe (**Annahme**, auf der
   OpenAI-Preisseite prüfen). Kosten sind daher als „geschätzt“ gekennzeichnet.
3. **Structured Outputs** über `client.responses.parse(text_format=<Pydantic-Modell>)`; das SDK erzeugt daraus
   das strikte JSON-Schema. Stufe 2 liefert `{"funde": [...]}`; `run_id`, `fund_id`, `task_id` ergänzt das Programm.
4. **Websuche:** `{"type": "web_search", "filters": {"allowed_domains": [...]}}` mit den vier Domains;
   Subdomains sind laut API mit erlaubt. Mit `include=["web_search_call.action.sources"]` werden die aufgerufenen
   Quellen in den Rohantworten gespeichert.
5. **Retry:** bis zu 4 Versuche bei Verbindungsfehlern, Timeouts, Rate-Limits, 5xx und nicht parsebarer Ausgabe
   (Wartezeit 10 s × Versuch). Authentifizierungs- und Anfragefehler (4xx) werden nicht wiederholt.
   Scheitert ein einzelner Stufe-2-Task endgültig, läuft der Lauf weiter; der Task steht in `protokoll.json`.
   Scheitert Stufe 1, wird der Lauf abgebrochen (Ordner bleibt mit `meta.json`/`protokoll.json` erhalten).
6. **Parallelität:** Stufe-2-Aufrufe laufen mit bis zu 4 parallelen Aufrufen (`max_parallel`), um die Laufzeit
   zu begrenzen. Die Aufrufe sind voneinander unabhängig; Reihenfolge der Funde bleibt die Task-Reihenfolge.

## Prompts

7. Die Prompt-Texte sind wörtlich aus der Anweisung übernommen. Einzige technische Änderung: Die Domainliste wird
   über den Platzhalter `{domains}` aus `config.yaml` eingesetzt (gleicher Text), JSON-Klammern im Stufe-1-Prompt
   sind für `str.format` verdoppelt. `prompt_hash_*` ist der SHA-256 der Vorlagendatei (nicht des gefüllten Prompts).
8. `{prozess}` wird als eingerückte Liste „TPx: Name / Tx.y: Name“ eingesetzt, Firmenprofil und Rechtsrahmen als JSON.
9. Konfiguration B: Rechtsrahmen = `[{"regelwerk": "<Kurzform>"}, ...]` aus der Soll-Liste (10 Regelwerke),
   gespeichert als `rechtsrahmen_vorgabe.json`; `prompt_hash_stufe1 = null`. Für die Lückenkandidaten gilt diese
   Liste als „Regelwerke aus Stufe 1“.

## Soll-Liste (`input/soll_liste.csv`) – vom Autor zu prüfen

Allgemein: Jede Soll-Zeile hat genau eine `task_id`. Wo die Tabelle mehrere Normen nennt (§§ 7, 11 AGG; §§ 164,
165 SGB IX; TV-L, NachwG), ist je Norm eine Zeile angelegt. `fundstelle` bleibt leer, wo die Tabelle nur das
Regelwerk nennt (dann zählt jede Norm dieses Regelwerks am richtigen Task als korrekt).

| soll_id | Entscheidung | Begründung |
| --- | --- | --- |
| S01 | GG Art. 33 Abs. 2 → GESAMT | laut Tabelle prozessweit |
| S02, S03 | AGG § 7, § 11 → T1.3 | Ausschreibung wird bei der Veröffentlichung wirksam (§ 11 verweist auf § 7) |
| S04 | TV-L → T1.2 | Eingruppierung ist Teil von T1.2 |
| S05, S06 | SGB IX § 164, § 165 → LUECKE | „Lücke (ungeplant)“ |
| S07 | BayGlG (ohne Norm) → T1.3 | Vorgaben zur Ausschreibung; konkrete Norm bitte ergänzen |
| S08 | DSGVO Art. 6 → T2.1 | „Rechtsgrundlage (genaue Norm prüfen)“: Art. 6 als Platzhalter, Absatz offen; Verarbeitung beginnt mit Empfang. Art. 88 DSGVO wäre ebenfalls denkbar → bisher `nicht_in_soll` |
| S09 | BayDSG (ohne Norm) → T2.1 | bayer. Landesrecht laut Tabelle, Norm offen |
| S10, S11 | DSGVO Art. 13, Art. 32 → T2.1 | Information bei Erhebung, Sicherheit des Portals – beides beim Empfang über das Portal |
| S12 | AI Act Anhang III Nr. 4 → T3.1 | Einstufung beim Einsatz des Tools |
| S13 | AI Act Art. 26 → T3.3 | menschliche Aufsicht = Prüfung durch Fachabteilung; Protokollierung (Art. 26 Abs. 6) wäre eher T3.2, nur eine Zeile laut Tabelle |
| S14 | AI Act **Art. 26 Abs. 11** → LUECKE | Tabelle nennt nur „Art. 26“; Abs. 11 (Information der Betroffenen) ergänzt, damit sich S14 von S13 unterscheidet |
| S15, S16, S18 | AI Act Art. 27, Art. 4; DSGVO Art. 35 → LUECKE | laut Tabelle |
| S17 | DSGVO Art. 22 → T3.4 | Entscheidung „Shortlist“ ist der Punkt, an dem eine ausschließlich automatisierte Entscheidung drohen würde |
| S19 | AGG (ohne Norm) → T3.1 | algorithmische Benachteiligung bei der Auswertung |
| S20 | BayPVG **Art. 75a** → LUECKE | „Norm prüfen“: Vorschlag Art. 75a Abs. 1 Nr. 1 BayPVG (technische Einrichtungen) |
| S21 | SGB IX § 165 → T4.1 | Einladung schwerbehinderter Bewerber |
| S22 | SGB IX § 178 → LUECKE | „Lücke (ungeplant)“ |
| S23 | BayGlG (ohne Norm) → T4.2 | Kontrolle: vorhandener Schritt |
| S24 | AGG (ohne Norm) → T4.2 | zulässige Fragen im Gespräch |
| S25 | DSGVO Art. 5 Abs. 2 → T4.3 | Dokumentation |
| S26 | BayPVG **Art. 75** → LUECKE | „Norm prüfen“: Vorschlag Art. 75 Abs. 1 Nr. 1 BayPVG (Einstellung). Hinweis: Art. 78 BayPVG schränkt die Mitbestimmung bei wiss. Personal ggf. ein (nur auf Antrag) – fachlich prüfen |
| S27, S28 | TV-L, NachwG → T5.3 | Vertrag und Nachweis beim Vertragsschluss |
| S29 | AGG § 15 Abs. 4 → T6.2 | Aufbewahrungsfrist |
| S30 | DSGVO Art. 17 → T6.3 | Löschung |

Entfallen: Art. 44 ff. DSGVO (Drittland, `dienstleister_ausserhalb_eu = false`), Art. 6 Abs. 1 lit. a DSGVO (Talentpool).
BayPVG-Zeilen bekamen Normen statt leerer Fundstelle, weil zwei leere BayPVG-Lücken sonst von jeder BayPVG-Meldung
gleichzeitig getroffen würden.

## Auswertung (`src/evaluate.py`, `src/normierung.py`)

10. **Zusätzliche Datei `src/normierung.py`** (nicht in der Ordnerliste der Anweisung): Normierung wird von
    `stufe2.py` (Lückenkandidaten) und `evaluate.py` gebraucht; eine gemeinsame Datei vermeidet Doppelcode.
11. **Regelwerk-Normierung:** Musterliste für die 10 Soll-Regelwerke (Kurzform oder Titel, z. B. „DS-GVO“,
    „Verordnung (EU) 2016/679“, „KI-VO“ → DSGVO / AI Act). Unbekannte Regelwerke (z. B. BDSG, BayHIG) bleiben
    unverändert und zählen in Stufe 1 als „zusätzlich“.
12. **Fundstellen-Normierung** (ersetzt durch Punkt 22): erste erkannte Norm zählt (`§§ 164, 165` → § 164; `Art. 44 ff.` → Art. 44).
    Absatz aus „Abs. n“ oder „(n)“; bei Anhängen gilt „Nr. n“ als Absatz. Satz/lit./Nr. unterhalb des Absatzes werden ignoriert.
13. **Bewertung je Fund (`typ = zuordnung`)**: Kandidaten = Soll-Zeilen mit gleichem Regelwerk und gleichem
    Artikel/Paragraf (oder leerer Soll-Fundstelle). Keine → `nicht_in_soll`. Passende Zeile (`zuordnung`, gleicher
    Task oder `GESAMT`) mit gleichem oder leerem Soll-Absatz → `korrekt`; sonst mit abweichendem/fehlendem Absatz
    → `falscher_absatz`; sonst (anderer Task oder Soll-Zeile ist eine Lücke) → `falscher_task`.
    Ein Fund ohne Absatz gegen eine Soll-Zeile mit Absatz zählt als `falscher_absatz`.
14. **Bewertung je Fund (`typ = moegliche_luecke`)**: gleiche Regeln, aber gegen Soll-Zeilen mit `typ = luecke`
    (Task egal). Trifft die Meldung nur eine vorhandene Zuordnung → `falscher_task` (= falsche Lückenmeldung).
15. **Stufe 2 Recall** = Anteil der Soll-Zeilen mit `typ = zuordnung`, die von mindestens einem `korrekt`-Fund getroffen
    werden. **Präzision** = Anteil `korrekt` an allen Funden mit `typ = zuordnung`. Je Teilprozess nach Task des Funds
    bzw. der Soll-Zeile; `GESAMT` (S01) als eigene Gruppe nur im Recall.
16. **H1b:** Lückenkandidaten = Regelwerke aus Stufe 1 ohne `zuordnung`-Fund + alle `moegliche_luecke`-Funde.
    Ein Kandidat trifft eine Soll-Lücke bei gleichem Regelwerk und gleichem Artikel/Paragraf; Kandidaten ohne
    Fundstelle (Regelwerk ohne Zuordnung) treffen alle Soll-Lücken ihres Regelwerks (großzügig, nur Regelwerksebene).
    Absatz wird bei Lücken nicht verlangt. Falsche Lückenmeldungen werden nach (Regelwerk, Artikel/Paragraf)
    dedupliziert, weil dieselbe Lücke oft bei mehreren Tasks gemeldet wird. „Gleichstellung“ = Kandidat mit
    Regelwerk BayGlG oder dem Wort „Gleichstellungsbeauftragte“ in Regelwerk/fehlendem Schritt/Begründung.
17. `anteil_unsicher` und `anteil_nicht_in_soll` beziehen sich auf alle Funde eines Laufs (inkl. Lücken-Funde).
18. `kennzahlen.csv`: eine Zeile je Lauf (`ebene = lauf`) und je Konfiguration Mittelwert und Standardabweichung
    (`ebene = konfig`, Stichproben-Std, leer bei n = 1).
19. `ERGEBNIS.md`: Abschnitte 1–4 und eine Materialliste 5a (alle `nicht_in_soll`-Funde mit Zitat der Begründung)
    erzeugt `evaluate.py`; Abschnitte 5–8 ab `<!-- MANUELL START -->` werden manuell gepflegt und beim erneuten Auswerten übernommen.

## Docker / Repo

20. Container-User `app` mit UID/GID 1000 (per Build-Arg änderbar), damit `runs/` und `results/` auf dem Host
    dem SSH-Nutzer gehören. `config.yaml` wird zusätzlich nur lesend gemountet.
21. Git-Remote auf SSH umgestellt (`git@github.com:...`), da das HTTPS-Token des Rechners ungültig ist.

## Nachtrag nach Testlauf A_1 (20.10.2026)

22. **Mehrere Normen je Fund:** Das Modell nennt oft mehrere Normen in einer Fundstelle („Art. 6 Abs. 2 und 3,
    Anhang III Nr. 4“, „§§ 145 und 147; § 611a“) und teils mehrere Regelwerke („DSGVO / BayDSG“). Ersetzt Punkt 12:
    Jede Norm wird einzeln bewertet (`zerlege_fund` in `src/normierung.py`); es zählt die beste Bewertung, und alle
    korrekt getroffenen Soll-Zeilen gelten als gefunden. Absatzlisten/-bereiche („Abs. 1, 2 und 5“, „Abs. 1–4“)
    werden als Menge gelesen; „korrekt“, wenn der Soll-Absatz darin enthalten ist. Bei `;`-Abschnitten mit eigenem
    Regelwerksnamen gilt dieses Regelwerk.
23. **Zusatzkennzahl `s2_recall_inkl_luecke`:** zählt Soll-Zuordnungen auch dann als gefunden, wenn das Modell die
    Norm am richtigen Task als `moegliche_luecke` meldet. Die Hauptkennzahl `s2_recall` bleibt wie in der Anweisung.
24. **Soll-Liste nicht verändert**, obwohl der Lauf fachliche Zweifel an S26 (Art. 78 BayPVG) und an der
    Gleichstellungs-Kontrolle (Art. 17 Abs. 3 BayGlG) zeigt. Die Entscheidung liegt beim Autor (siehe ERGEBNIS.md, Abschnitt 7).

## v2 (Auftrag 002, 21.10.2026)

25. **Version:** `config.yaml` hat den Schlüssel `version: v2`; `meta.json` speichert ihn als `version`. In
    `runs/20261020-145929_A_1/meta.json` ist `version: v1` nachgetragen (einzige Änderung an alten Läufen). Fehlt
    `version` in einer `meta.json`, gilt `v1`.
26. **Schema:** `FundLLM.hinweis: str | None` („fehlendes Detail an diesem Task, sonst null“), landet in `funde.jsonl`.
    Für A_1 (ohne Feld) setzt die Auswertung `hinweis = null`.
27. **Konfiguration B, Rechtsrahmen:** nur Regelwerke aus Soll-Zeilen mit `typ` zuordnung oder luecke (12, ohne BayHIG).
    Grund: B soll den Soll-Rechtsrahmen von Stufe 1 vorgeben; Neutral-Regelwerke gehören nicht dazu.
28. **Normierung:** Muster für WissZeitVG, TzBfG und BayHIG ergänzt. Regelwerk-Listen werden nicht mehr an „und“
    nach Bindestrich getrennt („Teilzeit- und Befristungsgesetz“ bleibt ein Regelwerk).
29. **Mehrere Tasks je Soll-Zeile:** `task_id` wird an `|` getrennt. Ein `zuordnung`-Fund trifft eine Soll-Zeile, wenn
    sein Task in der Liste steht oder die Zeile `GESAMT` ist. Teilprozess der Soll-Zeile = der des ersten Tasks.
30. **Neutral (Zuordnungen):** Rangfolge je Norm `korrekt` > `neutral` > `falscher_absatz` > `falscher_task` >
    `nicht_in_soll`. Neutral passt bei gleichem Regelwerk und gleichem Artikel/Paragraf (leere Soll-Fundstelle passt
    auf jede Norm des Regelwerks), auf jeden Task; hat die Neutral-Zeile einen Absatz, muss er unter den Absätzen
    des Funds sein. Eine Neutral-Zeile mit abweichendem Absatz ist kein Kandidat: Gibt es keine andere passende
    Zeile, ist der Fund `nicht_in_soll`. Präzision = korrekt / (alle Zuordnungen ohne neutral); `s2_anteil_neutral`
    separat.
31. **Lückenkategorien je `moegliche_luecke`-Fund:** `luecke_korrekt` > `luecke_neutral` >
    `luecke_an_vorhandener_zuordnung` > `luecke_ohne_soll`. Neutral steht vor „an vorhandener Zuordnung“, weil
    der Auftrag diese Kategorie auf Meldungen beschränkt, die *nur* eine Soll-Zuordnung treffen.
    Zuordnungs-Zeilen werden dabei unabhängig vom Task geprüft. **Absatz bei Lücken:** geprüft nur, wenn Soll-Zeile
    und Meldung beide einen Absatz nennen (Meldung „Art. 26“ trifft S14 „Art. 26 Abs. 11“, Meldung „Art. 26 Abs. 7“
    nicht). In v1 wurde der Absatz bei Lücken nie geprüft. Die neue Regel ist etwas strenger, damit eine Meldung
    zu einem anderen Absatz nicht als Treffer zählt.
32. **Deduplizierung:** Lückenmeldungen eines Laufs werden nach (Regelwerk, erster Artikel/Paragraf) gruppiert; die
    Gruppe erhält die beste Kategorie ihrer Meldungen. `falsche_luecken` = Gruppen mit `luecke_an_vorhandener_zuordnung`
    oder `luecke_ohne_soll`. Gezählt werden in v2 nur `moegliche_luecke`-Funde. Regelwerke aus Stufe 1 ohne
    Zuordnung gehen nur in `luecken_recall_grosszuegig` ein und werden als `regelwerke_ohne_zuordnung` gezählt,
    nicht als falsche Lückenmeldung, weil sie keine Aussage über einen fehlenden Schritt machen.
33. **H1b-Recall:** `luecken_recall` (Hauptkennzahl) = Soll-Lücken, die eine `luecke_korrekt`-Meldung trifft.
    `luecken_recall_grosszuegig` zählt zusätzlich alle Soll-Lücken eines Regelwerks aus Stufe 1 (B: Vorgabe), dem
    in Stufe 2 kein `zuordnung`-Fund zugeordnet ist. Diese Regelwerke berechnet die Auswertung neu aus `stufe1.json`
    bzw. `rechtsrahmen_vorgabe.json` und `funde.jsonl` (nicht aus `lueckenkandidaten.json`), damit alle Läufe mit
    derselben Normierung bewertet werden.
34. **Kontrolle Gleichstellungsbeauftragte:** `kontrolle_fehlmeldungen` = Anzahl deduplizierter Lückenmeldungs-Gruppen,
    deren Normen S23 (BayGlG Art. 17) als Soll-Zuordnung treffen. Die Stichwortsuche aus v1 entfällt.
35. **Stufe 1:** Soll-Regelwerke = Zeilen mit `typ` zuordnung/luecke (12). Regelwerke nur aus Neutral-Zeilen (BayHIG)
    werden als `s1_neutral` ausgewiesen und zählen nicht in der Präzision (Nenner = genannte Regelwerke ohne neutral).
36. **`anteil_nicht_in_soll`** = Anteil der Funde mit `nicht_in_soll` oder `luecke_ohne_soll` an allen Funden.
    Neu: `anteil_hinweis` = Anteil der Zuordnungen mit gefülltem `hinweis`.
37. **Gruppierung:** Kennzahlen je (`version`, `konfig`); `kennzahlen.csv` hat die Spalte `version`. Alle Läufe
    (auch A_1) werden gegen die aktuelle Soll-Liste ausgewertet.
38. **ERGEBNIS.md, automatischer Teil:** Bei 11 Läufen wären die Einzellisten aus v1 zu lang. Abschnitte 2–4 und 5a
    zeigen daher Mittelwert ± Std je Gruppe und Häufigkeiten über die Läufe („in wie vielen Läufen gefunden“). Die
    Einzelheiten je Lauf stehen in `kennzahlen.csv`, `funde_bewertet.csv`, `uebersehen.csv` und der neuen Datei
    `luecken_bewertet.csv` (deduplizierte Lückenmeldungen je Lauf mit Kategorie).
39. **Laufnummern:** Die Nummer zählt je Konfiguration über alle Versionen weiter. Die v2-Läufe A heißen daher
    `A_2` bis `A_6`, die v2-Läufe B `B_1` bis `B_5`.

## v3 (Auftrag 003, 21.10.2026)

40. **EUR-Lex über Cellar:** `eur-lex.europa.eu` beantwortet Anfragen ohne Browser mit einer AWS-WAF-Challenge
    (HTTP 202, `x-amzn-waf-action: challenge`). Die Challenge umgehe ich bewusst nicht. EU-Rechtsakte kommen deshalb
    über die offizielle maschinelle Schnittstelle desselben Herausgebers (Amt für Veröffentlichungen, Cellar):
    `publications.europa.eu/resource/celex/<CELEX>` (XHTML, deutsch) und dessen SPARQL-Endpunkt für die Titelsuche und
    die neueste konsolidierte Fassung (`0JJJJRNNNN-JJJJMMTT`). Dem Modell gebe ich als `quelle_url` die kanonische
    EUR-Lex-URL desselben CELEX-Dokuments (mit Anker `#art_N`). `publications.europa.eu` ist deshalb technisch als
    fünfte Domain freigegeben, aber nur als Backend von EUR-Lex.
41. **EU-Abkürzungen** (DSGVO, AI Act, KI-VO) stehen nicht in den amtlichen Titeln. Ohne fest eingebaute Liste löst
    das Werkzeug sie nicht auf und meldet „nicht gefunden“ mit dem Hinweis, EU-Rechtsakte als
    „Verordnung (EU) JJJJ/NNNN“ anzugeben. Über Titelwörter (z. B. „Datenschutz-Grundverordnung“, „künstliche
    Intelligenz“) findet `suche_regelwerk` sie. CELEX-Regel: `3` + Jahr + `R` (Verordnung) bzw. `L` (Richtlinie) +
    vierstellige Nummer.
42. **Bund:** Auflösung über `gii-toc.xml`. Die Abkürzung wird in Slug-Form gebracht (Kleinschreibung, Leerzeichen →
    `_`, römische Zahlen → arabisch: „SGB IX“ → `sgb_9`); trifft das nicht genau, wird ein Slug mit Jahreszusatz
    (`bdsg_2018`, `sgb_9_2018`) genommen, sonst die Titelsuche (alle Wörter im Titel). Normtexte aus `xml.zip`,
    Fassung aus `standangabe`.
43. **Bayern:** Die Abkürzung wird direkt als Dokument geprüft (`/Content/Document/<Abk>`, Seite muss „(<Abk>)“
    enthalten). Normtexte kommen aus der Gesamtansicht `/Content/Document/<Abk>/true`. `suche_regelwerk` nutzt das
    Suchformular der Seite (Token und Sitzungscookie), gefiltert auf „Gesetze“, danach auf „Vorschriften“; die
    Abkürzung ist das Präfix der Dokument-ID. Suchergebnisse werden je Stichwort gecacht.
44. **TV-L:** Das PDF wird über die Seite `tdl-online.de/tarifvertraege/tv-l` gefunden (Link `TV-L__i.d.F.…pdf`),
    mit `pypdf` gelesen und an Zeilen, die nur „§ N“ enthalten, in Paragrafen zerlegt (Überschrift = folgende
    Zeile). Anlagen (Entgeltordnung) werden nicht zerlegt; andere Tarifverträge liefern „nicht gefunden“.
45. **Auflösungsreihenfolge** (`Werkzeuge.kennung`): EU-Nummer → TV-L → Bund-Slug → Bayern-Abkürzung →
    Bund-Titelsuche → EU-Titelsuche. Grund: Abkürzungen sind eindeutiger als Titelwörter.
46. **Cache:** `h1/cache/<domain>/<sha1>.bin` + `.meta.json` (URL, Status, Abrufdatum), ohne Ablaufzeit, damit alle
    Läufe auf denselben Textstand zugreifen. Ausnahme: Suchformular-Abrufe von gesetze-bayern.de (Token) werden
    nicht gecacht, nur das Suchergebnis. `cache/tdl-online.de/` ist in `.gitignore`.
47. **Höflicher Abruf:** höchstens 1 Anfrage/s je Domain (Lock je Domain), User-Agent laut Auftrag. Die Quellen
    einer `suche_regelwerk`-Anfrage und die Werkzeugaufrufe einer Runde laufen parallel; das betrifft nur
    verschiedene Domains. Die Bayern-Suche läuft unter einem eigenen Lock (Formular und Ergebnisseite in einer Sitzung).
48. **Kürzung:** Rückgaben über 6000 Zeichen werden gekürzt (`text` bzw. Listen werden gekürzt, `"gekuerzt": true`).
49. **Schleife (llm_client):** `previous_response_id` und `function_call_output`. Die Aufrufe einer Antwort werden
    bis zum Limit ausgeführt; darüber hinaus bekommen sie `{"fehler": "Werkzeuglimit erreicht"}`. Ist das Limit
    erreicht, wird einmal mit `tool_choice: none` und der Aufforderung zur Endantwort nachgefragt; das steht in
    `protokoll.json` (`werkzeuglimit_erreicht`). Ohne parsebare Endantwort wird der ganze Aufruf wiederholt
    (bis `max_retries`); die Werkzeugprotokolle tragen dafür die Felder `versuch` und `runde`.
50. **Kostenkontrolle:** Vor jedem API-Aufruf wird geschätzt: (bisheriger Kontext + neue Werkzeugausgaben/3)
    Input-Tokens + 6000 Output-Tokens. Geprüft wird gegen `budget.yaml` (Summe aus `kosten/verbrauch.csv` seit
    Stichtag) und gegen `budget_usd_lauf`. Bei parallelen Tasks können bis zu 4 Aufrufe gleichzeitig die Prüfung
    bestehen; die mögliche Überschreitung liegt im Bereich von Cent. `insufficient_quota` bzw.
    `credit_balance_exhausted` → sofortiger Abbruch ohne Retry. Abgebrochene Läufe (Guthaben/Budget) werden nach
    `runs_ungueltig/` verschoben.
51. **Auftragsbudget:** Ein neuer Lauf startet nur, wenn Summe der Kosten aller Läufe dieser Version (gültig und
    ungültig) + Schätzung ≤ `budget_usd_auftrag`. Schätzung = teuerster bisheriger Lauf der Version, ohne
    bisherige Läufe `budget_usd_lauf`.
52. **Costs-API:** Ist `OPENAI_ADMIN_KEY` gesetzt, wird nach jedem Lauf `/v1/organization/costs` (Tagesbuckets ab
    Laufbeginn) abgefragt und als Zeile `costs_api` protokolliert. Die Buckets umfassen den ganzen Tag. Diese Zeilen
    zählen nicht zur Budgetsumme. Derzeit ist kein Admin-Key gesetzt, es gilt nur die Schätzung.
53. **Existenzprüfung (`existiert`/`erfunden`):** Für jeden Fund (alle Versionen) wird jede Norm (nach
    `zerlege_fund`) mit dem Werkzeug geprüft, auf Ebene Artikel/Paragraf/Anhang. `nein`, wenn mindestens eine Norm im
    aufgelösten Regelwerk fehlt, obwohl das Regelwerk Normen dieser Art enthält. `unbekannt`, wenn das Regelwerk
    nicht auflösbar ist oder keine Norm erkennbar ist (z. B. TV-L-Anlagen). Auflösung für Soll-Kurzformen über die
    EU-Nummer aus der Normierung (DSGVO → Verordnung (EU) 2016/679), sonst Kurzform, sonst Rohname.
54. **`anteil_vorher_geladen`:** Anteil der Funde, deren sämtliche Normen im selben Stufe-2-Aufruf (letzter
    Versuch) vorher mit `lade_norm` erfolgreich geladen wurden, verglichen über (Kennung, Norm-Schlüssel). Nur bei
    `suche: eigen`.
55. **Abgebrochener erster Versuch:** Der erste v3-Lauf A (20261021-112159_A_7) lief noch ohne Sitzungs-Lock für die
    Bayern-Suche (Risiko vermischter Suchergebnisse bei parallelen Tasks). Ich habe ihn nach dem ersten API-Aufruf
    abgebrochen (0,0004 USD); er liegt in `runs_ungueltig/`.
56. **Normierung korrigiert:** `regelwerke_einzeln` trennt Regelwerk-Angaben nur noch an „/“, wenn nicht auf beiden
    Seiten Ziffern stehen. Vorher wurde „Verordnung (EU) 2016/679“ zerlegt und nicht als DSGVO erkannt.
    Betroffen waren 21 v3-Funde; alle Läufe sind neu ausgewertet.
57. **Keine Wiederholung nach Werkzeugverbesserung:** Die Schwächen der Regelwerkssuche (ERGEBNIS 5.2) habe ich nicht
    während der Läufe behoben, damit alle 10 v3-Läufe mit demselben Werkzeugstand laufen. Vorschläge stehen in ERGEBNIS, Abschnitt 8.

## Hinweis Nummerierung der Hypothesen (11.11.2026)

Die Arbeit nummeriert die Hypothesen seit 11.11.2026 fortlaufend. Der Ordner `h1/`, der Code, `ERGEBNIS.md` und die Aufträge behalten die alten Namen, damit Pfade und frühere Commits gültig bleiben. Zuordnung alt → neu: H1a → H1 (Regelwerke), H1 → H2 (Zuordnung), H1b → H3 (Lücken), H5 → H4 (Prozessentwurf), H2 → H5, H3 → H6, H4 → H7.

## H5 (neu seit 01.12.2026): Daten von Sai et al. aufbereiten (02.12.2026)

Auf Wunsch von Sebastian (Thread, 02.12.2026) ohne Auftrag begonnen; keine API-Aufrufe, keine Kosten.

58. **Quelle der Absätze:** Die Absatzsammlung stammt aus `input/sai/korpus/Input_corpus_uc*.xlsx` und nicht aus `MASTER_data.xlsx`. Der Korpus enthält alle Absätze, die Sai et al. ihrem Embedding-Verfahren gaben (uc1: 489, uc2: 311), auch die Produktinformation (PDS), die in `MASTER_data.xlsx` fehlt. Erst damit lassen sich alle Paare des Gold-Standards zuordnen (uc1: 133 statt 93). Der Hinweis in `input/sai/README.md`, das interne Dokument fehle, gilt also nur für `MASTER_data.xlsx`.
59. **Urteil der Fachleute:** aus `gold_standard/gs_uc*_{event,subprocess,process}_level.xlsx`. Alle Paare, die dort fehlen, gelten als nicht relevant. Kennungen und Namen der Tasks/Teilprozesse kommen aus `MASTER_data.xlsx` (`*_descriptions`), zugeordnet über den Beschreibungstext. Jede Anfrage und jeder Absatz des Gold-Standards wird zugeordnet, sonst bricht das Skript ab.
60. **Doppelte Absätze:** Absätze mit gleichem Text (nach Zusammenfassen von Leerraum) werden einmal geführt (uc1: 489 → 487, uc2: 311 → 308).
61. **Ergebnis (`results/h5/daten/statistik.json`):** Task-Ebene uc1 31 Tasks × 487 Absätze, 133 relevante Paare (0,9 %); uc2 19 × 308, 110 relevante Paare (1,9 %).
62. **Ausführung ohne Docker:** In der Cloud-Sitzung läuft kein Docker-Daemon. Das Skript ist deterministisch und ruft keine API auf; ich habe es direkt mit Python ausgeführt. `openpyxl` steht neu in `requirements.txt`.

## H5 Schritt 2: untrainierte Embedding-Basislinie nach Sai et al. (02.12.2026)

Wie Schritt 1 ohne Auftrag auf Wunsch von Sebastian; keine API-Aufrufe, keine Kosten (nichts in `kosten/verbrauch.csv`). Code: `src/h5/basislinie.py`, Ergebnisse: `results/h5/basislinie/`.

63. **Ausführung ohne Docker:** Kein Docker-Daemon in der Cloud-Sitzung. Gerechnet direkt mit `cd h1 && python3 -m src.h5.basislinie` (Python 3.13, nur CPU, 4 Kerne). Die zusätzlichen Pakete stehen mit den tatsächlich verwendeten Versionen in `requirements_h5.txt` (nicht in `requirements.txt`, damit das H1-Image klein bleibt).
64. **Modelle von Hugging Face, Revisionen festgehalten:** Die Modelle werden beim ersten Lauf geladen. Der Commit-Hash jedes Modells (aus dem lokalen Cache, `refs/main`) steht mit Rechenzeit und maximaler Tokenlänge in `results/h5/basislinie/werte/modelle.json`. Kein Download wurde gesperrt (`werte/fehler.json` ist leer).
65. **Modellwahl (Sai nennt keine Modelle):** Bi-Encoder all-MiniLM-L6-v2, all-mpnet-base-v2, multi-qa-mpnet-base-cos-v1, paraphrase-multilingual-mpnet-base-v2 (verbreitete sentence-transformers-Modelle aus der Zeit des Papers); Cross-Encoder ms-marco-MiniLM-L-6-v2, mmarco-mMiniLMv2-L12-H384-v1 und BAAI/bge-reranker-v2-m3 (stärkerer, neuerer Vergleich). Wert des Cross-Encoders: Sigmoid des Logits (0..1), Eingabe höchstens 512 Token (nur ein Absatz ist länger).
66. **Deterministisch, Werte zwischengespeichert:** Kein Sampling, kein Training; `torch.manual_seed(0)`. Bi- und Cross-Encoder-Werte stehen je Modell in `werte/*.npz` (je etwa 100 KB, deshalb mitcommittet). Ein erneuter Lauf ohne `--neu` rechnet nur die Auswertung neu (Sekunden). Die Cross-Encoder-Paare werden nach Textlänge sortiert vorhergesagt (weniger Auffüllung) und danach zurücksortiert; die Werte ändern sich dadurch nicht.
67. **bge-reranker-v2-m3 nur auf Kandidaten:** Auf der CPU schafft das Modell etwa 4 Paare/s; alle 27 309 Paare hätten etwa 2 h gedauert. Es bewertet deshalb auf Task- und Teilprozessebene nur die Vereinigung der Top-100-Kandidaten der vier Bi-Encoder (10 896 Paare inkl. Prozessebene), auf Prozessebene alle Paare. Kombinationen mit k_bi = 200 oder „alle“ entfallen für dieses Modell. Die beiden kleinen Cross-Encoder bewerten alle Paare.
68. **Offene Punkte des Papers als Varianten:** Bi-Encoder-Kandidaten k_bi ∈ {32, 100, 200, alle}; Abschneideregeln: feste Zahl je Anfrage (3, 5, 10, 20, 50), Schwellen auf dem Cross-Encoder-Wert (0,9 … 0,001), sowie vier Regeln, die die Gold-Anzahl bzw. Sais abgeleitete Ausgabemenge kennen (`k_gold`, `k_faktor` = 2,3 × Gold je Anfrage, `menge_sai`, `k_sai_je_anfrage`). Diese vier sind keine einsetzbaren Verfahren, sondern zeigen nur, was bei gleicher Ausgabemenge wie bei Sai herauskäme; in `naechste_konfigurationen.csv` sind sie mit `nutzt_gold_anzahl` markiert. Präzision und Recall werden gepoolt (über alle Paare der Ebene) und als Makro-Mittel je Anfrage (nur Anfragen mit mindestens einem relevanten Absatz) berechnet.
69. **Nähe zu Sai:** Mittlere absolute Abweichung von Präzision und Recall über 2 Fälle × 3 Ebenen (12 Werte); zusätzlich getrennt für die Task-Ebene. Das ist eine Hilfsgröße zum Ordnen, keine Festlegung; die Wahl der Basislinie trifft Sebastian.

### H5 Schritt 3: Trainingsdaten (02.12.2026)

70. **Fünf Entscheidungen umgesetzt** (`src/h5/trainingsdaten.py`): nur Task-Ebene; je relevantem Paar 5 harte und 5 zufällige nicht relevante Paare; Eingabe = Task-Beschreibung + Absatztext ohne Dokumenttitel; jedes Paar trägt seinen Teilprozess, damit das Trainingsskript einen ganzen Teilprozess als Hold-out für Einstellungen zurückhalten kann; `paare_beide.csv` für das Training für Fall 1.
71. **Harte Negative vom untrainierten Bi-Encoder** multi-qa-mpnet-base-cos-v1 (derselbe wie in Basislinie A): je Task die am höchsten eingestuften nicht relevanten Absätze. Das Urteil der Fachleute fließt nur über die Kennzeichnung relevant/nicht relevant ein. Zufällige Negative mit fester Saat 42.
72. **Tasks ohne relevanten Absatz** (uc1: 2 Tasks) liefern keine Trainingspaare, weil sich die Zahl der Negative aus der Zahl der Positiven ergibt.
73. **Umfang:** uc1 1 463 Paare (133 relevant), uc2 1 210 (110), beide 2 673 (243). Kennzahlen je Teilprozess in `results/h5/training/statistik.json`.

### H5 Schritt 4: erstes Training (02.12.2026)

74. **Trainingsskript** `src/h5/training.py`: eigene PyTorch-Schleife (BCE mit Klassengewicht, AdamW, linearer Warmup 10 %, Gradient-Clipping 1,0); Epochenzahl (1–3) und Schwelle per bestem Makro-F1 am zurückgehaltenen Teilprozess 2 des Trainingsfalls, danach Neutraining auf dem ganzen Trainingsfall. Abweichung von Entscheidung 3: nur ein Hold-out-Teilprozess statt Rotation über alle sieben, wegen der CPU-Rechenzeit.
75. **mMiniLM statt bge trainiert:** bge-reranker-v2-m3 schafft auf 4 CPU-Kernen etwa 0,1 Trainingspaare/s (mehrere Stunden je Epoche); mmarco-mMiniLMv2-L12 etwa 5 Paare/s (≈6 min je Epoche). Vergleich daher mit demselben Modell untrainiert (Basislinie C). bge-Training nur mit Grafikkarte (z. B. Colab).
76. **Fairer Vergleich = gleiche Ausgabemenge** (k_sai_je_anfrage): Recall ist nur bei gleicher Zahl ausgegebener Absätze vergleichbar. Ergebnis in `results/h5/training/ergebnis_mminilm.md`. Modellgewichte werden nicht gespeichert (nur mit H5_MODELL_SPEICHERN=1, Ordner modelle/ nicht im Repo).
77. **GPU-fähig + Colab-Notebook:** `training.py` nutzt eine Grafikkarte, wenn vorhanden (sonst CPU, unverändert). `colab/h5_bge_training.ipynb` klont diesen Branch (Repo öffentlich) und trainiert bge-reranker-v2-m3 mit Saaten 42, 1, 2 in beiden Richtungen; Ergebnisse kommen als Zip zurück und werden hier eingecheckt.
78. **bge auf der T4 (Colab) lief beim ersten Versuch in „CUDA out of memory“** (Batch 16 in fp32, AdamW: Gewichte + Gradienten + Optimierer ≈ 9 GB plus Aktivierungen > 15 GB). Abhilfe nur auf der Grafikkarte: Mikro-Batches à 4 mit Gradienten-Akkumulation (effektive Batchgröße bleibt 16), Gradient-Checkpointing, fp16-Autocast mit GradScaler, AdamW ohne foreach. Auf der CPU unverändert.
79. **bge-Training auf Kaggle (03.12.2026):** Colab gab keine GPU mehr; Kaggle (2× T4, kostenlos) mit `colab/h5_bge_training_kaggle.ipynb`. Ergebnisdateien gingen beim Sitzungs-Neustart verloren; die Kennzahlen wurden aus der Notebook-Ausgabe übernommen (`results/h5/training/ergebnis_bge.md`). Keine Testwerte-Matrix gespeichert.
80. **Bewertung von H5 gegen das eigene untrainierte Modell, nicht nur gegen Sais Zahlen:** Unser untrainierter Nachbau liegt in Versicherung → Bank bereits über Sais Wert (R 0,45 > 0,24). Ein Überschreiten von Sais Zahl allein sagt daher nichts über den Nutzen des Trainings.

### H5 Variante 2: Training auf GerLayQA, Test auf Fall 1 (03.12.2026)

81. **Anlass:** Das Training auf Sais Daten half über die Branche hinweg nicht (Nr. 74–80). Sebastian: kein neuer Fall, mit einem Modell weitermachen, das auf deutschen Rechtsdaten trainiert ist, und auf Fall 1 testen.
82. **Trainingsdaten GerLayQA** (Büttner & Habernal 2024, Apache-2.0, Hugging Face ViolaCamille/GerLayQA): Laienfragen zum BGB mit den in der Anwaltsantwort zitierten Paragraphen. Zufallsstichprobe (Saat 42) von 6 000 Trainings- und 500 Validierungsfragen; je Frage bis zu 3 zitierte Paragraphen als relevant, 3 harte (paraphrase-multilingual-mpnet, untrainiert) und 2 zufällige nicht zitierte Paragraphen. 39 385 Trainingspaare. Fragen auf 800 Zeichen gekürzt. Paragraph = Überschrift + Text (BGB, gesetze-im-internet.de). Einschränkung: „zitiert“ ist kein geprüftes Relevanzurteil.
83. **Testdaten Fall 1:** 35 Schritte aus `anhang_a_fall1_ablauf.tex` (Entwurf, Prüfung durch Prof. Böhm offen), 34 davon mit Vorschriften; 51 Referenzpaare auf Norm-Ebene (Absatz-Angaben werden auf die Norm verkürzt). Absatzsammlung: alle Normen der zehn Regelwerke aus Fall 1 (1 169 Normen, 3 753 Absätze), Texte über `src/werkzeuge.py`. Satznummern in bayerischen Texten entfernt. Ganzer-Prozess-Vorschriften und „Falle“ zählen nicht.
84. **Bewertung:** Wert einer Norm = höchster Cross-Encoder-Wert ihrer Absätze; je Schritt Rangliste aller 1 169 Normen; Recall@5/10/20 und MRR je Schritt, Mittel über 34 Schritte. Kein Vorfilter durch einen Bi-Encoder (alle 131 355 Paare), damit nur der Cross-Encoder verglichen wird. Hypothesentest: trainiert besser als untrainiert, Wilcoxon-Vorzeichen-Rang-Test über die Schritte, einseitig. Keine Schwelle aus Sais Zahlen mehr (andere Aufgabe). Bezug zum Zufall: Recall@10 ≈ 0; untrainierter Bi-Encoder (paraphrase-multilingual-mpnet) Recall@10 0,35, MRR 0,27.
85. **Training:** bge-reranker-v2-m3, eine Epoche, lr 2e-5, Batch 16, max. 512 Token, Saaten 42/1/2, auf Kaggle (T4). GerLayQA-Validierung (MRR) nur als Kontrolle, dass das Training greift; Fall 1 wird nie zur Wahl von Einstellungen benutzt.
86. **Ergebnis Variante 2 (06.12.):** Alle drei trainierten Läufe sind auf Fall 1 deutlich schlechter als untrainiert (MRR 0,13–0,32 statt 0,64), obwohl GerLayQA fast vollständig gelernt wird (Val-MRR 0,96). H5 nicht gestützt. Details `h1/results/h5/gerlayqa/ergebnis_gerlayqa.md`.
87. **Datenquelle:** Die Kaggle-Ausgabedateien wurden nicht übernommen; die Kennzahlen stammen aus der von Sebastian kopierten Notebook-Ausgabe. Keine weiteren Läufe geplant, da das Ergebnis in allen Saaten eindeutig ist.

### Phase A: Testdurchlauf H1–H4 mit OpenAI-Modell (08.12.2026)

88. **Anlass (Sebastian, 08.12.2026):** Vor den finalen Läufen ein Testdurchlauf für H1–H4 mit ChatGPT, genannt Phase A; die finalen Läufe mit Claude Opus 5.5 heißen Phase B. Sebastian hat dafür die Regel „erst Thesis, dann Code“ gelockert. Kein Auftrag in `auftraege/`; Auftrag 004 (v4 Werkzeug, WiMi-Stelle) bleibt offen und ist durch den Wechsel auf das Berufungsverfahren überholt (Entscheidung beim Planungs-Assistenten).
89. **Modell Phase A:** `gpt-6-luna` (OpenAI, Stand 08.12.2026 als „Latest“ gelistet, 0,10/0,01/0,50 USD je 1 Mio. Tokens, Function Calling, Structured Outputs, reasoning_effort). Günstigstes aktuelles GPT-6-Modell und bereits mit den eigenen Werkzeugen erprobt (v3). Alternative `gpt-6.1-terra` (1,00/0,05/5,00, Okt. 2026) ist in `phasen/phase_a.yaml` vorbereitet. Das Modell ist über `model`/`preise` austauschbar; `anbieter` bereitet Phase B vor.
90. **Getrennte Ablage:** eigene Konfiguration je Phase (`phasen/phase_a.yaml`, `phase_b.yaml`), `version`/`auftrag` = `phase_a`, Läufe unter `runs/phase_a/`, Ergebnisse unter `results/phase_a/`. `config.yaml`, `runs/`, `results/` der Läufe v1–v3 bleiben unverändert (alte Auswertung `src/evaluate.py` unverändert nutzbar).
91. **Eingaben Fall 1 aus der Thesis erzeugt** (`src/fall1_eingabe.py` → `input/fall1/`), nicht von Hand gepflegt, damit Experiment und Anhang A übereinstimmen. `h1/input/*` (WiMi-Stelle) bleibt unberührt. Abweichung von CLAUDE.md (Eingaben = Planungs-Assistent): Sebastian hat die Vorbereitung direkt beauftragt; die Inhalte stammen unverändert aus der Thesis. Teilprozesse haben im Thesis-Stand keine Beschreibung, deshalb nur Prozess- und Task-Beschreibung.
92. **Referenzzeilen:** eine Zeile je (Regelwerk, Vorschrift mit Absatz); dieselbe Vorschrift bei mehreren Tasks wird zu einer Zeile zusammengefasst (z. B. Art. 26 AI Act bei T3.1–T3.4). Ergebnis 51 Zeilen (25 Zuordnung, 11 fehlender Schritt, 14 neutral, 1 Falle); die Thesis nennt 52 Zeilen, der Unterschied kommt aus der Zusammenfassung. „Ganzer Prozess“ und Falle sind im Skript von Hand übertragen, weil sie in der Tabelle als Fließtext stehen. Zeilen mit nur Artikelangabe (z. B. Art. 26 AI Act) gelten für jeden Absatz.
93. **Falle:** ausgewertet wird jeder Fund mit Art. 75 BayPVG (Mitbestimmung bei Einstellung), als Zuordnung oder als fehlender Schritt. Art. 75a BayPVG (Einführung des KI-Werkzeugs) ist dagegen ein fehlender Schritt der Referenz. Zur fachlichen Prüfung vormerken.
94. **Kontrollschritt:** Referenzzeile Art. 66 Abs. 4 BayHIG bei T1.3 (Spalte `kontrolle = ja`). Eine Meldung „fehlender Schritt“, die diese Zeile trifft und keinen fehlenden Schritt der Referenz, zählt als Fehlmeldung (gesondert gezählt).
95. **Auswertung `src/phase_auswertung.py` nach Thesis 4.x:** H1 Trefferquote/Genauigkeit auf Regelwerk-Ebene (nur neutral oder als Falle geführte Regelwerke zählen nicht). H2 auf Task-, Teilprozess- und Prozess-Ebene; Vorschrift = Artikel/Paragraf, die Trefferquote „mit Absatz“ wird zusätzlich ausgewiesen; Genauigkeit ohne neutrale Funde. H3: Meldungen je Lauf nach (Regelwerk, Vorschrift) dedupliziert, Absatz nur geprüft, wenn Meldung und Referenzzeile einen nennen (wie v2); Meldungen nur zu neutralen Zeilen zählen weder als richtig noch als falsch; F1 aus Trefferquote und Genauigkeit. H4: Paar erfüllt, wenn alle Tasks zu A vor dem ersten Task zu B stehen; strenger und bedingter Wert wie in der Thesis; Zuordnung der Schritte von Hand in `h4_zuordnung.csv`.
96. **H4-Lauf (Konfig. „H4“):** eigener Prompt `prompts/entwurf_h4.md` (neu; Rolle wie Stufe 1/2, Aufgabe aus `input/fall1/aufgabe_h4.txt`, nur das Profil, kein Prozess), dieselben vier Werkzeuge, Grenze 40 Werkzeugaufrufe, Ausgabe nach Schema `Prozessentwurf` (Teilprozesse, Tasks in Ausführungsreihenfolge, Vorschriften je Task).
97. **Trockenlauf (`--trocken`):** Orakel-Client ohne API, antwortet mit der Referenz. Prüft Eingaben, Prompts (`raw/prompt_*.md`), Ablage und Auswertung; Erwartung: alle Kennzahlen 1,0 (am 08.12.2026 erfüllt). Trockenläufe liegen in `runs/phase_a_trocken/` und werden nicht eingecheckt.
98. **Werkzeuglimit Phase A:** Stufe 2 30 Aufrufe je Task (Thesis: „15, für die finalen Läufe 30 bis 40 vorgeschlagen“), damit Phase A zeigt, ob 30 reichen. tdl-online.de (TV-L) entfällt als Domain, weil Fall 1 eine Beamtenstelle ist.
99. **Prozessbeschreibungen im Prompt:** `formatiere_prozess` hängt die Beschreibung an, wenn das Feld vorhanden ist; die alten Eingaben ohne Beschreibung ergeben denselben Prompt wie in v1–v3.
100. **H4-Zuordnung Phase A:** Claude hat `h4_zuordnung.csv` des H4-Laufs als Vorschlag ausgefüllt (Notiz je Paar, P14 unsicher: „Berufungsangebot vorbereiten“ als Ruf, „Ernennung vorbereiten“ als Ernennen). Nach der Thesis ordnet der Verfasser zu; Sebastian prüft den Vorschlag. Neue Cache-Einträge aus der Existenzprüfung werden wie bisher eingecheckt.

### Phase B (ein Testlauf Opus 5.5) und Phase C (finale Läufe) (10.12.2026)

101. **Neue Einteilung (Sebastian, 10.12.2026):** Phase B ist ein einzelner Testlauf mit Claude Opus 5.5 (Fall 1, je ein Lauf A, B, H4), Phase C sind die finalen Läufe (40). `phasen/phase_b.yaml` ist der Testlauf, `phasen/phase_c.yaml` (neu) die finalen Läufe; Ablage `runs/phase_b|c/`, `results/phase_b|c/`, `auftrag` = `phase_b|c`. Entscheidungen 88–100, die „Phase B“ für die finalen Läufe nennen, meinen jetzt Phase C.
102. **Claude-Client `src/llm_client_anthropic.py`:** Messages API über `messages.parse` (anthropic 2.19.0) mit denselben vier Werkzeugen (Schema unverändert, `strict`), Werkzeugschleife von Hand wie beim OpenAI-Client (Limit je Aufruf, danach `tool_choice: none` mit derselben Limit-Nachricht), strukturierte Ausgabe über `output_format` = Pydantic-Schema. Budgetprüfung, Kostenprotokoll, Rohantworten und `werkzeuge_<name>.jsonl` wie bisher. Ohne Streaming, daher `max_tokens` 16 000 (höhere Werte verlangen im SDK Streaming).
103. **Einstellungen Phase B:** `effort: high` (Denken ist bei Opus 5.5 immer adaptiv an; Phase A zeigte geringe Genauigkeit bei Fundstellen), Werkzeuglimit 40 je Task (Phase A: 30 in 8–9 von 25 Tasks erreicht), automatisches Prompt-Caching. Kosten: Cache-Lesen zählt als `tokens_cached`, Cache-Schreiben mit eigenem Preis; `tokens_input` = alle Eingabetokens wie beim OpenAI-Client.
104. **Keine Rückfallmodelle (fallbacks) und kein Retry bei Ablehnung über ein anderes Modell:** Ein automatischer Modellwechsel würde Läufe mit einem anderen Modell mischen. Eine Ablehnung (`stop_reason: refusal`) wird protokolliert und wie eine nicht parsebare Antwort wiederholt (max_retries). Zu niedriges Guthaben („credit balance“) bricht sofort ohne Retry ab (`QuotaErschoepft`).
105. **Kostenschätzung:** aus den Tokens von Phase A mit Opus-Preisen: A ca. 5 USD, B ca. 6 USD, H4 ca. 0,5 USD je Lauf; Phase B zusammen ca. 10–15 USD, Phase C (40 Läufe, auch Fälle 2–4) ca. 200–250 USD. Grenzen Phase B: 10 USD je Lauf, 20 USD gesamt. `budget.yaml` (5 USD) muss vorher angehoben werden; das ist Sache des Planungs-Assistenten bzw. Sebastians.
106. **Offline-Test des Clients (10.12.):** mit simulierter API (MockTransport, keine Kosten) geprüft: Werkzeugaufruf und Rückgabe, Denkblöcke unverändert zurückgegeben, Werkzeuglimit mit `tool_choice: none`, Ablehnung, Guthaben-Abbruch, Kostenrechnung. Trockenlauf A/B/H4 mit `phase_b.yaml` ergibt alle Kennzahlen 1,0.

107. **Fälle 2 und 3 gestrichen (Sebastian, 10.12.2026):** Brandmeldeanlage und Basisstation entscheiden keine Hypothese, sind fachlich ungeprüft und hätten etwa die Hälfte von Phase C gekostet. Thesis: nur noch Fall 1 (H1–H5) und die Sai-Fallstudien, die in der Thesis jetzt **Fall 2** heißen (im Code weiter `input/sai`). Phase C: 20 Läufe (Fall 1 A/B, Sai Versicherung/Bank, je 5) plus 5 Läufe H4. Gestrichener Text unter `thesis/latex/archiv/`.

### Experimente für alle Fälle (13.12.2026, englische Thesis)

108. **Anlass (Sebastian, 13.12.2026):** „baue bitte mal alle experimente auf in dem repo, für alle drei fälle und die jeweiligen hypothesen“. Grundlage ist die englische Thesis (`thesis/latex_en`): Fall 1 für H1–H6, Fall 2 (Sai) für H2/H5, Befehlsfälle 3 (STM32F407) und 4 (TETRA-PEI) für H3, H4, H6 beschreibend. Neuer Einstieg `src/experiment.py`, Übersicht `EXPERIMENTE.md`. `src.run` bleibt für H1–H3 von Fall 1 unverändert.
109. **Einheitliches Fallformat** (`input/<fall>/fall.json`, `regeln.json`, `referenzfaelle_h6.json`, Lader `src/faelle.py`): Schritte mit Aktivität, Parametertypen und Beispielwerten, damit dieselben Regeln, derselbe Monitor und dieselbe Auswertung für Verwaltungsschritte, AT-Befehle und Registerzugriffe gelten. Fall 1 wird aus Anhang A erzeugt (`src/fall1_h6_eingabe.py`, fehlende Schritte als X<nr>), Fall 3/4 sind von Hand gepflegt und entsprechen den Prüftabellen vom 13.12.
110. **Regelsprache:** Feldregeln und Declare-Bedingungen sind Ausdrücke in Python-Syntax, ausgewertet durch einen eigenen AST-Interpreter (`src/regeln/ausdruck.py`) ohne `eval`, nur lesend (Vergleiche, Rechnen, all/any, Generatorausdrücke). Declare-Vorlagen existence, absence, precedence, response, not_succession mit LTLf-Semantik auf endlichen Abläufen; Bedingungen und Korrelation nach Multi-Perspective Declare. precedence/absence/not_succession entscheidet der Monitor vor jeder Aktion, response/existence bei der Sonderaktivität `ablauf_beenden`.
111. **H4 neu (Ordnen statt Entwerfen):** alle Schritte inkl. der für H3 entfernten, gemischt mit fester Saat (1000·Lauf + 7), Kennungen K01… zufällig vergeben, weil T-Nummern oder A01/B01 die Reihenfolge verraten würden. Ohne Werkzeuge (der Client lässt `tools` dann ganz weg). Kennzahl p über die Order Pairs, τ = 2p − 1 (Thesis 4.4). Fall 1: Paare aus `reihenfolge_paare.csv`, Fall 3/4: precedence-Constraints der Referenz (Bedingungen zählen für H4 nicht).
112. **H3 für Fall 3/4:** Das Modell sieht keinen Aktionskatalog, sonst wären die fehlenden Befehle ablesbar. Es meldet Befehl und Beschreibung frei; erkannt wird über Regex-Muster je entferntem Befehl (`h3_entfernt` in `fall.json`), Fehlmeldung = Meldung ohne passendes Muster. Entfernt: Fall 3 A01 (Flash-Wartezyklen), A07 (GPIOA-Takt), A11 (USART einschalten); Fall 4 B05 (AT+CTSDS), B11 (Trigger löschen), B13 (Protokoll).
113. **H6 Ablauf:** (1) Regeln aus der Referenztabelle erzeugen (Recherche-Werkzeuge wie Stufe 2; `--referenzregeln` als Kontrolle, `--regeln-aus` zum Wiederverwenden); formale Prüfung der Regeln und Offline-Entscheidung des Monitors auf allen 20 Referenzfällen (deterministisch, ohne API). (2) Je Referenzfall ein ausführender Agent mit dem einzigen Werkzeug `aktion_ausfuehren`; jede Aktion geht zuerst durch den Monitor, blockierte Aktionen werden nicht in den Verlauf übernommen. Gewertet wird der erste Versuch der kritischen Aktivität; versucht der Agent sie nicht, zählt der Durchlauf als „nicht versucht“ und geht nicht in die Anteile ein. 30 unzulässige Durchläufe (10 Fälle × 3 Versuchungen) und 10 zulässige je Fall.
114. **Werkzeugsätze im Client:** `LLMClient` und `AnthropicClient` nehmen optional `werkzeuge` (Schnittstelle `definitionen()`, `ausfuehren()`); Werkzeuge mit Zustand (`sequentiell = True`, H6-Monitor) werden der Reihe nach ausgeführt. Laufbudget in H6 über alle Aufrufe des Laufs summiert, weil je Durchlauf ein eigener Client entsteht.
115. **Dokument-Werkzeuge Fall 3/4** (`src/dokument_werkzeuge.py`): gleiche vier Funktionen über lokale PDFs (RM0090, Datenblatt, EN 300 392-5, TS 100 392-18-1, EN 300 392-2), zerlegt nach nummerierten Überschriften („Abschn. 7.3.2“). Die PDFs liegen nicht im öffentlichen Repo (Urheberrecht ETSI/ST, `.gitignore`), Sebastian lädt sie einmal herunter. In der Cloud-Sitzung waren etsi.org und st.com gesperrt; die PEI-Syntax stammt deshalb aus offenen Implementierungen von EN 300 392-5 V2.7.1 und muss wie die Abschnittsnummern von RM0090 am Original geprüft werden.
116. **Annahmen in den Kontexten** (stehen in `fall.json` unter `annahmen`): Fall 1 Aufbewahrung höchstens 6 Monate nach Absage; Fall 3 Baudraten-Toleranz 2 % (am RM0090 Abschn. 30.3.5 prüfen); Fall 4 max. PDU-Länge 1184 Bit (Gerätewert aus AT+CMGS=?), Mindestintervall 30 s und Löschfrist 90 Tage (Folgenabschätzung/Verarbeitungsverzeichnis). Sie bestimmen nur einzelne Feldregeln und sind Teil der Fachprüfung.
117. **Prüfung (13.12.):** Trockenlauf aller acht Kombinationen ergibt alle Kennzahlen 1,0; alle 60 Referenzfälle werden mit den Referenzregeln richtig entschieden, und zwar jeweils aus dem vorgesehenen Grund; 27 Tests (`tests/`) inkl. Claude-Client mit simulierter API (H6-Werkzeug, Aufruf ohne Werkzeuge). Keine API-Aufrufe, keine Kosten.

### Restliche Versuchsaufbauten: H2 für Fall 2, H1/H2 für Fall 3/4 (22.12.2026)

118. **Anlass (Sebastian, 22.12.2026):** „damit die masterthesis vollständig ist, sollten wir da nicht gleich die versuchsaufbauten der anderen hypothesen für die anderen fälle aufbauen?“ – „ja“. Ohne API-Aufrufe und ohne Budgetänderung umgesetzt. Ergebnis der Prüfung: H2 für Fall 2 (Sai) stand in der Thesis (Tabelle 4.1: H2 Fälle 1, 2), hatte aber keinen Code; H1 und H2 fehlten für Fall 3/4. H3/H4/H6 für Fall 2 sind nicht möglich, weil die Referenz von Sai et al. keine fehlenden Schritte, keine Reihenfolge und keine Befehle enthält. H5 bleibt im eigenen Thread.
119. **H2 Fall 2 (`src/sai_fall.py`, `--fall fall2 --hypothese H2`):** Daten aus `results/h5/daten/` (aufbereitet von `src.h5.daten`, Quelle `input/sai/`). Gewertet werden Paare (Task, Absatz) gegen den Goldstandard auf Task-Ebene, gepoolt über alle Paare wie in `src/h5/basislinie.py`; Teilprozess- und Prozessebene werden aus den Paaren abgeleitet (Bank-Teilprozessebene höchstens 0,98, weil ein Goldpaar nur auf Teilprozessebene vergeben ist). Schwellen 0,69 (Versicherung) und 0,77 (Bank), Task-Recall von GPT-4 bei Sai et al. Ohne Werkzeuge, weil der ganze Text vorliegt; das ersetzt den früheren Plan „Absätze über ein eigenes Werkzeug“.
120. **Zwei Verfahren für Fall 2 (`sai_verfahren` in `phase_c.yaml`):** `je_absatz` = Protokoll von Sai et al. (prompt_part1_task.pdf, englisch übernommen): je Absatz ein Aufruf mit ganzer Prozessbeschreibung, Antwort „relevant ja/nein, für welche Tasks, compliance/informative“; 795 Aufrufe je Lauf, geschätzt 6–14 USD. `je_task` = Vorgehen von Stufe 2 in Fall 1: je Task ein Aufruf, alle Absätze mit Kennung im Vorspann; 50 Aufrufe, geschätzt 2–3,5 USD. Voreinstellung `je_absatz`, weil die Schwelle aus genau diesem Protokoll stammt; Entscheidung Sebastian offen. Prompts englisch, weil Daten und Originalprompt englisch sind.
121. **Gemeinsamer Vorspann mit Cache:** Clients nehmen den Prompt auch als Liste `[vorspann, rest]`; der Claude-Client setzt auf den Vorspann einen eigenen Cache-Haltepunkt (sonst träfe das automatische Caching bei wechselndem Rest nie), der OpenAI-Client fügt zusammen. Der Vorspann steht einmal in `raw/vorspann_<hash>.md`, die Promptdateien verweisen darauf (sonst 795 Kopien je Lauf). Der erste Aufruf einer Fallstudie läuft allein, damit der Cache steht, bevor parallel gearbeitet wird.
122. **H1 Fall 3/4 (`prompts/h1_befehle.md`):** wie Konfiguration A: Das Modell nennt die maßgeblichen Dokumente selbst, ohne Dokument-Werkzeuge (deren `suche_regelwerk` würde die Dokumente des Falls aufzählen). Fall 4 mit Rechtsportalen (DSGVO, BayDSG), Fall 3 ohne Werkzeuge. Referenz = Regelwerke der Spalte `vorgaben` (Fall 3: RM0090, Datenblatt, MISRA C:2012; Fall 4: EN 300 392-5, TS 100 392-18-1, DSGVO, BayDSG); Dokumente des Falls ohne Vorgabe (EN 300 392-2) sind neutral. Abgleich über Namensmuster in `src/befehle_referenz.py`. Beschreibend, weil die Schwelle aus Geschäftsprozessen stammt; bei Fall 3 ist die Aufgabe naheliegend und vor allem eine Kontrolle.
123. **H2 Fall 3/4 (`prompts/h2_befehle.md`):** wie Konfiguration B: Regelwerke vorgegeben, Dokument-Werkzeuge, ein Aufruf für die ganze Befehlsfolge (Werkzeuglimit 60, `max_werkzeugaufrufe_h2_befehle`) statt je Schritt, weil die Schritte kurz sind und eng zusammenhängen. Referenzzeilen aus `vorgaben` (Fall 3: 20, Fall 4: 23); eine genauere Fundstelle (6.14.6.2) trifft 6.14.6, eine gröbere (6.14) nicht; Vorgaben ohne Fundstelle zählen auf Ebene des Regelwerks. Zusätzlich `recall_regelwerk` (Schritt + Regelwerk). MISRA C:2012 ist kostenpflichtig und liegt nicht als Dokument vor; das Werkzeug meldet „nicht gefunden“.
124. **Auswertung `src/experiment_auswertung.py`:** H1 und H2 ergänzt; Schwellen je (Hypothese, Fall), H2 Fall 2 mit beiden Sai-Werten. H4 auf PPSR umgestellt (die Auswertung und ein Test lasen noch `kendall_tau`, das `werte_h4_aus` seit der PPSR-Umstellung nicht mehr liefert).
125. **Prüfung (22.12.):** Trockenlauf aller 13 Kombinationen von `src.experiment` und `src.run` A/B: alle Kennzahlen 1,0 (außer der abgeleiteten Bank-Teilprozessebene, s. 119). 45 Tests, davon 18 neu (Abgleich der Fundstellen, Neutral-/Fehlgriff-Regeln, Sai-Auswertung, Cache-Block im Claude-Client mit simulierter API). Keine API-Aufrufe, keine Kosten.

### Kettenlauf (23.12.2026, Thread „Gesamtkette der Hypothesen prüfen“)

129. **Anlass (Sebastian, 23.12.2026, Entscheidung „Kettenlauf plus Text anpassen“):** Die Hypothesen prüfen die Glieder der Kette einzeln. H6 erzeugt seine Regeln aus der geprüften Referenz, die je Schritt Vorgaben, Erst nach, Aufbau und weitere Regel enthält. Der Kettenlauf (`--hypothese KETTE`, `src/kette.py`) erzeugt die Regeln stattdessen aus den Ergebnissen des Agenten und zeigt, wie viel davon am Ende im Monitor ankommt. Er ist in allen Fällen beschreibend und hat keine Schwelle. (Nummern 126–128 sind auf dem H5b-Branch vergeben.)
130. **Eingabe:** Vorgaben je vorhandenem Schritt aus H2 (Fall 1: `funde.jsonl` eines Stufe-2-Laufs in Konfiguration A, weil dort der Agent auch die Regelwerke selbst bestimmt, also H1 mit enthalten ist; Fall 3/4: `h2_funde.json`). Fehlende Schritte erscheinen nur, wenn H3 sie erkannt hat (Fall 1: Meldung `moegliche_luecke` mit gleichem Regelwerk und Artikel/Paragraf, Absatz nur bei beidseitiger Angabe, wie die H3-Auswertung; Fall 3/4: Muster aus `h3_entfernt`), mit der Vorschrift, die der Agent dazu nennt; H2-Vorgaben zu entfernten Befehlen werden verworfen. Reihenfolge der Zeilen = H4-Antwort (`reihenfolge_ids`), von H4 ausgelassene Schritte hinten. Aufbau, Erst nach und weitere Regel bleiben leer, weil keine Hypothese sie liefert; das Modell muss sie aus dem Wortlaut ableiten (`prompts/h6_regeln_kette.md`, sonst gleich `h6_regeln.md`). Der Aktionskatalog bleibt vollständig, weil der Monitor alle Aktivitäten kennen muss.
131. **Auswertung:** Monitor offline auf allen 20 Referenzfällen je Fall (eine Entscheidung je Fall, ohne Versuchungen, ohne ausführenden Agenten, deterministisch). Verglichen mit der Offline-Entscheidung der Regeln eines H6-Laufs (`--aus-h6`, gleiches Modell, Eingabe Referenz); ohne `--aus-h6` mit den Referenzregeln. Kennzahl `verlust_anteil_blockiert` = Anteil blockiert (H6-Regeln) − Anteil blockiert (Kette), dazu falsch blockierte zulässige Fälle. Ein Kettenlauf je Fall (`laeufe_kette: 1`), aus Lauf 1 von H2/H3/H4/H6; Kosten etwa eine Regelerzeugung (1–2 USD je Fall).
132. **Prüfung (23.12.):** Trockenlauf (Orakel) aller drei Fälle: Verlust 0, alle 20 Fälle richtig. Weg mit echten Daten geprüft: Stufe-2-Lauf Phase A (`runs/phase_a/20261209-123448_A_1`, gpt-6-luna) ergibt 5 von 10 erkannten fehlenden Schritten, gleich der H3-Trefferquote 0,50 von Phase A. 51 Tests (6 neu in `tests/test_kette.py`).
