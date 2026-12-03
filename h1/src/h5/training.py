"""H5 Schritt 4: Cross-Encoder auf Sais Daten trainieren und auf dem anderen Fall testen.

Ablauf je Richtung (z. B. Training uc1 → Test uc2):
1. Einstellungen: Training auf dem Trainingsfall ohne einen zurückgehaltenen Teilprozess
   (--holdout). Nach jeder Epoche werden die Kandidaten des zurückgehaltenen Teilprozesses
   bewertet. Gewählt werden Epochenzahl und Schwelle mit dem besten Makro-F1.
2. Endmodell: Training auf dem ganzen Trainingsfall mit der gewählten Epochenzahl.
3. Test: Kandidaten des Testfalls wie in Basislinie A (Bi-Encoder multi-qa-mpnet, Top 100),
   bewertet vom trainierten Cross-Encoder. Abschneideregeln:
   - schwelle_holdout: Schwelle aus Schritt 1
   - k_sai_je_anfrage: so viele Absätze je Task wie Sai im Mittel ausgab (gleiche Ausgabemenge
     wie die Basislinie, damit Recall fair vergleichbar ist)
   Zum Vergleich dieselben Regeln für das untrainierte Ausgangsmodell (gespeicherte Werte).

Der Testfall wird zu keinem Zeitpunkt für Training oder Einstellungen benutzt.

Aufruf (Beispiel):
  python -m src.h5.training --train uc1 --test uc2 --holdout 2
  python -m src.h5.training --train uc2 --test uc1 --holdout 2
Ausgabe: results/h5/training/laeufe/<lauf>/ (ergebnis.json, werte_test.npz, verlauf.json).
Gewichte des trainierten Modells nur lokal unter modelle/ (nicht im Repo, zu groß).
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import random
import time

import numpy as np

from .basislinie import (WERTE, WURZEL, auswahl, kandidaten, kennzahlen, lade_daten, sai_menge)

TRAIN = WURZEL / "results" / "h5" / "training"
LAEUFE = TRAIN / "laeufe"
MODELLE = WURZEL / "modelle"
BI = "multi-qa-mpnet-base-cos-v1"
K_BI = 100


def lies_paare(fall: str) -> list[dict]:
    with open(TRAIN / f"paare_{fall}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _saat(s: int):
    import torch
    random.seed(s); np.random.seed(s); torch.manual_seed(s)


class Modell:
    """Dünne Hülle um AutoModelForSequenceClassification (ein Logit, Sigmoid = Relevanz)."""

    def __init__(self, name: str, max_len: int):
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        self.tok = AutoTokenizer.from_pretrained(name)
        import torch
        self.geraet = "cuda" if torch.cuda.is_available() else "cpu"
        self.m = AutoModelForSequenceClassification.from_pretrained(name, num_labels=1).to(self.geraet)
        self.max_len = max_len

    def _enc(self, q, a):
        return self.tok(q, a, truncation="only_second", max_length=self.max_len,
                        padding=True, return_tensors="pt").to(self.geraet)

    def trainiere_epoche(self, paare, opt, sched, batch, pos_gewicht, rng, mikro=None):
        """Ein Durchlauf. Auf der Grafikkarte: Gradienten-Akkumulation in Mikro-Batches (gleiche
        effektive Batchgröße), Gradient-Checkpointing und fp16-Autocast, damit bge auf 16 GB passt."""
        import torch
        self.m.train()
        gpu = self.geraet == "cuda"
        mikro = mikro or (4 if gpu else batch)
        if gpu and not getattr(self, "_scaler", None):
            self.m.gradient_checkpointing_enable()
            self._scaler = torch.amp.GradScaler("cuda")
        reihenfolge = list(range(len(paare)))
        rng.shuffle(reihenfolge)
        summe = 0.0
        pw = torch.tensor(pos_gewicht, device=self.geraet)
        for s in range(0, len(reihenfolge), batch):
            b = [paare[i] for i in reihenfolge[s:s + batch]]
            for t in range(0, len(b), mikro):
                mb = b[t:t + mikro]
                e = self._enc([x["anfrage"] for x in mb], [x["absatz"] for x in mb])
                y = torch.tensor([float(x["label"]) for x in mb], device=self.geraet)
                with torch.autocast(self.geraet, dtype=torch.float16, enabled=gpu):
                    logits = self.m(**e).logits.view(-1)
                loss = torch.nn.functional.binary_cross_entropy_with_logits(logits.float(), y, pos_weight=pw)
                anteil = loss * len(mb) / len(b)
                (self._scaler.scale(anteil) if gpu else anteil).backward()
                summe += loss.item() * len(mb)
            if gpu:
                self._scaler.unscale_(opt)
            torch.nn.utils.clip_grad_norm_(self.m.parameters(), 1.0)
            if gpu:
                self._scaler.step(opt); self._scaler.update()
            else:
                opt.step()
            sched.step(); opt.zero_grad(set_to_none=True)
            n = s // batch + 1
            if n % 10 == 0:
                print(f"    Schritt {n}/{(len(paare) + batch - 1) // batch}, Loss bisher {summe / (s + len(b)):.3f}", flush=True)
        return summe / len(paare)

    def bewerte(self, paare: list[tuple[str, str]], batch: int = 32) -> np.ndarray:
        import torch
        self.m.eval()
        ordnung = np.argsort([len(q) + len(a) for q, a in paare], kind="stable")
        w = np.empty(len(paare), dtype=np.float32)
        gpu = self.geraet == "cuda"
        with torch.inference_mode(), torch.autocast(self.geraet, dtype=torch.float16, enabled=gpu):
            for s in range(0, len(ordnung), batch):
                idx = ordnung[s:s + batch]
                e = self._enc([paare[i][0] for i in idx], [paare[i][1] for i in idx])
                w[idx] = torch.sigmoid(self.m(**e).logits.view(-1).float()).cpu().numpy()
        return w


def bewerte_kandidaten(mod: Modell, dd: dict, kand: np.ndarray, zeilen: np.ndarray | None = None) -> np.ndarray:
    """Cross-Encoder-Werte für Kandidaten (optional nur ausgewählte Anfrage-Zeilen); sonst NaN."""
    maske = kand.copy()
    if zeilen is not None:
        maske[~zeilen] = False
    pos = np.argwhere(maske)
    w = mod.bewerte([(dd["anfragen"][i], dd["absaetze"][j]) for i, j in pos])
    voll = np.full(kand.shape, np.nan, dtype=np.float32)
    voll[pos[:, 0], pos[:, 1]] = w
    return voll


SCHWELLEN = [round(x, 3) for x in np.concatenate([np.arange(0.05, 1.0, 0.05), [0.01, 0.02, 0.98, 0.99]])]


def beste_schwelle(werte, kand, gold) -> tuple[float, float]:
    best = (0.5, -1.0)
    for s in sorted(SCHWELLEN):
        f1 = kennzahlen(kand & (np.nan_to_num(werte, nan=-1) >= s), gold)["f1_makro"]
        if f1 > best[1]:
            best = (s, f1)
    return best


def trainiere(name, paare, epochen, lr, batch, max_len, saat, nach_epoche=None):
    import torch
    from transformers import get_linear_schedule_with_warmup
    _saat(saat)
    mod = Modell(name, max_len)
    n_pos = sum(int(p["label"]) for p in paare)
    pos_gewicht = (len(paare) - n_pos) / n_pos            # Klassengewicht: Positive gleich stark wie Negative
    opt = torch.optim.AdamW(mod.m.parameters(), lr=lr, weight_decay=0.01,
                            foreach=mod.geraet != "cuda")     # ohne foreach weniger Spitzen-Speicher auf der GPU
    schritte = epochen * ((len(paare) + batch - 1) // batch)
    sched = get_linear_schedule_with_warmup(opt, int(0.1 * schritte), schritte)
    rng = random.Random(saat)
    verlauf = []
    for ep in range(1, epochen + 1):
        t0 = time.time()
        loss = mod.trainiere_epoche(paare, opt, sched, batch, pos_gewicht, rng)
        eintrag = {"epoche": ep, "loss": loss, "sekunden": round(time.time() - t0)}
        if nach_epoche:
            eintrag.update(nach_epoche(mod))
        verlauf.append(eintrag)
        print(json.dumps(eintrag), flush=True)
    return mod, verlauf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", required=True, choices=["uc1", "uc2", "beide"])
    ap.add_argument("--test", required=True, choices=["uc1", "uc2"])
    ap.add_argument("--holdout", default="2", help="Teilprozess des Trainingsfalls für Einstellungen")
    ap.add_argument("--modell", default="BAAI/bge-reranker-v2-m3")
    ap.add_argument("--epochen", type=int, default=3, help="höchste Epochenzahl im Hold-out")
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--max_len", type=int, default=384)
    ap.add_argument("--saat", type=int, default=42)
    a = ap.parse_args()
    assert a.train != a.test, "Testfall darf nicht im Training sein"

    import torch
    torch.set_num_threads(os.cpu_count() or 4)
    kurz = a.modell.split("/")[-1]
    lauf = f"{a.train}_zu_{a.test}__{kurz}__s{a.saat}"
    if (a.lr, a.epochen) != (2e-5, 3):
        lauf += f"__lr{a.lr:g}_ep{a.epochen}"
    aus = LAEUFE / lauf
    aus.mkdir(parents=True, exist_ok=True)
    daten = lade_daten()
    bi = np.load(WERTE / f"bi__{BI}.npz")
    paare = lies_paare(a.train) if a.train != "beide" else lies_paare("uc1") + lies_paare("uc2")
    t_start = time.time()

    # 1. Einstellungen am zurückgehaltenen Teilprozess (nur Trainingsfall)
    tr = [p for p in paare if p["teilprozess"] != a.holdout]
    dd_h = daten[(a.train, "task")]
    kand_h = kandidaten(bi[f"{a.train}__task"], K_BI)
    zeilen_h = np.array([q.split(".")[0] == a.holdout for q in dd_h["ids"]])
    gold_h = dd_h["gold"] & zeilen_h[:, None]

    def pruefe(mod):
        w = bewerte_kandidaten(mod, dd_h, kand_h, zeilen_h)
        k = kand_h & zeilen_h[:, None]
        s, f1 = beste_schwelle(w, k, gold_h)
        return {"holdout_schwelle": s, "holdout_f1_makro": f1}

    print(f"[{lauf}] Hold-out Teilprozess {a.holdout}: {len(tr)} Trainingspaare", flush=True)
    _, verlauf = trainiere(a.modell, tr, a.epochen, a.lr, a.batch, a.max_len, a.saat, pruefe)
    bester = max(verlauf, key=lambda v: v["holdout_f1_makro"])
    ep, schwelle = bester["epoche"], bester["holdout_schwelle"]
    print(f"[{lauf}] gewählt: {ep} Epochen, Schwelle {schwelle}", flush=True)

    # 2. Endmodell auf ganzem Trainingsfall
    mod, verlauf_end = trainiere(a.modell, paare, ep, a.lr, a.batch, a.max_len, a.saat)
    if os.environ.get("H5_MODELL_SPEICHERN"):
        mod.m.save_pretrained(MODELLE / lauf); mod.tok.save_pretrained(MODELLE / lauf)

    # 3. Test auf dem anderen Fall
    dd_t = daten[(a.test, "task")]
    kand_t = kandidaten(bi[f"{a.test}__task"], K_BI)
    w_t = bewerte_kandidaten(mod, dd_t, kand_t)
    np.savez_compressed(aus / "werte_test.npz", werte=w_t)
    unt_pfad = WERTE / f"ce__{kurz}.npz"
    w_u = np.load(unt_pfad)[f"{a.test}__task"] if unt_pfad.exists() else None
    gold_t = dd_t["gold"]
    menge = sai_menge(a.test, "task", gold_t)
    ergebnis = {"lauf": lauf, "einstellungen": vars(a), "gewaehlt": {"epochen": ep, "schwelle": schwelle},
                "trainingspaare": len(paare), "minuten": round((time.time() - t_start) / 60, 1), "test": {}}
    for regel, sw in (("schwelle_holdout", schwelle), ("k_sai_je_anfrage", None), ("schwelle_0.5", 0.5)):
        for art, w in (("trainiert", w_t), ("untrainiert", w_u)):
            if w is None:
                continue
            if sw is not None:
                sel = kand_t & (np.nan_to_num(w, nan=-1) >= sw)
            else:
                sel = auswahl(np.nan_to_num(w, nan=-1), kand_t, gold_t, regel, menge)
            ergebnis["test"][f"{regel}__{art}"] = kennzahlen(sel, gold_t)
    (aus / "verlauf.json").write_text(json.dumps({"holdout": verlauf, "ende": verlauf_end}, indent=2))
    (aus / "ergebnis.json").write_text(json.dumps(ergebnis, indent=2, ensure_ascii=False, default=float))
    for k, v in ergebnis["test"].items():
        print(f"  {k:36s} P {v['praezision_makro']:.2f}  R {v['recall_makro']:.2f}  F1 {v['f1_makro']:.2f}")


if __name__ == "__main__":
    main()
