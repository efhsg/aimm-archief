"""Rapport (R2, Resultaat 1 en 3): schema 8 uit de opgeslagen run en tekenen zonder database.

Risico's: een getal dat niet uit de run komt, een afwijkend advies zonder reden, een
gevoeligheid die ten onrechte als zoneomslag telt, een gestapelde negatieve inkoop, een
verzwegen lacune en een rapport dat bij gelijke invoer anders uitvalt of tekst laat overlopen.
"""

import copy
import re
import shutil
import subprocess
from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Literal, cast
from uuid import uuid4

import pytest
from rapport_fixture import ADVIESTEKSTEN, KOERSDATUM, rapportinvoer, run_document
from test_eerste_analyse import (
    ALTERNATIEFBRON,
    KASBRUGVERKLARING,
    ahold_rapportproef,
    basislijnproef,
    kasbrug5045,
    rapportantwoorden,
    rapportproef,
)

from aimm.analytics._run_input import rekeninvoer
from aimm.analytics.contracts import Voorbehoud
from aimm.analytics.run_contracts import Document, Json
from aimm.analytics.run_output import bereken_run
from aimm.application import rapport, rapport_schema
from aimm.application.aanbeveling_contracts import Aanbevelingsopdracht
from aimm.application.rapport_schema import schema8
from aimm.equity_intelligence.contracts import Onderbouwingsregel
from aimm.report import cover, render
from aimm.report.canvas import Drawing, fit_paragraph


def _gevoeligheden(invoer: Any) -> list[dict[str, Any]]:
    """De gevoeligheden met hun aannametekst, zoals de volgtabel van p. 2 ze toont."""
    return rapport_schema._gevoeligheden(rapport_schema._context(invoer))


def test_vijf_paginas_en_gelijke_bytes_bij_gelijke_invoer() -> None:
    invoer = rapportinvoer()
    invoer = replace(invoer, security=replace(invoer.security, name="Financieel advies Groep NV"))
    eerste, tweede = render(schema8(invoer)), render(schema8(invoer))
    assert eerste == tweede
    assert eerste.count(b"/Type /Page\n") + eerste.count(b"/Type /Page ") == 5


@pytest.mark.parametrize("economisch", [False, True])
def test_rapport_behoudt_verkoop_zonder_multiple(economisch: bool) -> None:
    run = run_document()
    opgelost = cast(Document, run["_opgelost"])
    waarden = cast(Document, opgelost["waarden"])
    if economisch:
        for scenario in cast(list[Document], waarden["scenarios"]):
            scenario["verkoopaanname"] = {"naam": "Economische waarde"}
        run = bereken_run(
            rekeninvoer({pad: waarde for pad, waarde in waarden.items() if pad != "houdgrens"}),
            opgelost,
        ) | {"_opgelost": opgelost}
    invoer = rapportinvoer(run)
    data = schema8(invoer)
    assert "Keuze:" not in str(data)
    for scenario in cast(list[Document], invoer.run.uitvoer["scenarios"]):
        verkoop = cast(Document, scenario["verkoopaanname"])
        assert ("bedrag_per_aandeel" in verkoop) is (not economisch)
        assert cast(Document, scenario["gekozen_verkoop"])["status"] == "bruikbaar"
    pdf = render(data)
    assert pdf.startswith(b"%PDF-") and pdf == render(schema8(invoer))


@pytest.mark.skipif(shutil.which("pdftotext") is None, reason="pdftotext staat in de testimage")
@pytest.mark.parametrize("alleen_netto", [False, True])
def test_pdf_behoudt_dividend_en_vindplaats_kasbasis_van_eerste_analyse(
    alleen_netto: bool, tmp_path: Path
) -> None:
    env, data = rapportproef(alleen_netto=alleen_netto)
    env.uitvoer = rapportantwoorden(data)
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    rapportdata = schema8(
        replace(rapportinvoer(), run=env.runs[-1], snapshot=env.snapshot, aanbeveling=None)
    )
    pdf = tmp_path / "eerste-analyse.pdf"
    pdf.write_bytes(render(rapportdata))
    tekst = subprocess.run(  # noqa: S603 — vaste pdftotext-aanroep op eigen PDF
        [cast(str, shutil.which("pdftotext")), "-raw", str(pdf), "-"],
        check=True,
        capture_output=True,
    ).stdout.decode()
    pdf.with_suffix(".txt").write_text(tekst)
    paginas = [" ".join(p.split()) for p in tekst.split("\f")]
    assert "Terug aan aandeelhouders" in paginas[0] and "2025" in paginas[0]
    assert "dividend" in paginas[0] and "betaald €1.045.000.123,45" in paginas[0]
    assert all(f"[{ref}]" in paginas[0] for ref in rapportdata["cover"]["payout"]["source_refs"])
    assert "Proefjaarverslag p. 10" in paginas[4]
    assert "Leaseaflossing" in paginas[3]
    if alleen_netto:
        # Spec 32: het voorbehoud staat één keer, op p. 5, niet bij de uitkering.
        assert "alleen netto-inkoop" in paginas[4] and "Bruto-inkoop open" not in paginas[0]
    else:
        assert "aansluitend" in paginas[3]


