"""Recherche-Werkzeuge für technische Dokumente (Fall 3: RM0090, Fall 4: ETSI-Normen), gleiche Schnittstelle wie
src/werkzeuge.py: suche_regelwerk, inhaltsverzeichnis, lade_norm, suche_volltext.

Die PDFs sind frei erhältlich, dürfen aber nicht im öffentlichen Repository liegen. Sie werden einmal heruntergeladen
und nach input/<fall>/dokumente/ gelegt (Dateinamen und URLs in fall.json, Abschnitt "dokumente"):

    python -m src.dokument_werkzeuge --fall fall4 --liste      # zeigt, welche PDFs fehlen und woher sie kommen
    python -m src.dokument_werkzeuge --fall fall4 --test       # zerlegt die PDFs in Abschnitte und prüft Stichproben

Ein Abschnitt ist eine nummerierte Überschrift (z. B. "6.14.6 +CTSDS ..."), seine "Norm" heißt "Abschn. 6.14.6".
Bei Fällen mit rechtsportale: true (Fall 4: DSGVO, BayDSG, BayPVG) fallen alle übrigen Regelwerke auf die
Rechtsportale aus src/werkzeuge.py zurück.
"""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

from .werkzeuge import FUNKTIONEN, MAX_TREFFER, MAX_ZEICHEN, Werkzeuge, _kuerze, tool_definitionen

BASIS = Path(__file__).resolve().parent.parent
_UEBERSCHRIFT = re.compile(r"^(\d{1,2}(?:\.\d{1,3}){0,5})\.?\s+([A-Za-z+][^\n]{2,140})$")
_PUNKTE = re.compile(r"\.{4,}|\s\d+\s*$")


def _ist_titel(nummer: str, titel: str) -> bool:
    """Schließt Codezeilen mit Zeilennummern und Tabellenzeilen aus: kein =, ;, {, }, ->; einstufige Nummern
    nur mit großem Anfangsbuchstaben."""
    if re.search(r"[=;{}]|->", titel):
        return False
    return "." in nummer or titel[:1].isupper()


def abschnitt_schluessel(norm: str) -> str | None:
    """'Abschn. 6.14.6' / '6.14.6' / 'clause 6.14.6' / 'Section 7.3.2' -> '6.14.6'."""
    m = re.search(r"(\d{1,2}(?:\.\d{1,3}){0,5})", norm or "")
    return m.group(1) if m else None


def zerlege_pdf(pfad: Path) -> dict[str, dict]:
    """PDF -> {nummer: {"norm", "ueberschrift", "text"}}. Inhaltsverzeichnis-Zeilen (Punktreihen, Seitenzahl am
    Ende) zählen nicht als Überschrift; bei mehrfachem Vorkommen gewinnt der Abschnitt mit dem längsten Text."""
    from pypdf import PdfReader
    zeilen = []
    for seite in PdfReader(str(pfad)).pages:
        zeilen += (seite.extract_text() or "").splitlines()
    abschnitte: dict[str, dict] = {}
    aktuell, puffer = None, []

    def ablegen():
        if aktuell is None:
            return
        nr, titel = aktuell
        text = "\n".join(puffer).strip()
        if nr not in abschnitte or len(text) > len(abschnitte[nr]["text"]):
            abschnitte[nr] = {"norm": f"Abschn. {nr}", "ueberschrift": titel.strip(), "text": text}

    for z in zeilen:
        s = z.strip()
        m = _UEBERSCHRIFT.match(s)
        if m and not _PUNKTE.search(s) and _ist_titel(m.group(1), m.group(2)):
            ablegen()
            aktuell, puffer = (m.group(1), m.group(2)), []
        else:
            puffer.append(s)
    ablegen()
    return abschnitte


