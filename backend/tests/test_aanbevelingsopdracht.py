"""Adviescontract, laatste schrijver en transactiegrens van de headless opdracht."""

import copy
import json
from contextlib import contextmanager
from dataclasses import asdict, replace
from datetime import UTC, date, datetime
from typing import Any
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from pydantic import TypeAdapter
from rapport_fixture import rapportinvoer
from test_documenten_actueel import _CALENDAR

from aimm.application import aanbevelingsopdracht
from aimm.application.aanbeveling_contracts import Aanbevelingsopdracht
from aimm.application.aanbeveling_invoer import lees_aanbeveling
from aimm.application.aanbeveling_prompt import SCHEMA, vraag
from aimm.application.aanbeveling_validatie import geldigheid
from aimm.application.analysis_decisions import aanbeveling_vastleggen
from aimm.equity_intelligence.api import check_onderbouwing
from aimm.equity_intelligence.contracts import AanbevelingInput
from aimm.evidence.actualiteit import periods_until
from aimm.evidence.api import Evidence
from aimm.evidence.contracts import (
    Citation,
    DocumentActualiteit,
    DocumentNotFoundError,
    DocumentPassage,
    HeadlessReading,
    PassageNotFoundError,
    ReportCandidateResult,
    ReportSearch,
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
        (lambda a: a["onderbouwing"].pop("risico"), "risico"),
        (lambda a: a["onderbouwing"]["kans"].update(bronnen=[]), "minstens één bron"),
        (lambda a: a["onderbouwing"]["kans"].update(tekst="Zonder kop"), "kop"),
        (lambda a: a["onderbouwing"]["kans"].update(tekst=" " * 40 + "A: tekst"), "kop"),
        (lambda a: a["onderbouwing"]["risico"].update(tekst="k" * 301), "300"),
        (lambda a: a["onderbouwing"]["volgmoment"].update(datum="2026-11-21"), "na de koersdatum"),
        (lambda a: a["onderbouwing"]["volgmoment"].update(datum="geen datum"), "geef een datum"),
        (lambda a: a["onderbouwing"]["volgmoment"].update(drempel={}), "omslaggetal"),
        (lambda a: a["onderbouwing"]["volgmoment"]["drempel"].update(waarde="NaN"), "eindig"),
        (
            lambda a: a["onderbouwing"]["volgmoment"]["drempel"].update(periode=""),
            "periode vereist",
        ),
        (lambda a: a.update(dragende_aannames=[]), "één tot drie"),
        (lambda a: a.update(dragende_aannames=["oude tekst"]), "Dragende aanname vereist"),
        (lambda a: a["dragende_aannames"][0].update(bronnen=[]), "Elke aanname"),
        (lambda a: a["dragende_aannames"][0].update(anker=""), "aannamevelden"),
        (lambda a: a["onderbouwing"].pop("afwijking"), "Afwijking"),
    ],
)
def test_weigeringen(verandering: Any, reden: str) -> None:
    raw = advies_json()
    verandering(raw)
    with pytest.raises(ValueError, match=reden):
        geldigheid(rapportinvoer().run, _advies(raw), ACTUEEL)


def test_nieuwste_document_en_zone_zonder_label() -> None:
    run = rapportinvoer().run
    with pytest.raises(ValueError, match="nieuwste verwachte periode"):
        geldigheid(run, _advies(), replace(ACTUEEL, document_id=uuid4()))
    raw = advies_json()
    raw["onderbouwing"].pop("afwijking")
    gelijk = replace(run, uitvoer={**run.uitvoer, "modelzone": {"waarde": "HOUDEN"}})
    assert geldigheid(gelijk, _advies(raw), ACTUEEL)
    with pytest.raises(ValueError, match="Afwijking"):
        geldigheid(
            replace(run, uitvoer={**run.uitvoer, "modelzone": {"waarde": None}}),
            _advies(raw),
            ACTUEEL,
        )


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


def test_veroudering_zoekt_en_toetst_opnieuw() -> None:
    env = Omgeving()
    env.dossier.evidence.document_actualiteit.return_value = DocumentActualiteit("verouderd")
    env.uitvoer()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    assert all(
        c.args[1] == date.fromisoformat(str(env.run.opgeloste_invoer["snapshot_peildatum"]))
        for c in env.dossier.evidence.document_actualiteit.call_args_list
    )


@pytest.mark.parametrize(
    "fout", ["verouderd", "uitvoer", "provider", "revisie", "bron", "document_weg", "passage_weg"]
)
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


def test_ingehaald_tijdens_beurt_schrijft_geen_advies() -> None:
    env = Omgeving()
    oud = env.start()

    def ingehaald(*args: Any) -> HeadlessReading:
        env.start()
        return HeadlessReading(advies_json(), "test", "test")

    env.schrijver.read_json.side_effect = ingehaald
    env.uitvoer(oud)
    assert env.opdracht is not None and env.opdracht.id != oud.id
    assert env.opdracht.status == "bezig"
    env.dossier.equity_intelligence.recommend.assert_not_called()
    with pytest.raises(ValueError, match="ingehaald"):
        aanbeveling_vastleggen(env.open, env.run.id, _advies(), opdracht_id=oud.id)


def test_prompt_bevat_opgeslagen_model_en_passages() -> None:
    run = rapportinvoer().run
    prompt = vraag(run, ((PASSAGE, REV),))
    data = json.loads(prompt[prompt.index('{"P"') :])
    assert data["koersdatum"] == "2026-11-21"
    assert data["passages"][0] == {
        **asdict(PASSAGE),
        "document_id": str(DOC),
        "extractierevisie": str(REV),
    }
    assert data["M"]["modelzone"] == run.uitvoer["modelzone"]


