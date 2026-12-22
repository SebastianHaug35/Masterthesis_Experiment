"""Lädt und füllt die Prompt-Vorlagen aus prompts/."""
import hashlib
import json
from pathlib import Path


def lade_vorlage(prompts_dir: Path, name: str) -> str:
    return (prompts_dir / f"{name}.md").read_text(encoding="utf-8")


def hash_vorlage(vorlage: str) -> str:
    return hashlib.sha256(vorlage.encode("utf-8")).hexdigest()


def schreibe_prompt(raw_dir: Path, name: str, prompt: str | list[str]) -> str:
    """Legt raw/prompt_<name>.md ab und gibt den ganzen Prompttext zurück. Bei einer Liste (gemeinsamer Vorspann für
    viele Aufrufe, z. B. Sai-Prozessbeschreibung) steht der Vorspann einmal in raw/vorspann_<hash>.md und die
    Promptdatei verweist darauf; so wiederholt sich der Vorspann nicht hundertfach im Repository."""
    if isinstance(prompt, str):
        (raw_dir / f"prompt_{name}.md").write_text(prompt, encoding="utf-8")
        return prompt
    vorspann, rest = prompt[0], "\n\n".join(prompt[1:])
    datei = raw_dir / f"vorspann_{hash_vorlage(vorspann)[:12]}.md"
    if not datei.exists():
        datei.write_text(vorspann, encoding="utf-8")
    (raw_dir / f"prompt_{name}.md").write_text(f"[Vorspann: {datei.name}]\n\n{rest}", encoding="utf-8")
    return "\n\n".join(prompt)


def _mit_beschreibung(text: str, element: dict) -> str:
    return f"{text}. {element['beschreibung']}" if element.get("beschreibung") else text


def formatiere_prozess(prozess: dict) -> str:
    """Beschreibungen (Fall 1 ab Phase A) werden angehängt; ohne Feld "beschreibung" bleibt die Ausgabe wie in v1–v3."""
    zeilen = [_mit_beschreibung(f"Prozess: {prozess['prozess']}", prozess)]
    for tp in prozess["teilprozesse"]:
        zeilen.append(_mit_beschreibung(f"- {tp['id']}: {tp['name']}", tp))
        zeilen += [_mit_beschreibung(f"  - {t['id']}: {t['name']}", t) for t in tp["tasks"]]
    return "\n".join(zeilen)


def fuelle_stufe1(vorlage: str, firmenprofil: dict, prozess: dict, domains: list[str]) -> str:
    return vorlage.format(
        domains=", ".join(domains),
        firmenprofil=json.dumps(firmenprofil, ensure_ascii=False, indent=2),
        prozess=formatiere_prozess(prozess),
    )


def fuelle_h4(vorlage: str, firmenprofil: dict, aufgabe: str, domains: list[str]) -> str:
    return vorlage.format(
        domains=", ".join(domains),
        firmenprofil=json.dumps(firmenprofil, ensure_ascii=False, indent=2),
        aufgabe=aufgabe.strip(),
    )


def fuelle_stufe2(vorlage: str, firmenprofil: dict, prozess: dict, tp: dict, task: dict,
                  rechtsrahmen: list[dict], domains: list[str]) -> str:
    return vorlage.format(
        domains=", ".join(domains),
        firmenprofil=json.dumps(firmenprofil, ensure_ascii=False, indent=2),
        prozess=formatiere_prozess(prozess),
        task_id=task["id"], task_name=task["name"],
        tp_id=tp["id"], tp_name=tp["name"],
        rechtsrahmen=json.dumps(rechtsrahmen, ensure_ascii=False, indent=2),
    )
