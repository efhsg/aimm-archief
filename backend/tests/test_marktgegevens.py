"""Marktaanvulling met testprovider; bronselectie en analyse draaien echt."""

import json
from collections.abc import Iterator
from contextlib import contextmanager, nullcontext
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from test_eerste_analyse import Omgeving, P
from test_market import NOW, market
from test_rapporten_zoeken import _codex

from aimm.application import eerste_analyse, marktgegevens, use_cases
from aimm.evidence.adapters.codex import CodexSearchJsonReader
from aimm.evidence.adapters.postgres import PostgresEvidenceStore
from aimm.evidence.api import Evidence
from aimm.evidence.contracts import (
    Document,
    DocumentAdded,
    DocumentExtraction,
    HeadlessReading,
    InvalidObservationError,
    MarketProof,
    SnapshotMade,
)
from aimm.evidence.market import select_market
from aimm.securities.contracts import Listing, ProviderIdentifier


class MarktOmgeving(Omgeving):
    def __init__(self, monkeypatch: pytest.MonkeyPatch, fout: str | None = None) -> None:
        super().__init__()
        self.listing = uuid4()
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
            for c in ("risicovrije_rente", "erp", "impliciet_indexrendement")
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
        self.dossier.evidence.missing_market_concepts.side_effect = (
            self.evidence.missing_market_concepts
        )
        self.dossier.evidence.snapshot_close_listings.return_value = (self.listing,)
        self.dossier.evidence.market_company_context.return_value = {
            "land_van_vestiging": "Netherlands",
            "sector": "Consumer Defensive",
            "industrie": "Retail",
        }
        self.dossier.evidence.market_source_passage.side_effect = (
            self.evidence.market_source_passage
        )
        self.dossier.evidence.market_source_text.side_effect = self.evidence.market_source_text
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
        self.beoordelaar = MagicMock(provider="codex")
        self.beoordelaar.read_json.side_effect = self.beoordeel
        self.bewijsvragen: list[dict[str, Any]] = []
        self.posities: dict[str, int] = {}
        self.bronnen = marktgegevens.MarktBronnen(
            self.securities,
            self.evidence_context,
            MagicMock(),
            lambda _: nullcontext(),
            MagicMock(),
            MagicMock(),
            self.zoeker,
            self.beoordelaar,
        )
        monkeypatch.setattr(use_cases, "add_document_from_url", self.document)
        monkeypatch.setattr(use_cases, "run_extraction", self.extractie)
        monkeypatch.setattr(use_cases, "record_observation", self.waarneming)
        self.snapshot_maker = MagicMock(side_effect=self.nieuw_snapshot)
        monkeypatch.setattr(use_cases, "make_snapshot", self.snapshot_maker)

    @contextmanager
    def securities(self) -> Iterator[Any]:
        with self.open() as dossier:
            yield dossier.securities

    @contextmanager
    def evidence_context(self) -> Iterator[Any]:
        with self.open() as dossier:
            yield dossier.evidence

    def zoek(self, schema: dict[str, object], prompt: str) -> HeadlessReading:
        assert not self.actief
        assert self.opdracht is not None
        assert self.opdracht.reden == "Marktgegevens aanvullen"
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
                        "bron_url": "https://bron.example/" + c["begrip"],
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
            raise OSError("bron onbereikbaar")
        url = args[6]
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
        assert not self.actief
        extraction = self.documenten[-1].extraction
        assert extraction is not None
        return replace(
            extraction,
            status="mislukt" if self.fout == "extractie" else "gereed",
            reason="tekst onleesbaar" if self.fout == "extractie" else None,
        )

    def beoordeel(self, schema: dict[str, object], prompt: str) -> HeadlessReading:
        assert not self.actief
        self.bewijsvragen.append(json.loads(prompt.split("\n", 1)[1]))
        if self.fout == "beoordeling":
            return HeadlessReading(reason="provider onderbroken")
        if self.fout == "beoordeling_json":
            return HeadlessReading({"reden": "Geen oordeel"})
        return HeadlessReading({"toepasselijk": True, "reden": "Passage staaft het begrip."})

    def waarneming(self, *args: Any, reference_date: date, market_listings: Any) -> None:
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

    def voer_uit(self) -> None:
        opdracht = eerste_analyse.start(self.open, self.effect, "codex")
        eerste_analyse.uitvoer(self.open, opdracht, self.schrijver, self.bronnen)


