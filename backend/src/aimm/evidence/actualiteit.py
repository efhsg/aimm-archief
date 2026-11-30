"""Periodedekking en actualiteit, uitsluitend uit lokaal vastgelegde zoekuitkomsten."""

import calendar as months
from collections.abc import Iterable, Mapping
from datetime import date, timedelta
from uuid import UUID

from aimm.evidence.contracts import (
    Document,
    DocumentActualiteit,
    FiscalPeriod,
    ReportPeriod,
    ReportSearch,
)


def coverage(
    searches: Iterable[ReportSearch], documents: Iterable[Document]
) -> dict[ReportPeriod, UUID]:
    active = {d.id for d in documents if d.withdrawn_at is None}
    covered = {}
    for search in searches:
        periods = {p.label: p for p in search.periods}
        for candidate in search.candidates:
            if (
                candidate.document_id is not None
                and candidate.outcome in ("toegevoegd", "al aanwezig")
                and candidate.document_id in active
                and candidate.period in periods
            ):
                covered[periods[candidate.period]] = candidate.document_id
    return covered


def periods_until(
    calendar: Iterable[FiscalPeriod], reference: date, *, legacy: bool = False
) -> tuple[ReportPeriod, ...]:
    # legacy: de oude afleiding met vaste dagenlengte, om eerder vastgelegde grenzen te herkennen.
    periods = [ReportPeriod(p.kind, p.label, p.start, p.end) for p in calendar]
    years = [p for p in periods if p.kind == "boekjaar"]
    if not years:
        return tuple(periods)
    last = max(years, key=lambda p: p.end)
    template = [p for p in periods if last.start <= p.start <= p.end <= last.end]
    length = last.end - last.start + timedelta(days=1)

    def shift(day: date, years: int) -> date:
        # 52 en 53 weken houden hun vaste lengte; anders 12 kalendermaanden, maandeinde blijft.
        if legacy or length.days in (364, 371):
            return day + length * years
        end = months.monthrange(day.year + years, day.month)[1]
        month_end = day.day == months.monthrange(day.year, day.month)[1]
        return day.replace(year=day.year + years, day=end if month_end else day.day)

    offset = 1
    while shift(last.end, offset - 1) < reference:
        for period in template:
            label = str(int(last.label) + offset) + period.label[len(last.label) :]
            periods.append(
                ReportPeriod(
                    period.kind, label, shift(period.start, offset), shift(period.end, offset)
                )
            )
        offset += 1
    return tuple(periods)


def predecessor(period: ReportPeriod, periods: Iterable[ReportPeriod]) -> ReportPeriod | None:
    label = str(int(period.label[:4]) - 1) + period.label[4:]
    return next((p for p in periods if p.kind == period.kind and p.label == label), None)


def due_in_window(period: ReportPeriod, reference: date) -> bool:
    # Twaalf kalendermaanden, met 28 februari als grens voor een schrikkelpeildatum.
    start = reference.replace(
        year=reference.year - 1,
        day=28 if reference.month == 2 and reference.day == 29 else reference.day,
    )
    delay = 60 if period.kind == "kwartaal" else 120
    return start < period.end <= reference and period.end + timedelta(days=delay) <= reference


def _current(
    covered: Mapping[ReportPeriod, UUID],
    periods: Iterable[ReportPeriod],
    legacy: Iterable[ReportPeriod],
) -> dict[ReportPeriod, UUID]:
    # Een vastgelegde periode dekt alleen met de huidige grenzen of die van de oude dagenafleiding.
    periods = tuple(periods)
    known = set(periods) | set(legacy)
    documents = {(p.kind, p.label): d for p, d in covered.items() if p in known}
    return {p: documents[p.kind, p.label] for p in periods if (p.kind, p.label) in documents}


def actualiteit(
    periods: Iterable[ReportPeriod],
    covered: Mapping[ReportPeriod, UUID],
    reference: date,
    legacy: Iterable[ReportPeriod] = (),
) -> DocumentActualiteit:
    periods = tuple(periods)
    if not covered:
        return DocumentActualiteit("onbekend", reason="geen periodedekking")
    covered = _current(covered, periods, legacy)
    expected = [
        p for p in periods if due_in_window(p, reference) and predecessor(p, periods) in covered
    ]
    if not expected:
        return DocumentActualiteit("onbekend", reason="geen verwachte periode in het venster")
    missing = tuple(
        p.label for p in sorted(expected, key=lambda p: (p.end, p.label)) if p not in covered
    )
    if missing:
        return DocumentActualiteit("verouderd", missing=missing)
    latest = max(expected, key=lambda p: (p.end, p.kind == "boekjaar"))
    return DocumentActualiteit("actueel", period=latest, document_id=covered[latest])


def search_labels(
    calendar: Iterable[FiscalPeriod], covered: Mapping[ReportPeriod, UUID], reference: date
) -> set[str]:
    calendar = tuple(calendar)
    periods = periods_until(calendar, reference)
    existing = {p.label for p in calendar}
    covered = _current(covered, periods, periods_until(calendar, reference, legacy=True))
    labels = set()
    for period in periods:
        if period.label in existing:
            continue
        if due_in_window(period, reference) and period not in covered:
            labels.add(period.label)
            previous = predecessor(period, periods)
            if previous is not None and previous not in covered:
                labels.add(previous.label)
    return labels


def expected_documents(
    calendar: Iterable[FiscalPeriod],
    searches: Iterable[ReportSearch],
    documents: Iterable[Document],
    reference: date,
) -> tuple[UUID, ...]:
    """Gedekte verwachte perioden in hetzelfde actualiteitsvenster, nieuwste eerst."""
    periods = periods_until(calendar, reference)
    covered = _current(
        coverage(searches, documents), periods, periods_until(calendar, reference, legacy=True)
    )
    expected = sorted(
        (
            p
            for p in periods
            if due_in_window(p, reference) and predecessor(p, periods) in covered and p in covered
        ),
        key=lambda p: (p.end, p.kind == "boekjaar"),
        reverse=True,
    )
    return tuple(dict.fromkeys(covered[p] for p in expected))
