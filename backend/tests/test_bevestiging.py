"""Bevestiging met drie bronsoorten (F2.9, besluit D2): pure functie, synthetische waarden.

Risico's: een waarde die als bevestigd telt terwijl de bronnen verschillen (ook binnen één
bron, of in valuta), een koppeling die een periode uit iets anders afleidt dan de boekjaren
uit ESEF, een ingetrokken waarneming die toch meetelt, en een stille nul.
"""

from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from aimm.evidence.completeness import (
    confirm,
    overview,
    single_source_requirements,
    snapshot_values,
)
from aimm.evidence.contracts import (
    FinancialObservation,
    FinancialPeriodKind,
    FiscalPeriod,
    ManualObservation,
    PeriodRequirement,
    SourceValue,
)

_COMPANY = uuid4()
_NOW = datetime(2026, 11, 9, tzinfo=UTC)
_KEY = date(2025, 12, 31)
YEAR = FiscalPeriod("boekjaar", "2025", date(2024, 12, 30), date(2025, 12, 28), "ESEF")
CALENDAR = (YEAR,)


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
    assert (item.status, item.period, item.notice) == ("bevestigd", YEAR.period, None)
    assert [(v.source, v.origin, v.observation.source_path) for v in item.values] == [
        ("esef", "A", "A ifrs-full:X"),
        ("eodhd", "levering-1", f"Financials.boekjaar.{_KEY}"),
    ]
    assert result.uncoupled == ()


@pytest.mark.parametrize("verplicht", [False, True])
def test_leveranciersnul_vraagt_alleen_aandacht_als_de_combinatie_verplicht_is(
    verplicht: bool,
) -> None:
    concept = "rentebaten"
    result = confirm(CALENDAR, [eodhd(concept, "0")], currency="EUR")
    overzicht = overview(
        CALENDAR,
        result,
        (),
        reference_date=_NOW.date(),
        obligations={concept: PeriodRequirement("proef", fiscal_years=1)} if verplicht else {},
        currency="EUR",
    )
    (rij,) = (r for r in overzicht.rows if r.concept == concept and r.period == YEAR.period)

    assert rij.required is verplicht and not rij.usable
    assert rij.attention == (
        "ongeldige waarde: leveranciersnul zonder bevestiging" if verplicht else None
    )


def test_koppeling_alleen_via_de_boekjaren_uit_esef() -> None:
    calendar_year = eodhd("netto_omzet", "100")
    other_start = esef("netto_omzet", "100", start=date(2025, 1, 1))
    stand = esef("liquide_middelen", "7", start=None, end=date(2025, 12, 28))
    stand_elsewhere = esef("liquide_middelen", "7", start=None, end=date(2025, 12, 31))

    result = confirm((YEAR,), [calendar_year, other_start, stand, stand_elsewhere])

    assert [(c.concept, c.period, c.on_date, c.status) for c in result.confirmations] == [
        ("netto_omzet", YEAR.period, None, "leidend"),
        ("liquide_middelen", None, date(2025, 12, 28), "leidend"),
    ]
    assert result.uncoupled == (other_start, stand_elsewhere)
    # Zonder boekjaren koppelt niets.
    empty = confirm((), [calendar_year, stand])
    assert (empty.confirmations, set(empty.uncoupled)) == ((), {calendar_year, stand})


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


def test_een_ingetrokken_waarneming_telt_niet_mee() -> None:
    manual = [document("netto_omzet", "99", withdrawn=True)]

    result = confirm(CALENDAR, [esef("netto_omzet", "100")], manual)

    assert [(c.status, len(c.values)) for c in result.confirmations] == [("leidend", 1)]
    assert result.uncoupled == ()


