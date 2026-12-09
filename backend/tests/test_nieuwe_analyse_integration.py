"""Nieuwe analyse via HTTP (Resultaat 1) met echte PostgreSQL-rechten en zonder netwerk.

Risico's: een variant op een snapshot met een koers van een ander aandeel of in een andere
valuta, opslag bij een weigering, een tweede run bij herhaling en een gewijzigde ouder.
"""

import io
import json
import socket
import sys
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from typing import Any, cast
from urllib.parse import urlsplit
from uuid import UUID, uuid4

import pytest
from legacy_advies_fixture import vooraf_vullen
from test_evidence_integration import FakeEodhd
from test_evidence_normalization import fundamentals_payload
from test_keuze_snapshot_integration import runtime
from test_security_delete_integration import _execute
from test_security_identity import AHOLD, ASML
from test_snapshot_http_integration import _same_company
from test_waarneming_integration import (
    _HEADERS,
    _app_url,
    _calendar,
    _cli,
    _client,
    _scalar,
    _security,
)

from aimm.analytics.api import CALCULATION_VERSION
from aimm.analytics.run_contracts import Document, Run
from aimm.analytics.runs import NORMEN, json_tekst, lees_document
from aimm.application import http as http_routes
from aimm.application import use_cases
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
    aannames = _aannames(beurswaarde, dag)
    del aannames["q"]
    made = use_cases.analyse_run(runtime.dossier, aannames, effect_id=effect, snapshot_id=snapshot)
    # Een ouder onder rekenversie 5.
    _execute(
        url, "UPDATE analytics.runs SET calculation_version = 4 WHERE id = :id", id=made.run.id
    )
    return str(made.run.id)


def _rij(url: str, run: str) -> object:
    return _scalar(url, f"SELECT r::text FROM analytics.runs r WHERE id = '{UUID(run)}'")  # noqa: S608


def _runs(url: str) -> int:
    return cast(int, _scalar(url, "SELECT count(*) FROM analytics.runs"))


def _oude_invoerhash(run: Run) -> str:
    waarden = cast(Document, run.opgeloste_invoer["waarden"])
    invoer: Document = {"aannames": run.aannames, "normen": {pad: waarden[pad] for pad in NORMEN}}
    return sha256(json_tekst(invoer).encode()).hexdigest()


def _binnen(a: Decimal, b: Decimal) -> bool:
    return abs(a - b) <= max(Decimal("1e-9"), Decimal("1e-8") * max(abs(a), abs(b)))


