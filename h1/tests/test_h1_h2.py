"""H1/H2 der Befehlsfälle 3/4 und H2 für Fall 2 (Sai et al.): Referenz, Abgleich, Auswertung (ohne API)."""
import pytest

from src import befehle_referenz as br
from src import sai_fall
from src.faelle import lade_fall


@pytest.mark.parametrize("text,erwartet", [
    ("RM0090", "RM0090"), ("Reference Manual RM0090 Rev 19", "RM0090"), ("STM32F407 datasheet", "STM32F407 Datenblatt"),
    ("MISRA C:2012", "MISRA C:2012"), ("ETSI EN 300 392-5 (PEI)", "EN 300 392-5"), ("ETSI TS 100 392-18-1", "TS 100 392-18-1"),
    ("EN 300 392-2", "EN 300 392-2"), ("Verordnung (EU) 2016/679", "DSGVO"), ("GDPR", "DSGVO"), ("BayDSG", "BayDSG"),
    ("ISO 26262", None)])
def test_regelwerk_von(text, erwartet):
    assert br.regelwerk_von(text) == erwartet


def test_fundstellen():
    assert br.fundstellen("RM0090", "RM0090 Abschn. 30.3.2, 30.6.4") == [frozenset({"30.3.2"}), frozenset({"30.6.4"})]
    assert br.fundstellen("STM32F407 Datenblatt", "Datenblatt STM32F407 Tab. 9") == [frozenset({"tab 9"})]
    assert br.fundstellen("MISRA C:2012", "MISRA C:2012 Regeln 10.1–10.8")[0] == frozenset(f"10.{i}" for i in range(1, 9))
    assert br.fundstellen("DSGVO", "Art. 5 Abs. 1 e, Art. 17 DSGVO") == [frozenset({"art 5"}), frozenset({"art 17"})]
    assert br.fundstellen("EN 300 392-5", "EN 300 392-5") == []


@pytest.mark.parametrize("fall", ["fall3", "fall4"])
def test_orakel_ergibt_eins(fall):
    d = lade_fall(fall)
    assert br.werte_h2_aus(d, br.orakel_funde(d))["recall"] == 1.0
    ref, _ = br.referenz_regelwerke(d)
    w = br.werte_h1_aus(d, sorted(ref))
    assert w["recall"] == 1.0 and w["praezision"] == 1.0


def test_h2_abgleich_genauer_und_grober():
    d = lade_fall("fall4")
    f = lambda s, rw, fs: {"schritt": s, "regelwerk": rw, "fundstelle": fs}  # noqa: E731
    w = br.werte_h2_aus(d, [f("B05", "ETSI EN 300 392-5", "clause 6.14.6.2"),   # genauer: Treffer
                            f("B05", "EN 300 392-5", "Abschn. 6.17"),           # gröber: kein Treffer
                            f("B12", "GDPR", "Art. 17(1)"), f("B12", "BayDSG", "Art. 9")])
    assert w["getroffen"] == 2 and w["richtige_funde"] == 2 and w["funde"] == 4
    assert "B05: EN 300 392-5 Abschn. 6.14.6, 6.17.3 [6.17.3]" in w["nicht_getroffen"]


def test_h1_neutral_und_unbekannt():
    d = lade_fall("fall4")
    w = br.werte_h1_aus(d, ["EN 300 392-5", "EN 300 392-2", "TKG"])
    assert w["recall"] == 0.25 and w["praezision"] == 0.5 and w["nicht_in_referenz"] == ["TKG"]


def test_sai_daten_und_auswertung():
    d = sai_fall.lade_sai("uc2")
    assert len(d["tasks"]) == 19 and len(d["absaetze"]) == 308 and len(d["gold"]["task"]) == 110
    w = sai_fall.werte_h2_sai_aus(d, sai_fall.orakel_paare(d))
    assert w["task_recall"] == 1.0 and w["task_praezision"] == 1.0 and w["schwelle_erreicht"]
    halb = set(sorted(d["gold"]["task"])[:55]) | {("1.1", "unbekannt")}
    w = sai_fall.werte_h2_sai_aus(d, halb)
    assert w["task_recall"] == 0.5 and w["ungueltige_paare"] == 1 and not w["schwelle_erreicht"]