@pytest.mark.parametrize("concept", ["ontvangen_rente_in_cfo", "belastinggrondslag_cfo_bevestigd"])
@pytest.mark.parametrize("withdrawn", [False, True])
def test_waarneming_van_vervallen_begrip_blijft_zichtbaar(concept: str, withdrawn: bool) -> None:
    observation = document(concept, "1", withdrawn=withdrawn)
    if concept == "belastinggrondslag_cfo_bevestigd":
        observation = replace(observation, unit="aantal", currency=None)
    result = confirm(CALENDAR, (), (observation,))
    assert result.confirmations == ()

    view = overview(CALENDAR, result, (observation,), reference_date=_NOW.date(), obligations={})

    (row,) = (r for r in view.rows if r.concept == concept)
    assert row.period == YEAR.period and row.unit == observation.unit
    assert not (row.required or row.usable) and row.attention is None
    assert row.calendar_label is None
    if withdrawn:
        assert row.withdrawn == (observation,) and row.values == ()
    else:
        (value,) = row.values
        assert value.observation == observation


# --- Automatisch nalezen ----------------------------------------------------------------


@pytest.mark.parametrize("bron", [eodhd, esef])
@pytest.mark.parametrize(
    ("documentwaarde", "status"),
    [("99.6", "bevestigd"), ("100.4", "bevestigd"), ("99.4", "conflict")],
)
def test_een_documentwaarde_binnen_een_half_procent_bevestigt_de_bronwaarde(
    bron: Callable[[str, str], SourceValue], documentwaarde: str, status: str
) -> None:
    """Op 0,4% bevestigen documentwaarde en bronwaarde elkaar en telt de waarde vooraan in de
    bronvolgorde (ESEF vóór document, document vóór EODHD); op 0,6% telt die waarde met het
    verschil als melding."""
    result = confirm(
        CALENDAR,
        [bron("netto_omzet", "100")],
        [document("netto_omzet", documentwaarde)],
        currency="EUR",
    )

    (item,) = result.confirmations
    assert item.status == status
    (waarde,) = snapshot_values(result.confirmations)
    getelde = Decimal(100) if bron is esef else Decimal(documentwaarde)
    assert waarde.value == getelde
    if status == "conflict":
        assert item.notice is not None
        return
    assert waarde.document_confirmed and item.notice is None
    assert {(s.source, s.value) for s in waarde.sources} == {
        ("esef" if bron is esef else "eodhd", Decimal(100)),
        ("document", Decimal(documentwaarde)),
    }


def test_automatisch_nalezen_vraagt_alleen_vereiste_combinaties_met_een_gestructureerde_bron() -> (
    None
):
    """Een leidende EODHD-omzet over een periode van het document komt in de vraag; een
    andere periode, een begrip met bron E (een stand) en een waarde alleen uit een ander
    document niet."""
    manual = [document("brutomarge", "40")]
    result = confirm(
        CALENDAR,
        [eodhd("netto_omzet", "100"), esef("contractverplichtingen", "5", start=None)],
        manual,
    )
    rows = overview(CALENDAR, result, manual, reference_date=_NOW.date(), obligations={}).rows
    gelezen = {"netto_omzet", "brutomarge", "contractverplichtingen"}

    def gevraagd(ends: set[date] | None) -> list[tuple[str, str | None, str]]:
        return [
            (r.concept, r.calendar_label, r.status)
            for r in single_source_requirements(CALENDAR, rows, _NOW.date(), gelezen, ends)
        ]

    assert {(r.concept, r.status) for r in rows if r.period is not None or r.on_date} >= {
        ("netto_omzet", "leidend"),
        ("brutomarge", "leidend"),
        ("contractverplichtingen", "leidend"),
    }
    assert gevraagd(None) == gevraagd({YEAR.end}) == [("netto_omzet", "2025", "leidend")]
    assert gevraagd({date(2024, 12, 29)}) == []
    # Buiten de leesbehoefte vraagt de run niets.
    assert single_source_requirements(CALENDAR, rows, _NOW.date(), {"brutomarge"}, None) == ()


def test_een_stand_op_een_datum_vergelijkt_exact() -> None:
    """Liquide middelen 996 in het document tegen 1000 bij EODHD: het document telt, het
    verschil is een melding."""
    stand = YEAR.end
    manual = [document("liquide_middelen", "996", span=(None, stand))]

    result = confirm(CALENDAR, [eodhd("liquide_middelen", "1000")], manual, currency="EUR")

    (item,) = result.confirmations
    assert (item.on_date, item.status) == (stand, "conflict")
    (waarde,) = snapshot_values(result.confirmations)
    assert (waarde.value, [s.source for s in waarde.sources]) == (Decimal(996), ["document"])
