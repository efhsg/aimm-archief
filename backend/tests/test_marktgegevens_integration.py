"""Eerste analyse: echte document-, extractie-, waarneming-, snapshot- en runopslag."""

import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from threading import Event
from time import monotonic
from typing import Any, cast
from unittest.mock import patch
from uuid import UUID

import pytest
from sqlalchemy import text
from test_document_url_integration import FakeWeb
from test_eerste_analyse import dividendwijzigingen, grootbedrijf
from test_eerste_analyse_integration import Schrijver
from test_evidence_integration import FakeEodhd
from test_evidence_normalization import fundamentals_payload
from test_market_integration import NOW, P, base, runtime, security, snapshot
from test_security_identity import AHOLD, ASML
from test_waarneming_integration import _HEADERS, _KEY, _calendar, _client, _upload

from aimm.application import marktgegevens, use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.evidence import Evidence
from aimm.evidence.contracts import HeadlessReading
from aimm.lokale_tijd import LOKALE_ZONE
from aimm.normalization.catalog import MARKET_CONCEPTS
from aimm.securities.contracts import ListingInput, ProviderIdentifierInput
from aimm.sources.adapters.eodhd import EodhdClient

__all__ = ("runtime",)
pytestmark = pytest.mark.integration
WAARDEN = {
    "risicovrije_rente": "0.035",
    "erp": "0.0463",
    "wettelijk_belastingtarief": "0.258",
    "ongeleverde_sectorbeta": "0.65",
}
BRONGETAL = WAARDEN | {"wettelijk_belastingtarief": "25,8%"}
BRONCONTEXT = {
    "wettelijk_belastingtarief": "Vpb-tarief 2e schijf 25,8% 25,8%",
    "ongeleverde_sectorbeta": "Retail (Grocery and Food)",
}
BRONNEN = Path(__file__).parent / "fixtures" / "market-sources"


def importeer(runtime: Runtime, effect: UUID, omzet: str, currency: str = "EUR") -> None:
    """Fundamentals in `currency`: de rekenvaluta van het dossier (besluit valuta, punt 2)."""
    payload = fundamentals_payload(["2025-12-28"], ["2026-09-27"])
    for section in payload["Financials"].values():
        section["currency_symbol"] = currency
        for period in ("yearly", "quarterly"):
            for row in section[period].values():
                row["currency_symbol"] = currency
    payload["General"] |= {
        "CountryName": "USA",
        "AddressData": {"Country": "Netherlands"},
        "Sector": "Retail",
    }
    payload["Financials"]["Income_Statement"]["yearly"]["2025-12-28"]["totalRevenue"] = omzet
    payload["Financials"]["Balance_Sheet"]["yearly"]["2025-12-28"]["shortLongTermDebtTotal"] = (
        "18403000000"
    )
    result = use_cases.import_eodhd(
        runtime.securities,
        runtime.normalization,
        runtime.import_lock,
        EodhdClient(
            "synthetisch", "http://eodhd.test/api", lambda _: (200, json.dumps(payload).encode())
        ),
        security_id=effect,
        dataset="fundamentals",
        force=True,
        now=NOW,
    )
    assert result.record is not None
    assert result.record.outcome == "published"


class MarktZoeker:
    provider = "codex"

    def __init__(self) -> None:
        self.vragen: list[dict[str, Any]] = []
        self.publicatiedagen: dict[str, date] = {}

    def read_json(self, schema: dict[str, object], text: str) -> HeadlessReading:
        context = json.loads(text.split("\n", 1)[1])
        self.vragen.append(context)
        antwoord = HeadlessReading(
            {
                "waarden": [
                    {
                        "begrip": c["begrip"],
                        "waarde": WAARDEN[c["begrip"]],
                        "publicatiedag": self.publicatiedagen.get(
                            c["begrip"],
                            date.fromisoformat(context["P_uiterste_publicatiedag"])
                            - timedelta(days=1),
                        ).isoformat(),
                        "bron_url": "https://bron.example/" + c["begrip"],
                        "brongetal": BRONGETAL[c["begrip"]],
                        "broncontext": c["begrip"]
                        if c["begrip"] == "risicovrije_rente" and c["valuta"] not in (None, "EUR")
                        else BRONCONTEXT.get(
                            c["begrip"], c["begrip"] + ": " + WAARDEN[c["begrip"]]
                        ),
                        "kolom": "Unlevered beta"
                        if c["begrip"] == "ongeleverde_sectorbeta"
                        else None,
                        "omzetting": "procent_naar_fractie"
                        if c["begrip"] == "wettelijk_belastingtarief"
                        else "geen",
                        "reden": "Synthetische bron: STOXX Europe 600; sector Retail; fractie.",
                    }
                    for c in context["begrippen"]
                ]
            },
            "test-zoek-cli",
            "test-zoekmodel",
        )
        return antwoord


