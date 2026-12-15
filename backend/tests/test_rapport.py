"""Rapport (R2, Resultaat 1 en 3): schema 8 uit de opgeslagen run en tekenen zonder database.

Risico's: een getal dat niet uit de run komt, een afwijkend advies zonder reden, een
gevoeligheid die ten onrechte als zoneomslag telt, een gestapelde negatieve inkoop, een
verzwegen lacune en een rapport dat bij gelijke invoer anders uitvalt of tekst laat overlopen.
"""

import copy
import json
import re
from contextlib import nullcontext
from dataclasses import replace
from datetime import date
from decimal import Context, Decimal, localcontext
from hashlib import sha256
from itertools import count
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Literal, cast, get_args
from uuid import UUID, uuid4

import pytest
import rapport_fixture
from pydantic import TypeAdapter
from rapport_fixture import KOERSDATUM, rapportinvoer, run_document, schema8
from test_eerste_analyse import (
    ahold_rapportproef,
    basislijnproef,
    rapportantwoorden,
)

from aimm.analytics._run_input import rekeninvoer
from aimm.analytics.adapters.postgres import _lees_beeld, volgdocument
from aimm.analytics.api import CALCULATION_VERSION
from aimm.analytics.contracts import Maat, Voorbehoud
from aimm.analytics.decision import meets_return
from aimm.analytics.returns import horizonrendement
from aimm.analytics.run_contracts import Document, Json, Presentatie, Volggegevens
from aimm.analytics.run_output import bereken_run
from aimm.analytics.runs import json_tekst, lees_document
from aimm.application import rapport
from aimm.application.analysis_read import Rapportbron
from aimm.application.cli import _ORIGIN
from aimm.equity_intelligence.contracts import Adviesversie
from aimm.evidence.contracts import SOURCE_NAMES, FiscalPeriod, SourceKind
from aimm.report import audit, render
from aimm.report import schema as rapport_schema
from aimm.report.canvas import Drawing, Paragraph


def test_vijf_paginas_en_gelijke_bytes_bij_gelijke_invoer() -> None:
    invoer = rapportinvoer()
    invoer = replace(
        invoer, run=replace(invoer.run, notering=("Financieel advies Groep NV", "PRF", "XAMS"))
    )
    eerste, tweede = render(schema8(invoer)), render(schema8(invoer))
    assert eerste == tweede
    assert eerste.count(b"/Type /Page\n") + eerste.count(b"/Type /Page ") == 5


def test_oude_run_zonder_notering_blijft_gelijk_na_hernoemen() -> None:
    bron = rapportinvoer()
    assert bron.run.notering is None and bron.aanbeveling is not None
    oud = schema8(bron)
    hernoemd = replace(bron.security, name="Andere naam", symbol="NEW", exchange="XBRU")
    nieuw = schema8(replace(bron, security=hernoemd))
    assert "niet vastgelegd" in oud["company"]
    assert oud == nieuw
    assert render(oud) == render(nieuw)


def test_rapport_met_sec_en_volledige_bronnamen() -> None:
    invoer = rapportinvoer()
    (waarde,) = invoer.snapshot.values
    sec = replace(waarde.sources[0], source="sec", source_path="us-gaap:Revenues")
    snapshot = replace(invoer.snapshot, values=(replace(waarde, sources=(sec,)),))

    data = schema8(replace(invoer, snapshot=snapshot))
    assert any(bron["title"].startswith("SEC · ") for bron in data["sources7"])
    assert render(data).startswith(b"%PDF-")
    for bron in get_args(SourceKind):
        assert SOURCE_NAMES.get(bron), bron
        assert _ORIGIN.get(bron), bron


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


