"""H5 Variante 2: Cross-Encoder auf GerLayQA trainieren und auf Fall 1 testen.

Ablauf:
1. Untrainiertes Ausgangsmodell bewertet alle Paare (Schritt × Absatz) von Fall 1 (einmal, zwischengespeichert)
   und die Validierungsfragen von GerLayQA.
2. Training auf den GerLayQA-Trainingspaaren (src/h5/gerlayqa.py), eine Epoche.
3. Trainiertes Modell bewertet dieselben Paare.
4. Kennzahlen auf Norm-Ebene: Wert einer Norm = höchster Wert ihrer Absätze; je Schritt Rangliste der
   1 169 Normen. Recall@5/10/20 und MRR je Schritt, gemittelt über die 34 Schritte mit Referenz;
   Vorzeichen-Rang-Test (Wilcoxon) trainiert gegen untrainiert über die Schritte.

Fall 1 dient nur dem Test, nie dem Training oder der Wahl von Einstellungen.

Aufruf: python -m src.h5.training_gerlayqa --saat 42 [--json GerLayQA.json] [--modell BAAI/bge-reranker-v2-m3]
Mit --test fall1_tasks: 23 Tasks wie bei H2, Ausgabe unter laeufe_tasks/ (DECISIONS 129).
Ausgabe: results/h5/gerlayqa/laeufe/<lauf>/ (ergebnis.json, werte_fall1.npz); untrainiert unter .../untrainiert__<modell>/
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import time

import numpy as np

from .basislinie import WURZEL
from .gerlayqa import lade_fragen
from .training import trainiere, Modell

G = WURZEL / "results" / "h5" / "gerlayqa"
F1 = WURZEL / "results" / "h5" / "fall1"
MAX_FRAGE = 800           # Zeichen; lange Laienfragen werden gekürzt (sonst bliebe kein Platz für den Paragraphen)
KS = [5, 10, 20]


def _csv(p):
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def frage(q: dict) -> str:
    t = " ".join(q["Question_text"].split())
    return t[:MAX_FRAGE]


def fall1(test: str = "fall1"):
    """test = fall1 (34 Schritte der alten Ablauftabelle) oder fall1_tasks (23 Tasks wie bei H2, DECISIONS 129)."""
    T = WURZEL / "results" / "h5" / test
    schritte = [s for s in _csv(T / "schritte.csv")]
    absaetze = _csv(F1 / "absaetze.csv")
    ref = _csv(T / "referenz.csv")
    normen = sorted({(a["regelwerk"], a["norm"]) for a in absaetze})
    nidx = {n: i for i, n in enumerate(normen)}
    abs_norm = np.array([nidx[(a["regelwerk"], a["norm"])] for a in absaetze])
    gold = np.zeros((len(schritte), len(normen)), dtype=bool)
    sidx = {int(s["nr"]): i for i, s in enumerate(schritte)}
    for r in ref:
        gold[sidx[int(r["nr"])], nidx[(r["regelwerk"], r["norm"])]] = True
    return schritte, absaetze, normen, abs_norm, gold


def norm_werte(w_abs: np.ndarray, abs_norm: np.ndarray, n_normen: int) -> np.ndarray:
    out = np.full((w_abs.shape[0], n_normen), -np.inf, dtype=np.float32)
    for j in range(n_normen):
        sp = abs_norm == j
        if sp.any():
            out[:, j] = w_abs[:, sp].max(axis=1)
    return out


def kennzahlen(w_norm: np.ndarray, gold: np.ndarray) -> dict:
    zeilen = np.flatnonzero(gold.any(axis=1))
    je = {f"recall@{k}": [] for k in KS}
    je.update({f"treffer@{k}": [] for k in KS})   # mindestens eine Referenz unter den ersten k (Vorauswahl)
    je["mrr"] = []
    je["rang_erste"] = []
    for i in zeilen:
        rang = np.argsort(-w_norm[i], kind="stable")
        pos = np.flatnonzero(gold[i][rang])
        for k in KS:
            je[f"recall@{k}"].append(float((pos < k).sum() / gold[i].sum()))
            je[f"treffer@{k}"].append(float(pos[0] < k))
        je["mrr"].append(1.0 / (pos[0] + 1))
        je["rang_erste"].append(int(pos[0] + 1))
    return {"mittel": {k: float(np.mean(v)) for k, v in je.items()}, "je_schritt": je,
            "schritte": int(len(zeilen))}


def bewerte_fall1(mod: Modell, schritte, absaetze) -> np.ndarray:
    paare = [(s["text"], a["text"]) for s in schritte for a in absaetze]
    t0 = time.time()
    w = mod.bewerte(paare, batch=64).reshape(len(schritte), len(absaetze))
    print(f"  Fall 1 bewertet: {len(paare)} Paare in {time.time() - t0:.0f} s", flush=True)
    return w


def val_mrr(mod: Modell, fragen, paare_val) -> float:
    je = {}
    for p in paare_val:
        je.setdefault(int(p["frage_nr"]), []).append(p)
    normen = {r["norm"]: r["text"] for r in _csv(G / "bgb_normen.csv")}
    liste = [(fn, p) for fn, ps in je.items() for p in ps]
    w = mod.bewerte([(frage(fragen[fn]), normen[p["norm"]]) for fn, p in liste], batch=64)
    rr, k = [], 0
    for fn, ps in je.items():
        ww = w[k:k + len(ps)]; k += len(ps)
        lab = np.array([int(p["label"]) for p in ps])
        rang = lab[np.argsort(-ww, kind="stable")]
        rr.append(1.0 / (np.flatnonzero(rang)[0] + 1))
    return float(np.mean(rr))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modell", default="BAAI/bge-reranker-v2-m3")
    ap.add_argument("--json", help="lokale GerLayQA.json (sonst Download von Hugging Face)")
    ap.add_argument("--saat", type=int, default=42)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--epochen", type=int, default=1)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--max_len", type=int, default=512)
    ap.add_argument("--nur_untrainiert", action="store_true")
    ap.add_argument("--test", default="fall1", choices=["fall1", "fall1_tasks"])
    ap.add_argument("--schnelltest", action="store_true", help="kleiner Probelauf (wenige Paare), Ausgabe unter laeufe_test/")
    a = ap.parse_args()

    import torch
    torch.set_num_threads(os.cpu_count() or 4)
    kurz = a.modell.split("/")[-1]
    fragen = lade_fragen(a.json)
    paare = _csv(G / "paare.csv")
    normen = {r["norm"]: r["text"] for r in _csv(G / "bgb_normen.csv")}
    p_train = [{"anfrage": frage(fragen[int(p["frage_nr"])]), "absatz": normen[p["norm"]], "label": p["label"]}
               for p in paare if p["teil"] == "train"]
    p_val = [p for p in paare if p["teil"] == "val"]
    schritte, absaetze, norm_liste, abs_norm, gold = fall1(a.test)
    laeufe = G / (("laeufe_test" if a.schnelltest else "laeufe") + ("" if a.test == "fall1" else "_tasks"))
    if a.schnelltest:
        schritte, gold = schritte[:3], gold[:3]
        keep = np.flatnonzero((np.arange(len(absaetze)) < 200) | gold.any(axis=0)[abs_norm])
        absaetze, abs_norm = [absaetze[i] for i in keep], abs_norm[keep]
        p_train = p_train[:48]
        vn = sorted({p["frage_nr"] for p in p_val})[:10]
        p_val = [p for p in p_val if p["frage_nr"] in vn]

    # 1. untrainiert (einmal je Modell)
    u_dir = laeufe / f"untrainiert__{kurz}"
    u_dir.mkdir(parents=True, exist_ok=True)
    if not (u_dir / "werte_fall1.npz").exists():
        print(f"[untrainiert {kurz}]", flush=True)
        mod = Modell(a.modell, a.max_len)
        w_u = bewerte_fall1(mod, schritte, absaetze)
        mrr_u = val_mrr(mod, fragen, p_val)
        np.savez_compressed(u_dir / "werte_fall1.npz", werte=w_u.astype(np.float16))
        e_u = kennzahlen(norm_werte(w_u, abs_norm, len(norm_liste)), gold)
        (u_dir / "ergebnis.json").write_text(json.dumps({"val_mrr": mrr_u, "fall1": e_u}, indent=2))
        del mod
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    e_u = json.loads((u_dir / "ergebnis.json").read_text())
    print(f"  untrainiert: GerLayQA-Val MRR {e_u['val_mrr']:.3f} | Fall 1 " +
          " ".join(f"{k} {v:.3f}" for k, v in e_u["fall1"]["mittel"].items()), flush=True)
    if a.nur_untrainiert:
        return

    # 2. Training
    lauf = f"{kurz}__s{a.saat}" + ("" if (a.lr, a.epochen) == (2e-5, 1) else f"__lr{a.lr:g}_ep{a.epochen}")
    aus = laeufe / lauf
    aus.mkdir(parents=True, exist_ok=True)
    print(f"[{lauf}] Training auf {len(p_train)} GerLayQA-Paaren", flush=True)
    t0 = time.time()
    mod, verlauf = trainiere(a.modell, p_train, a.epochen, a.lr, a.batch, a.max_len, a.saat)

    # 3. Test
    mrr_t = val_mrr(mod, fragen, p_val)
    w_t = bewerte_fall1(mod, schritte, absaetze)
    np.savez_compressed(aus / "werte_fall1.npz", werte=w_t.astype(np.float16))
    e_t = kennzahlen(norm_werte(w_t, abs_norm, len(norm_liste)), gold)
    test = {}
    try:
        from scipy.stats import wilcoxon
        for k in e_t["je_schritt"]:
            if k not in e_u["fall1"]["je_schritt"]:
                continue
            vz = -1 if k == "rang_erste" else 1   # beim Rang ist kleiner besser
            d = vz * (np.array(e_t["je_schritt"][k]) - np.array(e_u["fall1"]["je_schritt"][k]))
            test[k] = {"differenz_mittel": float(d.mean()), "besser": int((d > 0).sum()), "schlechter": int((d < 0).sum()),
                       "p_wilcoxon": float(wilcoxon(d, alternative="greater").pvalue) if np.any(d) else 1.0}
    except ImportError:
        pass
    ergebnis = {"lauf": lauf, "einstellungen": vars(a), "verlauf": verlauf, "minuten": round((time.time() - t0) / 60, 1),
                "val_mrr": {"trainiert": mrr_t, "untrainiert": e_u["val_mrr"]},
                "fall1": {"trainiert": e_t, "untrainiert": e_u["fall1"]}, "test_trainiert_besser": test}
    (aus / "ergebnis.json").write_text(json.dumps(ergebnis, indent=2, ensure_ascii=False))
    print(f"  GerLayQA-Val MRR: trainiert {mrr_t:.3f} | untrainiert {e_u['val_mrr']:.3f}")
    for k in e_t["mittel"]:
        z = f"  Fall 1 {k:10s} trainiert {e_t['mittel'][k]:.3f} | untrainiert {e_u['fall1']['mittel'][k]:.3f}"
        if k in test:
            z += f" | besser/schlechter {test[k]['besser']}/{test[k]['schlechter']} p={test[k]['p_wilcoxon']:.3f}"
        print(z, flush=True)


if __name__ == "__main__":
    main()
