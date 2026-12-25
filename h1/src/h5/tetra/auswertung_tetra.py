"""Vorab festgelegte Auswertung der H5b-Wiederholung mit TETRA (Fall 4). Vor dem Lauf geschrieben.

Kennzahl je Schritt: Rang des am besten platzierten Referenzabschnitts unter allen Abschnitten von PEI und LIP.
Trainiert: Median dieses Rangs über die drei Saaten 42, 1, 2. Untrainiert: ein Lauf (deterministisch).
Entscheidung: einseitiger Wilcoxon-Vorzeichen-Rang-Test (trainiert < untrainiert), die Wiederholung stützt H5b bei p < 0,05.
Zusätzlich berichtet (nicht entscheidend): Test je Saat, MRR, R@10, Median der Ränge.

Aufruf: python -m src.h5.tetra.auswertung_tetra --ordner results/h5/tetra/laeufe
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

SAATEN = (42, 1, 2)
ALPHA = 0.05


def raenge(erg, test):
    return {sid: min(rg) for sid, rg in erg[test]['raenge']}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ordner', required=True)
    ap.add_argument('--test', default='tetra')
    ap.add_argument('--modell', default='bge-reranker-v2-m3')
    a = ap.parse_args()
    o = Path(a.ordner)
    u_json = json.load(open(o / f'untrainiert_{a.modell}.json'))
    u = raenge(u_json['untrainiert'], a.test)
    t_json = {s: json.load(open(o / f'trainiert_{a.modell}_saat{s}.json')) for s in SAATEN}
    t = {s: raenge(j['trainiert'], a.test) for s, j in t_json.items()}
    pruef = {j.get('sha256_testschritte') for j in [u_json, *t_json.values()]}
    ids = sorted(u)
    x_u = np.array([u[i] for i in ids], float)
    x_t = np.array([np.median([t[s][i] for s in SAATEN]) for i in ids], float)
    p = wilcoxon(x_t, x_u, alternative='less').pvalue

    z = [f'# H5b-Wiederholung mit TETRA ({a.test}, {len(ids)} Schritte)', '',
         f'Prüfsumme der Testschritte in allen Läufen: {", ".join(sorted(map(str, pruef)))}', '',
         '## Entscheidung (vorab festgelegt)', '',
         f'- Median-Rang untrainiert {np.median(x_u):g}, trainiert (Median über Saaten) {np.median(x_t):g}',
         f'- besser {int((x_t < x_u).sum())}, gleich {int((x_t == x_u).sum())}, schlechter {int((x_t > x_u).sum())}',
         f'- einseitiger Wilcoxon p = {p:.4f} -> Wiederholung {"stützt H5b" if p < ALPHA else "stützt H5b nicht"}', '',
         '## Zusätzlich berichtet', '', '| Lauf | MRR | R@10 | Median-Rang | p (Wilcoxon, einseitig) |', '|---|---|---|---|---|',
         f"| untrainiert | {u_json['untrainiert'][a.test]['mrr']:.3f} | {u_json['untrainiert'][a.test]['r10']:.3f} | {np.median(x_u):g} | |"]
    for s in SAATEN:
        xs = np.array([t[s][i] for i in ids], float)
        e = t_json[s]['trainiert'][a.test]
        z.append(f"| trainiert Saat {s} | {e['mrr']:.3f} | {e['r10']:.3f} | {np.median(xs):g} | {wilcoxon(xs, x_u, alternative='less').pvalue:.4f} |")
    z += ['', '## Ränge je Schritt', '', '| Schritt | untrainiert | ' + ' | '.join(f'Saat {s}' for s in SAATEN) + ' | Median |',
          '|---|---|' + '---|' * (len(SAATEN) + 1)]
    for i, xu, xt in zip(ids, x_u, x_t):
        z.append(f'| {i} | {xu:g} | ' + ' | '.join(str(t[s][i]) for s in SAATEN) + f' | {xt:g} |')
    text = '\n'.join(z) + '\n'
    (o / f'auswertung_{a.test}.md').write_text(text, encoding='utf-8')
    print(text)


if __name__ == '__main__':
    main()
