"""POST met echte PostgreSQL-opslag en de normale API-toegang."""

import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from datetime import date, datetime, timedelta
from decimal import Decimal, localcontext
from itertools import pairwise
from pathlib import Path
from threading import Event, Lock
from typing import cast
from unittest.mock import patch
from uuid import UUID, uuid4

import pytest
from rapport_fixture import ADVIESTEKSTEN
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
from test_aanbevelingsopdracht_integration import TestSchrijver, dekking
from test_eerste_analyse import (
    DRAGENDE_REDEN,
    ahold_replay,
    basislijnproef,
    bron,
    dividendwijzigingen,
    grootbedrijf,
    invoer,
    wijzigingen,
)
from test_runopslag_integration import app_runtime
from test_security_identity import AHOLD, ASML
from test_waarneming_integration import _HEADERS, _app_url, _calendar, _client, _security, _upload

from aimm.analytics.api import bereken
from aimm.analytics.basislijn import JAARVELDEN, basislijn
from aimm.analytics.contracts import EconomischeVerkoop
from aimm.analytics.run_contracts import Beslisprofiel, Document, Run, SnapshotInvoer
from aimm.analytics.runs import json_tekst, los_op
from aimm.application import eerste_analyse
from aimm.application.aanbeveling_contracts import Aanbevelingsopdracht
from aimm.application.aanbeveling_prompt import SCHEMA as ADVIES_SCHEMA
from aimm.application.aanbevelingsopdracht import start_in_dossier
from aimm.application.adapters.eerste_analyses import PostgresEersteAnalyses
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.application.eerste_analyse_contracts import EersteAnalyseOpdracht
from aimm.application.use_cases import Dossier, snapshot_invoer
from aimm.evidence.adapters.postgres import PostgresEvidenceStore
from aimm.evidence.api import is_market_concept
from aimm.evidence.contracts import HeadlessReading, ObservationInput, Snapshot, SourceListings
from aimm.securities.contracts import CreateSecurity, ProviderIdentifierInput

__all__ = ("app_runtime",)
pytestmark = pytest.mark.integration


def _basislijnlevering(grondslag: str) -> tuple[Snapshot, Document]:
    env, data = basislijnproef()
    if grondslag == "eigen":
        jaar = cast(
            list[Document],
            cast(Document, cast(list[Document], data["scenarios"])[0]["waarde"])["jaren"],
        )[0]
        jaar["belastingtarief"] = {
            "waarde": "0.3",
            "reden": "Afwijkend fiscaal scenario: Proefjaarverslag 2025, p. 10.",
        }
        jaar["afschrijvingsratio"] = {
            "waarde": cast(
                Document,
                basislijn(snapshot_invoer(env.dossier, env.snapshot))["afschrijvingsratio"],
            )["waarde"],
            "reden": "Volgt het boekjaar; Proefjaarverslag 2025, p. 10.",
        }
        cast(Document, data["opening"])["werkkapitaal"] = -123  # Ook zonder reden blijft dit staan.
    elif grondslag == "operationeel":
        cast(Document, cast(Document, data["methode"])["waarde"])["leases"] = "operationeel"
        origineel = grootbedrijf()[1]
        data["scenarios"] = origineel["scenarios"]
        cast(Document, data["opening"])["werkkapitaal"] = -123
    return env.snapshot, data


@pytest.mark.parametrize("grondslag", ["basislijn", "eigen", "operationeel"])
def test_basislijn_via_provider_api_en_opslag(
    app_runtime: Runtime, test_database_url: str, grondslag: str
) -> None:
    brondata, data = _basislijnlevering(grondslag)
    with patch(__name__ + ".bron", return_value=brondata):
        effect, snapshot = voorbereid(app_runtime, test_database_url)
    schrijver = Schrijver(leveringen=[data])
    app_runtime.adviesschrijver = schrijver
    client = _client(app_runtime)
    pad = f"/api/v1/securities/{effect}/eerste-analyse"
    assert client.post(pad, headers=_HEADERS).status_code == 202
    opdracht = client.get(pad, headers=_HEADERS).json()["opdracht"]
    assert opdracht["status"] == "gereed" and len(schrijver.vragen) == 1, opdracht
    with app_runtime.dossier() as dossier:
        (run,) = dossier.analytics.voor_effect(effect)
        assert dossier.analytics.herhaal(run.id) == ()
        assert dossier.evidence.snapshot(snapshot.company_id, snapshot.id) == snapshot
    detail = client.get(f"/api/v1/securities/{effect}/analyses/{run.id}", headers=_HEADERS)
    assert detail.status_code == 200
    gelezen = detail.json()
    herkomst = cast(Document, run.opgeloste_invoer["herkomst"])
    waarden = cast(Document, run.opgeloste_invoer["waarden"])
    if grondslag == "operationeel":
        assert run.opgeloste_invoer["basislijn"] == {}
        assert not any(
            isinstance(v, dict) and v.get("bron") == "basislijn" for v in herkomst.values()
        )
        assert cast(Document, waarden["opening"])["werkkapitaal"] == -123
        for scenario in cast(list[Document], waarden["scenarios"]):
            for jaarinvoer in cast(list[Document], scenario["jaren"]):
                assert {veld: jaarinvoer[veld] for veld in JAARVELDEN} == {
                    "afschrijvingsratio": Decimal("0.0388"),
                    "werkkapitaalratio": Decimal("-0.016"),
                    "belastingtarief": Decimal("0.25"),
                    "schuldrentevoet": Decimal("0.044"),
                    "cashrentevoet": Decimal("0.03"),
                    "leaseaflossingsratio": Decimal(0),
                    "overige_nietkas": Decimal(0),
                }
        return
    basis = cast(Document, run.opgeloste_invoer["basislijn"])
    for i, scenario in enumerate(cast(list[Document], waarden["scenarios"])):
        for nr, jaar in enumerate(cast(list[Document], scenario["jaren"]), 1):
            for veld in JAARVELDEN:
                sleutel = f"scenarios[{scenario['rol']}].jaren[{nr}].{veld}"
                if grondslag == "eigen" and i == 0 and nr == 1 and veld == "belastingtarief":
                    assert jaar[veld] == Decimal("0.3")
                    assert cast(Document, herkomst[sleutel])["reden"]
                    continue
                assert jaar[veld] == cast(Document, basis[veld])["waarde"]
                if grondslag == "eigen" and i == 0 and nr == 1 and veld == "afschrijvingsratio":
                    assert "reden" in cast(Document, herkomst[sleutel])
                    continue
                assert herkomst[sleutel] == {
                    "bron": "basislijn",
                    "boekjaar": "2025",
                    "regel": cast(Document, basis[veld])["regel"],
                }
    ratio_redenen = [
        r for r in gelezen["aannameredenen"] if r["aannamepad"]["aanname"] in JAARVELDEN
    ]
    assert len(ratio_redenen) == (1 if grondslag == "eigen" else 0)
    if grondslag == "basislijn":
        assert cast(Document, waarden["opening"])["werkkapitaal"] == -1457000000
        post = next(
            p for p in gelezen["broncontrole"]["posten"] if p["post"] == "opening.werkkapitaal"
        )
        assert post["zekerheid"] == "afgeleid"
    else:
        assert cast(Document, waarden["opening"])["werkkapitaal"] == -123


