"""Nieuwe analyse via HTTP (Resultaat 1) met echte PostgreSQL-rechten en zonder netwerk.

Risico's: een variant op een snapshot met een koers van een ander aandeel of in een andere
valuta, opslag bij een weigering, een tweede run bij herhaling en een gewijzigde ouder.
"""

import json
import socket
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, cast
from uuid import UUID, uuid4

import pytest
from legacy_advies_fixture import vooraf_vullen
from test_evidence_integration import FakeEodhd
from test_evidence_normalization import fundamentals_payload
from test_keuze_snapshot_integration import runtime
from test_security_delete_integration import _execute
from test_security_identity import AHOLD, ASML
from test_snapshot_http_integration import _same_company
from test_waarneming_integration import _HEADERS, _KEY, _app_url, _client, _scalar, _security

from aimm.analytics.run_contracts import Document
from aimm.analytics.runs import lees_document
from aimm.application import analysis_read, nieuwe_analyse, use_cases, verwijderen
from aimm.application.adapters.aanbevelingen import PostgresOpdrachten
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.equity_intelligence.contracts import AanbevelingInput
from aimm.evidence.adapters.eodhd import EodhdClient
from aimm.evidence.contracts import Dataset
from aimm.securities.contracts import ListingInput

__all__ = ("runtime",)

pytestmark = pytest.mark.integration
_AANNAMES = Path(__file__).parent / "fixtures/analytics-aannamebestand.json"
_IMPORT = datetime(2026, 11, 22, 12, tzinfo=UTC)
_EOD = (
    b'[{"date":"2026-11-02","close":"12.34","adjusted_close":12.1,"volume":10},'
    b'{"date":"2026-11-20","close":"13.00","adjusted_close":12.8,"volume":10}]'
)
_REDEN = "Nieuwe analyse op snapshot 2026-11-21"
_ORIGIN = {"Origin": "http://aimm-test.localhost"}
_VREEMD = replace(
    ASML,
    company_name="Vreemde N.V.",
    name="Vreemd",
    isin="NL0000009165",
    listings=(ListingInput("XAMS", "HEIA", "EUR", Decimal(1)),),
)


@pytest.fixture
def app_runtime(test_database_url: str, tmp_path: Path) -> Iterator[Runtime]:
    runtime = Runtime(Settings(database_url=_app_url(test_database_url), documents_dir=tmp_path))
    yield runtime
    runtime.dispose()


def _importeer(runtime: Runtime, effect: UUID, *, aandelen: bool = True) -> None:
    fake = FakeEodhd()
    fake.answers["eod"] = (200, _EOD)
    payload = fundamentals_payload([], ["2026-09-30"])
    payload["outstandingShares"]["quarterly"]["0"]["shares"] = 1
    fake.answers["fundamentals"] = (200, json.dumps(payload).encode())
    datasets: tuple[Dataset, ...] = ("eod", "fundamentals") if aandelen else ("eod",)
    for dataset in datasets:
        use_cases.import_eodhd(
            runtime.securities,
            runtime.evidence,
            runtime.import_lock,
            EodhdClient("synthetische-sleutel", "http://eodhd.test/api", fake),
            security_id=effect,
            dataset=dataset,
            force=True,
            now=_IMPORT,
        )


def _snapshot(runtime: Runtime, effect: UUID, dag: date, seconde: int) -> UUID:
    moment = datetime(2026, 11, 22, 12, 0, seconde, tzinfo=UTC)
    made = use_cases.make_snapshot(runtime.securities, runtime.evidence, effect, dag, moment)
    return made.snapshot.id


def _kopie(url: str, snapshot: UUID, begrip: str, wijziging: Document) -> UUID:
    """Een kopie van het snapshot met één gewijzigd begrip, als proefinvoer."""
    nieuw = uuid4()
    _execute(
        url,
        """
        INSERT INTO evidence.snapshots (id, company_id, reference_date, catalog_version,
            outcome, fingerprint, snapshot_values, completeness, recorded_at)
        SELECT :nieuw, company_id, reference_date, catalog_version, outcome, :vingerafdruk,
            (SELECT jsonb_agg(CASE WHEN v->>'concept' = :begrip
                THEN v || CAST(:wijziging AS jsonb) ELSE v END ORDER BY i)
             FROM jsonb_array_elements(snapshot_values) WITH ORDINALITY AS e(v, i)),
            completeness, recorded_at
        FROM evidence.snapshots WHERE id = :id
        """,
        nieuw=nieuw,
        vingerafdruk=nieuw.hex,
        begrip=begrip,
        wijziging=json.dumps(wijziging),
        id=snapshot,
    )
    return nieuw


