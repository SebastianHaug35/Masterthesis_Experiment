"""CLI: führt Läufe von Konfiguration A, B oder H4 (Prozessentwurf) aus.

    python -m src.run --konfig A --laeufe 1                                  # alte Läufe (config.yaml)
    python -m src.run --config phasen/phase_a.yaml --konfig A                # Phase A
    python -m src.run --config phasen/phase_a.yaml --konfig H4 --trocken     # ohne API, mit Orakel-Antworten
"""
import argparse
import json
import re
import shutil
from datetime import datetime
from pathlib import Path

import pandas as pd

from . import kosten
from .config import Config, lade_config
from .llm_client import LLMClient
from .models import Meta
from .prompts import fuelle_h4, hash_vorlage, lade_vorlage
from .stufe1 import bestimme_rechtsrahmen
from .stufe2 import alle_tasks, lueckenkandidaten, ordne_zu
from .models import Prozessentwurf


def _jetzt() -> datetime:
    return datetime.now().astimezone()


def _schreibe_json(pfad: Path, daten) -> None:
    pfad.write_text(json.dumps(daten, ensure_ascii=False, indent=2), encoding="utf-8")


def naechste_lauf_nr(runs_dir: Path, konfig: str) -> int:
    nummern = [int(m.group(1)) for p in runs_dir.glob(f"*_{konfig}_*")
               if (m := re.search(rf"_{konfig}_(\d+)$", p.name))]
    return max(nummern, default=0) + 1


def rechtsrahmen_aus_soll(input_dir: Path) -> list[dict]:
    """Konfiguration B: nur die Namen der Regelwerke aus der Soll-Liste (ohne Fundstellen, ohne Lücken-Markierung).
    Regelwerke, die nur in Neutral-Zeilen stehen, gehören nicht dazu."""
    soll = pd.read_csv(input_dir / "soll_liste.csv", sep=";", dtype=str, keep_default_na=False)
    bewertet = soll[soll["typ"].isin(["zuordnung", "luecke"])]
    return [{"regelwerk": r} for r in dict.fromkeys(bewertet["regelwerk"])]


