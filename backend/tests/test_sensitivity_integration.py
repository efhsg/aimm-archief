"""Opslag, herhaling en de HTTP/PDF-keten van het raster (v8) en de broncontrole (v9)."""

# ruff: noqa: S608 — UUID-gevalideerde proefqueries en Nederlandse typografie

import gzip
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from test_keuze_snapshot_integration import client, runtime
from test_runopslag_integration import Analyse, _rij, analyse
from test_waarneming_integration import _HEADERS

from aimm.analytics.api import CALCULATION_VERSION
from aimm.analytics.runs import json_tekst, lees_document
from aimm.application.bootstrap import Runtime

__all__ = ("analyse", "client", "runtime")
pytestmark = pytest.mark.integration
D = Decimal


@pytest.mark.parametrize("test_database_url", ["0055"], indirect=True)
def test_ongewijzigde_ahold_voorpagina_v6(
    runtime: Runtime, client: TestClient, analyse: Analyse, test_database_url: str
) -> None:
    """Record dat de historische voorpaginaketen op bf8241a werkelijk heeft opgeslagen."""
    inhoud = gzip.decompress(
        (Path(__file__).parent / "fixtures/ahold-voorpagina-v6.json.gz").read_bytes()
    )
    assert (
        sha256(inhoud).hexdigest()
        == "df79d858c6090348e30a62c85855ce791da25595643ffcc4721b4355fa4696a7"
    )
    rijen: Any = lees_document(inhoud.decode())
    engine = create_engine(test_database_url)
    try:
        with engine.begin() as connection:
            for tabel in (
                "securities.companies",
                "securities.securities",
                "securities.listings",
                "evidence.snapshots",
                "analytics.runs",
            ):
                if tabel == "analytics.runs":
                    for ouder in rijen["ouders"]:
                        connection.execute(
                            text(
                                "INSERT INTO analytics.runs SELECT * FROM "
                                "jsonb_populate_record(NULL::analytics.runs, CAST(:rij AS jsonb))"
                            ),
                            {"rij": json_tekst(ouder, behoud_schaal=True)},
                        )
                # Het historische snapshot verwijst naar documentwaarnemingen die dit record
                # niet bevat; alleen voor deze ene rij staat de broncontrole voor nieuwe
                # snapshots (migratie 0032) uit, binnen deze transactie.
                bron = "ALTER TABLE evidence.snapshots {} TRIGGER document_source"
                if tabel == "evidence.snapshots":
                    connection.execute(text(bron.format("DISABLE")))
                connection.execute(
                    text(
                        f"INSERT INTO {tabel} SELECT * FROM "
                        f"jsonb_populate_record(NULL::{tabel}, CAST(:rij AS jsonb))"
                    ),
                    {"rij": json_tekst(rijen[tabel], behoud_schaal=True)},
                )
                if tabel == "evidence.snapshots":
                    connection.execute(text(bron.format("ENABLE")))
            assert connection.scalar(
                text(
                    "SELECT to_jsonb(r) = CAST(:rij AS jsonb) FROM analytics.runs r WHERE id = :id"
                ),
                {
                    "rij": json_tekst(rijen["analytics.runs"], behoud_schaal=True),
                    "id": rijen["analytics.runs"]["id"],
                },
            )
    finally:
        engine.dispose()
    bewaard = rijen["analytics.runs"]
    run, effect = bewaard["id"], bewaard["security_id"]
    assert bewaard["calculation_version"] == bewaard["output"]["calculation_version"] == 6
    assert "gevoeligheidsraster" not in bewaard["output"]
    command.upgrade(Config("alembic.ini"), "head")
    voor = _rij(test_database_url, run)
    status, _, fout = analyse("herhaal", run)
    assert (
        status == 1
        and "Opgeslagen rekenversie 6" in fout
        and f"huidige rekenversie {CALCULATION_VERSION}" in fout
    )
    response = client.get(
        f"/api/v1/securities/{effect}/analyses/{run}/rapport.pdf", headers=_HEADERS
    )
    assert response.status_code == 200, response.text
    assert _rij(test_database_url, run) == voor
