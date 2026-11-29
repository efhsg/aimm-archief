"""Opslag, herhaling en de HTTP/PDF-keten van het v8-raster."""

# ruff: noqa: S608, RUF001 — UUID-gevalideerde proefqueries en Nederlandse typografie

import copy
import re
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from test_keuze_snapshot_integration import client, runtime
from test_rapport_integration import _pdf_tekst
from test_runopslag_integration import Analyse, _aannames, _nieuwe_run, _rij, _snapshot, analyse
from test_security_delete_integration import _execute
from test_waarneming_integration import _HEADERS, _security

from aimm.application import rapport
from aimm.application.bootstrap import Runtime
from aimm.application.rapport_schema import schema8

__all__ = ("analyse", "client", "runtime")
pytestmark = pytest.mark.integration
D = Decimal


@pytest.mark.parametrize("valuta", ["EUR", "USD"])
def test_raster_opslag_http_en_oude_run(  # noqa: PLR0913, PLR0915, PLR0917 — één ketenproef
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
    assert gelezen.run.calculation_version == 8
    cellen = uitvoer["gevoeligheidsraster"]["cellen"]
    assert len(cellen) == 25
    assert cellen[12]["irr"] == uitvoer["gewogen"]["irr"]
    assert cellen[12]["modelzone"] == uitvoer["modelzone"]
    assert uitvoer["omslaggewicht"]["status"] == "geen omslag"
    data = schema8(gelezen)
    respons = client.get(pad, headers=_HEADERS)
    assert respons.status_code == 200, respons.text
    paginas = _pdf_tekst(respons.content, tmp_path, "-raw")
    p = " ".join(paginas[-1].split())
    view = data["sensitivity_page"]
    assert "Waar rust het advies op?" in p
    assert len(paginas) == 6
    for veld in ("vergelijking", "rendement", "omslaggewicht"):
        assert view[veld] in p
    assert "niet van toepassing: Geen k_e-zoekinterval opgegeven." in p
    assert ("$" if valuta == "USD" else "€") in view["vergelijking"]
    cel = cellen[24]
    irr = f"{D(cel['irr']['waarde']) * 100:.1f}%".replace(".", ",").replace("-", "−")
    assert cel["modelzone"]["waarde"] + " · " + irr in p
    assert view["rijen"][4]["fcfe"] in p
    assert view["redenen"] in p and "FCFE van jaar H niet positief" in p
    refs = re.findall(r"\[(\d+)\]", view["bronnen"])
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
    assert len(vervolgpaginas) > 6
    assert "Waar rust het advies op?" in vervolgpaginas[-1]
    assert all("Kasbuffer" in p for p in vervolgpaginas[5:-1])
    assert _rij(test_database_url, run) == voor

    # Historisch proefrecord: geen herberekening en geen raster op de PDF-route.
    _execute(
        test_database_url,
        f"""UPDATE analytics.runs SET calculation_version = 6,
        output = output - 'gevoeligheidsraster' - 'omslaggewicht' WHERE id = '{UUID(run)}'""",
    )
    oud = _rij(test_database_url, run)
    status, _, fouttekst = analyse("herhaal", run)
    assert status == 1 and "Opgeslagen rekenversie 6" in fouttekst
    assert "huidige rekenversie 8" in fouttekst
    oud_pdf = client.get(pad, headers=_HEADERS)
    assert oud_pdf.status_code == 200
    oud_paginas = _pdf_tekst(oud_pdf.content, tmp_path)
    assert len(oud_paginas) == 5 and "Waar rust het advies op?" not in "".join(oud_paginas)
    assert _rij(test_database_url, run) == oud