def ein_lauf(cfg: Config, konfig: str, lauf_nr: int, trocken: bool = False) -> Path:
    start = _jetzt()
    run_id = f"{start:%Y%m%d-%H%M%S}_{konfig}_{lauf_nr}"
    run_dir = cfg.runs_dir / run_id
    raw_dir = run_dir / "raw"
    raw_dir.mkdir(parents=True)
    print(f"== Lauf {run_id}{' (trocken, ohne API)' if trocken else ''} ==", flush=True)

    firmenprofil = json.loads((cfg.input_dir / "firmenprofil.json").read_text(encoding="utf-8"))
    prozess = json.loads((cfg.input_dir / "prozess.json").read_text(encoding="utf-8"))
    vorlage1 = lade_vorlage(cfg.prompts_dir, "stufe1")
    vorlage2 = lade_vorlage(cfg.prompts_dir, "stufe2")
    vorlage_h4 = lade_vorlage(cfg.prompts_dir, "entwurf_h4") if konfig == "H4" else None

    meta = Meta(run_id=run_id, version=cfg.version, suche=cfg.suche, konfig=konfig, lauf_nr=lauf_nr, modell=cfg.model,
                reasoning_effort=cfg.reasoning_effort, domains=cfg.domains, start=start.isoformat(),
                prompt_hash_stufe1=hash_vorlage(vorlage1) if konfig == "A" else None,
                prompt_hash_stufe2=hash_vorlage(vorlage2) if konfig in ("A", "B") else None,
                prompt_hash_h4=hash_vorlage(vorlage_h4) if vorlage_h4 else None,
                phase=cfg.phase, fall=cfg.fall, anbieter=cfg.anbieter, trocken=trocken)
    _schreibe_json(run_dir / "meta.json", meta.model_dump())

    if trocken:
        from .trocken import TrockenClient
        client = TrockenClient(cfg, raw_dir, run_id)
    elif cfg.anbieter == "anthropic":
        from .llm_client_anthropic import AnthropicClient
        client = AnthropicClient(cfg, raw_dir, run_id)
    else:
        client = LLMClient(cfg, raw_dir, run_id)
    protokoll = {"fehler": [], "stufe2_fehlgeschlagen": [], "abgebrochen": False}
    try:
        if konfig == "H4":
            print("Prozessentwurf (H4) ...", flush=True)
            aufgabe = (cfg.input_dir / "aufgabe_h4.txt").read_text(encoding="utf-8")
            prompt = fuelle_h4(vorlage_h4, firmenprofil, aufgabe, cfg.domains)
            entwurf: Prozessentwurf = client.frage("h4_entwurf", prompt, Prozessentwurf,
                                                   max_werkzeuge=cfg.max_werkzeugaufrufe_h4)
            _schreibe_json(run_dir / "entwurf.json", entwurf.model_dump())
            (run_dir / "entwurf.md").write_text(entwurf_md(entwurf), encoding="utf-8")
            schreibe_h4_vorlage(cfg.input_dir, run_dir, entwurf, automatisch=trocken)
        else:
            if konfig == "A":
                print("Stufe 1 ...", flush=True)
                rechtsrahmen = bestimme_rechtsrahmen(client, vorlage1, firmenprofil, prozess)
                _schreibe_json(run_dir / "stufe1.json", {"rechtsrahmen": rechtsrahmen})
            else:
                rechtsrahmen = rechtsrahmen_aus_soll(cfg.input_dir)
                _schreibe_json(run_dir / "rechtsrahmen_vorgabe.json", {"rechtsrahmen": rechtsrahmen})

            print(f"Stufe 2 ({len(alle_tasks(prozess))} Tasks) ...", flush=True)
            funde, fehlgeschlagen = ordne_zu(client, vorlage2, firmenprofil, prozess, rechtsrahmen, run_id)
            protokoll["stufe2_fehlgeschlagen"] = fehlgeschlagen
            with (run_dir / "funde.jsonl").open("w", encoding="utf-8") as f:
                for fund in funde:
                    f.write(json.dumps(fund.model_dump(), ensure_ascii=False) + "\n")
            _schreibe_json(run_dir / "lueckenkandidaten.json", lueckenkandidaten(rechtsrahmen, funde))
    except Exception as e:
        protokoll["abgebrochen"] = True
        protokoll["abbruchgrund"] = f"{type(e).__name__}: {e}"
        client._notiere(f"Lauf abgebrochen: {type(e).__name__}: {e}")
    finally:
        meta.ende = _jetzt().isoformat()
        meta.tokens_input = client.tokens_input
        meta.tokens_output = client.tokens_output
        meta.kosten_usd_geschaetzt = client.kosten_usd()
        meta.werkzeugaufrufe = client.werkzeugaufrufe
        meta.werkzeugaufrufe_nicht_gefunden = client.werkzeugaufrufe_nicht_gefunden
        _schreibe_json(run_dir / "meta.json", meta.model_dump())
        protokoll.update(fehler=client.fehler, web_search_aufrufe=client.web_search_calls,
                         werkzeugaufrufe=client.werkzeugaufrufe,
                         werkzeugaufrufe_nicht_gefunden=client.werkzeugaufrufe_nicht_gefunden,
                         werkzeuglimit_erreicht=client.limit_erreicht,
                         tokens_cached=client.tokens_cached, tokens_cache_write=client.tokens_cache_write)
        tatsaechlich = None if trocken else kosten.tatsaechliche_kosten(start, cfg.auftrag, run_id)
        if tatsaechlich is not None:
            protokoll["kosten_usd_costs_api_tag"] = tatsaechlich
        _schreibe_json(run_dir / "protokoll.json", protokoll)
    print(f"Fertig: {run_dir} (Tokens in/out {meta.tokens_input}/{meta.tokens_output}, "
          f"ca. {meta.kosten_usd_geschaetzt} USD, Werkzeugaufrufe {meta.werkzeugaufrufe})", flush=True)
    if client.abbruch is not None:
        # Guthaben/Budget: Lauf ist unvollständig und wird nicht ausgewertet
        ziel = cfg.runs_dir.parent / "runs_ungueltig" / run_id
        ziel.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(run_dir), str(ziel))
        raise SystemExit(f"ABBRUCH ({type(client.abbruch).__name__}): {client.abbruch} – Lauf nach {ziel} verschoben")
    if protokoll["abgebrochen"]:
        raise SystemExit(1)
    return run_dir


# --------------------------------------------------------------------------- H4

def entwurf_md(entwurf: Prozessentwurf) -> str:
    zeilen = [f"# {entwurf.prozess}", "", entwurf.beschreibung, ""]
    for tp in entwurf.teilprozesse:
        zeilen.append(f"## {tp.id} {tp.name}")
        for t in tp.tasks:
            vor = f" _({'; '.join(t.vorschriften)})_" if t.vorschriften else ""
            zeilen.append(f"- **{t.id} {t.name}:** {t.beschreibung}{vor}")
        zeilen.append("")
    return "\n".join(zeilen)