def _aannames(beurswaarde: str, dag: str) -> Document:
    aannames = lees_document(_AANNAMES.read_text())
    del aannames["peildatum"]
    aannames["p0"] = {"snapshot": "slotkoers", "datum": dag}
    opening = cast(Document, aannames["opening"])
    opening["aandelen"] = {"snapshot": "aandelen_uitstaand", "datum": dag}
    aannames["uitkeringen"] = {
        "waarde": {
            "beurswaarde": {
                "bedrag": Decimal(beurswaarde),
                "valuta": "EUR",
                "peildatum": "2026-11-02",
                "bron": ["Proefbron beurswaarde"],
            }
        },
        "reden": "Proefinvoer nieuwe analyse",
    }
    return aannames


def _ouder(  # noqa: PLR0913, PLR0917 — proefknoppen van één ouder
    runtime: Runtime,
    url: str,
    effect: UUID,
    snapshot: UUID,
    beurswaarde: str,
    dag: str = "2026-11-03",
) -> str:
    made = use_cases.analyse_run(
        runtime.dossier, _aannames(beurswaarde, dag), effect_id=effect, snapshot_id=snapshot
    )
    # Een ouder onder rekenversie 5.
    _execute(
        url, "UPDATE analytics.runs SET calculation_version = 4 WHERE id = :id", id=made.run.id
    )
    return str(made.run.id)


def _rij(url: str, run: str) -> object:
    return _scalar(url, f"SELECT r::text FROM analytics.runs r WHERE id = '{UUID(run)}'")  # noqa: S608


def _runs(url: str) -> int:
    return cast(int, _scalar(url, "SELECT count(*) FROM analytics.runs"))


def _binnen(a: Decimal, b: Decimal) -> bool:
    return abs(a - b) <= max(Decimal("1e-9"), Decimal("1e-8") * max(abs(a), abs(b)))