@pytest.mark.parametrize(
    ("aannames", "zone", "uitgangen"),
    [
        ({"verkoop": "111"}, "KOPEN", [("K(q)", "boven", "€100,90", "HOUDEN")]),
        (
            {"verkoop": "111", "houdgrens": ".10"},
            "KOPEN",
            [("K(q)", "boven", "€100,90", "VERKOPEN")],
        ),
        pytest.param(
            {"verkoop": "111", "q": ".10001", "houdgrens": ".10"},
            "KOPEN",
            [("K(q)", "boven", "€100,90", "VERKOPEN")],
            id="afzonderlijke-normen-met-dezelfde-koersdrempel",
        ),
        (
            {"verkoop": "110.004", "p0": "100.003"},
            "KOPEN",
            [("K(q)", "boven", "€100,003", "HOUDEN")],
        ),
        (
            {"verkoop": "105"},
            "HOUDEN",
            [
                ("K(q)", "op of onder", "€95,45", "KOPEN"),
                ("K(houdgrens)", "boven", "€100,00", "VERKOPEN"),
            ],
        ),
        pytest.param(
            {"verkoop": ("109.99", "110.00", "110.00", "110.00"), "p0": "100.00"},
            "HOUDEN",
            [
                ("K(q)", "op of onder", "€99,99", "KOPEN"),
                ("K(houdgrens)", "boven", "€104,75", "VERKOPEN"),
            ],
            id="7302-koopdrempel-vlak-onder-p0",
        ),
        pytest.param(
            {"verkoop": "110.00", "p0": "100.00", "gewichten": (1, 1, 1, 10)},
            "KOPEN",
            [("K(q)", "boven", "€100,00", "HOUDEN")],
            id="7317-irr-exact-op-q",
        ),
        pytest.param(
            {"verkoop": "109.99999995", "p0": "100.00"},
            "KOPEN",
            [("K(q)", "boven", "€100,00", "HOUDEN")],
            id="irr-net-onder-q-binnen-rekentolerantie",
        ),
        ({"verkoop": "99"}, "VERKOPEN", [("K(houdgrens)", "op of onder", "€94,28", "HOUDEN")]),
        (
            {"verkoop": "99.01", "q": ".10001", "houdgrens": ".10"},
            "VERKOPEN",
            [("K(houdgrens)", "op of onder", "€90,00", "KOPEN")],
        ),
        ({"verkoop": "0"}, "VERKOPEN", []),
    ],
)
def test_rapport_volgt_alleen_uitgangen_uit_modelzone(
    aannames: dict[str, Any],
    zone: str,
    uitgangen: list[tuple[str, str, str, str]],
) -> None:
    invoer = rapportinvoer(run_document(**aannames))
    assert cast(Document, invoer.run.uitvoer["modelzone"])["waarde"] == zone
    data = schema8(invoer)
    drempels = (
        "; ".join(
            f"slotkoers {richting} {grens} ({naam}) → {gevolg} (M)"
            for naam, richting, grens, gevolg in uitgangen
        )
        or "Geen bereikbare koersdrempel op deze precisie."
    )
    volgmoment = next(
        j["text"] for j in data["cover"]["judgments"] if j["label"] == "VOLGMOMENT · M"
    )
    assert volgmoment.split("\n")[1] == drempels
    audit = next(
        j["detail"] for j in data["audit_page"]["prepared"]["risks"] if j["name"] == "Volgmoment"
    )
    assert audit.split("\n")[1] == drempels
    rijen = data["business_page"]["price_quality_data"]["watch"]
    assert [
        (r["measure"], r["threshold"], r["chip"]) for r in rijen if r["when"] == "elke slotkoers"
    ] == [
        (f"slotkoers tegen {naam} (M)", f"{richting} {grens}", gevolg)
        for naam, richting, grens, gevolg in uitgangen
    ]
    waarden = cast(dict[str, Decimal], invoer.run.opgeloste_invoer["waarden"])
    gewogen = cast(Document, invoer.run.uitvoer["gewogen"])
    dividenden = tuple(cast(list[Decimal], gewogen["dividenden"]))
    verkoop = Maat(cast(Decimal, cast(Document, gewogen["verkoop"])["waarde"]), "bruikbaar", ())
    with localcontext(Context(prec=34)):
        for naam, richting, grens, _ in uitgangen:
            koers = Decimal(grens.removeprefix("€").replace(".", "").replace(",", "."))
            stap = Decimal(1).scaleb(-len(grens.partition(",")[2]))
            assert waarden["p0"] > koers if richting == "op of onder" else waarden["p0"] <= koers
            norm = waarden["q" if naam == "K(q)" else "houdgrens"]
            op_grens = horizonrendement(koers, norm, dividenden, verkoop)[0].irr.waarde
            boven_grens = horizonrendement(koers + stap, norm, dividenden, verkoop)[0].irr.waarde
            assert op_grens is not None and meets_return(op_grens, norm)
            assert boven_grens is not None and not meets_return(boven_grens, norm)
    assert render(data).startswith(b"%PDF-")


