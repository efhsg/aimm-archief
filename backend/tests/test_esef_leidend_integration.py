"""ESEF leidend (esef-leidend-2) tegen PostgreSQL, met nepregister en nepleverancier.

Synthetische bedragen. Risico's: misvormde controle-invoer in een opgeslagen filing die de
bevestiging laat falen (HTTP 500) of een import laat mislukken, een keuze bij `leidend`
of bij een controleblokkade die toch wordt opgeslagen, een leesactie die een leverancier
aanroept, een snapshot-ID dat bij gelijke inhoud verandert of bij een gewijzigde
controle-uitkomst gelijk blijft, en een oud snapshot dat bij lezen verandert.
"""

import socket
import urllib.request
from collections.abc import Iterator
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, NoReturn
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from test_esef_gewogen_aandelen import AHOLD_EPS, BASIC, DILUTED, block, tagged
from test_esef_import_integration import FakeRegister, register_filing
from test_esef_normalization import LEI, fact, xbrl
from test_evidence_integration import FakeEodhd
from test_keuze_snapshot_integration import _fundamentals
from test_security_identity import AHOLD
from test_waarneming_integration import _HEADERS, _cli, _client, _scalar, _security, _upload

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.evidence.adapters.eodhd import EodhdClient
from aimm.evidence.adapters.esef import EsefSource
from aimm.evidence.contracts import FiscalPeriodInput, SnapshotValue

pytestmark = pytest.mark.integration

_NOW = datetime(2026, 11, 11, 12, tzinfo=UTC)
_Y2025 = "2024-12-30T00:00:00/2025-12-29T00:00:00"
_Y2024 = "2024-01-01T00:00:00/2024-12-30T00:00:00"


@pytest.fixture
def runtime(test_database_url: str, tmp_path: Path) -> Iterator[Runtime]:
    (tmp_path / "docs").mkdir()
    runtime = Runtime(Settings(database_url=test_database_url, documents_dir=tmp_path / "docs"))
    yield runtime
    runtime.dispose()


@pytest.fixture
def client(runtime: Runtime) -> TestClient:
    return _client(runtime)


def _filing(cost_2024: str, cost_period: str = _Y2024, *extra: dict[str, Any]) -> bytes:
    """Filing 25 over 2025 met 2024 als vergelijkende cijfers. 2025 sluit aan (100 - 60 =
    40); de kostprijs van 2024 is `cost_2024` over `cost_period`, als tekst opgeslagen."""
    return xbrl(
        fact("Revenue", "100", _Y2025),
        fact("CostOfSales", "60", _Y2025),
        fact("GrossProfit", "40", _Y2025),
        fact("ProfitLossBeforeTax", "300", _Y2025),
        fact("CashFlowsFromUsedInOperatingActivities", "7", _Y2024),
        fact("Revenue", "90", _Y2024),
        fact("CostOfSales", cost_2024, cost_period),
        fact("GrossProfit", "30", _Y2024),
        *extra,
    ).encode()


def _import_esef(runtime: Runtime, register: FakeRegister, security_id: UUID) -> None:
    outcomes = use_cases.import_reports(
        runtime.securities, runtime.evidence, runtime.import_lock,
        EsefSource(register, "http://gleif.test/api/v1", "http://filings.test"),
        security_id=security_id, force=True, report_id=None, now=_NOW,
    )  # fmt: skip
    assert [o.failed for o in outcomes] == [False]  # een misvormde kostprijs breekt de import niet


def _setup(runtime: Runtime) -> tuple[UUID, FakeRegister]:
    """Ahold met ESEF en EODHD (alles 1000.00, omzet 101); kalender 2024 en 2025."""
    security_id = _security(runtime, AHOLD, ("eodhd", "VRZN.AS"), ("esef", LEI))
    eodhd = FakeEodhd()
    eodhd.answers["fundamentals"] = (200, _fundamentals(revenue="101.00"))
    use_cases.import_eodhd(
        runtime.securities, runtime.evidence, runtime.import_lock,
        EodhdClient("synthetische-sleutel", "http://eodhd.test/api", eodhd),
        security_id=security_id, dataset="fundamentals", force=True, now=_NOW,
    )  # fmt: skip
    register = FakeRegister()
    register.add(register_filing("25", "2025-12-28"), _filing("zestig"))
    _import_esef(runtime, register, security_id)
    for label, start, end, key in (
        ("2024", date(2024, 1, 1), date(2024, 12, 29), None),
        ("2025", date(2024, 12, 30), date(2025, 12, 28), date(2025, 12, 31)),
    ):
        use_cases.record_fiscal_period(
            runtime.securities, runtime.evidence, security_id,
            FiscalPeriodInput("boekjaar", label, start, end, "ESEF filing 25", key),
        )  # fmt: skip
    return security_id, register


