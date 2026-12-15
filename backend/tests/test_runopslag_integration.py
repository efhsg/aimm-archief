"""Runopslag, herhaling en varianten via de CLI en echte PostgreSQL-rechten."""

import io
import json
import sys
from collections.abc import Callable, Iterator
from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, cast
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from legacy_advies_fixture import vooraf_vullen, vooraf_vullen_cli
from legacy_run_fixture import versie9
from sqlalchemy.exc import ProgrammingError
from test_analytics import JAAR, _invoer, _met_verkoop, _verkoop
from test_evidence_integration import FakeEodhd
from test_keuze_snapshot_integration import (
    _NOW,
    client,
    runtime,
)
from test_security_delete_integration import _execute
from test_security_identity import ASML
from test_waarneming_integration import (
    _HEADERS,
    _app_url,
    _calendar,
    _cli,
    _client,
    _scalar,
    _security,
    _upload,
)

from aimm.analytics.api import CALCULATION_VERSION, CONTRACTVERSIE
from aimm.analytics.run_contracts import Document, Json
from aimm.analytics.runs import json_tekst, json_waarde, lees_document
from aimm.application import rapport, use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.equity_intelligence.contracts import AanbevelingInput
from aimm.evidence.contracts import Snapshot
from aimm.report import render, schema8
from aimm.securities.contracts import ProviderIdentifierInput
from aimm.sources.adapters.eodhd import EodhdClient

__all__ = ("client", "runtime")

pytestmark = pytest.mark.integration
_AANNAMES = Path(__file__).parent / "fixtures/analytics-aannamebestand.json"
type Analyse = Callable[..., tuple[int, str, str]]