def test_gekozen_horizon_via_api_en_opslag(app_runtime: Runtime, test_database_url: str) -> None:
    """Spec 36: horizon 3 bewaart de opdracht, staat in de vraag en geeft een run met h = 3;
    horizon 4 bestaat niet en slaat niets op."""
    brondata, data = _basislijnlevering("basislijn")
    with patch(__name__ + ".bron", return_value=brondata):
        effect, _ = voorbereid(app_runtime, test_database_url)
    schrijver = Schrijver(leveringen=[data])
    app_runtime.adviesschrijver = schrijver
    client = _client(app_runtime)
    pad = f"/api/v1/securities/{effect}/eerste-analyse"
    for ongeldig in (4, True, 3.0, "3"):
        assert client.post(pad, headers=_HEADERS, json={"horizon": ongeldig}).status_code == 422
    assert client.get(pad, headers=_HEADERS).json()["opdracht"] is None
    respons = client.post(pad, headers=_HEADERS, json={"horizon": 3})
    assert respons.status_code == 202 and respons.json()["horizon"] == 3, respons.text
    opdracht = client.get(pad, headers=_HEADERS).json()["opdracht"]
    assert opdracht["status"] == "gereed" and opdracht["horizon"] == 3, opdracht
    assert "H is 3 jaar" in schrijver.vragen[0]
    with app_runtime.dossier() as dossier:
        (run,) = dossier.analytics.voor_effect(effect)
    assert cast(Document, run.opgeloste_invoer["waarden"])["h"] == 3
    assert (
        client.get(f"/api/v1/securities/{effect}/analyses/{run.id}", headers=_HEADERS).json()["h"]
        == 3
    )


def voorbereid(
    runtime: Runtime, url: str, aandeel: CreateSecurity = AHOLD
) -> tuple[UUID, Snapshot]:
    effect = _security(runtime, aandeel)
    lei = ("724500" + aandeel.isin).ljust(20, "0")
    with runtime.securities() as securities:
        security = securities.get_security(effect)
        company = security.company_id
        securities.add_provider_identifier(
            effect,
            security.listings[0].id,
            ProviderIdentifierInput("eodhd", security.symbol + ".AS", date(2020, 1, 1)),
        )
    # Rekenvaluta EUR uit ESEF, zodat de marktwaarden een rekenvaluta hebben.
    _calendar(runtime, effect, lei)
    listings = SourceListings(security.listings[0].id, None, "EUR")
    snapshot = replace(bron(), company_id=company)
    snapshot = replace(
        snapshot,
        values=tuple(
            replace(
                v,
                sources=tuple(replace(b, source="eodhd", origin=str(uuid4())) for b in v.sources),
            )
            for v in snapshot.values
        ),
    )
    snapshot = replace(snapshot, completeness=replace(snapshot.completeness, company_id=company))
    engine = create_engine(url)
    try:
        with Session(engine) as session, session.begin():
            snapshot = PostgresEvidenceStore(session).add_snapshot(snapshot).snapshot
    finally:
        engine.dispose()
    # Het bestaande scenario heeft volledige lokale marktdekking, ook buiten het
    # startsnapshot. De nieuwe aanvulling mag hier geen zoekbeurt of herselectie doen.
    client = _client(runtime)
    for value in snapshot.values:
        if not is_market_concept(value.concept):
            continue
        uploaded = client.post(
            f"/api/v1/securities/{effect}/documents",
            params={"filename": value.concept + ".txt", "source_type": "statistiek"},
            content=f"Lokale marktwaarde {value.value}".encode(),
            headers=_HEADERS | {"Content-Type": "text/plain"},
        )
        assert uploaded.status_code == 201, uploaded.text
        assert value.on_date is not None
        with runtime.dossier() as dossier:
            dossier.evidence.record_observation(
                company,
                effect,
                ObservationInput(
                    value.concept,
                    value.on_date.isoformat(),
                    str(value.value),
                    None,
                    UUID(uploaded.json()["id"]),
                    1,
                    "Bestaande lokale marktwaarde.",
                ),
                datetime.now().astimezone(),
                listings,
            )
    return effect, snapshot


