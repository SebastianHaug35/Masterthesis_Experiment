"""Claude (Anthropic Messages API) für die Phasen B und C: dieselben Werkzeuge, Schemas, Budgetprüfung und
Protokolle wie der OpenAI-Client (src/llm_client.py), nur der API-Aufruf und die Tokenzählung unterscheiden sich.

- Werkzeugschleife von Hand (wie bei OpenAI): Werkzeuge aus src/werkzeuge.py, Limit je Aufruf, danach Endantwort ohne
  Werkzeuge (tool_choice "none").
- Strukturierte Ausgabe über messages.parse(output_format=<Pydantic-Schema>).
- Denken: adaptiv (bei Opus 5.5 immer an), Tiefe über output_config.effort = reasoning_effort aus der Phasen-Konfiguration.
- Prompt-Caching automatisch (cache_control auf oberster Ebene); Kosten mit Cache-Lese- und Schreibpreisen.
- Keine Rückfallmodelle (fallbacks): ein stiller Modellwechsel würde den Versuch verfälschen. Eine Ablehnung
  (stop_reason "refusal") wird protokolliert und zählt als gescheiterter Versuch.
"""
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import anthropic
from pydantic import BaseModel

from . import kosten
from .config import Config
from .llm_client import GESCHAETZTE_OUTPUT_TOKENS, LIMIT_NACHRICHT, LLMClient  # noqa: F401
from .prompts import schreibe_prompt
from .werkzeuge import Werkzeuge, tool_definitionen

MAX_TOKENS = 16000   # ohne Streaming: höher verlangt das SDK Streaming (Laufzeit > 10 min)


def _ist_guthaben(e: Exception) -> bool:
    text = str(e).lower()
    return "credit balance" in text or "insufficient_quota" in text or "credit_balance_exhausted" in text


def anthropic_werkzeuge(definitionen: list[dict] | None = None) -> list[dict]:
    """Werkzeuge im Format der Messages API (aus den Definitionen für OpenAI übernommen)."""
    return [{"name": t["name"], "description": t["description"], "input_schema": t["parameters"], "strict": True}
            for t in (definitionen if definitionen is not None else tool_definitionen())]


def inhalt_bloecke(prompt: str | list[str]) -> str | list[dict]:
    """Liste -> Textblöcke; der erste (gemeinsamer Vorspann, z. B. Sai-Prozessbeschreibung oder Korpus) bekommt einen
    eigenen Cache-Haltepunkt, damit spätere Aufrufe mit anderem Rest den Vorspann aus dem Cache lesen."""
    if isinstance(prompt, str):
        return prompt
    bloecke = [{"type": "text", "text": t} for t in prompt]
    bloecke[0]["cache_control"] = {"type": "ephemeral"}
    return bloecke


def _block(b) -> dict:
    """Antwortblock unverändert zurückgeben (Denkblöcke samt Signatur), ohne das lokale Feld parsed_output."""
    d = b.model_dump(mode="json", exclude_none=True)
    d.pop("parsed_output", None)
    return d


