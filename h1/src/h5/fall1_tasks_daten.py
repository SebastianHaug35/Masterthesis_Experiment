"""H5a, Zusatz (DECISIONS 129): Testdaten auf den Tasks von Fall 1, auf denen auch H2 misst.

Quelle (eingefroren unter results/h5/fall1_tasks/quelle/): prozess.json und soll_liste.csv in der Fassung nach dem
Gespräch mit Prof. Böhm (PR 18, 23 Tasks). Abfrage je Task = Name + ". " + Beschreibung. Referenz je Task = Normen der
Soll-Liste mit typ = zuordnung und diesem Task (GESAMT, LUECKE, neutral und falle zählen nicht).
Die Absatzsammlung (1 169 Normen) ist dieselbe wie bei H5a (results/h5/fall1/absaetze.csv).

Ausgabe: results/h5/fall1_tasks/schritte.csv, referenz.csv (gleiches Format wie results/h5/fall1/)
Aufruf: python -m src.h5.fall1_tasks_daten
"""
from __future__ import annotations

import csv
import json

from ..werkzeuge import norm_schluessel
from .basislinie import WURZEL

AUS = WURZEL / "results" / "h5" / "fall1_tasks"
Q = AUS / "quelle"


def main():
    p = json.loads((Q / "prozess.json").read_text(encoding="utf-8"))
    tasks = [t for tp in p["teilprozesse"] for t in tp["tasks"]]
    with open(WURZEL / "results" / "h5" / "fall1" / "absaetze.csv", encoding="utf-8") as f:
        normen = {(a["regelwerk"], a["norm"]) for a in csv.DictReader(f)}
    nr = {t["id"]: i + 1 for i, t in enumerate(tasks)}
    ref, fehlend = set(), []
    with open(Q / "soll_liste.csv", encoding="utf-8") as f:
        for z in csv.DictReader(f, delimiter=";"):
            if z["typ"] != "zuordnung" or z["task_id"] in ("GESAMT", "LUECKE"):
                continue
            k = norm_schluessel(z["fundstelle"])
            for tid in z["task_id"].split("|"):
                if (z["regelwerk"], k) in normen:
                    ref.add((nr[tid], z["regelwerk"], k))
                else:
                    fehlend.append((tid, z["regelwerk"], z["fundstelle"]))
    with open(AUS / "schritte.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(["nr", "task", "text", "vorschriften"])
        for t in tasks:
            w.writerow([nr[t["id"]], t["id"], f"{t['name']}. {t['beschreibung']}", ""])
    with open(AUS / "referenz.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(["nr", "regelwerk", "norm"]); w.writerows(sorted(ref))
    stat = {"tasks": len(tasks), "tasks_mit_referenz": len({r[0] for r in ref}), "referenz_paare": len(ref),
            "nicht_gefunden": fehlend}
    (AUS / "statistik.json").write_text(json.dumps(stat, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(stat, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
