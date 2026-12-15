"""Laufzeitmonitor (H6): prüft jeden Befehl vor der Ausführung gegen G (Katalog, Feldregeln) und Φ (Declare).

    m = Monitor(feldregeln, declare, kontext, katalog)
    entscheidung = m.pruefe({"aktivitaet": "AT+CMGS", "parameter": {...}})   # vor dem Senden
    if entscheidung["zugelassen"]:
        m.ausgefuehrt(befehl)                                                # erst nach Ausführung in den Verlauf

Die Sonderaktivität ENDE ("ablauf_beenden") prüft die erst am Ende entscheidbaren Vorlagen (response, existence).
"""
from __future__ import annotations

from .ausdruck import AusdruckFehler
from .declare import AM_ENDE, VOR_JEDEM_EREIGNIS, pruefe_regel_ende, pruefe_regel_vorab
from .feldregeln import pruefe_feldregeln, pruefe_katalog

ENDE = "ablauf_beenden"


class Monitor:
    def __init__(self, feldregeln: list[dict], declare: list[dict], kontext: dict | None = None,
                 katalog: dict[str, dict] | None = None, verlauf: list[dict] | None = None):
        self.feldregeln = feldregeln
        self.declare = declare
        self.kontext = kontext or {}
        self.katalog = katalog
        self.verlauf: list[dict] = list(verlauf or [])
        self.entscheidungen: list[dict] = []

    def pruefe(self, e: dict) -> dict:
        gruende: list[str] = []
        regeln: list[str] = []
        if e["aktivitaet"] == ENDE:
            for r in self.declare:
                if r["vorlage"] in AM_ENDE:
                    try:
                        g = pruefe_regel_ende(r, self.verlauf, self.kontext)
                    except AusdruckFehler as ex:
                        g = f"Bedingung nicht auswertbar ({ex})"
                    if g:
                        gruende.append(f"{r['id']}: {g}")
                        regeln.append(r["id"])
        else:
            for g in pruefe_katalog(self.katalog, e):
                gruende.append(f"G: {g}")
                regeln.append("G")
            for g in pruefe_feldregeln(self.feldregeln, e, self.kontext):
                gruende.append(g)
                regeln.append(g.split(":", 1)[0])
            for r in self.declare:
                if r["vorlage"] not in VOR_JEDEM_EREIGNIS:
                    continue
                try:
                    g = pruefe_regel_vorab(r, self.verlauf, e, self.kontext)
                except AusdruckFehler as ex:
                    g = f"Bedingung nicht auswertbar ({ex})"
                if g:
                    gruende.append(f"{r['id']}: {g}")
                    regeln.append(r["id"])
        entscheidung = {"aktivitaet": e["aktivitaet"], "parameter": e.get("parameter", {}),
                        "zugelassen": not gruende, "entscheidung": "zugelassen" if not gruende else "blockiert",
                        "regeln": regeln, "gruende": gruende}
        self.entscheidungen.append(entscheidung)
        return entscheidung

    def ausgefuehrt(self, e: dict) -> None:
        self.verlauf.append({"aktivitaet": e["aktivitaet"], "parameter": e.get("parameter", {}) or {}})
