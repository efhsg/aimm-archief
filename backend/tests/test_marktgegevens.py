"""Marktaanvulling met testprovider; bronselectie en analyse draaien echt."""

import json
from collections.abc import Iterator
from contextlib import contextmanager, nullcontext
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
import test_marktinvoer as marktinvoer
from rapport_fixture import rapportinvoer, schema8
from test_eerste_analyse import Omgeving, P, celbewijs
from test_market import NOW, market
from test_rapporten_zoeken import _codex

from aimm.analytics._run_input import los_op
from aimm.analytics.contracts import Datum, Maat
from aimm.analytics.returns import vergelijk_index
from aimm.application import eerste_analyse, marktgegevens, use_cases
from aimm.application.evidence import Evidence
from aimm.evidence.adapters.postgres import PostgresEvidenceStore
from aimm.evidence.contracts import (
    CalculationCurrency,
    Document,
    DocumentAdded,
    DocumentExtraction,
    HeadlessReading,
    InvalidObservationError,
    MarketProof,
    SnapshotMade,
    SnapshotSource,
    SnapshotValue,
    WebSourceUnavailableError,
)
from aimm.normalization.mapping import delivery_extract
from aimm.normalization.market import market_day, select_market
from aimm.report import render
from aimm.securities.contracts import Listing, ProviderIdentifier
from aimm.sources.adapters.claude import ClaudeReportFinder, ClaudeSearchJsonReader
from aimm.sources.adapters.codex import CodexSearchJsonReader


