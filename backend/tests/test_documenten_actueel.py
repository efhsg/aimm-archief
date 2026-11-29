"""Actualiteit: termijnen, dekking en afleiding zonder kalenderwijzigingen of netwerk."""

from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import pytest

from aimm.evidence.actualiteit import (
    actualiteit,
    coverage,
    due_in_window,
    periods_until,
    search_labels,
)
from aimm.evidence.api import report_periods
from aimm.evidence.contracts import (
    Document,
    FiscalPeriod,
    ReportCandidateResult,
    ReportPeriod,
    ReportSearch,
)

_NOW = datetime(2026, 11, 28, tzinfo=UTC)
_COMPANY, _SECURITY, _DOCUMENT = uuid4(), uuid4(), uuid4()
_CALENDAR = tuple(
    FiscalPeriod(
        _COMPANY,
        "boekjaar" if kind == "boekjaar" else "kwartaal",
        label,
        date.fromisoformat(start),
        date.fromisoformat(end),
        "Ahold",
        None,
        _NOW,
    )
    for kind, label, start, end in (
        ("boekjaar", "2025", "2024-12-30", "2025-12-28"),
        ("kwartaal", "2025-Q1", "2024-12-30", "2025-04-20"),
        ("kwartaal", "2025-Q2", "2025-04-21", "2025-07-13"),
        ("kwartaal", "2025-Q3", "2025-07-14", "2025-10-05"),
        ("kwartaal", "2025-Q4", "2025-10-06", "2025-12-28"),
    )
)


def test_ahold_afleiding_blijft_buiten_de_kalender() -> None:
    periods = periods_until(_CALENDAR, _NOW.date())
    q3 = next(p for p in periods if p.label == "2026-Q3")
    assert (q3.start, q3.end) == (date(2026, 7, 13), date(2026, 10, 4))
    assert next(p for p in periods if p.label == "2026").end == date(2026, 12, 27)
    assert len(_CALENDAR) == 5
    assert periods_until((), _NOW.date()) == ()
    assert len(periods_until(_CALENDAR, date(2025, 12, 28))) == 5


def _fiscal(*rows: tuple[str, str, str, str]) -> tuple[FiscalPeriod, ...]:
    return tuple(
        FiscalPeriod(
            _COMPANY,
            "boekjaar" if kind == "boekjaar" else "kwartaal",
            label,
            date.fromisoformat(start),
            date.fromisoformat(end),
            "x",
            None,
            _NOW,
        )
        for kind, label, start, end in rows
    )


def test_kalenderjaar_verschuift_per_kalendermaanden_na_schrikkeljaar() -> None:
    calendar = _fiscal(
        ("boekjaar", "2024", "2024-01-01", "2024-12-31"),
        ("kwartaal", "2024-Q1", "2024-01-01", "2024-03-31"),
    )
    periods = {p.label: p for p in periods_until(calendar, date(2028, 6, 1))}
    assert (periods["2025-Q1"].start, periods["2025-Q1"].end) == (
        date(2025, 1, 1),
        date(2025, 3, 31),
    )
    assert periods["2028-Q1"].end == date(2028, 3, 31)


def test_boekjaar_eind_februari_blijft_maandeinde_in_schrikkeljaar() -> None:
    calendar = _fiscal(("boekjaar", "2027", "2026-03-01", "2027-02-28"))
    periods = {p.label: p for p in periods_until(calendar, date(2028, 3, 1))}
    assert (periods["2028"].start, periods["2028"].end) == (date(2027, 3, 1), date(2028, 2, 29))


def test_boekjaar_van_53_weken_houdt_vaste_verschuiving() -> None:
    calendar = _fiscal(("boekjaar", "2022", "2022-01-03", "2023-01-08"))
    periods = {p.label: p for p in periods_until(calendar, date(2024, 1, 1))}
    assert (periods["2023"].start, periods["2023"].end) == (date(2023, 1, 9), date(2024, 1, 14))


def test_eerder_vastgelegde_periodegrens_blijft_dekken() -> None:
    calendar = _fiscal(
        ("boekjaar", "2024", "2024-01-01", "2024-12-31"),
        ("kwartaal", "2024-Q1", "2024-01-01", "2024-03-31"),
    )
    reference = date(2025, 7, 1)
    periods = periods_until(calendar, reference)
    previous = next(p for p in periods if p.label == "2024-Q1")
    legacy = periods_until(calendar, reference, legacy=True)
    stored = ReportPeriod("kwartaal", "2025-Q1", date(2025, 1, 1), date(2025, 4, 1))
    covered = {previous: _DOCUMENT, stored: _DOCUMENT}
    current = actualiteit(periods, covered, reference, legacy)
    assert current.status == "actueel" and current.period is not None
    assert current.period.end == date(2025, 3, 31)
    assert actualiteit(periods, {previous: _DOCUMENT}, reference, legacy).missing == ("2025-Q1",)
    assert search_labels(calendar, covered, reference) == set()
    # Een andere afwijking dan die van de oude afleiding dekt niet.
    other = ReportPeriod("kwartaal", "2025-Q1", date(2025, 1, 1), date(2025, 3, 30))
    covered = {previous: _DOCUMENT, other: _DOCUMENT}
    assert actualiteit(periods, covered, reference, legacy).missing == ("2025-Q1",)
    assert search_labels(calendar, covered, reference) == {"2025-Q1"}


