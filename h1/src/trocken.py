"""Trockenlauf ohne API: ein Orakel-Client, der die Referenz von Fall 1 als Antwort zurückgibt.

Zweck: Eingaben, Prompts, Ablage und Auswertung vollständig prüfen, bevor Geld ausgegeben wird. Ein Orakel-Lauf muss in
der Auswertung Trefferquoten von 1,0 erreichen (H1, H2, H3, H4); jede Abweichung zeigt einen Fehler in Eingabe oder
Auswertung. Die Prompts werden wie im echten Lauf unter raw/prompt_*.md gespeichert.
"""
from __future__ import annotations

import json
import threading
from pathlib import Path

import pandas as pd
from pydantic import BaseModel

from .config import Config
from .models import Prozessentwurf, Rechtsrahmen, Stufe2Antwort


class TrockenClient:
    def __init__(self, cfg: Config, raw_dir: Path, run_id: str = ""):
        self.cfg, self.raw_dir, self.run_id = cfg, raw_dir, run_id
        self.soll = pd.read_csv(cfg.input_dir / "soll_liste.csv", sep=";", dtype=str, keep_default_na=False)
        self.prozess = json.loads((cfg.input_dir / "prozess.json").read_text(encoding="utf-8"))
        self._lock = threading.Lock()
        self.tokens_input = self.tokens_cached = self.tokens_cache_write = self.tokens_output = 0
        self.web_search_calls = self.werkzeugaufrufe = self.werkzeugaufrufe_nicht_gefunden = 0
        self.limit_erreicht: list[str] = []
        self.fehler: list[str] = []
        self.abbruch = None

    def kosten_usd(self) -> float:
        return 0.0

    def _notiere(self, text: str) -> None:
        with self._lock:
            self.fehler.append(text)
        print(text, flush=True)

    def frage(self, name: str, prompt: str, schema: type[BaseModel], max_werkzeuge: int | None = None) -> BaseModel:
        (self.raw_dir / f"prompt_{name}.md").write_text(prompt, encoding="utf-8")
        with self._lock:
            self.tokens_input += len(prompt) // 3   # grobe Schätzung, nur zur Orientierung
        if schema is Rechtsrahmen:
            return self._rechtsrahmen()
        if schema is Stufe2Antwort:
            return self._stufe2(name.removeprefix("stufe2_"))
        if schema is Prozessentwurf:
            return self._entwurf()
        raise ValueError(f"Trockenlauf kennt Schema {schema.__name__} nicht")

    def _bewertet(self) -> pd.DataFrame:
        return self.soll[self.soll["typ"].isin(["zuordnung", "luecke"])]

    def _rechtsrahmen(self) -> Rechtsrahmen:
        eintraege = [{"regelwerk": rw, "vollstaendiger_titel": rw, "ebene": "Bund", "begruendung": "Orakel",
                      "betroffene_teilprozesse": [], "quelle_url": "", "fassung_datum": "", "sicherheit": "sicher"}
                     for rw in dict.fromkeys(self._bewertet()["regelwerk"])]
        return Rechtsrahmen(rechtsrahmen=eintraege)

    def _stufe2(self, task_id: str) -> Stufe2Antwort:
        erster = self.prozess["teilprozesse"][0]["tasks"][0]["id"]
        funde = []
        for _, z in self.soll.iterrows():
            tasks = z["task_id"].split("|")
            if z["typ"] == "zuordnung" and (task_id in tasks or (z["task_id"] == "GESAMT" and task_id == erster)):
                typ, schritt = "zuordnung", None
            elif z["typ"] == "luecke" and task_id == erster:
                typ, schritt = "moegliche_luecke", z["inhalt"]
            else:
                continue
            funde.append({"regelwerk": z["regelwerk"], "fundstelle": z["fundstelle"], "typ": typ,
                          "fehlender_schritt": schritt, "hinweis": None, "begruendung": "Orakel", "quelle_url": "",
                          "fassung_datum": "", "sicherheit": "sicher"})
        return Stufe2Antwort(funde=funde)

    def _entwurf(self) -> Prozessentwurf:
        """Alle Schritte der Reihenfolge-Paare (auch fehlende) in der Reihenfolge der Ablauftabelle."""
        paare = pd.read_csv(self.cfg.input_dir / "reihenfolge_paare.csv", sep=";", dtype=str, keep_default_na=False)
        schritte = {int(p[f"{s}_nr"]): p[f"{s}_schritt"] for _, p in paare.iterrows() for s in ("a", "b")}
        tasks = [{"id": f"T1.{i + 1}", "name": name, "beschreibung": "Orakel", "vorschriften": []}
                 for i, (_, name) in enumerate(sorted(schritte.items()))]
        return Prozessentwurf(prozess="Orakel", beschreibung="Referenzablauf",
                              teilprozesse=[{"id": "TP1", "name": "Ablauf", "tasks": tasks}])
