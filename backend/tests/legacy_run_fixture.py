"""Ongewijzigde v9-uitvoer berekend met broncommit f09311c, vóór rekenversie 10."""

from pathlib import Path

from pydantic import TypeAdapter

from aimm.analytics.run_contracts import Run
from aimm.analytics.runs import lees_document


def versie9() -> Run:
    data = lees_document((Path(__file__).parent / "fixtures/analyserun-v9.json").read_text())
    return TypeAdapter(Run).validate_python(data)