def test_nieuwe_analyse_via_http(  # noqa: PLR0915 — één keten van toegang tot opslag
    runtime: Runtime,
    app_runtime: Runtime,
    test_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = test_database_url
    effect = _security(runtime, AHOLD, ("eodhd", "VRZN.AS"))
    _calendar(runtime, effect, "724500NIEUW000000001")  # rekenvaluta EUR uit ESEF
    _importeer(runtime, effect)
    eerste = _snapshot(runtime, effect, date(2026, 11, 3), 1)
    later = _snapshot(runtime, effect, date(2026, 11, 21), 2)
    ouder = _ouder(runtime, url, effect, eerste, "12340000")
    zonder_f = _ouder(runtime, url, effect, eerste, "12345678")

    # Een ander effect van dezelfde onderneming met een eigen koers; en een andere onderneming.
    zuster = _security(runtime, ASML, ("eodhd", "ASML.AS"))
    _calendar(runtime, zuster, "724500NIEUW000000002")
    _same_company(url, effect, zuster)
    _importeer(runtime, zuster, aandelen=False)
    zusterkoers = _snapshot(runtime, zuster, date(2026, 11, 21), 3)
    vreemd = _security(runtime, _VREEMD, ("eodhd", "HEIA.AS"))
    _calendar(runtime, vreemd, "724500NIEUW000000003")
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
        # Een USD-koers in een EUR-snapshot zonder wisselkoers: P0 niet beschikbaar.
        "slotkoers: Wisselkoers ontbreekt.": _kopie(url, later, "slotkoers", {"currency": "USD"}),
    }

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
    assert (profiel["q"], profiel["houdgrens"]) == ("0.10", "0.05")
    assert (
        client.put(
            "/api/v1/beslisprofiel",
            headers=_HEADERS,
            json={
                "q": "0.12",
                "houdgrens": "0.04",
                "verliesbudget": "0.05",
                "concentratiegrens": "0.11",
            },
        ).status_code
        == 200
    )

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

    # Toegang zonder opslag.
    aantal = _runs(url)
    body = {"ouder_id": ouder, "snapshot_id": str(later)}
    assert client.post(pad, json=body).status_code == 401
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
    assert respons.json()["rekenversie"] == CALCULATION_VERSION
    assert respons.json()["ouder_nummer"] is not None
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

    # Dezelfde aanvraag herkent ook een variant die vóór spec 53 is vastgelegd. De inhoud
    # van deze variant komt overeen met de destijds ongewijzigde standaardnormen.
    _execute(
        url,
        "UPDATE analytics.runs SET input_hash = :hash WHERE id = :id",
        hash=_oude_invoerhash(run),
        id=run.id,
    )
    oud_bewaard = _rij(url, variant)
    assert client.put("/api/v1/beslisprofiel", headers=_HEADERS, json=profiel).status_code == 200
    herhaald = post(ouder, factor_twee)
    assert herhaald.status_code == 200 and herhaald.json()["id"] == variant
    assert (
        client.get(f"{pad}/{variant}", headers=_HEADERS).json()["aanbevelingsopdracht"] == opdracht
    )
    assert _runs(url) == aantal + 1 and _rij(url, variant) == oud_bewaard

    assert (str(run.ouder_id), run.snapshot_id) == (ouder, factor_twee)
    waarden = cast(dict[str, Any], run.opgeloste_invoer["waarden"])
    herkomst = cast(dict[str, Any], run.opgeloste_invoer["herkomst"])
    assert (waarden["p0"], waarden["opening"]["aandelen"]) == (Decimal(13), Decimal(2))
    assert herkomst["p0"]["verwijzing"] == {"snapshot": "slotkoers", "datum": "2026-11-21"}
    assert (herkomst["p0"]["reden"], herkomst["p0"]["handelsdatum"]) == (_REDEN, "2026-11-20")
    assert herkomst["opening.aandelen"]["reden"] == _REDEN
    assert herkomst["opening.omzet"] == {"reden": "Synthetische openingsstand"}
    normvelden = ("q", "houdgrens", "verliesbudget", "concentratiegrens")
    details = [client.get(f"{pad}/{id_}", headers=_HEADERS).json() for id_ in (ouder, variant)]
    assert {norm: Decimal(profiel[norm]) for norm in normvelden} == {
        norm: waarden[norm] for norm in normvelden
    }
    assert (
        details[0]["normherkomst"]
        == details[1]["normherkomst"]
        == {norm: {"bron": "beslisprofiel"} for norm in normvelden}
    )
    lijst = {
        rij["id"]: (Decimal(rij["q"]), Decimal(rij["houdgrens"]))
        for rij in client.get(pad, headers=_HEADERS).json()
        if rij["id"] in (ouder, variant)
    }
    assert lijst == dict.fromkeys((ouder, variant), (Decimal("0.10"), Decimal("0.05")))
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


