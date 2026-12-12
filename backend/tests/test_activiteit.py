"""Uitkomst en snapshotactualiteit via de echte dossier- en lijstroutes."""

import json
from datetime import UTC, datetime
from unittest.mock import patch
from uuid import UUID

import pytest
from test_bevestiging_http_integration import _block_network
from test_esef_import_integration import FakeRegister, register_filing, revenue
from test_esef_import_integration import _import as _import_esef
from test_esef_import_integration import _security as _esef_security
from test_market_integration import NOW, P, base, runtime, security
from test_marktgegevens_integration import importeer
from test_security_identity import AHOLD
from test_waarneming_integration import _HEADERS, _client, _upload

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


def test_eodhd_herimport_behoudt_eerdere_stand(runtime: Runtime) -> None:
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
            runtime.normalization,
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

        storing = use_cases.import_eodhd(
            runtime.securities,
            runtime.normalization,
            runtime.import_lock,
            EodhdClient("synthetisch", "http://eodhd.test/api", lambda _: (500, b"storing")),
            security_id=effect,
            dataset="eod",
            force=True,
            now=datetime.now(UTC),
        )
        assert storing.record is not None and storing.record.outcome == "failed"
        taak = client.get(path + "/activiteit", headers=_HEADERS).json()["taken"][0]
        assert taak["status"] == "onvolledig" and "500" in taak["reden"]
        assert "de analyse gebruikt de stand van" in taak["gevolg"]


def test_lopende_cijferrun_blijft_zichtbaar_na_nieuwere_afgeronde_extractie(
    runtime: Runtime,
) -> None:
    effect = security(runtime, AHOLD, "LEZEN", "EUR")
    path = base(effect)
    with _client(runtime) as client, patch.object(use_cases, "read_figures_after_extraction"):
        snapshot = client.post(path + "/snapshots", json={}, headers=_HEADERS)
        assert snapshot.status_code == 201
        eerste = _upload(client, effect)
        actief = use_cases.start_figure_run(
            runtime.evidence, effect, UUID(eerste), "codex", datetime.now(UTC)
        )
        tweede = _upload(client, effect, b"Een later document zonder cijfers.")
        with runtime.evidence() as evidence:
            extractie = next(
                doc.extraction for doc in evidence.documents(effect) if doc.id == UUID(tweede)
            )
        assert extractie is not None and extractie.status == "gereed"
        assert extractie.started_at > actief.started_at

        detail = client.get(path + "/activiteit", headers=_HEADERS).json()
        lezen = next(taak for taak in detail["taken"] if taak["soort"] == "Documenten lezen")
        assert lezen["status"] == "bezig" and lezen["resultaat_id"] == eerste
        rij = next(
            item
            for item in client.get(_LIST, headers=_HEADERS).json()
            if item["security_id"] == str(effect)
        )
        assert (rij["status"], rij["soort"], rij["bezig"]) == ("bezig", "Documenten lezen", True)


def test_nieuwere_esef_deponering_wist_oude_fout_uit_activiteit(runtime: Runtime) -> None:
    effect, _ = _esef_security(runtime)
    einde = "2024-12-29"
    register = FakeRegister()
    register.add(register_filing("A", einde, "2025-03-01 10:00:00"), b"storing", status=500)
    with _client(runtime) as client:
        assert _import_esef(runtime, register, effect)[0].failed
        path = base(effect) + "/activiteit"
        assert client.get(path, headers=_HEADERS).json()["taken"][0]["status"] == "mislukt"

        register.add(register_filing("B", einde, "2025-06-01 10:00:00"), revenue("101", einde))
        assert not _import_esef(runtime, register, effect)[0].failed
        taak = client.get(path, headers=_HEADERS).json()["taken"][0]
        assert taak["status"] == "klaar" and taak["reden"] is None
        rij = next(
            item
            for item in client.get(_LIST, headers=_HEADERS).json()
            if item["security_id"] == str(effect)
        )
        assert rij["status"] is None


def test_esef_fout_geldt_zolang_boekjaar_in_de_vijfjaarsselectie_zit(runtime: Runtime) -> None:
    effect, listing = _esef_security(runtime)
    path = base(effect)
    register = FakeRegister()
    for jaar in range(2020, 2025):
        einde = f"{jaar}-12-31"
        register.add(register_filing(str(jaar), einde), revenue("100", einde))
    register.add(register_filing("2020", "2020-12-31"), b"storing", status=500)

    with _client(runtime) as client:
        pogingen = _import_esef(runtime, register, effect)
        assert [p.report.source_id for p in pogingen if p.failed] == ["2020"]
        snapshot = client.post(path + "/snapshots", json={}, headers=_HEADERS)
        assert snapshot.status_code == 201, snapshot.text

        activiteit = client.get(path + "/activiteit", headers=_HEADERS).json()
        taak = activiteit["taken"][0]
        assert taak["status"] == "onvolledig" and "500" in taak["reden"]
        assert "ESEF 31-12-2020 telt niet mee; de andere ESEF-rapportages wel." in taak["gevolg"]
        rij = next(
            item
            for item in client.get(_LIST, headers=_HEADERS).json()
            if item["security_id"] == str(effect)
        )
        assert rij["status"] is None

        register.add(register_filing("2025", "2025-12-31"), revenue("101", "2025-12-31"))
        herimport = _import_esef(runtime, register, effect, force=True)
        assert [p.report.source_id for p in herimport] == ["2021", "2022", "2023", "2024", "2025"]
        assert not any(p.failed for p in herimport)
        with runtime.evidence() as evidence:
            assert any(
                r.report.source_id == "2020" and r.outcome == "failed"
                for r in evidence.report_attempts(listing)
            )

        activiteit = client.get(path + "/activiteit", headers=_HEADERS).json()
        taak = activiteit["taken"][0]
        assert taak["status"] == "klaar" and taak["reden"] is None
        assert taak["nieuwer_dan_snapshot"] and activiteit["snapshot_verouderd"]
        rij = next(
            item
            for item in client.get(_LIST, headers=_HEADERS).json()
            if item["security_id"] == str(effect)
        )
        assert (rij["status"], rij["soort"]) == ("verouderd", taak["soort"])
