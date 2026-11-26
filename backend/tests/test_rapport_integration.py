"""Rapportdownload van een analyse (R2, Resultaat 4) tegen PostgreSQL.

Risico's: een PDF zonder toegang of bij het verkeerde effect, een PDF bij een oudere
rekenversie of zonder onderbouwd advies, en een leespad dat schrijft of een webrequest doet.
"""

import io
import json
import re
import shutil
import socket
import subprocess
import sys
from dataclasses import replace
from pathlib import Path
from typing import NoReturn
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from test_keuze_snapshot_integration import client, runtime
from test_rapport import vier_boekjaren
from test_runopslag_integration import Analyse, _aannames, _nieuwe_run, _rij, _snapshot, analyse
from test_security_delete_integration import _execute
from test_security_identity import ASML
from test_waarneming_integration import _HEADERS, _cli, _scalar, _security, _upload

from aimm.application import rapport
from aimm.application.bootstrap import Runtime

__all__ = ("analyse", "client", "runtime")

pytestmark = pytest.mark.integration

_ADVIES = {
    "uitkomst": "HOUDEN",
    "these": "Proef: aanhouden tot de marge herstelt.",
    "dragende_aannames": ["EBIT-marge 10%"],
    "tegenbewijs": "Een marge onder 8% ontkracht de these.",
    "auteur": "Integratieproef",
}


def _pdf_tekst(pdf: bytes, tmp_path: Path, modus: str = "-layout") -> list[str]:
    """De tekst per pagina via pdftotext (poppler, in de backendimage)."""
    pdftotext = shutil.which("pdftotext")
    if pdftotext is None:
        pytest.skip("pdftotext ontbreekt")
    pad = tmp_path / "rapport.pdf"
    pad.write_bytes(pdf)
    uitvoer = subprocess.run(  # noqa: S603 — vaste opdracht op een eigen bestand
        [pdftotext, modus, str(pad), "-"], capture_output=True, check=True, text=True
    ).stdout
    return uitvoer.split("\f")[:-1]