class Schrijver:
    provider = "codex"

    def __init__(self, weigeringen: int = 0, leveringen: list[Document] | None = None) -> None:
        self.weigeringen = weigeringen
        self.leveringen = leveringen
        self.vragen: list[str] = []

    def read_json(self, schema: dict[str, object], text: str) -> HeadlessReading:
        if schema == ADVIES_SCHEMA:
            return HeadlessReading(reason="Geen advies in deze analyseproef")
        self.vragen.append(text)
        herstel = "wijzigingen_json" in cast(dict[str, object], schema["properties"])
        data = (
            invoer()
            if self.leveringen is None
            else deepcopy(self.leveringen[min(len(self.vragen) - 1, len(self.leveringen) - 1)])
        )
        if self.leveringen is None and herstel:
            opening = cast(Document, data["opening"])
            data = (
                wijzigingen()
                if len(self.vragen) <= self.weigeringen
                else wijzigingen(
                    ("opening.cash", opening["cash"]), ("opening.omzet", opening["omzet"])
                )
            )
        elif len(self.vragen) <= self.weigeringen:
            del cast(Document, data["opening"])["cash"]
            cast(Document, data["opening"])["omzet"] = "100"  # zonder reden
        elif herstel and self.leveringen is not None and len(self.vragen) > len(self.leveringen):
            data = wijzigingen()
        output = data if "wijzigingen_json" in data else {"aannames_json": json_tekst(data)}
        return HeadlessReading(output, "test-cli", "testmodel")


class IntervalSchrijver(Schrijver):
    def __init__(self, runtime: Runtime, effect: UUID, leveringen: list[Document]) -> None:
        super().__init__(leveringen=leveringen)
        self.runtime, self.effect = runtime, effect

    def read_json(self, schema: dict[str, object], text: str) -> HeadlessReading:
        if schema == ADVIES_SCHEMA:
            return super().read_json(schema, text)
        with self.runtime.dossier() as dossier:
            runs = dossier.analytics.voor_effect(self.effect)
        if self.vragen:
            herstel = text.rsplit("Alle weigeringen van deze poging:\n", 1)[1]
            if runs:
                assert "Modelzone niet bruikbaar" in herstel and "buffertekort" in herstel
            else:
                assert "k_e_zoekinterval vereist een waarde met een reden" in herstel
                assert (
                    '"k_e_zoekinterval": {"waarde": {"ondergrens": 0.01, '
                    '"bovengrens": 0.30}, "reden":' in herstel
                )
                assert "fracties" in herstel
        return super().read_json(schema, text)


@pytest.mark.parametrize("mislukt", [False, True])
def test_eerste_analyse_tot_aanbeveling_en_pdf(  # noqa: PLR0915 — bestaande analyse-/advies-/PDF-keten met inhoudscontrole
    app_runtime: Runtime,
    test_database_url: str,
    tmp_path: Path,
    mislukt: bool,
) -> None:
    env, fout = ahold_replay()
    with patch(__name__ + ".bron", return_value=env.snapshot):
        effect, snapshot = voorbereid(app_runtime, test_database_url)
    with app_runtime.dossier() as dossier:
        dossier.analytics.bewaar_profiel(env.store.profiel.return_value)
    client = _client(app_runtime)
    _calendar(app_runtime, effect)
    document = UUID(_upload(client, effect, b"Ahold 2026: groei met risico op margedruk."))
    dekking(app_runtime, test_database_url, effect, document, snapshot.reference_date)
    verbeterd = deepcopy(fout)
    for scenario in cast(list[Document], verbeterd["scenarios"]):
        for jaar in cast(list[Document], cast(Document, scenario["waarde"])["jaren"]):
            jaar["dividendvloer"] = {"waarde": "1.20", "eenheid": "bedrag_per_aandeel"}
    buffer: Document = {
        "waarde": [3500000000, 3000000000, 2400000000, 1800000000, 1200000000, 600000000],
        "reden": "Analistenaanname: aflopende buffer bij kasuitstroom.",
    }
    bufferherstel = wijzigingen(
        *(
            (
                f"scenarios[{cast(Document, s['waarde'])['rol']}].bufferpad",
                buffer,
            )
            for s in cast(list[Document], verbeterd["scenarios"])
        )
    )
    analysepad = f"/api/v1/securities/{effect}/eerste-analyse"
    advies = TestSchrijver()
    advies.mislukt = mislukt
    gelezen: list[dict[str, object]] = []

    class KetenSchrijver(Schrijver):
        def read_json(self, schema: dict[str, object], text: str) -> HeadlessReading:
            if schema != ADVIES_SCHEMA:
                return super().read_json(schema, text)
            # De analyse is gecommit en leesbaar terwijl de aanbeveling nog bezig is.
            opdracht = client.get(analysepad, headers=_HEADERS).json()["opdracht"]
            assert opdracht["status"] == "gereed"
            basis = f"/api/v1/securities/{effect}/analyses/{opdracht['run_id']}"
            detail = client.get(basis, headers=_HEADERS).json()
            assert detail["aanbevelingsopdracht"]["status"] == "bezig"
            assert detail["aanbevelingsopdracht"]["gestart"]
            assert detail["aanbevelingen"] == []
            gelezen.append(detail)
            beurt = advies.read_json(schema, text)
            if not mislukt:
                advies.raw["uitkomst"] = detail["modelzone"]["waarde"]
                for veld, inhoud in ADVIESTEKSTEN.items():
                    advies.raw["onderbouwing"][veld]["tekst"] = inhoud
            return beurt

    schrijver = KetenSchrijver(leveringen=[fout, dividendwijzigingen(verbeterd), bufferherstel])
    app_runtime.adviesschrijver = schrijver
    assert client.post(analysepad, headers=_HEADERS).status_code == 202
    opdracht = client.get(analysepad, headers=_HEADERS).json()["opdracht"]
    basis = f"/api/v1/securities/{effect}/analyses/{opdracht['run_id']}"
    detail = client.get(basis, headers=_HEADERS).json()
    assert len(schrijver.vragen) == 3 and len(gelezen) == len(advies.vragen) == 1
    with app_runtime.dossier() as dossier:
        runs = dossier.analytics.voor_effect(effect)
        assert len(runs) == 2 and str(runs[0].id) == opdracht["run_id"]
        assert dossier.opdrachten is not None
        assert dossier.opdrachten.laatste(runs[1].id) is None
        assert dossier.analytics.herhaal(runs[0].id) == ()
        assert dossier.evidence.snapshot(snapshot.company_id, snapshot.id) == snapshot
        assert dossier.eerste_analyses is not None
        duren = dossier.eerste_analyses.duren(20)
    # Elke stap staat vast en sluit aan; ook een mislukt advies is een afgeronde meting.
    stand = client.get(analysepad, headers=_HEADERS).json()
    stappen = stand["stappen"]
    assert [(s["soort"], s["uitkomst"]) for s in stappen] == [
        ("snapshot", "klaar"),
        ("aannames", "klaar"),
        ("controle", "bijstellen"),
        ("bijstellen", "klaar"),
        ("controle", "bijstellen"),
        ("bijstellen", "klaar"),
        ("controle", "klaar"),
    ]
    assert stappen[0]["begin"] == stand["opdracht"]["gestart"]
    assert all(a["einde"] == b["begin"] for a, b in pairwise(stappen))
    assert stand["opdracht_peildatum"] == snapshot.reference_date.isoformat()
    assert stand["verwacht"] is None
    assert {k: len(v) for k, v in duren.items()} == {
        "aannames": 1,
        "controle": 3,
        "bijstellen": 2,
        "advies": 1,
    }
    # Opnieuw opstellen vervangt de adviesopdracht, maar de afgeronde meting blijft.
    with app_runtime.dossier() as dossier:
        start_in_dossier(dossier, runs[0].id, "codex")
    with app_runtime.dossier() as dossier:
        assert dossier.eerste_analyses is not None
        assert len(dossier.eerste_analyses.duren(20)["advies"]) == 1
    if mislukt:
        assert detail["aanbevelingsopdracht"]["status"] == "mislukt"
        assert detail["aanbevelingsopdracht"]["reden"] == "Proeffout"
        assert detail["aanbevelingen"] == []
        return
    assert detail["aanbevelingsopdracht"]["status"] == "gereed", detail
    assert {r["veld"] for r in detail["aanbevelingen"][0]["onderbouwing"]} >= {
        "kwaliteitsoordeel",
        "kans",
        "risico",
    }
    pdf = client.get(basis + "/rapport.pdf", headers=_HEADERS)
    assert pdf.status_code == 200, pdf.text
    pdftotext = shutil.which("pdftotext")
    assert pdftotext is not None
    tekst = subprocess.run(  # noqa: S603 — vaste pdftotext-aanroep op eigen PDF
        [pdftotext, "-raw", "-", "-"], input=pdf.content, capture_output=True, check=True
    ).stdout.decode()
    paginas = [" ".join(p.split()) for p in tekst.split("\f")]
    assert "ADVIES · O" in paginas[0]
    for veld, inhoud in ADVIESTEKSTEN.items():
        assert advies.raw["onderbouwing"][veld]["tekst"] == inhoud
        kop, _, toelichting = inhoud.partition(": ")
        assert kop in paginas[0] and toelichting in paginas[0], veld
        if veld in ("kans", "risico"):
            assert toelichting in paginas[2], veld
    (tmp_path / "eerste-analyse-aanbeveling.pdf").write_bytes(pdf.content)
    (tmp_path / "eerste-analyse-aanbeveling.txt").write_text(tekst)


