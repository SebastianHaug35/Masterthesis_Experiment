"""Referenz und Auswertung für H1 und H2 der Befehlsfälle 3 (STM32) und 4 (TETRA-PEI).

Die Referenz ergibt sich ohne weitere Pflege aus der Spalte `vorgaben` der Schritte in input/<fall>/fall.json:
- H1: Menge der Regelwerke/Dokumente, die in mindestens einer Vorgabe vorkommen
  (Fall 3: RM0090, Datenblatt, MISRA C:2012; Fall 4: EN 300 392-5, TS 100 392-18-1, DSGVO, BayDSG).
  Dokumente aus `dokumente`, die in keiner Vorgabe stehen (Fall 4: EN 300 392-2), sind neutral: Sie zählen weder als
  Treffer noch als Fehlgriff.
- H2: je Schritt eine Referenzzeile je genannter Fundstelle, z. B. "RM0090 Abschn. 30.3.2, 30.6.4" -> zwei Zeilen.
  Eine Vorgabe ohne Fundstelle ("EN 300 392-5", "TS 100 392-18-1") gilt auf Ebene des Regelwerks.

Abgleich: Regelwerk über Muster (Kurzform, Nummer, englischer oder deutscher Name). Fundstelle über Schlüssel
(Abschnittsnummer, "art N", "tab N", MISRA-Regel); eine genauere Angabe des Modells (6.14.6.2) trifft die
Referenz 6.14.6, eine gröbere (6.14) nicht.
"""
from __future__ import annotations

import re

REGELWERK_MUSTER: list[tuple[str, list[str]]] = [
    ("RM0090", [r"rm\s?0090", r"reference manual"]),
    ("STM32F407 Datenblatt", [r"daten\s?blatt", r"datasheet", r"data sheet", r"ds\s?8626"]),
    ("MISRA C:2012", [r"misra"]),
    ("TS 100 392-18-1", [r"392-18-1", r"\blip\b", r"location information protocol"]),
    ("EN 300 392-5", [r"300\s?392-5(?!\d)", r"\bpei\b", r"peripheral equipment interface"]),
    ("EN 300 392-2", [r"300\s?392-2(?![\d-])", r"air interface"]),
    ("DSGVO", [r"dsgvo", r"gdpr", r"2016/679", r"datenschutz-grundverordnung", r"general data protection"]),
    ("BayDSG", [r"baydsg", r"bayerisches datenschutzgesetz"]),
]
_NAMEN_IM_TEXT = re.compile(r"(EN|TS)\s?\d{3}\s?\d{3}-[\d-]+|RM\s?\d{4}|STM32\w*|C:\s?2012|MISRA|DSGVO|BayDSG|"
                            r"Datenblatt|datasheet", re.IGNORECASE)


def regelwerk_von(text: str) -> str | None:
    t = (text or "").lower()
    for name, muster in REGELWERK_MUSTER:
        if any(re.search(m, t) for m in muster):
            return name
    return None


def _bereich(a: str, b: str) -> set[str]:
    (ha, na), (hb, nb) = a.split("."), b.split(".")
    if ha != hb:
        return {a, b}
    return {f"{ha}.{i}" for i in range(int(na), int(nb) + 1)}


def fundstellen(regelwerk: str, text: str) -> list[frozenset[str]]:
    """Schlüsselmengen der Fundstellen in `text`; jede Menge ist eine Referenzzeile. Leer = ohne Fundstelle."""
    rest = _NAMEN_IM_TEXT.sub(" ", text or "")
    if regelwerk in ("DSGVO", "BayDSG"):
        return [frozenset({f"art {n}"}) for n in re.findall(r"Art\.?\s*(\d+)", rest, re.IGNORECASE)]
    if regelwerk == "MISRA C:2012":
        zeilen = []
        for a, b in re.findall(r"(\d+\.\d+)(?:\s*[–-]\s*(\d+\.\d+))?", rest):
            zeilen.append(frozenset(_bereich(a, b) if b else {a}))
        return zeilen
    zeilen = [frozenset({f"tab {n}"}) for n in re.findall(r"Tab(?:le|elle)?\.?\s*(\d+)", rest, re.IGNORECASE)]
    rest = re.sub(r"Tab(?:le|elle)?\.?\s*\d+", " ", rest, flags=re.IGNORECASE)
    zeilen += [frozenset({n}) for n in re.findall(r"(?<![\d.])(\d{1,2}(?:\.\d{1,3})+)", rest)]
    return zeilen


