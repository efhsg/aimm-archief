"""Bevestiging met twee bronnen (F2.9): pure functie, synthetische waarden.

Risico's: een waarde die als bevestigd telt terwijl de bronnen verschillen (ook binnen één
bron, of in valuta), een koppeling die een periode uit datums afleidt in plaats van uit de
vastgelegde kalender, en een stille nul.
"""

from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import uuid4

from aimm.evidence.completeness import confirm
from aimm.evidence.contracts import (
    FinancialObservation,
    FinancialPeriodKind,
    FiscalPeriod,
    SourceValue,
)

_COMPANY = uuid4()
_NOW = datetime(2026, 11, 9, tzinfo=UTC)
_KEY = date(2025, 12, 31)
YEAR = FiscalPeriod(
    _COMPANY, "boekjaar", "2025", date(2024, 12, 30), date(2025, 12, 28), "ESEF", _KEY, _NOW
)
Q1 = FiscalPeriod(
    _COMPANY,
    "kwartaal",
    "2025-Q1",
    date(2024, 12, 30),
    date(2025, 4, 20),
    "kwartaalbericht",
    date(2025, 3, 31),
    _NOW,
)
Q4 = FiscalPeriod(
    _COMPANY,
    "kwartaal",
    "2025-Q4",
    date(2025, 10, 6),
    date(2025, 12, 28),
    "kwartaalbericht",
    _KEY,
    _NOW,
)
CALENDAR = (YEAR, Q1, Q4)


def esef(  # noqa: PLR0913 — de waarnemingsvelden blijven expliciet
    concept: str,
    value: str,
    filing: str = "A",
    *,
    start: date | None = YEAR.start,
    end: date = YEAR.end,
    currency: str = "EUR",
) -> SourceValue:
    """Een ESEF-waarneming: een stroom over `start` t/m `end`, of een stand (start None)."""
    return SourceValue(
        "esef",
        filing,
        FinancialObservation(
            concept,
            "boekjaar",
            end,
            Decimal(value),
            "bedrag",
            currency,
            f"{filing} ifrs-full:X",
            period_start=start,
            report_id=filing,
        ),
    )


def eodhd(
    concept: str,
    value: str,
    kind: FinancialPeriodKind = "boekjaar",
    key: date = _KEY,
    currency: str = "EUR",
) -> SourceValue:
    return SourceValue(
        "eodhd",
        "levering-1",
        FinancialObservation(
            concept, kind, key, Decimal(value), "bedrag", currency, f"Financials.{kind}.{key}"
        ),
    )


def statuses(*values: SourceValue) -> list[tuple[str, str, str | None]]:
    result = confirm(CALENDAR, values)
    return [
        (c.concept, c.period.label if c.period else str(c.on_date), c.status)
        for c in result.confirmations
    ]


def test_gelijke_bronnen_zijn_bevestigd_met_beide_vindplaatsen() -> None:
    result = confirm(CALENDAR, [eodhd("netto_omzet", "100"), esef("netto_omzet", "100.00")])

    (item,) = result.confirmations
    assert (item.status, item.period, item.reason) == ("bevestigd", YEAR.period, None)
    assert [(v.source, v.origin, v.observation.source_path) for v in item.values] == [
        ("esef", "A", "A ifrs-full:X"),
        ("eodhd", "levering-1", f"Financials.boekjaar.{_KEY}"),
    ]
    assert result.uncoupled == ()


def test_verschil_tussen_bronnen_is_een_conflict_met_beide_waarden() -> None:
    (item,) = confirm(
        CALENDAR, [esef("netto_omzet", "100"), eodhd("netto_omzet", "101")]
    ).confirmations

    assert item.status == "conflict"
    assert item.reason == "esef 100, eodhd 101"


def test_herpresentatie_binnen_esef() -> None:
    restated = [esef("netto_omzet", "100", "A"), esef("netto_omzet", "99", "B")]

    alone = confirm(CALENDAR, restated).confirmations
    with_eodhd = confirm(CALENDAR, [*restated, eodhd("netto_omzet", "100")]).confirmations
    same = confirm(CALENDAR, [esef("netto_omzet", "100", "A"), esef("netto_omzet", "100", "B")])

    assert [(c.status, c.reason) for c in alone] == [
        ("conflict", "herpresentatie: filing A 100, filing B 99")
    ]
    assert [(c.status, c.reason) for c in with_eodhd] == [
        ("conflict", "herpresentatie: filing A 100, filing B 99")
    ]
    assert [c.status for c in same.confirmations] == ["één bron"]


def test_jaar_en_kwartaalstand_van_eodhd_op_dezelfde_datum_die_verschillen() -> None:
    (item,) = confirm(
        CALENDAR,
        [eodhd("liquide_middelen", "100"), eodhd("liquide_middelen", "99", "kwartaal")],
    ).confirmations

    assert (item.on_date, item.status) == (YEAR.end, "conflict")
    assert item.reason == "eodhd verschilt: boekjaar 100, kwartaal 99"


def test_een_bron_nul_en_valuta() -> None:
    assert statuses(eodhd("netto_omzet", "25", "kwartaal", date(2025, 3, 31))) == [
        ("netto_omzet", "2025-Q1", "één bron")
    ]
    assert statuses(esef("netto_omzet", "0"), eodhd("netto_omzet", "0.00")) == [
        ("netto_omzet", "2025", "bevestigd")
    ]
    (item,) = confirm(
        CALENDAR, [esef("netto_omzet", "100"), eodhd("netto_omzet", "100", currency="USD")]
    ).confirmations
    assert item.status == "conflict"
    assert item.reason == "eenheid of valuta verschilt; esef 100 EUR, eodhd 100 USD"


def test_koppeling_alleen_via_de_vastgelegde_kalender() -> None:
    calendar_year = eodhd("netto_omzet", "100")
    other_start = esef("netto_omzet", "100", start=date(2025, 1, 1))
    stand = esef("liquide_middelen", "7", start=None, end=date(2025, 12, 28))
    stand_elsewhere = esef("liquide_middelen", "7", start=None, end=date(2025, 12, 31))

    result = confirm((YEAR,), [calendar_year, other_start, stand, stand_elsewhere])

    assert [(c.concept, c.period, c.on_date, c.status) for c in result.confirmations] == [
        ("netto_omzet", YEAR.period, None, "één bron"),
        ("liquide_middelen", None, date(2025, 12, 28), "één bron"),
    ]
    assert result.uncoupled == (other_start, stand_elsewhere)


def test_zonder_kalender_is_alles_niet_gekoppeld() -> None:
    values = (esef("netto_omzet", "100"), eodhd("netto_omzet", "100"))

    result = confirm((), values)

    assert result.confirmations == ()
    assert set(result.uncoupled) == set(values)
