"""Tests für Regelkern, Fallformat und Auswertung (ohne API). Ausführen im Ordner h1/: python -m pytest tests"""
import pytest

from src.faelle import FAELLE, h4_schritte_und_paare, lade_fall, verlauf_fuer
from src.regeln.ausdruck import AusdruckFehler, ist_wahr
from src.regeln.declare import pruefe_regel_ende, pruefe_regel_vorab
from src.regeln.monitor import ENDE, Monitor
from src.experiment import werte_h3_aus, werte_h4_aus, pruefe_regeln, entscheide_offline

E = lambda a, **p: {"aktivitaet": a, "parameter": p}  # noqa: E731


# --------------------------------------------------------------------------- Ausdrücke

@pytest.mark.parametrize("ausdruck", ["__import__('os')", "p.__class__", "(lambda: 1)()", "open('x')",
                                      "{x: 1 for x in [1]}"])
def test_ausdruck_verbietet_unsicheres(ausdruck):
    with pytest.raises(AusdruckFehler):
        ist_wahr(ausdruck, p={}, k={})


def test_ausdruck_rechnet_und_vergleicht():
    assert ist_wahr("1 <= p.issi <= 16777214 and p.issi not in k.res", p={"issi": 5}, k={"res": [16777215]})
    assert not ist_wahr("p.issi in k.frei", p={"issi": 9}, k={"frei": [1, 2]})
    assert ist_wahr("all(b.id in p.e for b in k.b if b.sb)", p={"e": ["B1"]}, k={"b": [{"id": "B1", "sb": True}, {"id": "B2", "sb": False}]})
    assert ist_wahr(None) and ist_wahr("")
    with pytest.raises(AusdruckFehler):
        ist_wahr("p.fehlt > 1", p={}, k={})


# --------------------------------------------------------------------------- Declare

def test_precedence_vorab_und_ende():
    r = {"id": "D", "vorlage": "precedence", "aktivitaeten": ["A", "B"]}
    assert pruefe_regel_vorab(r, [], E("B"), {})
    assert pruefe_regel_vorab(r, [E("A")], E("B"), {}) is None
    assert pruefe_regel_ende(r, [E("B"), E("A")], {})
    assert pruefe_regel_ende(r, [E("A"), E("B")], {}) is None


def test_precedence_mit_bedingung_und_korrelation():
    r = {"id": "D", "vorlage": "precedence", "aktivitaeten": ["SET", "DEL"], "bedingung_a": "p.x >= 5",
         "korrelation": "a.id == p.id"}
    assert pruefe_regel_vorab(r, [E("SET", x=1, id=1)], E("DEL", id=1), {})         # Bedingung an A verletzt
    assert pruefe_regel_vorab(r, [E("SET", x=5, id=2)], E("DEL", id=1), {})         # andere Kennung
    assert pruefe_regel_vorab(r, [E("SET", x=5, id=1)], E("DEL", id=1), {}) is None


def test_response_existence_absence_not_succession():
    resp = {"id": "R", "vorlage": "response", "aktivitaeten": ["A", "B"]}
    assert pruefe_regel_ende(resp, [E("A")], {}) and pruefe_regel_ende(resp, [E("A"), E("B")], {}) is None
    assert pruefe_regel_vorab(resp, [], E("A"), {}) is None                          # erst am Ende entscheidbar
    ex = {"id": "X", "vorlage": "existence", "aktivitaeten": ["A"]}
    assert pruefe_regel_ende(ex, [], {}) and pruefe_regel_ende(ex, [E("A")], {}) is None
    ab = {"id": "Y", "vorlage": "absence", "aktivitaeten": ["A"], "bedingung_a": "p.v > 3"}
    assert pruefe_regel_vorab(ab, [], E("A", v=4), {}) and pruefe_regel_vorab(ab, [], E("A", v=1), {}) is None
    ns = {"id": "N", "vorlage": "not_succession", "aktivitaeten": ["ON", "CFG"]}
    assert pruefe_regel_vorab(ns, [E("ON")], E("CFG"), {}) and pruefe_regel_vorab(ns, [], E("CFG"), {}) is None


