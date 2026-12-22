"""Fall 2 (Thesis): die zwei Fallstudien von Sai et al. (2024) für H2.

Daten: aufbereitet von `python -m src.h5.daten` nach results/h5/daten/ (anfragen.csv, absaetze.csv, relevant.csv),
Quelle input/sai/ (MIT-Lizenz, unverändert). uc1 = Reiseversicherung (31 Tasks, 487 Absätze), uc2 = Bank/KYC
(19 Tasks, 308 Absätze).

Zwei Verfahren (Abschnitt `sai_verfahren` der Phasen-Konfiguration, Standard je_absatz):
- je_absatz: wie GPT-4 bei Sai et al. (prompt_part1_task.pdf): je Aufruf ein Absatz mit Dokumentname und die ganze
  Prozessbeschreibung; das Modell sagt, ob der Absatz für den Prozess relevant ist und für welche Tasks.
  Ein Aufruf je Absatz (795 Aufrufe für beide Fallstudien). Die Prozessbeschreibung steht vorn und wird gecacht.
- je_task: wie Stufe 2 von Fall 1 (Konfiguration B): je Aufruf ein Task; alle Absätze der gegebenen Dokumente
  stehen mit Kennung im gecachten Vorspann, das Modell nennt die Kennungen der relevanten Absätze.
Beide Verfahren liefern Paare (Task, Absatz) und werden gleich ausgewertet: Präzision und Recall auf Task-,
Teilprozess- und Prozessebene, gepoolt über alle Paare (wie src/h5/basislinie.py) und als Makro-Mittel je Anfrage.
Schwellen (Thesis 4, H2): Task-Recall ≥ 0,69 (Versicherung) bzw. ≥ 0,77 (Bank), GPT-4 bei Sai et al.
"""
from __future__ import annotations

import csv
from .config import BASIS

DATEN = BASIS / "results" / "h5" / "daten"
FALLSTUDIEN = {"uc1": "Versicherung (Reiseversicherung, Schadensbearbeitung)", "uc2": "Bank (Know Your Customer)"}
SCHWELLE_TASK_RECALL = {"uc1": 0.69, "uc2": 0.77}
OHNE_TITEL = "nur im Korpus (ohne Angabe in MASTER_data)"


def _lies(name: str) -> list[dict]:
    with (DATEN / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def teilprozess_von(task_id: str) -> str:
    return task_id.split(".")[0]


def lade_sai(uc: str) -> dict:
    """{'uc', 'name', 'prozess', 'teilprozesse', 'tasks', 'absaetze', 'gold'} für uc1 oder uc2."""
    if uc not in FALLSTUDIEN:
        raise ValueError(f"unbekannte Fallstudie {uc}")
    anfragen = [a for a in _lies("anfragen.csv") if a["fall"] == uc]
    absaetze = [a for a in _lies("absaetze.csv") if a["fall"] == uc]
    gold = {"task": set(), "teilprozess": set(), "prozess": set()}
    for r in _lies("relevant.csv"):
        if r["fall"] == uc:
            gold[r["ebene"]].add((r["anfrage_id"], r["absatz_id"]))
    return {"uc": uc, "name": FALLSTUDIEN[uc],
            "prozess": next(a for a in anfragen if a["ebene"] == "prozess"),
            "teilprozesse": [a for a in anfragen if a["ebene"] == "teilprozess"],
            "tasks": [a for a in anfragen if a["ebene"] == "task"],
            "absaetze": absaetze, "gold": gold}


def prozess_text(d: dict) -> str:
    """Prozessbeschreibung auf drei Ebenen, wie bei Sai et al. (prompt_part2_process_uc*.pdf)."""
    z = [f"Process: {d['prozess']['name']}", d["prozess"]["text"], ""]
    for tp in d["teilprozesse"]:
        z += [f"Subprocess {tp['anfrage_id']}: {tp['name']}", tp["text"]]
        for t in d["tasks"]:
            if teilprozess_von(t["anfrage_id"]) == tp["anfrage_id"]:
                z.append(f"  Task {t['anfrage_id']}: {t['name']}. {t['text']}")
        z.append("")
    return "\n".join(z).rstrip()


def dokument_name(a: dict) -> str:
    return a["dokument"] if a["dokument"] and a["dokument"] != OHNE_TITEL else "(document not named in the study data)"


def absatz_text(a: dict) -> str:
    return f"[{a['absatz_id']}] From the regulatory document: {dokument_name(a)}\n{a['text']}"


def korpus_text(d: dict) -> str:
    return "\n\n".join(absatz_text(a) for a in d["absaetze"])


def task_text(t: dict) -> str:
    return f"Task {t['anfrage_id']}: {t['name']}. {t['text']}"


# --------------------------------------------------------------------------- Auswertung

def _kennzahlen(vorhersage: set, gold: set, anfragen: list[str]) -> dict:
    tp = len(vorhersage & gold)
    p = tp / len(vorhersage) if vorhersage else 0.0
    r = tp / len(gold) if gold else 0.0
    rs, ps = [], []
    for q in anfragen:
        g = {x for x in gold if x[0] == q}
        if not g:
            continue
        v = {x for x in vorhersage if x[0] == q}
        rs.append(len(v & g) / len(g))
        ps.append(len(v & g) / len(v) if v else 0.0)
    return {"vorhergesagt": len(vorhersage), "relevant": len(gold), "treffer": tp,
            "praezision": round(p, 4), "recall": round(r, 4), "f1": round(2 * p * r / (p + r), 4) if p + r else 0.0,
            "recall_makro": round(sum(rs) / len(rs), 4) if rs else 0.0,
            "praezision_makro": round(sum(ps) / len(ps), 4) if ps else 0.0}


def werte_h2_sai_aus(d: dict, paare: set[tuple[str, str]]) -> dict:
    """paare: (task_id, absatz_id). Teilprozess- und Prozessebene werden daraus abgeleitet."""
    task_ids = {t["anfrage_id"] for t in d["tasks"]}
    absatz_ids = {a["absatz_id"] for a in d["absaetze"]}
    gueltig = {(t, a) for t, a in paare if t in task_ids and a in absatz_ids}
    tp_paare = {(teilprozess_von(t), a) for t, a in gueltig}
    p_paare = {("P", a) for _, a in gueltig}
    task = _kennzahlen(gueltig, d["gold"]["task"], sorted(task_ids))
    return {"fallstudie": d["uc"], "task": task,
            "teilprozess": _kennzahlen(tp_paare, d["gold"]["teilprozess"], [tp["anfrage_id"] for tp in d["teilprozesse"]]),
            "prozess": _kennzahlen(p_paare, d["gold"]["prozess"], ["P"]),
            "ungueltige_paare": len(paare - gueltig),
            "task_recall": task["recall"], "task_praezision": task["praezision"],
            "schwelle_task_recall": SCHWELLE_TASK_RECALL[d["uc"]],
            "schwelle_erreicht": task["recall"] >= SCHWELLE_TASK_RECALL[d["uc"]]}


def orakel_paare(d: dict) -> set[tuple[str, str]]:
    return set(d["gold"]["task"])


def statistik() -> dict:
    return {uc: {"tasks": len(d["tasks"]), "absaetze": len(d["absaetze"]), "paare_task": len(d["gold"]["task"])}
            for uc in FALLSTUDIEN for d in [lade_sai(uc)]}


if __name__ == "__main__":
    import json
    print(json.dumps(statistik(), indent=1))
    print(prozess_text(lade_sai("uc2"))[:1500])