@pytest.mark.parametrize("laatste", ["hergebruik", "fout"])
def test_nieuwste_opgeslagen_run_na_1000_2000_1000_of_fout(
    app_runtime: Runtime, test_database_url: str, laatste: str
) -> None:
    effect, _ = voorbereid(app_runtime, test_database_url)
    data = invoer()
    cast(Document, cast(list[Document], data["scenarios"])[0]["waarde"])["bufferpad"] = [1000] * 6
    schrijver = Schrijver(
        leveringen=[
            data,
            wijzigingen(("scenarios[negatief].bufferpad", [2000] * 6)),
            wijzigingen(("scenarios[negatief].bufferpad", [1000] * 6))
            if laatste == "hergebruik"
            else wijzigingen(("opening.cash", "ongeldig")),
        ]
    )
    app_runtime.adviesschrijver = schrijver
    gestart: list[Aanbevelingsopdracht] = []

    def na_commit(runtime: Runtime, effect_id: UUID, opdracht: Aanbevelingsopdracht) -> None:
        with runtime.dossier() as dossier:
            assert dossier.eerste_analyses is not None and dossier.opdrachten is not None
            eerste = dossier.eerste_analyses.laatste(effect_id)
            runs = dossier.analytics.voor_effect(effect_id)
            assert eerste is not None and eerste.status == "gereed"
            assert len(runs) == 2
            assert eerste.run_id == opdracht.run_id == runs[0].id
            assert dossier.opdrachten.laatste(runs[0].id) == opdracht
            assert dossier.opdrachten.laatste(runs[1].id) is None
            assert dossier.analytics.herhaal(runs[0].id) == ()
        gestart.append(opdracht)

    with patch("aimm.application.http._aanbeveling_achtergrond", side_effect=na_commit):
        assert (
            _client(app_runtime)
            .post(f"/api/v1/securities/{effect}/eerste-analyse", headers=_HEADERS)
            .status_code
            == 202
        )
    assert len(schrijver.vragen) == 3 and len(gestart) == 1
    print(f"{laatste}: drie pogingen, twee runs; nieuwste run gereed en één opdracht na commit.")


def _laatste_uitkomsten(runtime: Runtime, opdrachten: list[UUID]) -> list[str]:
    """Elke stap van elke opdracht heeft een einde en uitkomst; geef de laatste uitkomsten."""
    with runtime.dossier() as dossier:
        assert dossier.eerste_analyses is not None
        uitkomsten = []
        for opdracht_id in opdrachten:
            stappen = dossier.eerste_analyses.stappen(opdracht_id)
            assert stappen and all(s.einde and s.uitkomst for s in stappen), stappen
            uitkomsten.append(str(stappen[-1].uitkomst))
    return sorted(uitkomsten)