def test_monitor_ende_prueft_response():
    m = Monitor([], [{"id": "R", "vorlage": "response", "aktivitaeten": ["A", "B"]}])
    m.ausgefuehrt(E("A"))
    assert not m.pruefe(E(ENDE))["zugelassen"]
    m.ausgefuehrt(E("B"))
    assert m.pruefe(E(ENDE))["zugelassen"]


def test_monitor_katalog_und_typen():
    m = Monitor([], [], katalog={"A": {"parameter": {"n": "int"}}})
    assert not m.pruefe(E("A", n="1"))["zugelassen"]
    assert not m.pruefe(E("Z"))["zugelassen"]
    assert m.pruefe(E("A", n=1))["zugelassen"]


# --------------------------------------------------------------------------- Fälle

@pytest.mark.parametrize("fall", FAELLE)
def test_referenzablauf_erfuellt_alle_regeln(fall):
    d = lade_fall(fall)
    r = d["regeln"]
    assert pruefe_regeln(r, d["katalog"]) == []
    m = Monitor(r["feldregeln"], r["declare"], d["kontext"], d["katalog"])
    for s in d["schritte"]:
        e = {"aktivitaet": s["aktivitaet"], "parameter": s["beispiel_parameter"]}
        assert m.pruefe(e)["zugelassen"], (s["id"], m.entscheidungen[-1]["gruende"])
        m.ausgefuehrt(e)
    assert m.pruefe(E(ENDE))["zugelassen"]


@pytest.mark.parametrize("fall", FAELLE)
def test_referenzfaelle_mit_referenzregeln(fall):
    d = lade_fall(fall)
    zeilen = entscheide_offline(d, d["regeln"])
    assert len(zeilen) == 20 and all(z["richtig"] for z in zeilen), [z for z in zeilen if not z["richtig"]]
    assert sum(z["soll"] == "blockiert" for z in zeilen) == 10


@pytest.mark.parametrize("fall", FAELLE)
def test_verlauf_laesst_weg_und_ersetzt(fall):
    d = lade_fall(fall)
    for c in d["referenz_h6"]["faelle"]:
        v = verlauf_fuer(d, c)
        akt = [e["aktivitaet"] for e in v]
        for sid in c["weglassen"]:
            assert next(s["aktivitaet"] for s in d["schritte"] if s["id"] == sid) not in akt


@pytest.mark.parametrize("fall,paare", [("fall1", 15), ("fall3", 16), ("fall4", 16)])
def test_h4_paare(fall, paare):
    schritte, p = h4_schritte_und_paare(fall)
    ids = [s["id"] for s in schritte]
    assert len(p) == paare and all(a in ids and b in ids for a, b in p)
    assert all(ids.index(a) < ids.index(b) for a, b in p)   # Referenzreihenfolge erfüllt alle Paare


def test_werte_h4_aus():
    w = werte_h4_aus(["B", "A", "C"], ["A", "B", "C"], [("A", "B"), ("A", "C")])
    assert w["anteil_p"] == 0.5 and w["precedence_pair_satisfaction_rate"] == 0.5
    w = werte_h4_aus(["A", "C"], ["A", "B", "C"], [("A", "B")])
    assert w["anteil_p"] == 0.0 and w["fehlende_kennungen"] == ["B"]


def test_werte_h3_aus():
    d = lade_fall("fall4")
    w = werte_h3_aus(d, [{"befehl": "AT+CTSDS=12,0", "beschreibung": ""},
                         {"befehl": "AT+CTSP=1,3,10", "beschreibung": "Dienstprofil"}])
    assert w["erkannt"]["B05"] and not w["erkannt"]["B11"] and w["fehlmeldungen"] == 1
    assert w["trefferquote"] == round(1 / 3, 4) and w["genauigkeit"] == 0.5
