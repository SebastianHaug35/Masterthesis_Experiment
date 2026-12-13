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
