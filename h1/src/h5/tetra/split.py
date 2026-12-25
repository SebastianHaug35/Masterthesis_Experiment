"""Zerlegt die ETSI-Dokumente von Fall 4 (Text aus `pdftotext -layout`) in nummerierte Abschnitte.

Grundlage ist das Inhaltsverzeichnis: jede Zeile "Nummer Titel .... Seite" ergibt einen Abschnitt.
Im Haupttext wird die Überschrift in der Reihenfolge des Verzeichnisses gesucht; der Text bis zur
nächsten gefundenen Überschrift gehört zum Abschnitt. Die PDFs liegen nicht im Repository (ETSI).

Aufruf: python split.py en_30039205v020701p.txt PEI abschnitte.json
"""
import json
import re
import sys

TOC = re.compile(r'^\s{0,4}((?:Annex [A-Z])|(?:[A-Z]?\d{0,2}(?:\.\d{1,2}){0,5}))\s+(\S.*?)\s*\.{4,}\s*\d+\s*$')
NR = re.compile(r'^(?:Annex [A-Z]|[A-Z](?:\.\d{1,2}){1,5}|\d{1,2}(?:\.\d{1,2}){0,5})$')


def _norm(s):
    return re.sub(r'[^a-z0-9+]', '', s.lower())


def inhaltsverzeichnis(seiten):
    eintraege, toc_seiten = [], set()
    for si, s in enumerate(seiten[:40]):
        for z in s.split('\n'):
            m = TOC.match(z)
            if m and NR.match(m.group(1)):
                eintraege.append((m.group(1), re.sub(r'\s+', ' ', m.group(2)).strip(' .')))
                toc_seiten.add(si)
    return eintraege, max(toc_seiten)


def zerlege(text, praefix):
    seiten = text.split('\f')
    toc, letzte = inhaltsverzeichnis(seiten)
    zeilen = []
    for si in range(letzte + 1, len(seiten)):
        for z in seiten[si].split('\n'):
            if re.search(r'ETSI (EN|TS) \d{3} \d{3}', z) or not z.strip():
                continue
            zeilen.append((si + 1, z.rstrip()))
    abschnitte, k = [], 0
    for i, (nr, titel) in enumerate(toc):
        kopf = _norm(nr + titel)[:40]
        for j in range(k, len(zeilen)):
            z = zeilen[j][1].strip()
            if z.startswith(nr.split()[0]) and _norm(z)[:len(kopf)] == kopf:
                abschnitte.append({'nr': nr, 'titel': titel, 'seite': zeilen[j][0], 'zeile': j})
                k = j + 1
                break
    aus = []
    for a, b in zip(abschnitte, abschnitte[1:] + [None]):
        ende = b['zeile'] if b else len(zeilen)
        txt = '\n'.join(re.sub(r'\s{2,}', ' ', z.strip()) for _, z in zeilen[a['zeile'] + 1:ende])
        aus.append({'nr': f"{praefix} {a['nr']}", 'titel': a['titel'], 'seite': a['seite'], 'text': txt.strip()})
    return aus, len(toc)


if __name__ == '__main__':
    aus, n = zerlege(open(sys.argv[1], encoding='utf-8', errors='replace').read(), sys.argv[2])
    json.dump(aus, open(sys.argv[3], 'w'), ensure_ascii=False)
    print(len(aus), 'von', n, 'Abschnitten gefunden')
