"""Import van gedeponeerde rapportages tegen PostgreSQL, met een nepregister dat requests telt.

Risico's: een nieuwe filing die niet wordt ontdekt, een vervangen of mislukte filing die
het leespad stil verandert, een gedeeltelijk geschreven filing, dubbele waarnemingen bij
herhaling, een onbereikbaar register als geslaagde lege import, een leespad dat het
register aanroept, en een migratie die EODHD verandert. Daarnaast het contract: twee
rapportages in één levering blijven na opslaan en teruglezen afzonderlijk herleidbaar.
"""

import hashlib
import json
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any
from urllib.error import URLError
from urllib.parse import urlsplit
from uuid import UUID

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from test_esef_gewogen_aandelen import AHOLD_EPS, BASIC, DILUTED, block, tagged
from test_esef_normalization import LEI, YEAR, fact, xbrl
from test_esef_segmenten import FIXTURE as SEGMENT_FIXTURE
from test_esef_segmenten import SEGMENT_BLOCK, UNDERLYING
from test_evidence_integration import FakeEodhd
from test_reporting_identity import FakeServices
from test_security_identity import AHOLD

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.cli import _import_reports
from aimm.application.config import Settings
from aimm.evidence import normalization
from aimm.evidence.adapters.eodhd import EodhdClient
from aimm.evidence.adapters.esef import EsefSource
from aimm.evidence.adapters.postgres import PostgresEvidenceStore
from aimm.evidence.contracts import (
    NORMALIZATION_VERSION,
    REPORT_NORMALIZATION_VERSION,
    FinancialObservation,
    ImportTarget,
    InvalidDeliveryError,
    NormalizedFacts,
    ReportDelivery,
    ReportImport,
    ReportingSourceUnavailableError,
    ReportOutcome,
    ReportReference,
)
from aimm.evidence.normalization import TaggedFact, TaxonomyMapping, tagged_financials
from aimm.securities.contracts import ListingInput, ProviderIdentifierInput

pytestmark = pytest.mark.integration

_NOW = datetime(2026, 11, 8, 12, tzinfo=UTC)
_FILINGS = "http://filings.test"


def register_filing(
    source_id: str, period_end: str, added: str = "2026-03-01 10:00:00", errors: int = 0
) -> dict[str, Any]:
    """Een filing in de vorm van filings.xbrl.org, met xBRL-JSON en aantal fouten."""
    base = f"/{LEI}/{period_end}/ESEF/NL/0/vrzn-{source_id}"
    return {
        "type": "filing",
        "id": source_id,
        "attributes": {
            "period_end": period_end,
            "date_added": added,
            "package_url": f"{base}.zip",
            "json_url": f"{base}.json",
            "error_count": errors,
        },
    }


def revenue(value: str, period_end: str, entity: str = LEI) -> bytes:
    """Een xBRL-JSON-bestand met de omzet over het boekjaar tot `period_end` (inclusief) en
    een tekstblok, dat niet in de ruwe levering komt."""
    end = date.fromisoformat(period_end) + timedelta(days=1)
    start = end - timedelta(days=364)
    item = fact("Revenue", value, f"{start}T00:00:00/{end}T00:00:00")
    item["dimensions"]["entity"] = f"scheme:{entity}"
    document = json.loads(xbrl(item))
    document["facts"]["tekst"] = {
        "value": "<p>Toelichting</p>",
        "dimensions": {"concept": "ifrs-full:DisclosureOfRevenueExplanatory", "period": "x"},
    }
    return json.dumps(document).encode()


class FakeRegister(FakeServices):
    """Het nepregister met downloads per filing; elke request geteld."""

    def __init__(self) -> None:
        super().__init__()
        self.downloads: dict[str, tuple[int, bytes]] = {}

    def add(self, filing: dict[str, Any], body: bytes, status: int = 200) -> None:
        self.filings = [f for f in self.filings if f["id"] != filing["id"]] + [filing]
        self.downloads[filing["attributes"]["json_url"]] = (status, body)

    def __call__(self, url: str) -> tuple[int, bytes]:
        path = urlsplit(url).path
        if not path.endswith(".json"):
            return super().__call__(url)
        self.urls.append(url)
        if self.error is not None:
            raise self.error
        return self.downloads[path]

    @property
    def downloaded(self) -> int:
        return sum(1 for url in self.urls if url.endswith(".json"))


