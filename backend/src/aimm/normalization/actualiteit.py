"""Periodedekking en actualiteit, uitsluitend uit lokaal vastgelegde zoekuitkomsten en de
boekjaren uit ESEF en EODHD; kwartalen worden hier ter plekke berekend en nooit opgeslagen."""

from collections.abc import Iterable, Iterator, Mapping
from datetime import date
from uuid import UUID

from aimm.evidence.contracts import (
    Document,
    DocumentActualiteit,
    OpenPeriod,
    ReportCandidateResult,
    ReportPeriod,
    ReportSearch,
)
from aimm.periods import due_in_window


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


def predecessor(period: ReportPeriod, periods: Iterable[ReportPeriod]) -> ReportPeriod | None:
    label = str(int(period.label[:4]) - 1) + period.label[4:]
    return next((p for p in periods if p.kind == period.kind and p.label == label), None)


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
