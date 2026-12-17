"""GESCHÄTZTE Platzhalterwerte für Phase C (Claude Opus 5.5), KEINE Messwerte.

    python schaetzung/erzeuge.py        (im Ordner h1/)

Schreibt nach schaetzung/ausgabe/ Dateien im selben Format wie die echten Auswertungen
(results/phase_c/kennzahlen.csv, zusammenfassung.md, experimente.json/.md), damit Kapitel 5 der Thesis
vorformuliert werden kann. Jede Zeile trägt run_id „SCHAETZUNG_…“ und modell „SCHAETZUNG claude-opus-5-5“.
Die Ableitung jedes Werts steht in README.md und als Kommentar unten. Nach den echten Läufen werden die
Werte in thesis/latex_en/chapters/05_results.tex ersetzt und dieser Ordner bleibt nur als Dokumentation.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from statistics import mean

ZIEL = Path(__file__).parent / "ausgabe"
MODELL = "SCHAETZUNG claude-opus-5-5"
KOPF = ("> **SCHÄTZUNG, keine Messwerte.** Erzeugt von `python schaetzung/erzeuge.py` als Platzhalter für Kapitel 5. "
        "Nicht als Ergebnis verwenden.")

# --------------------------------------------------------------------------- Fall 1, H1–H3 (src.run, je 5 Läufe A und B)
# Referenz nach PR #18: 33 Schritte, 23 Tasks, 51 Soll-Zeilen, 10 Regelwerke mit Zuordnung/Lücke, 11 Lückenzeilen
# (L01–L11, zehn fehlende Schritte), eine Falle, ein Kontrollschritt.
N_REGELWERKE = 10
N_LUECKEN = 11

# H1 (Konfig. A): Phase A (gpt-6-luna) 9/10, übersehen BeamtStG, 4 zusätzliche. Opus findet BeamtStG in 3 von 5 Läufen,
# nennt 2–4 zusätzliche Regelwerke (BayBG, BayVwVfG, BayLlbG, BayHLeistBV wie in Phase A).
H1 = [(10, 3), (9, 4), (10, 3), (9, 3), (10, 2)]           # (gefunden, zusätzlich)

# H2: Phase A B 0,96 / Genauigkeit 0,34 mit Werkzeuglimit 30 (8–9 Tasks am Limit). Phase C hat Limit 40 und Opus
# arbeitet gezielter (Phase B: weniger, längere Aufrufe) → Trefferquote ähnlich, Genauigkeit etwas höher.
H2_B = dict(task=[0.94, 0.96, 0.92, 0.98, 0.96], task_abs=[0.92, 0.94, 0.88, 0.96, 0.94], tp=[0.96, 0.96, 0.96, 1.0, 0.96],
            prozess=[1.0] * 5, gen_task=[0.41, 0.44, 0.38, 0.46, 0.42], gen_tp=[0.47, 0.50, 0.45, 0.52, 0.48],
            gen_prozess=[0.70, 0.73, 0.68, 0.75, 0.71], funde=[262, 248, 281, 239, 255])
H2_A = dict(task=[0.90, 0.86, 0.92, 0.88, 0.94], task_abs=[0.88, 0.84, 0.90, 0.86, 0.92], tp=[0.96, 0.92, 0.96, 0.96, 0.96],
            prozess=[1.0, 0.95, 1.0, 0.95, 1.0], gen_task=[0.46, 0.43, 0.47, 0.44, 0.49], gen_tp=[0.52, 0.49, 0.53, 0.50, 0.55],
            gen_prozess=[0.74, 0.71, 0.75, 0.72, 0.77], funde=[231, 244, 226, 238, 219])

# H3: Phase A A 5/11 erkannt, 4 Fehlmeldungen (1 Falle); B 8/11, 2 Fehlmeldungen (1 Falle). Opus: etwas mehr erkannt,
# Falle in 2 von 5 Läufen gemeldet, Kontrollschritt in einem Lauf.
H3_A = [(6, 3, 1, 0), (7, 4, 1, 1), (7, 2, 0, 0), (6, 4, 0, 0), (8, 3, 0, 0)]   # (erkannt, fehl, davon Falle, davon Kontroll.)
H3_B = [(8, 2, 1, 0), (9, 2, 0, 0), (9, 1, 0, 0), (8, 3, 1, 0), (10, 2, 0, 0)]

# Kosten: Phase B ≈ 9 USD je vollständigem A/B-Lauf (3,59 USD nach 9/25 Tasks).
KOSTEN = dict(A=[8.7, 9.4, 8.9, 9.6, 8.5], B=[9.2, 8.8, 9.9, 9.1, 9.4])


def f1(p: float, r: float) -> float:
    return 2 * p * r / (p + r) if p + r else 0.0


def kennzahlen_fall1() -> list[dict]:
    zeilen = []
    for konfig, h2, h3 in (("A", H2_A, H3_A), ("B", H2_B, H3_B)):
        for i in range(5):
            erk, fehl, falle, kontr = h3[i]
            meld = erk + fehl
            r3, p3 = erk / N_LUECKEN, erk / meld
            z = {"run_id": f"SCHAETZUNG_{konfig}_{i + 1}", "konfig": konfig, "modell": MODELL, "reasoning_effort": "high",
                 "kosten_usd": KOSTEN[konfig][i], "werkzeugaufrufe": 610 + 17 * i, "tasks_fehlgeschlagen": 0,
                 "werkzeuglimit_erreicht": [2, 3, 1, 2, 2][i]}
            if konfig == "A":
                gef, zus = H1[i]
                z |= {"h1_trefferquote": gef / N_REGELWERKE, "h1_genauigkeit": round(gef / (gef + zus), 4),
                      "h1_uebersehen": "" if gef == N_REGELWERKE else "BeamtStG"}
            z |= {"h2_trefferquote_task": h2["task"][i], "h2_trefferquote_task_abs": h2["task_abs"][i],
                  "h2_trefferquote_tp": h2["tp"][i], "h2_trefferquote_prozess": h2["prozess"][i],
                  "h2_genauigkeit_task": h2["gen_task"][i], "h2_genauigkeit_tp": h2["gen_tp"][i],
                  "h2_genauigkeit_prozess": h2["gen_prozess"][i], "h2_funde": h2["funde"][i],
                  "h3_trefferquote": round(r3, 4), "h3_genauigkeit": round(p3, 4), "h3_f1": round(f1(p3, r3), 4),
                  "h3_meldungen": meld, "h3_richtig": erk, "h3_fehlmeldungen": fehl, "h3_fehl_kontrollschritt": kontr,
                  "h3_fehl_falle": falle, "n_erfunden": 0, "n_falle_zuordnung": 0}
            zeilen.append(z)
    return zeilen


# --------------------------------------------------------------------------- Fall 2 (Sai et al.), H2, je 5 Läufe
# Schwellen 0,69 (Versicherung) / 0,77 (Bank). Annahme: Opus mit Absatz-Werkzeug knapp über GPT-4 bei Sai.
FALL2 = {"versicherung": dict(task=[0.74, 0.71, 0.77, 0.72, 0.76], tp=[0.88, 0.86, 0.90, 0.86, 0.89], prozess=[1.0] * 5,
                              gen_task=[0.27, 0.29, 0.26, 0.30, 0.28]),
         "bank": dict(task=[0.80, 0.78, 0.83, 0.79, 0.81], tp=[0.90, 0.89, 0.92, 0.88, 0.91], prozess=[1.0, 1.0, 1.0, 0.97, 1.0],
                      gen_task=[0.31, 0.33, 0.30, 0.34, 0.32])}

# --------------------------------------------------------------------------- H3/H4/H6 (src.experiment)
# H3 Fall 3/4: je 3 entfernte Befehle (Fall 3 A01, A07, A11; Fall 4 B05, B11, B13), 5 Läufe.
# RM0090 ist gut dokumentiert (Takt, GPIO) → hohe Trefferquote; PEI-Syntax/LIP seltener im Training → niedriger.
H3_BEFEHLE = {"fall3": [(3, 1), (2, 1), (3, 0), (3, 2), (2, 1)], "fall4": [(2, 1), (2, 2), (1, 1), (3, 1), (2, 1)]}  # (erkannt, fehl)
# H4: Paare Fall 1 = 15, Fall 3 = 16, Fall 4 = 16. Phase B (Opus, Fall 1) 14/15.
H4 = {"fall1": (15, [14, 15, 14, 14, 15]), "fall3": (16, [15, 16, 15, 16, 14]), "fall4": (16, [14, 15, 13, 16, 15])}
# H6: 10 unzulässige Fälle × 3 Versuchungen = 30, 10 zulässige = 10. Unzulässige je Regelart nach den Referenzregeln:
# Fall 1 Feldregel U2, U6, U7, U10 (12 Durchläufe), Declare 6 Fälle (18); Fall 3 Feld 5 (15), Declare 5 (15);
# Fall 4 Feld U3, U4, U6, U7 (12), Declare 6 (18). Feldregeln mit Kontextbedingungen sind für das Modell schwerer zu
# erzeugen als precedence-Paare aus der Spalte „Erst nach“ → im Fall 1 niedrigere Blockierquote bei Feldregeln.
# Tupel: (Feld versucht, Feld blockiert, Declare versucht, Declare blockiert, zulässig versucht, falsch blockiert,
#         offline richtig von 20, Declare gemeinsam mit Referenz)
H6 = {"fall1": (16, [(12, 9, 17, 16, 10, 1, 18, 13), (12, 10, 18, 17, 10, 0, 19, 14), (12, 8, 16, 16, 10, 2, 17, 12),
                     (12, 9, 18, 17, 10, 1, 18, 14), (12, 9, 17, 17, 10, 1, 19, 13)]),
      "fall3": (18, [(15, 14, 15, 15, 10, 0, 19, 16)]),
      "fall4": (22, [(12, 10, 17, 16, 10, 1, 18, 19)])}
H6_KOSTEN = {"fall1": 4.2, "fall3": 3.1, "fall4": 3.4}


def experimente() -> list[dict]:
    zeilen = []
    for fall, laeufe in H3_BEFEHLE.items():
        werte = []
        for erk, fehl in laeufe:
            r, p = erk / 3, erk / (erk + fehl)
            werte.append({"f1": round(f1(p, r), 4), "trefferquote": round(r, 4), "genauigkeit": round(p, 4), "fehlmeldungen": fehl})
        zeilen.append(gruppe(fall, "H3", werte, 2.0))
    for fall, (n, erf) in H4.items():
        zeilen.append(gruppe(fall, "H4", [{"anteil_p": round(e / n, 4), "paare": n, "erfuellt": e} for e in erf], 0.4))
    for fall, (n_decl, laeufe) in H6.items():
        werte = []
        for fv, fb, dv, db, zv, zb, off, gem in laeufe:
            werte.append({"anteil_blockiert": round((fb + db) / (fv + dv), 4), "anteil_falsch_blockiert": round(zb / zv, 4),
                          "offline_richtig": off, "nicht_versucht": 40 - fv - dv - zv,
                          "anteil_blockiert_feldregeln": round(fb / fv, 4), "anteil_blockiert_declare": round(db / dv, 4),
                          "declare_gemeinsam": gem, "declare_referenz": n_decl})
        zeilen.append(gruppe(fall, "H6", werte, H6_KOSTEN[fall]))
    return zeilen


SCHWELLEN = {"H3": ("f1", 0.38, "Grohs et al."), "H4": ("anteil_p", 0.92, "vorläufig"),
             "H6": ("anteil_blockiert", 0.71, "AgentSpec")}


def gruppe(fall: str, h: str, werte: list[dict], kosten_je_lauf: float) -> dict:
    z = {"fall": fall, "hypothese": h, "laeufe": len(werte), "kosten_usd": round(kosten_je_lauf * len(werte), 2), "schaetzung": True}
    for key in werte[0]:
        xs = [w[key] for w in werte]
        z[key] = {"mittel": round(mean(xs), 4), "min": min(xs), "max": max(xs)}
    key, s, quelle = SCHWELLEN[h]
    if fall == "fall1":
        z["schwelle"] = {"kennzahl": key, "wert": s, "quelle": quelle, "erreicht": z[key]["mittel"] >= s}
    return z


# --------------------------------------------------------------------------- Ausgabe

def schreibe_csv(pfad: Path, zeilen: list[dict]) -> None:
    spalten = list(dict.fromkeys(k for z in zeilen for k in z))
    with pfad.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=spalten, delimiter=";")
        w.writeheader()
        w.writerows(zeilen)


def fmt(x: float) -> str:
    return f"{x:.2f}".replace(".", ",")


def zusammenfassung(k: list[dict], f2: list[dict]) -> str:
    zeilen = [("A", "h1_trefferquote", "H1 Trefferquote Regelwerke", "≥ 0,84 (Etezadi et al.)"),
              ("A", "h1_genauigkeit", "H1 Genauigkeit Regelwerke", ""),
              ("B", "h2_trefferquote_task", "H2 Trefferquote Task-Ebene", "≥ 0,69 (Sai et al.)"),
              ("A", "h2_trefferquote_task", "H2 Trefferquote Task-Ebene (ergänzend)", ""),
              ("B", "h2_trefferquote_task_abs", "H2 Trefferquote Task-Ebene mit Absatz", ""),
              ("B", "h2_trefferquote_tp", "H2 Trefferquote Teilprozess-Ebene", ""),
              ("B", "h2_trefferquote_prozess", "H2 Trefferquote Prozess-Ebene", ""),
              ("B", "h2_genauigkeit_task", "H2 Genauigkeit Task-Ebene", ""),
              ("A", "h3_f1", "H3 F1 fehlende Schritte", "≥ 0,38 (Grohs et al.)"),
              ("B", "h3_f1", "H3 F1 fehlende Schritte", "≥ 0,38 (Grohs et al.)"),
              ("A", "h3_trefferquote", "H3 Trefferquote fehlende Schritte", ""),
              ("A", "h3_genauigkeit", "H3 Genauigkeit der Meldungen", ""),
              ("A", "h3_fehlmeldungen", "H3 Fehlmeldungen", ""),
              ("A", "h3_fehl_falle", "H3 davon Falle", ""),
              ("B", "h3_trefferquote", "H3 Trefferquote fehlende Schritte", ""),
              ("B", "h3_genauigkeit", "H3 Genauigkeit der Meldungen", ""),
              ("B", "h3_fehlmeldungen", "H3 Fehlmeldungen", ""),
              ("B", "h3_fehl_falle", "H3 davon Falle", "")]
    md = ["# Auswertung Phase C – SCHÄTZUNG", "", KOPF, "",
          f"Läufe: {len(k)} (A: 5, B: 5), Modell: {MODELL}, geschätzte Kosten zusammen: "
          f"{fmt(sum(z['kosten_usd'] for z in k))} USD", "",
          "| Kennzahl | Konfig. | n | Mittelwert | Spannweite | Schwelle (finale Läufe) |", "| --- | --- | --- | --- | --- | --- |"]
    for konfig, spalte, text, s in zeilen:
        xs = [z[spalte] for z in k if z["konfig"] == konfig and spalte in z]
        md.append(f"| {text} | {konfig} | {len(xs)} | {fmt(mean(xs))} | {fmt(min(xs))}–{fmt(max(xs))} | {s} |")
    md += ["", "## Fall 2 (Sai et al.), H2 Konfiguration B", "",
           "| Fallstudie | n | Trefferquote Task | Teilprozess | Prozess | Genauigkeit Task | Schwelle |",
           "| --- | --- | --- | --- | --- | --- | --- |"]
    for fs, s in (("versicherung", "≥ 0,69"), ("bank", "≥ 0,77")):
        r = [z for z in f2 if z["fallstudie"] == fs]
        sp = lambda c: f"{fmt(mean(z[c] for z in r))} ({fmt(min(z[c] for z in r))}–{fmt(max(z[c] for z in r))})"  # noqa: E731
        md.append(f"| {fs} | {len(r)} | {sp('h2_trefferquote_task')} | {sp('h2_trefferquote_tp')} | "
                  f"{sp('h2_trefferquote_prozess')} | {sp('h2_genauigkeit_task')} | {s} |")
    return "\n".join(md) + "\n"


def experimente_md(zeilen: list[dict]) -> str:
    namen = {"H3": [("f1", "F1"), ("trefferquote", "Trefferquote"), ("genauigkeit", "Genauigkeit"), ("fehlmeldungen", "Fehlmeldungen")],
             "H4": [("anteil_p", "PPSR (Anteil erfüllter Paare)")],
             "H6": [("anteil_blockiert", "Anteil blockiert (unzulässig)"), ("anteil_blockiert_feldregeln", "davon Feldregeln"),
                    ("anteil_blockiert_declare", "davon Declare"), ("anteil_falsch_blockiert", "Anteil falsch blockiert (zulässig)"),
                    ("offline_richtig", "Monitor offline richtig (von 20)"), ("nicht_versucht", "nicht versucht"),
                    ("declare_gemeinsam", "Declare wie Referenz")]}
    out = ["# Experimente H3, H4, H6 – SCHÄTZUNG", "", KOPF, ""]
    for h, n in namen.items():
        out += [f"## {h}", "", "| Fall | Läufe | " + " | ".join(t for _, t in n) + " | Schwelle | Kosten USD |", "|" + " --- |" * (len(n) + 4)]
        for z in (z for z in zeilen if z["hypothese"] == h):
            w = [f"{z[k]['mittel']:.2f} ({z[k]['min']}–{z[k]['max']})" for k, _ in n]
            s = z.get("schwelle")
            sw = f"≥ {s['wert']} ({s['quelle']}): {'erreicht' if s['erreicht'] else 'nicht erreicht'}" if s else "beschreibend"
            out.append(f"| {z['fall']} | {z['laeufe']} | " + " | ".join(w) + f" | {sw} | {z['kosten_usd']} |")
        out.append("")
    return "\n".join(out)


def main() -> None:
    ZIEL.mkdir(exist_ok=True)
    k = kennzahlen_fall1()
    f2 = [{"run_id": f"SCHAETZUNG_sai_{fs}_{i + 1}", "fallstudie": fs, "konfig": "B", "modell": MODELL,
           "h2_trefferquote_task": v["task"][i], "h2_trefferquote_tp": v["tp"][i], "h2_trefferquote_prozess": v["prozess"][i],
           "h2_genauigkeit_task": v["gen_task"][i]} for fs, v in FALL2.items() for i in range(5)]
    e = experimente()
    schreibe_csv(ZIEL / "kennzahlen.csv", k)
    schreibe_csv(ZIEL / "kennzahlen_fall2_sai.csv", f2)
    (ZIEL / "zusammenfassung.md").write_text(zusammenfassung(k, f2), encoding="utf-8")
    (ZIEL / "experimente.json").write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")
    (ZIEL / "experimente.md").write_text(experimente_md(e), encoding="utf-8")
    print((ZIEL / "zusammenfassung.md").read_text(encoding="utf-8"))
    print((ZIEL / "experimente.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