@pytest.mark.parametrize("fout", ["opslag", "antwoord"])
def test_opdrachtopslagfout_rolt_run_terug_en_post_kan_opnieuw(
    fout: str,
    runtime: Runtime,
    app_runtime: Runtime,
    test_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    effect = _security(runtime, AHOLD, ("eodhd", "VRZN.AS"))
    _importeer(runtime, effect)
    eerste = _snapshot(runtime, effect, date(2026, 11, 3), 1)
    later = _snapshot(runtime, effect, date(2026, 11, 21), 2)
    ouder = _ouder(runtime, test_database_url, effect, eerste, "12340000")
    aantal = _runs(test_database_url)
    client = _client(app_runtime)
    pad = f"/api/v1/securities/{effect}/analyses"
    body = {"ouder_id": ouder, "snapshot_id": str(later)}
    origineel = PostgresOpdrachten.start

    def opslagfout(store: PostgresOpdrachten, opdracht: Any) -> None:
        origineel(store, opdracht)
        raise RuntimeError("Database uitgevallen bij opdrachtopslag")

    lees = analysis_read.analyse_in_dossier

    def leesfout(*args: Any, **kwargs: Any) -> Any:
        lees(*args, **kwargs)
        raise RuntimeError("Tijdelijke leesfout bij het antwoord")

    with monkeypatch.context() as patch:
        if fout == "opslag":
            patch.setattr(PostgresOpdrachten, "start", opslagfout)
        else:
            patch.setattr(analysis_read, "analyse_in_dossier", leesfout)
        respons = client.post(pad, headers=_HEADERS, json=body)
        assert respons.status_code == 500, respons.text
    assert _runs(test_database_url) == aantal
    assert (
        _scalar(test_database_url, "SELECT count(*) FROM application.aanbevelingsopdrachten") == 0
    )
    hersteld = client.post(pad, headers=_HEADERS, json=body)
    assert hersteld.status_code == 201, hersteld.text
    run = hersteld.json()["id"]
    opdracht = client.get(f"{pad}/{run}", headers=_HEADERS).json()["aanbevelingsopdracht"]
    assert opdracht is not None and opdracht["reden"]
    herhaald = client.post(pad, headers=_HEADERS, json=body)
    assert herhaald.status_code == 200 and herhaald.json()["id"] == run
    assert client.get(f"{pad}/{run}", headers=_HEADERS).json()["aanbevelingsopdracht"] == opdracht
    assert _runs(test_database_url) == aantal + 1
    assert (
        _scalar(test_database_url, "SELECT count(*) FROM application.aanbevelingsopdrachten") == 1
    )


def test_herhaalde_post_geeft_404_als_het_snapshot_verdwijnt_tijdens_het_antwoord(
    runtime: Runtime,
    app_runtime: Runtime,
    test_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Herhaalde POST voor variant B: het wissen van haar snapshot commit nadat B voor het
    antwoord is gelezen en vóór de tweede snapshotlezing. De POST geeft 404 en B blijft weg."""
    url = test_database_url
    effect = _security(runtime, AHOLD, ("eodhd", "VRZN.AS"))
    _importeer(runtime, effect)
    eerste = _snapshot(runtime, effect, date(2026, 11, 3), 1)
    later = _snapshot(runtime, effect, date(2026, 11, 21), 2)
    ouder = _ouder(runtime, url, effect, eerste, "12340000")
    made, _, _ = nieuwe_analyse.nieuwe_analyse(
        app_runtime.dossier, effect, UUID(ouder), later, "proef"
    )
    variant = made.run.id
    lees = analysis_read.dossier_run

    def lees_en_wis(dossier: Any, run_id: UUID, effect_id: UUID | None = None) -> Any:
        run = lees(dossier, run_id, effect_id)
        if run_id == variant:
            verwijderen.snapshot_verwijderen(
                app_runtime.dossier, effect, later, frozenset({variant})
            )
        return run

    monkeypatch.setattr(analysis_read, "dossier_run", lees_en_wis)
    respons = _client(app_runtime).post(
        f"/api/v1/securities/{effect}/analyses",
        headers=_HEADERS,
        json={"ouder_id": ouder, "snapshot_id": str(later)},
    )
    assert respons.status_code == 404, respons.text
    assert _scalar(url, f"SELECT count(*) FROM analytics.runs WHERE id = '{variant}'") == 0  # noqa: S608
    assert _scalar(url, f"SELECT count(*) FROM evidence.snapshots WHERE id = '{later}'") == 0  # noqa: S608


def test_nieuwe_analyse_via_http(  # noqa: PLR0915 — één keten van toegang tot opslag
    runtime: Runtime,
    app_runtime: Runtime,
    test_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = test_database_url
    effect = _security(runtime, AHOLD, ("eodhd", "VRZN.AS"))
    _importeer(runtime, effect)
    eerste = _snapshot(runtime, effect, date(2026, 11, 3), 1)
    later = _snapshot(runtime, effect, date(2026, 11, 21), 2)
    ouder = _ouder(runtime, url, effect, eerste, "12340000")
    zonder_f = _ouder(runtime, url, effect, eerste, "12345678")

    # Een ander effect van dezelfde onderneming met een eigen koers; en een andere onderneming.
    zuster = _security(runtime, ASML, ("eodhd", "ASML.AS"))
    _same_company(url, effect, zuster)
    _importeer(runtime, zuster, aandelen=False)
    zusterkoers = _snapshot(runtime, zuster, date(2026, 11, 21), 3)
    vreemd = _security(runtime, _VREEMD, ("eodhd", "HEIA.AS"))
    _importeer(runtime, vreemd)
    vreemd_snapshot = _snapshot(runtime, vreemd, date(2026, 11, 21), 4)
    vreemde_ouder = _ouder(runtime, url, vreemd, vreemd_snapshot, "13", "2026-11-21")

    factor_twee = _kopie(url, later, "aandelen_uitstaand", {"value": "2"})
    onherleidbaar = _kopie(
        url,
        later,
        "slotkoers",
        {
            "sources": [
                {
                    "source": "eodhd",
                    "origin": "onbekend",
                    "source_path": "2026-11-20.close",
                    "value": "13.00",
                    "on_date": "2026-11-20",
                }
            ]
        },
    )
    weigeringen = {
        "slotkoers: de koers hoort bij een notering van een ander aandeel": zusterkoers,
        "slotkoers: de notering van de slotkoers is niet herleidbaar": onherleidbaar,
        "opening.aandelen: aandelenstand 1000000 ligt buiten factor 2": _kopie(
            url, later, "aandelen_uitstaand", {"value": "1000000"}
        ),
        "p0: de slotkoers luidt in USD; de ouder rekent in EUR": _kopie(
            url, later, "slotkoers", {"currency": "USD"}
        ),
        "p0: de valuta van de slotkoers is onbekend": _kopie(
            url, later, "slotkoers", {"currency": None}
        ),
    }  # fmt: skip

    client = _client(app_runtime)
    pad = f"/api/v1/securities/{effect}/analyses"
    # Een bestaande aanbeveling met gekoppelde beslissing bij de ouder blijft exact gelijk.
    advies = vooraf_vullen(
        runtime.dossier,
        UUID(ouder),
        AanbevelingInput("HOUDEN", "Proefthese.", ("Proefaanname",), "Proeftegenbewijs.", "proef"),
    )
    besluit = client.post(
        f"{pad}/{ouder}/decisions",
        headers=_HEADERS,
        json={"keuze": "HOUDEN", "reden": "Proefreden", "aanbeveling_id": str(advies.id)},
    )
    assert besluit.status_code == 201, besluit.text

    def vastleggingen() -> tuple[Any, Any]:
        detail = client.get(f"{pad}/{ouder}", headers=_HEADERS).json()
        return detail["aanbevelingen"], detail["beslissingen"]

    vastgelegd = vastleggingen()
    assert vastgelegd[1][0]["aanbeveling_id"] == str(advies.id)
    snapshots_voor = client.get(f"/api/v1/securities/{effect}/snapshots", headers=_HEADERS).json()
    ouder_voor = _rij(url, ouder)
    profiel = client.get("/api/v1/beslisprofiel", headers=_HEADERS).json()
    assert profiel["houdgrens"] == "0.05"
    assert client.put("/api/v1/beslisprofiel", headers=_HEADERS,
                      json=profiel | {"houdgrens": "0.04"}).status_code == 200  # fmt: skip

    def geen_netwerk(*_: object, **__: object) -> None:
        pytest.fail("Nieuwe analyse opent een netwerkverbinding buiten PostgreSQL")

    def post(ouder_id: str, snapshot: UUID, headers: dict[str, str] = _HEADERS) -> Any:
        with monkeypatch.context() as patch:
            patch.setattr(socket, "getaddrinfo", geen_netwerk)
            respons = client.post(
                pad, headers=headers, json={"ouder_id": ouder_id, "snapshot_id": str(snapshot)}
            )
        assert vastleggingen() == vastgelegd
        return respons

    # Toegelaten snapshots voor het paneel: alleen een koers van een notering van dit aandeel.
    toegelaten = client.get(f"{pad}/snapshots", headers=_HEADERS).json()
    toegelaten_ids = {s["id"] for s in toegelaten}
    assert {str(later), str(eerste), str(factor_twee)} <= toegelaten_ids
    assert not {str(zusterkoers), str(onherleidbaar)} & toegelaten_ids

    # Toegang, Origin en mediatype zonder opslag.
    aantal = _runs(url)
    body = {"ouder_id": ouder, "snapshot_id": str(later)}
    assert client.post(pad, json=body).status_code == 401
    assert (
        client.post("/api/v1/auth/unlock", headers=_ORIGIN, json={"key": _KEY}).status_code == 204
    )
    assert (
        client.post(pad, headers={"Origin": "http://elders.localhost"}, json=body).status_code
        == 403
    )
    assert client.post(pad, headers=_ORIGIN | {"Content-Type": "text/plain"},
                       content=json.dumps(body)).status_code == 415  # fmt: skip
    client.cookies.clear()
    # Geldige ouder en snapshot van een ander aandeel: 404.
    assert post(vreemde_ouder, later).status_code == 404
    assert post(ouder, vreemd_snapshot).status_code == 404
    for reden, snapshot in weigeringen.items():
        respons = post(ouder, snapshot)
        assert respons.status_code == 422, respons.text
        assert respons.json()["detail"].startswith(reden), respons.text
    assert _runs(url) == aantal

    # Precies factor 2 slaagt; herhaling geeft dezelfde run.
    respons = post(ouder, factor_twee)
    assert respons.status_code == 201, respons.text
    variant = respons.json()["id"]
    assert respons.json()["rekenversie"] == 9 and respons.json()["ouder_nummer"] is not None
    # Het antwoord draagt de serververgelijking van na de opslag, gelijk aan een herlezing.
    assert respons.json()["snapshots"] == client.get(f"{pad}/snapshots", headers=_HEADERS).json()
    # Een nieuwe 201 start automatisch de opdracht. Zonder periodedekking faalt zij dicht.
    opdracht = client.get(f"{pad}/{variant}", headers=_HEADERS).json()["aanbevelingsopdracht"]
    assert opdracht["status"] == "mislukt" and opdracht["reden"]
    herhaald = post(ouder, factor_twee)
    assert herhaald.status_code == 200 and herhaald.json()["id"] == variant
    assert (
        client.get(f"{pad}/{variant}", headers=_HEADERS).json()["aanbevelingsopdracht"] == opdracht
    )
    assert _runs(url) == aantal + 1
    with runtime.dossier() as dossier:
        run = dossier.analytics.toon(UUID(variant))
        assert dossier.analytics.herhaal(run.id) == ()
    assert (str(run.ouder_id), run.snapshot_id) == (ouder, factor_twee)
    waarden = cast(dict[str, Any], run.opgeloste_invoer["waarden"])
    herkomst = cast(dict[str, Any], run.opgeloste_invoer["herkomst"])
    assert (waarden["p0"], waarden["opening"]["aandelen"]) == (Decimal(13), Decimal(2))
    assert herkomst["p0"]["verwijzing"] == {"snapshot": "slotkoers", "datum": "2026-11-21"}
    assert (herkomst["p0"]["reden"], herkomst["p0"]["handelsdatum"]) == (_REDEN, "2026-11-20")
    assert herkomst["opening.aandelen"]["reden"] == _REDEN
    assert herkomst["opening.omzet"] == {"reden": "Synthetische openingsstand"}
    # Weggelaten norm: de actuele profielnorm met haar bron, niet die van de ouder.
    assert (waarden["houdgrens"], herkomst["houdgrens"]) == (
        Decimal("0.04"),
        {"bron": "beslisprofiel"},
    )
    markt = cast(dict[str, Any], run.uitvoer["uitkeringsrendement"])["beurswaarde"]
    assert markt["status"] == "bruikbaar" and _binnen(Decimal(markt["bedrag"]), Decimal(26000000))
    assert (markt["peildatum"], markt["valuta"], markt["factor"]) == (
        "2026-11-20",
        "EUR",
        Decimal(1000000),
    )
    bron_p0 = {
        k: v for k, v in herkomst["p0"].items() if k not in ("verwijzing", "reden", "handelsdatum")
    }
    assert markt["herkomst"]["p0"] == bron_p0
    assert herkomst["uitkeringen.beurswaarde"] == {"reden": _REDEN}

    # Zonder passende f: niet van toepassing met oorzaak.
    respons = post(zonder_f, later)
    assert respons.status_code == 201, respons.text
    with runtime.dossier() as dossier:
        run = dossier.analytics.toon(UUID(respons.json()["id"]))
    markt = cast(dict[str, Any], run.uitvoer["uitkeringsrendement"])["beurswaarde"]
    assert markt["status"] == "niet van toepassing"
    assert markt["oorzaak"].startswith("Beurswaarde: geen macht van tien f"), markt

    assert _rij(url, ouder) == ouder_voor
    assert (
        client.get(f"/api/v1/securities/{effect}/snapshots", headers=_HEADERS).json()
        == snapshots_voor
    )
