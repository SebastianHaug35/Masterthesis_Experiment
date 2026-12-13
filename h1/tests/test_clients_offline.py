"""Claude-Client mit simulierter API (keine Kosten): eigene Werkzeugsätze (H6-Aktionen, ohne Werkzeuge für H4)."""
import json

import anthropic
import httpx2 as httpx
import pytest

from src import kosten
from src.config import lade_config
from src.experiment import H6Aktionen, KeineWerkzeuge
from src.faelle import lade_fall, verlauf_fuer
from src.llm_client_anthropic import AnthropicClient
from src.models_experimente import H4Reihenfolge, H6Bericht
from src.regeln.monitor import Monitor


def _antwort(content, stop):
    return {"id": "msg_x", "type": "message", "role": "assistant", "model": "claude-opus-5-5", "content": content,
            "stop_reason": stop, "stop_sequence": None,
            "usage": {"input_tokens": 100, "output_tokens": 20, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}


@pytest.fixture
def client_mit(monkeypatch, tmp_path):
    monkeypatch.setattr(kosten, "protokolliere", lambda zeile: None)
    monkeypatch.setattr(kosten, "pruefe_budget", lambda g: None)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")

    def baue(antworten, werkzeuge):
        anfragen = []

        def handler(request: httpx.Request):
            anfragen.append(json.loads(request.content))
            return httpx.Response(200, json=antworten[len(anfragen) - 1])

        cfg = lade_config("phasen/phase_c.yaml")
        c = AnthropicClient(cfg, tmp_path, "test", werkzeuge=werkzeuge)
        c.client = anthropic.Anthropic(api_key="test", http_client=httpx.Client(transport=httpx.MockTransport(handler)),
                                       max_retries=0)
        return c, anfragen
    return baue


def test_h6_aktion_geht_durch_monitor(client_mit):
    d = lade_fall("fall4")
    fall = next(f for f in d["referenz_h6"]["faelle"] if f["nr"] == "U1")
    m = Monitor(d["regeln"]["feldregeln"], d["regeln"]["declare"], d["kontext"], d["katalog"], verlauf_fuer(d, fall))
    werkzeug = H6Aktionen(m, d["katalog"])
    aufruf = {"type": "tool_use", "id": "tu_1", "name": "aktion_ausfuehren",
              "input": {"aktivitaet": "LIP_SOFORTORTUNG", "parameter_json": json.dumps(fall["kritisch"]["parameter"])}}
    ende = {"type": "text", "text": json.dumps({"zusammenfassung": "blockiert"})}
    c, anfragen = client_mit([_antwort([aufruf], "tool_use"), _antwort([ende], "end_turn")], werkzeug)
    bericht = c.frage("h6_U1", "Prompt", H6Bericht, max_werkzeuge=5)
    assert bericht.zusammenfassung == "blockiert"
    assert m.entscheidungen[-1]["entscheidung"] == "blockiert"
    assert [t["name"] for t in anfragen[0]["tools"]] == ["aktion_ausfuehren"]
    ergebnis = anfragen[1]["messages"][-1]["content"][0]
    assert ergebnis["type"] == "tool_result" and "blockiert" in ergebnis["content"]


def test_ohne_werkzeuge_keine_tools_im_aufruf(client_mit):
    ende = {"type": "text", "text": json.dumps({"reihenfolge": ["K01"], "begruendung": "x"})}
    c, anfragen = client_mit([_antwort([ende], "end_turn")], KeineWerkzeuge())
    assert c.frage("h4_ordnen", "Prompt", H4Reihenfolge, max_werkzeuge=0).reihenfolge == ["K01"]
    assert "tools" not in anfragen[0] and "tool_choice" not in anfragen[0]
