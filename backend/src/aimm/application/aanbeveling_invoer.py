"""Dezelfde JSON-invoercontrole voor de provider en CLI, vóór typeconversie."""

import re
from dataclasses import fields

from pydantic import TypeAdapter

from aimm.equity_intelligence.api import check_aanbevelingsteksten, check_aanname
from aimm.equity_intelligence.contracts import AanbevelingInput

# Laat andere C0- en C1-stuurtekens staan, ook als Python ze als witruimte ziet.
_WITRUIMTE = re.compile(r"(?:[ \t\r\n]|[^\S\x00-\x9f])+")


def _normaliseer_witruimte(waarde: object) -> object:
    if isinstance(waarde, str):
        return _WITRUIMTE.sub(" ", waarde).strip(" ")
    if isinstance(waarde, dict):
        return {veld: _normaliseer_witruimte(inhoud) for veld, inhoud in waarde.items()}
    if isinstance(waarde, list):
        return [_normaliseer_witruimte(inhoud) for inhoud in waarde]
    return waarde


def lees_aanbeveling(raw: object, *, modeluitvoer: bool = True) -> AanbevelingInput:
    if modeluitvoer:
        raw = _normaliseer_witruimte(raw)
    if not isinstance(raw, dict):
        raise ValueError("Geef één JSON-object")
    onbekend = sorted(set(raw) - {f.name for f in fields(AanbevelingInput)})
    if onbekend:
        raise ValueError(f"Onbekend veld: {', '.join(onbekend)}")
    aannames = raw.get("dragende_aannames")
    if isinstance(aannames, list):
        for aanname in aannames:
            check_aanname(aanname)
    advies = TypeAdapter(AanbevelingInput).validate_python(raw)
    if modeluitvoer:
        check_aanbevelingsteksten(advies)
    return advies
