"""Gedeelde kalenderberekeningen voor verslagperioden."""

import calendar as months
from collections.abc import Iterable
from datetime import date, timedelta

from aimm.evidence.contracts import FiscalPeriod, ReportPeriod

_QUARTER_WEEKS = timedelta(weeks=13)


def quarters(year: ReportPeriod) -> tuple[ReportPeriod, ...]:
    """De vier kwartalen van een boekjaar, alleen ter plekke berekend: loopt het boekjaar van
    de eerste tot de laatste dag van een maand, dan kwartalen van drie maanden; anders Q1 tot
    en met Q3 elk 13 weken vanaf het begin en Q4 de rest."""
    monthly = year.start.day == 1 and (year.end + timedelta(days=1)).day == 1
    starts = [
        _add_months(year.start, 3 * index) if monthly else year.start + _QUARTER_WEEKS * index
        for index in range(4)
    ]
    ends = [following - timedelta(days=1) for following in starts[1:]] + [year.end]
    return tuple(
        ReportPeriod("kwartaal", f"{year.label}-Q{index}", start, end)
        for index, (start, end) in enumerate(zip(starts, ends, strict=True), 1)
    )


def _add_months(day: date, count: int) -> date:
    """De eerste van de maand `count` maanden na `day` (de eerste van een maand)."""
    month = day.month - 1 + count
    return date(day.year + month // 12, month % 12 + 1, 1)


def periods_until(
    calendar: Iterable[FiscalPeriod], reference: date, *, legacy: bool = False
) -> tuple[ReportPeriod, ...]:
    """Boekjaren uit ESEF en EODHD, doorgetrokken tot voorbij `reference`, met kwartalen."""
    # legacy: de oude afleiding met vaste dagenlengte, om eerder vastgelegde grenzen te herkennen.
    years = [
        ReportPeriod(p.kind, p.label, p.start, p.end) for p in calendar if p.kind == "boekjaar"
    ]
    if not years:
        return ()
    last = max(years, key=lambda p: p.end)
    length = last.end - last.start + timedelta(days=1)

    def shift(day: date, count: int) -> date:
        # 52 en 53 weken houden hun vaste lengte; anders 12 kalendermaanden, maandeinde blijft.
        if legacy or length.days in (364, 371):
            return day + length * count
        end = months.monthrange(day.year + count, day.month)[1]
        month_end = day.day == months.monthrange(day.year, day.month)[1]
        return day.replace(year=day.year + count, day=end if month_end else day.day)

    offset = 1
    while shift(last.end, offset - 1) < reference:
        years.append(
            ReportPeriod(
                "boekjaar",
                str(int(last.label) + offset),
                shift(last.start, offset),
                shift(last.end, offset),
            )
        )
        offset += 1
    return tuple(period for year in years for period in (year, *quarters(year)))


def due_in_window(period: ReportPeriod, reference: date) -> bool:
    # Twaalf kalendermaanden, met 28 februari als grens voor een schrikkelpeildatum.
    start = reference.replace(
        year=reference.year - 1,
        day=28 if reference.month == 2 and reference.day == 29 else reference.day,
    )
    delay = 60 if period.kind == "kwartaal" else 120
    return start < period.end <= reference and period.end + timedelta(days=delay) <= reference
