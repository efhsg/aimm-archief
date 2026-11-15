"""Rapportage-identiteit zonder PostgreSQL: de ESEF-adapter met een nep-GLEIF en nepregister.

Risico's: een verkeerde voorselectie, een request zonder bruikbare invoer, een onbereikbare
dienst die als "geen rapportages" telt, rapportages buiten het bereik, en zoeken of
bevestigen zonder toegang. De database is onbereikbaar: een route die de toegangscontrole
passeert, zou 503 geven en kan niets schrijven.
"""

import json
import time
from datetime import UTC, date, datetime
from typing import Any
from urllib.error import URLError
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from aimm.application.auth import issue_session_token
from aimm.application.bootstrap import Runtime
from aimm.application.cli import search_identity
from aimm.application.config import AuthSettings, Settings
from aimm.application.http import SESSION_COOKIE, build_app
from aimm.evidence.adapters.esef import EsefSource
from aimm.evidence.api import find_reporting_identity, find_reports
from aimm.evidence.contracts import (
    InvalidSearchQueryError,
    ReportingIdentifier,
    ReportingSourceUnavailableError,
    ReportReference,
)

AHOLD_LEI = "724500C9GNBV20UYRX36"
AHOLD_ISIN = "NL0011794037"
_KEY = "e" * 64
_ORIGIN = "http://aimm-test.localhost:8504"
_UNREACHABLE = Settings(database_url="postgresql+psycopg://aimm:x@127.0.0.1:1/aimm")


def gleif_record(lei: str, name: str, registration: str = "ISSUED") -> dict[str, Any]:
    """Een LEI-record in de vorm van GLEIF, met alleen de gebruikte velden."""
    return {
        "type": "lei-records",
        "id": lei,
        "attributes": {
            "lei": lei,
            "entity": {
                "legalName": {"name": name, "language": "nl"},
                "legalAddress": {"country": "NL"},
                "status": "ACTIVE",
            },
            "registration": {"status": registration},
        },
    }


# Acht synthetische kandidaten, zoals GLEIF bij "Ahold Delhaize": alleen de beursgenoteerde
# onderneming is aan de ISIN gekoppeld en staat in het register.
EIGHT = [gleif_record(f"724500TEST{n:010d}", f"Ahold Delhaize Dochter {n} B.V.") for n in range(7)]
EIGHT.insert(3, gleif_record(AHOLD_LEI, "Koninklijke Ahold Delhaize N.V."))


def filing(source_id: str, period_end: str, added: str = "2025-03-01 10:00:00") -> dict[str, Any]:
    """Een filing in de vorm van filings.xbrl.org."""
    return {
        "type": "filing",
        "id": source_id,
        "attributes": {
            "period_end": period_end,
            "date_added": added,
            "package_url": f"/{AHOLD_LEI}/{period_end}/ESEF/NL/0/ad-{period_end}.zip",
        },
    }


class FakeServices:
    """Nep-GLEIF en nepregister: vaste antwoorden per soort request, elke request geteld."""

    def __init__(
        self,
        candidates: list[dict[str, Any]] = EIGHT,
        linked: tuple[str, ...] = (AHOLD_LEI,),
        registered: tuple[str, ...] = (AHOLD_LEI,),
        filings: list[dict[str, Any]] | None = None,
    ) -> None:
        self.candidates, self.linked, self.registered = candidates, linked, registered
        self.filings = filings or []
        self.error: Exception | None = None
        self.status = 200
        self.urls: list[str] = []

    def __call__(self, url: str) -> tuple[int, bytes]:
        self.urls.append(url)
        if self.error is not None:
            raise self.error
        parts = urlsplit(url)
        query = {key: values[0] for key, values in parse_qs(parts.query).items()}
        data: list[dict[str, Any]]
        if parts.path.endswith("/lei-records") and "filter[fulltext]" in query:
            data = self.candidates
        elif parts.path.endswith("/lei-records"):
            data = [gleif_record(lei, "gekoppeld") for lei in self.linked]
        elif parts.path.endswith("/api/entities"):
            asked = json.loads(query["filter"])[0]["val"]
            data = [
                {"type": "entity", "attributes": {"identifier": lei}}
                for lei in self.registered
                if lei in asked
            ]
        else:
            # Het nepregister negeert het periodefilter: de grenzen moeten toch kloppen.
            data = self.filings
        return self.status, json.dumps({"data": data, "links": {}}).encode()