def _block_network(monkeypatch: pytest.MonkeyPatch) -> list[object]:
    calls: list[object] = []

    def blocked(*args: object, **kwargs: object) -> NoReturn:
        calls.append(args)
        raise OSError("netwerk geblokkeerd")

    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(urllib.request, "urlopen", blocked)
    return calls


def _row(body: dict[str, Any], concept: str, label: str) -> dict[str, Any]:
    return next(r for r in body["rows"] if r["concept"] == concept and r["period_label"] == label)


def _choices(url: str) -> object:
    return _scalar(url, "SELECT count(*) FROM evidence.choices")


def test_misvormde_kostprijs_leidend_en_weigeringen_zonder_opslag_of_netwerk(
    runtime: Runtime,
    client: TestClient,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    test_database_url: str,
) -> None:
    security_id, _ = _setup(runtime)
    calls = _block_network(monkeypatch)
    base = f"/api/v1/securities/{security_id}"

    response = client.get(f"{base}/confirmation", headers=_HEADERS)
    refusals = [
        client.post(f"{base}/choices", json=body, headers=_HEADERS)
        for body in (
            {"concept": "resultaat_voor_belasting", "period": "2025", "source": "esef",
             "reason": "proef"},
            {"concept": "netto_omzet", "period": "2024", "source": "esef", "reason": "proef"},
        )
    ]  # fmt: skip
    status, _, err = _cli(
        runtime, capsys, "keuze", "vastleggen", str(security_id), "--begrip",
        "resultaat_voor_belasting", "--periode", "2025", "--bron", "esef", "--reden", "proef",
    )  # fmt: skip
    shown, report, _ = _cli(runtime, capsys, "bevestiging", str(security_id))

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["source_rule"] == "esef-leidend-2"
    by_year = {check["end"][:4]: check for check in body["checks"]}
    assert by_year["2024"]["outcome"] == "fout"
    assert "CostOfSales" in by_year["2024"]["paths"][0]
    assert "value: geen getal" in by_year["2024"]["reason"]
    assert (by_year["2024"]["outcome"], by_year["2025"]["outcome"]) == ("fout", "geslaagd")
    for concept in ("netto_omzet", "brutomarge"):
        blocked = _row(body, concept, "2024")
        assert (blocked["usable"], blocked["attention"]) == (False, "controleblokkade")
    cash = _row(body, "operationele_kasstroom", "2024")  # alleen de bedoelde blokkades
    pretax = _row(body, "resultaat_voor_belasting", "2025")
    revenue = _row(body, "netto_omzet", "2025")
    assert (cash["status"], cash["usable"], cash["attention"]) == ("leidend", True, None)
    assert (pretax["status"], pretax["usable"], pretax["choice_needed"]) == ("leidend", True, False)
    assert (revenue["status"], revenue["usable"]) == ("leidend", True)
    assert (
        revenue["notice"] == "EODHD wijkt af, informatief: boekjaar 101.00 EUR; ESEF 100 EUR telt"
    )
    assert [r.status_code for r in refusals] == [422, 422]
    assert "leidend" in refusals[0].json()["detail"]
    assert "geen keuze nodig" in refusals[0].json()["detail"]
    assert "omzeilt dat niet" in refusals[1].json()["detail"]
    assert status == 1
    assert "geen keuze nodig" in err
    assert _choices(test_database_url) == 0
    assert shown == 0
    lines = report.splitlines()
    automatic = "leidend — ESEF telt automatisch, zonder keuze"
    assert f"resultaat_voor_belasting boekjaar 2025: {automatic}" in lines
    assert "netto_omzet boekjaar 2024: leidend" in lines  # geblokkeerd: telt niet automatisch
    assert (_row(body, "netto_omzet", "2024")["automatic"], pretax["automatic"]) == (False, True)
    # De CLI toont dezelfde regels als HTTP: ook ontbrekend en de kalendertekorten.
    missing = [r for r in body["rows"] if r["status"] == "ontbrekend"]
    assert missing
    assert all(any(line.endswith(": ontbrekend") and r["concept"] in line for line in lines)
               for r in missing)  # fmt: skip
    assert body["gaps"]
    assert f"Kalendertekorten ({len(body['gaps'])}):" in lines
    assert all(f"  {gap['reason']} ({', '.join(gap['concepts'])})" in lines for gap in body["gaps"])
    shown_attention = sum(
        line.startswith("  toepassing: ") and "; aandacht nodig: " in line for line in lines
    )
    attention = sum(r["attention"] is not None for r in body["rows"])
    assert shown_attention == attention > 0
    assert any(line.endswith(f"aandacht nodig: {attention}") for line in lines)
    check = "  controle omzet_kostprijs_brutomarge filing 25 2024-01-01 t/m 2024-12-29: fout — "
    assert any(line.startswith(check) for line in lines)
    assert calls == []


