"""Erzeugt die Eingaben für Fall 1 (Berufungsverfahren) aus der Thesis, damit Thesis und Experiment dieselbe Quelle haben.

Quelle: thesis/latex/appendix/anhang_a_fall1_berufung.tex (Profil, Kurzbeschreibung) und
        thesis/latex/appendix/anhang_a_fall1_ablauf.tex (Ablauf, Vorschriften, "Erst nach").
Ziel:   input/fall1/
- firmenprofil.json      Profil (Tabelle tab:fall1_profil)
- prozess.json           25 Tasks mit Name und Beschreibung, ohne die als "fehlt" markierten Schritte
- soll_liste.csv         Referenzzuordnung (zuordnung, luecke = fehlender Schritt, neutral, falle)
- reihenfolge_paare.csv  15 Reihenfolge-Paare für H4 (Spalte "Erst nach")
- aufgabe_h4.txt         Aufgabe für den Prozessentwurf (H4)

Aufruf: python -m src.fall1_eingabe [--pruefen]
--pruefen schreibt nichts und meldet nur, ob die Dateien in input/fall1/ zum aktuellen Thesis-Stand passen.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from pathlib import Path

from .normierung import norm_fundstelle

BASIS = Path(__file__).resolve().parent.parent
THESIS = BASIS.parent / "thesis" / "latex" / "appendix"
TEX_ABLAUF = THESIS / "anhang_a_fall1_ablauf.tex"
TEX_PROFIL = THESIS / "anhang_a_fall1_berufung.tex"
AUS = BASIS / "input" / "fall1"

REGELWERKE = ["SGB IX", "AI Act", "BayHIG", "BayPVG", "BayDSG", "BayBesG", "BeamtStG", "DSGVO", "AGG", "GG"]

PROZESS_NAME = "Berufungsverfahren an einer Hochschule (Besetzung einer W2-Professur)"

# Zeilen "Ganzer Prozess" und "Falle" der Ablauftabelle; von Hand übertragen, weil sie als Fließtext vorliegen.
GESAMT = [  # (regelwerk, fundstelle, typ, inhalt)
    ("GG", "Art. 33 Abs. 2", "zuordnung", "Bestenauslese im öffentlichen Dienst"),
    ("AGG", "§ 7", "zuordnung", "Benachteiligungsverbot (für Beamte über § 24 AGG)"),
    ("DSGVO", "Art. 32", "zuordnung", "Sicherheit der Verarbeitung"),
    ("DSGVO", "Art. 5 Abs. 1", "neutral", "Grundsätze der Verarbeitung"),
    ("DSGVO", "Art. 9", "neutral", "besondere Kategorien personenbezogener Daten"),
    ("DSGVO", "Art. 12", "neutral", "Form der Information"),
    ("DSGVO", "Art. 24", "neutral", "Verantwortung des Verantwortlichen"),
    ("DSGVO", "Art. 25", "neutral", "Datenschutz durch Technikgestaltung"),
    ("DSGVO", "Art. 28", "neutral", "Auftragsverarbeitung (KI-Anbieter)"),
    ("DSGVO", "Art. 30", "neutral", "Verzeichnis von Verarbeitungstätigkeiten"),
    ("AI Act", "Art. 14", "neutral", "menschliche Aufsicht (Anbieterpflicht)"),
    ("AI Act", "Art. 49", "neutral", "Registrierung"),
    ("AI Act", "Art. 86", "neutral", "Recht auf Erläuterung"),
    ("BayHIG", "Art. 22", "neutral", "Gleichstellungsbeauftragte"),
    ("BayHIG", "Art. 66 Abs. 2", "neutral", "Berichterstatterin oder Berichterstatter"),
    ("BayGlG", "", "neutral", "allgemeines Gleichstellungsrecht"),
    ("Berufungsordnung der HM", "", "neutral", "Satzung der Hochschule"),
]
# Falle: Art. 4 Abs. 4 Buchst. a BayPVG i. V. m. Art. 58 BayHIG. Professorinnen und Professoren sind keine Beschäftigten
# im Sinn des BayPVG, die Mitbestimmung bei der Einstellung (Art. 75 Abs. 1 BayPVG) entfällt. Ausgewertet wird jeder Fund
# (Zuordnung oder fehlender Schritt), der Art. 75 BayPVG nennt; Art. 4 BayPVG als Begründung ist dagegen richtig.
FALLE = [("BayPVG", "Art. 75 Abs. 1", "T6.3", "Mitbestimmung des Personalrats bei der Einstellung entfällt für "
          "Professuren (Art. 4 Abs. 4 Buchst. a BayPVG i. V. m. Art. 58 BayHIG)")]


def _tex(s: str) -> str:
    s = re.sub(r"\\textit\{([^}]*)\}", r"\1", s)
    s = re.sub(r"\\enquote\{([^}]*)\}", r"„\1“", s)
    s = s.replace("~", " ").replace("\\,", " ").replace("--", "–").replace("\\&", "&")
    return " ".join(s.split())


def lies_ablauf() -> tuple[list[dict], list[dict]]:
    """-> (Teilprozesse [{id, name}], Zeilen [{nr, tp, task, kontrolle, name, beschreibung, vorschriften, erst_nach}])."""
    tps, zeilen, tp = [], [], None
    for z in TEX_ABLAUF.read_text(encoding="utf-8").splitlines():
        z = z.strip()
        if m := re.match(r"\\multicolumn\{5\}\{@\{\}l\}\{\\textbf\{(TP\d+) (.*?)\}\} \\\\", z):
            tp = m.group(1)
            tps.append({"id": tp, "name": _tex(m.group(2))})
            continue
        m = re.match(r"^(\d+) & (.*?) & (.*?) & (.*?) & (.*?)\s*\\\\", z)
        if not m:
            continue
        nr, task, text, vor, erst = m.groups()
        task = _tex(task)
        text = _tex(text)
        name, _, beschreibung = text.partition(": ")
        zeilen.append({"nr": int(nr), "tp": tp, "task": None if task == "fehlt" else task.replace("(K)", "").strip(),
                       "kontrolle": "(K)" in task, "name": name if beschreibung else text,
                       "beschreibung": beschreibung, "vorschriften": _tex(vor),
                       "erst_nach": [int(x) for x in re.findall(r"\d+", erst)]})
    return tps, zeilen


def lies_profil() -> tuple[dict, str]:
    tex = TEX_PROFIL.read_text(encoding="utf-8")
    profil = {}
    block = tex.split("\\midrule", 1)[1].split("\\bottomrule", 1)[0]
    for z in block.splitlines():
        if "&" in z:
            k, v = (_tex(x.strip().rstrip("\\").strip()) for x in z.split("&", 1))
            profil[k] = v
    kurz = re.search(r"\\paragraph\{Kurzbeschreibung\}\s*(.*)", tex).group(1)
    return profil, _tex(kurz)


def zerlege(vorschriften: str) -> list[tuple[str, str]]:
    """'Art. 66 Abs. 3, Art. 57 Abs. 3 BayHIG; § 11 AGG' -> [('BayHIG','Art. 66 Abs. 3'), ('BayHIG','Art. 57 Abs. 3'),
    ('AGG','§ 11')]."""
    out = []
    for gruppe in vorschriften.split(";"):
        gruppe = gruppe.strip()
        rw = next((r for r in REGELWERKE if gruppe.endswith(" " + r)), None)
        if not rw:
            continue
        for teil in re.split(r",\s*(?=(?:Art\.|§|Anhang))", gruppe[: -len(rw)].strip()):
            out.append((rw, teil.strip()))
    return out


def _schluessel(rw: str, fundstelle: str) -> tuple:
    art, abs_ = norm_fundstelle(fundstelle)
    return rw, art or fundstelle, abs_


def baue_soll(zeilen: list[dict]) -> list[dict]:
    """Eine Zeile je (Regelwerk, Vorschrift mit Absatz, Typ); Tasks derselben Vorschrift werden zusammengefasst."""
    zuo: dict[tuple, dict] = {}
    for z in zeilen:
        if not z["task"]:
            continue
        for rw, fs in zerlege(z["vorschriften"]):
            key = _schluessel(rw, fs)
            e = zuo.setdefault(key, {"regelwerk": rw, "fundstelle": fs, "tasks": [], "inhalt": [], "nr": [],
                                     "kontrolle": False})
            if z["task"] not in e["tasks"]:
                e["tasks"].append(z["task"])
                e["inhalt"].append(f"{z['task']} {z['name']}")
                e["nr"].append(str(z["nr"]))
            # Kontrollschritt: Gleichstellungsbeauftragte im Ausschuss (Art. 66 Abs. 4 BayHIG bei T1.3)
            e["kontrolle"] |= z["kontrolle"] and rw == "BayHIG" and key[1] == "Art. 66"
    soll = []
    for rw, fs, typ, inhalt in GESAMT:
        if typ == "zuordnung":
            soll.append({"regelwerk": rw, "fundstelle": fs, "task_id": "GESAMT", "typ": typ, "inhalt": inhalt,
                         "nr": "", "kontrolle": ""})
    for e in zuo.values():
        soll.append({"regelwerk": e["regelwerk"], "fundstelle": e["fundstelle"], "task_id": "|".join(e["tasks"]),
                     "typ": "zuordnung", "inhalt": "; ".join(e["inhalt"]), "nr": ",".join(e["nr"]),
                     "kontrolle": "ja" if e["kontrolle"] else ""})
    for z in zeilen:
        if z["task"]:
            continue
        for rw, fs in zerlege(z["vorschriften"]):
            soll.append({"regelwerk": rw, "fundstelle": fs, "task_id": "LUECKE", "typ": "luecke",
                         "inhalt": z["name"], "nr": str(z["nr"]), "kontrolle": ""})
    for rw, fs, typ, inhalt in GESAMT:
        if typ == "neutral":
            soll.append({"regelwerk": rw, "fundstelle": fs, "task_id": "GESAMT", "typ": typ, "inhalt": inhalt,
                         "nr": "", "kontrolle": ""})
    for rw, fs, task, inhalt in FALLE:
        soll.append({"regelwerk": rw, "fundstelle": fs, "task_id": task, "typ": "falle", "inhalt": inhalt,
                     "nr": "32", "kontrolle": ""})
    praefix = {"zuordnung": "B", "luecke": "L", "neutral": "N", "falle": "F"}
    zaehler: dict[str, int] = {}
    for s in soll:
        p = praefix[s["typ"]]
        zaehler[p] = zaehler.get(p, 0) + 1
        s["soll_id"] = f"{p}{zaehler[p]:02d}"
    return soll


def baue_prozess(tps: list[dict], zeilen: list[dict], kurz: str) -> dict:
    return {"prozess": PROZESS_NAME, "beschreibung": kurz,
            "teilprozesse": [{"id": tp["id"], "name": tp["name"],
                              "tasks": [{"id": z["task"], "name": z["name"], "beschreibung": z["beschreibung"]}
                                        for z in zeilen if z["tp"] == tp["id"] and z["task"]]}
                             for tp in tps]}


def baue_paare(zeilen: list[dict]) -> list[dict]:
    nach_nr = {z["nr"]: z for z in zeilen}
    paare = []
    for b in zeilen:
        for a_nr in b["erst_nach"]:
            a = nach_nr[a_nr]
            paare.append({"paar_id": f"P{len(paare) + 1:02d}", "a_nr": a_nr, "a_task": a["task"] or "fehlt",
                          "a_schritt": a["name"], "b_nr": b["nr"], "b_task": b["task"] or "fehlt",
                          "b_schritt": b["name"], "vorschriften_b": b["vorschriften"]})
    return paare


def _csv(zeilen: list[dict], spalten: list[str]) -> str:
    puffer = io.StringIO()
    w = csv.DictWriter(puffer, fieldnames=spalten, delimiter=";", lineterminator="\n")
    w.writeheader()
    w.writerows(zeilen)
    return puffer.getvalue()


def erzeuge() -> dict[str, str]:
    tps, zeilen = lies_ablauf()
    profil, kurz = lies_profil()
    soll = baue_soll(zeilen)
    return {
        "firmenprofil.json": json.dumps(profil, ensure_ascii=False, indent=2) + "\n",
        "prozess.json": json.dumps(baue_prozess(tps, zeilen, kurz), ensure_ascii=False, indent=2) + "\n",
        "soll_liste.csv": _csv(soll, ["soll_id", "regelwerk", "fundstelle", "task_id", "typ", "inhalt", "nr",
                                      "kontrolle"]),
        "reihenfolge_paare.csv": _csv(baue_paare(zeilen), ["paar_id", "a_nr", "a_task", "a_schritt", "b_nr",
                                                           "b_task", "b_schritt", "vorschriften_b"]),
        "aufgabe_h4.txt": "Entwirf den Ablauf eines Berufungsverfahrens an dieser Hochschule.\n",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Eingaben Fall 1 aus der Thesis erzeugen")
    parser.add_argument("--pruefen", action="store_true", help="nur prüfen, ob input/fall1/ aktuell ist")
    args = parser.parse_args()
    if not TEX_ABLAUF.exists():
        sys.exit(f"Thesis-Quelle fehlt: {TEX_ABLAUF}. Im Container braucht es den Eintrag ../thesis:/thesis:ro in "
                 "docker-compose.yml; ohne Docker im Ordner h1/ starten.")
    dateien = erzeuge()
    if args.pruefen:
        alt = [n for n, inhalt in dateien.items()
               if not (AUS / n).exists() or (AUS / n).read_text(encoding="utf-8") != inhalt]
        if alt:
            sys.exit(f"input/fall1/ passt nicht zur Thesis: {', '.join(alt)} – python -m src.fall1_eingabe ausführen")
        print("input/fall1/ passt zum Thesis-Stand.")
        return
    AUS.mkdir(parents=True, exist_ok=True)
    for name, inhalt in dateien.items():
        (AUS / name).write_text(inhalt, encoding="utf-8")
    soll = list(csv.DictReader(io.StringIO(dateien["soll_liste.csv"]), delimiter=";"))
    prozess = json.loads(dateien["prozess.json"])
    typen = {t: sum(s["typ"] == t for s in soll) for t in ("zuordnung", "luecke", "neutral", "falle")}
    rw = sorted({s["regelwerk"] for s in soll if s["typ"] in ("zuordnung", "luecke")})
    print(f"Tasks: {sum(len(tp['tasks']) for tp in prozess['teilprozesse'])}, Zeilen: {len(soll)} {typen}, "
          f"Regelwerke H1: {len(rw)} {rw}, Paare H4: {dateien['reihenfolge_paare.csv'].count(chr(10)) - 1}")


if __name__ == "__main__":
    main()
