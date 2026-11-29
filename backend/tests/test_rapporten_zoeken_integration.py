"""Rapporten zoeken (rapporten-zoeken) tegen PostgreSQL, met een testzoeker en een nepwebbron.

Risico's: een kandidaat die zonder controle wordt opgehaald (http, niet gevraagde periode,
bekende URL, na de grens), een mislukte zoekbeurt die toch documenten toevoegt, een tweede
zoekrun die een document dubbel toevoegt, en een ingehaalde zoekrun die nog iets vastlegt.
"""

from collections.abc import Iterator
from datetime import UTC, date, datetime
from pathlib import Path
from uuid import UUID

import pytest
from test_document_url_integration import FakeWeb
from test_waarneming_integration import _calendar, _security

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.evidence.contracts import (
    FigureProvider,
    FiscalPeriodInput,
    ReportCandidate,
    ReportFinding,
    ReportPeriod,
    ReportSearchRequest,
    WebPage,
    WebSourceUnavailableError,
)

pytestmark = pytest.mark.integration

_SITE = "https://example.org/"


class ScriptedFinder:
    """Geeft per beurt de volgende uitkomst; een uitzondering wordt opgeworpen."""

    provider: FigureProvider = "codex"

    def __init__(self) -> None:
        self.script: list[ReportFinding | Exception] = []
        self.requests: list[ReportSearchRequest] = []

    def find(self, request: ReportSearchRequest) -> ReportFinding:
        self.requests.append(request)
        found = self.script.pop(0)
        if isinstance(found, Exception):
            raise found
        return found


@pytest.fixture
def web() -> FakeWeb:
    return FakeWeb()


@pytest.fixture
def finder() -> ScriptedFinder:
    return ScriptedFinder()


@pytest.fixture
def runtime(
    test_database_url: str, tmp_path: Path, web: FakeWeb, finder: ScriptedFinder
) -> Iterator[Runtime]:
    (tmp_path / "docs").mkdir()
    settings = Settings(database_url=test_database_url, documents_dir=tmp_path / "docs")
    runtime = Runtime(settings, web=web, finder=finder)
    yield runtime
    runtime.dispose()


def _now() -> datetime:
    return datetime.now(UTC)


def _start(runtime: Runtime, security_id: UUID) -> UUID:
    started = use_cases.start_report_search(
        runtime.securities, runtime.evidence, security_id, "codex", _now()
    )
    assert started.status == "bezig"
    assert started.periods
    return started.id


def _run(runtime: Runtime, security_id: UUID, run_id: UUID) -> use_cases.ReportSearchDone:
    return use_cases.run_report_search(
        runtime.securities,
        runtime.evidence,
        runtime.document_storage,
        runtime.document_file_lock,
        runtime.web_source,
        runtime.report_finder,
        security_id,
        run_id,
        _now,
    )


def _add_url(runtime: Runtime, security_id: UUID, url: str) -> None:
    use_cases.add_document_from_url(
        runtime.securities,
        runtime.evidence,
        runtime.document_storage,
        runtime.document_file_lock,
        runtime.web_source,
        security_id,
        url,
        "kwartaalbericht",
        None,
        _now(),
    )


def _documents(runtime: Runtime, security_id: UUID) -> list[UUID]:
    return [
        d.id for d in use_cases.list_documents(runtime.securities, runtime.evidence, security_id)
    ]


def _candidate(name: str, period: str, url: str | None = None) -> ReportCandidate:
    return ReportCandidate(url or _SITE + name, name, "kwartaalbericht", period)