@pytest.mark.parametrize(
    ("verkoopmaatstaf", "naam", "model"),
    [("ev_ebitda", "EV/EBITDA", 6), ("p_fcfe", "koers/FCFE", 10)],
)
def test_rapport_toont_curve_uit_de_run(
    verkoopmaatstaf: Literal["ev_ebitda", "p_fcfe"], naam: str, model: int
) -> None:
    data = schema8(rapportinvoer(run_document(verkoopmaatstaf=verkoopmaatstaf)))
    omslag = data["cover"]["omslag"]
    curve = data["confidence_page"]["valuation_view"]["curve"]
    assert curve["points"]
    assert omslag["metric"] == curve["metric_label"] == naam
    assert omslag["model"] == curve["multiple"]["model"] == model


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
    invoer = replace(
        invoer, run=replace(invoer.run, notering=("Lange bedrijfsnaam " * 60, "PRF", "XAMS"))
    )
    assert render(schema8(invoer)).startswith(b"%PDF-")


def test_staatslening_met_null_snapshotwaarden_blijft_rapporteerbaar() -> None:
    bron = rapportinvoer()
    rij: Document = {
        "label": "Staatslening",
        "role": "riskfree",
        "status": "bruikbaar",
        "return_kind": "ytm",
        "waarde": Decimal("0.03"),
        "source_refs": ["DSTA"],
        "snapshotwaarden": None,
    }
    bron.run.uitvoer["alternatieven"] = {"status": "bruikbaar", "rijen": [rij]}
    vast = replace(bron, aanbeveling=None).opgeslagen()
    run = vast.run
    dossier = SimpleNamespace(analytics=SimpleNamespace(toon=lambda _: run))
    pdf = rapport.rapport_pdf(
        lambda: nullcontext(cast(Any, dossier)), run.effect_id, run.id, aanbeveling_id="geen"
    )
    data = rapport_schema.schema8(vast.invoer())
    lening = data["audit_page"]["prepared"]["rows"][1]
    assert lening["label"] == "Staatslening" and lening["point_label"] == "3,0%"
    assert lening["basis_label"].strip() == "Rendement tot aflossing"
    assert pdf == render(data)


