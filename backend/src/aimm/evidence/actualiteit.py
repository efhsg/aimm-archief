"""Periodedekking en actualiteit, uitsluitend uit lokaal vastgelegde zoekuitkomsten en de
boekjaren uit ESEF en EODHD; kwartalen worden hier ter plekke berekend en nooit opgeslagen."""

import calendar as months
from collections.abc import Iterable, Iterator, Mapping
from datetime import date, timedelta
from uuid import UUID

from aimm.evidence.contracts import (
    Document,
    DocumentActualiteit,
    FiscalPeriod,
    OpenPeriod,
    ReportCandidateResult,
    ReportPeriod,
    ReportSearch,
)


def _covering(
    searches: Iterable[ReportSearch], documents: Iterable[Document]
) -> Iterator[tuple[ReportPeriod, UUID]]:
    """Elke gevraagde periode met het actieve document dat een zoekrun ervoor vond, in de
    volgorde van zoekruns en kandidaten."""
    active = {d.id for d in documents if d.withdrawn_at is None}
    for search in searches:
        periods = {p.label: p for p in search.periods}
        for candidate in search.candidates:
            if (
                candidate.document_id is not None
                and candidate.outcome in ("toegevoegd", "al aanwezig")
                and candidate.document_id in active
                and candidate.period in periods
            ):
                yield periods[candidate.period], candidate.document_id


def coverage(
    searches: Iterable[ReportSearch], documents: Iterable[Document]
) -> dict[ReportPeriod, UUID]:
    return dict(_covering(searches, documents))


def document_periods(
    searches: Iterable[ReportSearch], documents: Iterable[Document]
) -> dict[UUID, tuple[ReportPeriod, ...]]:
    """Per actief document elke periode waarvoor een zoekrun het vond (dezelfde perioden als
    `coverage()`, met hun grenzen), oudste periode-eind eerst."""
    found: dict[UUID, set[ReportPeriod]] = {}
    for period, document_id in _covering(searches, documents):
        found.setdefault(document_id, set()).add(period)
    return {
        document_id: tuple(sorted(periods, key=lambda p: (p.end, p.start, p.label)))
        for document_id, periods in found.items()
    }


def open_periods(
    searches: Iterable[ReportSearch], documents: Iterable[Document]
) -> tuple[OpenPeriod, ...]:
    """Elke ooit gevraagde periode die `coverage()` niet dekt, met de laatste kandidaat voor
    haar label over alle zoekruns; nieuwste periode-eind eerst."""
    searches = tuple(searches)
    covered = coverage(searches, documents)
    requested: dict[ReportPeriod, None] = {}
    latest: dict[str, ReportCandidateResult] = {}
    for search in searches:
        requested.update(dict.fromkeys(search.periods))
        latest.update({c.period: c for c in search.candidates})
    return tuple(
        OpenPeriod(period, latest.get(period.label))
        for period in sorted(requested, key=lambda p: (p.end, p.start, p.label), reverse=True)
        if period not in covered
    )


def with_open_periods(
    available: Iterable[FiscalPeriod | ReportPeriod],
    searches: Iterable[ReportSearch],
    documents: Iterable[Document],
) -> tuple[tuple[FiscalPeriod | ReportPeriod, ...], set[str]]:
    """De perioden voor Rapporten zoeken aangevuld met de open perioden (`open_periods`) die er
    nog niet in staan, en de labels van die open perioden: een gat op Documenten blijft zoekbaar."""
    available = tuple(available)
    gaps = [item.period for item in open_periods(searches, documents)]
    known = {p.label for p in available}
    extra = tuple(dict.fromkeys(p for p in gaps if p.label not in known))
    return (*available, *extra), {p.label for p in gaps}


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


def year_to_date(
    periods: Iterable[ReportPeriod], end: date
) -> tuple[ReportPeriod, ReportPeriod] | None:
    """Het lopende boekjaar tot en met het kwartaal dat op `end` eindigt (YTD) en dezelfde YTD
    een jaar eerder, beide zoals een kwartaalbericht ze naast elkaar toont; None zonder dat
    kwartaal of zijn voorganger. Alleen ter plekke berekend, label `<kwartaal>-YTD`."""
    periods = tuple(periods)
    years = {p.label: p for p in periods if p.kind == "boekjaar"}
    quarter = next((p for p in periods if p.kind == "kwartaal" and p.end == end), None)
    previous = None if quarter is None else predecessor(quarter, periods)
    if quarter is None or previous is None:
        return None
    current, prior = (years.get(q.label.rsplit("-Q", 1)[0]) for q in (quarter, previous))
    if current is None or prior is None:
        return None
    return (
        ReportPeriod("kwartaal", f"{quarter.label}-YTD", current.start, quarter.end),
        ReportPeriod("kwartaal", f"{previous.label}-YTD", prior.start, previous.end),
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


def predecessor(period: ReportPeriod, periods: Iterable[ReportPeriod]) -> ReportPeriod | None:
    label = str(int(period.label[:4]) - 1) + period.label[4:]
    return next((p for p in periods if p.kind == period.kind and p.label == label), None)


def due_in_window(period: ReportPeriod, reference: date, *, published: bool = False) -> bool:
    # Twaalf kalendermaanden, met 28 februari als grens voor een schrikkelpeildatum. Een
    # bewezen publicatie (`published`) maakt de periode meteen verwacht.
    start = reference.replace(
        year=reference.year - 1,
        day=28 if reference.month == 2 and reference.day == 29 else reference.day,
    )
    delay = 0 if published else 60 if period.kind == "kwartaal" else 120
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


# Een publicatiesignaal hoort bij het kwartaal dat hooguit zoveel dagen ervan eindigt: EODHD zet
# een 52/53-weeks kwartaal op het maandeinde (zoals `Q4_MARGE` bij de opening).
PUBLISHED_DAYS = timedelta(days=31)


def search_labels(
    calendar: Iterable[FiscalPeriod],
    covered: Mapping[ReportPeriod, UUID],
    reference: date,
    published: Iterable[date] = (),
) -> set[str]:
    """De te zoeken labels op de peildatum: elke periode in het venster na haar zoektermijn
    (`due_in_window`) zonder actief document; een kwartaal waarvan publicatie vaststaat al
    eerder: `published` zijn de kwartaaldatums met zo'n signaal uit de
    imports (EODHD-`filing_date` uiterlijk op de peildatum) of het dossier, elk binnen
    `PUBLISHED_DAYS` van het kwartaaleinde."""
    calendar = tuple(calendar)
    published = tuple(published)
    periods = periods_until(calendar, reference)
    existing = {p.label for p in calendar}
    covered = _current(covered, periods, periods_until(calendar, reference, legacy=True))
    labels = set()
    for period in periods:
        if period.label in existing:
            continue
        signalled = period.kind == "kwartaal" and any(
            abs(period.end - day) <= PUBLISHED_DAYS for day in published
        )
        if due_in_window(period, reference, published=signalled) and period not in covered:
            labels.add(period.label)
            previous = predecessor(period, periods)
            if previous is not None and previous not in covered:
                labels.add(previous.label)
    return labels
