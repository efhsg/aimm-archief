"""Overzicht leest alleen: actuele feiten en analysegrenzen uit lokale gegevens."""

from pathlib import Path
from typing import Any

import pytest
from test_eerste_analyse_integration import Schrijver, voorbereid
from test_keuze_snapshot_integration import runtime
from test_runopslag_integration import (
    Analyse,
    _aannames,
    _nieuwe_run,
    _snapshot,
    analyse,
    app_runtime,
)
from test_waarneming_integration import _HEADERS, _client, _scalar, _security

from aimm.application.bootstrap import Runtime
from aimm.evidence.contracts import HeadlessReading

pytestmark = pytest.mark.integration
__all__ = ("analyse", "app_runtime", "runtime")

_TELLINGEN = (
    "SELECT (SELECT count(*) FROM analytics.runs)::text || '/' || "
    "(SELECT count(*) FROM evidence.snapshots)::text || '/' || "
    "(SELECT count(*) FROM evidence.imports)::text"
)

_MET_OPDRACHTEN = (
    _TELLINGEN + " || '/' || (SELECT count(*) FROM application.eerste_analyses)::text"  # noqa: S608 — vaste tekst
)


def test_overzicht_leest_feiten_en_grenzen_zonder_iets_te_starten(
    runtime: Runtime, app_runtime: Runtime, analyse: Analyse, test_database_url: str, tmp_path: Path
) -> None:
    effect = _security(runtime)
    snapshot = _snapshot(runtime, effect)
    run = _nieuwe_run(analyse, snapshot, effect, _aannames())
    client = _client(app_runtime)
    voor = _scalar(test_database_url, _TELLINGEN)

    response = client.get(f"/api/v1/securities/{effect}/overzicht", headers=_HEADERS)
    assert response.status_code == 200, response.text
    data: dict[str, Any] = response.json()
    assert data["slot"]["koers"] == "50" and data["slot"]["valuta"] == "EUR"
    assert data["snapshot"]["id"] == str(snapshot.id)
    assert {"kw", "ev_ebit", "ev_ebitda", "fcf_rendement", "dividendrendement"} == set(
        data["waardering"]
    )
    [punt] = data["analyses"]
    assert punt["id"] == run and punt["nummer"] == 1
    assert punt["signaal"]["vergelijkbaar"] is True
    assert punt["signaal"]["p0"] == "50"

    detail = client.get(f"/api/v1/securities/{effect}/analyses/{run}", headers=_HEADERS)
    assert detail.status_code == 200
    assert detail.json()["volgmoment"]
    # Lezen start geen run, snapshot of import.
    assert _scalar(test_database_url, _TELLINGEN) == voor


def test_overzicht_zonder_snapshot_en_onbekend_effect(
    runtime: Runtime, app_runtime: Runtime
) -> None:
    effect = _security(runtime)
    client = _client(app_runtime)
    data = client.get(f"/api/v1/securities/{effect}/overzicht", headers=_HEADERS).json()
    assert data["snapshot"] is None and data["jaren"] == [] and data["analyses"] == []
    onbekend = "00000000-0000-0000-0000-000000000000"
    assert (
        client.get(f"/api/v1/securities/{onbekend}/overzicht", headers=_HEADERS).status_code == 404
    )


def test_eerste_analyse_vanuit_overzicht_met_testprovider(
    app_runtime: Runtime, test_database_url: str
) -> None:
    """Spec 05, tweede dossier zonder run: Overzicht lezen start niets; één start met de
    testprovider (de schrijver van de API-runtime) gaat van bezig naar een opgeslagen,
    opvraagbare analyse, die Overzicht daarna toont."""
    effect, snapshot = voorbereid(app_runtime, test_database_url)
    client = _client(app_runtime)
    pad = f"/api/v1/securities/{effect}/eerste-analyse"
    tellingen = _MET_OPDRACHTEN
    gezien: list[str] = []

    class Testprovider(Schrijver):
        def read_json(self, schema: dict[str, object], text: str) -> HeadlessReading:
            # De opdracht staat op bezig zolang de provider schrijft.
            gezien.append(client.get(pad, headers=_HEADERS).json()["opdracht"]["status"])
            return super().read_json(schema, text)

    app_runtime.adviesschrijver = Testprovider()
    voor = str(_scalar(test_database_url, tellingen))
    overzicht = client.get(f"/api/v1/securities/{effect}/overzicht", headers=_HEADERS).json()
    assert overzicht["snapshot"]["id"] == str(snapshot.id) and overzicht["analyses"] == []
    assert client.get(pad, headers=_HEADERS).json()["opdracht"] is None
    assert _scalar(test_database_url, tellingen) == voor

    assert client.post(pad, headers=_HEADERS).status_code == 202
    opdracht = client.get(pad, headers=_HEADERS).json()["opdracht"]
    # De analysebeurt ziet bezig; een adviesbeurt na het opslaan ziet al gereed.
    assert gezien[0] == "bezig", gezien
    assert opdracht["status"] == "gereed" and opdracht["run_id"], opdracht
    eerst = [int(n) for n in voor.split("/")]
    na = [int(n) for n in str(_scalar(test_database_url, tellingen)).split("/")]
    # Precies één opdracht en één run erbij; geen import.
    assert (na[0], na[2], na[3]) == (eerst[0] + 1, eerst[2], eerst[3] + 1), (eerst, na)
    detail = client.get(
        f"/api/v1/securities/{effect}/analyses/{opdracht['run_id']}", headers=_HEADERS
    )
    assert detail.status_code == 200 and detail.json()["samenvatting"]["nummer"] == 1
    [punt] = client.get(f"/api/v1/securities/{effect}/overzicht", headers=_HEADERS).json()[
        "analyses"
    ]
    assert punt["id"] == opdracht["run_id"]
