"""H5b-Wiederholung mit TETRA (Fall 4): Cross-Encoder auf erzeugten Anweisungen trainieren, auf neuen Schritten testen.

Korpus: EN 300 392-5 V2.7.1 (PEI) und TS 100 392-18-1 V1.7.2 (LIP), zerlegt mit split.py (Präfix "PEI"/"LIP").
Für das Training gesperrt: PEI 6.11–6.14, 6.16, 6.17 (MT-Steuerung, SDS, Fehler, Parameter) und
LIP 5.2, 5.3, 6.2, 6.3 (Abläufe, Verfahren, PDUs, Kodierung der Informationselemente).
Training und Kennzahl sind unverändert aus H5b (Fall 3) übernommen (DECISIONS 126); nur Korpus,
Sperre, Trainingsanweisungen und Testschritte sind neu. Testschritte: testschritte_tetra.json.

Beispiel: python -m src.h5.tetra.training_tetra --pei en_30039205v020701p.pdf --lip ts_1003921801v010702p.pdf --saat 42
"""
import argparse
import hashlib
import json
import random
import subprocess
import time
from pathlib import Path

import numpy as np
import torch

from .split import zerlege

HIER = Path(__file__).resolve().parent
H1 = HIER.parents[2]
GESPERRT = {'PEI': ['6.11', '6.12', '6.13', '6.14', '6.16', '6.17'], 'LIP': ['5.2', '5.3', '6.2', '6.3']}
BI = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
TESTDATEI = HIER / 'testschritte_tetra.json'


def gesperrt(nr):
    p, n = nr.split(' ', 1)
    return any(n == g or n.startswith(g + '.') for g in GESPERRT[p])


def lade_abschnitte(pdf, praefix):
    pdf = Path(pdf)
    cache = pdf.with_name(f'.{praefix.lower()}_abschnitte.json')
    if not cache.exists():
        txt = cache.with_suffix('.txt')
        subprocess.run(['pdftotext', '-layout', str(pdf), str(txt)], check=True)
        aus, _ = zerlege(txt.read_text(encoding='utf-8', errors='replace'), praefix)
        json.dump(aus, cache.open('w'), ensure_ascii=False)
    return json.load(cache.open())


def referenzen(vorgaben):
    out = []
    for v in vorgaben:
        for quelle, p in (('EN 300 392-5 Abschn.', 'PEI'), ('TS 100 392-18-1 Abschn.', 'LIP')):
            if v.startswith(quelle):
                out += [f'{p} {n.strip()}' for n in v.replace(quelle, '').split(',')]
    return out


