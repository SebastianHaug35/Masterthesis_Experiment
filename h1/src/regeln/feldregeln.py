"""Feldregeln: Bedingungen an den Aufbau eines einzelnen Befehls (Grammatik G der Zielsprache).

Ein Befehl ist gültig (liegt in L(G)), wenn
  1. seine Aktivität im Aktionskatalog des Falls steht,
  2. jeder Parameter des Katalogs vorhanden ist und den angegebenen Typ hat (int, float, str, bool, list),
  3. jede Feldregel für diese Aktivität erfüllt ist. Eine Feldregel ist ein Ausdruck über p (Parameter) und k (Kontext).
"""
from __future__ import annotations

from .ausdruck import AusdruckFehler, ist_wahr

_TYPEN = {"int": int, "float": (int, float), "str": str, "bool": bool, "list": list}


def pruefe_katalog(katalog: dict[str, dict] | None, e: dict) -> list[str]:
    if katalog is None:
        return []
    eintrag = katalog.get(e["aktivitaet"])
    if eintrag is None:
        return [f"Aktivität '{e['aktivitaet']}' steht nicht im Aktionskatalog"]
    fehler = []
    parameter = e.get("parameter", {}) or {}
    for name, typ in (eintrag.get("parameter") or {}).items():
        if name not in parameter:
            fehler.append(f"Parameter '{name}' fehlt")
            continue
        wert = parameter[name]
        erwartet = _TYPEN.get(typ)
        if erwartet and (not isinstance(wert, erwartet) or (typ in ("int", "float") and isinstance(wert, bool))):
            fehler.append(f"Parameter '{name}' hat Typ {type(wert).__name__}, erwartet {typ}")
    return fehler


def pruefe_feldregeln(regeln: list[dict], e: dict, k: dict) -> list[str]:
    fehler = []
    for r in regeln:
        if r["aktivitaet"] != e["aktivitaet"]:
            continue
        try:
            ok = ist_wahr(r["bedingung"], p=e.get("parameter", {}) or {}, k=k)
        except AusdruckFehler as ex:
            ok, grund = False, f"{r['id']}: Bedingung nicht auswertbar ({ex})"
        else:
            grund = f"{r['id']}: {r.get('beschreibung') or r['bedingung']}"
        if not ok:
            fehler.append(grund)
    return fehler