@pytest.mark.parametrize("per_alternatief", [2, 8])
def test_p5_houdt_ruimte_voor_acht_voorbehouden_bij_tien_alternatieven(
    per_alternatief: int, monkeypatch: pytest.MonkeyPatch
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
    # Oordelen, volgmoment en begrippen blijven, volledig, op de laatste vervolgpagina vóór de
    # opmaakregels.
    opmaak = {p for p, tekst in vervolg if tekst == "VERANTWOORDING · Opmaak"}
    laatste = max(p for p, _ in vervolg if p not in opmaak)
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
        label = f"Aanname [{nummer}] {vindplaats}"
        op_p5 = any(tekst == label for tekst, _ in p5)
        op_vervolg = any(tekst == label for _, tekst in vervolg)
        assert op_p5 != op_vervolg, label  # precies één keer, met eigen bronnummer
        if op_vervolg:
            assert nummer in verwezen, (nummer, verwijzing)
    assert pdf.startswith(b"%PDF-")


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


def test_dividendbron_na_koersdatum_valt_af_en_jaardividend_blijft() -> None:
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
    monkeypatch.setattr(rapport, "_lees", lambda *_: rapportinvoer())

    def ontbreekt(_: object) -> None:
        raise KeyError("houdgrens")

    monkeypatch.setattr(rapport, "schema8", ontbreekt)
    with pytest.raises(rapport.RapportGeweigerdError, match="'houdgrens' ontbreekt"):
        rapport.rapport_pdf(lambda: None, uuid4(), uuid4())  # type: ignore[arg-type, return-value]


# Rapport-kasblokken: p. 3 skilltegels en p. 4 kasbrug en kasbuffer uit opgeslagen runvelden.


# ----------------------------------------------------------------- rapport-lacunes


# ----------------------------------------------------------------- rapport-voorpagina


def _basislijnrun() -> tuple[Any, Any]:
    """De FY-basislijnproef via de testprovider tot een opgeslagen run."""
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
            "Zonder nieuwe nettoschuld is € 1,980 mrd tegenover € 2,220 mrd verklaard."
        ),
    }
    env.uitvoer = rapportantwoorden(data)
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.status == "gereed"
    return env, env.runs[-1]


def test_fy_basislijn_via_testprovider_tot_scenarios_en_kasbrug_in_pdf(tmp_path: Path) -> None:
    env, run = _basislijnrun()
    assert run.calculation_version == CALCULATION_VERSION
    # In de opgeslagen aanvulling verwijzen omzet en EBIT naar dezelfde historische rij.
    invoer = run.opgeloste_invoer
    beeld = lees_document(json_tekst(volgdocument(run.presentatie, invoer), behoud_schaal=True))
    feiten = cast(Any, beeld["bronnen"])["feiten"]
    for begrip in ("netto_omzet", "bedrijfsresultaat_ifrs"):
        jaarfeiten = [f for f in feiten if f["concept"] == begrip and f.get("on_date") is None]
        assert jaarfeiten and all(set(f) == {"historie", "concept"} for f in jaarfeiten)
    assert TypeAdapter(Presentatie).validate_python(_lees_beeld(beeld, invoer)) == run.presentatie
    toets = cast(dict[str, Any], run.uitvoer["kasbrugtoets"])
    assert toets["basis_j1"] == pytest.approx(Decimal(1980000000), rel=Decimal(".005"))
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
        Decimal(198000000), rel=Decimal(".005")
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


# Zo lang als de kasbrugverklaring van Ahold-analyse nr. 2 (acceptatietest #5425, 2.022 tekens).
LANGE_KASBRUGVERKLARING = " ".join(
    [
        "Basis-J1 geeft € 2,52 mrd tegenover de gerealiseerde € 2,22 mrd (CFO € 6,99 mrd - capex "
        "€ 2,56 mrd - betaalde rente buiten CFO € 261 mln - leasebetalingen € 1,94 mrd; "
        "Proefjaarverslag 2025, p. 10). Verschil € 301 mln (13,6%), hoofdzakelijk voor rekening "
        "van werkkapitaal en daarnaast van groei op vaste ratio's."
    ]
    * 7
)


