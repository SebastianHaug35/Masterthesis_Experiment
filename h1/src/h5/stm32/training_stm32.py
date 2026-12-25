"""H5 im selben Bereich (Fall 3, STM32/RM0090): Cross-Encoder auf erzeugten Anweisungen trainieren, auf Fall 3 testen.

Testkapitel 3 (Flash), 6 und 7 (RCC), 8 (GPIO), 30 (USART) sind für das Training gesperrt.
Test 1: die 16 Schritte aus input/fall3/fall.json (Name + Beschreibung), Referenz = vorgaben.
Test 2: erzeugte Anweisungen aus den Testkapiteln (testanweisungen_erzeugt.txt).
Test 3 (h5b): neue Schritte aus ST-Beispielcode für den H5b-Bestätigungstest (testschritte_h5b.json, DECISIONS 126).
Rangfolge über alle Abschnitte (--pool 0) oder über eine Bi-Encoder-Vorauswahl.

Beispiel: python -m src.h5.stm32.training_stm32 --pdf rm0090.pdf --modell BAAI/bge-reranker-v2-m3 --saat 42
"""
import argparse
import hashlib
import json
import os
import random
import subprocess
import time
from pathlib import Path

import numpy as np
import torch

from .split import zerlege

HIER = Path(__file__).resolve().parent
H1 = HIER.parents[2]
TEST_KAPITEL = {'3', '6', '7', '8', '30'}
BI = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'


def lade_abschnitte(pdf, cache):
    if not cache.exists():
        txt = cache.with_suffix('.txt')
        subprocess.run(['pdftotext', '-layout', str(pdf), str(txt)], check=True)
        json.dump(zerlege(txt.read_text(encoding='utf-8', errors='replace')), cache.open('w'), ensure_ascii=False)
    return json.load(cache.open())


def referenzen(vorgaben):
    out = []
    for v in vorgaben:
        if v.startswith('RM0090'):
            out += [n.strip() for n in v.replace('RM0090 Abschn.', '').split(',')]
    return out


