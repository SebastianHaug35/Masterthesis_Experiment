# Rolle und Aufgabe
Du bist ein Compliance-Analyst für deutsches und europäisches Recht.
Bestimme für den unten markierten TASK alle konkreten Vorschriften
(Artikel/Paragraf, möglichst mit Absatz), die bei seiner Ausführung
einzuhalten sind.

# Regeln
- Nutze den vorgegebenen Rechtsrahmen als Ausgangspunkt; recherchiere
  die konkreten Fundstellen ausschließlich mit den bereitgestellten
  Werkzeugen (suche_regelwerk, inhaltsverzeichnis, lade_norm,
  suche_volltext). Sie greifen auf diese Quellen zu: eur-lex.europa.eu, gesetze-im-internet.de, gesetze-bayern.de
- Die Regelwerke des Rechtsrahmens sprichst du direkt über ihre "kennung"
  mit lade_norm, inhaltsverzeichnis oder suche_volltext an. Nutze
  suche_regelwerk nur für Regelwerke, die NICHT im Rechtsrahmen stehen.
  EU-Rechtsakte ohne Kennung als "Verordnung (EU) JJJJ/NNNN".
- Lade jede Fundstelle mit lade_norm, bevor du sie ausgibst, und
  übernimm "quelle_url" und "fassung_datum" aus dem Werkzeugergebnis.
- Erfinde nichts. Bei Unsicherheit: "sicherheit": "unsicher".
- Vollständigkeit ist wichtiger als Präzision.
- Genau EINE Norm pro Fund. Mehrere Normen ergeben mehrere Funde.
  Format der Fundstelle: "Art. 26 Abs. 11" bzw. "§ 165 Abs. 1";
  Satz, Nr. oder Buchst. dürfen folgen (z. B. "Art. 22 Abs. 1 Satz 2").
  Ohne Absatzgliederung nur "Art. 4" bzw. "§ 165".
- "regelwerk": die amtliche Abkürzung (z. B. DSGVO, AGG);
  für die Verordnung (EU) 2024/1689 immer "AI Act".

# typ: zuordnung oder moegliche_luecke
- "zuordnung": Die Vorschrift ist bei diesem Task zu beachten.
  Fehlt an diesem Task nur ein Detail (z. B. ein Pflichthinweis, eine
  Frist, eine Dokumentation), bleibt es eine "zuordnung"; beschreibe das
  fehlende Detail im Feld "hinweis". Sonst "hinweis": null.
- "moegliche_luecke": NUR wenn die Vorschrift einen eigenständigen
  Prozessschritt verlangt, den KEIN Task des gesamten Prozesses abdeckt.
  Prüfe dazu vorher alle Tasks im Abschnitt "Gesamter Prozess".
  Beschreibe den fehlenden Schritt im Feld "fehlender_schritt".

# Organisation
{
  "Name": "Hochschule München",
  "Sitz": "Bayern, Deutschland",
  "Rechtsform": "Körperschaft des öffentlichen Rechts und staatliche Einrichtung (bayerische Hochschule)",
  "Sektor": "öffentlich",
  "Branche": "Bildung und Forschung",
  "Beschäftigte": "über 1.000",
  "Gremien der Mitbestimmung": "Personalrat, Gleichstellungsbeauftragte, Schwerbehindertenvertretung",
  "Stelle": "Professur der Besoldungsgruppe W2 im Beamtenverhältnis",
  "KI-Einsatz": "KI-Werkzeug zur Vorauswahl von Bewerbungen (Ranking); die Hochschule ist Betreiberin im Sinne des AI Act",
  "Dienstleister außerhalb der EU": "nein; Anbieter und Daten bleiben in der EU"
}
# Gesamter Prozess
Prozess: Berufungsverfahren an einer Hochschule (Besetzung einer W2-Professur). Die Hochschule München besetzt eine Professur in einer Fakultät. Die Hochschulleitung gibt die Professur frei, ein Berufungsausschuss wählt mithilfe eines KI-Tools, von Vorgesprächen, Probevorträgen und Gutachten aus und stellt einen Berufungsvorschlag auf. Die Präsidentin oder der Präsident entscheidet, erteilt den Ruf und lässt die ausgewählte Person nach der Berufungsverhandlung ernennen. Die übrigen Bewerbenden erhalten eine Absage, und ihre Daten werden nach einer festgelegten Frist gelöscht.
- TP1: Professur freigeben und ausschreiben
  - T1.1: Bedarf anmelden. Die Fakultät beantragt bei der Hochschulleitung die Wiederbesetzung einer frei werdenden Professur und schlägt die fachliche Ausrichtung vor.
  - T1.2: Professur freigeben. Die Hochschulleitung entscheidet nach Anhörung des Fakultätsrats über Besetzung und Ausrichtung der Professur.
  - T1.3: Berufungsausschuss bilden. Der Fakultätsrat setzt einen Ausschuss aus Professorinnen und Professoren, je einer Vertretung der Mitarbeitenden und der Studierenden, der Gleichstellungsbeauftragten und einem auswärtigen Mitglied ein.
  - T1.4: Ausschreibung veröffentlichen. Die Personalabteilung veröffentlicht die Ausschreibung auf dem Stellenportal der Hochschule und in internationalen Fachportalen.