@pytest.mark.parametrize(
    "lokaal,fout,notering",
    [
        (False, False, "standaard"),
        (False, False, "nasdaq"),
        (True, False, "historisch"),
        (False, True, "historisch"),
    ],
)
def test_import_bewijs_snapshot_en_eerste_analyse(  # noqa: PLR0912, PLR0915 — één keten met bron- en snapshotbewijs
    runtime: Runtime, lokaal: bool, fout: bool, notering: str
) -> None:
    day = NOW.date()
    currency = "USD" if notering == "nasdaq" else "EUR"
    if notering == "historisch":
        effect = security(runtime, AHOLD, "AANVULLEN", currency)
    else:
        effect = use_cases.create_security(
            runtime.securities,
            replace(
                ASML if notering == "nasdaq" else AHOLD,
                listings=(
                    ListingInput(
                        "XNAS" if notering == "nasdaq" else "XAMS",
                        "ASML" if notering == "nasdaq" else "AD",
                        currency,
                        Decimal(1),
                        (
                            ProviderIdentifierInput(
                                "eodhd", "ASML.US" if notering == "nasdaq" else "AD.AS", NOW.date()
                            ),
                        ),
                    ),
                ),
            ),
        ).id
        fake = FakeEodhd()
        fake.answers["eod"] = (
            200,
            json.dumps([{"date": day.isoformat(), "close": "12.34"}]).encode(),
        )
        use_cases.import_eodhd(
            runtime.securities,
            runtime.normalization,
            runtime.import_lock,
            EodhdClient("synthetisch", "http://eodhd.test/api", fake),
            security_id=effect,
            dataset="eod",
            force=True,
            now=NOW,
        )
    _calendar(runtime, effect, currency=currency)
    importeer(runtime, effect, "1000", currency)
    client = _client(runtime)
    if lokaal:
        ander = security(runtime, ASML, "GEDEELD", "EUR")
        for concept in MARKET_CONCEPTS[:2]:
            doc = client.post(
                base(ander) + "/documents",
                params={
                    "filename": concept.key + ".txt",
                    "source_type": "statistiek",
                },
                content=(concept.key + " " + WAARDEN[concept.key]).encode(),
                headers=_HEADERS | {"Content-Type": "text/plain"},
            )
            assert doc.status_code == 201, doc.text
            observed = client.post(
                base(ander) + "/observations",
                headers=_HEADERS,
                json={
                    "concept": concept.key,
                    "period": day.isoformat(),
                    "value": WAARDEN[concept.key],
                    "document_id": doc.json()["id"],
                    "position": 1,
                    "reason": "Gedeelde EUR-bron.",
                },
            )
            assert observed.status_code == 201, observed.text
    oud = use_cases.make_snapshot(
        runtime.securities, runtime.normalization, effect, day, NOW
    ).snapshot
    importeer(runtime, effect, "92352000000", currency)
    web = FakeWeb()
    for begrip, waarde in WAARDEN.items():
        if not fout and begrip in BRONCONTEXT:
            suffix = "beta.html" if begrip == "ongeleverde_sectorbeta" else "belasting.txt"
            web.serve(
                "https://bron.example/" + begrip,
                (BRONNEN / suffix).read_bytes(),
                "text/html" if suffix.endswith("html") else "text/plain",
            )
            continue
        text = "Geen getallen" if fout else f"{begrip}: {waarde}"
        if not fout and begrip == "risicovrije_rente" and currency == "USD":
            text = f"#{day - timedelta(days=1)}| {waarde}"
        web.serve("https://bron.example/" + begrip, f"<h1>Bron</h1><p>{text}</p>".encode())
    zoeker = MarktZoeker()
    runtime.marktbronnen = replace(runtime.marktbronnen, web=web, zoeker=zoeker)
    _, data = grootbedrijf()
    data = json.loads(json.dumps(data).replace(P.isoformat(), day.isoformat()))
    leveringen = [data]
    if fout:
        # Het oude snapshot heeft omzet 1.000 bij 881 miljoen aandelen. Behoud
        # de schaalcontrole en laat de herstelbeurt het onmogelijke dividend weghalen.
        _, herstel = grootbedrijf()
        for scenario in cast(list[dict[str, Any]], herstel["scenarios"]):
            for jaar in scenario["waarde"]["jaren"]:
                jaar["dividendvloer"] = {"waarde": 0, "eenheid": "bedrag_per_aandeel"}
        leveringen.append(dividendwijzigingen(herstel))
    schrijver = Schrijver(leveringen=leveringen)
    runtime.adviesschrijver = schrijver
    importpath = base(effect) + "/marktimports"
    assert client.post(importpath, headers=_HEADERS).status_code == 202
    taak = client.get(importpath, headers=_HEADERS).json()["taak"]
    path = base(effect) + "/eerste-analyse"

    if fout:
        assert taak["status"] == "mislukt"
        namen = [
            "Risicovrije rente",
            "Aandelenrisicopremie",
            "Wettelijk belastingtarief",
            "Ongeleverde sectorbèta zonder kascorrectie",
        ]
        assert all(f"{naam}: Geen passage met het brongetal" in taak["reden"] for naam in namen)
        assert client.post(path, headers=_HEADERS).status_code == 202
        opdracht = client.get(path, headers=_HEADERS).json()["opdracht"]
        assert opdracht["status"] == "gereed", opdracht
        detailpad = base(effect) + "/analyses/" + opdracht["run_id"]
        analyse = client.get(detailpad, headers=_HEADERS).json()
        assert (
            "Geen oordeel" in analyse["geen_oordeel"] and "erp ontbreekt" in analyse["geen_oordeel"]
        )
        assert analyse["eigenvermogenskosten"] is None
        assert analyse["aanbevelingsopdracht"] is None
        pdf = client.get(detailpad + "/rapport.pdf", headers=_HEADERS)
        assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF-")
        assert len(zoeker.vragen) == 3 and schrijver.vragen
        gevraagd = json.loads(schrijver.vragen[0].rsplit("\n", 1)[1])["gevraagde_invoer"]
        assert {
            "risicovrije_rente",
            "erp",
            "wettelijk_belastingtarief",
            "ongeleverde_sectorbeta",
        } <= gevraagd.keys()
        assert len(client.get(base(effect) + "/analyses", headers=_HEADERS).json()) == 1
        with runtime.dossier() as dossier:
            assert len(dossier.evidence.snapshots(oud.company_id)) == 1
        return
    assert taak["status"] == "geslaagd", taak
    with runtime.dossier() as dossier:
        assert len(dossier.evidence.snapshots(oud.company_id)) == 1
    nieuw_snapshot = use_cases.make_snapshot(
        runtime.securities, runtime.normalization, effect, day, datetime.now(UTC)
    ).snapshot
    urls_voor, zoekvragen_voor = list(web.calls), list(zoeker.vragen)
    assert client.post(path, headers=_HEADERS).status_code == 202
    opdracht = client.get(path, headers=_HEADERS).json()["opdracht"]
    assert opdracht["status"] == "gereed", opdracht["reden"]
    assert opdracht["snapshot_id"] == str(nieuw_snapshot.id)
    assert web.calls == urls_voor and zoeker.vragen == zoekvragen_voor
    status = client.get(importpath, headers=_HEADERS).json()
    assert status["begrippen"] == status["feiten"] == 4
    volgende = client.post(importpath, headers=_HEADERS).json()
    assert volgende["status"] == "actueel" and volgende["id"] != taak["id"]
    assert client.get(importpath + "/" + taak["id"], headers=_HEADERS).json() == taak
    latest = client.get(importpath, headers=_HEADERS).json()
    assert latest["taak"] == volgende and latest["begrippen"] == latest["feiten"] == 4

    assert len(schrijver.vragen) == len(zoeker.vragen) == 1
    for concept in zoeker.vragen[0]["begrippen"]:
        if concept["begrip"] == "wettelijk_belastingtarief":
            assert concept["land_van_vestiging"] == "Netherlands"
        elif concept["begrip"] in {"risicovrije_rente", "erp"}:
            assert concept["valuta"] == currency
    assert len(web.calls) == (2 if lokaal else 4)
    with runtime.dossier() as dossier:
        run = dossier.analytics.voor_effect(effect)[0]
        nieuw = dossier.evidence.snapshot(oud.company_id, run.snapshot_id)
        assert nieuw.reference_date == day
        assert nieuw.analysis and oud.analysis
        assert nieuw.analysis.listing_id == oud.analysis.listing_id
        assert str(nieuw.id) == opdracht["snapshot_id"] and nieuw.id != oud.id
        assert dossier.evidence.snapshot(oud.company_id, oud.id) == oud
        assert next(v.value for v in nieuw.values if v.concept == "netto_omzet") == Decimal(
            "92352000000"
        )
        for value in (v for v in nieuw.values if v.concept in WAARDEN):
            assert value.value == Decimal(WAARDEN[value.concept])
            source = value.sources[0]
            document = next(
                d
                for d in dossier.evidence.snapshot_documents(oud.company_id, nieuw.id)
                if d.id == source.document_id
            )
            assert document.extraction is not None
            assert document.extraction.status == "gereed"
            # Spec 34: een documentbron is beschikbaar op published_on, anders op haar
            # lokale toevoegdatum.
            gepubliceerd = min(
                (o.published_on for o in document.origins if o.published_on), default=None
            )
            assert source.available_on == (
                gepubliceerd or document.added_at.astimezone(LOKALE_ZONE).date()
            )
            if not lokaal or value.concept not in {c.key for c in MARKET_CONCEPTS[:2]}:
                assert document.source_type == "statistiek"
                assert document.origins[0].requested_url.startswith("https://")
            assert source.position is not None and value.on_date is not None
            passage = dossier.evidence.passage(document.security_id, document.id, source.position)
            assert BRONGETAL[value.concept] in passage.text and value.on_date <= day
            if value.concept == "ongeleverde_sectorbeta":
                # De tabel is één passage, één rij per regel (documentketen 3).
                assert passage.position == 1
                assert "\nRetail (Grocery and Food) | 215 |" in passage.text
            if value.concept == "wettelijk_belastingtarief":
                assert "Vpb-tarief 2e schijf" in passage.text and "200.000" in passage.text
            if value.concept in {"risicovrije_rente", "erp"}:
                assert value.currency == currency
        assert dossier.analytics.herhaal(run.id) == ()
        observations = [
            o for o in dossier.evidence.manual_observations(oud.company_id) if o.concept in WAARDEN
        ]
        assert len(observations) == (2 if lokaal else 4)
        for observation in observations:
            assert observation.value == Decimal(WAARDEN[observation.concept])
            if observation.concept in BRONCONTEXT:
                assert observation.reason.startswith("Synthetische bron:")
                assert "Broncontext: " + BRONCONTEXT[observation.concept] in observation.reason


