"""Rapport (R2, Resultaat 1 en 3): schema 8 uit de opgeslagen run en tekenen zonder database.

Risico's: een getal dat niet uit de run komt, een afwijkend advies zonder reden, een
gevoeligheid die ten onrechte als zoneomslag telt, een gestapelde negatieve inkoop, een
verzwegen lacune en een rapport dat bij gelijke invoer anders uitvalt of tekst laat overlopen.
"""

import copy
import shutil
import subprocess
from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, cast
from uuid import uuid4

import pytest
from rapport_fixture import KOERSDATUM, rapportinvoer, run_document

from aimm.analytics._run_input import rekeninvoer
from aimm.analytics.run_contracts import Document
from aimm.analytics.run_output import bereken_run
from aimm.application import rapport, rapport_schema
from aimm.application.rapport_schema import schema8
from aimm.evidence.contracts import (
    ReportingPeriod,
    SnapshotSource,
    SnapshotValue,
)
from aimm.report import render


def _gevoeligheden(invoer: Any) -> list[dict[str, Any]]:
    """De gevoeligheden met hun aannametekst, zoals de volgtabel van p. 2 ze toont."""
    return rapport_schema._gevoeligheden(rapport_schema._context(invoer))


def test_vijf_paginas_en_gelijke_bytes_bij_gelijke_invoer() -> None:
    invoer = rapportinvoer()
    invoer = replace(invoer, security=replace(invoer.security, name="Financieel advies Groep NV"))
    eerste, tweede = render(schema8(invoer)), render(schema8(invoer))
    assert eerste == tweede
    assert eerste.count(b"/Type /Page\n") + eerste.count(b"/Type /Page ") == 5


@pytest.mark.parametrize("buffer", ["0", "1000"])
def test_rapport_komt_met_lange_lacunes_en_toont_blokkadestatus(buffer: str) -> None:
    reden = "Schuldverval is onzeker; de analist gebruikt een expliciete aanname. " * 20
    run = run_document(lacunes=(reden,), buffer=buffer)
    invoer = replace(rapportinvoer(run), aanbeveling=None)
    data = schema8(invoer)
    assert reden in str(data)  # De volledige toelichting blijft in de verdieping.
    if buffer == "0":
        assert cast(Document, run["modelzone"])["status"] == "bruikbaar"
        assert data["cover"]["zones"]["buy"] is not None
    else:
        assert data["cover"]["advice"]["status"] == "geblokkeerd"
        assert data["cover"]["zones"]["note"] == "K(q) geblokkeerd"
    invoer = replace(invoer, security=replace(invoer.security, name="Lange bedrijfsnaam " * 60))
    assert render(schema8(invoer)).startswith(b"%PDF-")


@pytest.mark.parametrize("vak", ["bewijs", "bronnen", "volgtabel", "broncontrole"])
def test_rapport_kort_tekst_ook_binnen_samengestelde_vakken_in(vak: str) -> None:
    data = schema8(rapportinvoer())
    lang = "Een uitgebreide toelichting met herkomst en voorbehoud. " * 100
    if vak == "bewijs":
        data["confidence_page"]["valuation_view"]["evidence"]["lower"] = [
            {"text": lang, "source_refs": []},
            {"text": lang, "source_refs": []},
        ]
    elif vak == "bronnen":
        data["audit_page"]["prepared"]["sources_view"][0]["items"][0]["title"] = lang
    elif vak == "volgtabel":
        for rij in data["business_page"]["price_quality_data"]["watch"]:
            rij["threshold"] = lang
        data["business_page"]["price_quality_data"]["valuation"]["note"] = lang
    else:
        data["source_check_page"] = {
            "kop": "Broncontrole",
            "uitleg": [],
            "aantal": 6,
            "rijen": [
                dict.fromkeys(("post", "waarde", "zekerheid", "herkomst", "afstand", "zone"), lang)
                for _ in range(6)
            ],
        }
    assert render(data).startswith(b"%PDF-")


_VOORBEHOUDEN = tuple(
    f"Voorbehoud bij {onderdeel}: de beschikbare informatie geeft nog geen zekerheid voor de hele "
    "horizon. Een ongunstige ontwikkeling kan de kasstroom en het verwachte rendement verlagen. "
    "De belegger moet dit bij nieuwe bedrijfsinformatie opnieuw beoordelen."
    for onderdeel in (
        "herfinanciering",
        "dividendbeleid",
        "werkkapitaal",
        "leaseverplichtingen",
        "valutakoersen",
        "investeringen",
        "belastingdruk",
        "aandeleninkoop",
    )
)