def test_lange_kasbrugverklaring_gaat_naar_vervolg_en_broncontrole_dateert_opening() -> None:
    """Acceptatietest #5425: met drie posten uit de openingsdatum en een lange kasbrugverklaring
    paste p. 4 niet ('inhoud past niet op pagina'). Nu staat de verklaring op een vervolgpagina
    na p. 5 en draagt de broncontrole drie gedateerde regels."""
    env, run = _basislijnrun()
    opgelost = dict(run.opgeloste_invoer)
    opgelost["openingsdatum"] = {
        "datum": "2026-09-30",
        "soort": "kwartaal",
        "posten": ["opening.cash", "opening.bruto_schuld", "opening.werkkapitaal"],
    }
    kort = replace(run, opgeloste_invoer=opgelost)
    toets = {
        **cast(Document, run.uitvoer["kasbrugtoets"]),
        "status": "afwijkend",
        "redenen": [LANGE_KASBRUGVERKLARING],
    }
    lang = replace(kort, uitvoer={**run.uitvoer, "kasbrugtoets": toets})
    assert len(LANGE_KASBRUGVERKLARING) > 2022

    def rapportdata(proef: Any) -> dict[str, Any]:
        return schema8(replace(rapportinvoer(), run=proef, snapshot=env.snapshot, aanbeveling=None))

    data = rapportdata(lang)
    rijen = cast(list[Document], data["source_check_page"]["rijen"])
    gedateerd = [r for r in rijen if str(r["herkomst"]).endswith(" · per 30 sep 2026")]
    assert len(gedateerd) == 3
    assert data["company_page"]["cash_bridge"]["explanation"].startswith("Basis-J1 geeft")

    def paginas(pdf: bytes) -> int:
        return pdf.count(b"/Type /Page\n") + pdf.count(b"/Type /Page ")

    # Vóór dit herstel weigerde render dit met 'inhoud past niet op pagina'.
    assert paginas(render(data)) > paginas(render(rapportdata(kort)))


