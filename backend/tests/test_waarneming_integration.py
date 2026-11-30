"""Handmatige waarnemingen met documentvindplaats (F2.9) tegen PostgreSQL.

Risico's: een ongeldige waarneming die toch wordt opgeslagen, een correctie zonder of met
een willekeurige betwiste waarde, een ingetrokken waarneming die meetelt, een document met
een verwijzing dat toch wordt gewist (ook bij een gelijktijdige waarneming of met de
rechten van `aimm_app`), en een leespad dat een leverancier aanroept.
"""

import json
import socket
import threading
import time
import urllib.request
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import NoReturn
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, make_url, text
from sqlalchemy.exc import ProgrammingError
from test_evidence_integration import FakeEodhd
from test_evidence_normalization import fundamentals_payload
from test_kalender_integration import _legacy_identifier
from test_kalender_integration import _security as _with_listings
from test_security_identity import AHOLD, ASML

from aimm.application import cli, use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import AuthSettings, Settings
from aimm.application.http import build_app
from aimm.application.verwijderen import Bevestiging, GevolgenGewijzigdError, document_verwijderen
from aimm.evidence.adapters.eodhd import EodhdClient
from aimm.evidence.adapters.postgres import PostgresEvidenceStore
from aimm.evidence.contracts import (
    Confirmation,
    Document,
    FinancialPeriodKind,
    FiscalPeriodInput,
    InvalidObservationError,
    ManualObservation,
    ObservationInput,
)
from aimm.securities.contracts import CreateSecurity, ProviderIdentifierInput

pytestmark = pytest.mark.integration

_KEY = "w" * 64
_HEADERS = {"Authorization": f"Bearer {_KEY}"}
_TEXT = b"Resultatenrekening, synthetisch.\n\nNetto-omzet 1.000.\n"
_NOW = datetime(2026, 11, 9, 12, tzinfo=UTC)
_FROM = date(2026, 1, 1)
_YEAR: tuple[FinancialPeriodKind, str, date, date] = (
    "boekjaar",
    "2025",
    date(2024, 12, 30),
    date(2025, 12, 28),
)
_Q1: tuple[FinancialPeriodKind, str, date, date] = (
    "kwartaal",
    "2025-Q1",
    date(2024, 12, 30),
    date(2025, 4, 20),
)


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


def _calendar(runtime: Runtime, security_id: UUID, eodhd_key: date | None = None) -> None:
    """Boekjaar 2025 (52 weken) en kwartaal 2025-Q1 (16 weken)."""
    for period in (
        FiscalPeriodInput(*_YEAR, "jaarverslag 2025, p. 2", eodhd_key),
        FiscalPeriodInput(*_Q1, "kwartaalbericht"),
    ):
        use_cases.record_fiscal_period(runtime.securities, runtime.evidence, security_id, period)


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