@pytest.mark.parametrize("ouderdom, verouderd", [(50, True), (20, False)])
def test_usd_rente_vernieuwen_met_behoud_van_snapshotwaarde(
    runtime: Runtime, ouderdom: int, verouderd: bool
) -> None:
    effect = security(runtime, AHOLD, "RENTE", "USD")
    client = _client(runtime)
    pad = base(effect)
    rente = "risicovrije_rente"
    bron = _upload(client, effect)
    publicatiedag = NOW.date() - timedelta(days=ouderdom)
    for begrip, waarde in WAARDEN.items():
        response = client.post(
            pad + "/observations",
            headers=_HEADERS,
            json={
                "concept": begrip,
                "period": (publicatiedag if begrip == rente else NOW.date()).isoformat(),
                "value": waarde,
                "document_id": bron,
                "position": 1,
                "reason": "Bestaande bron voor de proef.",
            },
        )
        assert response.status_code == 201, response.text

    nieuwere_datum = NOW.date() - timedelta(days=1)
    url = "https://bron.example/" + rente
    web = FakeWeb()
    web.serve(url, f"#{publicatiedag}| 0.035\n#{nieuwere_datum}| 0.036".encode(), "text/plain")
    zoeker = MarktZoeker()
    runtime.marktbronnen = replace(runtime.marktbronnen, web=web, zoeker=zoeker)
    taak = client.post(pad + "/marktimports", headers=_HEADERS).json()
    assert taak["status"] == ("bezig" if verouderd else "actueel")
    assert len(zoeker.vragen) == int(verouderd)
    for vraag in zoeker.vragen:
        assert [c["begrip"] for c in vraag["begrippen"]] == [rente]

    opgeslagen = snapshot(client, effect, NOW.date())
    [waarde] = [v for v in opgeslagen["values"] if v["concept"] == rente]
    assert waarde["on_date"] == publicatiedag.isoformat()
    assert Decimal(waarde["value"]) == Decimal(WAARDEN[rente])
    [dekking] = [v for v in opgeslagen["completeness"] if v["concept"] == rente]
    assert dekking["status"] == "beschikbaar"
    melding = f"Waarneming van {publicatiedag:%d-%m-%Y} verouderd. Grens 45 dagen."
    assert dekking["reasons"] == ([melding] if verouderd else [])
    activiteit = client.get(pad + "/activiteit", headers=_HEADERS).json()
    [markt] = [t for t in activiteit["taken"] if t["soort"] == "Marktgegevens aanvullen"]
    if verouderd:
        assert melding in markt["gevolg"] and "ontbre" not in markt["gevolg"]
        assert web.calls == [url]
        assert markt["status"] == "klaar" and not markt["reden"]
        stand = client.get(pad + "/marktimports", headers=_HEADERS).json()
        assert stand["taak"]["status"] == "actueel" and stand["verouderd"]
        html = (
            f"<table><tr><th>Instruments</th><th>{publicatiedag:%Y<br>%b<br>%d}</th>"
            f"<th>{nieuwere_datum:%Y<br>%b<br>%d}</th></tr>"
            f"<tr><td>{rente}</td><td>0.036</td><td>0.035</td></tr></table>"
        )
        web.serve(url, html.encode())
        client.post(pad + "/marktimports", headers=_HEADERS).raise_for_status()
        assert client.get(pad + "/marktimports", headers=_HEADERS).json()["taak"]["status"] == (
            "geslaagd"
        )
        vernieuwd = snapshot(client, effect, NOW.date())
        [waarde] = [v for v in vernieuwd["values"] if v["concept"] == rente]
        assert waarde["on_date"] == (NOW.date() - timedelta(days=1)).isoformat()
        assert (
            client.get(pad + "/snapshots/" + opgeslagen["id"], headers=_HEADERS).json()
            == opgeslagen
        )