def test_een_documentcorrectie_maakt_een_geblokkeerde_combinatie_bruikbaar_via_een_keuze(
    runtime: Runtime, client: TestClient
) -> None:
    security_id, _ = _setup(runtime)
    base = f"/api/v1/securities/{security_id}"
    document_id = _upload(client, security_id)
    observation = {
        "concept": "netto_omzet", "period": "2024", "value": "91", "currency": "EUR",
        "document_id": document_id, "position": 1, "reason": "jaarverslag", "corrects": "esef",
    }  # fmt: skip
    recorded = client.post(f"{base}/observations", json=observation, headers=_HEADERS)
    row = _row(client.get(f"{base}/confirmation", headers=_HEADERS).json(), "netto_omzet", "2024")
    document = next(v for v in row["values"] if v["source"] == "document")
    chosen = client.post(
        f"{base}/choices",
        json={
            "concept": "netto_omzet", "period": "2024", "source": "document",
            "reason": "documentcorrectie", "origin": document["origin"],
            "source_path": document["source_path"], "value": document["value"],
        },
        headers=_HEADERS,
    )  # fmt: skip
    after = _row(client.get(f"{base}/confirmation", headers=_HEADERS).json(), "netto_omzet", "2024")
    gross = _row(client.get(f"{base}/confirmation", headers=_HEADERS).json(), "brutomarge", "2024")

    assert recorded.status_code == 201, recorded.text
    assert (row["status"], row["usable"], row["attention"]) == (
        "conflict", False, "onopgelost conflict",
    )  # fmt: skip
    assert row["blocked"] is not None
    assert [(v["source"], v["choosable"]) for v in row["values"]] == [
        ("esef", False),
        ("document", True),
    ]
    assert chosen.status_code == 201, chosen.text
    assert (after["usable"], after["attention"], after["blocked"]) == (True, None, None)
    assert after["block_lifted"] == row["blocked"]
    assert [c["outcome"] for c in after["checks"]] == ["fout"]  # de bevinding blijft zichtbaar
    assert (gross["usable"], gross["attention"]) == (False, "controleblokkade")


def test_een_latere_filing_met_hetzelfde_periode_einde_telt_automatisch(
    runtime: Runtime, client: TestClient
) -> None:
    """Resultaat: per periode-einde telt de selectie van `reports()`, de laatst geregistreerde
    filing. Na filing 25 (omzet 100) en filing 26 (101) over hetzelfde periode-einde telt 101
    automatisch; een afwijkende actieve documentwaarde geeft een conflict."""
    security_id, register = _setup(runtime)
    revised = xbrl(
        fact("Revenue", "101", _Y2025),
        fact("CostOfSales", "60", _Y2025),
        fact("GrossProfit", "41", _Y2025),
        fact("ProfitLossBeforeTax", "300", _Y2025),
    ).encode()
    register.add(register_filing("26", "2025-12-28", added="2026-04-01 10:00:00"), revised)
    _import_esef(runtime, register, security_id)  # selecteert alleen filing 26
    base = f"/api/v1/securities/{security_id}"
    peildatum = date(2026, 3, 31)

    row = _row(client.get(f"{base}/confirmation", headers=_HEADERS).json(), "netto_omzet", "2025")
    before = use_cases.make_snapshot(
        runtime.securities, runtime.evidence, security_id, peildatum, _NOW
    ).snapshot
    document_id = _upload(client, security_id)
    observation = {
        "concept": "netto_omzet", "period": "2025", "value": "99", "currency": "EUR",
        "document_id": document_id, "position": 1, "reason": "jaarverslag", "corrects": "esef",
    }  # fmt: skip
    recorded = client.post(f"{base}/observations", json=observation, headers=_HEADERS)
    disputed = _row(
        client.get(f"{base}/confirmation", headers=_HEADERS).json(), "netto_omzet", "2025"
    )
    after = use_cases.make_snapshot(
        runtime.securities, runtime.evidence, security_id, peildatum, _NOW
    ).snapshot

    esef = [(v["origin"], Decimal(v["value"])) for v in row["values"] if v["source"] == "esef"]
    assert esef == [("26", Decimal(101))]
    # EODHD geeft ook 101: een tweede bronsoort met dezelfde waarde.
    assert (row["status"], row["usable"]) == ("bevestigd", True)
    (revenue,) = [v for v in before.values if _is_revenue_2025(v)]
    assert revenue.value == Decimal(101)
    assert ("esef", Decimal(101)) in [(s.source, s.value) for s in revenue.sources]
    assert recorded.status_code == 201, recorded.text
    assert (disputed["status"], disputed["usable"]) == ("conflict", False)
    assert not [v for v in after.values if _is_revenue_2025(v)]