@pytest.mark.parametrize("positie", [0, True, 1.0, "1"])
def test_json_aannamebron_weigert_conversie_van_ongeldige_positie(positie: object) -> None:

    raw = advies_json()
    raw["dragende_aannames"][0]["bronnen"][0]["positie"] = positie
    with pytest.raises(ValueError, match="vanaf 1"):
        lees_aanbeveling(raw)


def test_passages_nieuwste_eerst_alleen_verwacht_en_maximaal_300000_tekens() -> None:

    store = MagicMock()
    documents = [MagicMock(id=uuid4(), withdrawn_at=None) for _ in range(3)]
    for document in documents:
        document.extraction.status = "gereed"
        document.extraction.run_id = REV
    documents[2].withdrawn_at = datetime.now(UTC)
    peil = date(2026, 12, 10)
    periods = tuple(
        p
        for p in periods_until(_CALENDAR, peil)
        if p.label in ("2025-Q1", "2025-Q2", "2025-Q3", "2026-Q1", "2026-Q2", "2026-Q3")
    )
    results = tuple(
        ReportCandidateResult(
            "https://example.org/proef",
            p.label,
            "al aanwezig",
            document_id=documents[0 if p.label.endswith("Q3") else 1].id,
        )
        for p in periods
    )
    search = ReportSearch(
        uuid4(), uuid4(), "gereed", datetime.now(UTC), "codex", periods, candidates=results
    )
    store.report_searches.return_value = (search,)
    store.documents.return_value = documents
    store.document.side_effect = lambda effect, id: (
        next(d for d in documents if d.id == id),
        "file",
    )
    store.passages.side_effect = lambda id: ("N" * 200_000, "O" * 90_000, "X" * 20_000)
    evidence = Evidence(store, MagicMock(), lambda _: _CALENDAR)
    passages = evidence.aanbevelingspassages(uuid4(), peil)
    assert len(passages) == 2
    assert all(p.document_id == documents[0].id and r == REV for p, r in passages)
    assert sum(len(p.text) for p, r in passages) == 290_000
    assert [p.position for p, r in passages] == [1, 2]


def test_numerieke_volgdrempel_blijft_leesbaar_bij_opslag() -> None:
    raw = advies_json()
    raw["onderbouwing"]["volgmoment"]["drempel"]["waarde"] = 2.5
    advies = _advies(raw)
    assert geldigheid(rapportinvoer().run, advies, ACTUEEL)
    volg = next(d for d in check_onderbouwing(advies.onderbouwing) if d.veld == "volgmoment")
    assert volg.drempel == {"begrip": "omzetgroei", "periode": "2027-Q1", "waarde": "2.5"}
    env = Omgeving()
    env.schrijver.read_json.side_effect = lambda *a: HeadlessReading(raw, "test", "testmodel")
    env.uitvoer()
    assert env.opdracht is not None and env.opdracht.status == "gereed"


@pytest.mark.parametrize(
    "uitkomst", ["gereed", "gereed_zonder_passages", "mislukt", "timeout", "ingehaald"]
)
def test_wacht_op_bestaande_extractie_buiten_transactie(
    uitkomst: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    env = Omgeving()
    env.dossier.evidence.aanbevelingspassages.return_value = ()
    document = MagicMock()
    document.extraction.status = "bezig"
    env.dossier.evidence.extraction_source.return_value = (document, "proef")
    opdracht = env.start()
    tijden = iter((0.0, 181.0) if uitkomst == "timeout" else (0.0, 1.0))
    monkeypatch.setattr(aanbevelingsopdracht, "monotonic", lambda: next(tijden))

    def wacht(seconden: float) -> None:
        assert not env.actief
        assert 0 < seconden <= 1
        if uitkomst == "ingehaald":
            env.start()
        else:
            document.extraction.status = (
                "gereed" if uitkomst == "gereed_zonder_passages" else uitkomst
            )
            if uitkomst == "gereed":
                env.dossier.evidence.aanbevelingspassages.return_value = ((PASSAGE, REV),)

    monkeypatch.setattr(aanbevelingsopdracht, "sleep", wacht)
    env.uitvoer(opdracht)
    assert env.opdracht is not None
    verwacht = {"gereed": "gereed", "ingehaald": "bezig"}.get(uitkomst, "mislukt")
    assert env.opdracht.status == verwacht
    if uitkomst != "gereed":
        env.schrijver.read_json.assert_not_called()
        env.dossier.equity_intelligence.recommend.assert_not_called()
    if uitkomst == "timeout":
        assert env.opdracht.reden is not None and "Wachttijd" in env.opdracht.reden
    if uitkomst == "gereed_zonder_passages":
        assert env.opdracht.reden == "Geen passages uit de nieuwste verwachte periode"
        assert env.dossier.evidence.aanbevelingspassages.call_count == 3


def test_opdracht_zonder_volgmoment_wordt_opgeslagen() -> None:
    raw = advies_json()
    del raw["onderbouwing"]["volgmoment"]
    assert geldigheid(rapportinvoer().run, _advies(raw), ACTUEEL)
    assert "volgmoment" not in str(SCHEMA)
    assert "volgmoment" not in vraag(rapportinvoer().run, ()).lower()
    env = Omgeving()
    env.schrijver.read_json.side_effect = lambda *a: HeadlessReading(raw, "test", "testmodel")
    env.uitvoer()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    opgeslagen = env.dossier.equity_intelligence.recommend.call_args
    assert opgeslagen is not None
    assert all(r.veld != "volgmoment" for r in opgeslagen.args[3])
