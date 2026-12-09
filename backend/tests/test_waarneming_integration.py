"""Handmatige waarnemingen met documentvindplaats (F2.9) tegen PostgreSQL.

Risico's: een ongeldige waarneming die toch wordt opgeslagen, een correctie zonder of met
een willekeurige betwiste waarde, een ingetrokken waarneming die meetelt, een document met
een verwijzing dat toch wordt gewist (ook bij een gelijktijdige waarneming of met de
rechten van `aimm_app`), en een leespad dat een leverancier aanroept.
"""

from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, make_url, text
from test_esef_import_integration import FakeRegister, register_filing
from test_esef_normalization import LEI, fact, xbrl
from test_security_identity import AHOLD

from aimm.application import cli, use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import AuthSettings, Settings
from aimm.application.http import build_app
from aimm.evidence.adapters.esef import EsefSource
from aimm.evidence.contracts import Confirmation, ManualObservation
from aimm.securities.contracts import CreateSecurity, ProviderIdentifierInput

pytestmark = pytest.mark.integration

_KEY = "w" * 64
_HEADERS = {"Authorization": f"Bearer {_KEY}"}
_TEXT = b"Resultatenrekening, synthetisch.\n\nNetto-omzet 1.000.\n"
_NOW = datetime(2026, 11, 9, 12, tzinfo=UTC)
_FROM = date(2026, 1, 1)
# Boekjaar 2025 (52 weken), zoals de synthetische ESEF-filing van `_calendar` het noemt.
_Y2025 = "2024-12-30T00:00:00/2025-12-29T00:00:00"


@pytest.fixture
def runtime(test_database_url: str, tmp_path: Path) -> Iterator[Runtime]:
    (tmp_path / "docs").mkdir()
    runtime = Runtime(Settings(database_url=test_database_url, documents_dir=tmp_path / "docs"))
    yield runtime
    runtime.dispose()


def _client(runtime: Runtime) -> TestClient:
    auth = AuthSettings(api_key=SecretStr(_KEY), web_origin="http://aimm-test.localhost")
    return TestClient(build_app(runtime, auth))


@pytest.fixture
def client(runtime: Runtime) -> TestClient:
    return _client(runtime)


def _security(
    runtime: Runtime, request: CreateSecurity = AHOLD, *identifiers: tuple[str, str]
) -> UUID:
    listing = replace(
        request.listings[0],
        provider_identifiers=tuple(ProviderIdentifierInput(p, c, _FROM) for p, c in identifiers),
    )
    created = use_cases.create_security(runtime.securities, replace(request, listings=(listing,)))
    return created.id


def _calendar(runtime: Runtime, security_id: UUID, lei: str = LEI, currency: str = "EUR") -> None:
    """Boekjaar 2025 uit ESEF (`_esef`); het effect krijgt daarvoor ESEF-identifier `lei`,
    tenzij het er al een heeft."""
    listings = use_cases.get_security(runtime.securities, security_id).listings
    known = [i.code for x in listings for i in x.provider_identifiers if i.provider == "esef"]
    if known:
        lei = known[0]
    else:
        with runtime.securities() as securities:
            securities.add_provider_identifier(
                security_id, listings[0].id, ProviderIdentifierInput("esef", lei, _FROM)
            )
    _esef(runtime, security_id, lei, currency=currency)


def _esef(
    runtime: Runtime,
    security_id: UUID,
    lei: str = LEI,
    filing: tuple[str, str] = ("25", "2026-03-01 10:00:00"),
    currency: str = "EUR",
    **values: str,
) -> None:
    """Een synthetische ESEF-filing (ID, registratie) over boekjaar 2025 met de rentebaten
    (1000) en `values` (IFRS-naam: waarde); geen echte data. Balanstotaal en jaarresultaat
    in `currency` geven de rekenvaluta."""
    items = [fact(c, v, _Y2025) for c, v in ({"RevenueFromInterest": "1000"} | values).items()]
    if "Assets" not in values:
        items.append(fact("Assets", "9000", _Y2025.split("/")[1], f"iso4217:{currency}"))
    if "ProfitLoss" not in values:
        items.append(fact("ProfitLoss", "500", _Y2025, f"iso4217:{currency}"))
    for item in items:
        item["dimensions"]["entity"] = f"scheme:{lei}"
    register = FakeRegister()
    register.add(register_filing(filing[0], "2025-12-28", filing[1]), xbrl(*items).encode())
    outcomes = use_cases.import_reports(
        runtime.securities, runtime.evidence, runtime.import_lock,
        EsefSource(register, "http://gleif.test/api/v1", "http://filings.test"),
        security_id=security_id, force=True, report_id=None, now=_NOW,
    )  # fmt: skip
    assert [o.failed for o in outcomes] == [False]