@pytest.mark.skipif(shutil.which("pdftotext") is None, reason="pdftotext staat in de testimage")
def test_pdf_toont_jaardividend_lange_kasbrug_en_leesbare_alternatiefbron(tmp_path: Path) -> None:
    env, data = ahold_rapportproef()
    env.uitvoer = rapportantwoorden(data)
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    run = env.runs[-1]
    rendement = cast(Document, cast(Document, run.uitvoer["uitkeringsrendement"])["dividend"])
    assert rendement["status"] == "niet van toepassing"
    assert "uiterlijk op de koersdatum" in str(rendement["redenen"])
    rapportdata = schema8(
        replace(rapportinvoer(), run=run, snapshot=env.snapshot, aanbeveling=None)
    )
    assert rapportdata["cover"]["payout"]["dividend"] is None
    assert rapportdata["cover"]["payout"]["dividend_paid_label"] == "€1.070.000.000,00"
    pdf = tmp_path / "rapport-jaar-en-koersdatum.pdf"
    pdf.write_bytes(render(rapportdata))
    tekst = subprocess.run(  # noqa: S603 — vaste pdftotext-aanroep op eigen PDF
        [cast(str, shutil.which("pdftotext")), "-raw", str(pdf), "-"],
        check=True,
        capture_output=True,
    ).stdout.decode()
    pdf.with_suffix(".txt").write_text(tekst)
    paginas = [" ".join(p.split()) for p in tekst.split("\f")]
    assert "betaald €1.070.000.000,00 over 2025" in paginas[0]
    assert "Bruto-inkoop open" in paginas[4] and "Bruto-inkoop open" not in paginas[0]
    for pagina in paginas[:3]:
        assert "EV/EBITDA" in pagina
        for label in ("neg 5,5", "tegen 5,9", "basis 6,2", "pos 6,8"):
            assert label in pagina
    assert KASBRUGVERKLARING in paginas[3]
    assert KASBRUGVERKLARING in paginas[4] and ALTERNATIEFBRON in paginas[4]
    bronnen = {bron["place"]: bron["id"] for bron in rapportdata["sources7"] if bron.get("place")}
    assert f"[{bronnen[KASBRUGVERKLARING]}]" in paginas[3]
    assert f"[{bronnen[KASBRUGVERKLARING]}]" in paginas[4]
    assert f"[{bronnen[ALTERNATIEFBRON]}]" in paginas[4]


@pytest.mark.skipif(shutil.which("pdftotext") is None, reason="pdftotext staat in de testimage")
def test_pdf_kasbrug5045_toont_berekend_verschil_en_geen_onjuiste_verklaring(
    tmp_path: Path,
) -> None:
    env, data = kasbrug5045()
    env.uitvoer = [data]
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    rapportdata = schema8(
        replace(rapportinvoer(), run=env.runs[-1], snapshot=env.snapshot, aanbeveling=None)
    )
    pdf = tmp_path / "kasbrug5045.pdf"
    pdf.write_bytes(render(rapportdata))
    tekst = subprocess.run(  # noqa: S603 — vaste pdftotext-aanroep op eigen PDF
        [cast(str, shutil.which("pdftotext")), "-raw", str(pdf), "-"],
        check=True,
        capture_output=True,
    ).stdout.decode()
    pdf.with_suffix(".txt").write_text(tekst)
    pagina4 = " ".join(tekst.split("\f")[3].split())
    assert "afwijkend" in pagina4 and "onverklaard" in pagina4
    assert "Gerealiseerd €2.220.000.000,00" in pagina4
    assert "Basis J1 €1.300.000.000,00" in pagina4
    assert "Verschil \N{MINUS SIGN}€920.000.000,00" in pagina4
    assert str(cast(Document, data["kasbrugafwijking"])["reden"]) not in tekst