def test_taak_dubbele_start_herstart_en_toegang(runtime: Runtime) -> None:
    effect = security(runtime, AHOLD, "TAAK", "EUR")
    path = base(effect) + "/marktimports"
    with _client(runtime) as client, patch.object(marktgegevens, "uitvoer") as werk:
        assert client.post(path).status_code == 401
        assert client.get(path).status_code == 401
        assert client.post(path, headers={"Authorization": "Bearer onjuist"}).status_code == 401
        unlocked = client.post(
            "/api/v1/auth/unlock",
            json={"key": _KEY},
            headers={"Origin": "http://aimm-test.localhost"},
        )
        assert unlocked.status_code == 204
        assert client.post(path, headers={"Origin": "https://vreemd.example"}).status_code == 403
        werk.assert_not_called()
        first = client.post(path, headers=_HEADERS)
        second = client.post(path, headers=_HEADERS)
        assert first.status_code == second.status_code == 202
        assert first.json()["id"] == second.json()["id"]
        assert werk.call_count == 1
        assert client.get(path, headers=_HEADERS).json()["taak"]["status"] == "bezig"
    with _client(runtime) as client, patch.object(marktgegevens, "uitvoer"):
        taak = client.get(path, headers=_HEADERS).json()["taak"]
        assert taak["id"] == first.json()["id"]
        assert taak["status"] == "mislukt" and "herstart" in taak["reden"]
        taskpath = path + "/" + taak["id"]
        assert client.get(taskpath).status_code == 401
        assert client.get(taskpath, headers={"Authorization": "Bearer onjuist"}).status_code == 401
        # Ook na een volgende start en API-herstart blijft de oude eindstatus bewaard.
        nieuwe = client.post(path, headers=_HEADERS).json()
        assert nieuwe["status"] == "bezig" and nieuwe["id"] != taak["id"]
        assert client.get(path, headers=_HEADERS).json()["taak"] == nieuwe
        assert client.get(taskpath, headers=_HEADERS).json() == taak
        ander = security(runtime, ASML, "ANDER", "EUR")
        assert (
            client.get(base(ander) + "/marktimports/" + taak["id"], headers=_HEADERS).status_code
            == 404
        )
    with _client(runtime) as client:
        assert client.get(taskpath, headers=_HEADERS).json() == taak


