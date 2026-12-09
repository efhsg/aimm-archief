"""Bruto schuld zonder leases als afleiding uit één EODHD-levering: pure functies,
synthetische bedragen; Meetbare acceptatie 2-5 van `.ai/features/bruto-schuld-grote-jaarverslagen`.

Risico's: een afleiding die telt terwijl een bronwaarde niet telt, die een eigen waarde of
keuze van het begrip overschrijft, die een documentwaarde of een andere levering mengt, die
jaareinden mengt of negatief is, en een snapshot dat de afgeleide waarde als nul of zonder
haar bronwaarden bewaart.
"""

import json
from collections.abc import Mapping, Sequence
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aimm.application.bootstrap import VERPLICHTING
from aimm.evidence.completeness import (
    check_completeness,
    confirm,
    current_choices,
    overview,
    snapshot_observations,
    snapshot_rulings,
    snapshot_values,
    with_gross_debt,
    with_notices,
)
from aimm.evidence.contracts import (
    Choice,
    CompletenessInput,
    FinancialObservation,
    FiscalPeriod,
    ManualObservation,
    OverviewRow,
    SnapshotValue,
    SourceValue,
)
from aimm.evidence.normalization import sec_debt_notice, sec_filings, sec_financials

_COMPANY = uuid4()
_NOW = datetime(2026, 11, 15, tzinfo=UTC)
PEILDATUM = date(2026, 11, 15)
Y2024 = FiscalPeriod("boekjaar", "2024", date(2024, 1, 1), date(2024, 12, 29), "ESEF")
Y2025 = FiscalPeriod("boekjaar", "2025", date(2024, 12, 30), date(2025, 12, 28), "ESEF")
CALENDAR = (Y2024, Y2025)