@pytest.mark.skipif(shutil.which("pdftotext") is None, reason="pdftotext staat in de testimage")
@pytest.mark.parametrize("volgt_modelzone", [True, False])
@pytest.mark.parametrize("lange_uitkeringsreden", [False, True])
def test_pdf_toont_drie_adviesonderbouwingen_op_pagina1(
    volgt_modelzone: bool, lange_uitkeringsreden: bool, tmp_path: Path
) -> None:
    invoer = rapportinvoer()
    assert invoer.aanbeveling is not None
    zone = cast(Document, invoer.run.uitvoer["modelzone"])["waarde"]
    advies = zone if volgt_modelzone else "HOUDEN" if zone != "HOUDEN" else "VERKOPEN"
    bronnen = invoer.aanbeveling.onderbouwing[0].bronnen
    aanbeveling = replace(
        invoer.aanbeveling,
        uitkomst=cast(Any, advies),
        onderbouwing=tuple(
            Onderbouwingsregel(cast(Any, veld), tekst, bronnen)
            for veld, tekst in ADVIESTEKSTEN.items()
        ),
    )
    invoer = replace(invoer, aanbeveling=aanbeveling)
    rapportdata = schema8(invoer)
    if lange_uitkeringsreden:
        rapportdata["cover"]["payout"].update(
            total=None,
            total_label=None,
            reason="Totaaluitkeringsrendement ontbreekt: bruto-inkoop is niet onderbouwd. "
            + "Bronjaar 2025: alleen netto-inkoop beschikbaar, uitgifte niet vastgesteld. " * 24,
        )
    pdf = tmp_path / "adviesonderbouwing.pdf"
    pdf.write_bytes(render(rapportdata))
    pdftotext = shutil.which("pdftotext")
    assert pdftotext is not None
    tekst = subprocess.run(  # noqa: S603 — vaste pdftotext-aanroep op eigen PDF
        [pdftotext, "-raw", str(pdf), "-"], check=True, capture_output=True
    ).stdout.decode()
    pdf.with_suffix(".txt").write_text(tekst)
    paginas = [" ".join(p.split()) for p in tekst.split("\f")]
    assert "ADVIES · O" in paginas[0]
    for veld, inhoud in ADVIESTEKSTEN.items():
        kop, _, toelichting = inhoud.partition(": ")
        assert kop in paginas[0] and toelichting in paginas[0], veld
        if veld in ("kans", "risico"):
            assert toelichting in paginas[2], veld
    print(
        f"volgt_modelzone={volgt_modelzone}: drie volledige toelichtingen op p.1; "
        "kans en risico op p.3."
    )


@pytest.mark.parametrize("buffer", ["0", "1000"])
def test_rapport_komt_met_lange_lacunes_en_toont_blokkadestatus(buffer: str) -> None:
    reden = "Schuldverval is onzeker; de analist gebruikt een expliciete aanname. " * 20
    bron = "Jaarverslag 2025, toelichting 21 over schuldverval en herfinanciering " * 3
    run = run_document(lacunes=(Voorbehoud(tekst=reden, bron=bron),), buffer=buffer)
    invoer = replace(rapportinvoer(run), aanbeveling=None)
    data = schema8(invoer)
    # Spec 32: p. 5 kort tekst op 200 en bron op 80 tekens af; Analyse houdt de volledige tekst.
    regel = data["audit_page"]["prepared"]["reservations"][0]
    tekst, _, vindplaats = regel.removeprefix("1. ").partition(" — ")
    assert len(tekst) == 200 and tekst.endswith("…") and reden.startswith(tekst[:-1])
    assert len(vindplaats) == 80 and vindplaats.endswith("…")
    assert data["audit_page"]["prepared"]["reservations_more"] is None
    assert reden not in str(data)
    if buffer == "0":
        assert cast(Document, run["modelzone"])["status"] == "bruikbaar"
        assert data["cover"]["zones"]["buy"] is not None
    else:
        assert data["cover"]["advice"]["status"] == "geblokkeerd"
        assert data["cover"]["zones"]["note"] == "K(q) geblokkeerd"
    invoer = replace(invoer, security=replace(invoer.security, name="Lange bedrijfsnaam " * 60))
    assert render(schema8(invoer)).startswith(b"%PDF-")