def test_eigen_kansen_en_koopnorm_via_http(  # noqa: PLR0915 — één keten van invoer tot herkomst
    runtime: Runtime,
    app_runtime: Runtime,
    test_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Spec 36: kansen 3/10/4/3, koopnorm 11% en een reden geven een nieuwe analyse met
    gewichten 15/50/20/15, q 0,11 en herkomst `eigenaar`; zonder reden 422 zonder opslag.
    Een houdgrens boven de koopnorm blijft de bestaande weigering. Geen netwerk."""
    url = test_database_url
    effect = _security(runtime, AHOLD, ("eodhd", "VRZN.AS"))
    _calendar(runtime, effect, "724500NIEUW000000001")
    _importeer(runtime, effect)
    eerste = _snapshot(runtime, effect, date(2026, 11, 3), 1)
    later = _snapshot(runtime, effect, date(2026, 11, 21), 2)
    ouder = _ouder(runtime, url, effect, eerste, "12340000")
    ouder_voor = _rij(url, ouder)
    client = _client(app_runtime)
    pad = f"/api/v1/securities/{effect}/analyses"
    reden = "Ik weeg de basis zwaarder en eis 11%."
    body: dict[str, Any] = {
        "ouder_id": ouder,
        "snapshot_id": str(later),
        "kansen": {"positief": 3, "basis": 10, "tegenvaller": 4, "negatief": 3},
        "normen": {"q": "0.11"},
    }

    # De aanbevelingsopdracht start na opslag op de achtergrond (eigen proef elders); hier
    # telt alleen dat zij start. Tijdens de variantaanmaak geen netwerk.
    gestart: list[UUID] = []
    monkeypatch.setattr(
        http_routes,
        "_aanbeveling_achtergrond",
        lambda _, __, opdracht: gestart.append(opdracht.run_id),
    )

    # Alleen de testdatabase mag worden opgezocht; elke andere naam is een webrequest.
    database = urlsplit(url).hostname
    opzoeken = socket.getaddrinfo

    def alleen_database(host: object, *args: Any, **kwargs: Any) -> Any:
        if host != database:
            pytest.fail(f"Nieuwe analyse zoekt {host!r} op buiten PostgreSQL")
        return opzoeken(host, *args, **kwargs)

    def post(json: dict[str, Any]) -> Any:
        with monkeypatch.context() as patch:
            patch.setattr(socket, "getaddrinfo", alleen_database)
            return client.post(pad, headers=_HEADERS, json=json)

    aantal = _runs(url)
    for zonder in ({}, {"reden": "  "}):
        assert post(body | zonder).status_code == 422
    houdgrens = post(body | {"reden": reden, "normen": {"q": "0.04"}})
    assert houdgrens.status_code == 422 and "houdgrens" in houdgrens.json()["detail"]
    assert _runs(url) == aantal

    respons = post(body | {"reden": reden})
    assert respons.status_code == 201, respons.text
    variant = respons.json()["id"]
    assert gestart == [UUID(variant)]
    with runtime.dossier() as dossier:
        run = dossier.analytics.toon(UUID(variant))
        assert dossier.analytics.herhaal(run.id) == ()
    gewichten = {
        s["rol"]: s["gewicht"] for s in cast(list[dict[str, Any]], run.uitvoer["scenarios"])
    }
    assert gewichten == {
        "positief": Decimal("0.15"),
        "basis": Decimal("0.5"),
        "bescheiden tegenvaller": Decimal("0.2"),
        "negatief": Decimal("0.15"),
    }
    waarden = cast(dict[str, Any], run.opgeloste_invoer["waarden"])
    herkomst = cast(dict[str, Any], run.opgeloste_invoer["herkomst"])
    eigenaar = {"bron": "eigenaar", "reden": reden}
    assert waarden["q"] == Decimal("0.11") and herkomst["q"] == eigenaar
    assert all(herkomst[f"scenarios[{rol}].gewicht"] == eigenaar for rol in gewichten)
    # De niet opgegeven houdgrens houdt de profielherkomst van de ouder.
    assert herkomst["houdgrens"] == {"bron": "beslisprofiel"}
    # De scenario's van de ouder blijven, op hun gewicht na.
    with runtime.dossier() as dossier:
        ouderrun = dossier.analytics.toon(UUID(ouder))

    def zonder_gewicht(aannames: Document) -> list[Any]:
        return [s | {"gewicht": None} for s in cast(list[dict[str, Any]], aannames["scenarios"])]

    assert zonder_gewicht(run.aannames) == zonder_gewicht(ouderrun.aannames)
    detail = client.get(f"{pad}/{variant}", headers=_HEADERS).json()
    verschil = next(v for v in detail["invoerverschillen"] if v["pad"] == "q")["nieuw"]
    assert (Decimal(verschil["waarde"]), verschil["bron"], verschil["reden"]) == (
        Decimal("0.11"),
        "eigenaar",
        reden,
    )
    assert Decimal(detail["normen"]["q"]) == Decimal("0.11")
    # De schaal leest de opgeslagen koopgrens met status en valuta, ook als die niet bruikbaar is.
    grens = cast(dict[str, Any], cast(dict[str, Any], run.uitvoer["gewogen"])["koopgrens"])
    opgeslagen = detail["opgeslagen_koopgrens"]
    assert (opgeslagen["status"], opgeslagen["valuta"]) == (grens["status"], "EUR")
    waarde = opgeslagen.get("waarde")
    assert grens.get("waarde") == (None if waarde is None else Decimal(waarde))

    # Gewijzigde invoer toont kansen genormaliseerd: 25% naast 15%.
    kans = next(v for v in detail["invoerverschillen"] if v["pad"] == "scenarios[positief].gewicht")
    assert (Decimal(kans["oud"]["waarde"]), Decimal(kans["nieuw"]["waarde"])) == (
        Decimal("0.25"),
        Decimal("0.15"),
    )
    assert (kans["nieuw"]["bron"], kans["nieuw"]["reden"]) == ("eigenaar", reden)

    # R2-F1: 100/100/100/25 tegenover viermaal 25% wijzigt alle vier genormaliseerde kansen
    # (30,77/30,77/30,77/7,69%); alle vier dragen de bron eigenaar met de reden.
    # Op hetzelfde snapshot gaan alle overige normen over op eigen waarden, met behoud van q.
    reden = "Negatief scenario minder waarschijnlijk."
    respons = post(
        body
        | {
            "reden": reden,
            "kansen": {"positief": 1, "basis": 1, "tegenvaller": 1, "negatief": "0.25"},
            "ouder_id": variant,
            "normen": {
                "houdgrens": None,
                "verliesbudget": "0.06",
                "concentratiegrens": "0.15",
            },
        }
    )
    assert respons.status_code == 201, respons.text
    assert respons.json()["houdgrens"] is None
    with runtime.dossier() as dossier:
        run = dossier.analytics.toon(UUID(respons.json()["id"]))
    herkomst = cast(dict[str, Any], run.opgeloste_invoer["herkomst"])
    waarden = cast(dict[str, Any], run.opgeloste_invoer["waarden"])
    assert herkomst["q"] == eigenaar
    for norm, waarde in (
        ("houdgrens", None),
        ("verliesbudget", Decimal("0.06")),
        ("concentratiegrens", Decimal("0.15")),
    ):
        assert waarden[norm] == waarde
        assert herkomst[norm] == {"bron": "eigenaar", "reden": reden}
    gewichten = {
        s["rol"]: s["gewicht"] for s in cast(list[dict[str, Any]], run.uitvoer["scenarios"])
    }
    for rol, verwacht in (
        ("positief", "1"),
        ("basis", "1"),
        ("bescheiden tegenvaller", "1"),
        ("negatief", "0.25"),
    ):
        assert herkomst[f"scenarios[{rol}].gewicht"] == {"bron": "eigenaar", "reden": reden}
        assert _binnen(gewichten[rol], Decimal(verwacht) / Decimal("3.25"))

    # De CLI erft eigen waarden en redenen ook als het nieuwe aannamebestand ze weglaat.
    normvelden = ("q", "houdgrens", "verliesbudget", "concentratiegrens")
    cli_aannames = {pad: waarde for pad, waarde in run.aannames.items() if pad not in normvelden}
    cli_aannames["h"] = {"waarde": 2, "reden": "Kortere horizon."}

    def cli_variant() -> UUID:
        monkeypatch.setattr(sys, "stdin", io.StringIO(json_tekst(cli_aannames)))
        status, uitvoer, fout = _cli(runtime, capsys, "analyse", "variant", str(run.id))
        assert status == 0, fout
        return UUID(uitvoer.split()[1])

    oud_cli = cli_variant()
    with runtime.dossier() as dossier:
        bewaard = dossier.analytics.toon(oud_cli)
    # De vorige resolver kon dezelfde waarden via Beheer hebben gekregen. Met die herkomst
    # hoort de oude variant niet bij de huidige aanvraag, die de eigen oudernormen erft.
    _execute(
        url,
        """UPDATE analytics.runs SET input_hash = :hash,
            resolved_input = jsonb_set(resolved_input, '{herkomst}',
                (resolved_input->'herkomst') || CAST(:bronnen AS jsonb))
            WHERE id = :id""",
        hash=_oude_invoerhash(bewaard),
        bronnen=json.dumps({norm: {"bron": "beslisprofiel"} for norm in normvelden}),
        id=oud_cli,
    )
    nieuw_cli = cli_variant()
    assert nieuw_cli != oud_cli
    cli_detail = client.get(f"{pad}/{nieuw_cli}", headers=_HEADERS).json()
    assert cli_detail["samenvatting"]["houdgrens"] is None
    assert Decimal(cli_detail["samenvatting"]["q"]) == Decimal("0.11")
    assert cli_detail["normherkomst"] == {norm: herkomst[norm] for norm in normvelden}
    assert Decimal(cli_detail["normen"]["verliesbudget"]) == Decimal("0.06")
    assert Decimal(cli_detail["normen"]["concentratiegrens"]) == Decimal("0.15")

    # Een proportionele herschaling (2/2/2/2) houdt de kansen en hun herkomst; alleen de
    # gewijzigde koopnorm is van de eigenaar.
    respons = post(
        body
        | {
            "reden": "Alleen de koopnorm.",
            "kansen": {"positief": 2, "basis": 2, "tegenvaller": 2, "negatief": 2},
            "normen": {"q": "0.12"},
        }
    )
    assert respons.status_code == 201, respons.text
    with runtime.dossier() as dossier:
        run = dossier.analytics.toon(UUID(respons.json()["id"]))
    herkomst = cast(dict[str, Any], run.opgeloste_invoer["herkomst"])
    assert not any(pad.endswith(".gewicht") for pad in herkomst)
    assert run.aannames["scenarios"] == ouderrun.aannames["scenarios"]
    assert herkomst["q"] == {"bron": "eigenaar", "reden": "Alleen de koopnorm."}

    # R3-F1: een ouder waarvan het negatieve scenario geen verkoopwaarde heeft (terminale groei
    # onder nul): zolang die kans positief is, ontbreekt het verwachte rendement, ook bij
    # 1/1/1/1e-13. De overgang naar exact nul is een wijziging: de negatieve kans wordt 0 met
    # de reden van de eigenaar, de kern rekent met de gevraagde verdeling en het verwachte
    # rendement komt beschikbaar.
    zonder_verkoop = _aannames("12340000", "2026-11-03")
    for scenario in cast(list[dict[str, Any]], zonder_verkoop["scenarios"]):
        if scenario["rol"] == "negatief":
            scenario["terminaal"]["groei"] = Decimal("-0.01")
    gebroken = use_cases.analyse_run(
        runtime.dossier, zonder_verkoop, effect_id=effect, snapshot_id=eerste
    ).run
    assert cast(dict[str, Any], gebroken.uitvoer["gewogen"])["irr"]["waarde"] is None
    klein = post(
        body
        | {
            "ouder_id": str(gebroken.id),
            "reden": "Negatief scenario bijna uitgesloten.",
            "kansen": {"positief": 1, "basis": 1, "tegenvaller": 1, "negatief": "1e-13"},
            "normen": None,
        }
    )
    assert klein.status_code == 201, klein.text
    assert klein.json()["irr"].get("waarde") is None, klein.json()["irr"]
    reden = "Negatief scenario uitgesloten."
    nul = post(
        body
        | {
            "ouder_id": klein.json()["id"],
            "reden": reden,
            "kansen": {"positief": 1, "basis": 1, "tegenvaller": 1, "negatief": 0},
            "normen": None,
        }
    )
    assert nul.status_code == 201, nul.text
    with runtime.dossier() as dossier:
        run = dossier.analytics.toon(UUID(nul.json()["id"]))
    gewichten = {
        s["rol"]: s["gewicht"] for s in cast(list[dict[str, Any]], run.uitvoer["scenarios"])
    }
    assert gewichten["negatief"] == 0
    assert all(_binnen(gewichten[r], Decimal(1) / 3) for r in gewichten if r != "negatief")
    herkomst = cast(dict[str, Any], run.opgeloste_invoer["herkomst"])
    assert herkomst["scenarios[negatief].gewicht"] == {"bron": "eigenaar", "reden": reden}
    assert nul.json()["irr"].get("waarde") is not None, nul.json()["irr"]
    detail = client.get(f"{pad}/{nul.json()['id']}", headers=_HEADERS).json()
    negatief = next(
        v for v in detail["invoerverschillen"] if v["pad"] == "scenarios[negatief].gewicht"
    )
    assert Decimal(negatief["oud"]["waarde"]) > 0 and Decimal(negatief["nieuw"]["waarde"]) == 0
    assert negatief["nieuw"]["reden"] == reden
    # Dezelfde gelijkheid als bij de herkomst: de drie gelijke kansen (1/3) zijn geen wijziging.
    assert {v["pad"] for v in detail["invoerverschillen"] if v["pad"].endswith(".gewicht")} == {
        "scenarios[negatief].gewicht"
    }

    # Standaard overnemen van q 12% en houdgrens uit levert bij een bruikbaar rendement
    # nog steeds een q-toets voor de uitkomstzin, zonder modelzone.
    standaard = {
        "q": "0.12",
        "houdgrens": None,
        "verliesbudget": "0.04",
        "concentratiegrens": "0.10",
    }
    assert client.put("/api/v1/beslisprofiel", headers=_HEADERS, json=standaard).status_code == 200
    reden = "De nieuwe standaard geldt ook voor deze analyse."
    respons = post(
        body | {"kansen": None, "normen": {"q": "0.12", "houdgrens": None}, "reden": reden}
    )
    assert respons.status_code == 201, respons.text
    overgenomen = client.get(f"{pad}/{respons.json()['id']}", headers=_HEADERS).json()
    samenvatting = overgenomen["samenvatting"]
    assert Decimal(samenvatting["q"]) == Decimal("0.12") and samenvatting["houdgrens"] is None
    assert samenvatting["irr"]["status"] == "bruikbaar"
    assert samenvatting["q_bij_p0"] in {"q gehaald", "q niet gehaald"}
    assert (overgenomen["modelzone"]["waarde"], overgenomen["modelzone"]["status"]) == (
        None,
        "niet van toepassing",
    )
    assert overgenomen["normherkomst"]["q"] == {"bron": "eigenaar", "reden": reden}

    assert _rij(url, ouder) == ouder_voor