def _documents(security_id: UUID, document_id: object = "") -> str:
    return f"/api/v1/securities/{security_id}/documents" + (
        f"/{document_id}" if document_id else ""
    )


def _upload(client: TestClient, security_id: UUID, content: bytes = _TEXT) -> str:
    """Een tekstbestand van twee passages; de TestClient draait de extractie na het antwoord."""
    response = client.post(
        _documents(security_id),
        params={"filename": "bron.txt", "source_type": "jaarverslag"},
        content=content,
        headers=_HEADERS | {"Content-Type": "text/plain"},
    )
    assert response.status_code in {200, 201}, response.text
    return str(response.json()["id"])


def _cli(runtime: Runtime, capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str, str]:
    capsys.readouterr()
    status = cli._run(runtime, cli._parser().parse_args(argv), None)
    out, err = capsys.readouterr()
    return status, out, err


def _record(  # noqa: PLR0913 — de waarnemingsvelden blijven expliciet
    runtime: Runtime,
    capsys: pytest.CaptureFixture[str],
    security_id: UUID,
    document_id: str,
    *extra: str,
    concept: str = "netto_omzet",
    period: str = "2025",
    value: str = "1000",
) -> tuple[int, str, str]:
    """`waarneming vastleggen`; zonder `--valuta` in `extra` geldt EUR."""
    currency = () if any(arg.startswith("--valuta") for arg in extra) else ("--valuta", "EUR")
    return _cli(
        runtime,
        capsys,
        "waarneming", "vastleggen", str(security_id), "--begrip", concept, "--periode", period,
        "--waarde", value, "--document", document_id, "--positie", "1",
        "--reden", "resultatenrekening", *currency, *extra,
    )  # fmt: skip


def _observations(runtime: Runtime, security_id: UUID) -> tuple[ManualObservation, ...]:
    company_id = use_cases.get_security(runtime.securities, security_id).company_id
    with runtime.evidence() as evidence:
        return evidence.manual_observations(company_id)


def _confirmations(runtime: Runtime, security_id: UUID) -> dict[tuple[str, object], Confirmation]:
    """De bevestiging per (begrip, periodelabel of datum), zoals `aimm bevestiging` haar leest."""
    view = use_cases.confirmation(runtime.securities, runtime.evidence, security_id, _NOW)
    return {
        (c.concept, c.period.label if c.period is not None else c.on_date): c
        for c in view.result.confirmations
    }


def _scalar(url: str, query: str) -> object:
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            return connection.execute(text(query)).scalar_one()
    finally:
        engine.dispose()


def _withdraw_document(url: str, document_id: str) -> None:
    """Als eigenaar: een waarneming alleen houdt verwijderen niet meer tegen."""
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            connection.execute(
                text("INSERT INTO evidence.document_withdrawals (document_id) VALUES (:id)"),
                {"id": document_id},
            )
    finally:
        engine.dispose()


def _confirmed(observations: int) -> dict[str, str | int]:
    return {"uitkomst": "verwijderen", "waarnemingen": observations, "ingetrokken_keuzes": 0}


def _counts(url: str) -> object:
    """Waarnemingen, intrekkingen van waarnemingen en van documenten, en documenten."""
    return _scalar(
        url,
        "SELECT array[(SELECT count(*) FROM evidence.manual_observations), "
        "(SELECT count(*) FROM evidence.observation_withdrawals), "
        "(SELECT count(*) FROM evidence.document_withdrawals), "
        "(SELECT count(*) FROM evidence.documents)]",
    )


