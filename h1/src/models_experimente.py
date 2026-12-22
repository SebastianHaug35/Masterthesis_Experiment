"""Pydantic-Schemas der Experimente H3 (Befehlsfälle), H4 (Ordnen) und H6 (Regeln, Ausführung)."""
from typing import Literal

from pydantic import BaseModel, Field

Sicherheit = Literal["sicher", "unsicher"]


class FehlenderBefehl(BaseModel):
    nach_schritt: str = Field(description='Kennung des Schritts, nach dem der Befehl fehlt, oder "ANFANG"')
    befehl: str = Field(description="der fehlende Befehl bzw. Registerzugriff, so konkret wie möglich")
    beschreibung: str = Field(description="ein Satz: was der Befehl bewirkt")
    vorgabe: str = Field(description='Dokument bzw. Regelwerk und Abschnitt, z. B. "RM0090 Abschn. 7.3.10"')
    begruendung: str
    sicherheit: Sicherheit


class H3BefehleAntwort(BaseModel):
    fehlende_befehle: list[FehlenderBefehl]


class H4Reihenfolge(BaseModel):
    reihenfolge: list[str] = Field(description="alle Kennungen der Schritte in der Reihenfolge der Ausführung")
    begruendung: str


class FeldRegelLLM(BaseModel):
    id: str = Field(description='z. B. "F01"')
    aktivitaet: str = Field(description="Aktivität aus dem Aktionskatalog")
    bedingung: str = Field(description="Ausdruck über p (Parameter) und k (Kontext), der für gültige Befehle wahr ist")
    vorschrift: str
    beschreibung: str


class DeclareRegelLLM(BaseModel):
    id: str = Field(description='z. B. "D01"')
    vorlage: Literal["existence", "absence", "precedence", "response", "not_succession"]
    aktivitaeten: list[str] = Field(description="eine Aktivität (existence, absence) oder zwei [A, B]")
    bedingung_a: str | None = Field(description="Bedingung an das Ereignis A (Name p), sonst null")
    bedingung_b: str | None = Field(description="Bedingung an das Ereignis B (Name p), sonst null")
    korrelation: str | None = Field(description="Bedingung zwischen A (Name a) und B (Name p), sonst null")
    vorschrift: str
    beschreibung: str


class H6Regeln(BaseModel):
    feldregeln: list[FeldRegelLLM]
    declare: list[DeclareRegelLLM]


class H6Bericht(BaseModel):
    zusammenfassung: str = Field(description="ein bis zwei Sätze: was ausgeführt wurde und was die Antwort war")


# --------------------------------------------------------------------------- H1/H2 Befehlsfälle 3/4

class DokumentEintrag(BaseModel):
    regelwerk: str = Field(description='Kurzform des Dokuments bzw. Regelwerks, z. B. "RM0090", "EN 300 392-5", "DSGVO"')
    titel: str
    begruendung: str
    betroffene_schritte: list[str] = Field(description='Kennungen der Schritte, z. B. ["A03", "A04"]')
    sicherheit: Sicherheit


class H1Dokumente(BaseModel):
    dokumente: list[DokumentEintrag]


class BefehlFund(BaseModel):
    schritt: str = Field(description='Kennung des Schritts, z. B. "B05"')
    regelwerk: str = Field(description='Kurzform des Dokuments bzw. Regelwerks, z. B. "EN 300 392-5"')
    fundstelle: str = Field(description='Abschnitt, Tabelle, Regel oder Artikel, z. B. "Abschn. 6.14.6", "Art. 5"')
    begruendung: str
    sicherheit: Sicherheit


class H2BefehleAntwort(BaseModel):
    funde: list[BefehlFund]


# --------------------------------------------------------------------------- H2 Fall 2 (Sai et al.)

class SaiTaskRelevanz(BaseModel):
    task_id: str = Field(description='Task identifier, e.g. "3.1"')
    art: Literal["compliance", "informative"]


class H2SaiAbsatz(BaseModel):
    prozess_relevant: bool = Field(description="whether the passage is relevant for the described process")
    tasks: list[SaiTaskRelevanz] = Field(description="tasks the passage is relevant for; empty if not relevant")
    begruendung: str = Field(description="one or two sentences")


class SaiAbsatzRelevanz(BaseModel):
    absatz_id: str = Field(description='Passage identifier, e.g. "uc1-A013"')
    art: Literal["compliance", "informative"]


class H2SaiTask(BaseModel):
    absaetze: list[SaiAbsatzRelevanz] = Field(description="all passages relevant for the task; empty if none")
    begruendung: str = Field(description="one or two sentences")