def test_import_zonder_fundamentals_of_sleutel(runtime: Runtime) -> None:
    effect = security(runtime, AHOLD, "ZONDER", "EUR")
    zoeker = MarktZoeker()
    web = FakeWeb()
    for key in WAARDEN:
        text = BRONCONTEXT.get(key, key) + ": " + BRONGETAL[key]
        web.serve("https://bron.example/" + key, text.encode(), "text/plain")
    runtime.marktbronnen = replace(runtime.marktbronnen, zoeker=zoeker, web=web)
    publicatiedag = NOW.date() - timedelta(days=280)
    zoeker.publicatiedagen = {"risicovrije_rente": publicatiedag, "erp": publicatiedag}
    assert runtime.importer is None
    with _client(runtime) as client:
        path = base(effect) + "/marktimports"
        assert client.post(path, headers=_HEADERS).status_code == 202
        state = client.get(path, headers=_HEADERS).json()
        assert state["taak"]["status"] == "geslaagd", state
        assert state["begrippen"] == state["feiten"] == 4
        assert state["verouderd"]
        activiteit = client.get(base(effect) + "/activiteit", headers=_HEADERS).json()
        [markt] = [t for t in activiteit["taken"] if t["soort"] == "Marktgegevens aanvullen"]
        assert markt["status"] == "klaar" and not markt["reden"]
        melding = f"Waarneming van {publicatiedag:%d-%m-%Y} verouderd. Grens 9 maanden."
        for naam in ("Risicovrije rente", "Aandelenrisicopremie"):
            assert f"{naam}. {melding}" in markt["gevolg"]
    assert len(zoeker.vragen) == 1 and len(web.calls) == 4
    assert all(c["land_van_vestiging"] is None for c in zoeker.vragen[0]["begrippen"])


