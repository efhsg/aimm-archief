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
from sqlalchemy.exc import IntegrityError
from test_evidence_integration import FakeEodhd
from test_evidence_normalization import fundamentals_payload
from test_kalender_integration import _legacy_identifier
from test_kalender_integration import _security as _with_listings
from test_security_identity import AHOLD, ASML

from aimm.application import cli, use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import AuthSettings, Settings
from aimm.application.http import build_app
from aimm.evidence.adapters.eodhd import EodhdClient
from aimm.evidence.adapters.postgres import PostgresEvidenceStore
from aimm.evidence.contracts import (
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


def _observation_id(out: str) -> UUID:
    return UUID(out.split("waarneming ", 1)[1].split(":", 1)[0])


def _observations(runtime: Runtime, security_id: UUID) -> tuple[ManualObservation, ...]:
    company_id = use_cases.get_security(runtime.securities, security_id).company_id
    with runtime.evidence() as evidence:
        return evidence.manual_observations(company_id)


def _scalar(url: str, query: str) -> object:
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            return connection.execute(text(query)).scalar_one()
    finally:
        engine.dispose()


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
    _, report, _ = _cli(runtime, capsys, "bevestiging", str(security_id))

    assert [status for status, _, _ in (year, quarter, stand, shares)] == [0, 0, 0, 0]
    year_id = _observation_id(year[1])
    assert year[1] == (
        f"Vastgelegd: waarneming {year_id}: netto_omzet boekjaar 2025 (2024-12-30 t/m "
        "2025-12-28) 1000 EUR — bron.txt passage 1, reden: resultatenrekening\n"
    )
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
    lines = report.splitlines()
    assert "netto_omzet boekjaar 2025: één bron" in lines
    assert f"  document 1000 EUR — waarneming {year_id}, bron.txt passage 1" in lines
    assert "netto_omzet kwartaal 2025-Q1: één bron" in lines
    assert "liquide_middelen op 2025-12-28: één bron" in lines
    assert "aandelen_uitstaand op 2025-12-28: één bron" in lines
    assert lines[-1] == (
        "Totaal: leidend 0, bevestigd 0, afgeleid 0, conflict 0, één bron 4, niet gekoppeld 0"
    )


def test_elk_weigergeval_geeft_een_reden_en_schrijft_niets(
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
    assert client.delete(_documents(security_id, withdrawn), headers=_HEADERS).status_code == 200
    before = _counts(test_database_url)

    refused: dict[str, tuple[tuple[str, ...], dict[str, str]]] = {
        "Onbekend begrip 'omzet'": ((), {"concept": "omzet"}),
        # Vervallen in catalogusversie 6.
        "Onbekend begrip 'rentelasten_splitsing'": ((), {"concept": "rentelasten_splitsing"}),
        "Onbekend begrip 'opname_aflossing_schuld_bruto'": (
            (),
            {"concept": "opname_aflossing_schuld_bruto"},
        ),
        "heeft eenheid bedrag_per_aandeel; alleen bedrag of aantal": ((), {"concept": "wpa_ifrs"}),
        "Waarde 'twaalf' is geen getal": ((), {"value": "twaalf"}),
        "netto_omzet is niet-negatief": ((), {"value": "-5"}),
        "Valuta is verplicht": (("--valuta", ""), {}),
        "Valuta 'eur' is geen code van drie hoofdletters": (("--valuta", "eur"), {}),
        "Geen valuta bij aandelen_uitstaand": ((), {"concept": "aandelen_uitstaand"}),
        "Periode '2024' staat niet in de actuele kalender": ((), {"period": "2024"}),
        "Periode '2025-Q2' staat niet in de actuele kalender": ((), {"period": "2025-Q2"}),
        "hoort niet bij dit effect": (("--document", elsewhere), {}),
        "Document bron.txt is ingetrokken": (("--document", withdrawn), {}),
        "Positie 0 bestaat niet": (("--positie", "0"), {}),
        "Positie 3 bestaat niet; bron.txt heeft 2 passages": (("--positie", "3"), {}),
        "Reden is verplicht": (("--reden", " "), {}),
        "Geen eodhd-waarde voor netto_omzet boekjaar 2025": (("--corrigeert", "eodhd"), {}),
    }
    results = {
        reason: _record(runtime, capsys, security_id, document_id, *extra, **fields)
        for reason, (extra, fields) in refused.items()
    }

    assert {reason: (status, out) for reason, (status, out, _) in results.items()} == {
        reason: (1, "") for reason in refused
    }
    for reason, (_, _, err) in results.items():
        assert reason in err, (reason, err)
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
    observation_id = str(_observation_id(_record(runtime, capsys, security_id, document_id)[1]))

    def withdraw(effect: UUID, reason: str = "tikfout") -> tuple[int, str, str]:
        return _cli(
            runtime, capsys, "waarneming", "intrekken", str(effect), observation_id,
            "--reden", reason,
        )  # fmt: skip

    elsewhere = withdraw(other)
    empty = withdraw(security_id, " ")
    unknown = _cli(
        runtime, capsys, "waarneming", "intrekken", str(security_id), str(UUID(int=7)),
        "--reden", "x",
    )  # fmt: skip
    done = withdraw(security_id)
    again = withdraw(security_id)
    _, report, _ = _cli(runtime, capsys, "bevestiging", str(security_id))

    assert (elsewhere[0], empty[0], unknown[0], again[0]) == (1, 1, 1, 1)
    assert "hoort bij een andere onderneming dan dit effect" in elsewhere[2]
    assert "Reden is verplicht" in empty[2]
    assert f"Waarneming {UUID(int=7)} bestaat niet" in unknown[2]
    assert f"Waarneming {observation_id} is al ingetrokken" in again[2]
    assert done[0] == 0
    assert done[1].startswith(f"Ingetrokken: waarneming {observation_id}: netto_omzet")
    assert done[1].rstrip().endswith("reden: tikfout")
    (stored,) = _observations(runtime, security_id)
    assert (stored.withdrawal_reason, stored.withdrawn_at is not None) == ("tikfout", True)
    assert _counts(test_database_url) == [1, 1, 0, 1]
    assert report.splitlines()[-1] == (
        "Totaal: leidend 0, bevestigd 0, afgeleid 0, conflict 0, één bron 0, niet gekoppeld 0"
    )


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
    status, out, err = _record(
        runtime, capsys, security_id, document_id, "--corrigeert", "eodhd", value="999"
    )
    _, report, _ = _cli(runtime, capsys, "bevestiging", str(security_id))
    _, again, _ = _cli(runtime, capsys, "bevestiging", str(security_id))

    assert refused[0] == 1
    assert "Geen esef-waarde voor netto_omzet boekjaar 2025" in refused[2]
    assert status == 0, err
    delivery = imported.record.delivery_id
    path = "Financials.Income_Statement.yearly.2025-12-31.totalRevenue"
    corrects = f"; corrigeert eodhd 1000.00 — levering {delivery}, {path}"
    assert out.rstrip().endswith(corrects)
    (stored,) = _observations(runtime, security_id)
    assert stored.disputed is not None
    assert (stored.disputed.source, stored.disputed.origin, stored.disputed.source_path) == (
        "eodhd",
        str(delivery),
        path,
    )
    assert stored.disputed.value == Decimal("1000.00")
    lines = report.splitlines()
    assert "netto_omzet boekjaar 2025: conflict — eodhd 1000.00, document 999" in lines
    assert f"  document 999 EUR — waarneming {stored.id}, bron.txt passage 1{corrects}" in lines
    assert report == again
    assert calls == []
    assert len(eodhd.urls) == 1
    assert (
        _scalar(test_database_url, "SELECT count(*) FROM evidence.financial_observations")
        == provider_rows
    )


def test_document_met_een_ingetrokken_waarneming_wordt_ingetrokken_en_niet_gewist(
    runtime: Runtime,
    client: TestClient,
    capsys: pytest.CaptureFixture[str],
    test_database_url: str,
    tmp_path: Path,
) -> None:
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    referenced = _upload(client, security_id)
    loose = _upload(client, security_id, b"Los document.\n\nZonder verwijzing.\n")
    observation = _observation_id(_record(runtime, capsys, security_id, referenced)[1])
    withdraw = (str(security_id), str(observation), "--reden", "tikfout")
    assert _cli(runtime, capsys, "waarneming", "intrekken", *withdraw)[0] == 0
    passages = _scalar(test_database_url, "SELECT count(*) FROM evidence.document_passages")

    first = client.delete(_documents(security_id, referenced), headers=_HEADERS)
    second = client.delete(_documents(security_id, referenced), headers=_HEADERS)
    wiped = client.delete(_documents(security_id, loose), headers=_HEADERS)
    listed = client.get(_documents(security_id), headers=_HEADERS).json()
    passage = client.get(f"{_documents(security_id, referenced)}/passages/1", headers=_HEADERS)
    download = client.get(_documents(security_id, referenced), headers=_HEADERS)
    readded = client.post(
        _documents(security_id),
        params={"filename": "opnieuw.txt", "source_type": "jaarverslag"},
        content=_TEXT,
        headers=_HEADERS | {"Content-Type": "text/plain"},
    )

    assert first.status_code == 200
    withdrawn_at = first.json()["withdrawn_at"]
    assert withdrawn_at is not None
    assert (first.json()["id"], second.status_code) == (referenced, 200)
    assert second.json()["withdrawn_at"] == withdrawn_at
    assert wiped.status_code == 204
    assert [(d["id"], d["withdrawn_at"]) for d in listed] == [(referenced, withdrawn_at)]
    assert passage.json()["text"] == "Resultatenrekening, synthetisch."
    assert download.content == _TEXT
    assert (readded.status_code, readded.json()["id"]) == (200, referenced)
    assert readded.json()["withdrawn_at"] == withdrawn_at
    # Passages van het gewiste document zijn weg, die van het ingetrokken document niet.
    assert _scalar(test_database_url, "SELECT count(*) FROM evidence.document_passages") == (
        int(str(passages)) - 2
    )
    assert _counts(test_database_url) == [1, 1, 1, 1]
    sha = str(listed[0]["sha256"])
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
                pytest.raises(IntegrityError, match="fk_manual_observations_document"),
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
    assert deleted.status_code == 200
    assert deleted.json()["withdrawn_at"] is not None
    assert _counts(test_database_url) == [1, 0, 1, 1]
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
            outcomes["record"] = str(error)

    def delete() -> None:
        outcomes["delete"] = use_cases.delete_document(
            runtime.evidence,
            runtime.document_storage,
            runtime.document_file_lock,
            security_id,
            document_id,
        )

    _race(
        runtime,
        monkeypatch,
        delete_first,
        threading.Thread(target=record),
        threading.Thread(target=delete),
    )

    if delete_first:
        assert outcomes["delete"] is None
        assert outcomes["record"] == f"Document {document_id} hoort niet bij dit effect"
        assert _counts(test_database_url) == [0, 0, 0, 0]
    else:
        assert isinstance(outcomes["record"], ManualObservation)
        withdrawn = outcomes["delete"]
        assert isinstance(withdrawn, Document)
        assert withdrawn.withdrawn_at is not None
        assert _counts(test_database_url) == [1, 0, 1, 1]
    orphans = _scalar(
        test_database_url,
        "SELECT count(*) FROM evidence.manual_observations o "
        "LEFT JOIN evidence.documents d ON d.id = o.document_id WHERE d.id IS NULL",
    )
    assert orphans == 0


def test_gelijktijdig_intrekken_weigert_daarna_een_nieuwe_waarneming(
    runtime: Runtime, client: TestClient, monkeypatch: pytest.MonkeyPatch, test_database_url: str
) -> None:
    """Met een bestaande verwijzing trekt verwijderen het document in; wie daarop wachtte
    om vast te leggen, ziet na de lock de intrekking en legt niets vast."""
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
            outcomes["record"] = str(error)

    def delete() -> None:
        outcomes["delete"] = use_cases.delete_document(
            runtime.evidence,
            runtime.document_storage,
            runtime.document_file_lock,
            security_id,
            document_id,
        )

    _race(
        runtime,
        monkeypatch,
        True,  # verwijderen vergrendelt eerst
        threading.Thread(target=record),
        threading.Thread(target=delete),
    )

    assert isinstance(outcomes["delete"], Document)
    assert outcomes["record"] == "Document bron.txt is ingetrokken"
    assert _counts(test_database_url) == [1, 0, 1, 1]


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

    status, out, err = _record(runtime, capsys, security_id, document_id)
    before = _counts(test_database_url)
    refused = _record(runtime, capsys, security_id, document_id, "--corrigeert", "eodhd")

    assert status == 0, err
    (stored,) = _observations(runtime, security_id)
    assert stored.id == _observation_id(out)
    assert stored.value == Decimal(1000)
    assert refused[0] == 1
    assert "heeft 2 geldige eodhd-identifiers; verwacht precies één" in refused[2]
    assert _counts(test_database_url) == before
    assert calls == []
