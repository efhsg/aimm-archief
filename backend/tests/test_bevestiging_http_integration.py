"""Bevestiging, waarneming en keuze via HTTP (F2.9 dossier) tegen PostgreSQL, zonder netwerk.

Toetst de vertaling, niet opnieuw de regels van run 113 en 115. Risico's: een route zonder
toegangscontrole of die bij een weigering toch opslaat, een vreemd ID dat wordt geaccepteerd,
een keuze die na een import een andere waarde vastlegt dan de getoonde, een overzicht dat
een vereiste combinatie of de historie verliest of een periode afleidt, en een leespad dat
een leverancier aanroept.
"""

import socket
import urllib.request
from collections.abc import Iterator
from datetime import date
from pathlib import Path
from typing import Any, NoReturn
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from test_keuze_snapshot_integration import _import, _setup
from test_security_identity import ASML
from test_waarneming_integration import _HEADERS, _KEY, _client, _scalar, _security, _upload

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.evidence.contracts import FiscalPeriodInput

pytestmark = pytest.mark.integration

_ORIGIN = "http://aimm-test.localhost"
_UNKNOWN = UUID(int=9)


@pytest.fixture
def runtime(test_database_url: str, tmp_path: Path) -> Iterator[Runtime]:
    (tmp_path / "docs").mkdir()
    runtime = Runtime(Settings(database_url=test_database_url, documents_dir=tmp_path / "docs"))
    yield runtime
    runtime.dispose()


@pytest.fixture
def client(runtime: Runtime) -> TestClient:
    return _client(runtime)


def _block_network(monkeypatch: pytest.MonkeyPatch) -> list[object]:
    """Elke poging tot een netwerkverbinding faalt en wordt geteld."""
    calls: list[object] = []

    def blocked(*args: object, **kwargs: object) -> NoReturn:
        calls.append(args)
        raise OSError("netwerk geblokkeerd")

    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(urllib.request, "urlopen", blocked)
    return calls


def _base(security_id: UUID) -> str:
    return f"/api/v1/securities/{security_id}"


def _counts(url: str) -> object:
    """Waarnemingen, keuzes en hun intrekkingen."""
    return _scalar(
        url,
        "SELECT array[(SELECT count(*) FROM evidence.manual_observations), "
        "(SELECT count(*) FROM evidence.observation_withdrawals), "
        "(SELECT count(*) FROM evidence.choices), "
        "(SELECT count(*) FROM evidence.choice_withdrawals)]",
    )


def _confirmation(client: TestClient, security_id: UUID) -> dict[str, Any]:
    response = client.get(f"{_base(security_id)}/confirmation", headers=_HEADERS)
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def _row(body: dict[str, Any], concept: str, where: str) -> dict[str, Any]:
    """De regel van een begrip in een periode (label) of op een datum (ISO)."""
    return next(
        row
        for row in body["rows"]
        if row["concept"] == concept
        and (row["on_date"] == where or (row["period"] or {}).get("label") == where)
    )


def _observation(document_id: str, **fields: object) -> dict[str, object]:
    return {
        "concept": "resultaat_voor_belasting", "period": "2025", "value": "2895",
        "currency": "EUR", "document_id": document_id, "position": 1,
        "reason": "resultatenrekening",
    } | fields  # fmt: skip


def _choice(value: dict[str, Any], concept: str, **fields: object) -> dict[str, object]:
    """Een gebonden keuze voor precies deze bronwaarde uit het overzicht."""
    return {
        "concept": concept, "period": "2025", "source": value["source"], "reason": "proef",
        "origin": value["origin"], "source_path": value["source_path"], "value": value["value"],
    } | fields  # fmt: skip


def _value(row: dict[str, Any], source: str, path: str = "") -> dict[str, Any]:
    return next(v for v in row["values"] if v["source"] == source and path in v["source_path"])


