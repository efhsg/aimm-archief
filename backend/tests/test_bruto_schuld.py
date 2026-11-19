"""Bruto schuld zonder leases als afleiding uit één EODHD-levering: pure functies,
synthetische bedragen; Meetbare acceptatie 2-5 van `.ai/features/bruto-schuld-grote-jaarverslagen`.

Risico's: een afleiding die telt terwijl een bronwaarde niet telt, die een eigen waarde of
keuze van het begrip overschrijft, die een documentwaarde of een andere levering mengt, die
jaareinden mengt of negatief is, en een snapshot dat de afgeleide waarde als nul of zonder
haar bronwaarden bewaart.
"""

from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest
from test_kwartalen_automatisch import (
    _COMPANY,
    _NOW,
    CALENDAR,
    PEILDATUM,
    Y2024,
    Y2025,
    _choice,
    eodhd_year,
)

from aimm.evidence.completeness import (
    check_completeness,
    confirm,
    current_choices,
    open_requirements,
    overview,
    snapshot_observations,
    snapshot_rulings,
    snapshot_values,
    with_gross_debt,
)
from aimm.evidence.contracts import (
    Choice,
    CompletenessInput,
    ManualObservation,
    OverviewRow,
    SnapshotValue,
    SourceValue,
)

_TOTAL, _LEASES, _DEBT = "bruto_schuld_totaal", "leaseverplichtingen", "bruto_schuld_zonder_leases"
_MLN = Decimal(1_000_000)


def _eodhd(concept: str, millions: int, *, year: str = "2025", delivery: str = "L1") -> SourceValue:
    value = eodhd_year(concept, str(millions * _MLN), Y2025 if year == "2025" else Y2024)
    return replace(value, origin=delivery)


def _document(concept: str, millions: int) -> ManualObservation:
    return ManualObservation(
        id=uuid4(), company_id=_COMPANY, concept=concept, period_kind="boekjaar",
        period_label="2025", period_start=None, period_end=Y2025.end,
        value=Decimal(millions * _MLN), unit="bedrag", currency="EUR", document_id=uuid4(),
        document_security_id=uuid4(), filename="jaarverslag-2025.pdf",
        media_type="application/pdf", position=29, reason="synthetisch", recorded_at=_NOW,
    )  # fmt: skip


def _run(
    values: list[SourceValue],
    manual: Sequence[ManualObservation] = (),
    choices: Sequence[Choice] = (),
) -> tuple[dict[tuple[str, date], OverviewRow], tuple[SnapshotValue, ...], dict[object, str]]:
    """Overzicht met afleiding, wat een nieuw snapshot opneemt en zijn volledigheid."""
    current = current_choices(choices, manual, CALENDAR)
    result = with_gross_debt(confirm(CALENDAR, values, manual), current, CALENDAR)
    taken = snapshot_values(result.confirmations, current)
    completeness = check_completeness(
        CompletenessInput(
            _COMPANY,
            PEILDATUM,
            tuple(p.period for p in CALENDAR),
            snapshot_observations(taken, current),
            snapshot_rulings(result.confirmations, current),
        )
    )
    view = overview(CALENDAR, result, manual, choices, current, reference_date=PEILDATUM)
    rows = {(r.concept, r.on_date): r for r in view.rows if r.on_date is not None}
    statuses: dict[object, str] = {
        (c.concept, c.on_date): c.status for c in completeness.combinations if c.on_date
    }
    return rows, taken, statuses


def test_ma2_het_verschil_uit_een_levering_is_afgeleid_en_telt_in_het_snapshot() -> None:
    rows, taken, statuses = _run([_eodhd(_TOTAL, 18_403), _eodhd(_LEASES, 11_974)])

    key = (_DEBT, Y2025.end)
    row = rows[key]
    assert (row.status, row.derived_value, row.usable) == ("afgeleid", 6_429 * _MLN, True)
    assert row.notice is not None and "18403000000" in row.notice and "11974000000" in row.notice
    assert statuses[key] == "beschikbaar"
    (value,) = [v for v in taken if (v.concept, v.on_date) == key]
    assert (value.origin, value.value) == ("afgeleid", 6_429 * _MLN)
    assert [(s.source, s.origin, s.value) for s in value.sources] == [
        ("eodhd", "L1", 18_403 * _MLN),
        ("eodhd", "L1", 11_974 * _MLN),
    ]


def _debt_choice() -> Choice:
    return replace(
        _choice("eodhd", "6000000000", "L1"), concept=_DEBT, period_start=None,
        period_kind="boekjaar", period_label="2025", period_end=Y2025.end,
    )  # fmt: skip


_LEASE_DOCUMENT = _document(_LEASES, 11_974)


def _lease_choice() -> Choice:
    return replace(
        _debt_choice(), concept=_LEASES, value=_LEASE_DOCUMENT.value, source="document",
        origin=str(_LEASE_DOCUMENT.id), source_path="document pad",
    )  # fmt: skip


_TOTAL_DOCUMENT = _document(_TOTAL, 18_403)