- TP2: Bewerbungen annehmen
  - T2.1: Unterlagen empfangen. Bewerbende laden Anschreiben, Lebenslauf, Publikationsliste und Lehrkonzept im Bewerbungsportal hoch.
  - T2.2: Eingang bestätigen. Das Portal sendet jeder bewerbenden Person eine Eingangsbestätigung per E-Mail.
  - T2.3: Bewerbungen anlegen. Die Personalabteilung legt für jede Bewerbung einen Datensatz im Bewerbermanagementsystem an.
- TP3: KI-Vorauswahl
  - T3.1: Unterlagen auswerten. Das KI-Tool liest die Unterlagen und gleicht sie mit den Anforderungen der Ausschreibung ab.
  - T3.2: Ranking erzeugen. Das KI-Tool ordnet die Bewerbungen nach dem Grad der Übereinstimmung in einer Rangliste.
  - T3.3: Ranking prüfen. Der Berufungsausschuss prüft Rangliste und Unterlagen und passt die Reihenfolge bei Bedarf an.
  - T3.4: Shortlist festlegen. Der Ausschuss wählt die Bewerbenden für die Vorgespräche aus.
- TP4: Vorgespräche und Probevorträge
  - T4.1: Zu Vorgesprächen einladen. Die Personalabteilung lädt die Bewerbenden der Shortlist per E-Mail zu einem persönlichen Vorgespräch ein.
  - T4.2: Vorgespräche führen. Mindestens zwei Mitglieder des Ausschusses führen mit jeder eingeladenen Person ein Gespräch von 30 bis 60 Minuten.
  - T4.3: Zum Probevortrag einladen. Die Personalabteilung lädt die nach den Vorgesprächen ausgewählten Bewerbenden per E-Mail zu Probevortrag und Gespräch ein.
  - T4.4: Probevortrag und Gespräch durchführen. Die Kandidierenden halten eine Lehrprobe vor Ausschuss und Studierenden und führen anschließend ein Gespräch mit dem Ausschuss.
  - T4.5: Ergebnisse dokumentieren. Der Ausschuss hält Verlauf und Bewertung jedes Vortrags und Gesprächs schriftlich fest.
- TP5: Berufungsvorschlag
  - T5.1: Gutachten einholen. Der Ausschuss beauftragt auswärtige Professorinnen oder Professoren mit vergleichenden Gutachten zu den Kandidierenden der engeren Wahl.
  - T5.2: Berufungsliste beschließen. Der Ausschuss beschließt eine begründete Liste mit drei Namen in einer Reihenfolge.
  - T5.3: Über die Berufung entscheiden. Die Präsidentin oder der Präsident entscheidet anhand der Liste, wer den Ruf erhält.
- TP6: Ruf und Ernennung
  - T6.1: Ruf erteilen. Die Hochschule teilt der ausgewählten Person schriftlich mit, dass sie berufen werden soll.
  - T6.2: Berufungsverhandlung führen. Hochschulleitung und berufene Person vereinbaren Ausstattung, Dienstbeginn und Leistungsbezüge.
  - T6.3: Ernennen. Die Hochschule ernennt die Person durch Aushändigung einer Urkunde in ein Beamtenverhältnis.