def test_elke_route_vertaalt_zonder_netwerk_en_een_onbekend_effect_geeft_404(
    runtime: Runtime,
    client: TestClient,
    capsys: pytest.CaptureFixture[str],
    test_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    security_id, _, _ = _setup(runtime, client, capsys)
    base = _base(security_id)
    document_id = _upload(client, security_id, b"Andere tekst, synthetisch.\n")
    calls = _block_network(monkeypatch)  # ESEF- en EODHD-waarden staan lokaal
    revenue = _value(_row(_confirmation(client, security_id), "netto_omzet", "2025"), "document")

    # Bearer zonder Origin slaagt.
    observed = client.post(
        f"{base}/observations",
        json=_observation(document_id, concept="netto_omzet", value="999.0", corrects="eodhd"),
        headers=_HEADERS,
    )
    withdrawn = client.post(
        f"{base}/observations/{observed.json()['id']}/withdrawal",
        json={"reason": "tikfout"},
        headers=_HEADERS,
    )
    chosen = client.post(f"{base}/choices", json=_choice(revenue, "netto_omzet"), headers=_HEADERS)
    unchosen = client.post(
        f"{base}/choices/{chosen.json()['id']}/withdrawal",
        json={"reason": "toch niet"},
        headers=_HEADERS,
    )

    assert observed.status_code == 201, observed.text
    assert observed.json()["value"] == "999.0"
    assert observed.json()["disputed"]["source"] == "eodhd"
    assert observed.json()["location"] == "bron.txt passage 1"
    assert observed.json()["document_security_id"] == str(security_id)
    assert withdrawn.status_code == 200, withdrawn.text
    assert withdrawn.json()["withdrawal_reason"] == "tikfout"
    assert chosen.status_code == 201, chosen.text
    assert (chosen.json()["value"], chosen.json()["origin"]) == ("999", revenue["origin"])
    assert unchosen.status_code == 200, unchosen.text
    assert unchosen.json()["withdrawal_reason"] == "toch niet"
    before = _counts(test_database_url)
    unknown = _base(_UNKNOWN)
    for response in (
        client.get(f"{unknown}/confirmation", headers=_HEADERS),
        client.post(f"{unknown}/observations", json=_observation(document_id), headers=_HEADERS),
        client.post(
            f"{unknown}/observations/{observed.json()['id']}/withdrawal",
            json={"reason": "x"},
            headers=_HEADERS,
        ),
        client.post(f"{unknown}/choices", json=_choice(revenue, "netto_omzet"), headers=_HEADERS),
        client.post(
            f"{unknown}/choices/{chosen.json()['id']}/withdrawal",
            json={"reason": "x"},
            headers=_HEADERS,
        ),
    ):
        assert response.status_code == 404, response.text
    assert _counts(test_database_url) == before
    assert calls == []


def test_toegang_zoals_de_andere_routes_en_een_weigering_slaat_niets_op(
    runtime: Runtime,
    client: TestClient,
    capsys: pytest.CaptureFixture[str],
    test_database_url: str,
) -> None:
    security_id, _, observations = _setup(runtime, client, capsys)
    base = _base(security_id)
    document_id = _upload(client, security_id, b"Andere tekst, synthetisch.\n")
    writes = (
        (f"{base}/observations", _observation(document_id)),
        (f"{base}/observations/{observations['omzet']}/withdrawal", {"reason": "x"}),
        (f"{base}/choices", {"concept": "netto_omzet", "period": "2025", "source": "document",
                             "reason": "x"}),
        (f"{base}/choices/{UUID(int=1)}/withdrawal", {"reason": "x"}),
    )  # fmt: skip
    before = _counts(test_database_url)
    anonymous = TestClient(client.app)
    session = TestClient(client.app)
    unlocked = session.post("/api/v1/auth/unlock", json={"key": _KEY}, headers={"Origin": _ORIGIN})

    assert anonymous.get(f"{base}/confirmation").status_code == 401
    wrong_key = {"Authorization": "Bearer fout"}
    for path, body in writes:
        assert anonymous.post(path, json=body).status_code == 401
        assert anonymous.post(path, json=body, headers=wrong_key).status_code == 401
    assert unlocked.status_code == 204
    for path, body in writes:
        assert session.post(path, json=body).status_code == 403  # zonder Origin
        evil = {"Origin": "http://evil.localhost"}
        assert session.post(path, json=body, headers=evil).status_code == 403
        plain = {"Origin": _ORIGIN, "Content-Type": "text/plain"}
        assert session.post(path, content=str(body), headers=plain).status_code == 415
    assert _counts(test_database_url) == before
    # Een GET met sessiecookie en zonder body slaagt.
    assert session.get(f"{base}/confirmation").status_code == 200


def test_vreemde_ids_geven_422_zonder_wijziging(
    runtime: Runtime,
    client: TestClient,
    capsys: pytest.CaptureFixture[str],
    test_database_url: str,
) -> None:
    security_id, _, observations = _setup(runtime, client, capsys)
    other = _security(runtime, ASML)
    foreign_document = _upload(client, other, b"Document van een ander effect.\n")
    revenue = _value(_row(_confirmation(client, security_id), "netto_omzet", "2025"), "document")
    chosen = client.post(
        f"{_base(security_id)}/choices", json=_choice(revenue, "netto_omzet"), headers=_HEADERS
    )
    assert chosen.status_code == 201, chosen.text
    before = _counts(test_database_url)

    responses = {
        "hoort niet bij dit effect": client.post(
            f"{_base(security_id)}/observations",
            json=_observation(foreign_document),
            headers=_HEADERS,
        ),
        "Waarneming": client.post(
            f"{_base(other)}/observations/{observations['omzet']}/withdrawal",
            json={"reason": "x"},
            headers=_HEADERS,
        ),
        "Keuze": client.post(
            f"{_base(other)}/choices/{chosen.json()['id']}/withdrawal",
            json={"reason": "x"},
            headers=_HEADERS,
        ),
    }

    for message, response in responses.items():
        assert response.status_code == 422, response.text
        assert message in response.json()["detail"]
    assert "andere onderneming" in responses["Keuze"].json()["detail"]
    assert _counts(test_database_url) == before


def test_een_keuze_bindt_aan_de_getoonde_waarde(
    runtime: Runtime,
    client: TestClient,
    capsys: pytest.CaptureFixture[str],
    test_database_url: str,
) -> None:
    security_id, eodhd, _ = _setup(runtime, client, capsys)
    base = _base(security_id)
    # De fixture levert EODHD 1000 naast document 999; dezelfde verhouding als 100 en 99.
    shown = _value(_row(_confirmation(client, security_id), "netto_omzet", "2025"), "eodhd")
    _import(runtime, eodhd, security_id, "1000.00", revenue="1001.00")
    before = _counts(test_database_url)

    stale = client.post(f"{base}/choices", json=_choice(shown, "netto_omzet"), headers=_HEADERS)

    assert shown["value"] == "1000.00"
    assert stale.status_code == 422, stale.text
    assert "gewijzigd sinds het laden" in stale.json()["detail"]
    assert _counts(test_database_url) == before

    # Een jaar- en een kwartaalstand uit één levering op dezelfde datum.
    use_cases.record_fiscal_period(
        runtime.securities, runtime.evidence, security_id,
        FiscalPeriodInput("kwartaal", "2025-Q4", date(2025, 10, 6), date(2025, 12, 28),
                          "kwartaalbericht", date(2025, 12, 31)),
    )  # fmt: skip
    _import(runtime, eodhd, security_id, "1000.00", quarter_cash="999.00")
    cash = _row(_confirmation(client, security_id), "liquide_middelen", "2025-12-28")
    yearly, quarterly = _value(cash, "eodhd", ".yearly."), _value(cash, "eodhd", ".quarterly.")
    stored: list[tuple[str, str]] = []
    for value in (quarterly, yearly):
        response = client.post(
            f"{base}/choices", json=_choice(value, "liquide_middelen"), headers=_HEADERS
        )
        assert response.status_code == 201, response.text
        stored.append((response.json()["value"], response.json()["source_path"]))
        withdrawn = client.post(
            f"{base}/choices/{response.json()['id']}/withdrawal",
            json={"reason": "volgende"},
            headers=_HEADERS,
        )
        assert withdrawn.status_code == 200, withdrawn.text

    assert cash["status"] == "conflict"
    assert yearly["origin"] == quarterly["origin"]
    assert stored == [
        ("999.00", quarterly["source_path"]),
        ("1000.00", yearly["source_path"]),
    ]


def test_overzicht_toont_ontbrekend_en_kalendertekorten_zonder_afgeleide_periode(
    runtime: Runtime, client: TestClient
) -> None:
    security_id = _security(runtime)
    for label, start, end in (
        ("2024", date(2024, 1, 1), date(2024, 12, 29)),
        ("2025", date(2024, 12, 30), date(2025, 12, 28)),
    ):
        use_cases.record_fiscal_period(
            runtime.securities, runtime.evidence, security_id,
            FiscalPeriodInput("boekjaar", label, start, end, "jaarverslag"),
        )  # fmt: skip

    body = _confirmation(client, security_id)

    assert sorted(body["missing_sources"]) == ["eodhd", "esef"]
    revenue = _row(body, "netto_omzet", "2024")
    assert (revenue["status"], revenue["period_label"], revenue["values"]) == (
        "ontbrekend", "2024", [],
    )  # fmt: skip
    cash = _row(body, "liquide_middelen", "2025-12-28")
    assert (cash["status"], cash["period_label"]) == ("ontbrekend", "2025")
    reasons = [gap["reason"] for gap in body["gaps"]]
    assert any("2 afgesloten boekjaarperioden" in reason for reason in reasons), reasons
    assert any("heeft 0 van 4 kwartalen" in reason for reason in reasons), reasons
    assert any("netto_omzet" in gap["concepts"] for gap in body["gaps"])
    # Alleen combinaties in de kalender: geen afgeleide periode of datum.
    ends = {"2024-12-29", "2025-12-28"}
    for row in body["rows"]:
        assert row["period_label"] in {"2024", "2025"}, row
        assert row["on_date"] in ends if row["period"] is None else row["period"]["end"] in ends


def test_historie_blijft_zichtbaar_buiten_de_vereiste_perioden(
    runtime: Runtime, client: TestClient, test_database_url: str
) -> None:
    security_id = _security(runtime)
    base = _base(security_id)
    # Een boekjaar dat nog niet is afgesloten, is geen vereiste periode.
    use_cases.record_fiscal_period(
        runtime.securities, runtime.evidence, security_id,
        FiscalPeriodInput("boekjaar", "2099", date(2098, 12, 29), date(2099, 12, 27), "proef"),
    )  # fmt: skip
    document_id = _upload(client, security_id)
    observed = client.post(
        f"{base}/observations", json=_observation(document_id, period="2099"), headers=_HEADERS
    ).json()
    row = _row(_confirmation(client, security_id), "resultaat_voor_belasting", "2099")
    assert (row["status"], row["choice_needed"]) == ("één bron", True)
    [value] = row["values"]
    assert (value["choosable"], value["observation"]["id"]) == (True, observed["id"])
    chosen = client.post(
        f"{base}/choices",
        json=_choice(value, "resultaat_voor_belasting", period="2099"),
        headers=_HEADERS,
    ).json()

    client.post(
        f"{base}/observations/{observed['id']}/withdrawal",
        json={"reason": "tikfout"},
        headers=_HEADERS,
    )
    expired = _row(_confirmation(client, security_id), "resultaat_voor_belasting", "2099")
    client.post(
        f"{base}/choices/{chosen['id']}/withdrawal", json={"reason": "vervallen"}, headers=_HEADERS
    )
    after = _row(_confirmation(client, security_id), "resultaat_voor_belasting", "2099")

    assert (expired["status"], expired["values"]) == ("ontbrekend", [])
    assert [o["withdrawal_reason"] for o in expired["withdrawn"]] == ["tikfout"]
    assert (expired["current_choice"]["id"], expired["current_choice"]["expired"]) == (
        chosen["id"], True,
    )  # fmt: skip
    assert after["current_choice"] is None
    assert [c["withdrawal_reason"] for c in after["history"]] == ["vervallen"]
    assert [o["id"] for o in after["withdrawn"]] == [observed["id"]]
    assert _counts(test_database_url) == [1, 1, 1, 1]


def test_bewijs_van_een_ander_effect_van_de_onderneming_is_zichtbaar(
    runtime: Runtime, client: TestClient, test_database_url: str
) -> None:
    first = _security(runtime)
    second = _security(runtime, ASML)
    engine = create_engine(test_database_url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "UPDATE securities.securities SET company_id = "
                    "(SELECT company_id FROM securities.securities WHERE id = :first) "
                    "WHERE id = :second"
                ),
                {"first": first, "second": second},
            )
    finally:
        engine.dispose()
    use_cases.record_fiscal_period(
        runtime.securities, runtime.evidence, first,
        FiscalPeriodInput("boekjaar", "2025", date(2024, 12, 30), date(2025, 12, 28), "proef"),
    )  # fmt: skip
    document_id = _upload(client, first)
    observed = client.post(
        f"{_base(first)}/observations", json=_observation(document_id), headers=_HEADERS
    )
    assert observed.status_code == 201, observed.text

    row = _row(_confirmation(client, second), "resultaat_voor_belasting", "2025")

    [value] = row["values"]
    assert value["observation"]["document_id"] == document_id
    assert value["observation"]["document_security_id"] == str(first)
