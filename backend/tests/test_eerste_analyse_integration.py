"""POST met echte PostgreSQL-opslag en de normale API-toegang."""

from dataclasses import replace
from typing import cast
from unittest.mock import patch
from uuid import UUID, uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from test_eerste_analyse import bron, invoer
from test_runopslag_integration import app_runtime
from test_waarneming_integration import _HEADERS, _client, _security

from aimm.analytics.run_contracts import Document
from aimm.analytics.runs import json_tekst
from aimm.application.adapters.eerste_analyses import PostgresEersteAnalyses
from aimm.application.bootstrap import Runtime
from aimm.application.eerste_analyse_contracts import EersteAnalyseOpdracht
from aimm.evidence.adapters.postgres import PostgresEvidenceStore
from aimm.evidence.contracts import HeadlessReading, Snapshot

__all__ = ("app_runtime",)
pytestmark = pytest.mark.integration


def voorbereid(runtime: Runtime, url: str) -> tuple[UUID, Snapshot]:
    effect = _security(runtime)
    with runtime.securities() as securities:
        company = securities.get_security(effect).company_id
    snapshot = replace(bron(), company_id=company)
    snapshot = replace(
        snapshot,
        values=tuple(
            replace(
                v,
                sources=tuple(replace(b, source="eodhd", origin=str(uuid4())) for b in v.sources),
            )
            for v in snapshot.values
        ),
    )
    snapshot = replace(snapshot, completeness=replace(snapshot.completeness, company_id=company))
    engine = create_engine(url)
    try:
        with Session(engine) as session, session.begin():
            snapshot = PostgresEvidenceStore(session).add_snapshot(snapshot).snapshot
    finally:
        engine.dispose()
    return effect, snapshot


class Schrijver:
    provider = "codex"

    def __init__(self, weigeringen: int = 0) -> None:
        self.weigeringen = weigeringen
        self.vragen: list[str] = []

    def read_json(self, schema: dict[str, object], text: str) -> HeadlessReading:
        self.vragen.append(text)
        data = invoer()
        if len(self.vragen) <= self.weigeringen:
            del cast(Document, data["opening"])["cash"]
            del cast(Document, data["opening"])["omzet"]
        return HeadlessReading({"aannames_json": json_tekst(data)}, "test-cli", "testmodel")


@pytest.mark.parametrize("weigeringen", [0, 2, 3])
def test_api_toegang_opslag_en_herstel(
    app_runtime: Runtime, test_database_url: str, weigeringen: int
) -> None:
    effect, snapshot = voorbereid(app_runtime, test_database_url)
    client = _client(app_runtime)
    schrijver = Schrijver(weigeringen)
    app_runtime.adviesschrijver = schrijver
    path = f"/api/v1/securities/{effect}/eerste-analyse"
    assert client.get(path).status_code == 401
    assert client.post(path).status_code == 403
    assert client.post(path, headers={"Authorization": "Bearer fout"}).status_code == 403
    assert client.get(path, headers=_HEADERS).json()["opdracht"] is None
    response = client.post(path, headers=_HEADERS)
    assert response.status_code == 202, response.text
    assert response.json()["status"] == "bezig"
    assert response.json()["snapshot_id"] == str(snapshot.id)
    stand = client.get(path, headers=_HEADERS).json()
    opdracht = stand["opdracht"]
    assert opdracht["cli_versie"] == "test-cli" and opdracht["model"] == "testmodel"
    with app_runtime.dossier() as dossier:
        runs = dossier.analytics.voor_effect(effect)
        assert dossier.evidence.snapshot(snapshot.company_id, snapshot.id) == snapshot
    if weigeringen == 3:
        assert opdracht["status"] == "mislukt" and runs == ()
        assert "opening.cash" in opdracht["reden"] and "opening.omzet" in opdracht["reden"]
        schrijver.weigeringen = 0
        assert client.post(path, headers=_HEADERS).status_code == 202
        assert client.get(path, headers=_HEADERS).json()["opdracht"]["status"] == "gereed"
    else:
        assert opdracht["status"] == "gereed" and len(runs) == 1, opdracht
        run = runs[0]
        assert opdracht["run_id"] == str(run.id)
        detail = client.get(f"/api/v1/securities/{effect}/analyses/{run.id}", headers=_HEADERS)
        assert detail.status_code == 200, detail.text
        assert len(detail.json()["scenarios"]) == 4
        assert "gemotiveerd groeipad" in detail.text and "Proefrapport, passage 1" in detail.text
        assert client.post(path, headers=_HEADERS).status_code == 422
        with app_runtime.dossier() as dossier:
            assert dossier.analytics.herhaal(run.id) == ()


def test_opslagfout_rolt_run_terug(app_runtime: Runtime, test_database_url: str) -> None:
    effect, _ = voorbereid(app_runtime, test_database_url)
    app_runtime.adviesschrijver = Schrijver()
    client = _client(app_runtime)
    path = f"/api/v1/securities/{effect}/eerste-analyse"

    origineel = PostgresEersteAnalyses.bewaar

    def faal(self: PostgresEersteAnalyses, opdracht: EersteAnalyseOpdracht) -> None:
        if opdracht.status == "gereed":
            raise RuntimeError("Opslagfout")
        origineel(self, opdracht)

    with patch.object(PostgresEersteAnalyses, "bewaar", faal):
        assert client.post(path, headers=_HEADERS).status_code == 202
    assert client.get(path, headers=_HEADERS).json()["opdracht"]["status"] == "mislukt"
    with app_runtime.dossier() as dossier:
        assert dossier.analytics.voor_effect(effect) == ()