def test_alleen_ontbrekende_begrippen_en_analyse_met_herselectie(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    env = MarktOmgeving(monkeypatch)
    oud = env.snapshot
    env.voer_uit()
    assert env.opdracht is not None
    assert env.opdracht.status == "gereed"
    assert len(env.zoekvragen) == 1 and len(env.documenten) == 2 and len(env.observations) == 5
    assert {c["begrip"] for c in env.zoekvragen[0]["begrippen"]} == {
        "wettelijk_belastingtarief",
        "ongeleverde_sectorbeta",
    }
    assert all(c["land_van_vestiging"] == "Netherlands" for c in env.zoekvragen[0]["begrippen"])
    assert all(d.source_type == "statistiek" for d in env.documenten)
    assert len(env.urls) == 2
    assert (
        env.snapshot.id != oud.id
        and env.opdracht.snapshot_id == env.runs[0].snapshot_id == env.snapshot.id
    )
    assert str(env.snapshot.id) in env.vragen[0]
    assert next(v.value for v in env.snapshot.values if v.concept == "netto_omzet") == 123


@pytest.mark.parametrize(
    "fout,reden",
    [
        ("getal", "Geen passage"),
        ("datum", "Publicatiedag"),
        ("bron", "Bronfout"),
        ("extractie", "Extractiefout"),
        ("waarde", "Waarde komt niet overeen"),
        ("beoordeling", "Bewijsbeoordeling mislukt"),
        ("beoordeling_json", "Ongeldige JSON voor bewijsbeoordeling"),
    ],
)
def test_weigering_per_begrip_geen_waarneming_of_analyse(
    monkeypatch: pytest.MonkeyPatch, fout: str, reden: str
) -> None:
    env = MarktOmgeving(monkeypatch, fout)
    env.voer_uit()
    assert env.opdracht is not None
    assert env.opdracht.reden is not None
    assert env.opdracht.status == "mislukt" and env.opdracht.reden.startswith(
        "Marktgegevens ontbreken: "
    )
    assert "Wettelijk belastingtarief" in env.opdracht.reden and reden in env.opdracht.reden
    assert len(env.zoekvragen) == 3 and len(env.observations) == 3
    assert env.vragen == [] and env.runs == []
    env.snapshot_maker.assert_not_called()
    assert all(reden in c["laatste_weigering"] for c in env.zoekvragen[-1]["begrippen"])


def test_zoek_json_gebruikt_alleen_providerzoektool(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _codex(tmp_path, monkeypatch, ("web_search",), '{"waarden": []}')
    assert CodexSearchJsonReader(tmp_path).read_json({}, "zoek").output == {"waarden": []}
    _codex(tmp_path, monkeypatch, ("command_execution",), '{"waarden": []}')
    reason = CodexSearchJsonReader(tmp_path).read_json({}, "zoek").reason
    assert reason is not None and "toolaanroep" in reason


def test_zonder_eenduidige_notering_geen_zoekbeurt(monkeypatch: pytest.MonkeyPatch) -> None:
    env = MarktOmgeving(monkeypatch)
    env.dossier.evidence.snapshot_close_listings.return_value = (env.listing, uuid4())
    env.voer_uit()
    assert env.opdracht is not None
    assert env.opdracht.reden is not None
    assert env.opdracht.status == "mislukt" and "slotkoersnotering" in env.opdracht.reden
    assert env.zoekvragen == [] and env.vragen == []


def test_slotkoersbron_telt_zonder_identifier_op_oude_peildatum(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    env = MarktOmgeving(monkeypatch)
    listing = env.security.listings[0]
    env.security.listings = (
        replace(
            listing,
            provider_identifiers=(
                replace(
                    listing.provider_identifiers[0], valid_from=date(2026, 12, 2), valid_until=None
                ),
            ),
        ),
    )
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    assert len(env.zoekvragen) == len(env.vragen) == 1


@pytest.mark.parametrize(
    "address,expected", [({"Country": "Netherlands"}, "Netherlands"), (None, None)]
)
def test_vestigingsland_komt_uit_adres_niet_uit_nasdaq_land(
    address: Any, expected: str | None
) -> None:
    store = MagicMock(spec=PostgresEvidenceStore)
    store.delivery_payload.return_value = json.dumps(
        {"General": {"CountryName": "USA", "AddressData": address, "Name": "ASML Holding N.V."}}
    )
    assert (
        Evidence(store, MagicMock()).market_company_context(uuid4())["land_van_vestiging"]
        == expected
    )


def test_sectorbeta_bindt_aan_rij_en_ongeleverde_kolom(monkeypatch: pytest.MonkeyPatch) -> None:
    env = MarktOmgeving(monkeypatch)
    env.store.document.return_value = (MagicMock(withdrawn_at=None, media_type="text/html"), "ref")
    env.store.passages.return_value = (
        "Industry Name | Unlevered beta | Unlevered beta corrected for cash",
        "Diversified | 0.59 | 0.65",
        "Retail (Grocery and Food) | 0.65 | 0.69",
    )
    proof = MarketProof("0.65", "Retail (Grocery and Food)", "Unlevered beta", "geen")
    found = env.evidence.market_source_passage(env.effect, uuid4(), proof, "0.65")
    assert found.position == 3 and found.text.startswith("Retail")
    for wrong in (
        replace(proof, column="Unlevered beta corrected for cash"),
        replace(proof, context="Diversified"),
        replace(proof, source_number="0.6"),
    ):
        with pytest.raises(InvalidObservationError):
            env.evidence.market_source_passage(env.effect, uuid4(), wrong, "0.65")


def test_herstel_vraagt_alleen_wat_na_eerdere_poging_ontbreekt(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    env = MarktOmgeving(monkeypatch, "gedeeltelijk")
    env.voer_uit()
    assert env.opdracht is not None
    mislukt = env.opdracht
    assert mislukt.status == "mislukt" and len(env.observations) == 4
    assert env.snapshot_maker.call_count == 1 and env.vragen == []
    for context in env.zoekvragen[1:]:
        assert [c["begrip"] for c in context["begrippen"]] == ["ongeleverde_sectorbeta"]
    env.fout = None
    env.voer_uit()
    assert env.opdracht is not None
    assert env.opdracht.status == "gereed" and len(env.observations) == 5
    assert [c["begrip"] for c in env.zoekvragen[-1]["begrippen"]] == ["ongeleverde_sectorbeta"]
    assert len(env.vragen) == 1


@pytest.mark.parametrize(
    "rij,kolom",
    [
        ("Diversified", "Unlevered beta corrected for cash"),
        ("Diversified", "Unlevered beta"),
        ("Retail (Grocery and Food)", "Unlevered beta corrected for cash"),
        ("Vpb-tarief 1e schijf 19% 19%", None),
    ],
)
@pytest.mark.parametrize("herstel", [False, True])
def test_ahold_verkeerde_sectormaatstaf_of_schijf_wordt_niet_opgeslagen(
    monkeypatch: pytest.MonkeyPatch, rij: str, kolom: str | None, herstel: bool
) -> None:
    begrip = "ongeleverde_sectorbeta" if kolom else "wettelijk_belastingtarief"
    env = MarktOmgeving(monkeypatch)
    env.security.company_name = "Koninklijke Ahold Delhaize N.V."
    env.dossier.evidence.market_company_context.return_value["industrie"] = "Grocery Stores"
    env.posities = {"ongeleverde_sectorbeta": 3, "wettelijk_belastingtarief": 1}
    oorspronkelijk = env.zoek
    fout_getal = {
        ("Diversified", "Unlevered beta corrected for cash"): "0.65",
        ("Diversified", "Unlevered beta"): "0.59",
        ("Retail (Grocery and Food)", "Unlevered beta corrected for cash"): "0.69",
        ("Vpb-tarief 1e schijf 19% 19%", None): "19%",
    }[rij, kolom]
    weigering = (
        "Sector of maatstaf past niet bij supermarkten zonder kascorrectie"
        if kolom
        else ("De eerste schijf is niet het algemene hoogste tarief voor Nederland in 2026")
    )

    def zoek(schema: dict[str, object], prompt: str) -> HeadlessReading:
        result = oorspronkelijk(schema, prompt)
        assert isinstance(result.output, dict)
        for voorstel in result.output["waarden"]:
            beta = voorstel["begrip"] == "ongeleverde_sectorbeta"
            voorstel.update(
                waarde="0.65" if beta else "0.258",
                brongetal="0.65" if beta else "25,8%",
                broncontext="Retail (Grocery and Food)"
                if beta
                else "Vpb-tarief 2e schijf 25,8% 25,8%",
                kolom="Unlevered beta" if beta else None,
            )
            if voorstel["begrip"] == begrip and (not herstel or len(env.zoekvragen) == 1):
                voorstel.update(
                    waarde=fout_getal if kolom else "0.19",
                    brongetal=fout_getal,
                    broncontext=rij,
                    kolom=kolom,
                )
        return result

    def beoordeel(schema: dict[str, object], prompt: str) -> HeadlessReading:
        env.beoordeel(schema, prompt)
        vraag = env.bewijsvragen[-1]
        assert vraag["onderneming"] == env.security.company_name
        assert vraag["bedrijfscontext"]["industrie"] == "Grocery Stores"
        assert vraag["bedrijfscontext"]["land_van_vestiging"] == "Netherlands"
        assert vraag["P"] == P.isoformat()
        assert vraag["opgehaalde_brontekst"] == env.evidence.market_source_text(env.effect, uuid4())
        assert vraag["passagepositie"] == (
            1
            if vraag["begrip"] == "wettelijk_belastingtarief"
            else 2
            if vraag["voorstel"]["broncontext"] == "Diversified"
            else 3
        )
        fout = (
            vraag["begrip"] == begrip
            and vraag["voorstel"]["broncontext"] == rij
            and (vraag["voorstel"]["kolom"] == kolom)
        )
        return HeadlessReading(
            {
                "toepasselijk": not fout,
                "reden": weigering
                if fout
                else (
                    "Passage staaft supermarktsector, ongeleverde bèta zonder kascorrectie"
                    if vraag["begrip"] == "ongeleverde_sectorbeta"
                    else "Nederland: in 2026 is 25,8% het hoogste Vpb-tarief, boven € 200.000"
                ),
            }
        )

    def document(*args: Any) -> DocumentAdded:
        added = env.document(*args)
        beta = args[6].endswith("ongeleverde_sectorbeta")
        env.store.document.return_value = (
            MagicMock(withdrawn_at=None, media_type="text/html" if beta else "text/plain"),
            "ref",
        )
        env.store.passages.return_value = (
            (
                "Industry Name | Unlevered beta | Unlevered beta corrected for cash",
                "Diversified | 0.59 | 0.65",
                "Retail (Grocery and Food) | 0.65 | 0.69",
            )
            if beta
            else (
                "Tabel 26 Nederland 2026 Bovengrens 1e schijf € 200.000 "
                "Vpb-tarief 1e schijf 19% 19% Vpb-tarief 2e schijf 25,8% 25,8%",
            )
        )
        return added

    env.zoeker.read_json.side_effect = zoek
    env.beoordelaar.read_json.side_effect = beoordeel
    monkeypatch.setattr(use_cases, "add_document_from_url", document)
    env.voer_uit()
    assert env.opdracht is not None
    assert env.opdracht.status == ("gereed" if herstel else "mislukt")
    assert len(env.zoekvragen) == (2 if herstel else 3)
    for vraag in env.zoekvragen[1:]:
        assert [c["begrip"] for c in vraag["begrippen"]] == [begrip]
        assert weigering in vraag["begrippen"][0]["laatste_weigering"]
    assert len(env.observations) == (5 if herstel else 4)
    for observation in env.observations[3:]:
        assert observation.value == (
            Decimal("0.65") if observation.concept == "ongeleverde_sectorbeta" else Decimal("0.258")
        )
        assert observation.position == env.posities[observation.concept]
        assert "Bewijsbeoordeling:" in observation.reason
    assert len(env.vragen) == (1 if herstel else 0)
    if not herstel:
        assert env.opdracht.reden is not None and weigering in env.opdracht.reden
