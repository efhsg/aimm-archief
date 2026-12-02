"""Rapport (R2, Resultaat 1 en 3): schema 8 uit de opgeslagen run en tekenen zonder database.

Risico's: een getal dat niet uit de run komt, een afwijkend advies zonder reden, een
gevoeligheid die ten onrechte als zoneomslag telt, een gestapelde negatieve inkoop, een
verzwegen lacune en een rapport dat bij gelijke invoer anders uitvalt of tekst laat overlopen.
"""

import copy
from dataclasses import replace
from datetime import date
from decimal import Decimal
from typing import Any, cast
from uuid import uuid4

import pytest
from rapport_fixture import KOERSDATUM, rapportinvoer, run_document

from aimm.analytics.run_contracts import Document
from aimm.application import rapport, rapport_schema
from aimm.application.rapport_schema import schema8
from aimm.evidence.contracts import (
    ReportingPeriod,
    SnapshotSource,
    SnapshotValue,
)
from aimm.report import render


def _gevoeligheden(invoer: Any) -> list[dict[str, Any]]:
    """De gevoeligheden met hun aannametekst, zoals de volgtabel van p. 2 ze toont."""
    return rapport_schema._gevoeligheden(rapport_schema._context(invoer))


def test_vijf_paginas_en_gelijke_bytes_bij_gelijke_invoer() -> None:
    invoer = rapportinvoer()
    invoer = replace(invoer, security=replace(invoer.security, name="Financieel advies Groep NV"))
    eerste, tweede = render(schema8(invoer)), render(schema8(invoer))
    assert eerste == tweede
    assert eerste.count(b"/Type /Page\n") + eerste.count(b"/Type /Page ") == 5


@pytest.mark.parametrize("buffer", ["0", "1000"])
def test_rapport_komt_met_lange_lacunes_en_toont_blokkadestatus(buffer: str) -> None:
    reden = "Schuldverval is onzeker; de analist gebruikt een expliciete aanname. " * 20
    run = run_document(lacunes=(reden,), buffer=buffer)
    invoer = replace(rapportinvoer(run), aanbeveling=None)
    data = schema8(invoer)
    assert reden in str(data)  # De volledige toelichting blijft in de verdieping.
    if buffer == "0":
        assert cast(Document, run["modelzone"])["status"] == "bruikbaar"
        assert data["cover"]["zones"]["buy"] is not None
    else:
        assert data["cover"]["advice"]["status"] == "geblokkeerd"
        assert data["cover"]["zones"]["note"] == "K(q) geblokkeerd"
    invoer = replace(invoer, security=replace(invoer.security, name="Lange bedrijfsnaam " * 60))
    assert render(schema8(invoer)).startswith(b"%PDF-")


@pytest.mark.parametrize("vak", ["bewijs", "bronnen", "volgtabel", "broncontrole"])
def test_rapport_kort_tekst_ook_binnen_samengestelde_vakken_in(vak: str) -> None:
    data = schema8(rapportinvoer())
    lang = "Een uitgebreide toelichting met herkomst en voorbehoud. " * 100
    if vak == "bewijs":
        data["confidence_page"]["valuation_view"]["evidence"]["lower"] = [
            {"text": lang, "source_refs": []},
            {"text": lang, "source_refs": []},
        ]
    elif vak == "bronnen":
        data["audit_page"]["prepared"]["sources_view"][0]["items"][0]["title"] = lang
    elif vak == "volgtabel":
        for rij in data["business_page"]["price_quality_data"]["watch"]:
            rij["threshold"] = lang
        data["business_page"]["price_quality_data"]["valuation"]["note"] = lang
    else:
        data["source_check_page"] = {
            "kop": "Broncontrole",
            "uitleg": [],
            "aantal": 6,
            "rijen": [
                dict.fromkeys(("post", "waarde", "zekerheid", "herkomst", "afstand", "zone"), lang)
                for _ in range(6)
            ],
        }
    assert render(data).startswith(b"%PDF-")


def _waarde(
    concept: str, bron: SnapshotSource, *, op: date | None = None, jaar: int = 2025
) -> SnapshotValue:
    periode = ReportingPeriod("boekjaar", str(jaar), date(jaar, 1, 1), date(jaar, 12, 31))
    eenheid: Any = "bedrag" if op is None else "bedrag_per_aandeel"
    return SnapshotValue(
        concept,
        periode if op is None else None,
        op,
        bron.value,
        eenheid,
        "EUR",
        "bevestigd",
        (bron,),
        False,
    )


def _bronnen(data: dict[str, Any]) -> dict[int, dict[str, Any]]:
    return {b["id"]: b for b in data["sources7"]}


_LEVERING = "0b2f6c1e-5d3a-4e58-9c57-3f1a2b4c5d6e"


def test_onvolledige_run_geeft_een_weigering_met_oorzaak(monkeypatch: pytest.MonkeyPatch) -> None:
    run: Any = run_document()
    # Een fractie onder de precisie van een float blijft een fractie.
    for dag in ("onbekend", "20.5", Decimal("20.0000000000000001")):
        run["_opgelost"]["waarden"]["peildatum"]["dag"] = dag
        with pytest.raises(ValueError, match="peildatum in de run is geen geldige datum"):
            schema8(rapportinvoer(copy.deepcopy(run)))
    run["_opgelost"]["waarden"]["peildatum"]["dag"] = KOERSDATUM.day
    assert schema8(rapportinvoer(copy.deepcopy(run)))["as_of"] == KOERSDATUM.isoformat()
    del run["_opgelost"]["waarden"]["peildatum"]["dag"]
    with pytest.raises(ValueError, match="peildatum"):
        schema8(rapportinvoer(run))
    # Elk ander ontbrekend veld wordt in de use-case een weigering (409) met de oorzaak.
    monkeypatch.setattr(rapport, "_lees", lambda *_: None)

    def ontbreekt(_: object) -> None:
        raise KeyError("houdgrens")

    monkeypatch.setattr(rapport, "schema8", ontbreekt)
    with pytest.raises(rapport.RapportGeweigerdError, match="'houdgrens' ontbreekt"):
        rapport.rapport_pdf(lambda: None, uuid4(), uuid4())  # type: ignore[arg-type, return-value]


# Rapport-kasblokken: p. 3 skilltegels en p. 4 kasbrug en kasbuffer uit opgeslagen runvelden.


# ----------------------------------------------------------------- rapport-lacunes


# ----------------------------------------------------------------- rapport-voorpagina