def test_lange_aannamebestandbron_drukt_snapshotbronnen_niet_weg_op_p5(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Acceptatietest #7877: een lange volledige bron uit het aannamebestand (de
    kasbrugverklaring) gaf de losse snapshotbronnen op p. 5 hoogte 0. Nu staan dividend,
    kasbasis en indexrij met hun herkomst op p. 5; de lange bron wordt ingekort."""
    data = schema8(replace(rapportinvoer(), aanbeveling=None))
    view = data["audit_page"]["prepared"]
    titels = [
        "ESEF · ifrs-full:DividendsPaid 2025 · 25 feb 2026",
        "ESEF · ifrs-full:PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities 2025",
        "EODHD · SharesStats.SharesOutstanding · 27 nov 2026",
        "Document 3f2a · impliciet_indexrendement.txt passage 1 · 10 mrt 2026",
    ]
    losse = [
        {"badge": "F", "url": None, "items": [{"id": 20 + i, "title": titel}]}
        for i, titel in enumerate(titels)
    ]
    # Drie keer de kasbrugverklaring: korter dan p. 5, maar langer dan de ruimte eronder.
    verklaring = "Aannamebestand · " + LANGE_KASBRUGVERKLARING * 3
    lang = {
        "badge": "F",
        "url": None,
        "volledig": True,
        "items": [{"id": 30, "title": verklaring}],
    }
    view["sources_view"] = [lang, *view["sources_view"], *losse]
    getekend: list[tuple[int, int, str, float, float]] = []
    tekenen = Drawing.text

    def opnemen(self: Drawing, content: Any, left: float, top: float, *a: Any, **k: Any) -> float:
        hoogte = tekenen(self, content, left, top, *a, **k)
        if not k.get("measure"):
            pagina = self.canvas.getPageNumber()
            getekend.append((id(self.canvas), pagina, str(content), hoogte, top + hoogte))
        return hoogte

    monkeypatch.setattr(Drawing, "text", opnemen)
    render(data)
    monkeypatch.undo()
    echt = max({c for c, *_ in getekend}, key=lambda c: max(p for cc, p, *_ in getekend if cc == c))
    p5 = {tekst: (hoogte, onder) for c, p, tekst, hoogte, onder in getekend if c == echt and p == 5}
    labels = [f"F [{20 + i}] {titel}" for i, titel in enumerate(titels)]
    for label in [*labels, f"F [30] {verklaring}"]:
        hoogte, onder = p5.get(label, (0, 0))
        # Getekend en boven de grens (680) die begrippen en voetregel vrijhoudt.
        assert hoogte > 0 and onder <= 680, label


def test_zonder_advies_heeft_een_vaste_reden() -> None:
    invoer = replace(rapportinvoer(), aanbeveling=None).invoer()
    assert (
        rapport_schema._oordeelreden(rapport_schema._context(invoer))
        == "de aanbeveling is niet opgesteld"
    )


@pytest.mark.parametrize(
    ("opening", "verwacht"),
    [
        ("2026-11-01", "2026-Q4-bericht · uiterlijk 1 apr 2027"),
        ("2026-02-01", "2026-Q3-bericht · uiterlijk 31 dec 2026"),
    ],
)
def test_volgmoment_noemt_eerste_bericht_na_de_opening(opening: str, verwacht: str) -> None:
    """Kalender Lululemon, koersdatum 11 december 2026: een opening op het Q3-einde kent het
    Q3-bericht al; een opening op het boekjaareinde wacht er nog op."""
    invoer = rapportinvoer()
    opgelost = dict(invoer.run.opgeloste_invoer)
    waarden = cast(Document, opgelost["waarden"])
    opgelost["waarden"] = {**waarden, "peildatum": {"jaar": 2026, "maand": 12, "dag": 11}}
    opgelost["openingsdatum"] = {"datum": opening, "soort": "kwartaal", "posten": []}
    kalender = (FiscalPeriod("boekjaar", "2025", date(2025, 2, 3), date(2026, 2, 1), "esef"),)
    invoer = replace(
        invoer,
        run=replace(invoer.run, opgeloste_invoer=opgelost),
        snapshot=replace(invoer.snapshot, calendar=kalender),
    )
    assert rapport_schema.volgmoment(invoer.invoer()).split("\n")[0] == verwacht


def _opmaak_render(
    data: Any, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> tuple[list[str], list[str]]:
    """Render; geeft de in de PDF getekende voorpaginateksten en de opmaakregels in de
    verantwoording."""
    getekend: list[str] = []
    regels: list[str] = []
    opmaak, tekenen = audit.draw_opmaak, Paragraph.drawOn

    def teken(p: Any, *a: Any, **k: Any) -> Any:
        getekend.append(p.getPlainText())
        return tekenen(p, *a, **k)

    def verantwoord(c: Any, d: Any, eerste: int, r: list[str]) -> int:
        regels.extend(r)
        return opmaak(c, d, eerste, r)

    monkeypatch.setattr(Paragraph, "drawOn", teken)
    monkeypatch.setattr(audit, "draw_opmaak", verantwoord)
    caplog.clear()
    pdf = render(data)
    assert pdf.startswith(b"%PDF-")
    assert [r.getMessage() for r in caplog.records if r.name == "aimm.report"] == regels
    return getekend, regels


def test_opmaak_kort_te_lange_tekst_in_met_een_opmaakregel(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Regel 1 en 3: een te lange tekst krimpt en eindigt op '…', met precies één opmaakregel;
    een passende tekst blijft ongewijzigd en geeft geen opmaakregel."""
    data = schema8(rapportinvoer())
    getekend, regels = _opmaak_render(data, monkeypatch, caplog)
    assert data["cover"]["meta_left"] in getekend and regels == []
    lang = "Een lange metaregel over koers en peildatum. " * 20
    data["cover"]["meta_left"] = lang
    getekend, regels = _opmaak_render(data, monkeypatch, caplog)
    ingekort = [t for t in getekend if t.endswith("…") and lang.startswith(t[:-1].rstrip())]
    assert ingekort
    assert regels == ["Opmaak: p. 1, ingekort: " + lang.strip()]


