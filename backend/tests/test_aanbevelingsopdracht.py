"""Adviescontract, laatste schrijver en transactiegrens van de headless opdracht."""

import copy
from contextlib import contextmanager
from dataclasses import replace
from datetime import UTC, date, datetime
from typing import Any
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from pydantic import TypeAdapter
from rapport_fixture import rapportinvoer

from aimm.application import aanbevelingsopdracht
from aimm.application.aanbeveling_contracts import Aanbevelingsopdracht
from aimm.application.aanbeveling_validatie import geldigheid
from aimm.equity_intelligence.contracts import AanbevelingInput
from aimm.evidence.contracts import (
    Citation,
    DocumentActualiteit,
    DocumentNotFoundError,
    DocumentPassage,
    HeadlessReading,
    PassageNotFoundError,
)

DOC = uuid4()
REV = uuid4()
PASSAGE = DocumentPassage(DOC, 1, "2026-Q3: de omzet groeit met 4%.")
ACTUEEL = DocumentActualiteit("actueel", document_id=DOC)


def advies_json() -> dict[str, Any]:
    bron = {"document_id": str(DOC), "positie": 1}
    deel = {"tekst": "Stabiel: omzetgroei houdt aan.", "bronnen": [bron]}
    return {
        "uitkomst": "HOUDEN",
        "these": "Groei ondersteunt de positie.",
        "dragende_aannames": [
            {
                "aanname": "Groei houdt aan",
                "anker": "4% omzetgroei Q3 2026",
                "bereik": "2 tot 5% in 2027",
                "tegenbewijs": "Krimp",
                "omslagvoorwaarde": "Groei onder 2%",
                "bronnen": [bron],
            }
        ],
        "tegenbewijs": "Omzetkrimp",
        "auteur": "Genegeerde auteur",
        "onderbouwing": {
            "kwaliteitsoordeel": copy.deepcopy(deel),
            "kans": copy.deepcopy(deel),
            "risico": copy.deepcopy(deel),
            "afwijking": copy.deepcopy(deel),
            "volgmoment": {
                **copy.deepcopy(deel),
                "datum": "2027-02-01",
                "drempel": {"begrip": "omzetgroei", "periode": "2027-Q1", "waarde": "2"},
            },
        },
    }


def _advies(raw: dict[str, Any] | None = None) -> AanbevelingInput:
    return TypeAdapter(AanbevelingInput).validate_python(raw or advies_json())


def test_geldig_advies_en_kopen_alleen_met_q() -> None:
    run = rapportinvoer().run
    assert geldigheid(run, _advies(), ACTUEEL)
    assert geldigheid(run, replace(_advies(), uitkomst="KOPEN"), ACTUEEL)
    slecht = replace(run, uitvoer={**run.uitvoer, "q_toets": {"status": "q niet gehaald"}})
    with pytest.raises(ValueError, match="KOPEN vereist q gehaald"):
        geldigheid(slecht, replace(_advies(), uitkomst="KOPEN"), ACTUEEL)


@pytest.mark.parametrize(
    "verandering,reden",
    [
        (lambda a: a["onderbouwing"]["kans"].update(bronnen=[]), "minstens één bron"),
        (lambda a: a["dragende_aannames"][0].update(bronnen=[]), "Elke aanname"),
    ],
)
def test_weigeringen(verandering: Any, reden: str) -> None:
    raw = advies_json()
    verandering(raw)
    with pytest.raises(ValueError, match=reden):
        geldigheid(rapportinvoer().run, _advies(raw), ACTUEEL)


class Omgeving:
    def __init__(self) -> None:
        self.run = rapportinvoer().run
        self.dossier = MagicMock()
        self.dossier.analytics.toon.return_value = self.run
        self.dossier.evidence.document_actualiteit.return_value = ACTUEEL
        self.dossier.evidence.aanbevelingspassages.return_value = ((PASSAGE, REV),)
        self.dossier.evidence.cite.return_value = Citation(
            uuid4(), DOC, 1, REV, "passage 1", PASSAGE.text, datetime.now(UTC)
        )
        self.opdracht: Aanbevelingsopdracht | None = None
        self.dossier.opdrachten.start.side_effect = self.bewaar
        self.dossier.opdrachten.bewaar.side_effect = self.bewaar
        self.dossier.opdrachten.laatste.side_effect = lambda *a, **k: self.opdracht
        self.actief = False
        self.schrijver = MagicMock(provider="codex")
        self.schrijver.read_json.side_effect = self.beurt

    def bewaar(self, opdracht: Aanbevelingsopdracht) -> None:
        self.opdracht = opdracht

    @contextmanager
    def open(self) -> Any:
        assert not self.actief
        self.actief = True
        try:
            yield self.dossier
        finally:
            self.actief = False

    def beurt(self, schema: Any, vraag: str) -> HeadlessReading:
        assert not self.actief
        assert str(DOC) in vraag and PASSAGE.text in vraag
        return HeadlessReading(advies_json(), "0.169.0", "testmodel")

    def start(self) -> Aanbevelingsopdracht:
        return aanbevelingsopdracht.start(self.open, self.run.effect_id, self.run.id, "codex")

    def uitvoer(self, opdracht: Aanbevelingsopdracht | None = None) -> None:
        aanbevelingsopdracht.uitvoer(self.open, opdracht or self.start(), self.schrijver, self.zoek)

    def zoek(self, _extra: bool) -> None:
        assert not self.actief
        self.dossier.evidence.document_actualiteit.return_value = ACTUEEL


def test_geslaagde_provider_auteur_citaten_en_status() -> None:
    env = Omgeving()
    env.uitvoer()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    args = env.dossier.equity_intelligence.recommend.call_args.args
    assert args[1].auteur == f"AIMM · codex testmodel · {date.today()}"
    assert args[4][0].bronnen[0].citaat_id == env.dossier.evidence.cite.return_value.id
    assert env.opdracht.cli_versie == "0.169.0" and env.opdracht.model == "testmodel"
    env.schrijver.read_json.assert_called_once()


@pytest.mark.parametrize("fout", ["provider", "revisie"])
def test_mislukt_met_reden_en_zonder_advies(fout: str) -> None:
    env = Omgeving()
    if fout == "verouderd":
        env.dossier.evidence.document_actualiteit.return_value = DocumentActualiteit(
            "verouderd", missing=("2026-Q3",)
        )
        env.zoek = lambda _extra: None  # type: ignore[method-assign]
    elif fout == "uitvoer":
        env.schrijver.read_json.side_effect = lambda *a: HeadlessReading({"uitkomst": "HOUDEN"})
    elif fout == "provider":
        env.schrijver.read_json.side_effect = lambda *a: HeadlessReading(reason="geen login")
    elif fout == "revisie":
        env.dossier.evidence.cite.return_value = replace(
            env.dossier.evidence.cite.return_value, extraction_run=uuid4()
        )
    elif fout in ("document_weg", "passage_weg"):
        env.dossier.evidence.cite.side_effect = (
            DocumentNotFoundError if fout == "document_weg" else PassageNotFoundError
        )
    else:
        env.dossier.evidence.aanbevelingspassages.return_value = ()
    env.uitvoer()
    assert env.opdracht is not None and env.opdracht.status == "mislukt" and env.opdracht.reden
    env.dossier.equity_intelligence.recommend.assert_not_called()