class AnthropicClient(LLMClient):
    def __init__(self, cfg: Config, raw_dir: Path, run_id: str = "", werkzeuge=None):  # noqa: D401 - eigener Aufbau
        self.cfg = cfg
        self.raw_dir = raw_dir
        self.run_id = run_id
        self.client = anthropic.Anthropic(api_key=cfg.api_key, timeout=cfg.timeout_s, max_retries=0)
        self.werkzeuge = werkzeuge if werkzeuge is not None else Werkzeuge()
        self._lock = threading.Lock()
        self.tokens_input = self.tokens_cached = self.tokens_cache_write = self.tokens_output = 0
        self.web_search_calls = self.werkzeugaufrufe = self.werkzeugaufrufe_nicht_gefunden = 0
        self.limit_erreicht: list[str] = []
        self.fehler: list[str] = []
        self.abbruch: Exception | None = None
        if cfg.suche != "eigen":
            raise SystemExit("Mit anbieter: anthropic ist nur suche: eigen umgesetzt.")

    def frage(self, name: str, prompt: str | list[str], schema: type[BaseModel], max_werkzeuge: int | None = None) -> BaseModel:
        """prompt als Liste: gleicher Vorspann (erstes Element) für viele Aufrufe, eigener Cache-Haltepunkt dahinter."""
        schreibe_prompt(self.raw_dir, name, prompt)
        for versuch in range(1, self.cfg.max_retries + 1):
            ergebnis = self._schleife(name, prompt, schema, max_werkzeuge or 15, versuch)
            if ergebnis is not None:
                return ergebnis
        raise RuntimeError(f"{name}: nach {self.cfg.max_retries} Versuchen keine parsebare Ausgabe")

    def _schleife(self, name, prompt, schema, limit, versuch):
        tools = anthropic_werkzeuge(self.werkzeuge.definitionen() if hasattr(self.werkzeuge, "definitionen") else None)
        messages: list[dict] = [{"role": "user", "content": inhalt_bloecke(prompt)}]
        aufrufe, limit_gesendet, runde = 0, False, 0
        protokoll = self.raw_dir / f"werkzeuge_{name}.jsonl"
        while True:
            runde += 1
            if runde > 2 * limit + 5:
                self._notiere(f"{name}: zu viele Runden ohne Endantwort")
                return None
            schaetzung = sum(len(json.dumps(m["content"], ensure_ascii=False, default=str)) for m in messages) / 3
            werkzeug_args = ({"tools": tools, "tool_choice": {"type": "none"} if limit_gesendet else {"type": "auto"}}
                             if tools else {})   # ohne Werkzeuge (H4 Ordnen): Parameter weglassen
            resp = self._api(f"{name}_r{runde:02d}", schaetzung_input=schaetzung, model=self.cfg.model,
                             max_tokens=MAX_TOKENS, messages=messages, **werkzeug_args,
                             output_config={"effort": self.cfg.reasoning_effort}, output_format=schema,
                             extra_body={"cache_control": {"type": "ephemeral"}})  # parse() kennt den Parameter nicht
            self._speichere(f"{name}_v{versuch}_r{runde:02d}", resp)
            if resp.stop_reason == "refusal":
                self._notiere(f"{name}: Versuch {versuch} abgelehnt (refusal, {getattr(resp, 'stop_details', None)})")
                return None
            calls = [b for b in resp.content if b.type == "tool_use"]
            if not calls:
                if resp.stop_reason == "max_tokens":
                    self._notiere(f"{name}: Versuch {versuch} bei max_tokens abgeschnitten")
                    return None
                if resp.parsed_output is None:
                    self._notiere(f"{name}: Versuch {versuch} ohne parsebare Ausgabe (stop_reason={resp.stop_reason})")
                return resp.parsed_output
            erlaubt = calls[:max(0, limit - aufrufe)]
            aufrufe += len(erlaubt)
            if getattr(self.werkzeuge, "sequentiell", False):   # H6: Monitor mit Verlauf, der Reihe nach
                ergebnisse = [self.werkzeuge.ausfuehren(c.name, dict(c.input or {})) for c in erlaubt]
            else:
                with ThreadPoolExecutor(max_workers=4) as pool:
                    ergebnisse = list(pool.map(lambda c: self.werkzeuge.ausfuehren(c.name, dict(c.input or {})), erlaubt))
            ausgaben = []
            for c, (text, eintrag) in zip(erlaubt, ergebnisse):
                with self._lock:
                    self.werkzeugaufrufe += 1
                    self.werkzeugaufrufe_nicht_gefunden += 0 if eintrag["gefunden"] else 1
                eintrag = {"zeit": datetime.now().astimezone().isoformat(timespec="seconds"),
                           "versuch": versuch, "runde": runde, **eintrag}
                with protokoll.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(eintrag, ensure_ascii=False) + "\n")
                ausgaben.append({"type": "tool_result", "tool_use_id": c.id, "content": text})
            for c in calls[len(erlaubt):]:
                ausgaben.append({"type": "tool_result", "tool_use_id": c.id, "is_error": True,
                                 "content": json.dumps({"fehler": "Werkzeuglimit erreicht"}, ensure_ascii=False)})
            if aufrufe >= limit and not limit_gesendet:
                limit_gesendet = True
                ausgaben.append({"type": "text", "text": LIMIT_NACHRICHT})
                with self._lock:
                    self.limit_erreicht.append(name)
                self._notiere(f"{name}: Werkzeuglimit {limit} erreicht, Endantwort ohne Werkzeuge angefordert")
            # Antwort unverändert anhängen (inkl. Denkblöcke), alle Ergebnisse in einer Nachricht zurück
            messages.append({"role": "assistant", "content": [_block(b) for b in resp.content]})
            messages.append({"role": "user", "content": ausgaben})

    def _api(self, name: str, schaetzung_input: float, **kwargs):
        letzter = None
        for versuch in range(1, self.cfg.max_retries + 1):
            if self.abbruch:
                raise self.abbruch
            self._pruefe_budget(schaetzung_input)
            try:
                resp = self.client.messages.parse(**kwargs)
            except (anthropic.APIConnectionError, anthropic.RateLimitError, anthropic.InternalServerError) as e:
                letzter = e
                self._notiere(f"{name}: Versuch {versuch} fehlgeschlagen ({type(e).__name__}: {e})")
                time.sleep(self.cfg.retry_wait_s * versuch)
                continue
            except anthropic.APIStatusError as e:
                if _ist_guthaben(e) or e.status_code == 402:
                    self.abbruch = kosten.QuotaErschoepft(f"{name}: {e}")
                    self._notiere(f"{name}: Guthaben erschöpft, Abbruch ohne Retry ({e})")
                    raise self.abbruch
                if e.status_code == 529:   # überlastet: wie Serverfehler behandeln
                    letzter = e
                    self._notiere(f"{name}: Versuch {versuch} überlastet (529)")
                    time.sleep(self.cfg.retry_wait_s * versuch)
                    continue
                raise
            self._zaehle(name, resp)
            return resp
        raise RuntimeError(f"{name}: API nach {self.cfg.max_retries} Versuchen nicht erreichbar: {letzter}")

    def _zaehle(self, name: str, resp) -> None:
        u = resp.usage
        cached = u.cache_read_input_tokens or 0
        cw = u.cache_creation_input_tokens or 0
        t_in = (u.input_tokens or 0) + cached + cw        # wie bei OpenAI: Eingabe gesamt, davon Cache
        t_out = u.output_tokens or 0
        with self._lock:
            self.tokens_input += t_in
            self.tokens_output += t_out
            self.tokens_cached += cached
            self.tokens_cache_write += cw
        kosten.protokolliere({"auftrag": self.cfg.auftrag, "run_id": self.run_id, "aufruf": name,
                              "modell": resp.model, "tokens_input": t_in, "tokens_cached": cached,
                              "tokens_output": t_out, "websuchen": 0,
                              "kosten_usd_geschaetzt": round(self._kosten(t_in, cached, cw, t_out, 0), 6),
                              "kosten_usd_tatsaechlich": ""})
