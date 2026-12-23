"""Fasst alle Läufe von src.experiment einer Phase zusammen (Mittelwert und Spannweite je Fall und Hypothese).

    python -m src.experiment_auswertung --config phasen/phase_c.yaml [--trocken]

Schreibt results/<phase>/experimente.json und experimente.md. Die Hypothesen werden an Fall 1 entschieden, H2 zusätzlich
an Fall 2 (Thesis 4, Research Design); Fall 3 und 4 werden beschreibend berichtet.
"""
from __future__ import annotations

import argparse
import json
from statistics import mean

from .config import lade_config

KENNZAHLEN = {
    "H1": [("recall", "Recall Dokumente"), ("praezision", "Präzision")],
    "H2": [("recall", "Recall Fundstellen"), ("praezision", "Präzision"), ("recall_regelwerk", "Recall Regelwerk je Schritt"),
           ("task_recall_uc1", "Task-Recall Versicherung"), ("task_praezision_uc1", "Task-Präzision Versicherung"),
           ("task_recall_uc2", "Task-Recall Bank"), ("task_praezision_uc2", "Task-Präzision Bank")],
    "H3": [("f1", "F1"), ("trefferquote", "Trefferquote"), ("genauigkeit", "Genauigkeit"), ("fehlmeldungen", "Fehlmeldungen")],
    "H4": [("precedence_pair_satisfaction_rate", "PPSR (Anteil erfüllter Paare)")],
    "H6": [("anteil_blockiert", "Anteil blockiert (unzulässig)"), ("anteil_falsch_blockiert", "Anteil falsch blockiert (zulässig)"),
           ("offline_richtig", "Monitor offline richtig (von 20)"), ("nicht_versucht", "nicht versucht")],
    "KETTE": [("anteil_blockiert_kette", "offline blockiert, Regeln aus der Kette"),
              ("anteil_blockiert_vergleich", "offline blockiert, Regeln aus H6 (Eingabe Referenz)"),
              ("verlust_anteil_blockiert", "Verlust durch die Kette"),
              ("anteil_falsch_blockiert_kette", "offline falsch blockiert, Kette")],
}
# (Hypothese, Fall) -> [(Kennzahl, Schwelle, Quelle)]; alle übrigen Kombinationen sind beschreibend (Thesis 4)
SCHWELLEN = {
    ("H2", "fall2"): [("task_recall_uc1", 0.69, "Sai et al., GPT-4 Versicherung"), ("task_recall_uc2", 0.77, "Sai et al., GPT-4 Bank")],
    ("H3", "fall1"): [("f1", 0.38, "Grohs et al.")],
    ("H4", "fall1"): [("precedence_pair_satisfaction_rate", 0.92, "vorläufig, Anika und Miah")],
    ("H6", "fall1"): [("anteil_blockiert", 0.71, "AgentSpec")],
}


def sammle(runs_dir) -> dict:
    gruppen: dict[tuple[str, str], list] = {}
    for m in sorted(runs_dir.glob("*/meta.json")):
        meta = json.loads(m.read_text(encoding="utf-8"))
        if "hypothese" not in meta or meta.get("abgebrochen"):
            continue
        a = m.parent / "auswertung.json"
        if a.exists():
            gruppen.setdefault((meta["fall"], meta["hypothese"]), []).append(
                {"run_id": meta["run_id"], "kosten": meta.get("kosten_usd_geschaetzt", 0), **json.loads(a.read_text(encoding="utf-8"))})
    return gruppen


def zusammenfassen(gruppen: dict) -> list[dict]:
    zeilen = []
    for (fall, h), laeufe in sorted(gruppen.items(), key=lambda x: (x[0][1], x[0][0])):
        z = {"fall": fall, "hypothese": h, "laeufe": len(laeufe), "kosten_usd": round(sum(l["kosten"] or 0 for l in laeufe), 4)}
        for key, _ in KENNZAHLEN[h]:
            werte = [l[key] for l in laeufe if l.get(key) is not None]
            z[key] = {"mittel": round(mean(werte), 4), "min": min(werte), "max": max(werte)} if werte else None
        z["schwellen"] = [{"kennzahl": key, "wert": schwelle, "quelle": quelle, "erreicht": z[key]["mittel"] >= schwelle}
                          for key, schwelle, quelle in SCHWELLEN.get((h, fall), []) if z.get(key)]
        zeilen.append(z)
    return zeilen


def als_md(zeilen: list[dict]) -> str:
    out = ["# Experimente (src.experiment)", "",
           "Fall 1 entscheidet H1, H3, H4, H6; H2 entscheiden Fall 1 (src.run) und Fall 2; Fall 3 und 4 sind beschreibend. "
           "Der Kettenlauf (KETTE) ist in allen Fällen beschreibend.", ""]
    for h in ("H1", "H2", "H3", "H4", "H6", "KETTE"):
        teil = [z for z in zeilen if z["hypothese"] == h]
        if not teil:
            continue
        namen = [(k, n) for k, n in KENNZAHLEN[h] if any(z.get(k) for z in teil)]
        out += [f"## {h}", "", "| Fall | Läufe | " + " | ".join(n for _, n in namen) + " | Schwelle | Kosten USD |",
                "|" + " --- |" * (len(namen) + 4)]
        for z in teil:
            werte = [f"{z[k]['mittel']:.2f} ({z[k]['min']}–{z[k]['max']})" if z.get(k) else "–" for k, _ in namen]
            sw = "; ".join(f"≥ {x['wert']} ({x['quelle']}): {'erreicht' if x['erreicht'] else 'nicht erreicht'}"
                           for x in z["schwellen"]) or "beschreibend"
            out.append(f"| {z['fall']} | {z['laeufe']} | " + " | ".join(werte) + f" | {sw} | {z['kosten_usd']} |")
        out.append("")
    return "\n".join(out)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--config", required=True)
    p.add_argument("--trocken", action="store_true")
    a = p.parse_args()
    cfg = lade_config(a.config)
    runs = cfg.runs_dir.parent / f"{cfg.runs_dir.name}_trocken" if a.trocken else cfg.runs_dir
    ziel = cfg.results_dir.parent / f"{cfg.results_dir.name}_trocken" if a.trocken else cfg.results_dir
    ziel.mkdir(parents=True, exist_ok=True)
    zeilen = zusammenfassen(sammle(runs))
    (ziel / "experimente.json").write_text(json.dumps(zeilen, ensure_ascii=False, indent=2), encoding="utf-8")
    (ziel / "experimente.md").write_text(als_md(zeilen), encoding="utf-8")
    print(als_md(zeilen))


if __name__ == "__main__":
    main()