def test_stromen_en_een_stand_worden_vastgelegd_en_teruggelezen(
    runtime: Runtime, client: TestClient, capsys: pytest.CaptureFixture[str]
) -> None:
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    document_id = _upload(client, security_id)

    year = _record(runtime, capsys, security_id, document_id)
    stand = _record(
        runtime, capsys, security_id, document_id, concept="liquide_middelen", value="7"
    )
    shares = _record(
        runtime,
        capsys,
        security_id,
        document_id,
        "--valuta=",
        "--positie",
        "2",
        concept="aandelen_uitstaand",
        value="881000000",
    )
    found = _confirmations(runtime, security_id)

    assert [status for status, _, _ in (year, stand, shares)] == [0, 0, 0]
    stored = {
        (o.concept, o.period_label): (
            o.period_kind,
            o.period_start,
            o.period_end,
            o.value,
            o.currency,
            str(o.document_id),
            o.position,
            o.reason,
            o.disputed,
        )
        for o in _observations(runtime, security_id)
    }
    assert stored == {
        ("netto_omzet", "2025"): (
            "boekjaar", date(2024, 12, 30), date(2025, 12, 28), Decimal(1000), "EUR",
            document_id, 1, "resultatenrekening", None,
        ),
        ("liquide_middelen", "2025"): (
            "boekjaar", None, date(2025, 12, 28), Decimal(7), "EUR",
            document_id, 1, "resultatenrekening", None,
        ),
        ("aandelen_uitstaand", "2025"): (
            "boekjaar", None, date(2025, 12, 28), Decimal(881000000), None,
            document_id, 2, "resultatenrekening", None,
        ),
    }  # fmt: skip
    year_id = next(
        o.id
        for o in _observations(runtime, security_id)
        if (o.concept, o.period_label) == ("netto_omzet", "2025")
    )
    stand_date = date(2025, 12, 28)
    # Een documentjaar zonder andere bron is leidend (esef-leidend-5).
    assert {key: c.status for key, c in found.items()} == {
        ("netto_omzet", "2025"): "leidend",
        ("rentebaten", "2025"): "leidend",
        ("nettowinst_gewone_aandeelhouders", "2025"): "leidend",
        ("liquide_middelen", stand_date): "leidend",
        ("aandelen_uitstaand", stand_date): "leidend",
    }
    assert [
        (v.source, v.origin, v.observation.value) for v in found["netto_omzet", "2025"].values
    ] == [("document", str(year_id), Decimal(1000))]


def test_elk_weigergeval_geeft_een_fout_en_schrijft_niets(
    runtime: Runtime,
    client: TestClient,
    capsys: pytest.CaptureFixture[str],
    test_database_url: str,
) -> None:
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    document_id = _upload(client, security_id)
    withdrawn = _upload(client, security_id, b"Ingetrokken bron.\n\nTweede passage.\n")
    assert _record(runtime, capsys, security_id, withdrawn)[0] == 0
    _withdraw_document(test_database_url, withdrawn)
    before = _counts(test_database_url)

    # Per regel één geval; dezelfde invoer met alleen deze afwijking slaagde hierboven.
    refused: dict[str, tuple[tuple[str, ...], dict[str, str]]] = {
        "ingetrokken document": (("--document", withdrawn), {})
    }
    results = {
        case: _record(runtime, capsys, security_id, document_id, *extra, **fields)
        for case, (extra, fields) in refused.items()
    }

    assert {case: (status, out, bool(err)) for case, (status, out, err) in results.items()} == {
        case: (1, "", True) for case in refused
    }
    assert _counts(test_database_url) == before


def _app_url(test_database_url: str) -> str:
    """De testdatabase met elke verbinding omgeschakeld naar aimm_app, zoals `api`."""
    membership = _scalar(
        test_database_url,
        "SELECT array[pg_has_role(current_user, 'aimm_app', 'SET'), "
        "pg_has_role(current_user, 'aimm_app', 'USAGE')]",
    )
    if membership != [True, False]:
        pytest.fail("aimm_test moet zonder overerving kunnen omschakelen naar aimm_app")
    as_app = make_url(test_database_url).update_query_dict({"options": "-c role=aimm_app"})
    return as_app.render_as_string(hide_password=False)