@pytest.mark.parametrize("oud_eerst", [True, False])
def test_overlappende_posts_starten_alleen_bij_actieve_afronding(
    app_runtime: Runtime, test_database_url: str, oud_eerst: bool
) -> None:
    effect, _ = voorbereid(app_runtime, test_database_url)
    pad = f"/api/v1/securities/{effect}/eerste-analyse"
    wacht = [Event(), Event()]
    hervat = [Event(), Event()]
    lock = Lock()
    beurten: list[str] = []

    class OverlapSchrijver(Schrijver):
        def read_json(self, schema: dict[str, object], text: str) -> HeadlessReading:
            with lock:
                nr = len(beurten)
                beurten.append(text)
            wacht[nr].set()
            assert hervat[nr].wait(15)
            return HeadlessReading({"aannames_json": json_tekst(invoer())}, "test-cli", "testmodel")

    app_runtime.adviesschrijver = OverlapSchrijver()
    starts: list[Aanbevelingsopdracht] = []

    def start(dossier: Dossier, run_id: UUID, provider: str) -> Aanbevelingsopdracht:
        opdracht = start_in_dossier(dossier, run_id, provider)
        starts.append(opdracht)
        return opdracht

    opdrachten: list[UUID] = []

    def post() -> int:
        antwoord = _client(app_runtime).post(pad, headers=_HEADERS)
        opdrachten.append(UUID(antwoord.json()["id"]))
        return antwoord.status_code

    with (
        patch.object(eerste_analyse, "start_in_dossier", side_effect=start),
        patch("aimm.application.http._aanbeveling_achtergrond") as uitvoeren,
        ThreadPoolExecutor(max_workers=2) as pool,
    ):
        oud = pool.submit(post)
        try:
            assert wacht[0].wait(15)
            nieuw = pool.submit(post)
            assert wacht[1].wait(15)
            actief = _client(app_runtime).get(pad, headers=_HEADERS).json()["opdracht"]
            assert actief["status"] == "bezig" and starts == []
            eerste, tweede = (0, 1) if oud_eerst else (1, 0)
            taken = [oud, nieuw]
            hervat[eerste].set()
            assert taken[eerste].result(timeout=15) == 202
            tussenstand = _client(app_runtime).get(pad, headers=_HEADERS).json()["opdracht"]
            assert tussenstand["id"] == actief["id"]
            assert tussenstand["status"] == ("bezig" if oud_eerst else "gereed")
            assert len(starts) == (0 if oud_eerst else 1)
            hervat[tweede].set()
            assert taken[tweede].result(timeout=15) == 202
        finally:
            for event in hervat:
                event.set()
        klaar = _client(app_runtime).get(pad, headers=_HEADERS).json()["opdracht"]
        assert klaar["id"] == actief["id"] and klaar["status"] == "gereed"
        assert len(starts) == 1 and str(starts[0].run_id) == klaar["run_id"]
        uitvoeren.assert_called_once_with(app_runtime, effect, starts[0])
    with app_runtime.dossier() as dossier:
        assert len(dossier.analytics.voor_effect(effect)) == 1
        assert dossier.opdrachten is not None
        assert dossier.opdrachten.laatste(starts[0].run_id) == starts[0]
    # Ook de vervangen opdracht sluit haar laatste stap af, met eindtijd en uitkomst.
    assert _laatste_uitkomsten(app_runtime, opdrachten) == ["klaar", "mislukt"]
    print(f"Twee POSTs, oud_eerst={oud_eerst}: vóór gereed nul starts, bij gereed precies één.")


def test_overlappende_start_na_afgeronde_run_rolt_terug(
    app_runtime: Runtime, test_database_url: str
) -> None:
    effect, _ = voorbereid(app_runtime, test_database_url)
    pad = f"/api/v1/securities/{effect}/eerste-analyse"
    model_wacht, model_hervat, start_wacht, start_hervat = (Event() for _ in range(4))
    origineel = PostgresEersteAnalyses.start
    schrijver = Schrijver()
    app_runtime.adviesschrijver = schrijver
    lees = schrijver.read_json

    def read_json(schema: dict[str, object], text: str) -> HeadlessReading:
        model_wacht.set()
        assert model_hervat.wait(15)
        return lees(schema, text)

    def start(self: PostgresEersteAnalyses, opdracht: EersteAnalyseOpdracht) -> None:
        if model_wacht.is_set():
            start_wacht.set()
            assert start_hervat.wait(15)
        origineel(self, opdracht)

    def post() -> int:
        return _client(app_runtime).post(pad, headers=_HEADERS).status_code

    with (
        patch.object(schrijver, "read_json", side_effect=read_json),
        patch.object(PostgresEersteAnalyses, "start", start),
        patch("aimm.application.http._aanbeveling_achtergrond") as uitvoeren,
        ThreadPoolExecutor(max_workers=2) as pool,
    ):
        eerste = pool.submit(post)
        try:
            assert model_wacht.wait(15)
            tweede = pool.submit(post)
            assert start_wacht.wait(15)
            uitvoeren.assert_not_called()
            model_hervat.set()
            assert eerste.result(timeout=15) == 202
            klaar = _client(app_runtime).get(pad, headers=_HEADERS).json()["opdracht"]
            assert klaar["status"] == "gereed"
            uitvoeren.assert_called_once()
            start_hervat.set()
            assert tweede.result(timeout=15) == 422
        finally:
            model_hervat.set()
            start_hervat.set()
        assert _client(app_runtime).get(pad, headers=_HEADERS).json()["opdracht"] == klaar
        uitvoeren.assert_called_once()
    with app_runtime.dossier() as dossier:
        assert dossier.opdrachten is not None
        assert dossier.opdrachten.laatste(UUID(klaar["run_id"])) == uitvoeren.call_args.args[2]
    assert len(schrijver.vragen) == 1
    print("Overlappende start na afronding: 422, eerdere gereedstatus en één opdracht behouden.")


