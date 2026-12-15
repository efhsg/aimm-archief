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
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from threading import Barrier, BrokenBarrierError
from typing import Any
from urllib.parse import urlsplit
from uuid import UUID

import pytest
from sqlalchemy import create_engine, text
from test_esef_normalization import LEI, fact, xbrl
from test_evidence_integration import resume_locally
from test_reporting_identity import FakeServices
from test_security_identity import AHOLD

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.evidence.contracts import (
    PendingDelivery,
    ReportImport,
    ReportingIdentifier,
    ReportOutcome,
)
from aimm.normalization.mapping import normalize
from aimm.securities.contracts import ListingInput, ProviderIdentifierInput
from aimm.sources.adapters.esef import EsefSource
from aimm.sources.api import find_reports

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


def revenue(value: str, period_end: str, entity: str = LEI, *, note: str = "Toelichting") -> bytes:
    """Een xBRL-JSON-bestand met de omzet over het boekjaar tot `period_end` (inclusief) en
    een tekstblok dat pas bij verwerking wegvalt."""
    end = date.fromisoformat(period_end) + timedelta(days=1)
    start = end - timedelta(days=364)
    item = fact("Revenue", value, f"{start}T00:00:00/{end}T00:00:00")
    item["dimensions"]["entity"] = f"scheme:{entity}"
    document = json.loads(xbrl(item))
    document["facts"]["tekst"] = {
        "value": f"<p>{note}</p>",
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
        runtime.normalization,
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
        test_database_url,
        "SELECT count(*) FROM evidence.deliveries WHERE payload->'facts' ? 'tekst'",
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
    assert stored == 2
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


def test_herimport_publiceert_dezelfde_levering_met_de_nieuwe_normalisatieversie(
    runtime: Runtime, test_database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = FakeRegister()
    fake.add(register_filing("25", "2025-12-28"), revenue("92352", "2025-12-28"))
    ids = _security(runtime)

    with monkeypatch.context() as old:
        old.setattr("aimm.application.evidence.REPORT_NORMALIZATION_VERSION", 9)
        _import(runtime, fake, ids[0])
    reimported = _import(runtime, fake, ids[0])

    assert _outcomes(reimported) == [("25", "unchanged")]
    assert fake.downloaded == 2
    assert _rows(test_database_url) == (2, 1, 2)
    assert _read(runtime, ids) == [("25", "2025-12-28", Decimal(92352))]


def _oudere_asml_levering(
    runtime: Runtime, monkeypatch: pytest.MonkeyPatch
) -> tuple[FakeRegister, tuple[UUID, UUID]]:
    """ASML 2025 (filing 23718) met kortlopende contractverplichtingen, onder versie 10."""
    body = json.loads(revenue("32667300000", "2025-12-28"))
    body["facts"]["contract"] = fact(
        "CurrentContractLiabilities", "16006300000", "2025-12-29T00:00:00"
    )
    body["facts"]["contract"]["dimensions"]["entity"] = f"scheme:{LEI}"
    # Balanstotaal en jaarresultaat geven de rekenvaluta EUR: zonder telt geen bedrag (D2).
    for name, concept, value, period in (
        ("balans", "Assets", "48000000000", "2025-12-29T00:00:00"),
        ("resultaat", "ProfitLoss", "9600000000", "2024-12-30T00:00:00/2025-12-29T00:00:00"),
    ):
        body["facts"][name] = fact(concept, value, period)
        body["facts"][name]["dimensions"]["entity"] = f"scheme:{LEI}"
    fake = FakeRegister()
    fake.add(register_filing("25", "2025-12-28"), json.dumps(body).encode())
    ids = _security(runtime)
    with monkeypatch.context() as old:
        old.setattr("aimm.application.evidence.REPORT_NORMALIZATION_VERSION", 10)
        _import(runtime, fake, ids[0])
    return fake, ids


def test_snapshot_normaliseert_een_oudere_levering_opnieuw_zonder_request(
    runtime: Runtime, test_database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake, ids = _oudere_asml_levering(runtime, monkeypatch)

    made = use_cases.make_snapshot(
        runtime.securities, runtime.normalization, ids[0], date(2026, 3, 31), _NOW
    ).snapshot

    assert [v.value for v in made.values if v.concept == "contractverplichtingen"] == [
        Decimal(16006300000)
    ]
    assert fake.downloaded == 1
    assert _rows(test_database_url)[:2] == (2, 1)


def test_gelijktijdige_snapshots_publiceren_de_nieuwe_versie_een_keer(
    runtime: Runtime, test_database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, ids = _oudere_asml_levering(runtime, monkeypatch)
    # Beide aanvragen normaliseren tegelijk; zonder vergrendeling publiceren ze allebei.
    samen = Barrier(2)

    def tegelijk(*args: Any, **kwargs: Any) -> Any:
        with suppress(BrokenBarrierError):
            samen.wait(timeout=2)
        return normalize(*args, **kwargs)

    monkeypatch.setattr("aimm.application.evidence.normalize", tegelijk)

    def maak() -> UUID:
        return use_cases.make_snapshot(
            runtime.securities, runtime.normalization, ids[0], date(2026, 3, 31), _NOW
        ).snapshot.id

    with ThreadPoolExecutor(max_workers=2) as pool:
        gemaakt = [pool.submit(maak) for _ in range(2)]
        snapshots = {future.result() for future in gemaakt}

    assert len(snapshots) == 1
    assert (
        _count(
            test_database_url,
            "SELECT count(DISTINCT normalization_version) FROM evidence.financial_observations",
        )
        == 2
    )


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


@pytest.mark.parametrize("note", ["Toelichting", "Toe\x00lichting"], ids=["normaal", "nul"])
def test_hervat_esef_uit_opslag_en_weiger_andere_onderneming(
    runtime: Runtime, test_database_url: str, monkeypatch: pytest.MonkeyPatch, note: str
) -> None:
    fake = FakeRegister()
    filing = register_filing("25", "2025-12-28")
    body = revenue("92352", "2025-12-28", note=note)
    fake.add(filing, body)
    ids = _security(runtime)
    source = EsefSource(fake, "http://gleif.test/api/v1", _FILINGS)
    target = use_cases.import_target(
        use_cases.get_security(runtime.securities, ids[0]), _NOW, "esef"
    )
    with runtime.import_lock(), monkeypatch.context() as offline:
        offline.delattr("aimm.application.evidence.normalize")
        offline.delattr("aimm.application.evidence.select_esef")
        (reference,) = find_reports(
            source, ReportingIdentifier("esef", LEI), date(2025, 1, 1), _NOW.date()
        )
        saved = use_cases.collect_report(
            runtime.evidence,
            source,
            target,
            reference,
            (reference.period_end, reference.period_end),
            _NOW,
        )
    assert isinstance(saved, PendingDelivery)
    delivery_id = saved.record.delivery_id
    assert delivery_id is not None
    assert _rows(test_database_url) == (0, 1, 0)
    assert _read(runtime, ids) == []
    with runtime.normalization() as local:
        stored = json.loads(local.delivery_payload(delivery_id))
        if "\x00" in note:
            assert stored == body.decode()
        else:
            assert stored == json.loads(body)
    record = resume_locally(test_database_url, delivery_id)
    assert isinstance(record, ReportImport)
    assert record.outcome == "published" and record.report == reference
    assert record.fetched_at == saved.record.fetched_at
    assert record.provider == "esef" and record.provider_code == LEI
    assert record.download_hash == hashlib.sha256(body).hexdigest()
    assert fake.downloaded == 1
    assert _read(runtime, ids) == [("25", "2025-12-28", Decimal(92352))]
    assert _outcomes(_import(runtime, fake, ids[0], force=True)) == [("25", "unchanged")]
    assert _rows(test_database_url) == (2, 1, 1)
    fake.add(filing, revenue("1", "2025-12-28", "OTHER", note=note))
    (wrong,) = _import(runtime, fake, ids[0], force=True)
    assert wrong.record is not None and wrong.record.outcome == "failed"
    assert "andere onderneming" in (wrong.record.error or "")
    assert _read(runtime, ids) == [("25", "2025-12-28", Decimal(92352))]
    assert _rows(test_database_url) == (3, 2, 1)
