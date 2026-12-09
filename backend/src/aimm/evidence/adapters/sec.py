"""De SEC als `ReportFinder`: 10-K en 10-Q uit de submissions-index van EDGAR.

Met de CIK uit de vraag leest de adapter `https://data.sec.gov/submissions/CIK<10 cijfers>.json`,
buiten een transactie en met de User-Agent van de webbron (`AIMM_CONTACT`). Per gevraagd boekjaar
en vierde kwartaal de 10-K uit `filings.recent` met `reportDate` binnen 7 dagen van het einde, per
ander kwartaal zo de 10-Q; geen `/A`. Zonder CIK, of met alleen 20-F en 6-K, geen kandidaten. Een
onleesbare index, ook een omleiding, is een uitkomst met reden; de documenten haalt AIMM daarna
zelf op via `WebSource`.
"""

import json
import re
import urllib.error
import urllib.request
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from http.client import HTTPException
from typing import Any

from aimm.evidence.adapters.eodhd import Attempts, error_kind, raise_if_cut_off
from aimm.evidence.adapters.web import TIMEOUT_SECONDS, _user_agent
from aimm.evidence.contracts import (
    DOCUMENT_MAX_BYTES,
    SEC_COMPANYFACTS_URL,
    ProviderRequest,
    ProviderResponse,
    ReportCandidate,
    ReportFinding,
    ReportKind,
    ReportPeriod,
    ReportSearchRequest,
)

_INDEX = "https://data.sec.gov/submissions/CIK{cik:0>10}.json"
_ARCHIVE = "https://www.sec.gov/Archives/edgar/data/{cik}/{accession}/{document}"
_DAYS = timedelta(days=7)
_FORMS: dict[str, ReportKind] = {"10-K": "jaarverslag", "10-Q": "kwartaalbericht"}


class SecReportFinder:
    """De bron `sec` van de bronnenketen; `fetch` is in tests vervangbaar."""

    source = "sec"

    def __init__(self, contact: str, fetch: Callable[[str], object] | None = None) -> None:
        self._user_agent = _user_agent(contact)
        self._fetch = fetch or self._get

    def find(self, request: ReportSearchRequest) -> ReportFinding:
        if not request.cik or not request.cik.isdigit():
            return ReportFinding(None, None)
        try:
            found = sec_candidates(self._fetch(_INDEX.format(cik=request.cik)), request)
        except (OSError, HTTPException) as error:
            reason = f"SEC-index niet gelezen ({error_kind(error)})"
            return ReportFinding(None, None, reason=reason)
        except ValueError as error:
            return ReportFinding(None, None, reason=f"SEC-index niet gelezen ({error})"[:200])
        return ReportFinding(None, None, found)

    def _get(self, url: str) -> object:
        return json.loads(Attempts()(lambda: _sec_json(url, self._user_agent)))


class SecCompanyFacts:
    """Eén Company Facts-request, met hooguit één herhaling, en dezelfde User-Agent als de
    webbron."""

    def __init__(self, contact: str) -> None:
        self._user_agent = _user_agent(contact)

    def fetch(self, request: ProviderRequest) -> ProviderResponse:
        now = datetime.now(UTC)
        if not re.fullmatch(r"[0-9]{10}", request.code):
            raise ValueError("SEC verwacht een CIK met tien cijfers")
        url = SEC_COMPANYFACTS_URL.format(cik=request.code)
        attempts = Attempts()
        try:
            body = attempts(lambda: _sec_json(url, self._user_agent))
        except urllib.error.HTTPError as error:
            error.close()
            return ProviderResponse(now, error.code, None, attempts.count, f"SEC HTTP {error.code}")
        except (OSError, HTTPException, ValueError) as error:
            return ProviderResponse(
                now, None, None, attempts.count, f"SEC niet bereikbaar ({error_kind(error)})"
            )
        return ProviderResponse(now, 200, body, attempts.count)


def _sec_json(url: str, user_agent: str) -> bytes:
    """De vaste SEC-host, zonder proxy of omleiding."""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
    request = urllib.request.Request(url, headers={"User-Agent": user_agent})  # noqa: S310 — vaste https-host
    with opener.open(request, timeout=TIMEOUT_SECONDS) as answer:
        body: bytes = answer.read(DOCUMENT_MAX_BYTES + 1)
        if len(body) <= DOCUMENT_MAX_BYTES:
            raise_if_cut_off(answer, body)
    if len(body) > DOCUMENT_MAX_BYTES:
        raise ValueError("SEC-antwoord is te groot")
    return body


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_: Any, **__: Any) -> None:
        return None


def sec_candidates(index: object, request: ReportSearchRequest) -> tuple[ReportCandidate, ...]:
    """Per gevraagde periode de 10-K of 10-Q uit `filings.recent`, zonder uitgesloten adres; een
    filing met een lege kolom telt niet. ValueError als de index geen `filings.recent` met die
    kolommen van gelijke lengte heeft (zoals een foutobject): dat is een onleesbare index, geen
    leeg antwoord."""
    filings = index.get("filings") if isinstance(index, dict) else None
    recent = filings.get("recent") if isinstance(filings, dict) else None
    columns = ("form", "reportDate", "accessionNumber", "primaryDocument")
    if not isinstance(recent, dict) or not all(isinstance(recent.get(c), list) for c in columns):
        raise ValueError("geen filings.recent")
    cik = str(int(request.cik or "0"))
    rows = list(zip(*(recent[c] for c in columns), strict=True))
    found: list[ReportCandidate] = []
    for period in request.periods:
        form = "10-K" if _yearly(period) else "10-Q"
        for kind, reported, accession, document in rows:
            if kind != form or not (accession and document) or not _near(reported, period.end):
                continue
            url = _ARCHIVE.format(
                cik=cik, accession=str(accession).replace("-", ""), document=document
            )
            if url not in request.excluded_urls:
                found.append(ReportCandidate(url, f"{form} {reported}", _FORMS[form], period.label))
            break
    return tuple(found)


def _yearly(period: ReportPeriod) -> bool:
    return period.kind == "boekjaar" or period.label.endswith("-Q4")


def _near(reported: object, end: date) -> bool:
    try:
        return abs(date.fromisoformat(str(reported)) - end) <= _DAYS
    except ValueError:
        return False
