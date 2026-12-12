"""H5 Schritt 2: untrainierte Embedding-Basislinie nach Sai et al. (2024) nachbauen.

Verfahren „Method B“ aus Sai et al. (RCIS 2024, arXiv:2401.02986, Abschn. 3.2):
Bi-Encoder (Kosinus-Ähnlichkeit) wählt je Anfrage Kandidaten vor, ein Cross-Encoder
(Wert 0..1) ordnet alle Kandidaten neu. Danach wird die Rangliste je Anfrage nach einer
Abschneideregel gekürzt; die übrig bleibenden Absätze gelten als „relevant“.

Das Paper nennt weder Modelle noch Top-k noch Abschneideregel noch Mittelungsart
(siehe results/h5/basislinie/basislinie.md). Deshalb werden mehrere Modellpaare,
Kandidatenzahlen, Abschneideregeln und beide Mittelungen (je Anfrage / über alle Paare)
berechnet.

Rechenweg: Die Cross-Encoder-Werte hängen nicht vom Bi-Encoder ab. Sie werden deshalb einmal
für alle Paare (Anfrage × Absatz) je Fall und Ebene berechnet und in
results/h5/basislinie/werte/ zwischengespeichert; die Kombination mit einem Bi-Encoder ist dann
nur noch eine Maskierung auf dessen Top-k-Kandidaten. Alle Vektoren liegen im Speicher, nur CPU,
keine API-Aufrufe.

Aufruf (aus h1/): python -m src.h5.basislinie [--neu]
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import platform
import time
from pathlib import Path

import numpy as np

from .daten import AUS as DATEN, FAELLE

WURZEL = Path(__file__).resolve().parents[2]
AUS = WURZEL / "results" / "h5" / "basislinie"
WERTE = AUS / "werte"

EBENEN = ["task", "teilprozess", "prozess"]

BI_ENCODER = [
    "sentence-transformers/all-MiniLM-L6-v2",
    "sentence-transformers/all-mpnet-base-v2",
    "sentence-transformers/multi-qa-mpnet-base-cos-v1",
    "sentence-transformers/paraphrase-multilingual-mpnet-base-v2",
]
CROSS_ENCODER = [
    "cross-encoder/ms-marco-MiniLM-L-6-v2",
    "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1",
    "BAAI/bge-reranker-v2-m3",
]
# Kandidaten je Anfrage aus dem Bi-Encoder (0 = alle Absätze, Bi-Encoder dann ohne Einfluss)
K_BI = [32, 100, 200, 0]
K_BI_HAUPT = 100
# Große Cross-Encoder rechnen auf der CPU zu lange für alle Paare (bge-reranker-v2-m3: geschätzt
# 2,5 h). Sie bewerten auf Task- und Teilprozessebene nur die Vereinigung der Top-k-Kandidaten
# aller Bi-Encoder; Kombinationen mit größerem k_bi entfallen für sie. Prozessebene: alle Paare.
CE_NUR_KANDIDATEN = {"BAAI/bge-reranker-v2-m3": K_BI_HAUPT}

# Werte aus Sai et al. 2024, Tabelle 3 (BI-E.+CE): (Accuracy, Präzision, Recall)
SAI = {
    ("uc1", "prozess"): (0.75, 0.18, 0.41), ("uc2", "prozess"): (0.74, 0.13, 0.29),
    ("uc1", "teilprozess"): (0.95, 0.18, 0.39), ("uc2", "teilprozess"): (0.94, 0.11, 0.31),
    ("uc1", "task"): (0.97, 0.13, 0.35), ("uc2", "task"): (0.97, 0.13, 0.24),
}
FAKTOR_SAI = 2.3  # Ausgabemenge ≈ 2,3 × Gold-Anzahl, abgeleitet aus Sais Prozessebene (P, R)
FESTE_K = [3, 5, 10, 20, 50]
SCHWELLEN = [0.9, 0.5, 0.3, 0.1, 0.05, 0.01, 0.001]


# ---------------------------------------------------------------- Daten

def _lies(name: str) -> list[dict]:
    with open(DATEN / f"{name}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def lade_daten() -> dict:
    anfr, abs_, rel = _lies("anfragen"), _lies("absaetze"), _lies("relevant")
    d = {}
    for fall in FAELLE:
        texte = [a for a in abs_ if a["fall"] == fall]
        for ebene in EBENEN:
            q = [a for a in anfr if a["fall"] == fall and a["ebene"] == ebene]
            qidx = {a["anfrage_id"]: i for i, a in enumerate(q)}
            aidx = {a["absatz_id"]: j for j, a in enumerate(texte)}
            gold = np.zeros((len(q), len(texte)), dtype=bool)
            for r in rel:
                if r["fall"] == fall and r["ebene"] == ebene:
                    gold[qidx[r["anfrage_id"]], aidx[r["absatz_id"]]] = True
            d[(fall, ebene)] = {"anfragen": [a["text"] for a in q], "ids": [a["anfrage_id"] for a in q],
                                "absaetze": [a["text"] for a in texte], "gold": gold}
    return d


# ---------------------------------------------------------------- Modelle

def _name(m: str) -> str:
    return m.split("/")[-1]


def _revision(modell_id: str) -> str:
    """Commit-Hash des Modells im Hugging-Face-Cache (refs/main), für die Nachvollziehbarkeit."""
    try:
        from huggingface_hub.constants import HF_HUB_CACHE
        ref = Path(HF_HUB_CACHE) / ("models--" + modell_id.replace("/", "--")) / "refs" / "main"
        return ref.read_text().strip()
    except Exception:
        return "?"


def bi_werte(modell: str, daten: dict, neu: bool) -> dict:
    """Kosinus-Ähnlichkeit Anfrage × Absatz je Fall und Ebene."""
    pfad = WERTE / f"bi__{_name(modell)}.npz"
    if pfad.exists() and not neu:
        z = np.load(pfad)
        return {tuple(k.split("__")): z[k] for k in z.files}
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer(modell, device="cpu")
    out, cache_abs = {}, {}
    t0 = time.time()
    for (fall, ebene), dd in daten.items():
        if fall not in cache_abs:
            cache_abs[fall] = m.encode(dd["absaetze"], batch_size=32, normalize_embeddings=True,
                                       convert_to_numpy=True)
        q = m.encode(dd["anfragen"], batch_size=32, normalize_embeddings=True, convert_to_numpy=True)
        out[(fall, ebene)] = (q @ cache_abs[fall].T).astype(np.float32)
    np.savez_compressed(pfad, **{f"{f}__{e}": v for (f, e), v in out.items()})
    _meta(modell, "bi", m.max_seq_length, _revision(modell), time.time() - t0)
    return out


def ce_werte(modell: str, daten: dict, neu: bool, masken: dict | None = None) -> dict:
    """Cross-Encoder-Wert (Sigmoid, 0..1) für alle Paare Anfrage × Absatz je Fall und Ebene.

    masken: optional je (fall, ebene) eine boolesche Matrix; nur diese Paare werden bewertet,
    alle anderen erhalten NaN."""
    pfad = WERTE / f"ce__{_name(modell)}.npz"
    if pfad.exists() and not neu:
        z = np.load(pfad)
        return {tuple(k.split("__")): z[k] for k in z.files}
    import torch
    from sentence_transformers import CrossEncoder
    m = CrossEncoder(modell, device="cpu", max_length=512, activation_fn=torch.nn.Sigmoid())
    out = {}
    t0 = time.time()
    for (fall, ebene), dd in daten.items():
        n_q, n_a = len(dd["anfragen"]), len(dd["absaetze"])
        maske = (masken[(fall, ebene)] if masken else np.ones((n_q, n_a), dtype=bool)).ravel()
        alle = [(q, a) for q in dd["anfragen"] for a in dd["absaetze"]]
        pos = np.flatnonzero(maske)
        paare = [alle[i] for i in pos]
        # nach Länge sortiert vorhersagen (weniger Auffüllung, gleiche Werte), dann zurücksortieren
        ordnung = np.argsort([len(q) + len(a) for q, a in paare], kind="stable")
        w_sort = m.predict([paare[i] for i in ordnung], batch_size=32, convert_to_numpy=True,
                           show_progress_bar=False)
        w = np.empty(len(paare), dtype=np.float32)
        w[ordnung] = np.asarray(w_sort, dtype=np.float32).ravel()
        voll = np.full(n_q * n_a, np.nan, dtype=np.float32)
        voll[pos] = w
        out[(fall, ebene)] = voll.reshape(n_q, n_a)
        print(f"  {_name(modell)} {fall}/{ebene}: {len(paare)} Paare, {time.time() - t0:.0f} s", flush=True)
    np.savez_compressed(pfad, **{f"{f}__{e}": v for (f, e), v in out.items()})
    _meta(modell, "ce", m.max_seq_length, _revision(modell), time.time() - t0)
    return out


def _meta(modell, art, max_len, rev, sek):
    p = WERTE / "modelle.json"
    meta = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    meta[modell] = {"art": art, "max_laenge_token": max_len, "revision": rev, "rechenzeit_s": round(sek, 1)}
    p.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")


# ---------------------------------------------------------------- Auswahl und Kennzahlen

def kandidaten(bi: np.ndarray, k: int) -> np.ndarray:
    """Maske der Top-k-Absätze je Anfrage nach Bi-Encoder (k = 0: alle)."""
    if k == 0 or k >= bi.shape[1]:
        return np.ones_like(bi, dtype=bool)
    idx = np.argsort(-bi, axis=1, kind="stable")[:, :k]
    maske = np.zeros_like(bi, dtype=bool)
    np.put_along_axis(maske, idx, True, axis=1)
    return maske


def auswahl(werte: np.ndarray, kand: np.ndarray, gold: np.ndarray, regel: str, sai_menge: int) -> np.ndarray:
    """Ausgewählte Paare (True = als relevant ausgegeben) nach Abschneideregel.

    werte: Ranking-Wert (Cross-Encoder, sonst Bi-Encoder), nur innerhalb kand gültig.
    """
    w = np.where(kand, werte, -np.inf)
    reihenfolge = np.argsort(-w, axis=1, kind="stable")
    n_kand = kand.sum(axis=1)
    if regel.startswith("schwelle_"):
        return kand & (werte >= float(regel.split("_")[1]))
    if regel == "menge_sai":
        # global die sai_menge besten Paare der Ebene (gleiche Ausgabemenge wie bei Sai)
        flach = np.argsort(-w, axis=None, kind="stable")[:sai_menge]
        sel = np.zeros(w.size, dtype=bool)
        sel[flach] = True
        return sel.reshape(w.shape) & kand
    g = gold.sum(axis=1)
    if regel == "k_gold":
        k = g
    elif regel == "k_faktor":
        k = np.ceil(FAKTOR_SAI * g).astype(int)
    elif regel == "k_sai_je_anfrage":
        # gleiche Zahl je Anfrage: Sais abgeleitete Ausgabemenge der Ebene / Zahl der Anfragen
        k = np.full(len(g), int(round(sai_menge / len(g))))
    elif regel.startswith("k_"):
        k = np.full(len(g), int(regel.split("_")[1]))
    else:
        raise ValueError(regel)
    k = np.minimum(k, n_kand)
    sel = np.zeros_like(kand)
    for i, ki in enumerate(k):
        sel[i, reihenfolge[i, :ki]] = True
    return sel


def kennzahlen(sel: np.ndarray, gold: np.ndarray) -> dict:
    tp = (sel & gold).sum(); fp = (sel & ~gold).sum(); fn = (~sel & gold).sum(); tn = (~sel & ~gold).sum()
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    # je Anfrage (Makro): nur Anfragen mit mindestens einem relevanten Absatz
    ps, rs, fs = [], [], []
    for s, g in zip(sel, gold):
        if not g.any():
            continue
        t = (s & g).sum()
        pi = t / s.sum() if s.sum() else 0.0
        ri = t / g.sum()
        ps.append(pi); rs.append(ri); fs.append(2 * pi * ri / (pi + ri) if pi + ri else 0.0)
    return {
        "ausgegeben": int(sel.sum()), "tp": int(tp), "fp": int(fp), "fn": int(fn),
        "accuracy": (tp + tn) / sel.size,
        "praezision_gepoolt": p, "recall_gepoolt": r, "f1_gepoolt": 2 * p * r / (p + r) if p + r else 0.0,
        "praezision_makro": float(np.mean(ps)), "recall_makro": float(np.mean(rs)), "f1_makro": float(np.mean(fs)),
    }


def sai_menge(fall: str, ebene: str, gold: np.ndarray) -> int:
    """Aus Sais P und R abgeleitete Ausgabemenge: TP = R·|Gold|, Ausgabe = TP / P."""
    _, p, r = SAI[(fall, ebene)]
    return int(round(r * gold.sum() / p))


# ---------------------------------------------------------------- Ablauf

def regeln() -> list[str]:
    return (["k_gold", "k_faktor", "menge_sai", "k_sai_je_anfrage"] + [f"k_{k}" for k in FESTE_K]
            + [f"schwelle_{s}" for s in SCHWELLEN])


def main(neu: bool = False, ce_liste: list[str] | None = None):
    import torch
    torch.manual_seed(0)
    torch.set_num_threads(os.cpu_count() or 4)
    AUS.mkdir(parents=True, exist_ok=True)
    WERTE.mkdir(parents=True, exist_ok=True)
    daten = lade_daten()

    fehler = {}
    bi = {}
    for m in BI_ENCODER:
        try:
            bi[m] = bi_werte(m, daten, neu)
        except Exception as e:  # z. B. Download durch Proxy gesperrt: Modell auslassen, weiterrechnen
            fehler[m] = f"{type(e).__name__}: {e}"[:500]
            print(f"Bi-Encoder {m} übersprungen: {fehler[m]}", flush=True)
    ce = {}
    for m in CROSS_ENCODER:
        cache = WERTE / f"ce__{_name(m)}.npz"
        if ce_liste is not None and m not in ce_liste:
            if cache.exists():
                ce[m] = ce_werte(m, daten, False)  # nur aus Zwischenspeicher
            continue
        print(f"Cross-Encoder {m}", flush=True)
        masken = None
        if m in CE_NUR_KANDIDATEN:
            kk = CE_NUR_KANDIDATEN[m]
            masken = {}
            for key in daten:
                mk = np.zeros_like(daten[key]["gold"])
                for bm in bi:
                    mk |= kandidaten(bi[bm][key], kk)
                masken[key] = mk if key[1] != "prozess" else np.ones_like(mk)
            print(f"  nur Kandidaten: {sum(int(v.sum()) for v in masken.values())} Paare", flush=True)
        try:
            ce[m] = ce_werte(m, daten, neu, masken)
        except Exception as e:
            fehler[m] = f"{type(e).__name__}: {e}"[:500]
            print(f"Cross-Encoder {m} übersprungen: {fehler[m]}", flush=True)
    (WERTE / "fehler.json").write_text(json.dumps(fehler, ensure_ascii=False, indent=2), encoding="utf-8")
    bi_liste = [m for m in BI_ENCODER if m in bi]

    zeilen, kand_zeilen = [], []
    for (fall, ebene), dd in daten.items():
        gold = dd["gold"]
        menge = sai_menge(fall, ebene, gold)
        for bm in bi_liste:
            for kb in K_BI:
                kand = kandidaten(bi[bm][(fall, ebene)], kb)
                kand_zeilen.append({
                    "fall": fall, "ebene": ebene, "bi_encoder": _name(bm), "k_bi": kb or "alle",
                    "kandidaten_recall_gepoolt": round((kand & gold).sum() / gold.sum(), 4),
                    "kandidaten_recall_makro": round(float(np.mean(
                        [(k & g).sum() / g.sum() for k, g in zip(kand, gold) if g.any()])), 4),
                })
                # Ranking: Cross-Encoder je Paar, zusätzlich „nur Bi-Encoder“ (ohne Neuordnung)
                rankings = [(_name(cm), w[(fall, ebene)]) for cm, w in ce.items()]
                if kb == K_BI_HAUPT:
                    rankings.append(("ohne", bi[bm][(fall, ebene)]))
                for cname, w in rankings:
                    if kb == 0 and bm != bi_liste[0] and cname != "ohne":
                        continue  # bei „alle“ hängt das Ergebnis nicht vom Bi-Encoder ab
                    if np.isnan(w[kand]).any():
                        continue  # Cross-Encoder hat nicht alle Kandidaten bewertet (CE_NUR_KANDIDATEN)
                    for regel in regeln():
                        if cname == "ohne" and regel.startswith("schwelle_"):
                            continue  # Kosinus ist kein Wert 0..1 wie beim Cross-Encoder
                        sel = auswahl(w, kand, gold, regel, menge)
                        z = {"fall": fall, "ebene": ebene,
                             "bi_encoder": _name(bm) if kb else "(alle Absätze)",
                             "k_bi": kb or "alle", "cross_encoder": cname, "regel": regel}
                        z.update({k: (round(v, 4) if isinstance(v, float) else v)
                                  for k, v in kennzahlen(sel, gold).items()})
                        a, p, r = SAI[(fall, ebene)]
                        z.update({"sai_accuracy": a, "sai_praezision": p, "sai_recall": r})
                        zeilen.append(z)

    _schreibe(AUS / "ergebnisse.csv", zeilen)
    _schreibe(AUS / "kandidaten_recall.csv", kand_zeilen)
    _schreibe(AUS / "naechste_konfigurationen.csv", naechste(zeilen))
    _schreibe(AUS / "sai_abgeleitet.csv", [
        {"fall": f, "ebene": e, "gold_paare": int(daten[(f, e)]["gold"].sum()),
         "sai_accuracy": SAI[(f, e)][0], "sai_praezision": SAI[(f, e)][1], "sai_recall": SAI[(f, e)][2],
         "sai_tp_geschaetzt": round(SAI[(f, e)][2] * daten[(f, e)]["gold"].sum(), 1),
         "sai_ausgabe_geschaetzt": sai_menge(f, e, daten[(f, e)]["gold"]),
         "faktor_ausgabe_zu_gold": round(sai_menge(f, e, daten[(f, e)]["gold"]) / daten[(f, e)]["gold"].sum(), 2),
         "ausgabe_je_anfrage": round(sai_menge(f, e, daten[(f, e)]["gold"]) / len(daten[(f, e)]["ids"]), 1)}
        for (f, e) in daten])
    umgebung = {"python": platform.python_version(), "plattform": platform.platform(),
                "torch": torch.__version__, "threads": torch.get_num_threads()}
    import sentence_transformers, transformers
    umgebung.update({"sentence_transformers": sentence_transformers.__version__,
                     "transformers": transformers.__version__})
    (WERTE / "umgebung.json").write_text(json.dumps(umgebung, indent=2), encoding="utf-8")
    print(f"{len(zeilen)} Ergebniszeilen → {AUS / 'ergebnisse.csv'}")


GOLD_REGELN = {"k_gold", "k_faktor", "menge_sai", "k_sai_je_anfrage"}  # brauchen die Gold-Anzahl je Anfrage/Ebene


def naechste(zeilen: list[dict]) -> list[dict]:
    """Abstand jeder Konfiguration zu Sais P und R (mittlere absolute Abweichung über
    2 Fälle × 3 Ebenen × {P, R}), getrennt für gepoolte und Makro-Mittelung. Aufsteigend sortiert."""
    gruppen: dict[tuple, list[dict]] = {}
    for z in zeilen:
        gruppen.setdefault((z["bi_encoder"], z["k_bi"], z["cross_encoder"], z["regel"]), []).append(z)
    out = []
    for (bm, kb, cm, regel), zz in gruppen.items():
        if len(zz) != len(SAI):
            continue
        for mittel in ("gepoolt", "makro"):
            abw = [abs(z[f"praezision_{mittel}"] - z["sai_praezision"]) for z in zz] + \
                  [abs(z[f"recall_{mittel}"] - z["sai_recall"]) for z in zz]
            task = [z for z in zz if z["ebene"] == "task"]
            out.append({"bi_encoder": bm, "k_bi": kb, "cross_encoder": cm, "regel": regel,
                        "mittelung": mittel, "nutzt_gold_anzahl": regel in GOLD_REGELN,
                        "mittlere_abweichung": round(float(np.mean(abw)), 4),
                        "max_abweichung": round(float(np.max(abw)), 4),
                        **{f"{z['fall']}_{z['ebene']}_p": z[f"praezision_{mittel}"] for z in zz},
                        **{f"{z['fall']}_{z['ebene']}_r": z[f"recall_{mittel}"] for z in zz},
                        "task_abweichung": round(float(np.mean(
                            [abs(z[f"praezision_{mittel}"] - z["sai_praezision"]) for z in task]
                            + [abs(z[f"recall_{mittel}"] - z["sai_recall"]) for z in task])), 4)})
    return sorted(out, key=lambda z: z["mittlere_abweichung"])


def _schreibe(pfad: Path, zeilen: list[dict]):
    with open(pfad, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(zeilen[0]))
        w.writeheader(); w.writerows(zeilen)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--neu", action="store_true", help="Werte neu berechnen statt Zwischenspeicher nutzen")
    ap.add_argument("--ce", nargs="*", help="nur diese Cross-Encoder (Standard: alle)")
    a = ap.parse_args()
    main(a.neu, a.ce)