def _toets_gewogen_omslag(run: Run, snapshot: SnapshotInvoer, profiel: Beslisprofiel) -> None:
    # De opgeloste k_e laat de gewogen K(q) terugvallen op P0, met vaste jaarpaden.
    rekeninvoer, _ = los_op(run.aannames, snapshot, profiel)
    omslag = cast(Document, run.uitvoer["omslag_k_e"])
    k_e = Decimal(str(omslag["waarde"]))
    with localcontext() as context:
        context.prec = 34
        rf = k_e - rekeninvoer.markt.beta.waarde * rekeninvoer.markt.erp.waarde
    terug = bereken(
        replace(
            rekeninvoer,
            k_e_zoekinterval=None,
            markt=replace(rekeninvoer.markt, rf=replace(rekeninvoer.markt.rf, waarde=rf)),
            scenarios=tuple(
                replace(
                    s,
                    terminaal=replace(s.terminaal, eigenvermogenskosten=k_e),
                    verkoopaanname=EconomischeVerkoop(naam="Economische verkoop bij omslag-k_e"),
                )
                for s in rekeninvoer.scenarios
            ),
        )
    )
    assert terug.gewogen.koopgrens.waarde is not None
    assert abs(terug.gewogen.koopgrens.waarde - rekeninvoer.p0) < Decimal("0.000001")
    assert terug.gewogen.koopgrens.status == omslag["status"]
    assert list(terug.gewogen.koopgrens.redenen) == omslag["redenen"]
    print(
        f"Eén herhaalbare run, vier ongelijk gewogen scenario's met bronredenen; "
        f"omslag-k_e={k_e}, gewogen K(q)={terug.gewogen.koopgrens.waarde}, "
        f"P0={rekeninvoer.p0}; financiële status en redenen behouden: {omslag['status']}."
    )


@pytest.mark.parametrize("pad", ["fout", "geldig"])
def test_replay_promptinterval_via_eerste_analyse(
    app_runtime: Runtime, test_database_url: str, pad: str
) -> None:
    # Geen provideruitvoer van #4646 beschikbaar: replay van de getoonde kale vorm.
    env, data = ahold_replay()
    with patch(__name__ + ".bron", return_value=env.snapshot):
        effect, snapshot = voorbereid(app_runtime, test_database_url)
    profiel = env.store.profiel.return_value
    with app_runtime.dossier() as dossier:
        dossier.analytics.bewaar_profiel(profiel)
        snapshotwaarden = snapshot_invoer(dossier, snapshot)
    for scenario in cast(list[Document], data["scenarios"]):
        for jaar in cast(list[Document], cast(Document, scenario["waarde"])["jaren"]):
            jaar["dividendvloer"] = {"waarde": "1.20", "eenheid": "bedrag_per_aandeel"}
    interval: Document = {"ondergrens": "0.01", "bovengrens": "0.30"}
    fout = deepcopy(data)
    fout["k_e_zoekinterval"] = interval
    reden = "Analistenaanname: ruime band rond de kapitaalkosten uit het snapshot."
    data["k_e_zoekinterval"] = {"waarde": interval, "reden": reden}

    schrijver = IntervalSchrijver(app_runtime, effect, [data if pad == "geldig" else fout])
    app_runtime.adviesschrijver = schrijver
    client = _client(app_runtime)
    path = f"/api/v1/securities/{effect}/eerste-analyse"
    assert client.post(path, headers=_HEADERS).status_code == 202
    opdracht = client.get(path, headers=_HEADERS).json()["opdracht"]
    assert len(schrijver.vragen) == 3
    with app_runtime.dossier() as dossier:
        runs = dossier.analytics.voor_effect(effect)
        if pad == "fout":
            assert opdracht["status"] == "mislukt" and opdracht["run_id"] is None
            assert opdracht["reden"] == "k_e_zoekinterval vereist een waarde met een reden"
            assert runs == ()
            print("Kale intervalvorm: drie weigeringen vóór opslag, nul runs.")
            return
        assert opdracht["status"] == "gereed" and len(runs) == 1
        run = runs[0]
        assert dossier.analytics.herhaal(run.id) == ()
    detail = client.get(f"/api/v1/securities/{effect}/analyses/{run.id}", headers=_HEADERS)
    assert detail.status_code == 200
    gelezen = detail.json()
    scenarios = gelezen["scenarios"]
    assert {s["rol"] for s in scenarios} == {
        "negatief",
        "bescheiden tegenvaller",
        "basis",
        "positief",
    }
    gewichten = [Decimal(s["gewicht"]) for s in scenarios]
    assert sum(gewichten) == 1 and len(set(gewichten)) > 1
    redenen = {r["reden"] for r in gelezen["aannameredenen"]}
    for scenario in cast(list[Document], data["scenarios"]):
        assert scenario["reden"] in redenen
        assert cast(Document, cast(Document, scenario["waarde"])["gewicht"])["reden"] in redenen
        if cast(Document, scenario["waarde"])["rol"] == "basis":
            jaar = cast(list[Document], cast(Document, scenario["waarde"])["jaren"])[0]
            assert {
                "aannamepad": {"scenario": "basis", "aanname": "ebitmarge", "jaar": 2026},
                "reden": cast(Document, jaar["ebitmarge"])["reden"],
            } in gelezen["aannameredenen"]
    assert gelezen["k_e_zoekinterval"] == interval
    assert gelezen["k_e_zoekinterval_bron"] == {"reden": reden}
    omslag = gelezen["omslag_k_e"]
    assert omslag["waarde"] is not None and omslag["status"] == "geblokkeerd"
    assert any("buffertekort" in r for r in omslag["redenen"])
    _toets_gewogen_omslag(run, snapshotwaarden, profiel)