def _total_choice() -> Choice:
    return replace(
        _debt_choice(), concept=_TOTAL, value=_TOTAL_DOCUMENT.value, source="document",
        origin=str(_TOTAL_DOCUMENT.id), source_path="document pad",
    )  # fmt: skip


@pytest.mark.parametrize(
    ("values", "manual", "choices", "reason"),
    [
        # MA3: de leases tellen niet; geen afleiding en geen melding.
        ([_eodhd(_TOTAL, 18_403)], [], [], None),
        # MA3: het begrip heeft zelf een waarneming of een keuze.
        ([_eodhd(_TOTAL, 18_403), _eodhd(_LEASES, 11_974)], [_document(_DEBT, 6_430)], [], None),
        ([_eodhd(_TOTAL, 18_403), _eodhd(_LEASES, 11_974)], [], [_debt_choice()], None),
        # MA3: de leases komen uit een document of uit een andere levering.
        ([_eodhd(_TOTAL, 18_403)], [_document(_LEASES, 11_974)], [], "niet uit EODHD"),
        (
            [_eodhd(_TOTAL, 18_403), _eodhd(_LEASES, 11_974, delivery="L2")],
            [],
            [],
            "verschillende EODHD-leveringen",
        ),
        # MA3: zonder totaal geven leases uit een document of keuze toch een melding.
        ([], [_document(_LEASES, 11_974)], [], "niet uit EODHD"),
        ([], [_LEASE_DOCUMENT], [_lease_choice()], "uit een keuze"),
        # MA3: zonder leases geeft een totaal uit een document of keuze toch een melding.
        ([], [_TOTAL_DOCUMENT], [], "niet uit EODHD"),
        ([], [_TOTAL_DOCUMENT], [_total_choice()], "uit een keuze"),
        # MA4: een totaal van 2024 en leases van 2025.
        ([_eodhd(_TOTAL, 18_403, year="2024"), _eodhd(_LEASES, 11_974)], [], [], None),
        # MA5: een negatief verschil.
        ([_eodhd(_TOTAL, 10_000), _eodhd(_LEASES, 11_974)], [], [], "negatief"),
    ],
)
def test_ma3_tot_ma5_geen_afgeleide_waarde(
    values: list[SourceValue],
    manual: list[ManualObservation],
    choices: list[Choice],
    reason: str | None,
) -> None:
    rows, taken, _ = _run(values, manual, choices)

    assert not [v for v in taken if v.origin == "afgeleid"]
    debt = [r for (concept, _), r in rows.items() if concept == _DEBT]
    assert all(r.status != "afgeleid" for r in debt)
    notices = [r.notice for r in debt if r.status == "ontbrekend" and r.notice is not None]
    if reason is None:
        assert notices == []
    else:
        assert len(notices) == 1 and notices[0].startswith("niet afgeleid") and reason in notices[0]
        assert not rows[_DEBT, Y2025.end].usable


def test_ma3_een_leveranciersnul_die_alleen_dankzij_een_document_telt_geeft_een_melding() -> None:
    rows, taken, _ = _run([_eodhd(_TOTAL, 18_403), _eodhd(_LEASES, 0)], [_document(_LEASES, 0)])

    assert rows[_LEASES, Y2025.end].usable  # de nul telt, maar alleen door het document
    assert not [v for v in taken if v.origin == "afgeleid"]
    row = rows[_DEBT, Y2025.end]
    assert row.status == "ontbrekend" and row.notice is not None
    assert "alleen dankzij een document" in row.notice


def test_ma2_bronnen_zijn_de_jaarwaarden_van_een_balansdatum() -> None:
    """Een gelijke EODHD-kwartaalwaarde op het jaareinde is geen bron van de afleiding."""
    yearly = _eodhd(_LEASES, 11_974)
    quarter = replace(
        yearly,
        observation=replace(
            yearly.observation,
            period_kind="kwartaal",
            provider_key=Y2025.end,
            source_path="Financials.Balance_Sheet.quarterly.2025-12-28.capitalLeaseObligations",
        ),
    )
    _, taken, _ = _run([_eodhd(_TOTAL, 18_403), quarter, yearly])

    (value,) = [v for v in taken if (v.concept, v.on_date) == (_DEBT, Y2025.end)]
    assert [s.source_path for s in value.sources] == [
        f"L1 {_TOTAL} 2025-12-31",
        f"L1 {_LEASES} 2025-12-31",
    ]


def test_bron_e_een_figure_run_vraagt_het_totaal_niet() -> None:
    """Bron E: een figure-run vraagt `bruto_schuld_totaal` nooit, ook niet als het niet telt.
    Zo maakt een documentbedrag (18.404 naast EODHD 18.403) er geen conflict van."""
    values = [_eodhd(_LEASES, 11_974)]
    current = current_choices((), (), CALENDAR)
    result = with_gross_debt(confirm(CALENDAR, values, ()), current, CALENDAR)
    view = overview(CALENDAR, result, (), (), current, reference_date=PEILDATUM)

    asked = {(r.concept, r.on_date) for r in open_requirements(CALENDAR, view.rows, PEILDATUM)}
    assert (_DEBT, Y2025.end) in asked
    assert (_TOTAL, Y2025.end) not in asked
