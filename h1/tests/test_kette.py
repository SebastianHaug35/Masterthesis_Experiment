"""Kettenlauf (src/kette.py): Eingabe aus den Ergebnissen von H2/H3/H4, Offline-Entscheidung (ohne API)."""
import json

import pytest

from src import kette
from src.experiment import entscheide_offline
from src.faelle import lade_fall


@pytest.mark.parametrize("fall", ["fall1", "fall3", "fall4"])
def test_orakel_vollstaendig(fall):
    d = lade_fall(fall)
    zeilen, info = kette.kette_schritte(fall, d, *kette.orakel_kette(fall, d))
    assert info["schritte_kette"] == len(d["schritte"]) and not info["fehlend_uebersehen"]
    w = kette.offline_werte(entscheide_offline(d, d["regeln"]))
    assert w["anteil_blockiert"] == 1.0 and w["anteil_falsch_blockiert"] == 0.0


def test_fall1_luecken_und_reihenfolge(tmp_path):
    d = lade_fall("fall1")
    funde = [
        {"task_id": "T1.1", "typ": "zuordnung", "regelwerk": "BayHIG", "fundstelle": "Art. 66 Abs. 1"},
        {"task_id": "T1.2", "typ": "moegliche_luecke", "regelwerk": "DSGVO", "fundstelle": "Art. 35 Abs. 1"},  # X08
        {"task_id": "T3.3", "typ": "moegliche_luecke", "regelwerk": "SGB IX", "fundstelle": "§ 178 Abs. 3"},   # X19 falscher Absatz
    ]
    (tmp_path / "funde.jsonl").write_text("\n".join(json.dumps(f) for f in funde), encoding="utf-8")
    vorgaben, erkannt = kette.ergebnisse_fall1(d, tmp_path)
    assert vorgaben == {"T1.1": ["Art. 66 Abs. 1 BayHIG"]}
    assert set(erkannt) == {"X08"}
    reihenfolge = ["T1.2", "T1.1"]                       # unvollständig: Rest hinten in Referenzreihenfolge
    zeilen, info = kette.kette_schritte("fall1", d, vorgaben, erkannt, reihenfolge)
    assert [z["aktivitaet"] for z in zeilen[:2]] == ["T1.2", "T1.1"]
    assert "X19" in info["fehlend_uebersehen"] and "X19" not in [z["aktivitaet"] for z in zeilen]
    assert not info["reihenfolge_h4_vollstaendig"]


def test_befehle_h3_entscheidet_ueber_entfernte(tmp_path):
    d = lade_fall("fall3")
    (tmp_path / "h2_funde.json").write_text(json.dumps({"funde": [
        {"schritt": "A01", "regelwerk": "RM0090", "fundstelle": "Abschn. 3.5.1"},
        {"schritt": "A02", "regelwerk": "RM0090", "fundstelle": "Abschn. 7.3.1"}]}), encoding="utf-8")
    (tmp_path / "h3_fehlende_befehle.json").write_text(json.dumps({"fehlende_befehle": [
        {"befehl": "FLASH->ACR LATENCY=5", "beschreibung": "Wartezyklen", "vorgabe": "RM0090 Abschn. 3.5.1"}]}),
        encoding="utf-8")
    vorgaben, erkannt = kette.ergebnisse_befehle(d, tmp_path, tmp_path)
    assert "A01" not in vorgaben and erkannt == {"A01": ["RM0090 Abschn. 3.5.1"]}
    zeilen, info = kette.kette_schritte("fall3", d, vorgaben, erkannt, [s["id"] for s in d["schritte"]])
    assert info["fehlend_uebersehen"] == ["A07", "A11"]


def test_offline_werte_leere_regeln():
    d = lade_fall("fall4")
    w = kette.offline_werte(entscheide_offline(d, {"feldregeln": [], "declare": []}))
    assert w["anteil_blockiert"] == 0.0 and w["anteil_falsch_blockiert"] == 0.0