@pytest.mark.parametrize(("kind", "days"), [("kwartaal", 60), ("boekjaar", 120)])
def test_publicatietermijn_inclusief_grens(kind: str, days: int) -> None:
    period = ReportPeriod(
        "kwartaal" if kind == "kwartaal" else "boekjaar",
        "2025",
        date(2025, 1, 1),
        date(2025, 12, 31),
    )
    assert due_in_window(period, period.end + timedelta(days=days))
    assert not due_in_window(period, period.end + timedelta(days=days - 1))
    assert not due_in_window(period, date(2026, 12, 31))


@pytest.mark.parametrize("outcome", ["toegevoegd", "al aanwezig"])
def test_alleen_geslaagde_kandidaat_met_actief_document_dekt_vastgelegde_periode(
    outcome: str,
) -> None:
    period = ReportPeriod("kwartaal", "2025-Q1", date(2024, 12, 30), date(2025, 4, 20))
    candidate = ReportCandidateResult(
        "https://example.org/q1",
        period.label,
        "toegevoegd" if outcome == "toegevoegd" else "al aanwezig",
        document_id=_DOCUMENT,
    )
    run = ReportSearch(
        uuid4(), _SECURITY, "gereed", _NOW, "codex", (period,), candidates=(candidate,)
    )
    document = Document(
        _DOCUMENT,
        _SECURITY,
        "q1.pdf",
        "application/pdf",
        100,
        "a" * 64,
        _NOW,
        "kwartaalbericht",
        None,
    )
    assert coverage((run,), (document,)) == {period: _DOCUMENT}
    assert coverage((run,), (replace(document, withdrawn_at=_NOW),)) == {}
    assert coverage((run,), ()) == {}
    assert (
        coverage(
            (replace(run, candidates=(replace(candidate, outcome="overgeslagen"),)),), (document,)
        )
        == {}
    )
    assert coverage((replace(run, periods=()),), (document,)) == {}


def test_statussen_en_ongedekte_voorganger() -> None:
    periods = periods_until(_CALENDAR, _NOW.date())
    q1 = next(p for p in periods if p.label == "2025-Q1")
    q2 = next(p for p in periods if p.label == "2025-Q2")
    q3 = next(p for p in periods if p.label == "2025-Q3")
    covered = {p: _DOCUMENT for p in (q1, q2, q3)}
    # Q3 heeft zijn termijn nog niet bereikt op 28 november (4 oktober + 60 dagen).
    assert actualiteit(periods, {}, _NOW.date()).status == "onbekend"
    stale = actualiteit(periods, covered, _NOW.date())
    assert (stale.status, stale.missing) == ("verouderd", ("2026-Q1", "2026-Q2"))
    later = date(2026, 12, 3)
    assert actualiteit(periods, covered, later).missing == ("2026-Q1", "2026-Q2", "2026-Q3")
    covered.update({p: _DOCUMENT for p in periods if p.label in ("2026-Q1", "2026-Q2", "2026-Q3")})
    current = actualiteit(periods, covered, later)
    assert current.status == "actueel"
    assert current.period is not None and current.period.label == "2026-Q3"
    assert current.document_id == _DOCUMENT
    without_previous = {p: doc for p, doc in covered.items() if p != q3 and p.label != "2026-Q3"}
    assert actualiteit(periods, without_previous, later).status == "actueel"
    # Alleen een gedekt jaarbericht maakt een leeg verwachtingsvenster niet actueel.
    year = next(p for p in periods if p.label == "2025")
    empty = actualiteit(periods, {year: _DOCUMENT}, _NOW.date())
    assert empty.status == "onbekend" and empty.reason


def test_zoekperioden_met_ongedekte_voorganger_en_bestaande_volgorde() -> None:
    p = date(2026, 12, 3)
    periods = periods_until(_CALENDAR, p)
    labels = search_labels(_CALENDAR, {}, p)
    assert labels == {"2025-Q1", "2025-Q2", "2025-Q3", "2026-Q1", "2026-Q2", "2026-Q3"}
    covered = {period: _DOCUMENT for period in periods if period.label in labels}
    assert search_labels(_CALENDAR, covered, p) == set()
    assert "2026-Q3" not in search_labels(_CALENDAR, {}, _NOW.date())
    ordered = report_periods(periods, labels, {"2026-Q3": _NOW})
    assert ordered[0].label == "2026-Q2" and ordered[-1].label == "2026-Q3"


def test_jaarverwachting_vraagt_dekking_van_hetzelfde_jaar_eerder() -> None:
    periods = periods_until(_CALENDAR, date(2027, 4, 26))
    previous = next(p for p in periods if p.label == "2025")
    year = next(p for p in periods if p.label == "2026")
    boundary = year.end + timedelta(days=120)
    assert actualiteit(periods, {previous: _DOCUMENT}, boundary).missing == ("2026",)
    assert (
        actualiteit(periods, {previous: _DOCUMENT}, boundary - timedelta(days=1)).status
        == "onbekend"
    )
    assert actualiteit(periods, {year: _DOCUMENT}, boundary).status == "onbekend"
    current = actualiteit(periods, {previous: _DOCUMENT, year: _DOCUMENT}, boundary)
    assert current.status == "actueel" and current.period == year
