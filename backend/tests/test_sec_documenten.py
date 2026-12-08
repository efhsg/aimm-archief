"""SEC-documenten en afwezige posten (bugfix): bronnenketen en bron `sec`.

Pure tests, zonder database of netwerk. Risico's: een periode die de eerste bron niet levert,
blijft open; een verkeerde of gewijzigde SEC-filing telt.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace
from datetime import UTC, date, datetime
from types import SimpleNamespace
from typing import Any, cast
from uuid import uuid4

import pytest

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import ConfigurationError, Settings, load_report_sources
from aimm.evidence.adapters.sec import SecReportFinder, sec_candidates
from aimm.evidence.contracts import (
    ReportCandidate,
    ReportCandidateResult,
    ReportFinding,
    ReportPeriod,
    ReportSearch,
    ReportSearchRequest,
    WebPage,
    WebSourceUnavailableError,
)

_NOW = datetime(2026, 12, 8, tzinfo=UTC)
_FY2025 = ReportPeriod("boekjaar", "2025", date(2025, 1, 1), date(2025, 12, 31))
_Q4 = ReportPeriod("kwartaal", "2025-Q4", date(2025, 10, 1), date(2025, 12, 31))
_Q3 = ReportPeriod("kwartaal", "2026-Q3", date(2026, 7, 1), date(2026, 9, 30))
_10K = "https://www.sec.gov/Archives/edgar/data/798354/000079835426000009/fi-20251231.htm"


# --- Bronnenketen -----------------------------------------------------------------------------


def test_de_bronnen_volgen_aimm_report_sources_en_een_dubbele_naam_is_ongeldig() -> None:
    assert load_report_sources({}) == ("sec", "model")
    settings = Settings(database_url="postgresql+psycopg://aimm:x@127.0.0.1:1/aimm")
    only_model = Runtime(
        settings, report_sources=load_report_sources({"AIMM_REPORT_SOURCES": "model"})
    )
    assert [f.source for f in only_model.report_finders] == ["codex"]

    for raw in ("sec,sec", "", "sec,europa"):
        with pytest.raises(ConfigurationError, match="AIMM_REPORT_SOURCES"):
            load_report_sources({"AIMM_REPORT_SOURCES": raw})


class _Finder:
    def __init__(
        self, source: str, *candidates: ReportCandidate, reason: str | None = None
    ) -> None:
        self.source = source
        self.candidates = candidates
        self.reason = reason
        self.requests: list[ReportSearchRequest] = []

    def find(self, request: ReportSearchRequest) -> ReportFinding:
        self.requests.append(request)
        return ReportFinding(None, None, self.candidates, self.reason)


class _Evidence:
    """De zoekrun in het geheugen, met de operaties die `run_report_search` gebruikt;
    `known` zijn de URL's van de documenten van het aandeel, `withdrawn` hun ingetrokken
    documenten."""

    def __init__(
        self,
        search: ReportSearch,
        known: dict[str, Any],
        withdrawn: set[Any],
        cik: str | None,
        excluded: tuple[str, ...],
    ) -> None:
        self.search = search
        self.known = known
        self.withdrawn = withdrawn
        self.cik = cik
        self.excluded = excluded

    def running_report_search(
        self, *_: Any
    ) -> tuple[ReportSearch, dict[str, Any], tuple[str, ...]]:
        return self.search, self.known, self.excluded

    def sec_cik(self, _: Any) -> str | None:
        return self.cik

    def documents(self, _: Any) -> list[Any]:
        return [
            SimpleNamespace(id=i, withdrawn_at=_NOW if i in self.withdrawn else None)
            for i in self.known.values()
        ]

    def record_report_candidates(self, _s: Any, _r: Any, waiting: Any) -> ReportSearch:
        self.search = replace(self.search, candidates=self.search.candidates + waiting)
        return self.search

    def record_report_candidate(
        self, _s: Any, _r: Any, result: ReportCandidateResult
    ) -> ReportSearch:
        items = list(self.search.candidates)
        items[next(i for i, c in enumerate(items) if c.outcome == "wacht")] = result
        self.search = replace(self.search, candidates=tuple(items))
        return self.search

    def finish_report_search(self, *_: Any, failed: bool | None = None) -> ReportSearch:
        self.search = replace(self.search, status="mislukt" if failed else "gereed")
        return self.search


class _Refusing:
    def __init__(self) -> None:
        self.urls: list[str] = []

    def fetch(self, url: str) -> WebPage:
        self.urls.append(url)
        raise WebSourceUnavailableError("HTTP 403")


def _chain(  # noqa: PLR0913 — de toestand van de proef
    monkeypatch: pytest.MonkeyPatch,
    finders: tuple[_Finder, ...],
    known: dict[str, Any] | None = None,
    withdrawn: set[Any] | None = None,
    *,
    cik: str | None = "798354",
    excluded: tuple[str, ...] = (),
) -> tuple[_Evidence, _Refusing]:
    security_id = uuid4()
    search = ReportSearch(uuid4(), security_id, "bezig", _NOW, "codex", (_FY2025, _Q3))
    evidence = _Evidence(search, known or {}, withdrawn or set(), cik, excluded)
    web = _Refusing()
    company = SimpleNamespace(company_name="Fiserv, Inc.", isin="US3377381088")

    @contextmanager
    def open_securities() -> Iterator[Any]:
        yield SimpleNamespace(get_security=lambda _: company)

    @contextmanager
    def open_evidence() -> Iterator[Any]:
        yield evidence

    monkeypatch.setattr(use_cases, "_source_listings", lambda *_, **__: None)
    use_cases.run_report_search(
        open_securities,
        open_evidence,
        cast(Any, None),
        cast(Any, None),
        web,
        finders,
        security_id,
        search.id,
        lambda: _NOW,
    )
    return evidence, web


def test_een_periode_die_sec_niet_of_met_http_403_levert_gaat_naar_het_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sec = _Finder("sec", ReportCandidate(_10K, "10-K", "jaarverslag", "2025"))
    # Het model noemt het overgeslagen adres opnieuw: AIMM haalt het niet nog eens op.
    model = _Finder("codex", ReportCandidate(_10K, "10-K", "jaarverslag", "2025"))

    evidence, web = _chain(monkeypatch, (sec, model))

    assert sec.requests[0].cik == "798354"
    assert [p.label for p in model.requests[0].periods] == ["2025", "2026-Q3"]
    assert model.requests[0].excluded_urls == (_10K,)
    assert web.urls == [_10K]
    assert [(c.source, c.outcome, c.reason) for c in evidence.search.candidates] == [
        ("sec", "overgeslagen", "HTTP 403"),
        ("codex", "overgeslagen", "adres is eerder overgeslagen"),
    ]


def test_een_ingetrokken_document_dekt_zijn_periode_niet(monkeypatch: pytest.MonkeyPatch) -> None:
    document = uuid4()
    sec = _Finder("sec", ReportCandidate(_10K, "10-K", "jaarverslag", "2025"))
    model = _Finder("codex")

    evidence, _ = _chain(monkeypatch, (sec, model), {_10K: document}, {document})

    assert evidence.search.candidates[0].outcome == "al aanwezig"
    assert [p.label for p in model.requests[0].periods] == ["2025", "2026-Q3"]


def test_alleen_als_elke_gevraagde_bron_faalt_is_de_zoekrun_mislukt(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    failing = _Finder("codex", reason="CLI-fout")
    sec = _Finder("sec")

    # Zonder CIK wordt `sec` niet gevraagd: alleen het model faalde.
    failed, _ = _chain(monkeypatch, (sec, failing), cik=None)
    # `sec` faalt, het model antwoordt geldig zonder kandidaten.
    found, _ = _chain(monkeypatch, (_Finder("sec", reason="HTTP 403"), _Finder("codex")))

    assert sec.requests == []
    assert failed.search.status == "mislukt"
    assert found.search.status == "gereed"


def test_een_adres_uit_een_vorige_zoekrun_mag_het_model_opnieuw_ophalen(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    model = _Finder("codex", ReportCandidate(_10K, "10-K", "jaarverslag", "2025"))

    evidence, web = _chain(monkeypatch, (model,), cik=None, excluded=(_10K,))

    assert model.requests[0].excluded_urls == (_10K,)
    assert web.urls == [_10K]
    assert evidence.search.candidates[0].reason == "HTTP 403"


# --- Bron sec ---------------------------------------------------------------------------------


def _index(*filings: tuple[str, str, str, str]) -> dict[str, Any]:
    columns = ("form", "reportDate", "accessionNumber", "primaryDocument")
    return {"filings": {"recent": {c: [f[i] for f in filings] for i, c in enumerate(columns)}}}


_FISERV = _index(
    ("10-Q", "2026-09-30", "0000798354-26-000123", "fi-20260930.htm"),
    ("10-K/A", "2025-12-31", "0000798354-26-000050", "fi-20251231a.htm"),
    ("8-K", "2026-02-10", "0000798354-26-000010", "fi-8k.htm"),
    ("10-K", "2025-12-31", "0000798354-26-000009", "fi-20251231.htm"),
)


def test_sec_geeft_de_10k_voor_boekjaar_en_q4_en_de_10q_voor_een_ander_kwartaal() -> None:
    request = ReportSearchRequest("Fiserv, Inc.", None, (_FY2025, _Q4, _Q3), cik="0000798354")

    found = sec_candidates(_FISERV, request)

    assert [(c.period, c.source_type, c.url) for c in found] == [
        ("2025", "jaarverslag", _10K),
        ("2025-Q4", "jaarverslag", _10K),
        (
            "2026-Q3",
            "kwartaalbericht",
            "https://www.sec.gov/Archives/edgar/data/798354/000079835426000123/fi-20260930.htm",
        ),
    ]


def test_sec_geeft_niets_bij_20f_en_6k_of_alleen_een_10k_a_en_zonder_cik() -> None:
    request = ReportSearchRequest("x", None, (_FY2025, _Q3), cik="937966")
    foreign = _index(
        ("20-F", "2025-12-31", "0000937966-26-000001", "asml-20251231.htm"),
        ("6-K", "2026-09-30", "0000937966-26-000002", "asml-q3.htm"),
    )
    amended = _index(("10-K/A", "2025-12-31", "0000798354-26-000050", "fi-a.htm"))

    assert sec_candidates(foreign, request) == ()
    assert sec_candidates(amended, request) == ()
    assert SecReportFinder("", fetch=_fail).find(replace(request, cik=None)) == ReportFinding(
        None, None
    )
    # Een foutobject zonder `filings.recent` is een onleesbare index, geen leeg antwoord.
    failed = SecReportFinder("", fetch=lambda _: {"message": "Too Many Requests"}).find(request)
    assert failed.reason == "SEC-index niet gelezen (geen filings.recent)"
    # Kolommen van ongelijke lengte zijn een bronfout; een filing met een lege kolom telt niet.
    ragged = _index(("10-K", "2025-12-31", "0000798354-26-000009", "fi-20251231.htm"))
    ragged["filings"]["recent"]["form"].append("10-Q")
    with pytest.raises(ValueError, match="zip"):
        sec_candidates(ragged, request)
    empty = _index(("10-K", "2025-12-31", "0000798354-26-000009", ""))
    assert sec_candidates(empty, request) == ()


def _fail(url: str) -> object:
    raise AssertionError(url)