def zeilen(datei):
    return [l.rstrip('\n').split('|', 1) for l in open(datei, encoding='utf-8') if l.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pei', required=True)
    ap.add_argument('--lip', required=True)
    ap.add_argument('--modell', default='BAAI/bge-reranker-v2-m3')
    ap.add_argument('--saat', type=int, default=42)
    ap.add_argument('--nur_untrainiert', action='store_true')
    ap.add_argument('--epochen', type=float, default=2)
    ap.add_argument('--lr', type=float, default=2e-5)
    ap.add_argument('--batch', type=int, default=16)
    ap.add_argument('--max_len', type=int, default=384)
    ap.add_argument('--tests', default=str(TESTDATEI), help='JSON-Datei mit Testschritten')
    ap.add_argument('--aus', default=str(H1 / 'results' / 'h5' / 'tetra' / 'laeufe'))
    a = ap.parse_args()

    from sentence_transformers import CrossEncoder, SentenceTransformer
    geraet = 'cuda' if torch.cuda.is_available() else 'cpu'
    random.seed(a.saat); np.random.seed(a.saat); torch.manual_seed(a.saat)
    aus = Path(a.aus); aus.mkdir(parents=True, exist_ok=True)

    A = lade_abschnitte(a.pei, 'PEI') + lade_abschnitte(a.lip, 'LIP')
    nrs = [x['nr'] for x in A]
    pos = {n: i for i, n in enumerate(nrs)}
    docs = [f"{x['nr']} {x['titel']}\n{x['text'][:1500]}" for x in A]
    train_idx = [i for i, n in enumerate(nrs) if not gesperrt(n)]

    roh = Path(a.tests).read_bytes()
    S = [(s['id'], f"{s['name']}. {s['beschreibung']}", referenzen(s['vorgaben']))
         for s in json.loads(roh.decode('utf-8'))['schritte']]
    for sid, _, R in S:
        assert R and all(r in pos and gesperrt(r) for r in R), f'{sid}: Referenz fehlt oder liegt im Training: {R}'
    bi = SentenceTransformer(BI, device=geraet)
    D_alle = bi.encode(docs, batch_size=64, normalize_embeddings=True, show_progress_bar=False)

    def auswerten(m, name):
        rr, r10, det = [], [], []
        for sid, q, R in S:
            sc = np.asarray(m.predict([(q, d) for d in docs], batch_size=64, show_progress_bar=False))
            rang = {nrs[i]: k + 1 for k, i in enumerate(np.argsort(-sc))}
            rg = [rang[r] for r in R]
            rr.append(1 / min(rg)); r10.append(float(np.mean([x <= 10 for x in rg]))); det.append((sid, rg))
        erg = {'tetra': {'mrr': float(np.mean(rr)), 'r10': float(np.mean(r10)), 'rr': rr, 'raenge': det}}
        print(f"{name} | MRR {erg['tetra']['mrr']:.3f} | R@10 {erg['tetra']['r10']:.3f}", flush=True)
        return erg

    t0 = time.time()
    kopf = {'modell': a.modell, 'saat': a.saat, 'max_len': a.max_len, 'abschnitte': len(A),
            'sha256_testschritte': hashlib.sha256(roh).hexdigest()}
    if a.nur_untrainiert:
        m = CrossEncoder(a.modell, device=geraet, max_length=a.max_len)
        json.dump({**kopf, 'untrainiert': auswerten(m, 'untrainiert')},
                  (aus / f"untrainiert_{a.modell.split('/')[-1]}.json").open('w'), indent=1)
        return

    # Trainingspaare wie in H5b: je Anweisung 1 Positiv, 5 schwierige (Bi-Encoder, anderer Unterabschnitt) und 5 zufällige Negative
    Q = zeilen(HIER / 'trainingsanweisungen.txt')
    assert all(n in pos and not gesperrt(n) for n, _ in Q), 'Trainingsanweisung verweist auf gesperrten oder unbekannten Abschnitt'
    D_tr = D_alle[train_idx]
    Qe = bi.encode([q for _, q in Q], batch_size=64, normalize_embeddings=True, show_progress_bar=False)

    def gruppe(n):
        p, rest = n.split(' ', 1)
        return p + ' ' + '.'.join(rest.split('.')[:2])

    paare = []
    for (n, q), qe in zip(Q, Qe):
        g = gruppe(n)
        paare.append((q, docs[pos[n]], 1.0))
        schwer = []
        for j in np.argsort(-(D_tr @ qe)):
            if gruppe(nrs[train_idx[j]]) != g:
                schwer.append(train_idx[j])
            if len(schwer) == 5:
                break
        rest = [i for i in train_idx if gruppe(nrs[i]) != g and i not in schwer]
        for i in schwer + random.sample(rest, 5):
            paare.append((q, docs[i], 0.0))
    print('Paare', len(paare), flush=True)

    from datasets import Dataset
    from sentence_transformers.cross_encoder import CrossEncoderTrainer, CrossEncoderTrainingArguments
    from sentence_transformers.cross_encoder.losses import BinaryCrossEntropyLoss
    ds = Dataset.from_dict({'q': [p[0] for p in paare], 'd': [p[1] for p in paare],
                            'label': [p[2] for p in paare]}).shuffle(seed=a.saat)
    m = CrossEncoder(a.modell, device=geraet, max_length=a.max_len)
    gpu = geraet == 'cuda'
    args = CrossEncoderTrainingArguments(
        output_dir=str(aus / 'ckpt'), num_train_epochs=a.epochen, per_device_train_batch_size=a.batch // 2 if gpu else a.batch,
        gradient_accumulation_steps=2 if gpu else 1, learning_rate=a.lr, warmup_steps=0.1, save_strategy='no',
        logging_steps=50, report_to='none', seed=a.saat, fp16=gpu, use_cpu=not gpu, gradient_checkpointing=gpu)
    CrossEncoderTrainer(model=m, args=args, train_dataset=ds,
                        loss=BinaryCrossEntropyLoss(m, pos_weight=torch.tensor(10.0))).train()
    print('Trainingszeit', round(time.time() - t0), 's', flush=True)
    json.dump({**kopf, 'epochen': a.epochen, 'lr': a.lr, 'paare': len(paare), 'trainiert': auswerten(m, f'trainiert saat {a.saat}')},
              (aus / f"trainiert_{a.modell.split('/')[-1]}_saat{a.saat}.json").open('w'), indent=1)


if __name__ == '__main__':
    main()