_LANGE_ZIN = (
    "de onderneming de benodigde financiering niet tijdig kan aantrekken en de omzet achterblijft "
    * 14
    + "bij de verwachting."
)
_REVIEW_VOORBEHOUDEN = {
    "lange_zin": ("De kosten stijgen als " + _LANGE_ZIN,) * 8,
    "afkorting": ("De kosten stijgen bijv. als " + _LANGE_ZIN,) * 8,
}


@pytest.mark.skipif(shutil.which("pdftotext") is None, reason="pdftotext staat in de testimage")
@pytest.mark.parametrize(
    "geval",
    [
        "jpy",
        "voorbehouden",
        "blokkade",
        "volgtabel",
        "ebit_zonder_omzet",
        "zonder_curve",
        "lange_zin",
        "afkorting",
    ],
)
def test_pdf_behoudt_uitkomst_en_afzonderlijke_toelichtingen(  # noqa: PLR0912, PLR0915 — bestaande PDF-keten met vier herstelgevallen
    geval: str, tmp_path: Path
) -> None:
    run = run_document(
        lacunes=_VOORBEHOUDEN if geval == "voorbehouden" else _REVIEW_VOORBEHOUDEN.get(geval, ()),
        buffer="1000" if geval == "blokkade" else "0",
        verkoopmaatstaf="p_fcfe" if geval == "zonder_curve" else None,
        historie=[
            {
                "jaar": "2025",
                "begin": "2025-01-01",
                "einde": "2025-12-31",
                "koers": None,
                "waarden": {"bedrijfsresultaat_ifrs": Decimal(150)},
            }
        ]
        if geval == "ebit_zonder_omzet"
        else None,
    )
    opgelost = cast(Document, run["_opgelost"])
    waarden = cast(Document, opgelost["waarden"])
    herkomst = cast(Document, opgelost["herkomst"])
    if geval == "jpy":
        waarden["p0"] = Decimal(70000)
        opening = cast(Document, waarden["opening"])
        for veld, waarde in opening.items():
            if veld != "aandelen":
                opening[veld] = cast(Decimal, waarde) * 11770
        cast(Document, herkomst["p0"])["valuta"] = "JPY"
        run = bereken_run(
            rekeninvoer({pad: waarde for pad, waarde in waarden.items() if pad != "houdgrens"}),
            opgelost,
        ) | {"_opgelost": opgelost}
    elif geval == "volgtabel":
        extra = cast(Document, opgelost["aanvullend"])
        extra["gevoeligheden"] = [
            {"naam": f"Koopnorm {nummer}", "wijzigingen": {"q": Decimal(q)}}
            for nummer, q in enumerate((".15", ".2", ".3"), 1)
        ]
        for nummer in range(3):
            herkomst[f"gevoeligheden[{nummer}]"] = {"reden": "Hogere koopnorm als gevoeligheid"}
        run = bereken_run(
            rekeninvoer({pad: waarde for pad, waarde in waarden.items() if pad != "houdgrens"}),
            opgelost,
        ) | {"_opgelost": opgelost}
    invoer = replace(rapportinvoer(run), aanbeveling=None, aanbeveling_aanwezig=geval == "blokkade")
    if geval == "ebit_zonder_omzet":
        ebit = _waarde(
            "bedrijfsresultaat_ifrs",
            SnapshotSource(
                "esef", "filing 2025", "ifrs:ProfitLossFromOperatingActivities", Decimal(150)
            ),
        )
        invoer = replace(invoer, snapshot=replace(invoer.snapshot, values=(ebit,)))
    versie = 10 if geval in ("voorbehouden", "lange_zin", "afkorting") else 6
    invoer = replace(invoer, run=replace(invoer.run, calculation_version=versie))
    data = schema8(invoer)
    if geval == "jpy":
        assert data["cover"]["price"] == 70000
        assert data["cover"]["price_tile"]["v0"] == pytest.approx(1070000)
    if geval == "volgtabel":
        assert len(data["business_page"]["price_quality_data"]["watch"]) == 5
    pdf = tmp_path / f"{geval}.pdf"
    pdf.write_bytes(render(data))
    tekst = subprocess.run(  # noqa: S603 — vaste pdftotext-aanroep, alleen eigen proef-PDF
        [cast(str, shutil.which("pdftotext")), "-raw", str(pdf), "-"],
        check=True,
        capture_output=True,
    ).stdout.decode()
    pdf.with_suffix(".txt").write_text(tekst)
    paginas = [" ".join(p.split()) for p in tekst.split("\f")]
    assert "[ontbreekt" not in tekst
    assert "Het bedrijf" in paginas[3]
    if geval == "jpy":
        assert "JPY 70.000,00" in paginas[0] and "V0" in paginas[0]
    elif geval == "voorbehouden":
        for nummer, reden in enumerate(_VOORBEHOUDEN, 1):
            assert f"Voorbehoud {nummer}" in paginas[4]
            assert reden in paginas[4]
        assert "Nog geen kwaliteitsoordeel: de aanbeveling is niet opgesteld." in paginas[4]
    elif geval == "blokkade":
        assert "de aanbeveling bevat hiervoor geen onderbouwing." in paginas[0]
        assert "K(q) geblokkeerd; K(houdgrens) geblokkeerd" in paginas[0]
        assert "geblokkeerd:" not in paginas[0]
        assert "buffertekort" not in paginas[0].split("VOLGMOMENT · M", 1)[1]
        assert "buffertekort" in " ".join(paginas[1:])
    elif geval == "ebit_zonder_omzet":
        assert (
            "Nog geen netto-omzet (2025): niet vastgelegd in het gekoppelde snapshot." in paginas[0]
        )
    elif geval == "zonder_curve":
        assert not data["confidence_page"]["valuation_view"]["curve"]["points"]
        for pad in ("Negatief", "Tegenvaller", "Basis", "Positief"):
            assert f"{pad} 21,0×" in paginas[2]  # noqa: RUF001 — multiple uit de PDF
    elif geval in _REVIEW_VOORBEHOUDEN:
        reden = _REVIEW_VOORBEHOUDEN[geval][0]
        # Vier hele alinea's passen, naast de koppen en uitleg voor de overige vier.
        assert paginas[4].count(reden) >= 4
        assert "De volledige toelichting past niet op deze pagina." in paginas[4]
        assert "De kosten stijgen bijv. …" not in paginas[4]
        assert "slotkoers op of onder €100,00" in paginas[4]
        assert all(f"Voorbehoud {nummer}" in paginas[4] for nummer in range(1, 9))
    else:
        assert "slotkoers tegen K(q) (M)" in paginas[1]
        assert "op of onder €100,00" in paginas[1]
        assert all(f"Koopnorm {nummer}" in paginas[1] for nummer in range(1, 4))