def _wacht_op_marktlock(runtime: Runtime, hervat: Event) -> None:
    deadline = monotonic() + 10
    with runtime._probe_engine.connect() as raw:
        connection = raw.execution_options(isolation_level="AUTOCOMMIT")
        while monotonic() < deadline:
            if connection.scalar(
                text("""
                SELECT EXISTS (
                    SELECT 1 FROM pg_locks
                    WHERE locktype = 'advisory' AND NOT granted
                    AND classid = 1095322957 AND objsubid = 2
                    AND database = (SELECT oid FROM pg_database WHERE datname = current_database())
                )
                """)
            ):
                return
            hervat.wait(0.01)
    pytest.fail("De tweede actie wacht niet op de marktbegriplock")


def _eur_importbasis(
    runtime: Runtime,
) -> tuple[UUID, UUID, marktgegevens.MarktBronnen, FakeWeb]:
    first = security(runtime, AHOLD, "EERSTE", "EUR")
    second = security(runtime, ASML, "TWEEDE", "EUR")
    web = FakeWeb()
    for key in WAARDEN:
        text = BRONCONTEXT.get(key, key) + ": " + BRONGETAL[key]
        web.serve("https://bron.example/" + key, text.encode(), "text/plain")
    bronnen = replace(runtime.marktbronnen, zoeker=MarktZoeker(), web=web)
    for effect in (first, second):
        taak, _ = marktgegevens.start(runtime.dossier, effect)
        marktgegevens.uitvoer(runtime.dossier, taak, bronnen)
        assert marktgegevens.stand(runtime.dossier, effect).begrippen == 4
    with runtime.securities() as securities:
        company = securities.get_security(first).company_id
    with runtime.evidence() as evidence:
        erp = next(o for o in evidence.manual_observations(company) if o.concept == "erp")
    use_cases.withdraw_observation(
        runtime.securities, runtime.evidence, first, erp.id, "Nieuwe import beproeven"
    )
    return first, second, bronnen, web