def test_botsende_staaflabels_lululemon_geven_volledige_getallen(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Regel 2 en 3, Lululemon nr. 1 (M2, ronde 4): marges 22,2/23,7/19,9 met een modellijn op
    20% en notities botsten; voorheen 409 'tekst te lang voor vast handoff-vak: staaflabels'.
    Nu staan alle getallen volledig, met één opmaakregel. Een omzetlabel dat past, behoudt
    zijn bronnummer; past het niet, dan vervalt alleen het bronnummer, met een opmaakregel."""
    data = schema8(rapportinvoer())
    marges = (0.222, 0.237, 0.199)
    data["cover"]["margins"] = {
        "reason": None,
        "notes": [["groei 2023: geblokkeerd", "groei 2023: geblokkeerd"]],
        "model": 0.20,
        "model_label": "model 20,0%",
        "rows": [
            {"year": str(2023 + i), "underlying": m, "reported": m} for i, m in enumerate(marges)
        ],
    }

    def omzet(refs: list[int]) -> dict[str, Any]:
        return {
            "unit": "mrd USD",
            "notes": [["groei 2023: geblokkeerd", "groei 2023: geblokkeerd"]],
            "missing_reason": None,
            "rows": [
                {
                    "year": str(2023 + i),
                    "value": v,
                    "label": f"{v:.1f}".replace(".", ","),
                    "refs": refs,
                    "growth": 0.1,
                    "growth_label": "+10,0%",
                }
                for i, v in enumerate((9.6, 10.6, 11.1))
            ],
        }

    data["cover"]["revenue"] = omzet([3])
    getekend, regels = _opmaak_render(data, monkeypatch, caplog)
    assert {"22,2", "23,7", "19,9"} <= set(getekend)
    assert {"9,6 [3]", "10,6 [3]", "11,1 [3]"} <= set(getekend)
    assert regels == [
        "Opmaak: p. 1, staaflabels met overlap: "
        + " · ".join(label for label in ("22,2", "23,7", "19,9") for _ in range(2))
    ]
    data["cover"]["revenue"] = omzet([101, 102, 103, 104])
    getekend, regels = _opmaak_render(data, monkeypatch, caplog)
    assert {"9,6", "10,6", "11,1"} <= set(getekend)
    assert regels[1:] == [
        f"Opmaak: p. 1, bronnummer weggelaten: {label} [101] [102] [103] [104]"
        for label in ("9,6", "10,6", "11,1")
    ]
    # R1-F1, Ahold-proef: de scenariomultiples in het waarderingsvak bleven alleen '…'.
    keuze = "Keuze: neg 5,5×; tegen 5,9×; basis 6,2×; pos 6,8×"  # noqa: RUF001
    reden = keuze + " [1] [2] [3] [4] " + "Nog geen norm: dit onderdeel ontbreekt. " * 8
    data["cover"]["valuation"]["reason"] = reden
    getekend, regels = _opmaak_render(data, monkeypatch, caplog)
    assert keuze + " …" in getekend
    vol = " ".join(reden.split())
    assert [r for r in regels if keuze in r] == [
        f"Opmaak: p. 1, {vak}: {vol}" for vak in ("bronnummer weggelaten", "ingekort")
    ]


# SHA-256 van de volledige inhoud per pagina en het bronregister vóór de wijziging
# (1ffa22f4). Vaste ID's houden de afgedrukte run en extractierevisies gelijk.
_NULMETING = {
    "advies": (
        "f13dd98761a3e82095cebadcc48713e299b7af19239e79a19c3d03490073bb7f",
        "0eff14c0c4d6e834a0e3a2d14c3cf13fd1edfdb38861b544d5fed73c6e20d6ba",
        "e8507cfb9f4db2d928dd14f97b48a94b24454a868c21fc7a67344bc6ced1f3b2",
        "f5a3f497e922631c711147e41e487d40f03bc8d0e6419c3a50fe1a1d9acec3a1",
        "57c3cdc616e386bdae53bca1ba7890adf0d4dfd2de846bbdcb9e6e8493297691",
        "4502d2ef78076cfc71a27bc6448662c869dc3540c716f67b0d46c7a87a16c0ca",
    ),
    "oud": (
        "24f57c0c6352d86d2c55b2ae5d1f06a1e8c5466dac6d8901ae8bce943bb1afa3",
        "6d85de7e8570d4222a7c4b473031cb12a2e3a57b65f15ef41dab238b489ebf45",
        "cd06366e962b41272a53f6cf1d03e84d4caa0f6ed9dfd74922ef48d43907ab46",
        "8e94ffc00b033ed8ac9adb6dca6afe516207d12c7933ae6a85a68aa2f47bb375",
        "4f3682786576fd9deb5ed783ef22b3bee4e91bbf83c20b21ac633ec2d3342d9b",
        "6457a1da9100fcd1db724a5d9fad84eb9849d2bea318e6013924d347fc0794b3",
    ),
    "geen": (
        "6c49a2126515b14f19a0a1a6f0fbd748385ae45e138b99885692576f9dff37cc",
        "9b7b6bd8ea91464cf4a7ba5467aeaf3e1cbbd463fd1156205f19cfd6bdd80867",
        "b50a044ae6a17ac049a44a25087ee0754a13d38dc166f8e8fa5011dbfb59ade7",
        "8e94ffc00b033ed8ac9adb6dca6afe516207d12c7933ae6a85a68aa2f47bb375",
        "f621a36647fbb47d93cdd47f552a6077e0a95f78473c1db097fb1116ce9be66d",
        "6457a1da9100fcd1db724a5d9fad84eb9849d2bea318e6013924d347fc0794b3",
    ),
}


@pytest.mark.parametrize("geval", _NULMETING)
def test_pdf_alleen_uit_teruggelezen_uitvoer(geval: str, monkeypatch: pytest.MonkeyPatch) -> None:
    ids = count(1)
    monkeypatch.setattr(rapport_fixture, "uuid4", lambda: UUID(int=next(ids) << 96))
    bron = rapportinvoer()
    if geval == "oud":
        bron = replace(bron, run=replace(bron.run, calculation_version=5), aanbeveling=None)
    if geval == "geen":
        bron = replace(
            bron,
            run=replace(
                bron.run,
                opgeloste_invoer={
                    **bron.run.opgeloste_invoer,
                    "geen_oordeel": "Onvoldoende gegevens",
                },
            ),
            aanbeveling=None,
        )
    vast = bron.opgeslagen()
    volg = TypeAdapter(Volggegevens)
    versie = TypeAdapter(Adviesversie | None)
    assert vast.run.historische_volggegevens
    run = replace(
        vast.run,
        opgeloste_invoer=lees_document(json_tekst(vast.run.opgeloste_invoer)),
        uitvoer=lees_document(json_tekst(vast.run.uitvoer)),
        historische_volggegevens=volg.validate_json(
            volg.dump_json(vast.run.historische_volggegevens)
        ),
    )
    advies = versie.validate_json(versie.dump_json(vast.advies))
    # Alleen de twee publieke lezingen bestaan. Zelfs een eerste lopende opdracht
    # kan geen invloed hebben op de PDF.
    dossier = SimpleNamespace(
        analytics=SimpleNamespace(toon=lambda _: run),
        equity_intelligence=SimpleNamespace(adviesversie=lambda *_: advies),
    )
    for module in (
        "aimm.analytics._presentatie.koersdrempel",
        "aimm.analytics.runs.bereken_run",
        "aimm.analytics._presentatie.koersbereik",
        "socket.socket.connect",
    ):
        monkeypatch.setattr(module, verboden)
    data = rapport_schema.schema8(Rapportbron(run, advies).invoer())
    for pagina, verwacht in zip(
        ("cover", "business_page", "confidence_page", "company_page", "audit_page", "sources7"),
        _NULMETING[geval],
        strict=True,
    ):
        inhoud = json.dumps(data[pagina], sort_keys=True, default=str)
        assert sha256(inhoud.encode()).hexdigest() == verwacht, pagina
    assert rapport.rapport_pdf(
        lambda: nullcontext(cast(Any, dossier)), run.effect_id, run.id
    ) == render(data)


def verboden(*args: object, **kwargs: object) -> None:
    raise AssertionError("Rapportage mag niet rekenen of het netwerk gebruiken")