def _is_revenue_2025(value: SnapshotValue) -> bool:
    return (
        value.concept == "netto_omzet" and value.period is not None and value.period.label == "2025"
    )


def test_een_onleesbare_periode_in_een_opgeslagen_levering_geeft_een_uitkomst(
    runtime: Runtime, client: TestClient, capsys: pytest.CaptureFixture[str]
) -> None:
    security_id, register = _setup(runtime)
    mixed = "2024-01-01T00:00:00/2024-12-30T00:00:00Z"  # met en zonder tijdzone
    year_one = fact("CostOfSales", "60", "0001-01-01T00:00:00/0001-01-01T00:00:00")
    register.add(register_filing("25", "2025-12-28"), _filing("60", mixed, year_one))
    _import_esef(runtime, register, security_id)

    response = client.get(f"/api/v1/securities/{security_id}/confirmation", headers=_HEADERS)
    made = use_cases.make_snapshot(
        runtime.securities, runtime.evidence, security_id, date(2026, 3, 31), _NOW
    )
    shown, _, err = _cli(runtime, capsys, "bevestiging", str(security_id))

    assert response.status_code == 200, response.text
    outcomes = {(c["start"], c["outcome"]) for c in response.json()["checks"]}
    assert outcomes == {
        ("0001-01-01", "fout"),
        ("2024-01-01", "fout"),  # de kostprijs met gemengde tijdzone hoort bij 2024
        ("2024-12-30", "geslaagd"),
    }
    assert made.snapshot.id is not None
    assert (shown, err) == (0, "")


