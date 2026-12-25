"""Zerlegt RM0090 (Text aus `pdftotext -layout`) in nummerierte Abschnitte.

Aufruf: python split.py rm0090.txt abschnitte.json
Das PDF selbst liegt nicht im Repository (Urheberrecht STMicroelectronics).
"""
import json
import re
import sys

KOPF = re.compile(r'^\s{0,4}(\d{1,2}(?:\.\d{1,2}){0,3})\s{1,16}([A-Z][^\n]{2,120}?)\s*$')


def _schluessel(n):
    return [int(x) for x in n.split('.')]


def _plausibel(vorher, nr):
    a, b = _schluessel(vorher), _schluessel(nr)
    if b[0] == a[0]:
        # wie im Vortest vom 19.12.2026 (ergibt 1 237 Abschnitte)
        return (len(b) <= len(a) + 1 and b[:len(a)] != a[:len(b)]) or (b[:len(a)] == a and b[-1] == 1) \
            or (b > a and len(b) <= len(a) + 1)
    if b[0] == a[0] + 1:
        return len(b) <= 2
    return False


def zerlege(text):
    seiten = text.split('\f')
    start = next(i for i, s in enumerate(seiten)
                 if re.search(r'^\s*1\s+Documentation conventions\s*$', s, re.M) and '. . .' not in s)
    abschnitte, akt = [], None
    for si in range(start, len(seiten)):
        for zeile in seiten[si].split('\n'):
            z = zeile.rstrip()
            if re.search(r'RM0090 Rev \d+', z) or re.match(r'^\s*\d+/17\d\d\s', z):
                continue
            m = KOPF.match(z)
            if m and not re.search(r'\.\s\.\s\.', z) and len(z.split()) < 20 and not re.match(r'.*\s{3,}\S', m.group(2)):
                nr = m.group(1)
                if (akt is None and nr == '1') or (akt is not None and _plausibel(akt['nr'], nr)):
                    akt = {'nr': nr, 'titel': m.group(2).strip(), 'seite': si + 1, 'text': []}
                    abschnitte.append(akt)
                    continue
            if akt:
                akt['text'].append(z.strip())
    return [{'nr': a['nr'], 'titel': a['titel'], 'seite': a['seite'],
             'text': re.sub(r'\n{2,}', '\n', '\n'.join(a['text'])).strip()} for a in abschnitte]


if __name__ == '__main__':
    aus = zerlege(open(sys.argv[1], encoding='utf-8', errors='replace').read())
    json.dump(aus, open(sys.argv[2], 'w'), ensure_ascii=False)
    print(len(aus), 'Abschnitte')
