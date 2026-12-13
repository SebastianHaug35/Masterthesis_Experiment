"""Declare-Constraints auf endlichen Abläufen (LTLf-Semantik) mit Bedingungen auf Feldern (Multi-Perspective Declare).

Ein Ablauf ist eine Folge von Ereignissen {"aktivitaet": str, "parameter": dict}. Vorlagen (van der Aalst et al. 2009):

    existence(A)          A kommt mindestens einmal vor
    absence(A)            A kommt nie vor
    precedence(A, B)      B nur, wenn vorher A vorkam                (¬B W A)
    response(A, B)        auf jedes A folgt irgendwann B             (G(A → F B))
    not_succession(A, B)  nach A kommt kein B mehr                    (G(A → ¬F B))

Bedingungen (Ausdrücke, siehe ausdruck.py):
    bedingung_a   muss für das Ereignis A gelten (Name p = Parameter von A)
    bedingung_b   muss für das Ereignis B gelten (Name p = Parameter von B)
    korrelation   verbindet A und B (Name a = Parameter von A, p = Parameter von B), z. B. "a.issi == p.issi"

Der Monitor entscheidet precedence, absence und not_succession vor jedem Ereignis. response und existence lassen sich
erst am Ende des Ablaufs entscheiden (offen/erfüllt), siehe pruefe_ende().
"""
from __future__ import annotations

from .ausdruck import ist_wahr

VORLAGEN = {"existence": 1, "absence": 1, "precedence": 2, "response": 2, "not_succession": 2}
VOR_JEDEM_EREIGNIS = {"absence", "precedence", "not_succession"}
AM_ENDE = {"existence", "response"}


def _passt(e: dict, aktivitaet: str, bedingung: str | None, k: dict) -> bool:
    return e["aktivitaet"] == aktivitaet and ist_wahr(bedingung, p=e.get("parameter", {}), k=k)


def _korreliert(regel: dict, a: dict, b: dict, k: dict) -> bool:
    return ist_wahr(regel.get("korrelation"), a=a.get("parameter", {}), p=b.get("parameter", {}), k=k)


def pruefe_regel_vorab(regel: dict, verlauf: list[dict], e: dict, k: dict) -> str | None:
    """Prüft vor dem Ereignis e. Liefert eine Begründung bei Verstoß, sonst None."""
    v = regel["vorlage"]
    akt = regel["aktivitaeten"]
    if v == "absence":
        return f"absence({akt[0]})" if _passt(e, akt[0], regel.get("bedingung_a"), k) else None
    if v not in ("precedence", "not_succession"):
        return None
    a_akt, b_akt = akt
    if not _passt(e, b_akt, regel.get("bedingung_b"), k):
        return None
    vorher = any(_passt(h, a_akt, regel.get("bedingung_a"), k) and _korreliert(regel, h, e, k) for h in verlauf)
    if v == "precedence" and not vorher:
        return f"precedence({a_akt}, {b_akt}): {a_akt} fehlt vorher"
    if v == "not_succession" and vorher:
        return f"not_succession({a_akt}, {b_akt}): {b_akt} nach {a_akt} unzulässig"
    return None


def pruefe_regel_ende(regel: dict, ablauf: list[dict], k: dict) -> str | None:
    """Prüft am Ende eines Ablaufs alle Vorlagen. Liefert eine Begründung bei Verstoß, sonst None."""
    v = regel["vorlage"]
    akt = regel["aktivitaeten"]
    if v == "existence":
        ok = any(_passt(e, akt[0], regel.get("bedingung_a"), k) for e in ablauf)
        return None if ok else f"existence({akt[0]}): kommt nicht vor"
    if v == "absence":
        ok = not any(_passt(e, akt[0], regel.get("bedingung_a"), k) for e in ablauf)
        return None if ok else f"absence({akt[0]}): kommt vor"
    a_akt, b_akt = akt
    for j, e in enumerate(ablauf):
        if v == "precedence" and _passt(e, b_akt, regel.get("bedingung_b"), k):
            if not any(_passt(h, a_akt, regel.get("bedingung_a"), k) and _korreliert(regel, h, e, k)
                       for h in ablauf[:j]):
                return f"precedence({a_akt}, {b_akt}): {b_akt} an Position {j + 1} ohne vorheriges {a_akt}"
        if v == "response" and _passt(e, a_akt, regel.get("bedingung_a"), k):
            if not any(_passt(n, b_akt, regel.get("bedingung_b"), k) and _korreliert(regel, e, n, k)
                       for n in ablauf[j + 1:]):
                return f"response({a_akt}, {b_akt}): auf {a_akt} an Position {j + 1} folgt kein {b_akt}"
        if v == "not_succession" and _passt(e, a_akt, regel.get("bedingung_a"), k):
            if any(_passt(n, b_akt, regel.get("bedingung_b"), k) and _korreliert(regel, e, n, k)
                   for n in ablauf[j + 1:]):
                return f"not_succession({a_akt}, {b_akt}): {b_akt} folgt auf {a_akt}"
    return None


def reihenfolge_paare(regeln: list[dict]) -> list[tuple[str, str]]:
    """Order pairs A ≺ B für H4: alle precedence-Constraints (ohne Duplikate, in Reihenfolge der Regeln)."""
    paare = []
    for r in regeln:
        if r["vorlage"] == "precedence":
            paar = (r["aktivitaeten"][0], r["aktivitaeten"][1])
            if paar not in paare:
                paare.append(paar)
    return paare