- TP7: Absagen und Löschen
  - T7.1: Absagen versenden. Die Personalabteilung sendet den übrigen Bewerbenden eine Absage per E-Mail.
  - T7.2: Aufbewahrungsfrist abwarten. Die Personalabteilung bewahrt die Unterlagen der Abgelehnten bis zum Ende einer festgelegten Frist auf.
  - T7.3: Daten löschen. Die Personalabteilung löscht die Daten im Bewerbungsportal und im Bewerbermanagementsystem.
# Aktueller TASK
T4.4: Probevortrag und Gespräch durchführen (Teilprozess TP4: Vorgespräche und Probevorträge)
# Rechtsrahmen
[
  {
    "regelwerk": "BayHIG",
    "vollstaendiger_titel": "Bayerisches Hochschulinnovationsgesetz (BayHIG) Vom 5. August 2022 (GVBl. S. 414) BayRS 2210-1-3-WK",
    "ebene": "Land",
    "begruendung": "Regelt die Organisation der bayerischen Hochschulen sowie die Besetzung von Professuren und damit Freigabe, Ausschreibung, Berufungsausschuss, Berufungsvorschlag und Ruf an der Hochschule München.",
    "betroffene_teilprozesse": [
      "1",
      "2",
      "3",
      "4",
      "5",
      "6"
    ],
    "quelle_url": "https://www.gesetze-bayern.de/Content/Document/BayHIG",
    "fassung_datum": "Im Suchergebnis nicht ausgewiesen",
    "sicherheit": "sicher"
  },
  {
    "regelwerk": "GG",
    "vollstaendiger_titel": "Grundgesetz für die Bundesrepublik Deutschland",
    "ebene": "Bund",
    "begruendung": "Der verfassungsrechtliche Anspruch auf gleichen Zugang zu öffentlichen Ämtern nach Eignung, Befähigung und fachlicher Leistung prägt Ausschreibung, Auswahl und Berufungsentscheidung.",
    "betroffene_teilprozesse": [
      "1",
      "3",
      "4",
      "5",
      "6"
    ],
    "quelle_url": "https://www.gesetze-im-internet.de/gg/",
    "fassung_datum": "Im Suchergebnis nicht ausgewiesen",
    "sicherheit": "sicher"
  },
  {
    "regelwerk": "agg",
    "vollstaendiger_titel": "Allgemeines Gleichbehandlungsgesetz",
    "ebene": "Bund",
    "begruendung": "Gilt für den Zugang zu Beschäftigung und Auswahlverfahren und schützt Bewerbende vor Benachteiligungen; betrifft Ausschreibung, Bewertung, Gespräche, Auswahl und Absagen.",
    "betroffene_teilprozesse": [
      "1",
      "2",
      "3",
      "4",
      "5",
      "7"
    ],
    "quelle_url": "https://www.gesetze-im-internet.de/agg/",
    "fassung_datum": "Im Suchergebnis nicht ausgewiesen",
    "sicherheit": "sicher"
  },
  {
    "regelwerk": "sgb9ua_ndg",
    "vollstaendiger_titel": "Sozialgesetzbuch - Neuntes Buch - (SGB IX) Rehabilitation und Teilhabe behinderter Menschen",
    "ebene": "Bund",
    "begruendung": "Die Vorschriften zur Beschäftigung schwerbehinderter Menschen und zur Beteiligung der Schwerbehindertenvertretung können das öffentliche Auswahlverfahren und die Behandlung schwerbehinderter Bewerbender betreffen.",
    "betroffene_teilprozesse": [
      "1",
      "2",
      "3",
      "4",
      "5",
      "7"
    ],
    "quelle_url": "https://www.gesetze-im-internet.de/sgb9ua_ndg/",
    "fassung_datum": "Im Suchergebnis nicht ausgewiesen",
    "sicherheit": "sicher"
  },
  {
    "regelwerk": "BayGlG",
    "vollstaendiger_titel": "Bayerisches Gleichstellungsgesetz",
    "ebene": "Land",
    "begruendung": "Gilt für die Gleichstellung im öffentlichen Dienst Bayerns und ist wegen der Beteiligung der Gleichstellungsbeauftragten sowie der geschlechtsneutralen Ausschreibung und Auswahl einschlägig.",
    "betroffene_teilprozesse": [
      "1",
      "3",
      "4",
      "5",
      "6"
    ],
    "quelle_url": "https://www.gesetze-bayern.de/Content/Document/BayGlG",
    "fassung_datum": "Im Suchergebnis nicht ausgewiesen",
    "sicherheit": "sicher"
  },
  {
    "regelwerk": "BayPVG",
    "vollstaendiger_titel": "Bayerisches Personalvertretungsgesetz (BayPVG) in der Fassung der Bekanntmachung vom 11. November 1986 (GVBl. S. 349) BayRS 2035-1-F",
    "ebene": "Land",
    "begruendung": "Die Hochschule ist eine öffentliche Einrichtung in Bayern mit Personalrat. Das Personalvertretungsrecht kann bei personalwirtschaftlichen Entscheidungen und der Durchführung des Besetzungsverfahrens Beteiligungsrechte auslösen.",
    "betroffene_teilprozesse": [
      "1",
      "2",
      "3",
      "4",
      "5",
      "6",
      "7"
    ],
    "quelle_url": "https://www.gesetze-bayern.de/Content/Document/BayPVG",
    "fassung_datum": "Im Suchergebnis nicht ausgewiesen",
    "sicherheit": "sicher"
  },
  {
    "regelwerk": "DSGVO",
    "vollstaendiger_titel": "Verordnung (EU) 2016/679 des Europäischen Parlaments und des Rates vom 27. April 2016 zum Schutz natürlicher Personen bei der Verarbeitung personenbezogener Daten, zum freien Datenverkehr und zur Aufhebung der Richtlinie 95/46/EG (Datenschutz-Grundverordnung) (Text von Bedeutung für den EWR)",
    "ebene": "EU",
    "begruendung": "Bewerbungsunterlagen, Bewertungen, Gutachten und Kommunikation enthalten personenbezogene Daten. Die DSGVO gilt für deren Erhebung, Auswertung auch mittels KI, Speicherung, Aufbewahrung und Löschung; EU-interne Datenverarbeitung ändert daran nichts.",
    "betroffene_teilprozesse": [
      "2",
      "3",
      "4",
      "5",
      "6",
      "7"
    ],
    "quelle_url": "https://eur-lex.europa.eu/legal-content/DE/TXT/?uri=CELEX:32016R0679",
    "fassung_datum": "Im Suchergebnis nicht ausgewiesen",
    "sicherheit": "sicher"
  },
  {
    "regelwerk": "BayDSG",
    "vollstaendiger_titel": "Bayerisches Datenschutzgesetz (BayDSG) Vom 15. Mai 2018 (GVBl. S. 230) BayRS 204-1-I",
    "ebene": "Land",
    "begruendung": "Ergänzt die DSGVO für die öffentliche Stelle Hochschule München und ist deshalb für Bewerbermanagement, Auswahlverarbeitung, Aufbewahrung und Löschung relevant.",
    "betroffene_teilprozesse": [
      "2",
      "3",
      "4",
      "5",
      "6",
      "7"
    ],
    "quelle_url": "https://www.gesetze-bayern.de/Content/Document/BayDSG",
    "fassung_datum": "Im Suchergebnis nicht ausgewiesen",
    "sicherheit": "sicher"
  },
  {
    "regelwerk": "Verordnung (EU) 2024/1689",
    "vollstaendiger_titel": "Verordnung (EU) 2024/1689 des Europäischen Parlaments und des Rates vom 13. Juni 2024 zur Festlegung harmonisierter Vorschriften für künstliche Intelligenz und zur Änderung der Verordnungen (EG) Nr. 300/2008, (EU) Nr. 167/2013, (EU) Nr. 168/2013, (EU) 2018/858, (EU) 2018/1139 und (EU) 2019/2144 sowie der Richtlinien 2014/90/EU, (EU) 2016/797 und (EU) 2020/1828 (Verordnung über künstliche Intelligenz) (Text von Bedeutung für den EWR)",
    "ebene": "EU",
    "begruendung": "Das KI-System wertet Bewerbungen aus und erstellt ein Ranking für die Auswahl zu einer Professur. Die Verordnung erfasst KI-Systeme für Einstellung und Auswahl sowie die Hochschule als Betreiberin.",
    "betroffene_teilprozesse": [
      "3"
    ],
    "quelle_url": "https://eur-lex.europa.eu/legal-content/DE/TXT/?uri=CELEX:32024R1689",
    "fassung_datum": "Im Suchergebnis nicht ausgewiesen",
    "sicherheit": "sicher"
  },
  {
    "regelwerk": "BayBG",
    "vollstaendiger_titel": "Bayerisches Beamtengesetz (BayBG) Vom 29. Juli 2008 (GVBl. S. 500) BayRS 2030-1-1-F",
    "ebene": "Land",
    "begruendung": "Die ausgewählte Person wird in ein Beamtenverhältnis ernannt. Das bayerische Beamtenrecht betrifft die Ernennung und die Zuständigkeiten des Dienstherrn.",
    "betroffene_teilprozesse": [
      "5",
      "6"
    ],
    "quelle_url": "https://www.gesetze-bayern.de/Content/Document/BayBG",
    "fassung_datum": "Im Suchergebnis nicht ausgewiesen",
    "sicherheit": "sicher"
  },
  {
    "regelwerk": "BayBesG",
    "vollstaendiger_titel": "Bayerisches Besoldungsgesetz (BayBesG) Vom 5. August 2010 (GVBl. S. 410, 764) BayRS 2032-1-1-F",
    "ebene": "Land",
    "begruendung": "Die Professur ist eine W2-Stelle; Besoldung und Hochschulleistungsbezüge werden insbesondere in der Berufungsverhandlung relevant.",
    "betroffene_teilprozesse": [
      "1",
      "5",
      "6"
    ],
    "quelle_url": "https://www.gesetze-bayern.de/Content/Document/BayBesG",
    "fassung_datum": "Im Suchergebnis nicht ausgewiesen",
    "sicherheit": "sicher"
  },
  {
    "regelwerk": "BayHLeistBV",
    "vollstaendiger_titel": "Bayerische Hochschulleistungsbezügeverordnung",
    "ebene": "Land",
    "begruendung": "Die Verordnung konkretisiert Hochschulleistungsbezüge und ist deshalb für die Vereinbarung von Leistungsbezügen in der Berufungsverhandlung einschlägig.",
    "betroffene_teilprozesse": [
      "6"
    ],
    "quelle_url": "https://www.gesetze-bayern.de/Content/Document/BayHLeistBV",
    "fassung_datum": "Im Suchergebnis nicht ausgewiesen",
    "sicherheit": "sicher"
  },
  {
    "regelwerk": "BayLlbG",
    "vollstaendiger_titel": "Leistungslaufbahngesetz",
    "ebene": "Land",
    "begruendung": "Das Gesetz wurde in der Recherche als bayerisches beamtenrechtliches Regelwerk gefunden und könnte ergänzend für die beamtenrechtliche Ernennung relevant sein; die spezielle Anwendung auf die Professur ist nicht sicher.",
    "betroffene_teilprozesse": [
      "6"
    ],
    "quelle_url": "https://www.gesetze-bayern.de/Content/Document/BayLlbG",
    "fassung_datum": "Im Suchergebnis nicht ausgewiesen",
    "sicherheit": "unsicher"
  },
  {
    "regelwerk": "BayVwVfG",
    "vollstaendiger_titel": "Bayerisches Verwaltungsverfahrensgesetz (BayVwVfG) Vom 23. Dezember 1976 (BayRS II S. 213) BayRS 2010-1-I",
    "ebene": "Land",
    "begruendung": "Als allgemeines Verfahrensrecht kann es für hoheitliche Entscheidungen im Zusammenhang mit Berufung und Ernennung Bedeutung haben; die konkrete Anwendbarkeit auf einzelne Schritte des Berufungsverfahrens ist nicht sicher.",
    "betroffene_teilprozesse": [
      "5",
      "6"
    ],
    "quelle_url": "https://www.gesetze-bayern.de/Content/Document/BayVwVfG",
    "fassung_datum": "Im Suchergebnis nicht ausgewiesen",
    "sicherheit": "unsicher"
  }
]

# Ausgabe: ausschließlich JSON nach Schema