class MarktOmgeving(Omgeving):
    def __init__(self, monkeypatch: pytest.MonkeyPatch, fout: str | None = None) -> None:
        super().__init__()
        clock = MagicMock(wraps=datetime)
        clock.now.return_value = datetime.combine(P, datetime.min.time(), UTC)
        monkeypatch.setattr(marktgegevens, "datetime", clock)
        self.taak = None
        self.dossier.marktimports.start.side_effect = self.start_taak
        self.dossier.marktimports.laatste.side_effect = lambda _: self.taak
        self.dossier.marktimports.bewaar.side_effect = self.bewaar_taak
        self.security = self.dossier.securities.get_security.return_value
        self.security.company_name, self.security.isin = "Proefbedrijf", "NL0011794037"
        self.security.listings = (
            Listing(
                self.listing,
                "XAMS",
                "PROEF",
                "EUR",
                Decimal(1),
                (ProviderIdentifier(uuid4(), "eodhd", "PROEF.AS", P - timedelta(days=1), P),),
            ),
        )
        self.observations = [
            market(concept=c, value=v.value)
            for c in ("risicovrije_rente", "erp")
            for v in self.snapshot.values
            if c == v.concept
        ]
        self.documenten: list[Document] = []
        self.urls: list[str] = []
        self.store = MagicMock(spec=PostgresEvidenceStore)
        self.evidence = Evidence(self.store, MagicMock())
        self.store.manual_observations.side_effect = lambda _: tuple(self.observations)
        self.store.currency_observations.side_effect = lambda _: [
            o for o in self.observations if o.validity == "valuta"
        ]
        self.store.document.return_value = (MagicMock(withdrawn_at=None), "ref")
        # Rekenvaluta gelijk aan de noteringsvaluta: geen wisselkoers (spec 11).
        eur = CalculationCurrency("EUR", "2025")
        self.evidence.calculation_currency = lambda listings, day: eur  # type: ignore[method-assign]
        self.dossier.evidence.calculation_currency.return_value = eur
        self.dossier.evidence.market_values.side_effect = self.evidence.market_values
        self.dossier.evidence.missing_market_concepts.side_effect = (
            self.evidence.missing_market_concepts
        )
        self.dossier.evidence.market_concepts_to_refresh.side_effect = (
            self.evidence.market_concepts_to_refresh
        )
        self.dossier.evidence.snapshot_close.return_value = None
        self.dossier.evidence.market_company_context.return_value = {
            "land_van_vestiging": "Netherlands",
            "sector": "Consumer Defensive",
            "industrie": "Retail",
        }
        self.dossier.evidence.market_source_passage.side_effect = (
            self.evidence.market_source_passage
        )
        self.dossier.evidence.extraction_source.return_value = (MagicMock(), "ref")
        self.store.passages.return_value = ("Bronkop", "Tarief 25,8%; sectorbeta 0.7", "25,8% 0.7")
        if fout == "getal":
            self.store.passages.return_value = ("Geen cijfers",)
        if fout == "waarde":
            self.store.passages.return_value = ("Tarief 19%; sectorbeta 19%",)
        self.zoekvragen: list[dict[str, Any]] = []
        self.fout = fout
        self.zoeker = MagicMock(provider="codex")
        self.zoeker.read_json.side_effect = self.zoek
        self.posities: dict[str, int] = {}
        self.lock_scope: str | None = None
        self.lock_scopes: list[str] = []
        self.bronnen = marktgegevens.MarktBronnen(
            self.securities,
            self.evidence_context,
            self.evidence_context,
            MagicMock(),
            lambda _: nullcontext(),
            MagicMock(),
            MagicMock(),
            self.zoeker,
            self.begrip_lock,
        )
        monkeypatch.setattr(use_cases, "add_document_from_url", self.document)
        monkeypatch.setattr(use_cases, "run_extraction", self.extractie)
        self.dossier.evidence.record_market_update.side_effect = (
            lambda company, effect, observation, now, listings, day: self.waarneming(
                None, None, effect, observation, reference_date=day, market_listings=listings
            )
        )
        self.snapshot_maker = MagicMock(side_effect=self.nieuw_snapshot)
        monkeypatch.setattr(use_cases, "make_snapshot", self.snapshot_maker)

    @contextmanager
    def begrip_lock(self, scope: str) -> Iterator[None]:
        assert not self.actief and self.lock_scope is None
        self.lock_scope = scope
        self.lock_scopes.append(scope)
        try:
            yield
        finally:
            assert not self.actief
            self.lock_scope = None

    @contextmanager
    def securities(self) -> Iterator[Any]:
        with self.open() as dossier:
            yield dossier.securities

    @contextmanager
    def evidence_context(self) -> Iterator[Any]:
        with self.open() as dossier:
            yield dossier.evidence

    def zoek(self, schema: dict[str, object], prompt: str) -> HeadlessReading:
        assert not self.actief and self.lock_scope is None
        assert self.taak is not None and self.taak.status == "bezig"
        context = json.loads(prompt.split("\n", 1)[1])
        self.zoekvragen.append(context)
        return HeadlessReading(
            {
                "waarden": [
                    {
                        "begrip": c["begrip"],
                        "waarde": "0.258" if c["eenheid"] == "fractie" else "0.7",
                        "publicatiedag": (
                            P + timedelta(days=1) if self.fout == "datum" else P
                        ).isoformat(),
                        "bron_url": "https://bron.example/"
                        + c["begrip"]
                        + ("?token=proeftoken#fragment" if self.fout == "bron" else ""),
                        "broncontext": "Tarief 19%; sectorbeta 19%"
                        if self.fout == "waarde"
                        else "Tarief 25,8%; sectorbeta 0.7",
                        "kolom": None,
                        "omzetting": "procent_naar_fractie"
                        if c["eenheid"] == "fractie" or self.fout == "waarde"
                        else "geen",
                        "brongetal": "19%"
                        if self.fout == "waarde"
                        else "25,8%"
                        if c["eenheid"] == "fractie"
                        else ("999" if self.fout == "gedeeltelijk" else "0.7"),
                        "reden": "Sector Retail; tarief / 100, sectorbeta zonder kascorrectie.",
                    }
                    for c in context["begrippen"]
                ]
            },
            "zoek-cli",
            "zoekmodel",
        )

    def document(self, *args: Any) -> DocumentAdded:
        assert not self.actief
        if self.fout == "bron":
            raise WebSourceUnavailableError("tijdlimiet van 30 seconden overschreden")
        url = args[6]
        concept = url.rsplit("/", 1)[1]
        scope = "EUR" if concept in {"risicovrije_rente", "erp"} else str(self.security.company_id)
        assert self.lock_scope == f"{scope}|{concept}"
        self.urls.append(url)
        doc_id = uuid4()
        extraction = DocumentExtraction(
            doc_id, uuid4(), "bezig", None, None, None, None, None, NOW, None
        )
        doc = Document(
            doc_id,
            self.effect,
            "bron.txt",
            "text/plain",
            10,
            "hash",
            NOW,
            args[7],
            None,
            extraction=extraction,
        )
        self.documenten.append(doc)
        return DocumentAdded(doc, True)

    def extractie(self, *args: Any) -> DocumentExtraction:
        assert not self.actief and self.lock_scope is not None
        extraction = self.documenten[-1].extraction
        assert extraction is not None
        return replace(
            extraction,
            status="mislukt" if self.fout == "extractie" else "gereed",
            reason="tekst onleesbaar" if self.fout == "extractie" else None,
        )

    def waarneming(self, *args: Any, reference_date: date, market_listings: Any) -> None:
        assert self.actief and self.lock_scope is not None
        assert reference_date == P
        assert market_listings.eodhd == self.listing and market_listings.currency == "EUR"
        observation = args[3]
        assert observation.position == self.posities.get(observation.concept, 2)
        self.observations.append(
            market(
                concept=observation.concept,
                value=Decimal(observation.value),
                validity="onderneming",
                period_end=P,
                document_id=observation.document_id,
                position=observation.position,
                reason=observation.reason,
            )
        )

    def nieuw_snapshot(self, *args: Any, market_listings: Any) -> SnapshotMade:
        assert args[3] == P
        assert market_listings.eodhd == self.listing and market_listings.currency == "EUR"
        # Een gewone herselectie heeft ook actuele bedrijfswaarden.
        self.snapshot = replace(
            self.snapshot,
            id=uuid4(),
            values=tuple(
                replace(v, value=Decimal(123)) if v.concept == "netto_omzet" else v
                for v in self.snapshot.values
                if v.concept not in {o.concept for o in self.observations}
            )
            + select_market(self.observations, P),
        )
        self.dossier.evidence.snapshot.return_value = self.snapshot
        self.dossier.evidence.snapshots.return_value = (self.snapshot,)
        return SnapshotMade(self.snapshot, True)

    def start_taak(self, taak: Any) -> bool:
        if self.taak and self.taak.status == "bezig":
            return False
        self.taak = taak
        return True

    def bewaar_taak(self, taak: Any) -> None:
        self.taak = taak

    def voer_uit(self) -> None:
        taak, nieuw = marktgegevens.start(self.open, self.effect)
        if nieuw:
            marktgegevens.uitvoer(self.open, taak, self.bronnen)
        assert self.lock_scope is None