@pytest.mark.parametrize("per_alternatief", [2, 8])
def test_p5_houdt_ruimte_voor_acht_voorbehouden_bij_tien_alternatieven(  # noqa: PLR0915 — één rapportproef
    per_alternatief: int, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R1-F3: tien geldige alternatieven met samen twintig of tachtig eigen vindplaatsen van
    circa 80 tekens en acht voorbehouden op beide tekenlimieten, via rekenkern en
    rapportschema. P. 5 houdt alternatieven en alle acht voorbehouden met bron; bronnen die
    niet passen, lopen met hun bronnummer door op zoveel vervolgpagina's als nodig, met een
    verwijzing vanaf p. 5; daarna volgen oordelen, volgmoment en begrippen. Voorheen gaf dit
    'inhoud past niet op pagina' (HTTP 409 bij Rapport maken)."""
    lacunes = tuple(
        Voorbehoud(
            tekst=f"Voorbehoud {n} bij herfinanciering en dividendbeleid: " * 8,
            bron="Jaarverslag 2025, p. 112, toelichting 21 over leningen en convenanten " * 2,
        )
        for n in range(1, 9)
    )
    run = run_document(lacunes=lacunes)
    opgelost = cast(Document, run["_opgelost"])
    waarden = cast(Document, opgelost["waarden"])
    vindplaatsen = [
        f"DSTA, Nederlandse staatsobligatie 20{30 + i}, prospectus pagina {j + 1}, "
        "rendement tot aflossing"
        for i in range(10)
        for j in range(per_alternatief)
    ]
    aantal = 10 * per_alternatief
    assert len(set(vindplaatsen)) == aantal and all(70 <= len(v) <= 85 for v in vindplaatsen)
    cast(Document, opgelost["aanvullend"])["alternatieven"] = {
        "beleggersvaluta": "EUR",
        "rijen": [
            {
                "label": f"Staatsobligatie 20{30 + i}",
                "role": "index",
                "return_kind": "cashflow_expected",
                "annual_return": Decimal("0.03") + Decimal(i) / 1000,
                "currency": "EUR",
                "as_of": KOERSDATUM.isoformat(),
                "source_refs": cast(
                    Json, vindplaatsen[per_alternatief * i : per_alternatief * (i + 1)]
                ),
                "comparison": {"horizon_years": 1, "costs": "before", "tax": "before"},
            }
            for i in range(10)
        ],
    }
    run = bereken_run(
        rekeninvoer({pad: waarde for pad, waarde in waarden.items() if pad != "houdgrens"}),
        opgelost,
    ) | {"_opgelost": opgelost}
    data = schema8(replace(rapportinvoer(run), aanbeveling=None))
    view = data["audit_page"]["prepared"]
    assert len(view["rows"]) == 11 and all(r["kind"] == "point" for r in view["rows"][1:])
    assert sum(1 for bron in view["sources_view"] if bron.get("volledig")) == aantal
    assert len(view["reservations"]) == 8
    assert all(len(regel) > 280 for regel in view["reservations"])  # beide limieten benut
    getekend: list[tuple[int, int, str, float]] = []
    tekenen = Drawing.text

    def opnemen(self: Drawing, content: Any, left: float, top: float, *a: Any, **k: Any) -> float:
        hoogte = tekenen(self, content, left, top, *a, **k)
        if not k.get("measure"):
            pagina = self.canvas.getPageNumber()
            getekend.append((id(self.canvas), pagina, str(content), top + hoogte))
        return hoogte

    monkeypatch.setattr(Drawing, "text", opnemen)
    pdf = render(data)
    monkeypatch.undo()
    # Het echte canvas is het enige met meer dan vijf pagina's; kladcanvassen hebben er één.
    echt = max({c for c, *_ in getekend}, key=lambda c: max(p for cc, p, *_ in getekend if cc == c))
    paginas_getekend = [(p, tekst, onder) for c, p, tekst, onder in getekend if c == echt]
    p5 = [(tekst, onder) for p, tekst, onder in paginas_getekend if p == 5]
    for regel in view["reservations"]:
        assert any(tekst == regel and onder <= 827 for tekst, onder in p5), regel
    assert not any("past niet op deze pagina" in tekst for tekst, _ in p5)
    ids = {
        item["title"]: item["id"]
        for bron in view["sources_view"]
        if bron.get("volledig")
        for item in bron["items"]
    }
    assert set(ids) == set(vindplaatsen)
    vervolg = [(p, tekst) for p, tekst, _ in paginas_getekend if p > 5]
    assert any("vervolg van p. 5" in tekst for _, tekst in vervolg)
    # Oordelen, volgmoment en begrippen blijven, volledig, op de laatste vervolgpagina.
    laatste = max(p for p, _ in vervolg)
    slot = " ".join(tekst for p, tekst in vervolg if p == laatste)
    assert "Begrippen" in slot and all(r["name"] in slot for r in view["risks"])
    assert "past niet op deze pagina" not in slot
    verwijzing = next(t for t, _ in p5 if "lopen door na p. 5" in t)
    verwezen = {
        nummer
        for begin, eind in re.findall(r"\[(\d+)\](?:–\[(\d+)\])?", verwijzing)  # noqa: RUF001
        for nummer in range(int(begin), int(eind or begin) + 1)
    }
    for vindplaats, nummer in ids.items():
        label = f"F [{nummer}] {vindplaats}"
        op_p5 = any(tekst == label for tekst, _ in p5)
        op_vervolg = any(tekst == label for _, tekst in vervolg)
        assert op_p5 != op_vervolg, label  # precies één keer, met eigen bronnummer
        if op_vervolg:
            assert nummer in verwezen, (nummer, verwijzing)
    assert pdf.startswith(b"%PDF-")
    if shutil.which("pdftotext") is None:
        return
    bestand = tmp_path / "tien-alternatieven.pdf"
    bestand.write_bytes(pdf)
    tekst = subprocess.run(  # noqa: S603 — vaste pdftotext-aanroep, alleen eigen proef-PDF
        [cast(str, shutil.which("pdftotext")), "-raw", str(bestand), "-"],
        check=True,
        capture_output=True,
    ).stdout.decode()
    paginas = [" ".join(p.split()) for p in tekst.split("\f")]
    for regel in view["reservations"]:
        assert " ".join(regel.split()) in paginas[4]
    assert "past niet op deze pagina" not in paginas[4]
    assert all(v in " ".join(paginas[4:]) for v in vindplaatsen)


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
    Voorbehoud(
        tekst=f"Voorbehoud bij {onderdeel}: de beschikbare informatie geeft nog geen zekerheid "
        "voor de hele horizon. Een ongunstige ontwikkeling kan de kasstroom verlagen.",
        bron=f"Jaarverslag 2025, p. {nummer}",
    )
    for nummer, onderdeel in enumerate(
        (
            "herfinanciering",
            "dividendbeleid",
            "werkkapitaal",
            "leaseverplichtingen",
            "valutakoersen",
            "investeringen",
            "belastingdruk",
            "aandeleninkoop",
            "pensioenen",
        ),
        1,
    )
)


@pytest.mark.skipif(shutil.which("pdftotext") is None, reason="pdftotext staat in de testimage")
@pytest.mark.parametrize(
    "geval",
    [
        "jpy",
        "voorbehouden",
        "blokkade",
        "volgtabel",
        "zonder_curve",
    ],
)
def test_pdf_behoudt_uitkomst_en_afzonderlijke_toelichtingen(  # noqa: PLR0912, PLR0915 — bestaande PDF-keten met v6-invarianten
    geval: str, tmp_path: Path
) -> None:
    run = run_document(
        lacunes=_VOORBEHOUDEN if geval == "voorbehouden" else (),
        buffer="1000" if geval == "blokkade" else "0",
        verkoopmaatstaf="p_fcfe" if geval == "zonder_curve" else None,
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
    versie = 10 if geval == "voorbehouden" else 6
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
        # Spec 32: één lijst van hooguit acht, met bron; de rest staat in Analyse.
        assert "VERANTWOORDING · Voorbehouden" in paginas[4]
        for nummer, item in enumerate(_VOORBEHOUDEN[:8], 1):
            assert f"{nummer}. {item.tekst} — {item.bron}" in paginas[4]
        assert _VOORBEHOUDEN[8].tekst not in paginas[4]
        assert "en 1 meer in Analyse" in paginas[4]
        assert "past niet op deze pagina" not in paginas[4]
        assert "Voorbehoud bij" not in " ".join(paginas[:4])
        assert "Nog geen kwaliteitsoordeel: de aanbeveling is niet opgesteld." in paginas[4]
    elif geval == "blokkade":
        assert "de aanbeveling bevat hiervoor geen onderbouwing." in paginas[0]
        assert "K(q) geblokkeerd; K(houdgrens) geblokkeerd" in paginas[0]
        assert "geblokkeerd:" not in paginas[0]
        assert "buffertekort" not in paginas[0].split("VOLGMOMENT · M", 1)[1]
        assert "buffertekort" in " ".join(paginas[1:])
    elif geval == "zonder_curve":
        assert not data["confidence_page"]["valuation_view"]["curve"]["points"]
        for pad in ("Negatief", "Tegenvaller", "Basis", "Positief"):
            assert f"{pad} 21,0×" in paginas[2]  # noqa: RUF001 — multiple uit de PDF
    else:
        assert "slotkoers tegen K(q) (M)" in paginas[1]
        assert "op of onder €100,00" in paginas[1]
        assert all(f"Koopnorm {nummer}" in paginas[1] for nummer in range(1, 4))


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


def test_fy_basislijn_via_testprovider_tot_scenarios_en_kasbrug_in_pdf(tmp_path: Path) -> None:
    env, data = basislijnproef()
    for scenario in cast(list[Document], data["scenarios"]):
        for jaar in cast(list[Document], cast(Document, scenario["waarde"])["jaren"]):
            jaar.update(
                omzetgroei=0,
                ebitmarge=Decimal(3542000000) / Decimal(92352000000),
                capexratio=Decimal(2564000000) / Decimal(92352000000),
                cashcorrectie=0,
                sbc={},
                sbc_ratio=Decimal(70000000) / Decimal(92352000000),
                nieuwe_schuld=0,
                aflossing=0,
            )
            assert "leaseaflossingsratio" not in jaar and "overige_nietkas" not in jaar
    data["historische_kasbasis"] = {
        "waarde": {
            "2025": {
                "leasebetalingen_buiten_cfo": True,
                "vindplaats": "Proefjaarverslag 2025, p. 10",
            }
        },
        "reden": "Proefjaarverslag 2025, p. 10: rente en leasebetalingen buiten CFO.",
    }
    data["kasbrugafwijking"] = {
        "waarde": True,
        "reden": (
            "Proefjaarverslag 2025, p. 10: basis-J1 normaliseert € 163 mln "
            "werkkapitaalinstroom en behandelt € 70 mln SBC als cashbeloning. "
            "Zonder nieuwe nettoschuld is € 1,987 mrd tegenover € 2,220 mrd verklaard."
        ),
    }
    env.uitvoer = rapportantwoorden(data)
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    run = env.runs[-1]
    assert run.calculation_version == 12
    toets = cast(dict[str, Any], run.uitvoer["kasbrugtoets"])
    assert toets["basis_j1"] == pytest.approx(Decimal(1987000000), rel=Decimal(".005"))
    assert toets["gerealiseerd"]["waarde"] == 2220000000
    assert toets["duiding"] == "verklaard"
    assert len(toets["rijen"]) == 6 and toets["rijen"][-1]["naam"] == "Leaseaflossing"
    for kolom, totaal in (
        ("gerealiseerd", toets["gerealiseerd"]["waarde"]),
        ("basis_j1", toets["basis_j1"]),
        ("verschil", toets["verschil"]),
    ):
        assert sum(r[kolom] for r in toets["rijen"]) == pytest.approx(totaal, rel=Decimal("1e-8"))
    scenarios = cast(list[Document], run.uitvoer["scenarios"])
    assert toets["scenario_op_h"] == [
        {"rol": s["rol"], "waarde": cast(list[Document], s["jaren"])[4]["cash_fcf"]}
        for s in scenarios
    ]
    basis = cast(dict[str, Any], run.opgeloste_invoer["basislijn"])
    assert basis["leaseaflossingsratio"]["waarde"] == pytest.approx(
        Decimal(".016"), rel=Decimal(".005")
    )
    assert basis["overige_nietkas"]["waarde"] == pytest.approx(
        Decimal(205000000), rel=Decimal(".005")
    )
    rapportdata = schema8(
        replace(rapportinvoer(), run=run, snapshot=env.snapshot, aanbeveling=None)
    )
    kasgrafiek = rapportdata["business_page"]["price_quality_data"]["charts"][1]
    assert len(kasgrafiek["ends"]) == 4
    assert kasgrafiek["end_label"] == "2031"
    assert any(
        r["name"] == "Leaseaflossing"
        for r in rapportdata["company_page"]["cash_bridge"]["comparison"]
    )
    assert "modelvindplaats" not in str(rapportdata)
    pdf = tmp_path / "kasstroom-zonder-kasbasis.pdf"
    pdf.write_bytes(render(rapportdata))
    # Reken-, provider-, schema- en PDF-rendercontroles hierboven draaien altijd.
    # Alleen de tekstextractie vereist het externe programma.
    if shutil.which("pdftotext") is None:
        return
    tekst = subprocess.run(  # noqa: S603 — vaste pdftotext-aanroep op eigen PDF
        [cast(str, shutil.which("pdftotext")), "-raw", str(pdf), "-"],
        check=True,
        capture_output=True,
    ).stdout.decode()
    paginas = [" ".join(p.split()) for p in tekst.split("\f")]
    assert (
        "Vrije kasstroom" in paginas[1] and f"rekenversie {run.calculation_version}" in paginas[1]
    )
    assert "Leaseaflossing" in paginas[3] and "verklaard" in paginas[3]


@pytest.mark.parametrize(
    ("status", "reden", "verwacht"),
    [
        ("bezig", None, "het advies wordt opgesteld (gestart 3 dec 2026, 10:15)"),
        ("mislukt", "schema ongeldig", "het advies is mislukt: schema ongeldig"),
    ],
)
def test_oordeelreden_noemt_de_stand_van_de_adviesopdracht(
    status: Literal["bezig", "mislukt"], reden: str | None, verwacht: str
) -> None:
    invoer = rapportinvoer()
    opdracht = Aanbevelingsopdracht(
        invoer.run.id, uuid4(), datetime(2026, 12, 3, 9, 15, tzinfo=UTC), status, reden, "codex"
    )
    invoer = replace(invoer, aanbeveling=None, aanbeveling_aanwezig=False, opdracht=opdracht)
    assert rapport_schema._oordeelreden(rapport_schema._context(invoer)) == verwacht


_LANGE_FOUTREDEN = (
    "onbekende velden belangrijkste_risicos_en_mogelijke_tegenargumenten en "
    "onderbouwing_van_de_waardering in het antwoord van het model; het schema vereist "
    "kwaliteitsoordeel, kans, risico en volgmoment met begrip, periode en bronverwijzing"
)


@pytest.mark.parametrize(
    ("reden", "kwaliteitskaart"),
    [
        ("schema ongeldig", "het advies is mislukt: schema ongeldig."),
        (_LANGE_FOUTREDEN, "het advies is mislukt; de reden staat bij Kans en Risico."),
    ],
)
def test_pagina1_toont_stand_en_volledige_foutreden(
    reden: str, kwaliteitskaart: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    # R1-F1..R5-F2: de kwaliteitskaart toont de volledige foutreden als die in het vaste vak
    # past; anders de stand en een verwijzing naar Kans en Risico, die meegroeien.
    invoer = rapportinvoer()
    opdracht = Aanbevelingsopdracht(
        invoer.run.id, uuid4(), datetime(2026, 12, 3, 9, 15, tzinfo=UTC), "mislukt", reden, "codex"
    )
    invoer = replace(invoer, aanbeveling=None, aanbeveling_aanwezig=False, opdracht=opdracht)
    # Per getekende tekst (geen meting) de plaats en de tekst ná het inpassen in het vak.
    ingepast: list[str] = []
    getekend: dict[tuple[float, float], str] = {}

    def opnemen(*args: Any, **kwargs: Any) -> tuple[Any, float]:
        alinea, hoogte = fit_paragraph(*args, **kwargs)
        ingepast.append(alinea.getPlainText())
        return alinea, hoogte

    schrijven = cover.Pen.text

    def tekenen(pen: cover.Pen, tekst: Any, x: float, y: float, *a: Any, **k: Any) -> float:
        hoogte = schrijven(pen, tekst, x, y, *a, **k)
        if not k.get("measure"):
            getekend[(x, y)] = ingepast[-1]
        return hoogte

    monkeypatch.setattr(cover, "fit_paragraph", opnemen)
    monkeypatch.setattr(cover.Pen, "text", tekenen)
    render(schema8(invoer))
    assert getekend[(488, 176)] == kwaliteitskaart  # het redenvak van Kwaliteit
    for x in (56, 333.5):  # de toelichting van Kans en Risico (_judgments)
        assert getekend[(x, 1078)] == f"het advies is mislukt: {reden}."