def _source(fake: FakeServices) -> EsefSource:
    return EsefSource(fake, "http://gleif.test/api/v1", "http://filings.test")


def test_the_one_candidate_with_both_checks_is_on_top_and_preselected() -> None:
    fake = FakeServices()

    search = find_reporting_identity(_source(fake), " Ahold Delhaize ", AHOLD_ISIN)

    assert len(fake.urls) == 3
    assert len(search.candidates) == 8
    top = search.candidates[0]
    assert top.identifier == ReportingIdentifier("esef", AHOLD_LEI)
    assert (top.legal_name, top.country, top.status, top.active) == (
        "Koninklijke Ahold Delhaize N.V.",
        "NL",
        "ACTIVE/ISSUED",
        True,
    )
    assert top.isin_linked and top.has_reports
    assert not any(c.isin_linked or c.has_reports for c in search.candidates[1:])
    assert search.preselected == top.identifier
    assert search.notices == ()


@pytest.mark.parametrize(
    ("fake", "notice"),
    [
        (FakeServices(candidates=[], linked=()), "Geen treffer bij het register; probeer"),
        (FakeServices(linked=()), "Geen kandidaat is aan de ISIN"),
        (
            FakeServices(
                linked=(AHOLD_LEI, "724500TEST0000000001"),
                registered=(AHOLD_LEI, "724500TEST0000000001"),
            ),
            "Meer dan één kandidaat",
        ),
    ],
)
def test_deviations_give_a_notice_and_no_preselection(fake: FakeServices, notice: str) -> None:
    search = find_reporting_identity(_source(fake), "Ahold Delhaize", AHOLD_ISIN)

    assert search.preselected is None
    assert len(search.notices) == 1
    assert search.notices[0].startswith(notice)


def test_an_isin_hit_is_a_candidate_when_the_name_finds_nothing() -> None:
    fake = FakeServices(candidates=[])

    search = find_reporting_identity(_source(fake), "Koninklijke Ahold Delhaize NV", AHOLD_ISIN)

    assert len(fake.urls) == 3
    assert [c.identifier.code for c in search.candidates] == [AHOLD_LEI]
    assert search.candidates[0].isin_linked and search.candidates[0].has_reports
    assert search.preselected == ReportingIdentifier("esef", AHOLD_LEI)
    assert search.notices == ()


def test_name_and_isin_hits_are_merged_once_per_lei() -> None:
    a, b, c = (f"724500TEST000000000{n}" for n in range(3))
    fake = FakeServices(
        candidates=[gleif_record(a, "A N.V."), gleif_record(b, "B N.V.")],
        linked=(b, c),
        registered=(b, c),
    )

    search = find_reporting_identity(_source(fake), "Ahold Delhaize", AHOLD_ISIN)

    assert sorted(c.identifier.code for c in search.candidates) == [a, b, c]
    checked = {c.identifier.code for c in search.candidates if c.isin_linked and c.has_reports}
    assert checked == {b, c}
    assert not any(
        c.isin_linked or c.has_reports for c in search.candidates if c.identifier.code == a
    )
    assert search.preselected is None
    assert search.notices == ("Meer dan één kandidaat heeft beide controles; kies zelf.",)


def test_a_lapsed_registration_is_marked_as_not_active() -> None:
    lapsed = gleif_record("213800TEST0000000099", "Ahold Delhaize Sàrl", registration="LAPSED")
    fake = FakeServices(candidates=[*EIGHT, lapsed])

    search = find_reporting_identity(_source(fake), "Ahold Delhaize", AHOLD_ISIN)

    candidate = search.candidates[-1]
    assert (candidate.status, candidate.active) == ("ACTIVE/LAPSED", False)
    assert search.preselected == ReportingIdentifier("esef", AHOLD_LEI)