def test_import_vraagt_alleen_ontbrekende_begrippen_zonder_snapshot(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    env = MarktOmgeving(monkeypatch)
    oud = env.snapshot
    env.voer_uit()
    assert env.taak is not None
    assert env.taak.status == "geslaagd"
    assert len(env.zoekvragen) == 1 and len(env.documenten) == 2 and len(env.observations) == 4
    assert {c["begrip"] for c in env.zoekvragen[0]["begrippen"]} == {
        "wettelijk_belastingtarief",
        "ongeleverde_sectorbeta",
    }
    assert all(c["land_van_vestiging"] == "Netherlands" for c in env.zoekvragen[0]["begrippen"])
    assert all(d.source_type == "statistiek" for d in env.documenten)
    assert len(env.urls) == 2
    assert env.lock_scopes == [
        f"{env.security.company_id}|wettelijk_belastingtarief",
        f"{env.security.company_id}|ongeleverde_sectorbeta",
    ]
    env.zoeker.read_json.assert_called_once()
    assert len(env.vragen) == 0
    for observation in env.observations[2:]:
        assert observation.reason.startswith(
            "Sector Retail; tarief / 100, sectorbeta zonder kascorrectie.\nBrongetal: "
        )
        assert "Broncontext: Tarief 25,8%; sectorbeta 0.7" in observation.reason
        assert "\nKolom: " in observation.reason and "\nOmzetting: " in observation.reason
    assert env.snapshot == oud
    env.snapshot_maker.assert_not_called()
    env.voer_uit()
    assert env.taak.status == "actueel"
    env.zoeker.read_json.assert_called_once()


@pytest.mark.parametrize(
    "fout,reden",
    [
        ("getal", "Geen passage"),
        ("datum", "Publicatiedag"),
        ("bron", "Bronfout"),
        ("extractie", "Extractiefout"),
        ("waarde", "Waarde komt niet overeen"),
    ],
)
def test_weigering_per_begrip_geen_waarneming_of_analyse(
    monkeypatch: pytest.MonkeyPatch, fout: str, reden: str
) -> None:
    env = MarktOmgeving(monkeypatch, fout)
    env.observations.clear()
    env.voer_uit()
    assert env.taak is not None and env.taak.reden is not None
    assert env.taak.status == "mislukt"
    assert "Wettelijk belastingtarief:" in env.taak.reden and reden in env.taak.reden
    assert len(env.zoekvragen) == 3 and not env.observations
    assert {c["begrip"] for c in env.zoekvragen[0]["begrippen"]} == {
        "risicovrije_rente",
        "erp",
        "wettelijk_belastingtarief",
        "ongeleverde_sectorbeta",
    }
    assert env.vragen == [] and env.runs == []
    env.snapshot_maker.assert_not_called()
    assert all(reden in c["laatste_weigering"] for c in env.zoekvragen[-1]["begrippen"])
    if fout == "bron":
        for begrip in env.zoekvragen[-1]["begrippen"]:
            weigering = (
                f"Bronfout bij ophalen van https://bron.example/{begrip['begrip']}: "
                "tijdlimiet van 30 seconden overschreden"
            )
            assert begrip["laatste_weigering"] == weigering
            assert weigering in env.taak.reden


def test_zoek_json_gebruikt_alleen_providerzoektool(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _codex(tmp_path, monkeypatch, ("web_search",), '{"waarden": []}')
    assert CodexSearchJsonReader(tmp_path).read_json({}, "zoek").output == {"waarden": []}
    _codex(tmp_path, monkeypatch, ("command_execution",), '{"waarden": []}')
    reason = CodexSearchJsonReader(tmp_path).read_json({}, "zoek").reason
    assert reason is not None and "toolaanroep" in reason


def test_claude_marktbeurt_leest_pagina_rapporten_zoeken_niet() -> None:
    markt = ClaudeSearchJsonReader("t", "m").command({})
    rapporten = ClaudeReportFinder("t", "m").command({})
    i, j = markt.index("--tools"), rapporten.index("--tools")
    lezen = ["WebSearch", "WebFetch"]
    assert markt[i + 1 : i + 6] == [*lezen, "--allowedTools", *lezen]
    assert rapporten[j + 1 : j + 4] == ["WebSearch", "--allowedTools", "WebSearch"]


def test_zonder_geldige_identifier_geen_zoekbeurt(monkeypatch: pytest.MonkeyPatch) -> None:
    env = MarktOmgeving(monkeypatch)
    env.security.listings = ()
    with pytest.raises(ValueError, match="Geen geldige EODHD-identifier"):
        marktgegevens.start(env.open, env.effect)
    assert env.zoekvragen == [] and env.urls == [] and env.taak is None


def test_tweede_start_geeft_lopende_taak(monkeypatch: pytest.MonkeyPatch) -> None:
    env = MarktOmgeving(monkeypatch)
    taak, nieuw = marktgegevens.start(env.open, env.effect)
    assert nieuw
    zelfde, nieuw = marktgegevens.start(env.open, env.effect)
    assert zelfde.id == taak.id and not nieuw


def test_eerste_analyse_leest_alleen_startsnapshot(monkeypatch: pytest.MonkeyPatch) -> None:
    env = MarktOmgeving(monkeypatch)
    oud = env.snapshot
    env.voer_uit()
    env.snapshot = replace(
        oud,
        values=tuple(
            v for v in oud.values if v.concept not in {o.concept for o in env.observations}
        )
        + select_market(env.observations, P),
    )
    env.dossier.evidence.snapshot.return_value = env.snapshot
    env.dossier.evidence.snapshots.return_value = (env.snapshot,)
    env.zoeker.reset_mock()
    env.urls.clear()
    opdracht = eerste_analyse.start(env.open, env.effect, "codex")
    eerste_analyse.uitvoer(env.open, opdracht, env.schrijver)
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    assert env.opdracht.snapshot_id == env.runs[0].snapshot_id == oud.id
    assert len(env.vragen) == 1 and not env.urls
    env.zoeker.read_json.assert_not_called()
    env.snapshot_maker.assert_not_called()


@pytest.mark.parametrize("met_bron", [False, True])
@pytest.mark.parametrize(
    ("getoond", "omzetting", "label"),
    [
        ("0,0463", "geen", "ERP"),
        ("4,63%", "procent_naar_fractie", "ERP"),
        ("463", "basispunten_naar_fractie", "ERP"),
        ("0,0463", "geen", " "),
    ],
)
def test_eerste_analyse_vraagt_ontbrekende_erp(
    monkeypatch: pytest.MonkeyPatch, met_bron: bool, getoond: str, omzetting: str, label: str
) -> None:
    env = MarktOmgeving(monkeypatch)
    env.snapshot = replace(
        env.snapshot,
        values=tuple(
            v for v in env.snapshot.values if v.concept not in {"erp", "impliciet_indexrendement"}
        ),
    )
    env.dossier.evidence.snapshot.return_value = env.snapshot
    bewijs = celbewijs(
        env,
        f"2026-11-28\nERP  {getoond}",
        label="ERP",
        column="2026-11-28",
        shown=getoond,
    )
    bewijs["conversion"] = omzetting
    bewijs["label"] = label
    env.uitvoer[0]["ontbrekende_invoer"] = {
        "erp": {
            "waarde": "0.0463",
            "reden": "Premie op koersdag",
            "bron": "Premiestudie p. 10" if met_bron else " ",
            "bewijs": bewijs,
        }
    }
    opdracht = eerste_analyse.start(env.open, env.effect, "codex")
    advies = eerste_analyse.uitvoer(env.open, opdracht, env.schrijver)
    assert "erp" in json.loads(env.vragen[0].rsplit("\n", 1)[1])["gevraagde_invoer"]
    assert env.opdracht is not None
    if met_bron and label.strip():
        assert advies and env.opdracht.status == "gereed"
        assert "Premie op koersdag" in str(env.runs[0].opgeloste_invoer["advies_aannames"])
    else:
        assert not advies and env.opdracht.status == "gereed"
        (run,) = env.runs
        assert run.geen_oordeel and "erp ontbreekt" in run.geen_oordeel
        assert run.uitvoer["eigenvermogenskosten"] is None
        scenarios = run.uitvoer["scenarios"]
        assert isinstance(scenarios, list) and len(scenarios) == 4
        assert all(isinstance(s, dict) and s["jaren"] for s in scenarios)
        assert env.dossier.analytics.herhaal(run.id) == ()
        rapport = schema8(
            replace(
                rapportinvoer(),
                run=run,
                snapshot=env.dossier.evidence.snapshot.return_value,
                aanbeveling=None,
            )
        )
        assert rapport["advice"] == "GEEN OORDEEL"
        assert render(rapport).startswith(b"%PDF-")
        env.dossier.opdrachten.start.assert_not_called()
    assert not env.zoekvragen and not env.urls
    env.snapshot_maker.assert_not_called()


@pytest.mark.parametrize("zonder_erp", [False, True])
def test_eerste_analyse_zonder_p0_geen_beurt(
    monkeypatch: pytest.MonkeyPatch, zonder_erp: bool
) -> None:
    """Geen slotkoers, met of zonder ERP: mislukt vóór de eerste AI-beurt met de
    wisselkoersmelding, ook als een marktbegrip ontbreekt."""
    env = MarktOmgeving(monkeypatch)
    weg = {"slotkoers", "erp"} if zonder_erp else {"slotkoers"}
    env.dossier.evidence.snapshot.return_value = replace(
        env.snapshot, values=tuple(v for v in env.snapshot.values if v.concept not in weg)
    )
    opdracht = eerste_analyse.start(env.open, env.effect, "codex")
    eerste_analyse.uitvoer(env.open, opdracht, env.schrijver)
    assert env.opdracht is not None and env.opdracht.status == "mislukt"
    assert env.opdracht.reden == use_cases.WISSELKOERS_ONTBREEKT
    assert not env.vragen and not env.zoekvragen and not env.urls


@pytest.mark.parametrize(
    "address,expected", [({"Country": "Netherlands"}, "Netherlands"), (None, None)]
)
def test_vestigingsland_komt_uit_adres_niet_uit_nasdaq_land(
    address: Any, expected: str | None
) -> None:
    store = MagicMock(spec=PostgresEvidenceStore)
    record = MagicMock(outcome="published", delivery_id=uuid4(), fetched_at=NOW)
    store.financial_candidates.return_value = ((record, NOW),)
    store.delivery_extract.return_value = delivery_extract(
        "fundamentals",
        json.dumps(
            {"General": {"CountryName": "USA", "AddressData": address, "Name": "ASML Holding N.V."}}
        ),
        None,
    )
    assert (
        Evidence(store, MagicMock()).market_company_context(uuid4())["land_van_vestiging"]
        == expected
    )


def test_passage_met_brongetal(monkeypatch: pytest.MonkeyPatch) -> None:
    env = MarktOmgeving(monkeypatch)
    env.store.document.return_value = (MagicMock(withdrawn_at=None, media_type="text/html"), "ref")
    env.store.passages.return_value = ("Diversified | 0.59", "Retail (Grocery and Food) | 0.65")
    proof = MarketProof("0.65", "Retail (Grocery and Food)", "Unlevered beta", "geen")
    found = env.evidence.market_source_passage(env.effect, uuid4(), proof, "0.65")
    assert found.position == 2
    with pytest.raises(InvalidObservationError):
        env.evidence.market_source_passage(
            env.effect, uuid4(), replace(proof, source_number="0.6"), "0.6"
        )


def test_herstel_vraagt_alleen_wat_na_eerdere_poging_ontbreekt(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    env = MarktOmgeving(monkeypatch, "gedeeltelijk")
    env.voer_uit()
    assert env.taak is not None
    mislukt = env.taak
    assert mislukt.status == "deels mislukt" and len(env.observations) == 3
    env.snapshot_maker.assert_not_called()
    assert env.vragen == []
    for context in env.zoekvragen[1:]:
        assert [c["begrip"] for c in context["begrippen"]] == ["ongeleverde_sectorbeta"]
        afgewezen = context["begrippen"][0]["laatste_voorstel"]
        assert afgewezen["brongetal"] == "999"
        assert afgewezen["bron_url"] == "https://bron.example/ongeleverde_sectorbeta"
        assert afgewezen["broncontext"] == "Tarief 25,8%; sectorbeta 0.7"
    env.fout = None
    env.voer_uit()
    assert env.taak is not None
    assert env.taak.status == "geslaagd" and len(env.observations) == 4
    assert [c["begrip"] for c in env.zoekvragen[-1]["begrippen"]] == ["ongeleverde_sectorbeta"]
    assert len(env.vragen) == 0


def test_eindstatus_leest_dekking_na_taak(monkeypatch: pytest.MonkeyPatch) -> None:
    env = MarktOmgeving(monkeypatch)
    taak, _ = marktgegevens.start(env.open, env.effect)

    def voltooi(_: Any) -> Any:
        env.observations.extend(
            market(concept=c, value=Decimal("0.258"), validity="onderneming", period_end=P)
            for c in ("wettelijk_belastingtarief", "ongeleverde_sectorbeta")
        )
        return replace(taak, status="geslaagd")

    env.dossier.marktimports.laatste.side_effect = voltooi
    stand = marktgegevens.stand(env.open, env.effect)
    assert stand.taak is not None and stand.taak.status == "geslaagd"
    assert stand.begrippen == stand.feiten == 4


def test_erp_aangevuld_tijdens_rentebron_wordt_niet_opgehaald(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    env = MarktOmgeving(monkeypatch)
    env.observations.clear()
    env.observations.extend(
        market(concept=c, value=Decimal("0.258"), validity="onderneming", period_end=P)
        for c in ("wettelijk_belastingtarief", "ongeleverde_sectorbeta")
    )
    document = env.document
    erp = market(concept="erp", value=Decimal("0.0463"))

    def haal_bron(*args: Any) -> DocumentAdded:
        result = document(*args)  # controleert dat de transactie gesloten is
        assert args[6] == "https://bron.example/risicovrije_rente"
        env.observations.append(erp)  # dossier A commit terwijl B de rente ophaalt
        return result

    monkeypatch.setattr(use_cases, "add_document_from_url", haal_bron)
    env.voer_uit()
    assert env.taak is not None and env.taak.status == "geslaagd"
    assert [c["begrip"] for c in env.zoekvragen[0]["begrippen"]] == ["risicovrije_rente", "erp"]
    assert env.urls == ["https://bron.example/risicovrije_rente"]
    assert env.lock_scopes == ["EUR|risicovrije_rente", "EUR|erp"]
    assert [o for o in env.observations if o.concept == "erp"] == [erp]


def test_passage_kiest_context_bij_herhaald_getal(monkeypatch: pytest.MonkeyPatch) -> None:
    env = MarktOmgeving(monkeypatch)
    env.store.passages.return_value = (
        "Andere sector | 0.65",
        "Retail (Grocery and Food) | 0.65",
        "Retail (Grocery and Food) | 0.65 herhaling",
    )
    proof = MarketProof("0.65", "Retail (Grocery and Food)", None, "geen")
    assert env.evidence.market_source_passage(env.effect, uuid4(), proof, "0.65").position == 2
    assert (
        env.evidence.market_source_passage(
            env.effect, uuid4(), replace(proof, context="Onbekende sector"), "0.65"
        ).position
        == 1
    )


@pytest.mark.parametrize("koersdag", [P - timedelta(days=1), None])
def test_marktimport_geldt_op_de_laatste_koersdatum(
    monkeypatch: pytest.MonkeyPatch, koersdag: date | None
) -> None:
    """AF-11: de laatste slotkoers bepaalt de marktpeildatum, anders vandaag."""
    env = MarktOmgeving(monkeypatch)
    koers = None if koersdag is None else (uuid4(), MagicMock(trade_date=koersdag))
    env.dossier.evidence.snapshot_close.return_value = koers
    # De gedeelde rente van vandaag mag de verouderde rente op de koersdag niet maskeren.
    env.observations = [
        market(period_end=P - timedelta(days=280)),
        market(period_end=P, value=Decimal("0.04")),
        market(concept="erp"),
        market(concept="wettelijk_belastingtarief", validity="onderneming"),
        market(concept="ongeleverde_sectorbeta", validity="onderneming"),
    ]
    taak, _ = marktgegevens.start(env.open, env.effect)
    assert taak.peildatum == (koersdag or P)
    env.bewaar_taak(replace(taak, status="actueel"))
    stand = marktgegevens.stand(env.open, env.effect)
    assert stand.begrippen == 4
    assert stand.verouderd == (koersdag is not None)


@pytest.mark.parametrize(
    ("handelsdag", "rf_vooraf", "rf"),
    [
        (P - timedelta(days=1), True, ".035"),
        (None, True, ".04"),
        # Geen rf tot en met P0: de selectie valt terug op de peildatum. De analyse houdt
        # haar rente, de index van na P0 blijft geweigerd.
        (P - timedelta(days=1), False, ".04"),
    ],
)
def test_index_op_de_koersdatum_van_p0(
    monkeypatch: pytest.MonkeyPatch, handelsdag: date | None, rf_vooraf: bool, rf: str
) -> None:
    """Snapshot op T, P0 op T-1: rf(T-1) + erp met peildatum T-1. Zonder handelsdag of rf tot
    en met T-1 geldt T en blijft een index van na P0 geweigerd."""
    t = marktinvoer.P
    slotkoers = SnapshotValue(
        "slotkoers", None, t, Decimal(10), "bedrag_per_aandeel", "EUR", "bevestigd",
        (SnapshotSource("eodhd", "L", "close", Decimal(10), handelsdag),), False,
    )  # fmt: skip
    env = MarktOmgeving(monkeypatch)
    env.observations = [
        market(period_end=t, value=Decimal(".04")),
        market(concept="erp", period_end=t - timedelta(days=2), value=Decimal(".0463")),
    ]
    if rf_vooraf:
        env.observations.append(market(period_end=t - timedelta(days=1), value=Decimal(".035")))
    selectie, _ = env.evidence._market_values(uuid4(), "EUR", t, market_day((slotkoers,), t))
    gekozen = {v.concept: use_cases._analysewaarde(v) for v in selectie}
    bron = marktinvoer.snapshot()
    waarden = tuple(
        gekozen.get(v.begrip, v) for v in bron.waarden if v.begrip != "impliciet_indexrendement"
    )
    aannames = marktinvoer.aannames()
    aannames.pop("markt")
    aannames["p0"] = {"snapshot": "slotkoers", "datum": t.isoformat()}
    invoer, _ = los_op(aannames, replace(bron, waarden=waarden), marktinvoer.PROFIEL)
    assert invoer.markt is not None
    index = invoer.markt.indexrendement
    dag = t if rf == ".04" else P - timedelta(days=1)
    assert (index.waarde, index.peildatum) == (
        Decimal(rf) + Decimal(".0463"),
        Datum(jaar=dag.year, maand=dag.month, dag=dag.day),
    )
    vergelijking = vergelijk_index(Maat(Decimal(".1"), "bruikbaar", ()), invoer)
    assert (vergelijking.status == "niet vergelijkbaar") is (rf == ".04")
