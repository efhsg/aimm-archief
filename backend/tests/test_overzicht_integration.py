"""Overzicht leest alleen: actuele feiten en analysegrenzen uit lokale gegevens."""

from pathlib import Path
from typing import Any

import pytest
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

pytestmark = pytest.mark.integration
__all__ = ("analyse", "app_runtime", "runtime")

_TELLINGEN = (
    "SELECT (SELECT count(*) FROM analytics.runs)::text || '/' || "
    "(SELECT count(*) FROM evidence.snapshots)::text || '/' || "
    "(SELECT count(*) FROM evidence.imports)::text"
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
