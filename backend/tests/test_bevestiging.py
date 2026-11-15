"""Bevestiging met drie bronsoorten (F2.9): pure functie, synthetische waarden.

Risico's: een waarde die als bevestigd telt terwijl de bronnen verschillen (ook binnen één
bron, of in valuta), een koppeling die een periode uit datums afleidt in plaats van uit de
vastgelegde kalender, een ingetrokken waarneming die toch meetelt, en een stille nul.
Naast ESEF is EODHD informatief (esef-leidend-1): geen conflict, wel een melding.
"""

from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from aimm.evidence.completeness import confirm
from aimm.evidence.contracts import (
    FinancialObservation,
    FinancialPeriodKind,
    FiscalPeriod,
    ManualObservation,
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


def test_eodhd_verschil_naast_esef_is_informatief_en_esef_leidt() -> None:
    (item,) = confirm(
        CALENDAR, [esef("netto_omzet", "100"), eodhd("netto_omzet", "101")]
    ).confirmations
    (alone,) = confirm(CALENDAR, [eodhd("netto_omzet", "101")]).confirmations

    assert (item.status, item.reason, item.automatic) == ("leidend", None, True)
    assert item.notice == "EODHD wijkt af, informatief: boekjaar 101 EUR; ESEF 100 EUR telt"
    assert (alone.status, alone.automatic) == ("één bron", False)  # alleen EODHD telt niet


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
    assert [c.status for c in same.confirmations] == ["leidend"]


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
    assert (item.status, item.notice) == (
        "leidend",
        "EODHD wijkt af, informatief: boekjaar 100 USD; ESEF 100 EUR telt",
    )
    (mixed,) = confirm(
        CALENDAR, [eodhd("netto_omzet", "100"), eodhd("netto_omzet", "100", currency="USD")]
    ).confirmations
    assert mixed.status == "conflict"
    assert (
        mixed.reason
        == "eenheid of valuta verschilt; eodhd verschilt: boekjaar 100 EUR, boekjaar 100 USD"
    )


def test_koppeling_alleen_via_de_vastgelegde_kalender() -> None:
    calendar_year = eodhd("netto_omzet", "100")
    other_start = esef("netto_omzet", "100", start=date(2025, 1, 1))
    stand = esef("liquide_middelen", "7", start=None, end=date(2025, 12, 28))
    stand_elsewhere = esef("liquide_middelen", "7", start=None, end=date(2025, 12, 31))

    result = confirm((YEAR,), [calendar_year, other_start, stand, stand_elsewhere])

    assert [(c.concept, c.period, c.on_date, c.status) for c in result.confirmations] == [
        ("netto_omzet", YEAR.period, None, "één bron"),
        ("liquide_middelen", None, date(2025, 12, 28), "leidend"),
    ]
    assert result.uncoupled == (other_start, stand_elsewhere)


def test_zonder_kalender_is_alles_niet_gekoppeld() -> None:
    values = (esef("netto_omzet", "100"), eodhd("netto_omzet", "100"))

    result = confirm((), values)

    assert result.confirmations == ()
    assert set(result.uncoupled) == set(values)


# --- Koppeling op de einddatum, zonder EODHD-sleutel -----------------------------------


def _year(label: str, start: date, end: date, key: date | None = None) -> FiscalPeriod:
    return FiscalPeriod(_COMPANY, "boekjaar", label, start, end, "ESEF", key, _NOW)


YEAR_2020 = _year("2020", date(2019, 12, 30), date(2021, 1, 3))
YEAR_2025 = _year("2025", YEAR.start, YEAR.end)


def test_zonder_sleutel_koppelt_eodhd_op_de_einddatum() -> None:
    flow = confirm((YEAR_2020,), [eodhd("netto_omzet", "100", key=date(2020, 12, 31))])
    stock = confirm((YEAR_2025,), [eodhd("liquide_middelen", "7")])
    pair = confirm((YEAR_2025,), [esef("netto_omzet", "100"), eodhd("netto_omzet", "100.0")])

    assert [(c.period, c.status) for c in flow.confirmations] == [(YEAR_2020.period, "één bron")]
    assert [(c.on_date, c.status) for c in stock.confirmations] == [
        (date(2025, 12, 28), "één bron")
    ]
    assert [c.status for c in pair.confirmations] == ["bevestigd"]
    assert flow.uncoupled == stock.uncoupled == pair.uncoupled == ()


def test_een_vastgelegde_sleutel_gaat_voor() -> None:
    # 2024 legt 2025-12-31 expliciet vast; 2025 zonder sleutel neemt die niet ook.
    taken = (_year("2024", date(2024, 1, 1), date(2024, 12, 29), _KEY), YEAR_2025)
    # 2025 met een eigen sleutel krijgt de nabije sleutel 2025-12-31 er niet bij.
    own = _year("2025", YEAR.start, YEAR.end, date(2026, 1, 2))
    near, explicit = eodhd("netto_omzet", "100"), eodhd("netto_omzet", "5", key=date(2026, 1, 2))

    assert [c.period for c in confirm(taken, [near]).confirmations] == [taken[0].period]
    result = confirm((own,), [near, explicit])
    assert [[v.observation.value for v in c.values] for c in result.confirmations] == [[Decimal(5)]]
    assert result.uncoupled == (near,)


def test_zonder_sleutel_koppelt_niet_buiten_7_dagen_of_bij_twee_sleutels() -> None:
    far = eodhd("netto_omzet", "100", key=date(2026, 1, 5))  # 8 dagen na 2025-12-28
    edge = eodhd("netto_omzet", "100", key=date(2026, 1, 4))  # precies 7 dagen
    other = eodhd("netto_omzet", "101", key=date(2025, 12, 21))  # 7 dagen ervoor

    assert confirm((YEAR_2025,), [far]).uncoupled == (far,)
    assert [c.period for c in confirm((YEAR_2025,), [edge]).confirmations] == [YEAR_2025.period]
    both = confirm((YEAR_2025,), [edge, other])
    assert both.confirmations == ()
    assert set(both.uncoupled) == {edge, other}
    # Ook als een van beide nabije sleutels al expliciet bij een andere periode hoort.
    year_2024 = _year("2024", date(2024, 1, 1), date(2024, 12, 29), _KEY)
    near = eodhd("netto_omzet", "100")  # sleutel 2025-12-31, vastgelegd bij 2024
    mixed = confirm((year_2024, YEAR_2025), [near, edge])
    assert [c.period for c in mixed.confirmations] == [year_2024.period]
    assert mixed.uncoupled == (edge,)


# --- Document als derde bron ------------------------------------------------------------


def document(  # noqa: PLR0913 — de waarnemingsvelden blijven expliciet
    concept: str,
    value: str,
    period: FiscalPeriod = YEAR,
    *,
    number: int = 1,
    span: tuple[date | None, date] | None = None,
    withdrawn: bool = False,
) -> ManualObservation:
    """Waarneming `number` op pagina 3: een stroom over `period`, of over `span`
    (begin None is een stand op het einde)."""
    start, end = span or (period.start, period.end)
    return ManualObservation(
        id=UUID(int=number),
        company_id=_COMPANY,
        concept=concept,
        period_kind=period.kind,
        period_label=period.label,
        period_start=start,
        period_end=end,
        value=Decimal(value),
        unit="bedrag",
        currency="EUR",
        document_id=uuid4(),
        document_security_id=uuid4(),
        filename="jaarverslag.pdf",
        media_type="application/pdf",
        position=3,
        reason="resultatenrekening",
        recorded_at=_NOW,
        withdrawn_at=_NOW if withdrawn else None,
    )


def test_document_bevestigt_ook_een_kwartaal() -> None:
    eodhd_q1 = eodhd("netto_omzet", "100", "kwartaal", date(2025, 3, 31))

    (item,) = confirm(CALENDAR, [eodhd_q1], [document("netto_omzet", "100", Q1)]).confirmations

    assert (item.period, item.status) == (Q1.period, "bevestigd")
    assert [(v.source, v.observation.source_path) for v in item.values] == [
        ("eodhd", "Financials.kwartaal.2025-03-31"),
        ("document", "jaarverslag.pdf p. 3"),
    ]


def test_alleen_een_documentwaarde_is_een_bron() -> None:
    (item,) = confirm(CALENDAR, [], [document("netto_omzet", "100")]).confirmations

    assert (item.period, item.status, item.reason) == (YEAR.period, "één bron", None)


def test_document_bij_esef_bevestigt_of_is_een_conflict_en_eodhd_blijft_informatief() -> None:
    values = [esef("netto_omzet", "100"), eodhd("netto_omzet", "101")]

    (same,) = confirm(CALENDAR, values, [document("netto_omzet", "100")]).confirmations
    (other,) = confirm(CALENDAR, values, [document("netto_omzet", "99")]).confirmations

    assert (same.status, same.reason, same.automatic) == ("bevestigd", None, True)
    assert same.notice == "EODHD wijkt af, informatief: boekjaar 101 EUR; ESEF 100 EUR telt"
    assert (other.status, other.reason, other.automatic) == (
        "conflict",
        "esef 100, document 99",
        False,
    )


def test_twee_verschillende_documentwaarden_zijn_een_conflict_binnen_de_bron() -> None:
    manual = [document("netto_omzet", "100", number=1), document("netto_omzet", "99", number=2)]

    (item,) = confirm(CALENDAR, [esef("netto_omzet", "100")], manual).confirmations

    assert item.status == "conflict"
    assert item.reason == (
        f"document verschilt: waarneming {UUID(int=1)} 100, waarneming {UUID(int=2)} 99"
    )


def test_een_ingetrokken_waarneming_telt_niet_mee() -> None:
    manual = [document("netto_omzet", "99", withdrawn=True)]

    result = confirm(CALENDAR, [esef("netto_omzet", "100")], manual)

    assert [(c.status, len(c.values)) for c in result.confirmations] == [("leidend", 1)]
    assert result.uncoupled == ()


def test_documentstroom_over_het_kalenderjaar_koppelt_niet_aan_een_boekjaar_van_52_weken() -> None:
    calendar_year = document("netto_omzet", "100", span=(date(2025, 1, 1), date(2025, 12, 31)))

    result = confirm(CALENDAR, [], [calendar_year])

    assert result.confirmations == ()
    assert [(v.source, v.origin) for v in result.uncoupled] == [("document", str(UUID(int=1)))]


def test_documentstand_koppelt_aan_het_einde_van_een_vastgelegde_periode() -> None:
    stand = document("liquide_middelen", "7", Q1, span=(None, Q1.end))

    (item,) = confirm(CALENDAR, [], [stand]).confirmations

    assert (item.on_date, item.status) == (Q1.end, "één bron")
