"""Jaarsom over gemengde kwartalen (esef-leidend-6): pure functies, bedragen zoals bij Ahold;
Meetbare acceptatie 1, 2 en 4 van `.ai/features/esef-leidend-6`. Meetbare acceptatie 3
(alleen EODHD-kwartalen en een leidend EODHD-jaar) bewaakt
`test_kwartalen_automatisch.test_ma8_jaaranker_van_alleen_eodhd_of_twee_gelijke_kwartalen_blijft_een_bron`.

Risico's: een kwartaal dat zonder document of buiten de marge automatisch telt, en een
keuze die door de jaarsom wordt overschreven.
"""

from decimal import Decimal
from uuid import uuid4

from test_kwartalen_automatisch import (
    _COMPANY,
    _NOW,
    CALENDAR,
    _status,
    eodhd_year,
    esef,
    quarters,
    run,
)

from aimm.evidence.completeness import document_rounding
from aimm.evidence.contracts import FigureEvidence, ManualObservation, SourceValue

_MLN = 1_000_000


def _figure(concept: str, label: str, shown: str) -> ManualObservation:
    """Een automatische documentwaarde in miljoenen, zoals een figure-run haar vastlegt."""
    period = next(p for p in CALENDAR if p.label == label)
    return ManualObservation(
        id=uuid4(), company_id=_COMPANY, concept=concept, period_kind="kwartaal",
        period_label=label, period_start=period.start, period_end=period.end,
        value=Decimal(shown) * _MLN, unit="bedrag", currency="EUR", document_id=uuid4(),
        document_security_id=uuid4(), filename="kwartaalbericht.pdf",
        media_type="application/pdf", position=1, reason="synthetisch", recorded_at=_NOW,
        figure=FigureEvidence(uuid4(), f"{concept} {shown}", label, shown, _MLN),
    )  # fmt: skip


def _millions(amounts: list[str]) -> list[str]:
    return [str(int(a) * _MLN) for a in amounts]


def _capex() -> tuple[list[SourceValue], list[ManualObservation]]:
    """Q1 alleen EODHD 609, Q2 document 618 tegen EODHD 0, Q3 bevestigd 578, Q4 document 759
    tegen EODHD 0; ESEF-jaar 2.564."""
    ppe = "PurchaseOfPropertyPlantAndEquipment"
    values = [
        esef("capex_totaal", ppe, str(2564 * _MLN)),
        *quarters("capex_totaal", _millions(["609", "0", "578", "0"])),
    ]
    manual = [
        _figure("capex_totaal", label, shown)
        for label, shown in (("2025-Q2", "618"), ("2025-Q3", "578"), ("2025-Q4", "759"))
    ]
    return values, manual


def _depreciation(annual: str = "3586") -> tuple[list[SourceValue], list[ManualObservation]]:
    """Documentkwartalen 929, 889, 885, 882 tegen EODHD 937, 933, 885, 883; EODHD-jaar."""
    concept = "afschrijvingen_amortisatie"
    values = [
        eodhd_year(concept, str(int(Decimal(annual) * _MLN))),
        *quarters(concept, _millions(["937", "933", "885", "883"])),
    ]
    manual = [
        _figure(concept, f"2025-Q{n}", shown)
        for n, shown in enumerate(["929", "889", "885", "882"], 1)
    ]
    return values, manual


def test_ma1_capex_gemengde_kwartalen_tellen_op_het_esef_jaar() -> None:
    values, manual = _capex()

    found, taken, statuses = run(values, document_rounding(manual), manual=manual)

    assert _status(found, "capex_totaal", "2025") == ["leidend", "leidend", "bevestigd", "leidend"]
    counted = {
        v.period.label: (v.value, [s.source for s in v.sources])
        for v in taken
        if v.concept == "capex_totaal" and v.period is not None and v.period.kind == "kwartaal"
    }
    assert counted["2025-Q1"] == (Decimal(609 * _MLN), ["eodhd"])
    assert counted["2025-Q2"] == (Decimal(618 * _MLN), ["document"])
    assert counted["2025-Q4"] == (Decimal(759 * _MLN), ["document"])
    assert {statuses["capex_totaal", f"2025-Q{n}"] for n in range(1, 5)} == {"beschikbaar"}


def test_ma4_een_som_net_buiten_de_marge_laat_alles_zoals_het_was() -> None:
    """Som 3.585 tegen een jaar van 3.588: verschil 3 mln, marge 5 x 0,5 mln."""
    values, manual = _depreciation("3588")

    found, _, _ = run(values, document_rounding(manual), manual=manual)

    concept = "afschrijvingen_amortisatie"
    assert _status(found, concept, "2025") == ["conflict", "conflict", "bevestigd", "conflict"]