def _vier_boekjaren_in_de_download(
    client: TestClient, pad: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Vier boekjaren waarin ESEF en EODHD omzet en EBIT bevestigen: vijf pagina's, en elke
    bronmarkering op p. 4 leidt op p. 5 naar de vindplaats van die waarde."""
    lees = rapport._lees  # alleen het snapshot krijgt de proefwaarden
    waarden = vier_boekjaren()

    def met_vier_boekjaren(*args: object) -> object:
        gelezen = lees(*args)  # type: ignore[arg-type]
        snapshot = replace(gelezen.snapshot, values=gelezen.snapshot.values + waarden)
        return replace(gelezen, snapshot=snapshot)

    monkeypatch.setattr(rapport, "_lees", met_vier_boekjaren)
    respons = client.get(pad, headers=_HEADERS)
    monkeypatch.undo()
    assert respons.status_code == 200, respons.text
    paginas = [" ".join(p.split()) for p in _pdf_tekst(respons.content, tmp_path, "-raw")]
    assert len(paginas) == 5
    # P. 4 in kolommen: boekjaar, bronnen van de omzet, bronnen van de EBIT.
    p4 = _pdf_tekst(respons.content, tmp_path)[3]
    verwacht = {
        (w.period.label, w.concept): {b.source_path for b in w.sources}
        for w in waarden
        if w.period is not None
    }
    rijen = re.findall(r"(?m)^\s*(20\d\d)\s{2,}((?:\[\d+\] ?)+)\s{2,}((?:\[\d+\] ?)+)$", p4)
    assert [jaar for jaar, _, _ in rijen] == ["2022", "2023", "2024", "2025"]
    for jaar, omzet, ebit in rijen:
        for begrip, cel in (("netto_omzet", omzet), ("bedrijfsresultaat_ifrs", ebit)):
            plaatsen = set()
            for nummer in re.findall(r"\[(\d+)\]", cel):
                regel = re.search(rf"\[{nummer}\] (?:ESEF|EODHD) · [^·]+ · ([^·]+?) · ", paginas[4])
                assert regel is not None, (nummer, paginas[4])
                plaatsen.add(regel[1])
            assert plaatsen == verwacht[(jaar, begrip)]


def test_rapport_toegang_weigeringen_en_pdf(  # noqa: PLR0913, PLR0915, PLR0917 — één keten
    runtime: Runtime,
    client: TestClient,
    analyse: Analyse,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    test_database_url: str,
    tmp_path: Path,
) -> None:
    effect = _security(runtime)
    ander = _security(runtime, ASML)
    run = _nieuwe_run(analyse, _snapshot(runtime, effect), effect, _aannames())
    andere_run = _nieuwe_run(analyse, _snapshot(runtime, ander), ander, _aannames())
    document = _upload(client, effect)
    pad = f"/api/v1/securities/{effect}/analyses/{run}/rapport.pdf"

    def advies(run_id: str = run, **velden: object) -> None:
        monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(_ADVIES | velden)))
        status, _, fout = _cli(runtime, capsys, "aanbeveling", "vastleggen", run_id)
        assert status == 0, fout

    def weigering(pad: str = pad) -> str:
        respons = client.get(pad, headers=_HEADERS)
        assert respons.status_code == 409, respons.text
        assert respons.headers["content-type"].startswith("application/json")
        return str(respons.json()["detail"])

    onderbouwing = {
        "risico": {
            "tekst": "Prijsdruk raakt de marge.",
            "bronnen": [{"document_id": document, "positie": 2}],
        }
    }

    assert client.get(pad).status_code == 401
    for fout in (
        f"/api/v1/securities/{uuid4()}/analyses/{run}/rapport.pdf",
        f"/api/v1/securities/{effect}/analyses/{uuid4()}/rapport.pdf",
        f"/api/v1/securities/{effect}/analyses/{andere_run}/rapport.pdf",
    ):
        respons = client.get(fout, headers=_HEADERS)
        assert respons.status_code == 404 and b"%PDF" not in respons.content
    assert "geen aanbeveling" in weigering()
    advies(onderbouwing=onderbouwing)
    advies(onderbouwing={})
    assert "geen onderbouwing" in weigering()
    advies()
    assert "geen onderbouwing" in weigering()

    advies(these="Lang. " * 330, onderbouwing=onderbouwing)
    assert "past niet" in weigering()

    advies(onderbouwing=onderbouwing)
    rij_voor = _rij(test_database_url, run)
    aantallen = (
        "SELECT array[(SELECT count(*) FROM equity_intelligence.recommendations), "
        "(SELECT count(*) FROM evidence.citations), (SELECT count(*) FROM analytics.runs)]"
    )
    tellingen = _scalar(test_database_url, aantallen)

    def geen_netwerk(*_: object, **__: object) -> NoReturn:
        raise AssertionError("netwerk geopend")

    monkeypatch.setattr(socket, "getaddrinfo", geen_netwerk)
    eerste = client.get(pad, headers=_HEADERS)
    tweede = client.get(pad, headers=_HEADERS)
    monkeypatch.undo()

    assert eerste.status_code == 200, eerste.text
    assert eerste.headers["content-type"] == "application/pdf"
    assert eerste.content.startswith(b"%PDF") and eerste.content == tweede.content
    assert eerste.content.count(b"/Type /Page\n") + eerste.content.count(b"/Type /Page ") >= 5
    assert _rij(test_database_url, run) == rij_voor
    assert _scalar(test_database_url, aantallen) == tellingen
    paginas = _pdf_tekst(eerste.content, tmp_path)
    assert len(paginas) == 5
    assert "feit" in paginas[0] and "model" in paginas[0] and "oordeel" in paginas[0]
    assert "positie onbekend" in paginas[0]
    assert "Prijsdruk raakt de marge." in "".join(paginas)
    assert "passage 2" in paginas[4] and "publicatiedatum onbekend" in paginas[4]

    _vier_boekjaren_in_de_download(client, pad, monkeypatch, tmp_path)

    # Een ongeldige opgeslagen peildatum, ook een dag met een fractie: 409 met de oorzaak,
    # geen PDF.
    for dag in ('"onbekend"', '"20.5"'):
        _execute(
            test_database_url,
            "UPDATE analytics.runs SET resolved_input = jsonb_set(resolved_input, "  # noqa: S608
            f"'{{waarden,peildatum,dag}}', '{dag}') WHERE id = '{run}'",
        )
        respons = client.get(pad, headers=_HEADERS)
        assert respons.status_code == 409 and b"%PDF" not in respons.content, respons.text
        assert "peildatum in de run is geen geldige datum" in respons.json()["detail"]

    _execute(
        test_database_url,
        f"UPDATE analytics.runs SET calculation_version = 4 WHERE id = '{run}'",  # noqa: S608
    )
    assert "Rekenversie 4" in weigering()