def test_snapshot_id_volgt_inhoud_en_controle_en_een_oud_snapshot_blijft_gelijk(
    runtime: Runtime, monkeypatch: pytest.MonkeyPatch, test_database_url: str
) -> None:
    security_id, register = _setup(runtime)
    peildatum = date(2026, 3, 31)

    def snapshot() -> tuple[UUID, bool]:
        made = use_cases.make_snapshot(
            runtime.securities, runtime.evidence, security_id, peildatum, _NOW
        )
        return made.snapshot.id, made.created

    first, created = snapshot()
    again = snapshot()
    _import_esef(runtime, register, security_id)  # herimport van dezelfde filing
    after_reimport = snapshot()
    stored = use_cases.snapshot(runtime.securities, runtime.evidence, security_id, first)
    old_id = _insert_old_snapshot(test_database_url, first)
    old_before = _raw(test_database_url, old_id)
    legacy_id = _insert_old_snapshot(test_database_url, first, "esef-leidend-1")
    # Kostprijs 70 miljoen: de controle over 2024 mislukt (buiten de tolerantie van
    # decimals -6) in plaats van fout.
    # Dezelfde opgenomen waarden, een andere blokkadereden.
    register.add(register_filing("25", "2025-12-28"), _filing("70000000"))
    _import_esef(runtime, register, security_id)
    calls = _block_network(monkeypatch)
    changed = snapshot()
    old = use_cases.snapshot(runtime.securities, runtime.evidence, security_id, old_id)
    legacy = use_cases.snapshot(runtime.securities, runtime.evidence, security_id, legacy_id)
    newer = use_cases.snapshot(runtime.securities, runtime.evidence, security_id, changed[0])

    assert created
    assert again == (first, False)
    assert after_reimport == (first, False)
    assert changed[1]
    assert changed[0] != first
    assert [v.value for v in newer.values] == [v.value for v in stored.values]
    assert newer.rule is not None
    assert [c.outcome for c in newer.rule.checks] == ["mislukt", "geslaagd"]
    assert stored.rule is not None
    assert stored.rule.version == "esef-leidend-2"
    # Een snapshot onder de vorige bronregel houdt zijn versie en inhoud.
    assert legacy.rule is not None
    assert legacy.rule.version == "esef-leidend-1"
    assert (legacy.values, legacy.completeness) == (stored.values, stored.completeness)
    (pretax,) = [v for v in stored.values if v.concept == "resultaat_voor_belasting"]
    assert (pretax.value, pretax.origin, pretax.document_confirmed) == (
        Decimal(300),
        "bevestigd",
        False,
    )
    assert [s.source for s in pretax.sources] == ["esef"]
    (revenue,) = [v for v in stored.values if v.concept == "netto_omzet"]
    assert [(s.source, s.value) for s in revenue.sources] == [("esef", Decimal(100))]
    statuses = {
        (c.concept, c.period.label): (c.status, c.reasons)
        for c in stored.completeness.combinations
        if c.period is not None and c.concept in ("netto_omzet", "brutomarge")
    }
    assert statuses["netto_omzet", "2025"] == ("beschikbaar", ())
    assert statuses["netto_omzet", "2024"][0] == "ongeldig"
    assert "fout" in statuses["netto_omzet", "2024"][1][0]
    # Een oud snapshot zonder bronregel: inhoud en uitkomst ongewijzigd, niets herberekend.
    assert old.rule is None
    assert (old.values, old.completeness) == (stored.values, stored.completeness)
    assert _raw(test_database_url, old_id) == old_before
    assert calls == []


def test_leaserente_alleen_uit_esef_is_leidend_en_een_oud_snapshot_houdt_versie_5(
    runtime: Runtime, client: TestClient, test_database_url: str
) -> None:
    security_id, register = _setup(runtime)
    lease = fact("InterestExpenseOnLeaseLiabilities", "465", _Y2025)
    register.add(register_filing("25", "2025-12-28"), _filing("zestig", _Y2024, lease))
    _import_esef(runtime, register, security_id)

    response = client.get(f"/api/v1/securities/{security_id}/confirmation", headers=_HEADERS)
    made = use_cases.make_snapshot(
        runtime.securities, runtime.evidence, security_id, date(2026, 3, 31), _NOW
    )
    old_id = _insert_catalog_5_snapshot(test_database_url, made.snapshot.id)
    old_before = _raw(test_database_url, old_id)
    old = use_cases.snapshot(runtime.securities, runtime.evidence, security_id, old_id)

    assert response.status_code == 200, response.text
    row = _row(response.json(), "leaserente", "2025")
    assert (row["status"], row["usable"]) == ("leidend", True)
    assert made.snapshot.catalog_version == 7
    (value,) = [v for v in made.snapshot.values if v.concept == "leaserente"]
    assert (value.value, [s.source for s in value.sources]) == (Decimal(465), ["esef"])
    # Een snapshot onder catalogusversie 5 houdt zijn versie en zijn begrippen.
    assert old.catalog_version == 5
    assert [v.concept for v in old.values if v.value == Decimal(465)] == ["rentelasten_splitsing"]
    assert "leaserente" not in {c.concept for c in old.completeness.combinations}
    assert _raw(test_database_url, old_id) == old_before


