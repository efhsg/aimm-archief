"""Opslag, herhaling en de HTTP/PDF-keten van het raster (v8) en de broncontrole (v9)."""

# ruff: noqa: S608, RUF001 — UUID-gevalideerde proefqueries en Nederlandse typografie

import copy
import gzip
import re
from dataclasses import replace
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from test_keuze_snapshot_integration import client, runtime
from test_rapport_integration import _pdf_tekst
from test_runopslag_integration import Analyse, _aannames, _nieuwe_run, _rij, _snapshot, analyse
from test_security_delete_integration import _execute
from test_waarneming_integration import _HEADERS, _security

from aimm.analytics.runs import json_tekst, lees_document
from aimm.application import rapport
from aimm.application.bootstrap import Runtime

__all__ = ("analyse", "client", "runtime")
pytestmark = pytest.mark.integration
D = Decimal


@pytest.mark.parametrize("valuta", ["EUR", "USD"])
def test_raster_opslag_http(  # noqa: PLR0913, PLR0915, PLR0917 — één ketenproef
    runtime: Runtime,
    client: TestClient,
    analyse: Analyse,
    test_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    valuta: str,
) -> None:
    effect = _security(runtime)
    snapshot = _snapshot(runtime, effect)
    aannames: Any = _aannames()
    # Drie jaren; de laagste margerij heeft onbruikbare FCFE, inclusief de reden.
    for s in aannames["scenarios"]:
        s["verkoopaanname"] = {
            "waarde": {"naam": "P/FCFE op H", "p_fcfe": "zonder herwaardering"},
            "reden": "Proef van de vaste referentiemultiple.",
        }
        for j in s["jaren"]:
            j["capexratio"] = ".095"
    run = _nieuwe_run(analyse, snapshot, effect, aannames)
    # Valuta komt uit de vastgelegde koersherkomst; een onafhankelijke proef in USD.
    if valuta == "USD":
        _execute(
            test_database_url,
            f"""UPDATE analytics.runs SET resolved_input =
            jsonb_set(resolved_input, '{{herkomst,p0,valuta}}', '"USD"')
            WHERE id = '{UUID(run)}'""",
        )
    voor = _rij(test_database_url, run)
    if valuta == "EUR":
        status, tekst, fout = analyse("herhaal", run)
        assert status == 0 and "0 verschillen" in tekst, fout
    pad = f"/api/v1/securities/{effect}/analyses/{run}/rapport.pdf"
    gelezen = rapport._lees(runtime.dossier, effect, UUID(run))
    uitvoer: Any = gelezen.run.uitvoer
    assert gelezen.run.calculation_version == 9
    cellen = uitvoer["gevoeligheidsraster"]["cellen"]
    assert len(cellen) == 25
    assert cellen[12]["irr"] == uitvoer["gewogen"]["irr"]
    assert cellen[12]["modelzone"] == uitvoer["modelzone"]
    assert uitvoer["omslaggewicht"]["status"] == "geen omslag"
    respons = client.get(pad, headers=_HEADERS)
    assert respons.status_code == 200, respons.text
    paginas = _pdf_tekst(respons.content, tmp_path, "-raw")
    p = " ".join(paginas[-2].split())
    assert "Waar rust het advies op?" in p
    assert len(paginas) == 7 and "Welke bron eerst?" in paginas[-1]
    # Verwachtingen uitsluitend uit de opgeslagen run, onafhankelijk van schema8.
    teken = "$" if valuta == "USD" else "€"

    def geld(waarde: Any) -> str:
        bedrag = D(str(waarde))
        tekst = f"{abs(bedrag):,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
        return ("−" if bedrag < 0 else "") + teken + tekst

    def procent(waarde: Any) -> str:
        return f"{D(str(waarde)) * 100:.1f}%".replace(".", ",").replace("-", "−")

    basis = next(s for s in uitvoer["scenarios"] if s["rol"] == "basis")
    multiple = f"{D(str(uitvoer['p_fcfe_toets']['multiple'])):.1f}".replace(".", ",")
    assert (
        f"Basis op H: verkoop {geld(basis['gekozen_verkoop']['waarde'])} "
        f"(P/FCFE {multiple}×) · economisch {geld(basis['waardering']['p_h']['waarde'])}"
    ) in p
    ke = uitvoer["omslag_k_e"]
    assert ke["waarde"] is None
    assert (
        f"Gewogen IRR: {procent(uitvoer['gewogen']['irr']['waarde'])} · "
        "Omslag-kₑ (economische verkoop, K(q) = P0): "
        + ke["status"]
        + ": "
        + " ".join(ke["redenen"])
    ) in p
    assert "Omslaggewicht: " + uitvoer["omslaggewicht"]["status"] in p
    cel = cellen[24]
    assert cel["modelzone"]["waarde"] + " · " + procent(cel["irr"]["waarde"]) in p
    grootste = max(abs(D(str(c["basis_fcfe_j1"]))) for c in cellen)
    deler = D("1e9") if grootste >= D("1e9") else D("1e6") if grootste >= D("1e6") else D(1)
    rij = " ".join(
        c["modelzone"]["waarde"] + " · " + procent(c["irr"]["waarde"]) for c in cellen[20:25]
    )
    assert "+1,0 pp " + rij + " " + geld(D(str(cel["basis_fcfe_j1"])) / deler) in p
    reden = cellen[0]["modelzone"]["redenen"][0]
    assert reden.partition(": ")[2] in p and "FCFE van jaar H niet positief" in p
    refs = re.findall(r"\[(\d+)\]", p.split("vindplaats op p. 5")[0].rsplit("P0", 1)[1])
    assert refs and all(f"[{r}]" in paginas[4] for r in refs)
    assert _rij(test_database_url, run) == voor

    lees = rapport._lees

    def te_lang(*args: Any) -> Any:
        gelezen = lees(*args)
        uitvoer: Any = copy.deepcopy(gelezen.run.uitvoer)
        uitvoer["omslaggewicht"] = {
            "waarde": None,
            "status": "onbeschikbaar",
            "redenen": ["Rasteroverloop " * 1000],
        }
        return replace(gelezen, run=replace(gelezen.run, uitvoer=uitvoer))

    with monkeypatch.context() as patch:
        patch.setattr(rapport, "_lees", te_lang)
        overloop = client.get(pad, headers=_HEADERS)
    assert overloop.status_code == 409 and b"%PDF" not in overloop.content
    assert "Gevoeligheidsraster: tekst te lang" in overloop.json()["detail"]
    assert _rij(test_database_url, run) == voor

    def met_vervolg(*args: Any) -> Any:
        gelezen = lees(*args)
        uitvoer: Any = copy.deepcopy(gelezen.run.uitvoer)
        basis = next(s for s in uitvoer["scenarios"] if s["rol"] == "basis")
        moment = basis["liquiditeit"][-1]
        basis["liquiditeit"] += [dict(moment, jaar=i) for i in range(4, 45)]
        return replace(gelezen, run=replace(gelezen.run, uitvoer=uitvoer))

    with monkeypatch.context() as patch:
        patch.setattr(rapport, "_lees", met_vervolg)
        vervolg = client.get(pad, headers=_HEADERS)
    assert vervolg.status_code == 200, vervolg.text
    vervolgpaginas = _pdf_tekst(vervolg.content, tmp_path)
    assert len(vervolgpaginas) > 7
    assert "Waar rust het advies op?" in vervolgpaginas[-2]
    assert "Welke bron eerst?" in vervolgpaginas[-1]
    assert all("Kasbuffer" in p for p in vervolgpaginas[5:-2])
    assert _rij(test_database_url, run) == voor