@pytest.mark.parametrize("pad", ["fout", "herstel", "tekort"])
def test_dividendschaal_via_api_en_opslag(
    app_runtime: Runtime, test_database_url: str, pad: str
) -> None:
    env, data = grootbedrijf()
    with patch(__name__ + ".bron", return_value=env.snapshot):
        effect, snapshot = voorbereid(app_runtime, test_database_url)
    fout = deepcopy(data)
    for scenario in cast(list[Document], fout["scenarios"]):
        for jaar in cast(list[Document], cast(Document, scenario["waarde"])["jaren"]):
            jaar["dividendvloer"] = {"waarde": 1000000000, "eenheid": "bedrag_per_aandeel"}
    if pad == "tekort":
        for scenario in cast(list[Document], data["scenarios"]):
            for jaar in cast(list[Document], cast(Document, scenario["waarde"])["jaren"]):
                jaar["dividendvloer"] = {"waarde": "7", "eenheid": "bedrag_per_aandeel"}
    schrijver = Schrijver(
        leveringen=[fout] if pad == "fout" else [fout, wijzigingen(), dividendwijzigingen(data)]
    )
    app_runtime.adviesschrijver = schrijver
    client = _client(app_runtime)
    path = f"/api/v1/securities/{effect}/eerste-analyse"
    assert client.post(path, headers=_HEADERS).status_code == 202
    opdracht = client.get(path, headers=_HEADERS).json()["opdracht"]
    assert len(schrijver.vragen) == 3
    with app_runtime.dossier() as dossier:
        runs = dossier.analytics.voor_effect(effect)
        assert dossier.evidence.snapshot(snapshot.company_id, snapshot.id) == snapshot
        if pad == "fout":
            assert opdracht["status"] == "mislukt" and opdracht["run_id"] is None
            assert "bedrag_per_aandeel" in opdracht["reden"]
            assert runs == ()
            return
        assert opdracht["status"] == "gereed" and len(runs) == 1
        run = runs[0]
        assert opdracht["run_id"] == str(run.id)
        assert dossier.analytics.herhaal(run.id) == ()
        scenarios = cast(list[Document], run.uitvoer["scenarios"])
        for scenario in scenarios:
            liquiditeit = cast(list[Document], scenario["liquiditeit"])
            assert len(liquiditeit) == 6
            if pad == "tekort":
                assert liquiditeit[1]["soort"] == "financieringstekort"
                assert liquiditeit[1]["tekort"] == Decimal(872872012)
            else:
                assert all(p["soort"] == "toereikend" for p in liquiditeit)
    detail = client.get(f"/api/v1/securities/{effect}/analyses/{run.id}", headers=_HEADERS)
    assert detail.status_code == 200 and len(detail.json()["scenarios"]) == 4
    if pad == "tekort":
        basis_json = next(s for s in detail.json()["scenarios"] if s["rol"] == "basis")
        assert any(
            "financieringstekort van 872872012" in reden for reden in basis_json["irr"]["redenen"]
        )
    else:
        assert detail.json()["samenvatting"]["irr"]["waarde"] is not None


@pytest.mark.parametrize("weigeringen", [0, 3])
def test_api_toegang_opslag_en_herstel(
    app_runtime: Runtime, test_database_url: str, weigeringen: int
) -> None:
    effect, snapshot = voorbereid(app_runtime, test_database_url)
    client = _client(app_runtime)
    schrijver = Schrijver(weigeringen)
    app_runtime.adviesschrijver = schrijver
    path = f"/api/v1/securities/{effect}/eerste-analyse"
    assert client.get(path).status_code == 401
    assert client.post(path).status_code == 403
    assert client.post(path, headers={"Authorization": "Bearer fout"}).status_code == 403
    assert client.get(path, headers=_HEADERS).json()["opdracht"] is None
    response = client.post(path, headers=_HEADERS)
    assert response.status_code == 202, response.text
    assert response.json()["status"] == "bezig"
    assert response.json()["snapshot_id"] == str(snapshot.id)
    assert response.json()["peildatum"] == snapshot.reference_date.isoformat()
    stand = client.get(path, headers=_HEADERS).json()
    opdracht = stand["opdracht"]
    assert opdracht["cli_versie"] == "test-cli" and opdracht["model"] == "testmodel"
    with app_runtime.dossier() as dossier:
        runs = dossier.analytics.voor_effect(effect)
        assert dossier.evidence.snapshot(snapshot.company_id, snapshot.id) == snapshot
    if weigeringen == 3:
        assert opdracht["status"] == "mislukt" and runs == ()
        assert "opening.cash" in opdracht["reden"] and "opening.omzet" in opdracht["reden"]
        schrijver.weigeringen = 0
        assert client.post(path, headers=_HEADERS).status_code == 202
        assert client.get(path, headers=_HEADERS).json()["opdracht"]["status"] == "gereed"
    else:
        assert opdracht["status"] == "gereed" and len(runs) == 1, opdracht
        run = runs[0]
        assert opdracht["run_id"] == str(run.id)
        detail = client.get(f"/api/v1/securities/{effect}/analyses/{run.id}", headers=_HEADERS)
        assert detail.status_code == 200, detail.text
        assert len(detail.json()["scenarios"]) == 4
        assert "gemotiveerd groeipad" in detail.text and "Proefrapport, passage 1" in detail.text
        assert {
            "aannamepad": {
                "scenario": "basis",
                "aanname": "ebitmarge",
                "jaar": snapshot.reference_date.year,
            },
            "reden": DRAGENDE_REDEN,
        } in detail.json()["aannameredenen"]
        assert client.post(path, headers=_HEADERS).status_code == 422
        with app_runtime.dossier() as dossier:
            assert dossier.analytics.herhaal(run.id) == ()