@pytest.mark.parametrize(("status", "error"), [(200, URLError("dns")), (500, None)])
def test_an_unreachable_service_is_an_error_not_a_negative_check(
    status: int, error: Exception | None
) -> None:
    fake = FakeServices()
    fake.status, fake.error = status, error

    with pytest.raises(ReportingSourceUnavailableError):
        find_reporting_identity(_source(fake), "Ahold Delhaize", AHOLD_ISIN)
    assert search_identity(_source(fake), "Ahold Delhaize", AHOLD_ISIN) == 1


@pytest.mark.parametrize(
    ("name", "isin"),
    [("", AHOLD_ISIN), ("   ", AHOLD_ISIN), ("x" * 101, AHOLD_ISIN), ("Ahold", "")],
)
def test_invalid_input_is_refused_without_a_request(name: str, isin: str) -> None:
    fake = FakeServices()

    with pytest.raises(InvalidSearchQueryError):
        find_reporting_identity(_source(fake), name, isin)
    assert search_identity(_source(fake), name, isin) == 2
    assert fake.urls == []


def test_cli_prints_the_candidates_with_their_checks(capsys: pytest.CaptureFixture[str]) -> None:
    assert search_identity(_source(FakeServices()), "Ahold Delhaize", AHOLD_ISIN) == 0

    output = capsys.readouterr().out
    assert output.startswith("Kandidaten: 8\n* esef 724500C9GNBV20UYRX36  Koninklijke Ahold")
    assert "ISIN-koppeling, rapportages aanwezig" in output
    assert f"Voorgeselecteerd: esef {AHOLD_LEI}" in output


def test_reports_are_found_on_and_within_the_bounds_only() -> None:
    fake = FakeServices(
        filings=[
            filing("1", "2021-12-31"),
            filing("2", "2022-01-01", added="2022-03-16 00:00:00"),
            filing("3", "2023-12-31", added="2024-03-05 12:16:22.614532"),
            filing("4", "2024-12-31"),
            filing("5", "2025-01-01"),
        ]
    )
    lei = ReportingIdentifier("esef", AHOLD_LEI)

    reports = find_reports(_source(fake), lei, date(2022, 1, 1), date(2024, 12, 31))

    assert len(fake.urls) == 1
    conditions = json.loads(parse_qs(urlsplit(fake.urls[0]).query)["filter"][0])
    assert {"name": "entity.identifier", "op": "eq", "val": AHOLD_LEI} in conditions
    assert [r.source_id for r in reports] == ["2", "3", "4"]
    assert reports[1] == ReportReference(
        "3",
        date(2023, 12, 31),
        datetime(2024, 3, 5, 12, 16, 22, 614532, tzinfo=UTC),
        f"http://filings.test/{AHOLD_LEI}/2023-12-31/ESEF/NL/0/ad-2023-12-31.zip",
    )
    assert find_reports(_source(fake), lei, date(2019, 1, 1), date(2020, 12, 31)) == []
    fake.error = URLError("dns")
    with pytest.raises(ReportingSourceUnavailableError):
        find_reports(_source(fake), lei, date(2022, 1, 1), date(2024, 12, 31))


def test_search_and_confirm_need_access_origin_and_json() -> None:
    fake = FakeServices()
    auth = AuthSettings(api_key=SecretStr(_KEY), web_origin=_ORIGIN)
    client = TestClient(build_app(Runtime(_UNREACHABLE, reporting=_source(fake)), auth))
    path = f"/api/v1/securities/{uuid4()}/reporting-identity"
    body = {"listing_id": str(uuid4()), "provider": "esef", "code": AHOLD_LEI}

    assert client.get(f"{path}/search", params={"q": "Ahold"}).status_code == 401
    assert client.post(path, json=body, headers={"Origin": _ORIGIN}).status_code == 401
    session = issue_session_token(_KEY, now=time.time(), lifetime_seconds=3600)
    client.cookies.set(SESSION_COOKIE, session)
    assert client.post(path, json=body, headers={"Origin": "http://vreemd.test"}).status_code == 403
    response = client.post(
        path, content=json.dumps(body), headers={"Origin": _ORIGIN, "Content-Type": "text/plain"}
    )
    assert response.status_code == 415
    assert fake.urls == []