def _waarde(
    concept: str, bron: SnapshotSource, *, op: date | None = None, jaar: int = 2025
) -> SnapshotValue:
    periode = ReportingPeriod("boekjaar", str(jaar), date(jaar, 1, 1), date(jaar, 12, 31))
    eenheid: Any = "bedrag" if op is None else "bedrag_per_aandeel"
    return SnapshotValue(
        concept,
        periode if op is None else None,
        op,
        bron.value,
        eenheid,
        "EUR",
        "bevestigd",
        (bron,),
        False,
    )


def _bronnen(data: dict[str, Any]) -> dict[int, dict[str, Any]]:
    return {b["id"]: b for b in data["sources7"]}


_LEVERING = "0b2f6c1e-5d3a-4e58-9c57-3f1a2b4c5d6e"


def test_onvolledige_run_geeft_een_weigering_met_oorzaak(monkeypatch: pytest.MonkeyPatch) -> None:
    run: Any = run_document()
    # Een fractie onder de precisie van een float blijft een fractie.
    for dag in ("onbekend", "20.5", Decimal("20.0000000000000001")):
        run["_opgelost"]["waarden"]["peildatum"]["dag"] = dag
        with pytest.raises(ValueError, match="peildatum in de run is geen geldige datum"):
            schema8(rapportinvoer(copy.deepcopy(run)))
    run["_opgelost"]["waarden"]["peildatum"]["dag"] = KOERSDATUM.day
    assert schema8(rapportinvoer(copy.deepcopy(run)))["as_of"] == KOERSDATUM.isoformat()
    del run["_opgelost"]["waarden"]["peildatum"]["dag"]
    with pytest.raises(ValueError, match="peildatum"):
        schema8(rapportinvoer(run))
    # Elk ander ontbrekend veld wordt in de use-case een weigering (409) met de oorzaak.
    monkeypatch.setattr(rapport, "_lees", lambda *_: None)

    def ontbreekt(_: object) -> None:
        raise KeyError("houdgrens")

    monkeypatch.setattr(rapport, "schema8", ontbreekt)
    with pytest.raises(rapport.RapportGeweigerdError, match="'houdgrens' ontbreekt"):
        rapport.rapport_pdf(lambda: None, uuid4(), uuid4())  # type: ignore[arg-type, return-value]


# Rapport-kasblokken: p. 3 skilltegels en p. 4 kasbrug en kasbuffer uit opgeslagen runvelden.


# ----------------------------------------------------------------- rapport-lacunes


# ----------------------------------------------------------------- rapport-voorpagina