def test_start_noemt_peildatum_van_nieuwer_snapshot_uit_ander_tabblad(
    app_runtime: Runtime, test_database_url: str
) -> None:
    effect, snapshot = voorbereid(app_runtime, test_database_url)
    client = _client(app_runtime)
    app_runtime.adviesschrijver = Schrijver(3)
    path = f"/api/v1/securities/{effect}/eerste-analyse"
    assert client.post(path, headers=_HEADERS).status_code == 202
    # De kaart las de mislukte opdracht; daarna slaat een ander tabblad een nieuwer snapshot op.
    gelezen = client.get(path, headers=_HEADERS).json()
    assert gelezen["opdracht"]["status"] == "mislukt"
    assert gelezen["peildatum"] == snapshot.reference_date.isoformat()
    nieuw = replace(
        snapshot,
        id=uuid4(),
        reference_date=snapshot.reference_date + timedelta(days=1),
        recorded_at=snapshot.recorded_at + timedelta(minutes=1),
    )
    engine = create_engine(test_database_url)
    try:
        with Session(engine) as session, session.begin():
            nieuw = PostgresEvidenceStore(session).add_snapshot(nieuw).snapshot
    finally:
        engine.dispose()
    # Opnieuw opstellen kiest het nieuwe snapshot; het antwoord noemt zijn peildatum direct,
    # zonder dat de kaart eerst de stand opnieuw leest.
    antwoord = client.post(path, headers=_HEADERS).json()
    assert antwoord["snapshot_id"] == str(nieuw.id)
    assert antwoord["peildatum"] == nieuw.reference_date.isoformat() != gelezen["peildatum"]
    assert antwoord["status"] == "bezig"


def test_opslagfout_rolt_run_terug(app_runtime: Runtime, test_database_url: str) -> None:
    effect, _ = voorbereid(app_runtime, test_database_url)
    app_runtime.adviesschrijver = Schrijver()
    client = _client(app_runtime)
    path = f"/api/v1/securities/{effect}/eerste-analyse"

    origineel = PostgresEersteAnalyses.bewaar

    def faal(self: PostgresEersteAnalyses, opdracht: EersteAnalyseOpdracht) -> None:
        if opdracht.status == "gereed":
            raise RuntimeError("Opslagfout")
        origineel(self, opdracht)

    with patch.object(PostgresEersteAnalyses, "bewaar", faal):
        assert client.post(path, headers=_HEADERS).status_code == 202
    assert client.get(path, headers=_HEADERS).json()["opdracht"]["status"] == "mislukt"
    with app_runtime.dossier() as dossier:
        assert dossier.analytics.voor_effect(effect) == ()


@pytest.mark.parametrize("opstartherstel_mislukt", [False, True])
def test_onderbroken_opdracht_na_herstart_opnieuw_een_run(
    app_runtime: Runtime,
    test_database_url: str,
    tmp_path: Path,
    opstartherstel_mislukt: bool,
) -> None:
    effect, snapshot = voorbereid(app_runtime, test_database_url)
    ander_effect, _ = voorbereid(app_runtime, test_database_url, ASML)
    path = f"/api/v1/securities/{effect}/eerste-analyse"
    # Het oude proces valt weg nadat de POST committe, vóór de achtergrondtaak.
    with _client(app_runtime) as oud, patch.object(eerste_analyse, "uitvoer", return_value=None):
        response = oud.post(path, headers=_HEADERS)
        assert response.status_code == 202
        onderbroken = response.json()
        assert oud.get(path, headers=_HEADERS).json()["opdracht"]["status"] == "bezig"

    nieuw = Runtime(Settings(database_url=_app_url(test_database_url), documents_dir=tmp_path))
    schrijver = Schrijver()
    nieuw.adviesschrijver = schrijver
    origineel = PostgresEersteAnalyses.onderbreek

    def herstel(self: PostgresEersteAnalyses, gestart_voor: datetime) -> int:
        aantal = origineel(self, gestart_voor)
        if opstartherstel_mislukt:
            raise OperationalError("UPDATE", {}, ConnectionRefusedError())
        return aantal

    with patch.object(PostgresEersteAnalyses, "onderbreek", herstel), _client(nieuw) as herstart:
        if opstartherstel_mislukt:
            # De mislukte hersteltransactie rolde terug. Nieuwe opdrachten horen
            # bij dit proces en moeten ook bij de volgende herstelpoging bezig blijven.
            with nieuw.dossier() as dossier:
                assert dossier.eerste_analyses is not None
                bewaard = dossier.eerste_analyses.laatste(effect)
                assert bewaard is not None and bewaard.status == "bezig"
        actueel = eerste_analyse.start(nieuw.dossier, ander_effect, "codex")
        opstartherstel_mislukt = False
        opdracht = herstart.get(path, headers=_HEADERS).json()["opdracht"]
        assert opdracht["id"] == onderbroken["id"]
        assert opdracht["snapshot_id"] == str(snapshot.id)
        assert opdracht["status"] == "mislukt" and opdracht["run_id"] is None
        assert "herstart" in opdracht["reden"] and "Opnieuw opstellen" in opdracht["reden"]
        assert schrijver.vragen == []
        with nieuw.dossier() as dossier:
            assert dossier.analytics.voor_effect(effect) == ()
            assert dossier.eerste_analyses is not None
            assert dossier.eerste_analyses.laatste(ander_effect) == actueel
        response = herstart.post(path, headers=_HEADERS)
        assert response.status_code == 202
        assert response.json()["id"] != onderbroken["id"]
        klaar = herstart.get(path, headers=_HEADERS).json()["opdracht"]
        assert klaar["status"] == "gereed" and klaar["reden"] is None
        assert len(schrijver.vragen) == 1
        with nieuw.dossier() as dossier:
            (run,) = dossier.analytics.voor_effect(effect)
            assert klaar["run_id"] == str(run.id) and run.snapshot_id == snapshot.id
            assert dossier.analytics.herhaal(run.id) == ()
        assert herstart.post(path, headers=_HEADERS).status_code == 422

    with _client(nieuw) as nogmaals:
        assert nogmaals.get(path, headers=_HEADERS).json()["opdracht"] == klaar
        assert len(schrijver.vragen) == 1