def test_ma1_ma5_kandidaten_worden_gecontroleerd_begrensd_en_niet_dubbel_toegevoegd(
    runtime: Runtime, web: FakeWeb, finder: ScriptedFinder
) -> None:
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    web.serve(_SITE + "bestaand", b"Bestaand rapport.\n", "text/plain")
    web.serve(_SITE + "kopie", b"Bestaand rapport.\n", "text/plain")
    web.serve(_SITE + "nieuw", b"Nieuw rapport.\n", "text/plain")
    web.answers[_SITE + "fout"] = WebSourceUnavailableError("HTTP 404")
    for index in range(8):
        web.serve(_SITE + f"extra{index}", f"Extra {index}.\n".encode(), "text/plain")
    _add_url(runtime, security_id, _SITE + "bestaand")
    before = _documents(runtime, security_id)
    run_id = _start(runtime, security_id)
    asked = finder_periods(runtime, security_id)[0].label
    finder.script.append(
        ReportFinding(
            "0.169.0",
            "testmodel",
            (
                _candidate("http", asked, "http://example.org/http"),
                _candidate("oud", "1999"),
                _candidate("bestaand", asked),
                _candidate("nieuw", asked),
                _candidate("kopie", asked),
                _candidate("fout", asked),
                *(_candidate(f"extra{index}", asked) for index in range(8)),
            ),
        )
    )
    web.calls.clear()

    done = _run(runtime, security_id, run_id)

    assert done.search is not None
    assert done.search.status == "gereed"
    outcomes = [(c.url.removeprefix(_SITE), c.outcome) for c in done.search.candidates]
    assert outcomes == [
        ("http://example.org/http", "overgeslagen"),
        ("oud", "overgeslagen"),
        ("bestaand", "al aanwezig"),
        ("nieuw", "toegevoegd"),
        ("kopie", "al aanwezig"),
        ("fout", "overgeslagen"),
        *((f"extra{index}", "toegevoegd") for index in range(6)),
        ("extra6", "grens bereikt"),
        ("extra7", "grens bereikt"),
    ]
    assert done.search.candidates[2].document_id == before[0]
    assert all(c.reason for c in done.search.candidates if c.outcome == "overgeslagen")
    # Geen webrequest voor een overgeslagen kandidaat of na de grens.
    assert [url.removeprefix(_SITE) for url in web.calls] == [
        "nieuw",
        "kopie",
        "fout",
        *(f"extra{index}" for index in range(6)),
    ]
    added = _documents(runtime, security_id)
    assert len(added) == len(before) + 7
    assert {d.id for d in done.added} == set(added) - set(before)

    # Een tweede zoekrun voegt niets toe wat er al staat: bekende URL of dezelfde inhoud.
    web.serve(_SITE + "nieuw-kopie", b"Nieuw rapport.\n", "text/plain")
    second = _start(runtime, security_id)
    finder.script.append(
        ReportFinding(
            "0.169.0",
            "testmodel",
            (_candidate("nieuw", asked), _candidate("nieuw-kopie", asked)),
        )
    )
    again = _run(runtime, security_id, second)
    assert again.search is not None
    assert [c.outcome for c in again.search.candidates] == ["al aanwezig", "al aanwezig"]
    assert again.added == ()
    assert _documents(runtime, security_id) == added


def finder_periods(runtime: Runtime, security_id: UUID) -> tuple[ReportPeriod, ...]:
    """De perioden van de laatst gestarte zoekrun."""
    found = use_cases.report_search(runtime.securities, runtime.evidence, security_id)
    assert found is not None
    return found.periods


@pytest.mark.parametrize(
    "outcome",
    [
        ReportFinding("0.169.0", "testmodel", reason="ongeldige JSON van het model"),
        ReportFinding("0.169.0", "testmodel", reason="time-out na 900 seconden"),
        RuntimeError("CLI weg"),
    ],
)
def test_ma2_een_mislukte_zoekbeurt_voegt_geen_document_toe(
    runtime: Runtime, web: FakeWeb, finder: ScriptedFinder, outcome: ReportFinding | Exception
) -> None:
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    run_id = _start(runtime, security_id)
    finder.script.append(outcome)

    done = _run(runtime, security_id, run_id)

    assert done.search is not None
    assert (done.search.status, done.search.candidates) == ("mislukt", ())
    assert done.search.reason
    assert web.calls == []
    assert _documents(runtime, security_id) == []


def test_ma5_een_ingehaalde_zoekrun_legt_niets_vast(
    runtime: Runtime, web: FakeWeb, finder: ScriptedFinder
) -> None:
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    web.serve(_SITE + "nieuw", b"Nieuw rapport.\n", "text/plain")
    stale = _start(runtime, security_id)
    period = finder_periods(runtime, security_id)[0].label
    current = _start(runtime, security_id)
    finder.script.append(ReportFinding("0.169.0", "m", (_candidate("nieuw", period),)))

    done = _run(runtime, security_id, stale)

    assert done.search is None
    assert web.calls == []
    assert _documents(runtime, security_id) == []
    latest = use_cases.report_search(runtime.securities, runtime.evidence, security_id)
    assert latest is not None
    assert (latest.id, latest.status, latest.candidates) == (current, "bezig", ())