def zeilen(datei):
    return [l.rstrip('\n').split('|', 1) for l in open(datei, encoding='utf-8') if l.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pdf', required=True)
    ap.add_argument('--modell', default='BAAI/bge-reranker-v2-m3')
    ap.add_argument('--saat', type=int, default=42)
    ap.add_argument('--nur_untrainiert', action='store_true')
    ap.add_argument('--epochen', type=float, default=2)
    ap.add_argument('--lr', type=float, default=2e-5)
    ap.add_argument('--batch', type=int, default=16)
    ap.add_argument('--max_len', type=int, default=384)
    ap.add_argument('--pool', type=int, default=0, help='0 = Rangfolge über alle Abschnitte')
    ap.add_argument('--tests', default='', help='Kommaliste der Testmengen (echt, erzeugt, h5b); leer = alle')
    ap.add_argument('--aus', default=str(H1 / 'results' / 'h5' / 'stm32' / 'laeufe'))
    a = ap.parse_args()

    from sentence_transformers import CrossEncoder, SentenceTransformer
    geraet = 'cuda' if torch.cuda.is_available() else 'cpu'
    random.seed(a.saat); np.random.seed(a.saat); torch.manual_seed(a.saat)
    aus = Path(a.aus); aus.mkdir(parents=True, exist_ok=True)

    A = lade_abschnitte(a.pdf, Path(a.pdf).with_name('.rm0090_abschnitte.json'))
    nrs = [x['nr'] for x in A]
    pos = {n: i for i, n in enumerate(nrs)}
    docs = [f"{x['nr']} {x['titel']}\n{x['text'][:1500]}" for x in A]
    train_idx = [i for i, n in enumerate(nrs) if n.split('.')[0] not in TEST_KAPITEL]

    fall = json.load(open(H1 / 'input' / 'fall3' / 'fall.json', encoding='utf-8'))
    tests = {
        'echt': [(s['id'], f"{s['name']}. {s['beschreibung']}", referenzen(s['vorgaben'])) for s in fall['schritte']],
        'erzeugt': [(f'S{i:02d}', q.strip(), [n for n in r.split(',') if n])
                    for i, (r, q) in enumerate(zeilen(HIER / 'testanweisungen_erzeugt.txt'))],
    }
    # H5b-Bestätigungstest (DECISIONS 126): neue Schritte, vor dem Lauf eingefroren, Prüfsumme kommt in die Ausgabe
    h5b = HIER / 'testschritte_h5b.json'
    if h5b.exists():
        roh = h5b.read_bytes()
        tests['h5b'] = [(s['id'], f"{s['name']}. {s['beschreibung']}", referenzen(s['vorgaben']))
                        for s in json.loads(roh.decode('utf-8'))['schritte']]
    if a.tests:
        tests = {k: v for k, v in tests.items() if k in a.tests.split(',')}
    bi = SentenceTransformer(BI, device=geraet)
    D_alle = bi.encode(docs, batch_size=64, normalize_embeddings=True, show_progress_bar=False)

    def auswerten(m, name):
        erg = {}
        for tn, S in tests.items():
            rr, r10, det = [], [], []
            for sid, q, R in S:
                bo = np.argsort(-(D_alle @ bi.encode(q, normalize_embeddings=True)))
                pool = bo if a.pool == 0 else bo[:a.pool]
                sc = np.asarray(m.predict([(q, docs[i]) for i in pool], batch_size=64, show_progress_bar=False))
                order = list(pool[np.argsort(-sc)]) + ([] if a.pool == 0 else list(bo[a.pool:]))
                rang = {nrs[i]: k + 1 for k, i in enumerate(order)}
                rg = [rang[r] for r in R if r in rang]
                rr.append(1 / min(rg)); r10.append(float(np.mean([x <= 10 for x in rg]))); det.append((sid, rg))
            erg[tn] = {'mrr': float(np.mean(rr)), 'r10': float(np.mean(r10)), 'rr': rr, 'raenge': det}
            print(f"{name} | {tn} | MRR {erg[tn]['mrr']:.3f} | R@10 {erg[tn]['r10']:.3f}", flush=True)
        return erg

    t0 = time.time()
    kopf = {'modell': a.modell, 'saat': a.saat, 'pool': a.pool, 'max_len': a.max_len}
    if h5b.exists():
        kopf['sha256_testschritte_h5b'] = hashlib.sha256(roh).hexdigest()
    if a.nur_untrainiert:
        m = CrossEncoder(a.modell, device=geraet, max_length=a.max_len)
        e = auswerten(m, 'untrainiert')
        json.dump({**kopf, 'untrainiert': e}, (aus / f"untrainiert_{a.modell.split('/')[-1]}.json").open('w'), indent=1)
        return

    # Trainingspaare: je Anweisung 5 schwierige (Bi-Encoder, anderer Unterabschnitt x.y) und 5 zufällige Negative
    Q = zeilen(HIER / 'trainingsanweisungen.txt')
    D_tr = D_alle[train_idx]
    Qe = bi.encode([q for _, q in Q], batch_size=64, normalize_embeddings=True, show_progress_bar=False)
    paare = []
    for (n, q), qe in zip(Q, Qe):
        pre = '.'.join(n.split('.')[:2])
        paare.append((q, docs[pos[n]], 1.0))
        schwer = []
        for j in np.argsort(-(D_tr @ qe)):
            if '.'.join(nrs[train_idx[j]].split('.')[:2]) != pre:
                schwer.append(train_idx[j])
            if len(schwer) == 5:
                break
        rest = [i for i in train_idx if '.'.join(nrs[i].split('.')[:2]) != pre and i not in schwer]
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
    e = auswerten(m, f'trainiert saat {a.saat}')
    json.dump({**kopf, 'epochen': a.epochen, 'lr': a.lr, 'paare': len(paare), 'trainiert': e},
              (aus / f"trainiert_{a.modell.split('/')[-1]}_saat{a.saat}.json").open('w'), indent=1)


if __name__ == '__main__':
    main()