def test_ahold_irr_zonder_zonelabel(
    runtime: Runtime, client: TestClient, analyse: Analyse, tmp_path: Path
) -> None:

    waarden: Any = lees_document(
        (Path(__file__).parent / "fixtures/ahold-raster-invoer.json").read_text()
    )
    waarden["houdgrens"] = None
    waarden["ev_posten"] = None
    waarden["opening"] = {
        k: {"waarde": v, "reden": "Opgeslagen Ahold-openingsstand."}
        for k, v in waarden["opening"].items()
    }
    for s in waarden["scenarios"]:
        s["verkoopaanname"] = {"naam": "P/FCFE op H", "p_fcfe": "zonder herwaardering"}
    effect = _security(runtime)
    run = _nieuwe_run(
        analyse,
        _snapshot(runtime, effect),
        effect,
        {
            k: {"waarde": v, "reden": "Ahold-proefinvoer uit de opgeslagen verkooprun."}
            for k, v in waarden.items()
        },
    )
    gelezen = rapport._lees(runtime.dossier, effect, UUID(run))
    uitvoer: Any = gelezen.run.uitvoer
    midden = uitvoer["gevoeligheidsraster"]["cellen"][12]
    assert midden["irr"]["status"] == "bruikbaar"
    assert f"{D(str(midden['irr']['waarde'])) * 100:.1f}" == "3.8"
    assert midden["modelzone"]["waarde"] is None
    response = client.get(
        f"/api/v1/securities/{effect}/analyses/{run}/rapport.pdf", headers=_HEADERS
    )
    assert response.status_code == 200, response.text
    paginas = _pdf_tekst(response.content, tmp_path, "-raw")
    tekst = " ".join(paginas[-2].split())
    assert "3,8% · " + midden["modelzone"]["status"] in tekst
    assert all(reden in tekst for reden in midden["modelzone"]["redenen"])
    # Faalgeval eerste broncontrole: A.10-status met reden, vijf opening-posten zonder afstand.
    detail = client.get(f"/api/v1/securities/{effect}/analyses/{run}", headers=_HEADERS)
    controle = detail.json()["broncontrole"]
    assert (controle["status"], controle["redenen"]) == (
        "niet van toepassing",
        ["Houdgrens uitgeschakeld."],
    )
    assert [p["post"] for p in controle["posten"]] == [
        "opening.cash",
        "opening.bruto_schuld",
        "opening.aandelen",
        "opening.werkkapitaal",
        "opening.omzet",
    ]
    assert all(p["afstand"] is None for p in controle["posten"])
    assert all(p["zekerheid"] == "analistinvoer" for p in controle["posten"])
    slot = " ".join(paginas[-1].split())
    assert slot.startswith("Welke bron eerst?")
    assert "niet van toepassing: Houdgrens uitgeschakeld." in slot
    assert "Alle posten (5)" in slot and "ligt het dichtst bij een omslag" not in slot


def test_ongewijzigde_ahold_voorpagina_v6(
    runtime: Runtime, client: TestClient, analyse: Analyse, test_database_url: str, tmp_path: Path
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
    voor = _rij(test_database_url, run)
    status, _, fout = analyse("herhaal", run)
    assert status == 1 and "Opgeslagen rekenversie 6" in fout and "huidige rekenversie 9" in fout
    response = client.get(
        f"/api/v1/securities/{effect}/analyses/{run}/rapport.pdf", headers=_HEADERS
    )
    assert response.status_code == 200, response.text
    paginas = _pdf_tekst(response.content, tmp_path)
    assert len(paginas) == 5 and "Waar rust het advies op?" not in "".join(paginas)
    assert "Welke bron eerst?" not in "".join(paginas)
    assert _rij(test_database_url, run) == voor