@pytest.fixture
def runtime(test_database_url: str) -> Iterator[Runtime]:
    runtime = Runtime(Settings(database_url=test_database_url))
    yield runtime
    runtime.dispose()


def _security(runtime: Runtime, lei: str = LEI) -> tuple[UUID, UUID]:
    """Een effect met de esef-identifier op zijn enige notering; (effect, notering)."""
    listing = ListingInput(
        "XAMS", "VRZN", "EUR", Decimal(1), (ProviderIdentifierInput("esef", lei, date(2026, 1, 1)),)
    )
    security = use_cases.create_security(runtime.securities, replace(AHOLD, listings=(listing,)))
    return security.id, security.listings[0].id


def _import(
    runtime: Runtime,
    fake: FakeRegister,
    security_id: UUID,
    *,
    force: bool = False,
    filing: str | None = None,
) -> tuple[ReportOutcome, ...]:
    return use_cases.import_reports(
        runtime.securities,
        runtime.evidence,
        runtime.import_lock,
        EsefSource(fake, "http://gleif.test/api/v1", _FILINGS),
        security_id=security_id,
        force=force,
        report_id=filing,
        now=_NOW,
    )


def _read(runtime: Runtime, ids: tuple[UUID, UUID]) -> list[tuple[str | None, str, Decimal]]:
    """(rapportage, einddatum, waarde) van de actuele selectie, uit de database."""
    content = use_cases.company_reports(
        runtime.securities, runtime.evidence, ids[0], listing_id=ids[1]
    )
    return [(f.report_id, f.provider_key.isoformat(), f.value) for f in content.financials]


def _count(url: str, query: str) -> int:
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            value = connection.execute(text(query)).scalar_one()
    finally:
        engine.dispose()
    assert isinstance(value, int)
    return value


def _rows(url: str) -> tuple[int, int, int]:
    """(imports, leveringen, waarnemingen) van rapportages."""
    return (
        _count(url, "SELECT count(*) FROM evidence.imports WHERE dataset = 'esef'"),
        _count(url, "SELECT count(*) FROM evidence.deliveries WHERE dataset = 'esef'"),
        _count(url, "SELECT count(*) FROM evidence.financial_observations"),
    )


def _outcomes(outcomes: tuple[ReportOutcome, ...]) -> list[tuple[str, str]]:
    return [
        (
            o.report.source_id,
            o.record.outcome if o.record else "fout" if o.error else "overgeslagen",
        )
        for o in outcomes
    ]


def test_twee_filings_herhaling_force_en_nieuwe_filing(
    runtime: Runtime, test_database_url: str
) -> None:
    fake = FakeRegister()
    fake.add(register_filing("24", "2024-12-29"), revenue("89356", "2024-12-29"))
    latest = revenue("92352", "2025-12-28")
    fake.add(register_filing("25", "2025-12-28"), latest)
    ids = _security(runtime)

    first = _import(runtime, fake, ids[0])
    stored = _count(
        test_database_url, "SELECT octet_length(payload::text) FROM evidence.deliveries LIMIT 1"
    )
    again = _import(runtime, fake, ids[0])
    downloads = fake.downloaded
    forced = _import(runtime, fake, ids[0], force=True)
    fake.add(register_filing("23", "2023-12-31"), revenue("88000", "2023-12-31"))
    discovered = _import(runtime, fake, ids[0])

    assert _outcomes(first) == [("24", "published"), ("25", "published")]
    record = first[1].record
    assert record is not None and record.download_hash is not None
    assert record.download_hash == hashlib.sha256(latest).hexdigest()
    assert record.report.location.endswith("vrzn-25.zip")
    assert stored < 1000  # het tekstblok staat niet in de ruwe levering
    assert _outcomes(again) == [("24", "overgeslagen"), ("25", "overgeslagen")]
    assert downloads == 2  # de herhaling vroeg alleen het register
    assert _outcomes(forced) == [("24", "unchanged"), ("25", "unchanged")]
    assert _outcomes(discovered) == [
        ("23", "published"),
        ("24", "overgeslagen"),
        ("25", "overgeslagen"),
    ]
    assert fake.downloaded == 5
    assert _rows(test_database_url) == (5, 3, 3)
    assert _read(runtime, ids) == [
        ("23", "2023-12-31", Decimal(88000)),
        ("24", "2024-12-29", Decimal(89356)),
        ("25", "2025-12-28", Decimal(92352)),
    ]