@pytest.fixture
def analyse(
    runtime: Runtime, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> Analyse:
    def opdracht(*args: str, aannames: Document | None = None) -> tuple[int, str, str]:
        if aannames is not None:
            monkeypatch.setattr(sys, "stdin", io.StringIO(json_tekst(aannames, behoud_schaal=True)))
        return _cli(runtime, capsys, "analyse", *args)

    return opdracht


@pytest.fixture
def app_runtime(test_database_url: str, tmp_path: Path) -> Iterator[Runtime]:
    runtime = Runtime(Settings(database_url=_app_url(test_database_url), documents_dir=tmp_path))
    yield runtime
    runtime.dispose()


def _aannames() -> Document:
    return lees_document(_AANNAMES.read_text())


def _snapshot(runtime: Runtime, effect: UUID, dag: date = date(2026, 11, 3)) -> Snapshot:
    """Een snapshot met een slotkoers op de peildatum uit een EODHD-levering van dit effect,
    in de rekenvaluta uit ESEF, zoals elke run die vraagt (`slotkoersweigering`)."""
    security = use_cases.get_security(runtime.securities, effect)
    _calendar(runtime, effect, ("724500" + (security.isin or "")).ljust(20, "0"))
    listing = security.listings[0]
    if not any(i.provider == "eodhd" for i in listing.provider_identifiers):
        with runtime.securities() as securities:
            securities.add_provider_identifier(
                effect,
                listing.id,
                ProviderIdentifierInput("eodhd", security.symbol + ".AS", date(2020, 1, 1)),
            )
    fake = FakeEodhd()
    fake.answers["eod"] = (200, f'[{{"date":"{dag}","close":"50","volume":1}}]'.encode())
    use_cases.import_eodhd(
        runtime.securities,
        runtime.normalization,
        runtime.import_lock,
        EodhdClient("synthetische-sleutel", "http://eodhd.test/api", fake),
        security_id=effect,
        dataset="eod",
        force=True,
        now=_NOW,
    )
    return use_cases.make_snapshot(
        runtime.securities, runtime.normalization, effect, dag, _NOW
    ).snapshot


def _geslaagd(resultaat: tuple[int, str, str]) -> str:
    status, uitvoer, fout = resultaat
    assert status == 0, fout or uitvoer
    return uitvoer


def _nieuwe_run(analyse: Analyse, snapshot: Snapshot, effect: UUID, aannames: Document) -> str:
    return _geslaagd(
        analyse("run", "--effect", str(effect), "--snapshot", str(snapshot.id), aannames=aannames)
    ).split()[1]


def _variant(analyse: Analyse, ouder: str, aannames: Document, *args: str) -> str:
    return _geslaagd(analyse("variant", ouder, *args, aannames=aannames)).split()[1]


def _rij(url: str, run: str) -> object:
    query = f"SELECT r::text FROM analytics.runs r WHERE id = '{UUID(run)}'"  # noqa: S608
    return _scalar(url, query)


def _marge(aannames: Document, *, met_reden: bool = True) -> None:
    scenarios = aannames["scenarios"]
    assert isinstance(scenarios, list)
    basis = next(s for s in scenarios if isinstance(s, dict) and s["rol"] == "basis")
    assert isinstance(basis, dict)
    jaren = basis["jaren"]
    assert isinstance(jaren, list) and isinstance(jaren[2], dict)
    jaren[2]["ebitmarge"] = (
        {"waarde": ".15", "reden": "Lagere bedrijfskosten"} if met_reden else ".15"
    )


@pytest.mark.parametrize("test_database_url", ["0055"], indirect=True)
def test_opgeslagen_v9_run_blijft_leesbaar(
    runtime: Runtime, test_database_url: str, analyse: Analyse
) -> None:
    effect = _security(runtime)
    snapshot = _snapshot(runtime, effect)
    run = versie9()
    # De fixture bevat de volledige oorspronkelijke uitvoer, niet een v10-run met een oud label.
    _execute(
        test_database_url,
        """INSERT INTO analytics.runs
        (id, security_id, snapshot_id, parent_id, assumptions, resolved_input, output,
         calculation_version, contract_version, input_hash, recorded_at)
        VALUES (:id, :effect, :snapshot, NULL, CAST(:aannames AS jsonb), CAST(:invoer AS jsonb),
                CAST(:uitvoer AS jsonb), 9, :contract, :hash, :tijdstip)""",
        id=run.id,
        effect=effect,
        snapshot=snapshot.id,
        aannames=json_tekst(run.aannames),
        invoer=json_tekst(run.opgeloste_invoer),
        uitvoer=json_tekst(run.uitvoer),
        contract=run.contractversie,
        hash=run.invoerhash,
        tijdstip=run.tijdstip,
    )
    # Twee historische versies met dezelfde these, elk met een andere vindplaats.
    document = UUID(_upload(_client(runtime), effect))
    eerste = uuid4()
    for positie in (1, 2):
        with runtime.evidence() as evidence:
            citaat = evidence.cite(effect, document, positie, _NOW)
        _execute(
            test_database_url,
            """
            INSERT INTO equity_intelligence.recommendations
            (id,run_id,tijdstip,uitkomst,these,dragende_aannames,tegenbewijs,auteur,onderbouwing)
            VALUES (:id,:run,:tijd,'HOUDEN','These',ARRAY['Aanname'],'Risico','Proef',
                CAST(:regels AS jsonb))""",
            id=eerste if positie == 1 else uuid4(),
            run=run.id,
            tijd=_NOW,
            regels=json.dumps(
                [
                    {
                        "veld": "risico",
                        "tekst": "Prijsdruk",
                        "bronnen": [
                            {
                                "document_id": str(document),
                                "positie": positie,
                                "citaat_id": str(citaat.id),
                            }
                        ],
                    }
                ]
            ),
        )
    command.upgrade(Config("alembic.ini"), "head")
    for keuze, plaats in ((eerste, "passage 1"), (None, "passage 2")):
        gelezen = rapport._lees(runtime.dossier, effect, run.id, keuze)
        pagina = schema8(gelezen.invoer())
        assert [b["location"] for b in pagina["sources7"] if b["kind"] == "document"] == [plaats]
        assert rapport.rapport_pdf(runtime.dossier, effect, run.id, aanbeveling_id=keuze) == render(
            pagina
        )
    voor = _rij(test_database_url, str(run.id))
    assert _geslaagd(analyse("toon", str(run.id)))
    status, _, fout = analyse("herhaal", str(run.id))
    assert status == 1 and "Opgeslagen rekenversie 9" in fout
    assert _rij(test_database_url, str(run.id)) == voor


def test_herhaal_en_rechten(
    runtime: Runtime, app_runtime: Runtime, test_database_url: str, analyse: Analyse
) -> None:
    effect = _security(runtime)
    snapshot = _snapshot(runtime, effect)
    made = use_cases.analyse_run(
        app_runtime.dossier, _aannames(), effect_id=effect, snapshot_id=snapshot.id
    )
    run = str(made.run.id)
    voor = _rij(test_database_url, run)
    assert "0 verschillen" in _geslaagd(analyse("herhaal", run))
    assert _rij(test_database_url, run) == voor

    for sql in (
        "UPDATE analytics.runs SET calculation_version = 99",
        "DELETE FROM analytics.runs",
        f"SELECT analytics.delete_dossier('{effect}')",
    ):
        with pytest.raises(ProgrammingError) as geweigerd:
            _execute(_app_url(test_database_url), sql)
        assert getattr(geweigerd.value.orig, "sqlstate", None) == "42501"
    assert _rij(test_database_url, run) == voor

    _execute(
        test_database_url,
        """UPDATE analytics.runs SET output =
            jsonb_set(output, '{gewogen,irr,waarde}', '0.259921050'::jsonb)""",
    )
    assert "0 verschillen" in _geslaagd(analyse("herhaal", run))
    _execute(
        test_database_url,
        """UPDATE analytics.runs SET output =
            jsonb_set(jsonb_set(jsonb_set(output, '{gewogen,irr,waarde}', '0.3'::jsonb),
                '{gewogen,irr,status}', '"gewijzigd"'::jsonb),
                '{omgekeerde_toets,vaste_invoer,peildatum,dag}', '20'::jsonb)""",
    )
    status, uitvoer, _ = analyse("herhaal", run)
    assert status == 1 and "3 verschillen" in uitvoer
    assert "gewogen.irr.waarde" in uitvoer and "gewogen.irr.status" in uitvoer
    assert "omgekeerde_toets.vaste_invoer.peildatum.dag" in uitvoer

    _execute(test_database_url, "UPDATE analytics.runs SET calculation_version = 99")
    status, _, fout = analyse("herhaal", run)
    assert status == 1 and "Opgeslagen rekenversie 99" in fout
    assert f"huidige rekenversie {CALCULATION_VERSION}" in fout
    assert f"contractversie {CONTRACTVERSIE}" in fout


def _decimale_api_waarden(waarde: Json) -> Json:
    if isinstance(waarde, bool):
        return waarde
    if isinstance(waarde, int | Decimal):
        return str(waarde)
    if isinstance(waarde, dict):
        return {veld: _decimale_api_waarden(item) for veld, item in waarde.items()}
    if isinstance(waarde, list):
        return [_decimale_api_waarden(item) for item in waarde]
    return waarde


# Vaste referentie uit `toon` in artifacts/analyse-r1-integration.log, regels 206-209, 263-266
# en 271-280: dezelfde synthetische ouder en EBIT-margevariant uit test_varianten_en_identiteit.
# `toon` was voor die rijen byte-gelijk aan main (937e430, artifacts/analyse-r1-toon-diff.log).


# K(q) zijn de twee koopgrenzen die test_analyses_per_effect zelf in beide runs opslaat.


def _exacte_koopgrenzen(test_database_url: str, ouder: str, variant: str) -> None:
    # De prijzen zijn op centen gelijk. Alleen de exacte gelijkheid haalt de norm.
    for run, grens in (
        (ouder, Decimal("50")),
        (variant, Decimal("49.99999999999999999999999999999")),
    ):
        _execute(
            test_database_url,
            """UPDATE analytics.runs SET calculation_version = 3,
                resolved_input = (resolved_input #- '{waarden,houdgrens}')
                    - ARRAY['aanvullend', 'oudernormen'],
                output = jsonb_set(
                    jsonb_set(output, '{gewogen,koopgrens,waarde}', CAST(:grens AS jsonb)),
                    '{calculation_version}', '3'
                ) - ARRAY['houdgrens', 'houdprijs', 'modelzone', 'q_toets', 'zonevergelijking',
                    'grensafstanden', 'uitkeringsrendement', 'alternatieven',
                    'gewicht_verliesscenarios', 'positielimiet', 'gevoeligheden', 'historie',
                    'modelverdeling', 'waardering']
                WHERE id = :id""",
            grens=str(grens),
            id=UUID(run),
        )


_ADVIES = {
    "uitkomst": "HOUDEN",
    "these": "De kasstroom ondersteunt de positie.",
    "dragende_aannames": ["EBIT-marge 10%"],
    "tegenbewijs": "Een terugval onder 8% ontkracht de these.",
    "auteur": "Integratieproef",
}


def test_advies_en_beslissing_per_run(  # noqa: PLR0913, PLR0915, PLR0917 — transports en DB-rechten in één proef
    runtime: Runtime,
    app_runtime: Runtime,
    analyse: Analyse,
    test_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    effect = _security(runtime)
    ander_effect = _security(runtime, ASML)
    snapshot = _snapshot(runtime, effect)
    aannames = _aannames()
    ouder = _nieuwe_run(analyse, snapshot, effect, aannames)
    _marge(aannames)
    variant = _variant(analyse, ouder, aannames)
    ander = _nieuwe_run(analyse, _snapshot(runtime, ander_effect), ander_effect, _aannames())
    _exacte_koopgrenzen(test_database_url, ouder, variant)

    def advies(run: str, **overrides: object) -> tuple[int, str, str]:
        return vooraf_vullen_cli(app_runtime, run, _ADVIES | overrides)

    client = _client(app_runtime)
    basis = f"/api/v1/securities/{effect}/analyses"
    ouderpad = f"{basis}/{ouder}"
    besluitpad = f"{ouderpad}/decisions"

    def detail(pad: str = ouderpad) -> dict[str, Any]:
        response = client.get(pad, headers=_HEADERS)
        assert response.status_code == 200, response.text
        return cast("dict[str, Any]", response.json())

    def besluit(pad: str, keuze: str, reden: str, advies_id: str | None = None) -> dict[str, Any]:
        response = client.post(
            pad,
            headers=_HEADERS,
            json={
                "keuze": keuze,
                "reden": reden,
                "aanbeveling_id": advies_id,
            },
        )
        assert response.status_code == 201, response.text
        return cast("dict[str, Any]", response.json())

    toon_voor = _geslaagd(analyse("toon", ouder))
    los = besluit(besluitpad, "HOUDEN", "Eerst zonder advies")
    assert (los["keuze"], los["reden"], los["aanbeveling_id"]) == (
        "HOUDEN",
        "Eerst zonder advies",
        None,
    )
    assert advies(variant, uitkomst="KOPEN")[0] == 1
    a_id = _geslaagd(advies(ouder, uitkomst="KOPEN")).split()[1]
    a = detail()["aanbevelingen"][0]
    assert a == _ADVIES | {
        "uitkomst": "KOPEN",
        "id": a_id,
        "tijdstip": a["tijdstip"],
        "onderbouwing": [],
        "documentmelding": None,
    }
    eerste = besluit(besluitpad, "KOPEN", "Op de koopgrens", a_id)
    b_id = _geslaagd(advies(ouder, these="Herziene aanhoudthese.")).split()[1]
    tweede = besluit(besluitpad, "NIET KOPEN", "Ik wacht op nieuwe cijfers", b_id)
    resultaat = detail()
    assert [row["id"] for row in resultaat["aanbevelingen"]] == [b_id, a_id]
    assert resultaat["aanbevelingen"][0]["these"] == "Herziene aanhoudthese."
    assert resultaat["aanbevelingen"][1] == a
    assert resultaat["beslissingen"] == [tweede, eerste, los]
    assert _geslaagd(analyse("toon", ouder)) == toon_voor
    lijst = client.get(basis, headers=_HEADERS).json()
    assert lijst[1] == resultaat["samenvatting"]
    assert (lijst[1]["uitkomst"], lijst[1]["keuze"]) == ("HOUDEN", "NIET KOPEN")
    assert {"aanbevelingen", "beslissingen"}.isdisjoint(lijst[1])

    _execute(
        test_database_url,
        """
        UPDATE analytics.runs SET output = jsonb_set(output, '{gewogen,koopgrens}',
            '{"status":"geblokkeerd","redenen":["Proefblokkade"]}'::jsonb) WHERE id = :id
        """,
        id=UUID(variant),
    )
    assert advies(variant, uitkomst="KOPEN")[0] == 1
    variant_id = _geslaagd(advies(variant)).split()[1]
    assert (
        besluit(f"{basis}/{variant}/decisions", "KOPEN", "Eigen afweging", variant_id)["keuze"]
        == "KOPEN"
    )

    invoer = {"keuze": "HOUDEN", "reden": "Proef"}
    assert client.post(besluitpad, json=invoer).status_code == 401
    assert (
        client.post(f"{basis}/{ander}/decisions", headers=_HEADERS, json=invoer).status_code == 404
    )
    assert (
        client.post(
            besluitpad,
            headers=_HEADERS,
            json=invoer
            | {
                "aanbeveling_id": variant_id,
            },
        ).status_code
        == 404
    )
    assert detail() == resultaat

    ander_pad = f"/api/v1/securities/{ander_effect}/analyses/{ander}"
    ander_id = _geslaagd(advies(ander)).split()[1]
    besluit(f"{ander_pad}/decisions", "HOUDEN", "Tweede dossier", ander_id)
    ander_voor = detail(ander_pad)
    for sql in (
        "UPDATE equity_intelligence.recommendations SET these = 'gewijzigd'",
        "UPDATE equity_intelligence.decisions SET reden = 'gewijzigd'",
        "DELETE FROM equity_intelligence.recommendations",
        "DELETE FROM equity_intelligence.decisions",
        f"SELECT equity_intelligence.delete_analysis_records('{effect}')",
    ):
        with pytest.raises(ProgrammingError) as geweigerd:
            _execute(_app_url(test_database_url), sql)
        assert getattr(geweigerd.value.orig, "sqlstate", None) == "42501"
    assert detail() == resultaat
    assert client.delete(f"/api/v1/securities/{effect}", headers=_HEADERS).status_code == 204
    assert client.get(ouderpad, headers=_HEADERS).status_code == 404
    assert detail(ander_pad) == ander_voor
    for table in ("recommendations", "decisions"):
        assert _scalar(test_database_url, f"SELECT count(*) FROM equity_intelligence.{table}") == 1  # noqa: S608


def _h1_invoer(verkoop: str | None = None) -> Document:
    invoer = _invoer(jaren=(replace(JAAR, ebitmarge=Decimal(".11")),))
    if verkoop is not None:
        invoer = _met_verkoop(invoer, _verkoop(verkoop))
    document = cast(Document, json_waarde(replace(invoer, p0=Decimal(100))))
    document.pop("verliesbudget")
    document.pop("concentratiegrens")
    document["p0"] = {"waarde": 100, "reden": "Proefkoers"}
    document["opening"] = {
        veld: {"waarde": waarde, "reden": "Proefstand"}
        for veld, waarde in cast(Document, document["opening"]).items()
    }
    for veld in ("stresspad", "core_fcfe_referentie"):
        document[veld] = {"waarde": document[veld], "reden": "Proefinvoer"}
    return document


@pytest.mark.parametrize(
    ("verkoop", "houdgrens", "zone", "toets"),
    (
        ("109.99999995", ".05", "KOPEN", "q gehaald"),
        ("109.99999980", ".05", "HOUDEN", "q niet gehaald"),
    ),
)
def test_v4_advies_volgt_opgeslagen_q_toets(  # noqa: PLR0913, PLR0917 — fixtures en grensgevallen
    runtime: Runtime,
    analyse: Analyse,
    client: TestClient,
    verkoop: str,
    houdgrens: str | None,
    zone: str | None,
    toets: str,
) -> None:
    effect = _security(runtime)
    aannames = _h1_invoer(verkoop)
    aannames["houdgrens"] = houdgrens
    run = _nieuwe_run(analyse, _snapshot(runtime, effect), effect, aannames)
    detail = client.get(f"/api/v1/securities/{effect}/analyses/{run}", headers=_HEADERS).json()
    assert detail["modelzone"]["waarde"] == zone
    assert detail["samenvatting"]["q_bij_p0"] == toets
    if houdgrens is None:
        assert (
            detail["modelzone"]["status"] == detail["houdprijs"]["status"] == "niet van toepassing"
        )
    with runtime.dossier() as dossier:
        opgeslagen = dossier.analytics.toon(UUID(run))
    assert cast(Document, opgeslagen.uitvoer["q_toets"])["status"] == toets
    advies = AanbevelingInput("KOPEN", "Proefthese", ("Proefaanname",), "Tegenbewijs", "Proef")
    if toets == "q gehaald":
        assert vooraf_vullen(runtime.dossier, UUID(run), advies).uitkomst == "KOPEN"
    else:
        with pytest.raises(ValueError, match="KOPEN vereist q gehaald"):
            vooraf_vullen(runtime.dossier, UUID(run), advies)