def _observation_id(runtime: Runtime, security_id: UUID) -> UUID:
    """Het ID van de enige waarneming van het effect."""
    (observation,) = _observations(runtime, security_id)
    return observation.id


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
    quarter = _record(
        runtime, capsys, security_id, document_id, "--positie", "2", period="2025-Q1", value="250"
    )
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

    assert [status for status, _, _ in (year, quarter, stand, shares)] == [0, 0, 0, 0]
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
        ("netto_omzet", "2025-Q1"): (
            "kwartaal", date(2024, 12, 30), date(2025, 4, 20), Decimal(250), "EUR",
            document_id, 2, "resultatenrekening", None,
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
    # Een documentjaar zonder andere bron is leidend (esef-leidend-5); een kwartaal niet.
    assert {key: c.status for key, c in found.items()} == {
        ("netto_omzet", "2025"): "leidend",
        ("netto_omzet", "2025-Q1"): "één bron",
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
    other = _security(runtime, ASML)
    _calendar(runtime, security_id)
    document_id = _upload(client, security_id)
    elsewhere = _upload(client, other)
    withdrawn = _upload(client, security_id, b"Ingetrokken bron.\n\nTweede passage.\n")
    assert _record(runtime, capsys, security_id, withdrawn)[0] == 0
    _withdraw_document(test_database_url, withdrawn)
    before = _counts(test_database_url)

    # Per regel één geval; dezelfde invoer met alleen deze afwijking slaagde hierboven.
    refused: dict[str, tuple[tuple[str, ...], dict[str, str]]] = {
        "begrip buiten de catalogus": ((), {"concept": "rentelasten_splitsing"}),  # sinds versie 6
        "verkeerde eenheid": ((), {"concept": "wpa_ifrs"}),
        "geen getal": ((), {"value": "twaalf"}),
        "negatief": ((), {"value": "-5"}),
        "geen valuta": (("--valuta", ""), {}),
        "ongeldige valuta": (("--valuta", "eur"), {}),
        "valuta bij een aantal": ((), {"concept": "aandelen_uitstaand"}),
        "periode buiten de kalender": ((), {"period": "2025-Q2"}),
        "document van een ander effect": (("--document", elsewhere), {}),
        "ingetrokken document": (("--document", withdrawn), {}),
        "positie buiten het document": (("--positie", "3"), {}),
        "geen reden": (("--reden", " "), {}),
        "correctie zonder betwiste waarde": (("--corrigeert", "eodhd"), {}),
    }
    results = {
        case: _record(runtime, capsys, security_id, document_id, *extra, **fields)
        for case, (extra, fields) in refused.items()
    }

    assert {case: (status, out, bool(err)) for case, (status, out, err) in results.items()} == {
        case: (1, "", True) for case in refused
    }
    assert _counts(test_database_url) == before


def test_intrekken_met_reden_en_de_bevestiging_telt_haar_niet_meer(
    runtime: Runtime,
    client: TestClient,
    capsys: pytest.CaptureFixture[str],
    test_database_url: str,
) -> None:
    security_id = _security(runtime)
    other = _security(runtime, ASML)
    _calendar(runtime, security_id)
    document_id = _upload(client, security_id)
    assert _record(runtime, capsys, security_id, document_id)[0] == 0
    observation_id = str(_observation_id(runtime, security_id))

    def withdraw(effect: UUID, reason: str = "tikfout") -> tuple[int, str, str]:
        return _cli(
            runtime, capsys, "waarneming", "intrekken", str(effect), observation_id,
            "--reden", reason,
        )  # fmt: skip

    elsewhere = withdraw(other)
    empty = withdraw(security_id, " ")
    assert _counts(test_database_url) == [1, 0, 0, 1]
    done = withdraw(security_id)
    again = withdraw(security_id)

    assert (elsewhere[0], empty[0], done[0], again[0]) == (1, 1, 0, 1)
    (stored,) = _observations(runtime, security_id)
    assert (stored.withdrawal_reason, stored.withdrawn_at is not None) == ("tikfout", True)
    assert _counts(test_database_url) == [1, 1, 0, 1]
    assert _confirmations(runtime, security_id) == {}


def test_correctie_bewaart_de_betwiste_eodhd_waarde_zonder_netwerk(
    runtime: Runtime,
    client: TestClient,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    test_database_url: str,
) -> None:
    eodhd = FakeEodhd()
    payload = fundamentals_payload(["2025-12-31"], [])
    eodhd.answers["fundamentals"] = (200, json.dumps(payload).encode())
    security_id = _security(runtime, AHOLD, ("eodhd", "VRZN.AS"))
    imported = use_cases.import_eodhd(
        runtime.securities,
        runtime.evidence,
        runtime.import_lock,
        EodhdClient("synthetische-sleutel", "http://eodhd.test/api", eodhd),
        security_id=security_id,
        dataset="fundamentals",
        force=True,
        now=_NOW,
    )
    assert imported.record is not None
    _calendar(runtime, security_id, date(2025, 12, 31))
    document_id = _upload(client, security_id)
    provider_rows = _scalar(
        test_database_url, "SELECT count(*) FROM evidence.financial_observations"
    )
    calls: list[object] = []

    def blocked(*args: object, **kwargs: object) -> NoReturn:
        calls.append(args)
        raise OSError("netwerk geblokkeerd")

    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(urllib.request, "urlopen", blocked)

    refused = _record(runtime, capsys, security_id, document_id, "--corrigeert", "esef")
    status, _, err = _record(
        runtime, capsys, security_id, document_id, "--corrigeert", "eodhd", value="999"
    )
    _, report, _ = _cli(runtime, capsys, "bevestiging", str(security_id))
    _, again, _ = _cli(runtime, capsys, "bevestiging", str(security_id))
    found = _confirmations(runtime, security_id)

    assert refused[0] == 1  # geen ESEF-waarde om te corrigeren
    assert status == 0, err
    delivery = imported.record.delivery_id
    path = "Financials.Income_Statement.yearly.2025-12-31.totalRevenue"
    (stored,) = _observations(runtime, security_id)
    assert stored.disputed is not None
    assert (stored.disputed.source, stored.disputed.origin, stored.disputed.source_path) == (
        "eodhd",
        str(delivery),
        path,
    )
    assert stored.disputed.value == Decimal("1000.00")
    revenue = found["netto_omzet", "2025"]
    assert revenue.status == "conflict"
    document = next(v for v in revenue.values if v.source == "document")
    assert (document.origin, document.observation.value) == (str(stored.id), Decimal(999))
    assert document.disputed == stored.disputed
    assert report == again  # lezen verandert niets
    assert calls == []
    assert len(eodhd.urls) == 1
    assert (
        _scalar(test_database_url, "SELECT count(*) FROM evidence.financial_observations")
        == provider_rows
    )


def test_document_met_alleen_een_ingetrokken_waarneming_gaat_na_bevestiging_met_haar_weg(
    runtime: Runtime,
    client: TestClient,
    capsys: pytest.CaptureFixture[str],
    test_database_url: str,
    tmp_path: Path,
) -> None:
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    referenced = _upload(client, security_id)
    assert _record(runtime, capsys, security_id, referenced)[0] == 0
    observation = _observation_id(runtime, security_id)
    withdraw = (str(security_id), str(observation), "--reden", "tikfout")
    assert _cli(runtime, capsys, "waarneming", "intrekken", *withdraw)[0] == 0
    path = _documents(security_id, referenced)

    unconfirmed = client.delete(path, headers=_HEADERS)
    too_low = client.delete(path, params=_confirmed(0), headers=_HEADERS)
    kept = _counts(test_database_url)
    deleted = client.delete(path, params=_confirmed(1), headers=_HEADERS)
    readded = client.post(
        _documents(security_id),
        params={"filename": "opnieuw.txt", "source_type": "jaarverslag"},
        content=_TEXT,
        headers=_HEADERS | {"Content-Type": "text/plain"},
    )

    assert (unconfirmed.status_code, too_low.status_code) == (409, 409)
    assert too_low.json()["gevolgen"] == {
        "uitkomst": "verwijderen",
        "waarnemingen": 1,
        "ingetrokken_keuzes": 0,
        "tegenhouders": [],
    }
    assert kept == [1, 1, 0, 1]
    assert deleted.status_code == 204
    assert _counts(test_database_url) == [0, 0, 0, 1]
    assert readded.status_code == 201
    assert readded.json()["withdrawn_at"] is None
    sha = str(readded.json()["sha256"])
    assert (tmp_path / "docs" / sha[:2] / sha).read_bytes() == _TEXT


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


def test_met_de_rechten_van_aimm_app_vastleggen_intrekken_en_nooit_wissen(
    runtime: Runtime,
    client: TestClient,
    capsys: pytest.CaptureFixture[str],
    test_database_url: str,
    tmp_path: Path,
) -> None:
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    document_id = _upload(client, security_id)
    url = _app_url(test_database_url)
    app = Runtime(Settings(database_url=url, documents_dir=tmp_path / "docs"))
    try:
        recorded = _record(app, capsys, security_id, document_id)
        deleted = _client(app).delete(_documents(security_id, document_id), headers=_HEADERS)
        engine = create_engine(url, hide_parameters=True)
        try:
            params = {"id": document_id}
            with (
                pytest.raises(ProgrammingError, match="permission denied"),
                engine.begin() as connection,
            ):
                user = connection.execute(text("SELECT current_user")).scalar_one()
                for table in ("document_passages", "document_extractions"):
                    connection.execute(
                        text(f"DELETE FROM evidence.{table} WHERE document_id = :id"),  # noqa: S608
                        params,
                    )
                connection.execute(text("DELETE FROM evidence.documents WHERE id = :id"), params)
        finally:
            engine.dispose()
    finally:
        app.dispose()
    privileges = _scalar(
        test_database_url,
        "SELECT array_agg(has_table_privilege('aimm_app', 'evidence.' || t, p) ORDER BY t, p) "
        "FROM unnest(array['manual_observations', 'observation_withdrawals', "
        "'document_withdrawals']) t, unnest(array['DELETE', 'INSERT', 'UPDATE']) p",
    )

    assert user == "aimm_app"
    assert recorded[0] == 0, recorded[2]
    assert deleted.status_code == 409
    assert _counts(test_database_url) == [1, 0, 0, 1]
    assert privileges == [False, True, False] * 3


def _race(
    runtime: Runtime,
    monkeypatch: pytest.MonkeyPatch,
    first_exclusive: bool,
    record: threading.Thread,
    delete: threading.Thread,
) -> None:
    """Laat wie eerst het document vergrendelt even wachten, en start dan de ander."""
    locked = threading.Event()
    original = PostgresEvidenceStore.lock_document

    def slow(
        store: PostgresEvidenceStore, security_id: UUID, document_id: UUID, *, exclusive: bool
    ) -> Document | None:
        found = original(store, security_id, document_id, exclusive=exclusive)
        if exclusive == first_exclusive and not locked.is_set():
            locked.set()
            time.sleep(0.5)  # de ander komt nu en moet op de lock wachten
        return found

    monkeypatch.setattr(PostgresEvidenceStore, "lock_document", slow)
    first, second = (delete, record) if first_exclusive else (record, delete)
    first.start()
    assert locked.wait(10)
    second.start()
    first.join(30)
    second.join(30)


@pytest.mark.parametrize("delete_first", [False, True])
def test_gelijktijdig_vastleggen_en_verwijderen_laat_nooit_een_waarneming_zonder_document(
    runtime: Runtime,
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    test_database_url: str,
    delete_first: bool,
) -> None:
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    document_id = UUID(_upload(client, security_id))
    outcomes: dict[str, object] = {}

    def record() -> None:
        try:
            outcomes["record"] = use_cases.record_observation(
                runtime.securities,
                runtime.evidence,
                security_id,
                ObservationInput("netto_omzet", "2025", "1000", "EUR", document_id, 1, "p. 1"),
                _NOW,
            )
        except InvalidObservationError as error:
            outcomes["record"] = error

    def delete() -> None:
        try:
            outcomes["delete"] = document_verwijderen(
                runtime.dossier,
                runtime.evidence,
                runtime.document_storage,
                runtime.document_file_lock,
                security_id,
                document_id,
                Bevestiging("verwijderen"),
            )
        except GevolgenGewijzigdError as error:
            outcomes["delete"] = error

    _race(
        runtime,
        monkeypatch,
        delete_first,
        threading.Thread(target=record),
        threading.Thread(target=delete),
    )

    if delete_first:
        assert outcomes["delete"] is None
        assert isinstance(outcomes["record"], InvalidObservationError)
        assert _counts(test_database_url) == [0, 0, 0, 0]
    else:
        # De waarneming kwam eerst: verwijderen zou meer wissen dan bevestigd.
        assert isinstance(outcomes["record"], ManualObservation)
        assert isinstance(outcomes["delete"], GevolgenGewijzigdError)
        assert _counts(test_database_url) == [1, 0, 0, 1]
    orphans = _scalar(
        test_database_url,
        "SELECT count(*) FROM evidence.manual_observations o "
        "LEFT JOIN evidence.documents d ON d.id = o.document_id WHERE d.id IS NULL",
    )
    assert orphans == 0


def test_gelijktijdig_verwijderen_weigert_daarna_een_nieuwe_waarneming(
    runtime: Runtime, client: TestClient, monkeypatch: pytest.MonkeyPatch, test_database_url: str
) -> None:
    """Verwijderen neemt de bestaande waarneming mee; wie daarop wachtte om vast te leggen,
    vindt na de lock geen document meer en legt niets vast."""
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    document_id = UUID(_upload(client, security_id))
    observation = ObservationInput("netto_omzet", "2025", "1000", "EUR", document_id, 1, "p. 1")
    use_cases.record_observation(
        runtime.securities, runtime.evidence, security_id, observation, _NOW
    )
    outcomes: dict[str, object] = {}

    def record() -> None:
        try:
            outcomes["record"] = use_cases.record_observation(
                runtime.securities, runtime.evidence, security_id, observation, _NOW
            )
        except InvalidObservationError as error:
            outcomes["record"] = error

    def delete() -> None:
        try:
            outcomes["delete"] = document_verwijderen(
                runtime.dossier,
                runtime.evidence,
                runtime.document_storage,
                runtime.document_file_lock,
                security_id,
                document_id,
                Bevestiging("verwijderen", waarnemingen=1),
            )
        except GevolgenGewijzigdError as error:
            outcomes["delete"] = error

    _race(
        runtime,
        monkeypatch,
        True,  # verwijderen vergrendelt eerst
        threading.Thread(target=record),
        threading.Thread(target=delete),
    )

    assert outcomes["delete"] is None
    assert isinstance(outcomes["record"], InvalidObservationError)
    assert _counts(test_database_url) == [0, 0, 0, 0]


def test_ambigue_eodhd_bron_weigert_alleen_een_correctie_zonder_request(
    runtime: Runtime,
    client: TestClient,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    test_database_url: str,
) -> None:
    """Twee geldige EODHD-identifiers uit bestaande gegevens: zonder correctie bepaalt de
    waarneming geen notering en lukt; een correctie op EODHD vraagt er precies één en wordt
    geweigerd."""
    security_id = _with_listings(runtime, AHOLD, (("eodhd", "AD.AS"),), ())
    _legacy_identifier(test_database_url, security_id, "XBRU", "AD.BR")
    _calendar(runtime, security_id, date(2025, 12, 31))
    document_id = _upload(client, security_id)
    calls: list[object] = []

    def blocked(*args: object, **kwargs: object) -> NoReturn:
        calls.append(args)
        raise OSError("netwerk geblokkeerd")

    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(urllib.request, "urlopen", blocked)

    status, _, err = _record(runtime, capsys, security_id, document_id)
    before = _counts(test_database_url)
    refused = _record(runtime, capsys, security_id, document_id, "--corrigeert", "eodhd")

    assert status == 0, err
    (stored,) = _observations(runtime, security_id)
    assert stored.value == Decimal(1000)
    assert refused[0] == 1
    assert _counts(test_database_url) == before
    assert calls == []