def eodhd_year(concept: str, amount: str, year: FiscalPeriod = Y2025) -> SourceValue:
    key = date(int(year.label), 12, 31)
    return SourceValue(
        "eodhd",
        "L1",
        FinancialObservation(
            concept, "boekjaar", key, Decimal(amount), "bedrag", "EUR", f"L1 {concept} {key}"
        ),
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


# Ahold 2025: `longTermDebt` en `shortLongTermDebt` van levering L1 (18.403 = 4.577 + 1.852 +
# leases 11.974).
_AHOLD_PARTS = {("L1", date(2025, 12, 31)): (4_577 * _MLN, 1_852 * _MLN)}


def _run(
    values: list[SourceValue],
    manual: Sequence[ManualObservation] = (),
    choices: Sequence[Choice] = (),
    currency: str = "EUR",
    debt: Mapping[tuple[str, date], tuple[Decimal | None, ...]] = _AHOLD_PARTS,
) -> tuple[dict[tuple[str, date], OverviewRow], tuple[SnapshotValue, ...], dict[object, str]]:
    """Overzicht met afleiding, wat een nieuw snapshot opneemt en zijn volledigheid."""
    current = current_choices(choices, manual, CALENDAR)
    confirmed = confirm(CALENDAR, values, manual, currency=currency)
    result = with_gross_debt(confirmed, current, CALENDAR, debt=debt, currency=currency)
    taken = snapshot_values(result.confirmations, current)
    completeness = check_completeness(
        CompletenessInput(
            _COMPANY,
            PEILDATUM,
            tuple(p.period for p in CALENDAR),
            snapshot_observations(taken, current),
            snapshot_rulings(result.confirmations, current),
            currency=currency,
        ),
        VERPLICHTING,
    )
    view = overview(
        CALENDAR,
        result,
        manual,
        choices,
        current,
        reference_date=PEILDATUM,
        currency=currency,
        obligations=VERPLICHTING,
    )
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


def test_de_afgeleide_schuld_staat_in_de_rekenvaluta() -> None:
    """Bruto schuld 100 USD min leases 30 USD is 70 USD, ook in Bevestiging."""
    usd = [replace(v, observation=replace(v.observation, currency="USD")) for v in (
        _eodhd(_TOTAL, 100), _eodhd(_LEASES, 30))]  # fmt: skip
    parts = {("L1", date(2025, 12, 31)): (50 * _MLN, 20 * _MLN)}  # 50 + 20 + leases 30 = 100
    rows, taken, _ = _run(usd, currency="USD", debt=parts)
    row = rows[_DEBT, Y2025.end]
    assert (row.derived_value, row.derived_currency) == (70 * _MLN, "USD")
    (value,) = [v for v in taken if v.concept == _DEBT]
    assert (value.value, value.currency) == (70 * _MLN, "USD")


@pytest.mark.parametrize(
    ("values", "manual", "choices", "reason"),
    [
        ([_eodhd(_TOTAL, 18_403)], [_document(_LEASES, 11_974)], [], "niet uit EODHD"),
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


def test_geen_afleiding_als_het_totaal_de_leases_niet_bevat() -> None:
    # ASML 2024: 4.687,6 = 3.677,3 + 1.010,3 zonder de leases van 306,0.
    asml = {("L1", date(2025, 12, 31)): (Decimal(3_677_300_000), Decimal(1_010_300_000))}
    values = [eodhd_year(_TOTAL, "4687600000"), eodhd_year(_LEASES, "306000000")]

    rows, taken, _ = _run(values, debt=asml)

    row = rows[_DEBT, Y2025.end]
    assert row.status != "afgeleid"
    assert not [v for v in taken if v.origin == "afgeleid"]
    assert row.notice is not None
    for part in (
        "longTermDebt 3677300000",
        "shortLongTermDebt 1010300000",
        "capitalLeaseObligations 306000000",
        "= 4993600000",
    ):
        assert part in row.notice
    assert rows[_TOTAL, Y2025.end].usable


# AAPL 2026 (10-K 0000320193-26-000026, in mln USD): leningen 78.114 (= 9.906 + 68.208),
# commercial paper 1.997, operationele leases 12.912 (= 1.554 + 11.358), financiële 1.456.
_APPLE = {
    "LongTermDebt": 78_114, "LongTermDebtCurrent": 9_906, "LongTermDebtNoncurrent": 68_208,
    "CommercialPaper": 1_997, "OperatingLeaseLiability": 12_912,
    "OperatingLeaseLiabilityCurrent": 1_554, "OperatingLeaseLiabilityNoncurrent": 11_358,
    "FinanceLeaseLiability": 1_456,
}  # fmt: skip
_US = FiscalPeriod("boekjaar", "2026", date(2025, 9, 28), date(2026, 9, 26), "EODHD: 2026-09-26")


@pytest.mark.parametrize(
    ("tags", "expected"),
    [
        (_APPLE, 94_479),  # overlappende tags: elk subtotaal één keer
        ({k: v for k, v in _APPLE.items() if k != "FinanceLeaseLiability"}, 93_023),
        ({k: v for k, v in _APPLE.items() if k != "FinanceLeaseLiability"}
         | {"FinanceLeaseLiabilityCurrent": 700}, None),
        # Tesla 2025: `LongTermDebt` 6.584 is alleen langlopend, `DebtCurrent` 1.569 apart.
        ({"LongTermDebt": 6_584, "DebtCurrent": 1_569, "OperatingLeaseLiability": 6_343,
          "FinanceLeaseLiability": 223}, None),
        # Centrus 2025: `DebtCurrent` 0 naast `LongTermDebt` 1.174,8; geen financiële leases.
        ({"LongTermDebt": Decimal("1174.8"), "DebtCurrent": 0,
          "OperatingLeaseLiability": Decimal("2.5")}, Decimal("1177.3")),
    ],
    ids=["overlap", "lease-afwezig", "lease-onvolledig", "kortlopend-ongedekt", "kortlopend-nul"],
)  # fmt: skip
def test_bruto_schuld_uit_de_10k_telt_naast_afwijkend_eodhd(
    tags: dict[str, int | Decimal], expected: int | Decimal | None
) -> None:
    """AF-14: EODHD 80.111 zonder leases; de 10-K-som telt, anders EODHD met melding."""
    row = {"end": "2026-09-26", "accn": "A26", "form": "10-K", "filed": "2026-10-30"}
    payload = {"facts": {"us-gaap": {
        tag: {"units": {"USD": [row | {"val": int(millions * _MLN)}]}}
        for tag, millions in tags.items()
    }}}  # fmt: skip
    filings = sec_filings(json.dumps(payload))
    sec = [
        SourceValue("sec", "S1", value)
        for value in sec_financials(filings, _US, _US.end, "USD")
        if value.concept == _TOTAL
    ]
    eodhd = SourceValue(
        "eodhd",
        "L1",
        FinancialObservation(
            _TOTAL, "boekjaar", _US.end, 80_111 * _MLN, "bedrag", "USD", "L1 shortLongTermDebtTotal"
        ),
    )
    notice = sec_debt_notice(filings, _US.end, "USD")
    result = with_notices(
        confirm((_US,), [*sec, eodhd], currency="USD", calculation_source="EODHD"),
        {} if notice is None else {(_TOTAL, _US.end): notice},
    )

    (found,) = [c for c in result.confirmations if c.concept == _TOTAL]
    assert found.status == "leidend"
    if expected is None:
        assert not sec and found.values == (eodhd,)
        reason = (
            "leningen niet aantoonbaar inclusief kortlopend deel"
            if "DebtCurrent" in tags
            else "us-gaap:FinanceLeaseLiability of FinanceLeaseLiabilityCurrent + "
            "FinanceLeaseLiabilityNoncurrent ontbreekt"
        )
        assert found.notice == (
            f"10-K A26 geeft geen bruto schuld inclusief leases: {reason} op 2026-09-26; EODHD telt"
        )
        return
    amount = Decimal(int(expected * _MLN))
    lead = found.values[0].observation
    assert (found.values[0].source, lead.value) == ("sec", amount)
    assert lead.source_path.count("LongTermDebt") == 1
    assert ("geen tag voor FinanceLease" in lead.source_path) is (
        "FinanceLeaseLiability" not in tags
    )
    assert found.notice == (
        f"EODHD wijkt af, informatief: boekjaar {80_111 * _MLN} USD; SEC {amount} USD telt"
    )