def test_vervanging_mislukte_vervanging_en_verschuivend_bereik(
    runtime: Runtime, test_database_url: str
) -> None:
    fake = FakeRegister()
    fake.add(
        register_filing("A", "2024-12-29", "2025-03-01 10:00:00"), revenue("100", "2024-12-29")
    )
    ids = _security(runtime)
    _import(runtime, fake, ids[0])

    # B vervangt A voor hetzelfde boekjaar, maar de download mislukt eerst.
    replacement = register_filing("B", "2024-12-29", "2025-06-01 10:00:00")
    fake.add(replacement, b"storing", status=500)
    failed = _import(runtime, fake, ids[0])
    after_failure = _read(runtime, ids)
    # Dezelfde inhoud als A: een eigen levering met eigen waarnemingen van B.
    fake.add(replacement, revenue("100", "2024-12-29"))
    same = _import(runtime, fake, ids[0])
    same_content = use_cases.company_reports(
        runtime.securities, runtime.evidence, ids[0], listing_id=ids[1]
    ).financials
    fake.add(replacement, revenue("101", "2024-12-29"))
    replaced = _import(runtime, fake, ids[0], force=True)

    assert _outcomes(failed) == [("B", "failed")]
    assert _outcomes(same) == [("B", "published")]
    assert [(f.report_id, f.source_path.split()[0]) for f in same_content] == [("B", "B")]
    assert failed[0].record is not None and "500" in (failed[0].record.error or "")
    assert after_failure == [("A", "2024-12-29", Decimal(100))]
    assert _outcomes(replaced) == [("B", "published")]
    assert _read(runtime, ids) == [("B", "2024-12-29", Decimal(101))]
    assert _rows(test_database_url)[1:] == (3, 3)  # A blijft als historie bewaard

    # Vijf boekjaren; een zesde schuift het oudste uit het leespad, niet uit de opslag.
    for source_id, end in [("21", "2022-01-02"), ("22", "2023-01-01"), ("23", "2023-12-31")]:
        fake.add(register_filing(source_id, end), revenue("90", end))
    fake.add(register_filing("20", "2021-01-03"), revenue("80", "2021-01-03"))
    _import(runtime, fake, ids[0])
    five = [end for _, end, _ in _read(runtime, ids)]
    fake.add(register_filing("25", "2025-12-28"), revenue("110", "2025-12-28"))
    _import(runtime, fake, ids[0])

    assert five == ["2021-01-03", "2022-01-02", "2023-01-01", "2023-12-31", "2024-12-29"]
    assert [end for _, end, _ in _read(runtime, ids)] == [*five[1:], "2025-12-28"]
    assert (
        _count(
            test_database_url,
            "SELECT count(*) FROM evidence.financial_observations WHERE report_id = '20'",
        )
        == 1
    )


def test_andere_lei_en_registerfouten_laten_de_vorige_leveringen_staan(
    runtime: Runtime, test_database_url: str
) -> None:
    fake = FakeRegister()
    fake.add(register_filing("24", "2024-12-29"), revenue("100", "2024-12-29"))
    fake.add(register_filing("25", "2025-12-28"), revenue("110", "2025-12-28"))
    ids = _security(runtime)
    _import(runtime, fake, ids[0])
    before = _read(runtime, ids)

    fake.add(
        register_filing("24", "2024-12-29"), revenue("999", "2024-12-29", "724500ANDERS000000X2")
    )
    fake.add(register_filing("25", "2025-12-28", errors=2), revenue("998", "2025-12-28"))
    downloads = fake.downloaded
    # Registerfouten wegen zwaarder dan de actualiteit: ook zonder force mislukt 25.
    unforced = _import(runtime, fake, ids[0])
    outcomes = _import(runtime, fake, ids[0], force=True)

    assert _outcomes(unforced) == [("24", "overgeslagen"), ("25", "failed")]
    assert _outcomes(outcomes) == [("24", "failed"), ("25", "failed")]
    errors = [(o.record.error or "") if o.record else "" for o in outcomes]
    assert "onderneming" in errors[0]
    assert "register" in errors[1]
    assert fake.downloaded == downloads + 1  # een filing met registerfouten wordt niet opgehaald
    assert _read(runtime, ids) == before