@pytest.mark.parametrize("pauze", ["zoeken", "vastleggen"])
def test_overlappende_eur_imports_behouden_eerste_erp(  # noqa: PLR0915 — echte overlappende importketen
    runtime: Runtime, monkeypatch: pytest.MonkeyPatch, pauze: str
) -> None:
    first, second, bronnen, web = _eur_importbasis(runtime)
    company = use_cases.get_security(runtime.securities, first).company_id
    if pauze == "rentebron":
        with runtime.evidence() as evidence:
            rente = next(
                o for o in evidence.manual_observations(company) if o.concept == "risicovrije_rente"
            )
        use_cases.withdraw_observation(
            runtime.securities, runtime.evidence, first, rente.id, "Ook rente opnieuw importeren"
        )
    taak1, _ = marktgegevens.start(runtime.dossier, first)
    taak2, _ = marktgegevens.start(runtime.dossier, second)
    wacht, hervat = Event(), Event()
    zoeker = MarktZoeker()
    read_json = zoeker.read_json

    def zoek(schema: dict[str, object], text: str) -> HeadlessReading:
        answer = read_json(schema, text)
        assert [c["begrip"] for c in zoeker.vragen[-1]["begrippen"]] == (
            ["risicovrije_rente", "erp"] if pauze == "rentebron" else ["erp"]
        )
        # Het latere voorstel zou zonder opslagcontrole de eerste ERP verdringen.
        assert answer.output is not None
        waarden = cast(list[dict[str, Any]], cast(dict[str, Any], answer.output)["waarden"])
        next(v for v in waarden if v["begrip"] == "erp")["publicatiedag"] = (
            datetime.now(UTC).date().isoformat()
        )
        if pauze == "zoeken":
            wacht.set()
            assert hervat.wait(15)
        return answer

    monkeypatch.setattr(zoeker, "read_json", zoek)
    record = Evidence.record_market_update

    def leg_vast(self: Evidence, *args: Any) -> Any:
        if args[1] == first and pauze == "vastleggen":
            wacht.set()
            assert hervat.wait(15)
        return record(self, *args)

    monkeypatch.setattr(Evidence, "record_market_update", leg_vast)
    add_document = use_cases.add_document_from_url

    def voeg_bron_toe(*args: Any) -> Any:
        if args[5] == first and pauze == "bronverzoek":
            # De laatste ontbrekend-controle is voorbij, het webverzoek begint hierna.
            wacht.set()
            assert hervat.wait(15)
        return add_document(*args)

    monkeypatch.setattr(use_cases, "add_document_from_url", voeg_bron_toe)
    haal_bron = web.fetch

    def haal_rente(url: str) -> Any:
        if pauze == "rentebron" and url.endswith("/risicovrije_rente"):
            wacht.set()
            assert hervat.wait(15)
        return haal_bron(url)

    # A houdt de scope-lock; bij 'zoeken' pauzeert B nog vóór het verkrijgen ervan.
    eerste_web = FakeWeb()
    monkeypatch.setattr(eerste_web, "fetch", haal_rente)
    taken = [
        (taak1, replace(bronnen, web=eerste_web)),
        (taak2, replace(bronnen, zoeker=zoeker)),
    ]
    if pauze == "zoeken":
        taken.reverse()
    calls = len(web.calls)
    with ThreadPoolExecutor(max_workers=2) as pool:
        holder = pool.submit(marktgegevens.uitvoer, runtime.dossier, *taken[0])
        try:
            assert wacht.wait(15)
            other = pool.submit(marktgegevens.uitvoer, runtime.dossier, *taken[1])
            if pauze == "zoeken":
                other.result(timeout=15)
            else:
                _wacht_op_marktlock(runtime, hervat)
                assert not other.done()
        finally:
            hervat.set()
        holder.result(timeout=15)
        other.result(timeout=15)
    nieuwe_calls = web.calls[calls:]
    assert nieuwe_calls.count("https://bron.example/erp") == 1
    assert len(nieuwe_calls) == (2 if pauze == "rentebron" else 1)
    for effect in (first, second):
        stand = marktgegevens.stand(runtime.dossier, effect)
        assert stand.taak is not None and stand.taak.status == "geslaagd", stand
        assert stand.begrippen == 4
    with runtime.securities() as securities:
        other_company = securities.get_security(second).company_id
    with runtime.evidence() as evidence:
        own = [
            o
            for company_id in (company, other_company)
            for o in evidence.manual_observations(company_id)
            if o.concept == "erp" and not o.withdrawn_at
        ]
        assert len(own) == 1
        if pauze != "rentebron":
            assert own[0].company_id == company
            assert own[0].period_end == taak1.peildatum - timedelta(days=1)
    erp_values = [
        next(
            v
            for v in use_cases.make_snapshot(
                runtime.securities, runtime.normalization, effect, NOW.date(), NOW
            ).snapshot.values
            if v.concept == "erp"
        )
        for effect in (first, second)
    ]
    assert erp_values[0] == erp_values[1]
    assert erp_values[0].value == Decimal(WAARDEN["erp"])
    assert erp_values[0].sources[0].origin == str(own[0].id)