H4_SPALTEN = ["paar_id", "a_nr", "a_schritt", "b_nr", "b_schritt", "entwurf_a", "entwurf_b", "notiz"]


def schreibe_h4_vorlage(input_dir: Path, run_dir: Path, entwurf: Prozessentwurf, automatisch: bool) -> None:
    """h4_zuordnung.csv: je Reihenfolge-Paar die Tasks des Entwurfs, die Schritt A bzw. B entsprechen.
    Wird von Hand ausgefüllt (Thesis 4.x H4: der Verfasser ordnet die Schritte zu); leer = Schritt fehlt im Entwurf.
    Mehrere Tasks mit "|" trennen. Im Trockenlauf werden gleichnamige Schritte automatisch zugeordnet."""
    paare = pd.read_csv(input_dir / "reihenfolge_paare.csv", sep=";", dtype=str, keep_default_na=False)
    nach_name = {t.name: t.id for tp in entwurf.teilprozesse for t in tp.tasks}
    zeilen = []
    for _, p in paare.iterrows():
        zeilen.append({"paar_id": p["paar_id"], "a_nr": p["a_nr"], "a_schritt": p["a_schritt"], "b_nr": p["b_nr"],
                       "b_schritt": p["b_schritt"],
                       "entwurf_a": nach_name.get(p["a_schritt"], "") if automatisch else "",
                       "entwurf_b": nach_name.get(p["b_schritt"], "") if automatisch else "",
                       "notiz": ""})
    pd.DataFrame(zeilen, columns=H4_SPALTEN).to_csv(run_dir / "h4_zuordnung.csv", sep=";", index=False)


def kosten_version(cfg: Config) -> list[float]:
    """Geschätzte Kosten aller Läufe der aktuellen Version (gültige und ungültige)."""
    werte = []
    for d in [cfg.runs_dir, cfg.runs_dir.parent / "runs_ungueltig"]:
        for m in d.glob("*/meta.json"):
            meta = json.loads(m.read_text(encoding="utf-8"))
            if meta.get("version") == cfg.version:
                werte.append(float(meta.get("kosten_usd_geschaetzt") or 0))
    return werte


def pruefe_auftragsbudget(cfg: Config) -> None:
    """Startet keinen Lauf, der budget_usd_auftrag überschreiten würde. Schätzung für den neuen Lauf:
    teuerster bisheriger Lauf dieser Version, ohne bisherige Läufe budget_usd_lauf."""
    if cfg.budget_usd_auftrag is None:
        return
    bisher = kosten_version(cfg)
    schaetzung = max(bisher, default=cfg.budget_usd_lauf or 0.0)
    if sum(bisher) + schaetzung > cfg.budget_usd_auftrag:
        raise SystemExit(f"ABBRUCH (Auftragsbudget): bisher {sum(bisher):.4f} USD + geschätzt {schaetzung:.4f} USD "
                         f"> {cfg.budget_usd_auftrag} USD – Lauf nicht gestartet")


def main() -> None:
    parser = argparse.ArgumentParser(description="Agent-Läufe: Rechtsrahmen, Zuordnung je Task, Prozessentwurf")
    parser.add_argument("--config", default=None, help="z. B. phasen/phase_a.yaml (Standard: config.yaml)")
    parser.add_argument("--konfig", choices=["A", "B", "H4"], required=True)
    parser.add_argument("--laeufe", type=int, default=None)
    parser.add_argument("--trocken", action="store_true",
                        help="ohne API: Orakel-Antworten aus der Referenz, Ablage unter runs/<phase>_trocken/")
    args = parser.parse_args()
    cfg = lade_config(args.config)
    if args.trocken:
        cfg.runs_dir = cfg.runs_dir.parent / f"{cfg.runs_dir.name}_trocken"
    else:
        _ = cfg.api_key  # früh abbrechen, wenn der Key fehlt
    if args.konfig == "H4" and not (cfg.input_dir / "reihenfolge_paare.csv").exists():
        raise SystemExit(f"H4 braucht {cfg.input_dir}/reihenfolge_paare.csv (nur Fall 1, ab Phase A)")
    cfg.runs_dir.mkdir(parents=True, exist_ok=True)
    for _i in range(args.laeufe or cfg.laeufe):
        if not args.trocken:
            pruefe_auftragsbudget(cfg)
        ein_lauf(cfg, args.konfig, naechste_lauf_nr(cfg.runs_dir, args.konfig), trocken=args.trocken)


if __name__ == "__main__":
    main()