@pytest.mark.parametrize("content", [b"Nieuw rapport.\n", b"Bestaand rapport.\n"])
def test_ma5_een_zoekrun_die_tijdens_het_ophalen_wordt_ingehaald_legt_niets_vast(
    runtime: Runtime,
    web: FakeWeb,
    finder: ScriptedFinder,
    monkeypatch: pytest.MonkeyPatch,
    content: bytes,
) -> None:
    """R1-F1: de runcontrole valt in de transactie van de documentwrite, niet ervoor."""
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    web.serve(_SITE + "bestaand", b"Bestaand rapport.\n", "text/plain")
    _add_url(runtime, security_id, _SITE + "bestaand")
    before = use_cases.list_documents(runtime.securities, runtime.evidence, security_id)
    web.serve(_SITE + "nieuw", content, "text/plain")
    stale = _start(runtime, security_id)
    period = finder_periods(runtime, security_id)[0].label
    finder.script.append(ReportFinding("0.169.0", "m", (_candidate("nieuw", period),)))
    started: list[UUID] = []
    fetch = web.fetch

    def overtaking_fetch(url: str) -> WebPage:
        started.append(_start(runtime, security_id))
        return fetch(url)

    monkeypatch.setattr(web, "fetch", overtaking_fetch)

    done = _run(runtime, security_id, stale)

    assert done.search is None
    assert done.added == ()
    assert use_cases.list_documents(runtime.securities, runtime.evidence, security_id) == before
    latest = use_cases.report_search(runtime.securities, runtime.evidence, security_id)
    assert latest is not None
    assert (latest.id, latest.status, latest.candidates) == (started[0], "bezig", ())


def test_r4_f1_een_onmogelijke_url_wordt_overgeslagen_zonder_webrequest(
    runtime: Runtime, web: FakeWeb, finder: ScriptedFinder
) -> None:
    security_id = _security(runtime)
    _calendar(runtime, security_id)
    web.serve(_SITE + "nieuw", b"Nieuw rapport.\n", "text/plain")
    run_id = _start(runtime, security_id)
    period = finder_periods(runtime, security_id)[0].label
    finder.script.append(
        ReportFinding(
            "0.169.0",
            "m",
            (
                _candidate("ongeldig", period, "https://[invalid/q1.pdf"),
                _candidate("nieuw", period),
            ),
        )
    )

    done = _run(runtime, security_id, run_id)

    assert done.search is not None
    assert done.search.status == "gereed"
    assert [(c.outcome, c.reason) for c in done.search.candidates] == [
        ("overgeslagen", "ongeldige URL"),
        ("toegevoegd", None),
    ]
    assert web.calls == [_SITE + "nieuw"]


def test_documentactualiteit_van_voorgangers_tot_nieuwste_kwartaal(
    runtime: Runtime, web: FakeWeb, finder: ScriptedFinder
) -> None:
    security_id = _security(runtime)
    with runtime.securities() as securities:
        company_id = securities.get_security(security_id).company_id
    with runtime.evidence() as evidence:
        evidence.record_fiscal_period(
            company_id,
            FiscalPeriodInput("boekjaar", "2025", date(2024, 12, 30), date(2025, 12, 28), "Ahold"),
        )
        for proposal in evidence.fiscal_calendar(company_id):
            assert proposal.label == "2025"
    # Dezelfde bevestigde kwartaalgrenzen als in de Ahold-keten.
    for label, start, end in (
        ("2025-Q1", "2024-12-30", "2025-03-30"),
        ("2025-Q2", "2025-03-31", "2025-06-29"),
        ("2025-Q3", "2025-06-30", "2025-09-28"),
        ("2025-Q4", "2025-09-29", "2025-12-28"),
    ):
        with runtime.evidence() as evidence:
            evidence.record_fiscal_period(
                company_id,
                FiscalPeriodInput(
                    "kwartaal", label, date.fromisoformat(start), date.fromisoformat(end), "Ahold"
                ),
            )
    run_id = _start(runtime, security_id)
    for year in (2025, 2026):
        candidates = tuple(_candidate(f"{year}-Q{q}", f"{year}-Q{q}") for q in (1, 2, 3))
        for c in candidates:
            web.serve(c.url, f"Ahold {c.period}.\n".encode(), "text/plain")
        finder.script.append(ReportFinding(None, None, candidates))
        done = _run(runtime, security_id, run_id)
        assert done.search is not None and done.search.status == "gereed"
        assert all(c.outcome == "toegevoegd" and c.document_id for c in done.search.candidates)
        with runtime.evidence() as evidence:
            status = evidence.document_actualiteit(security_id, date(2026, 11, 28))
        if year == 2025:
            assert status.status == "verouderd"
            assert status.missing == ("2026-Q1", "2026-Q2", "2026-Q3")
            with runtime.evidence() as evidence:
                before_due = evidence.document_actualiteit(security_id, date(2026, 11, 25))
                on_due = evidence.document_actualiteit(security_id, date(2026, 11, 26))
            assert before_due.missing == ("2026-Q1", "2026-Q2")
            assert on_due.missing == status.missing
            started = use_cases.start_report_search(
                runtime.securities,
                runtime.evidence,
                security_id,
                "codex",
                _now(),
                date(2026, 11, 28),
            )
            assert {"2026-Q1", "2026-Q2", "2026-Q3"} <= {p.label for p in started.periods}
            run_id = started.id
        else:
            assert status.status == "actueel" and status.period is not None
            assert status.period.label == "2026-Q3"
            assert status.document_id in _documents(runtime, security_id)