@pytest.mark.parametrize("eerst", ["post", "import"])
def test_post_en_import_delen_eur_lock(  # noqa: PLR0915 — beide volgordes met echte POST en commits
    runtime: Runtime, monkeypatch: pytest.MonkeyPatch, eerst: str
) -> None:
    first, second, bronnen, web = _eur_importbasis(runtime)
    client = _client(runtime)
    document = client.post(
        base(second) + "/documents",
        params={"filename": "handmatige-erp.txt", "source_type": "statistiek"},
        content=b"ERP: 0.0463",
        headers=_HEADERS | {"Content-Type": "text/plain"},
    )
    assert document.status_code == 201, document.text
    body = {
        "concept": "erp",
        "period": NOW.date().isoformat(),
        "value": "0.0463",
        "document_id": document.json()["id"],
        "position": 1,
        "reason": "Handmatig vastgelegd in het andere EUR-dossier.",
    }
    taak, _ = marktgegevens.start(runtime.dossier, first)
    wacht, hervat = Event(), Event()
    company = use_cases.get_security(runtime.securities, second).company_id
    record = Evidence.record_observation

    def leg_vast(self: Evidence, *args: Any) -> Any:
        result = record(self, *args)
        if args[0] == company and eerst == "post":
            # De INSERT is gedaan, de POST-transactie heeft nog niet gecommit.
            wacht.set()
            assert hervat.wait(15)
        return result

    monkeypatch.setattr(Evidence, "record_observation", leg_vast)
    add_document = use_cases.add_document_from_url

    def voeg_bron_toe(*args: Any) -> Any:
        if args[5] == first and eerst == "import":
            # Import houdt de lock na de laatste dekkingscontrole, vóór het webverzoek.
            wacht.set()
            assert hervat.wait(15)
        return add_document(*args)

    monkeypatch.setattr(use_cases, "add_document_from_url", voeg_bron_toe)
    calls = len(web.calls)
    with ThreadPoolExecutor(max_workers=2) as pool:
        if eerst == "post":
            post = pool.submit(
                client.post, base(second) + "/observations", headers=_HEADERS, json=body
            )
        else:
            importing = pool.submit(marktgegevens.uitvoer, runtime.dossier, taak, bronnen)
        try:
            assert wacht.wait(15)
            if eerst == "post":
                importing = pool.submit(marktgegevens.uitvoer, runtime.dossier, taak, bronnen)
            else:
                post = pool.submit(
                    client.post, base(second) + "/observations", headers=_HEADERS, json=body
                )
            _wacht_op_marktlock(runtime, hervat)
            assert not (importing if eerst == "post" else post).done()
        finally:
            hervat.set()
        importing.result(timeout=15)
        response = post.result(timeout=15)
    assert response.status_code == 201, response.text
    assert response.json()["currency"] == "EUR"
    assert web.calls[calls:] == ([] if eerst == "post" else ["https://bron.example/erp"])
    state = marktgegevens.stand(runtime.dossier, first)
    assert state.taak is not None and state.taak.status == "geslaagd", state
    for effect in (first, second):
        assert marktgegevens.stand(runtime.dossier, effect).begrippen == 4
        snapshot = use_cases.make_snapshot(
            runtime.securities, runtime.normalization, effect, NOW.date(), NOW
        ).snapshot
        erp = next(v for v in snapshot.values if v.concept == "erp")
        assert erp.value == Decimal("0.0463")
        assert erp.currency == "EUR"
        assert erp.sources[0].origin == response.json()["id"]


def test_vrijdagkoers_bruikbaar_voor_zaterdagsnapshot(runtime: Runtime) -> None:
    saturday = date(2026, 11, 28)
    friday = saturday - timedelta(days=1)
    effect = use_cases.create_security(
        runtime.securities,
        replace(
            AHOLD,
            listings=(
                ListingInput(
                    "XAMS",
                    "AD",
                    "EUR",
                    Decimal(1),
                    (ProviderIdentifierInput("eodhd", "AD.AS", date(2026, 1, 1)),),
                ),
            ),
        ),
    ).id
    fake = FakeEodhd()
    fake.answers["eod"] = (200, b'[{"date":"2026-11-27","close":"12.34"}]')
    imported = use_cases.import_eodhd(
        runtime.securities,
        runtime.normalization,
        runtime.import_lock,
        EodhdClient("synthetisch", "http://eodhd.test/api", fake),
        security_id=effect,
        dataset="eod",
        force=True,
        now=NOW,
    )
    assert imported.record is not None and imported.record.outcome == "published"
    with runtime.securities() as securities:
        listing = use_cases._source_listings(
            securities.get_security(effect), NOW, strict=False
        ).eodhd
    with runtime.evidence() as evidence:
        warm = evidence.snapshot_close(listing, saturday)
        assert warm is not None and warm[1].trade_date == friday
        assert evidence.snapshot_close(listing, friday + timedelta(days=8)) is None
    snapshot = use_cases.make_snapshot(
        runtime.securities, runtime.normalization, effect, saturday, NOW + timedelta(days=1)
    ).snapshot
    price = next(v for v in snapshot.values if v.concept == "slotkoers")
    assert warm is not None
    assert price.on_date == saturday and price.value == warm[1].close
    assert price.sources[0].on_date == friday