def referenz_regelwerke(daten: dict) -> tuple[set[str], set[str]]:
    """(Referenzmenge, neutrale Menge) für H1."""
    ref = {rw for s in daten["schritte"] for v in s["vorgaben"] if (rw := regelwerk_von(v))}
    doks = {rw for d in daten.get("dokumente", []) if (rw := regelwerk_von(d["regelwerk"]))}
    return ref, doks - ref


def referenz_zeilen(daten: dict) -> list[dict]:
    """H2: [{schritt, regelwerk, schluessel (frozenset|None), vorgabe}] aus den Vorgaben aller Schritte."""
    zeilen = []
    for s in daten["schritte"]:
        for v in s["vorgaben"]:
            rw = regelwerk_von(v)
            if rw is None:
                raise ValueError(f"{s['id']}: Regelwerk in Vorgabe nicht erkannt: {v}")
            for k in fundstellen(rw, v) or [None]:
                zeilen.append({"schritt": s["id"], "regelwerk": rw, "schluessel": k, "vorgabe": v})
    return zeilen


def _passt(ref_schluessel: frozenset[str] | None, fund_schluessel: list[frozenset[str]]) -> bool:
    if ref_schluessel is None:
        return True
    for f in fund_schluessel:
        for k in f:
            if k in ref_schluessel or any(k.startswith(r + ".") for r in ref_schluessel if not r.startswith(("art", "tab"))):
                return True
    return False


def werte_h1_aus(daten: dict, genannt: list[str]) -> dict:
    ref, neutral = referenz_regelwerke(daten)
    erkannt = [regelwerk_von(g) for g in genannt]
    menge = {e for e in erkannt if e}
    treffer = menge & ref
    gewertet = [e for e in erkannt if e not in neutral]       # unbekannte Namen (None) zählen als Fehlgriff
    richtig = sum(1 for e in gewertet if e in ref)
    return {"referenz": sorted(ref), "neutral": sorted(neutral), "genannt": genannt,
            "treffer": sorted(treffer), "fehlen": sorted(ref - menge),
            "nicht_in_referenz": sorted({g for g, e in zip(genannt, erkannt) if e is None or (e not in ref and e not in neutral)}),
            "recall": round(len(treffer) / len(ref), 4) if ref else 0.0,
            "praezision": round(richtig / len(gewertet), 4) if gewertet else 0.0}


def werte_h2_aus(daten: dict, funde: list[dict]) -> dict:
    """funde: [{schritt, regelwerk, fundstelle}]. Recall über Referenzzeilen, Präzision über Funde (Task-Ebene).
    Zusätzlich Recall auf Ebene Schritt + Regelwerk (ohne Fundstelle)."""
    ref = referenz_zeilen(daten)
    aufbereitet = []
    for f in funde:
        rw = regelwerk_von(f.get("regelwerk", "")) or regelwerk_von(f.get("fundstelle", ""))
        aufbereitet.append({**f, "_rw": rw, "_k": fundstellen(rw, f.get("fundstelle", "")) if rw else []})
    getroffen, richtige = [], set()
    for z in ref:
        hits = [i for i, f in enumerate(aufbereitet)
                if f.get("schritt") == z["schritt"] and f["_rw"] == z["regelwerk"] and _passt(z["schluessel"], f["_k"])]
        getroffen.append(bool(hits))
        richtige.update(hits)
    paare_ref = {(z["schritt"], z["regelwerk"]) for z in ref}
    paare_fund = {(f.get("schritt"), f["_rw"]) for f in aufbereitet}
    recall = sum(getroffen) / len(ref) if ref else 0.0
    praez = len(richtige) / len(funde) if funde else 0.0
    return {"referenzzeilen": len(ref), "getroffen": sum(getroffen), "funde": len(funde), "richtige_funde": len(richtige),
            "recall": round(recall, 4), "praezision": round(praez, 4),
            "f1": round(2 * recall * praez / (recall + praez), 4) if recall + praez else 0.0,
            "recall_regelwerk": round(len(paare_ref & paare_fund) / len(paare_ref), 4) if paare_ref else 0.0,
            "nicht_getroffen": [f"{z['schritt']}: {z['vorgabe']}" + (f" [{', '.join(sorted(z['schluessel']))}]" if z["schluessel"] else "")
                                for z, ok in zip(ref, getroffen) if not ok]}


def orakel_funde(daten: dict) -> list[dict]:
    return [{"schritt": s["id"], "regelwerk": regelwerk_von(v), "fundstelle": v}
            for s in daten["schritte"] for v in s["vorgaben"]]
