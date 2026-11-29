"""Dezelfde JSON-invoercontrole voor de provider en CLI, vóór typeconversie."""

from dataclasses import fields

from pydantic import TypeAdapter

from aimm.equity_intelligence.api import check_aanname
from aimm.equity_intelligence.contracts import AanbevelingInput


def lees_aanbeveling(raw: object) -> AanbevelingInput:
    if not isinstance(raw, dict):
        raise ValueError("Geef één JSON-object")
    onbekend = sorted(set(raw) - {f.name for f in fields(AanbevelingInput)})
    if onbekend:
        raise ValueError(f"Onbekend veld: {', '.join(onbekend)}")
    aannames = raw.get("dragende_aannames")
    if isinstance(aannames, list):
        for aanname in aannames:
            check_aanname(aanname)
    return TypeAdapter(AanbevelingInput).validate_python(raw)
