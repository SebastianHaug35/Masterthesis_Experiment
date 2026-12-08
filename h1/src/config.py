"""Lädt config.yaml und den API-Key aus .env bzw. der Umgebung."""
import os
from dataclasses import dataclass
from pathlib import Path

import yaml
from dotenv import load_dotenv

BASIS = Path(__file__).resolve().parent.parent


@dataclass
class Config:
    version: str
    phase: str | None
    anbieter: str
    fall: str | None
    max_werkzeugaufrufe_h4: int
    auftrag: str
    suche: str
    max_werkzeugaufrufe_stufe1: int
    max_werkzeugaufrufe_stufe2: int
    budget_usd_auftrag: float | None
    budget_usd_lauf: float | None
    model: str
    reasoning_effort: str
    domains: list[str]
    laeufe: int
    max_parallel: int
    max_retries: int
    retry_wait_s: float
    timeout_s: float
    preise: dict
    input_dir: Path
    prompts_dir: Path
    runs_dir: Path
    results_dir: Path

    @property
    def api_key(self) -> str:
        if self.anbieter != "openai":
            raise SystemExit(f"Anbieter '{self.anbieter}' ist noch nicht umgesetzt (nur openai). "
                             "Phase B (Claude) braucht einen eigenen Client, siehe PHASEN.md.")
        key = os.environ.get("OPENAI_API_KEY", "").strip()
        if not key:
            raise SystemExit("OPENAI_API_KEY fehlt (in .env eintragen, siehe .env.example).")
        return key


def lade_config(pfad: Path | str | None = None) -> Config:
    """Ohne Pfad: config.yaml (alte Läufe v1–v3). Mit Pfad, z. B. phasen/phase_a.yaml: Konfiguration einer Phase.
    Relative Pfade gelten ab h1/."""
    load_dotenv(BASIS / ".env")
    pfad = Path(pfad) if pfad else BASIS / "config.yaml"
    if not pfad.is_absolute():
        pfad = BASIS / pfad
    roh = yaml.safe_load(pfad.read_text(encoding="utf-8"))
    pfade = roh.get("pfade", {})
    return Config(
        version=str(roh.get("version", "v1")),
        phase=roh.get("phase"),
        anbieter=str(roh.get("anbieter", "openai")),
        fall=roh.get("fall"),
        max_werkzeugaufrufe_h4=int(roh.get("max_werkzeugaufrufe_h4", 30)),
        auftrag=str(roh.get("auftrag", "")),
        suche=str(roh.get("suche", "openai")),
        max_werkzeugaufrufe_stufe1=int(roh.get("max_werkzeugaufrufe_stufe1", 30)),
        max_werkzeugaufrufe_stufe2=int(roh.get("max_werkzeugaufrufe_stufe2", 15)),
        budget_usd_auftrag=float(roh["budget_usd_auftrag"]) if roh.get("budget_usd_auftrag") is not None else None,
        budget_usd_lauf=float(roh["budget_usd_lauf"]) if roh.get("budget_usd_lauf") is not None else None,
        model=roh["model"],
        reasoning_effort=roh["reasoning_effort"],
        domains=list(roh["domains"]),
        laeufe=int(roh.get("laeufe", 5)),
        max_parallel=int(roh.get("max_parallel", 1)),
        max_retries=int(roh.get("max_retries", 3)),
        retry_wait_s=float(roh.get("retry_wait_s", 10)),
        timeout_s=float(roh.get("timeout_s", 900)),
        preise=roh.get("preise", {}),
        input_dir=BASIS / pfade.get("input", "input"),
        prompts_dir=BASIS / pfade.get("prompts", "prompts"),
        runs_dir=BASIS / pfade.get("runs", "runs"),
        results_dir=BASIS / pfade.get("results", "results"),
    )
