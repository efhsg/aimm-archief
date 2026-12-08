"""De opstartgrens geldt voor oude opdrachten en bewaart de nieuwe."""

from datetime import UTC, datetime, timedelta
from unittest.mock import patch
from uuid import UUID, uuid4

import pytest
from test_security_identity import AHOLD, ASML
from test_waarneming_integration import _HEADERS, _client, _security, _upload, runtime

from aimm.application.bootstrap import Runtime
from aimm.evidence.adapters.postgres import PostgresEvidenceStore
from aimm.evidence.contracts import ReportCandidateResult, ReportSearch

__all__ = ("runtime",)
pytestmark = pytest.mark.integration


def test_onderbroken_zoeken_en_lezen_en_zoekrun_na_de_opstartgrens(runtime: Runtime) -> None:
    oud, nieuw = _security(runtime, AHOLD), _security(runtime, ASML)
    # Laat de upload wel een extractie starten, zonder haar achtergrondwerk uit te
    # voeren. Een gewone jaarverslagupload zou anders ook een cijferrun starten.
    with _client(runtime) as client, patch("aimm.application.http._extract_in_background"):
        document = UUID(_upload(client, oud))
    grens = datetime.now(UTC)
    voor, na = grens - timedelta(seconds=1), grens + timedelta(seconds=1)
    kandidaat = ReportCandidateResult("https://bron.example/jaarverslag.pdf", "2025", "wacht")
    with runtime._sessions.begin() as session:
        store = PostgresEvidenceStore(session)
        store.start_report_search(
            ReportSearch(uuid4(), oud, "bezig", voor, "codex", candidates=(kandidaat,))
        )
        store.start_report_search(ReportSearch(uuid4(), nieuw, "bezig", na, "codex"))

    runtime.opstartherstel.start(grens)
    assert runtime.opstartherstel.recover(runtime.dossier, na) == 2

    client = _client(runtime)
    base = "/api/v1/securities"
    onderbroken = client.get(f"{base}/{oud}/report-searches/latest", headers=_HEADERS).json()
    assert onderbroken["status"] == "mislukt"
    assert onderbroken["reason"] == "onderbroken door een herstart"
    assert onderbroken["candidates"][0]["outcome"] == "overgeslagen"
    extraction = client.get(f"{base}/{oud}/activiteit", headers=_HEADERS).json()["taken"]
    lezen = next(taak for taak in extraction if taak["soort"] == "Documenten lezen")
    assert lezen["resultaat_id"] == str(document) and lezen["extractie"] is True
    assert lezen["status"] == "mislukt" and lezen["reden"] == onderbroken["reason"]
    assert lezen["gevolg"] == "Deze leesactie leverde geen nieuwe cijfers op."
    lopend = client.get(f"{base}/{nieuw}/report-searches/latest", headers=_HEADERS).json()
    assert lopend["status"] == "bezig" and lopend["finished_at"] is None