def test_aantallen_uit_het_eps_blok_zijn_leidend_en_een_oud_snapshot_houdt_versie_6(
    runtime: Runtime, client: TestClient, test_database_url: str
) -> None:
    security_id, register = _setup(runtime)
    peildatum = date(2026, 3, 31)
    before = use_cases.make_snapshot(
        runtime.securities, runtime.evidence, security_id, peildatum, _NOW
    )
    old_id = _insert_catalog_6_snapshot(test_database_url, before.snapshot.id)
    old_before = _raw(test_database_url, old_id)
    eps = (*tagged("2264000000", "2.51", "2.50", _Y2025), block(AHOLD_EPS))
    register.add(register_filing("25", "2025-12-28"), _filing("zestig", _Y2024, *eps))
    _import_esef(runtime, register, security_id)

    response = client.get(f"/api/v1/securities/{security_id}/confirmation", headers=_HEADERS)
    made = use_cases.make_snapshot(
        runtime.securities, runtime.evidence, security_id, peildatum, _NOW
    )
    old = use_cases.snapshot(runtime.securities, runtime.evidence, security_id, old_id)

    assert response.status_code == 200, response.text
    for concept in (BASIC, DILUTED):
        row = _row(response.json(), concept, "2025")
        assert (row["status"], row["usable"]) == ("leidend", True), row
    assert made.created
    assert made.snapshot.catalog_version == 7
    shares = {
        v.concept: (v.value, [s.source for s in v.sources])
        for v in made.snapshot.values
        if v.concept in (BASIC, DILUTED)
    }
    assert shares == {
        BASIC: (Decimal(901000000), ["esef"]),
        DILUTED: (Decimal(905000000), ["esef"]),
    }
    # Een snapshot van vóór de wijziging houdt zijn catalogusversie en zijn inhoud.
    assert old.catalog_version == 6
    assert not [v for v in old.values if v.concept in (BASIC, DILUTED)]
    assert _raw(test_database_url, old_id) == old_before


def _insert_catalog_6_snapshot(url: str, source: UUID) -> UUID:
    """Een snapshot zoals catalogusversie 6 het schreef, met dezelfde inhoud."""
    new_id = uuid4()
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO evidence.snapshots (id, company_id, reference_date, "
                    "catalog_version, outcome, fingerprint, snapshot_values, completeness, "
                    "recorded_at) SELECT :new_id, company_id, reference_date, 6, outcome, "
                    "'oud-' || CAST(:new_id AS text), snapshot_values, completeness, "
                    "recorded_at FROM evidence.snapshots WHERE id = :source"
                ),
                {"new_id": new_id, "source": source},
            )
    finally:
        engine.dispose()
    return new_id


def _insert_catalog_5_snapshot(url: str, source: UUID) -> UUID:
    """Een snapshot zoals catalogusversie 5 het schreef: de leaserente onder de vervallen
    sleutel `rentelasten_splitsing`."""
    new_id = uuid4()
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO evidence.snapshots (id, company_id, reference_date, "
                    "catalog_version, outcome, fingerprint, snapshot_values, completeness, "
                    "recorded_at) SELECT :new_id, company_id, reference_date, 5, outcome, "
                    "'oud-' || CAST(:new_id AS text), "
                    "CAST(replace(snapshot_values::text, '\"leaserente\"', "
                    "'\"rentelasten_splitsing\"') AS jsonb), "
                    "CAST(replace(completeness::text, '\"leaserente\"', "
                    "'\"rentelasten_splitsing\"') AS jsonb), "
                    "recorded_at FROM evidence.snapshots WHERE id = :source"
                ),
                {"new_id": new_id, "source": source},
            )
    finally:
        engine.dispose()
    return new_id


def _raw(url: str, snapshot_id: UUID) -> object:
    return _scalar(
        url,
        f"SELECT snapshot_values::text || completeness::text FROM evidence.snapshots "  # noqa: S608 — vaste tekst, UUID
        f"WHERE id = '{snapshot_id}'",
    )


def _insert_old_snapshot(url: str, source: UUID, rule: str | None = None) -> UUID:
    """Een snapshot zoals oudere code het schreef: dezelfde inhoud en een eigen vingerafdruk.
    Zonder `rule` (vóór esef-leidend-1) zonder de sleutel `source_rule`, anders met die
    versie van de bronregel."""
    new_id = uuid4()
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO evidence.snapshots (id, company_id, reference_date, "
                    "catalog_version, outcome, fingerprint, snapshot_values, completeness, "
                    "recorded_at) SELECT :new_id, company_id, reference_date, catalog_version, "
                    "outcome, 'oud-' || CAST(:new_id AS text), snapshot_values, "
                    "CASE WHEN CAST(:rule AS text) IS NULL THEN completeness - 'source_rule' "
                    "ELSE jsonb_set(completeness, '{source_rule,version}', "
                    "to_jsonb(CAST(:rule AS text))) END, "
                    "recorded_at FROM evidence.snapshots WHERE id = :source"
                ),
                {"new_id": new_id, "source": source, "rule": rule},
            )
    finally:
        engine.dispose()
    has_rule = f"SELECT completeness ? 'source_rule' FROM evidence.snapshots WHERE id = '{new_id}'"  # noqa: S608 — vaste tekst, UUID
    assert _scalar(url, has_rule) is (rule is not None)
    return new_id