class DokumentWerkzeuge:
    """Werkzeuge über die lokalen PDFs eines Falls; optional mit Rückfall auf die Rechtsportale."""

    def __init__(self, fall: dict, dokument_dir: Path, mit_recht: bool):
        self.fall = fall
        self.dir = dokument_dir
        self.recht = Werkzeuge() if mit_recht else None
        self._doks: dict[str, dict] = {}

    # Dokumente ---------------------------------------------------------------
    def _eintrag(self, regelwerk: str) -> dict | None:
        r = " ".join((regelwerk or "").lower().split())
        for d in self.fall.get("dokumente", []):
            name = d["regelwerk"].lower()
            if r and (r == name or name in r or r in name.replace(" ", "") or r.replace(" ", "") == name.replace(" ", "")):
                return d
        return None

    def _abschnitte(self, d: dict) -> dict[str, dict] | None:
        if d["regelwerk"] in self._doks:
            return self._doks[d["regelwerk"]]
        pdf = self.dir / d["datei"]
        if not pdf.exists():
            return None
        cache = self.dir / f".{d['datei']}.json"
        if cache.exists() and cache.stat().st_mtime >= pdf.stat().st_mtime:
            abschnitte = json.loads(cache.read_text(encoding="utf-8"))
        else:
            abschnitte = zerlege_pdf(pdf)
            cache.write_text(json.dumps(abschnitte, ensure_ascii=False), encoding="utf-8")
        self._doks[d["regelwerk"]] = abschnitte
        return abschnitte

    def _nicht_vorhanden(self, d: dict) -> dict:
        return {"regelwerk": d["regelwerk"], "fehler": "nicht gefunden",
                "hinweis": f"Dokument liegt nicht vor ({d['datei']})"}

    # Funktionen für das Modell -------------------------------------------------
    def suche_regelwerk(self, stichwort: str) -> dict:
        s = (stichwort or "").lower()
        treffer = [{"regelwerk": d["regelwerk"], "titel": d["titel"], "quelle_url": d.get("url", "")}
                   for d in self.fall.get("dokumente", [])
                   if not s or any(w in (d["regelwerk"] + " " + d["titel"]).lower() for w in s.split())]
        if self.recht is not None:
            treffer += [t for t in self.recht.suche_regelwerk(stichwort).get("treffer", []) if "fehler" not in t]
        treffer = treffer[:MAX_TREFFER]
        return {"stichwort": stichwort, "treffer": treffer, **({} if treffer else {"fehler": "nicht gefunden"})}

    def inhaltsverzeichnis(self, regelwerk: str) -> dict:
        d = self._eintrag(regelwerk)
        if d is None:
            return self.recht.inhaltsverzeichnis(regelwerk) if self.recht else {"regelwerk": regelwerk, "fehler": "nicht gefunden"}
        ab = self._abschnitte(d)
        if ab is None:
            return self._nicht_vorhanden(d)
        return {"regelwerk": d["regelwerk"], "titel": d["titel"], "quelle_url": d.get("url", ""),
                "eintraege": [{"norm": a["norm"], "ueberschrift": a["ueberschrift"][:80]} for a in ab.values()]}

    def lade_norm(self, regelwerk: str, norm: str) -> dict:
        d = self._eintrag(regelwerk)
        if d is None:
            return self.recht.lade_norm(regelwerk, norm) if self.recht else {"regelwerk": regelwerk, "norm": norm, "fehler": "nicht gefunden"}
        ab = self._abschnitte(d)
        if ab is None:
            return self._nicht_vorhanden(d)
        a = ab.get(abschnitt_schluessel(norm) or "")
        if a is None:
            return {"regelwerk": d["regelwerk"], "norm": norm, "fehler": "nicht gefunden",
                    "hinweis": "Abschnitt nicht im Dokument; inhaltsverzeichnis verwenden"}
        return {"regelwerk": d["regelwerk"], "norm": a["norm"], "ueberschrift": a["ueberschrift"], "text": a["text"],
                "quelle_url": d.get("url", ""), "fassung_datum": d["titel"]}

    def suche_volltext(self, regelwerk: str, begriff: str) -> dict:
        d = self._eintrag(regelwerk)
        if d is None:
            return self.recht.suche_volltext(regelwerk, begriff) if self.recht else {"regelwerk": regelwerk, "fehler": "nicht gefunden"}
        ab = self._abschnitte(d)
        if ab is None:
            return self._nicht_vorhanden(d)
        b = (begriff or "").lower().strip()
        treffer = []
        for a in ab.values():
            i = a["text"].lower().find(b) if b else -1
            if i < 0 and b and b in a["ueberschrift"].lower():
                i = 0
            if i >= 0:
                start = max(0, i - 120)
                treffer.append({"norm": a["norm"], "ueberschrift": a["ueberschrift"][:80], "auszug": a["text"][start:start + 300]})
            if len(treffer) >= MAX_TREFFER:
                break
        return {"regelwerk": d["regelwerk"], "begriff": begriff, "treffer": treffer,
                **({} if treffer else {"fehler": "nicht gefunden"})}

    # Schnittstelle wie Werkzeuge -------------------------------------------------
    def definitionen(self) -> list[dict]:
        return tool_definitionen()

    def ausfuehren(self, name: str, argumente: dict) -> tuple[str, dict]:
        start = time.monotonic()
        try:
            ergebnis = getattr(self, name)(**argumente) if name in FUNKTIONEN else {"fehler": f"unbekanntes Werkzeug {name}"}
        except Exception as e:
            ergebnis = {"fehler": f"technischer Fehler: {type(e).__name__}: {e}"[:300]}
        text = _kuerze(ergebnis)
        protokoll = {"funktion": name, "parameter": argumente, "gefunden": "fehler" not in ergebnis,
                     "quelle_url": ergebnis.get("quelle_url"),
                     "gekuerzt": len(json.dumps(ergebnis, ensure_ascii=False)) > MAX_ZEICHEN,
                     "dauer_s": round(time.monotonic() - start, 2)}
        if "fehler" in ergebnis:
            protokoll["fehler"] = ergebnis["fehler"]
        return text, protokoll


def main() -> None:
    from .faelle import fall_dir, lade_fall
    p = argparse.ArgumentParser(description="Dokument-Werkzeuge für Fall 3/4")
    p.add_argument("--fall", required=True, choices=["fall3", "fall4"])
    p.add_argument("--liste", action="store_true")
    p.add_argument("--test", action="store_true")
    a = p.parse_args()
    fall = lade_fall(a.fall)
    ddir = fall_dir(a.fall) / "dokumente"
    for d in fall["dokumente"]:
        da = (ddir / d["datei"]).exists()
        print(f"{'OK    ' if da else 'FEHLT '} {d['regelwerk']}: {ddir / d['datei']}\n       {d['url']}")
    if a.test:
        w = DokumentWerkzeuge(fall, ddir, mit_recht=False)
        for d in fall["dokumente"]:
            inh = w.inhaltsverzeichnis(d["regelwerk"])
            print(d["regelwerk"], "->", inh.get("fehler") or f"{len(inh['eintraege'])} Abschnitte")


if __name__ == "__main__":
    main()