def test_gedeeltelijk_succes_per_filing_atomair_en_herhaling_zonder_dubbelen(
    test_database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = FakeRegister()
    runtime = Runtime(
        Settings(database_url=test_database_url),
        reporting=EsefSource(fake, "http://gleif.test/api/v1", _FILINGS),
    )
    try:
        fake.add(register_filing("24", "2024-12-29"), revenue("100", "2024-12-29"))
        fake.add(register_filing("25", "2025-12-28"), revenue("110", "2025-12-28"))
        ids = _security(runtime)
        assert _import_reports(runtime, ids[0], False, None) == 0
        observations = _rows(test_database_url)[2]
        fake.add(register_filing("24", "2024-12-29"), revenue("101", "2024-12-29"))
        fake.add(register_filing("25", "2025-12-28"), revenue("111", "2025-12-28"))
        original = PostgresEvidenceStore.add_report_import
        seen: list[int] = []

        def fail_second(store: PostgresEvidenceStore, record: ReportImport) -> None:
            if record.report.source_id == "25":
                seen.append(
                    store._session.execute(  # de rijen binnen deze transactie
                        text("SELECT count(*) FROM evidence.financial_observations")
                    ).scalar_one()
                )
                raise RuntimeError("synthetische fout bij de importregistratie")
            original(store, record)

        monkeypatch.setattr(PostgresEvidenceStore, "add_report_import", fail_second)
        status = _import_reports(runtime, ids[0], True, None)
        monkeypatch.undo()

        assert status == 1
        assert seen == [observations + 2]  # de nieuwe waarneming van 25 was toegevoegd
        assert _read(runtime, ids) == [
            ("24", "2024-12-29", Decimal(101)),
            ("25", "2025-12-28", Decimal(110)),
        ]
        assert _rows(test_database_url)[2] == observations + 1

        assert _import_reports(runtime, ids[0], True, None) == 0
        assert _import_reports(runtime, ids[0], True, None) == 0
        assert _rows(test_database_url)[2] == observations + 2
        assert _read(runtime, ids) == [
            ("24", "2024-12-29", Decimal(101)),
            ("25", "2025-12-28", Decimal(111)),
        ]
    finally:
        runtime.dispose()


def test_force_normaliseert_een_filing_van_versie_1_opnieuw_zonder_dubbelen(
    runtime: Runtime, test_database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Een filing die onder normalisatieversie 1 (zonder de vier nieuwe begrippen) is
    gepubliceerd, krijgt die begrippen bij een import met force, ook als de levering
    gelijk is."""
    year = "2024-12-30T00:00:00/2025-12-29T00:00:00"
    new = {
        "resultaat_beeindigde_activiteiten": ("ProfitLossFromDiscontinuedOperations", "0"),
        "leaserente": ("InterestExpenseOnLeaseLiabilities", "465000000"),
        "opname_schuld": ("ProceedsFromBorrowingsClassifiedAsFinancingActivities", "499000000"),
        "aflossing_schuld": ("RepaymentsOfBorrowingsClassifiedAsFinancingActivities", "623000000"),
    }
    body = xbrl(
        fact("Revenue", "92352000000", year),
        *(fact(tag, value, year) for tag, value in new.values()),
    ).encode()
    fake = FakeRegister()
    fake.add(register_filing("25", "2025-12-28"), body)
    ids = _security(runtime)
    old_table = tuple(m for m in normalization.IFRS_ESEF if m.concept not in new)
    monkeypatch.setattr("aimm.evidence.api.REPORT_NORMALIZATION_VERSION", 1)
    monkeypatch.setattr(normalization, "IFRS_ESEF", old_table)
    old = _import(runtime, fake, ids[0])
    monkeypatch.undo()

    def read() -> dict[str, Decimal]:
        content = use_cases.company_reports(
            runtime.securities, runtime.evidence, ids[0], listing_id=ids[1]
        )
        return {f.concept: f.value for f in content.financials}

    before = read()
    forced = _import(runtime, fake, ids[0], force=True)
    after = read()
    observations = _rows(test_database_url)[2]
    again = _import(runtime, fake, ids[0], force=True)

    assert _outcomes(old) == [("25", "published")]
    assert before == {"netto_omzet": Decimal(92352000000)}
    assert _outcomes(forced) == [("25", "unchanged")]
    assert forced[0].record is not None
    assert forced[0].record.normalization_version == REPORT_NORMALIZATION_VERSION
    assert after == {
        "netto_omzet": Decimal(92352000000),
        "resultaat_beeindigde_activiteiten": Decimal(0),
        "leaserente": Decimal(465000000),
        "opname_schuld": Decimal(499000000),
        "aflossing_schuld": Decimal(623000000),
    }
    assert observations == 1 + 5  # versie 1 blijft staan naast de actuele versie
    assert _outcomes(again) == [("25", "unchanged")]
    assert _rows(test_database_url)[2] == observations
    assert read() == after


def test_force_levert_het_eps_blok_en_beide_aantallen_onder_versie_3_zonder_dubbelen(
    runtime: Runtime, test_database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Een filing die onder versie 2 zonder EPS-blok is gepubliceerd, krijgt bij een import
    met force een nieuwe levering met het blok en beide aantallen onder versie 3."""
    document = json.loads(
        xbrl(*tagged("2264000000", "2.51", "2.50"), block(AHOLD_EPS), fact("Revenue", "92352"))
    )
    document["facts"]["tekst"] = {
        "value": "<table><tr><td>2,264</td><td>901</td></tr></table>",
        "dimensions": {"concept": "ifrs-full:DisclosureOfRevenueExplanatory", "period": YEAR},
    }
    fake = FakeRegister()
    fake.add(register_filing("25", "2025-12-28"), json.dumps(document).encode())
    ids = _security(runtime)
    monkeypatch.setattr("aimm.evidence.api.REPORT_NORMALIZATION_VERSION", 2)
    monkeypatch.setattr("aimm.evidence.adapters.esef.esef_retained_block", lambda *_: False)
    old = _import(runtime, fake, ids[0])
    monkeypatch.undo()

    def counts() -> dict[str, Decimal]:
        content = use_cases.company_reports(
            runtime.securities, runtime.evidence, ids[0], listing_id=ids[1]
        )
        return {f.concept: f.value for f in content.financials if f.unit == "aantal"}

    before = counts()
    forced = _import(runtime, fake, ids[0], force=True)
    after = counts()
    rows = _rows(test_database_url)
    again = _import(runtime, fake, ids[0], force=True)
    blocks = _count(
        test_database_url,
        "SELECT count(*) FROM evidence.deliveries d, jsonb_each(d.payload -> 'facts') f "
        "WHERE NOT (f.value -> 'dimensions') ? 'unit' "
        "AND f.value -> 'dimensions' ->> 'concept' LIKE '%Explanatory'",
    )

    assert _outcomes(old) == [("25", "published")]
    assert old[0].record is not None and old[0].record.normalization_version == 2
    assert before == {}
    # Het blok verandert de inhoudshash: een nieuwe levering.
    assert _outcomes(forced) == [("25", "published")]
    assert forced[0].record is not None
    assert forced[0].record.normalization_version == REPORT_NORMALIZATION_VERSION
    assert after == {BASIC: Decimal(901000000), DILUTED: Decimal(905000000)}
    assert rows[1] == 2
    assert blocks == 1  # alleen het EPS-blok, alleen in de nieuwe levering
    assert _outcomes(again) == [("25", "unchanged")]
    assert _rows(test_database_url)[1:] == rows[1:]
    assert counts() == after


def test_gewone_import_haalt_segmentblok_op_bij_oudere_normalisatie_zonder_dubbelen(
    runtime: Runtime, test_database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    body = SEGMENT_FIXTURE.read_bytes()
    segment = next(
        fact
        for fact in json.loads(body)["facts"].values()
        if fact["dimensions"]["concept"] == SEGMENT_BLOCK
    )
    fake = FakeRegister()
    fake.add(register_filing("4415", "2023-01-01"), body)
    ids = _security(runtime, "724500C9GNBV20UYRX36")
    old_filter = normalization.esef_retained_block
    with monkeypatch.context() as older:
        older.setattr("aimm.evidence.api.REPORT_NORMALIZATION_VERSION", 5)
        older.setattr(
            "aimm.evidence.adapters.esef.esef_retained_block",
            lambda namespaces, concept: (
                concept != SEGMENT_BLOCK and old_filter(namespaces, concept)
            ),
        )
        first = _import(runtime, fake, ids[0])
    assert _outcomes(first) == [("4415", "published")]
    with runtime.evidence() as evidence:
        previous = evidence.reports(ids[1], "esef")
    assert all(item.concept != UNDERLYING for item in previous.financials)

    refreshed = _import(runtime, fake, ids[0])
    assert _outcomes(refreshed) == [("4415", "published")]
    record = refreshed[0].record
    assert record is not None and record.delivery_id is not None
    assert record.normalization_version == REPORT_NORMALIZATION_VERSION
    with runtime.evidence() as evidence:
        content = evidence.reports(ids[1], "esef")
    assert [
        (item.report_id, item.provider_key, item.value)
        for item in content.financials
        if item.concept == UNDERLYING
    ] == [
        ("4415", date(2022, 1, 2), Decimal(3331000000)),
        ("4415", date(2023, 1, 1), Decimal(3728000000)),
    ]
    engine = create_engine(test_database_url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            saved = connection.execute(
                text(
                    "SELECT f.value FROM evidence.deliveries d, jsonb_each(d.payload -> 'facts') f "
                    "WHERE d.id = :id AND f.value -> 'dimensions' ->> 'concept' = :concept"
                ),
                {"id": record.delivery_id, "concept": SEGMENT_BLOCK},
            ).scalar_one()
    finally:
        engine.dispose()
    assert saved == segment
    rows = _rows(test_database_url)

    assert _outcomes(_import(runtime, fake, ids[0])) == [("4415", "overgeslagen")]
    assert fake.downloaded == 2
    assert _rows(test_database_url) == rows


def test_afwijkende_lei_in_segmentblok_laat_getagd_bedrijfsresultaat_intact(
    runtime: Runtime, test_database_url: str
) -> None:
    document = json.loads(SEGMENT_FIXTURE.read_bytes())
    [segment] = [
        fact
        for fact in document["facts"].values()
        if fact["dimensions"]["concept"] == SEGMENT_BLOCK
    ]
    segment["dimensions"]["entity"] = f"scheme:{LEI}"
    fake = FakeRegister()
    fake.add(register_filing("4415", "2023-01-01"), json.dumps(document).encode())
    ids = _security(runtime, "724500C9GNBV20UYRX36")

    imported = _import(runtime, fake, ids[0])

    assert _outcomes(imported) == [("4415", "published")]
    with runtime.evidence() as evidence:
        content = evidence.reports(ids[1], "esef")
    assert [(item.concept, item.provider_key, item.value) for item in content.financials] == [
        ("bedrijfsresultaat_ifrs", date(2022, 1, 2), Decimal(3320000000)),
        ("bedrijfsresultaat_ifrs", date(2023, 1, 1), Decimal(3768000000)),
    ]
    record = imported[0].record
    assert record is not None and record.delivery_id is not None
    engine = create_engine(test_database_url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            saved = connection.execute(
                text("SELECT payload FROM evidence.deliveries WHERE id = :id"),
                {"id": record.delivery_id},
            ).scalar_one()
    finally:
        engine.dispose()
    assert saved == document


def test_onbereikbaar_register_en_mislukte_download_zijn_geen_geslaagde_import(
    runtime: Runtime, test_database_url: str
) -> None:
    fake = FakeRegister()
    fake.add(register_filing("25", "2025-12-28"), b"", status=404)
    ids = _security(runtime)

    fake.error = URLError("dns")
    with pytest.raises(ReportingSourceUnavailableError):
        _import(runtime, fake, ids[0])
    assert _rows(test_database_url) == (0, 0, 0)
    fake.error = None
    failed = _import(runtime, fake, ids[0])

    assert _outcomes(failed) == [("25", "failed")]
    assert failed[0].failed
    assert _rows(test_database_url) == (1, 0, 0)
    assert _read(runtime, ids) == []
    with pytest.raises(use_cases.ReportNotSelectedError):
        _import(runtime, fake, ids[0], filing="99")


def test_lezen_met_geblokkeerd_netwerk_geeft_dezelfde_waarnemingen(runtime: Runtime) -> None:
    fake = FakeRegister()
    fake.add(register_filing("24", "2024-12-29"), revenue("100", "2024-12-29"))
    fake.add(register_filing("25", "2025-12-28"), revenue("110", "2025-12-28"))
    ids = _security(runtime)
    only = _import(runtime, fake, ids[0], filing="25")
    read = _read(runtime, ids)
    requests = len(fake.urls)

    fake.error = AssertionError("het leespad mag het register niet aanroepen")
    blocked = _read(runtime, ids)

    assert _outcomes(only) == [("25", "published")]
    assert blocked == read == [("25", "2025-12-28", Decimal(110))]
    assert len(fake.urls) == requests


@pytest.mark.parametrize("test_database_url", ["0010"], indirect=True)
def test_eodhd_rijen_van_voor_de_migratie_lezen_hetzelfde(
    runtime: Runtime, test_database_url: str
) -> None:
    """Koersen via de import en een financiële rij in de vorm van 0010; na de migratie
    leest EODHD ze ongewijzigd, en een herhaalde import is een controle zonder nieuwe rijen."""
    fake = FakeEodhd()
    listing = ListingInput(
        "XAMS",
        "VRZN",
        "EUR",
        Decimal(1),
        (ProviderIdentifierInput("eodhd", "VRZN.AS", date(2026, 1, 1)),),
    )
    security = use_cases.create_security(runtime.securities, replace(AHOLD, listings=(listing,)))
    listing_id = security.listings[0].id

    def run() -> Any:
        return use_cases.import_eodhd(
            runtime.securities,
            runtime.evidence,
            runtime.import_lock,
            EodhdClient("synthetische-sleutel", "http://eodhd.test/api", fake),
            security_id=security.id,
            dataset="eod",
            force=True,
            now=_NOW,
        )

    first = run()
    engine = create_engine(test_database_url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO evidence.financial_observations (delivery_id, "
                    "normalization_version, position, listing_id, concept, period_kind, "
                    "provider_key, value, unit, currency, source_path) VALUES (:delivery, "
                    ":version, 0, :listing, 'netto_omzet', 'boekjaar', '2025-12-31', 92352, "
                    "'bedrag', 'EUR', "
                    "'Financials.Income_Statement.yearly.2025-12-31.totalRevenue')"
                ),
                {
                    "delivery": first.record.delivery_id,
                    "listing": listing_id,
                    "version": NORMALIZATION_VERSION,  # de versie van de import erboven
                },
            )
    finally:
        engine.dispose()
    command.upgrade(Config("alembic.ini"), "head")
    content = use_cases.company_dataset(
        runtime.securities,
        runtime.evidence,
        security.id,
        listing_id=listing_id,
        dataset="eod",
        now=_NOW,
    )
    repeated = run()

    assert first.record.outcome == "published"
    assert [(p.trade_date, p.close) for p in content.facts.prices] == [
        (date(2026, 11, 2), Decimal("12.3400"))
    ]
    assert content.facts.financials == (
        FinancialObservation(
            concept="netto_omzet",
            period_kind="boekjaar",
            provider_key=date(2025, 12, 31),
            value=Decimal(92352),
            unit="bedrag",
            currency="EUR",
            source_path="Financials.Income_Statement.yearly.2025-12-31.totalRevenue",
        ),
    )
    assert repeated.record.outcome == "unchanged"
    assert repeated.record.delivery_id == first.record.delivery_id


# --- Contract: een tweede nepimplementatie met de vorm van de SEC -----------------------
# Eén levering met feiten van meer rapportages (accessienummer per feit), een eigen
# taxonomietabel en de kern van de normalisatie; opslag en leespad zijn dezelfde.

_US_GAAP = (TaxonomyMapping("netto_omzet", ("us-gaap:Revenues",), "stroom"),)


def sec_facts(*values: tuple[str, int]) -> str:
    """`companyfacts`-vorm: per concept en eenheid feiten met periode en accessienummer."""
    rows = [
        {"start": "2024-01-01", "end": "2024-12-31", "val": value, "accn": accn, "form": "10-K"}
        for accn, value in values
    ]
    return json.dumps({"cik": 1, "facts": {"us-gaap": {"Revenues": {"units": {"USD": rows}}}}})


def sec_normalize(payload: str) -> NormalizedFacts:
    """De mapping van de nep-SEC: einddatum is al inclusief; de rapportage per feit."""
    rows = json.loads(payload)["facts"]["us-gaap"]["Revenues"]["units"]["USD"]
    facts = [
        TaggedFact(
            report_id=row["accn"],
            concept="us-gaap:Revenues",
            start=date.fromisoformat(row["start"]),
            end=date.fromisoformat(row["end"]),
            value=Decimal(row["val"]),
            currency="USD",
            where=f"facts.us-gaap.Revenues.units.USD[{index}]",
            path=f"us-gaap:Revenues {row['start']}/{row['end']}",
        )
        for index, row in enumerate(rows)
    ]
    return NormalizedFacts(financials=tagged_financials(facts, _US_GAAP))


def test_contract_twee_rapportages_in_een_levering_blijven_herleidbaar(runtime: Runtime) -> None:
    listing = ListingInput(
        "XNAS",
        "VRZN",
        "USD",
        Decimal(1),
        (ProviderIdentifierInput("sec-nep", "0000000001", date(2026, 1, 1)),),
    )
    security = use_cases.create_security(runtime.securities, replace(AHOLD, listings=(listing,)))
    target = ImportTarget(security.listings[0].id, "0000000001", "USD")
    reference = ReportReference("B", date(2024, 12, 31), _NOW, "http://sec.test/B")

    def record(payload: str) -> ReportImport:
        delivery = ReportDelivery(reference, "esef", payload, "0" * 64, _NOW, 1, ("0000000001",))
        with runtime.evidence() as evidence:
            return evidence.record_report(
                target,
                reference,
                provider="sec-nep",
                dataset="esef",
                selection=(reference.period_end, reference.period_end),
                delivery=delivery,
                error=None,
                now=_NOW,
                normalizer=sec_normalize,
            )

    conflicting = record(sec_facts(("A", 100), ("A", 101), ("B", 110)))
    stored = record(sec_facts(("A", 100), ("B", 110), ("A", 100)))
    content = use_cases.company_reports(
        runtime.securities, runtime.evidence, security.id, listing_id=target.listing_id
    )

    assert conflicting.outcome == "failed"
    assert conflicting.error is not None
    assert stored.outcome == "published" and stored.fact_count == 2
    assert [(f.report_id, f.value, f.source_path) for f in content.financials] == [
        ("A", Decimal(100), "A us-gaap:Revenues 2024-01-01/2024-12-31"),
        ("B", Decimal(110), "B us-gaap:Revenues 2024-01-01/2024-12-31"),
    ]
    assert {(f.concept, f.period_start, f.provider_key) for f in content.financials} == {
        ("netto_omzet", date(2024, 1, 1), date(2024, 12, 31))
    }
    with pytest.raises(InvalidDeliveryError):
        sec_normalize(sec_facts(("A", 100), ("A", 101)))
