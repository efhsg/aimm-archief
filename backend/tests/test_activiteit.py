"""Uitkomst en snapshotactualiteit via de echte dossier- en lijstroutes."""

import json
from datetime import UTC, datetime
from unittest.mock import patch

import pytest
from test_bevestiging_http_integration import _block_network
from test_market_integration import NOW, P, base, runtime, security
from test_marktgegevens_integration import importeer
from test_security_identity import AHOLD
from test_waarneming_integration import _HEADERS, _client

from aimm.application import marktgegevens, use_cases
from aimm.application.bootstrap import Runtime
from aimm.evidence.adapters.eodhd import EodhdClient

__all__ = ("runtime",)
pytestmark = pytest.mark.integration
_LIST = "/api/v1/securities/activiteit"


def test_activiteit_toont_onderbroken_marktimport_en_nieuwe_bedrijfsdata(
    runtime: Runtime, monkeypatch: pytest.MonkeyPatch
) -> None:
    effect = security(runtime, AHOLD, "ACTIEF", "EUR")
    path = base(effect)
    with _client(runtime) as client, patch.object(marktgegevens, "uitvoer"):
        snapshot = client.post(path + "/snapshots", json={}, headers=_HEADERS)
        assert snapshot.status_code == 201, snapshot.text
        importeer(runtime, effect, "30000000000")
        taak = client.post(path + "/marktimports", headers=_HEADERS)
        assert taak.status_code == 202 and taak.json()["status"] == "bezig"

    calls = _block_network(monkeypatch)
    with _client(runtime) as client, patch.object(marktgegevens, "uitvoer"):
        assert client.get(path + "/activiteit").status_code == 401
        assert client.get(_LIST).status_code == 401
        result = client.get(path + "/activiteit", headers=_HEADERS)
        assert result.status_code == 200, result.text
        activiteit = result.json()
        assert activiteit["snapshot_tijdstip"] == snapshot.json()["recorded_at"]
        assert activiteit["snapshot_verouderd"] is True
        imports, markt, *_ = activiteit["taken"]
        assert imports["soort"] == "Bedrijfsdata importeren" and imports["status"] == "klaar"
        assert imports["nieuwer_dan_snapshot"] is True
        assert markt["soort"] == "Marktgegevens aanvullen" and markt["status"] == "mislukt"
        assert "onderbroken door een herstart" in markt["reden"]
        assert "ontbreken voor de analyse" in markt["gevolg"]
        assert markt["geeindigd"] is None
        row = next(
            row
            for row in client.get(_LIST, headers=_HEADERS).json()
            if row["security_id"] == str(effect)
        )
        assert row["status"] == "mislukt" and row["soort"] == markt["soort"]

        # Dezelfde route onder Opnieuw proberen start een nieuwe taak.
        nieuwe = client.post(path + "/marktimports", headers=_HEADERS)
        assert nieuwe.status_code == 202 and nieuwe.json()["id"] != taak.json()["id"]
        assert (
            client.get(path + "/activiteit", headers=_HEADERS).json()["taken"][1]["status"]
            == "bezig"
        )
    assert calls == []


def test_ongewijzigde_import_maakt_snapshot_niet_verouderd(runtime: Runtime) -> None:
    effect = security(runtime, AHOLD, "GELIJK", "EUR")
    path = base(effect)
    with _client(runtime) as client:
        snapshot = client.post(path + "/snapshots", json={}, headers=_HEADERS)
        assert snapshot.status_code == 201
        payload = json.dumps(
            [{"date": d.isoformat(), "close": "12.34"} for d in sorted({P, NOW.date()})]
        ).encode()
        reimport = use_cases.import_eodhd(
            runtime.securities,
            runtime.evidence,
            runtime.import_lock,
            EodhdClient("synthetisch", "http://eodhd.test/api", lambda _: (200, payload)),
            security_id=effect,
            dataset="eod",
            force=True,
            now=datetime.now(UTC),
        )
        assert reimport.record is not None and reimport.record.outcome == "unchanged"
        activiteit = client.get(path + "/activiteit", headers=_HEADERS).json()
        assert activiteit["snapshot_verouderd"] is False
        assert activiteit["taken"][0]["nieuwer_dan_snapshot"] is False
        assert "ongewijzigd" in activiteit["taken"][0]["uitkomst"]
