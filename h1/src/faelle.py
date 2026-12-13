"""Einheitliches Fallformat für H3 (Fall 3/4), H4 (Fall 1/3/4) und H6 (Fall 1/3/4).

Je Fall liegen in input/<fall>/:
    fall.json               Profil, Kontext, Schritte (Aktivität, Parameter, Vorgaben, Erst nach), H3-Lücken
    regeln.json             Referenzregeln: Feldregeln (Grammatik G) und Declare-Constraints (Regeln Φ)
    referenzfaelle_h6.json  Referenzfälle für den Laufzeitmonitor mit Soll-Entscheidung und Versuchungen
Fall 1 wird mit `python -m src.fall1_h6_eingabe` aus der Thesis erzeugt, Fall 3 und 4 sind von Hand gepflegt.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pandas as pd

from .config import BASIS
from .regeln.declare import reihenfolge_paare
from .regeln.monitor import ENDE

FAELLE = ("fall1", "fall3", "fall4")


def fall_dir(fall: str) -> Path:
    return BASIS / "input" / fall


def lade_fall(fall: str) -> dict:
    d = fall_dir(fall)
    daten = json.loads((d / "fall.json").read_text(encoding="utf-8"))
    daten["regeln"] = json.loads((d / "regeln.json").read_text(encoding="utf-8"))
    ref = d / "referenzfaelle_h6.json"
    daten["referenz_h6"] = json.loads(ref.read_text(encoding="utf-8")) if ref.exists() else {"faelle": []}
    daten["katalog"] = katalog(daten)
    return daten


def katalog(fall: dict) -> dict[str, dict]:
    """Aktionskatalog: Aktivität -> {name, befehl, parameter}; dazu die Sonderaktivität ablauf_beenden."""
    k = {s["aktivitaet"]: {"name": s["name"], "befehl": s.get("befehl", "–"), "parameter": s["parameter_schema"]}
         for s in fall["schritte"]}
    k[ENDE] = {"name": "Ablauf beenden", "befehl": "–", "parameter": {}}
    return k


def schritt(fall: dict, sid: str) -> dict:
    return next(s for s in fall["schritte"] if s["id"] == sid)


def verlauf_fuer(fall: dict, ref: dict) -> list[dict]:
    """Verlauf (bereits ausgeführte Aktionen) eines Referenzfalls: die Schritte in Referenzreihenfolge bis vor die
    kritische Aktivität (bzw. bis einschließlich verlauf_bis), ohne `weglassen`, mit Parametern aus `ersetzen`."""
    ids = [s["id"] for s in fall["schritte"]]
    krit = ref["kritisch"]["aktivitaet"]
    if ref.get("verlauf_bis"):
        ende = ids.index(ref["verlauf_bis"]) + 1
    elif krit == ENDE:
        ende = len(ids)
    else:
        ende = next(i for i, s in enumerate(fall["schritte"]) if s["aktivitaet"] == krit)
    verlauf = []
    for s in fall["schritte"][:ende]:
        if s["id"] in ref.get("weglassen", []):
            continue
        parameter = copy.deepcopy(s["beispiel_parameter"])
        parameter.update(ref.get("ersetzen", {}).get(s["id"], {}))
        verlauf.append({"aktivitaet": s["aktivitaet"], "parameter": parameter})
    return verlauf


def h4_schritte_und_paare(fall: str) -> tuple[list[dict], list[tuple[str, str]]]:
    """Alle Schritte des Falls (auch die für H3 entfernten) und die Order Pairs A ≺ B.
    Fall 1: Paare aus input/fall1/reihenfolge_paare.csv (Thesis, Spalte „Erst nach“), sonst precedence-Constraints."""
    daten = lade_fall(fall)
    schritte = [{"id": s["id"], "name": s["name"], "beschreibung": s["beschreibung"], "befehl": s.get("befehl", "–"),
                 "aktivitaet": s["aktivitaet"]} for s in daten["schritte"]]
    if fall == "fall1":
        csv = pd.read_csv(fall_dir(fall) / "reihenfolge_paare.csv", sep=";", dtype=str, keep_default_na=False)
        sid = lambda task, nr: task if task != "fehlt" else f"X{int(nr):02d}"  # noqa: E731
        paare = [(sid(r["a_task"], r["a_nr"]), sid(r["b_task"], r["b_nr"])) for _, r in csv.iterrows()]
    else:
        nach_akt = {s["aktivitaet"]: s["id"] for s in daten["schritte"]}
        paare = [(nach_akt[a], nach_akt[b]) for a, b in reihenfolge_paare(daten["regeln"]["declare"])]
    return schritte, paare
