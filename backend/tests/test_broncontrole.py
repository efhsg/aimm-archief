"""Eerste broncontrole: omslagafstand per bronpost, zekerheid en de slotpagina (v9)."""

import time
from dataclasses import fields, replace
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from typing import Any

import pytest
from rapport_fixture import rapportinvoer, run_document

from aimm.analytics._run_input import rekeninvoer
from aimm.analytics.api import bereken, weeg
from aimm.analytics.broncontrole import POSTEN, broncontrole, zekerheid
from aimm.analytics.contracts import FcfeVerkoop, Invoer, Kasbasis
from aimm.analytics.decision import beslis
from aimm.analytics.runs import lees_document
from aimm.application.rapport_schema import schema8
from aimm.report import render
from aimm.report.canvas import Drawing

D = Decimal
_RASTER = Path(__file__).parent / "fixtures/ahold-raster-invoer.json"
_AANNAMES = Path(__file__).parent / "fixtures/ahold-aannames.json"


def _ahold() -> tuple[Invoer, Decimal]:
    tekst = _RASTER.read_text()
    assert sha256(tekst.encode()).hexdigest().startswith("907842b6")
    waarden = lees_document(tekst)
    namen = {f.name for f in fields(Invoer)}
    invoer = rekeninvoer({k: v for k, v in waarden.items() if k in namen})
    return invoer, D(str(waarden["houdgrens"]))


def _zone(invoer: Invoer, houdgrens: Decimal | None) -> Any:
    return beslis(weeg(invoer), invoer.q, houdgrens)[2]


def test_ahold_omslagafstanden_volgen_de_v8_referentie() -> None:
    """Rekentest v9: vier ongewijzigde Ahold-EV/EBITDA-paden, beginzone HOUDEN."""
    invoer, houdgrens = _ahold()
    begin = _zone(invoer, houdgrens)
    assert begin.waarde == "HOUDEN"
    start = time.monotonic()
    uitkomst: Any = broncontrole(invoer, begin, houdgrens, {})
    assert time.monotonic() - start <= 10
    rijen = {r["post"]: r for r in uitkomst["posten"]}
    verwacht = {
        "opening.omzet": ("0.0297", "hoger", "KOPEN"),
        "opening.aandelen": ("0.0444", "lager", "KOPEN"),
        "opening.bruto_schuld": ("0.0833", "lager", "KOPEN"),
        "opening.werkkapitaal": ("0.3850", "hoger", "KOPEN"),
        "opening.cash": ("0.2904", "lager", None),
    }
    for pad, (afstand, richting, zone) in verwacht.items():
        rij = rijen[pad]
        assert (rij["afstand"], rij["richting"]) == (D(afstand), richting), pad
        assert rij["modelzone"]["waarde"] == zone, pad
    assert rijen["opening.cash"]["modelzone"]["status"] == "geblokkeerd"
    # Werkkapitaal is negatief: 38,50% hoger in bedrag is een kleiner negatief bedrag.
    assert rijen["opening.werkkapitaal"]["waarde_dan"] > rijen["opening.werkkapitaal"]["waarde"]
    assert rijen["ev_posten.kortlopende_beleggingen"]["uitkomst"] == "geen omslag binnen 50%"
    assert rijen["ev_posten.minderheidsbelangen"]["uitkomst"] == "niet van toepassing"
    assert [r["post"] for r in uitkomst["posten"]] == [
        "opening.omzet",
        "opening.aandelen",
        "opening.bruto_schuld",
        "opening.cash",
        "opening.werkkapitaal",
        "ev_posten.kortlopende_beleggingen",
        "ev_posten.minderheidsbelangen",
    ]
    # KOPEN op de getoonde omzetafstand, HOUDEN één stap dichterbij.
    omzet = invoer.opening.omzet

    def met_omzet(factor: str) -> Invoer:
        return replace(invoer, opening=replace(invoer.opening, omzet=omzet * D(factor)))

    assert _zone(met_omzet("1.0297"), houdgrens).waarde == "KOPEN"
    assert _zone(met_omzet("1.0296"), houdgrens).waarde == "HOUDEN"


def test_ongeldige_proefstap_is_geen_omslag() -> None:
    """Ahold-kasbrugvariant: de kasbasis-rentelast is gelijk aan de modelrentelast, dus elke
    lagere bruto schuld is ongeldige invoer. Die stap is geen omslag; geldige omslagen blijven."""
    invoer, houdgrens = _ahold()
    model = bereken(invoer)
    invoer = replace(
        invoer,
        scenarios=tuple(
            replace(
                s,
                jaren=tuple(
                    replace(
                        j,
                        kasbasis=Kasbasis(
                            kascapex=D(2564000000),
                            betaalde_rente_buiten_cfo=D(261000000),
                            leasebetalingen_buiten_cfo=D(1944000000),
                            rentelast_in_cfo=b.schuldrente,
                            vindplaats="Ahold Q4 2025 p. 17.",
                        ),
                    )
                    for j, b in zip(s.jaren, u.jaren, strict=True)
                ),
            )
            for s, u in zip(invoer.scenarios, model.scenarios, strict=True)
        ),
    )
    begin = _zone(invoer, houdgrens)
    assert begin.waarde == "HOUDEN"
    lager = replace(
        invoer,
        opening=replace(invoer.opening, bruto_schuld=invoer.opening.bruto_schuld * D("0.9999")),
    )
    with pytest.raises(ValueError, match="overschrijdt de modelrentelast"):
        weeg(lager)
    uitkomst: Any = broncontrole(invoer, begin, houdgrens, {})
    rijen = {r["post"]: r for r in uitkomst["posten"]}
    schuld = rijen["opening.bruto_schuld"]
    assert schuld["afstand"] != D("0.0001") and schuld["richting"] == "hoger", schuld
    assert schuld["modelzone"]["status"] == "bruikbaar", schuld
    assert uitkomst["posten"][0]["post"] == "opening.omzet"
    assert all(
        r["modelzone"] is None or r["modelzone"]["status"] == "bruikbaar" for r in rijen.values()
    )


def test_volledige_herkomstredenen_passen_op_de_slotpagina() -> None:
    """Resultaat 5: de langste Ahold-redenen (tot 307 tekens) als herkomst; de PDF rendert."""
    invoer, houdgrens = _ahold()
    aannames: Any = lees_document(_AANNAMES.read_text())
    herkomst: Any = {
        "opening." + post: {"reden": v["reden"]}
        for post, v in aannames["opening"].items()
        if "reden" in v
    }
    assert len(herkomst["opening.omzet"]["reden"]) == 226
    run: Any = run_document()
    run["broncontrole"] = broncontrole(invoer, _zone(invoer, houdgrens), houdgrens, herkomst)
    rapport = rapportinvoer(run)
    data = schema8(replace(rapport, run=replace(rapport.run, calculation_version=9)))
    rijen = {r["post"]: r for r in data["source_check_page"]["rijen"]}
    assert rijen["omzet"]["herkomst"] == herkomst["opening.omzet"]["reden"]
    assert render(data).startswith(b"%PDF")


def test_onbruikbare_beginzone_geeft_status_zonder_afstanden() -> None:
    """Faalgeval 1: Ahold-P/FCFE, houdgrens uit: de vijf opening-posten zonder afstanden."""
    invoer, _ = _ahold()
    invoer = replace(
        invoer,
        ev_posten=None,
        scenarios=tuple(
            replace(s, verkoopaanname=FcfeVerkoop(naam="P/FCFE", p_fcfe="zonder herwaardering"))
            for s in invoer.scenarios
        ),
    )
    uitkomst: Any = broncontrole(invoer, _zone(invoer, None), None, {})
    assert (uitkomst["status"], uitkomst["redenen"]) == (
        "niet van toepassing",
        ["Houdgrens uitgeschakeld."],
    )
    assert [r["post"] for r in uitkomst["posten"]] == list(POSTEN[:5])
    assert all(r["afstand"] is None and r["uitkomst"] is None for r in uitkomst["posten"])


def test_geen_omslag_binnen_50_procent_in_analysedata_en_pdf(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Faalgeval 4: bruikbare beginzone zonder omslag geeft de melding in data en PDF."""
    run: Any = run_document()
    assert run["modelzone"]["status"] == "bruikbaar"
    controle = run["broncontrole"]
    assert controle["status"] == "bruikbaar"
    assert all(r["afstand"] is None for r in controle["posten"])
    invoer = rapportinvoer(run)
    invoer = replace(invoer, run=replace(invoer.run, calculation_version=9))
    data = schema8(invoer)
    melding = "Geen bronpost verandert de modelzone binnen 50%."
    assert data["source_check_page"]["kop"] == melding
    getekend: list[str] = []
    origineel = Drawing.text

    def tekst(self: Any, content: Any, *args: Any, **kwargs: Any) -> float:
        getekend.append(str(content))
        return origineel(self, content, *args, **kwargs)

    monkeypatch.setattr(Drawing, "text", tekst)
    pdf = render(data)
    assert pdf.count(b"/Type /Page\n") + pdf.count(b"/Type /Page ") == 6
    slotpagina = getekend[getekend.index("Welke bron eerst?") :]
    assert melding in slotpagina and "Alle posten (5)" in slotpagina


def test_omslagzin_in_analysedata_en_pdf(monkeypatch: pytest.MonkeyPatch) -> None:
    """Resultaat 4 en 5: kop, omslagzin en reden op de slotpagina uit de opgeslagen Ahold-rijen."""
    invoer, houdgrens = _ahold()
    run: Any = run_document()
    run["broncontrole"] = broncontrole(
        invoer,
        _zone(invoer, houdgrens),
        houdgrens,
        {"opening.omzet": {"verwijzing": {}, "oorsprong": "bevestigd", "bronnen": [{}, {}]}},
    )
    rapport = rapportinvoer(run)
    data = schema8(replace(rapport, run=replace(rapport.run, calculation_version=9)))
    pagina = data["source_check_page"]
    assert pagina["kop"] == "Omzet ligt het dichtst bij een omslag."
    assert pagina["uitleg"] == [
        "Is omzet 2,97% hoger, €94,75 mrd in plaats van €92,02 mrd, dan wordt de modelzone KOPEN.",
        "Waarom deze eerst: de kleinste afstand van alle posten, en de waarde is bevestigd.",
    ]
    assert [r["afstand"] for r in pagina["rijen"]][-2:] == [
        "geen omslag binnen 50%",
        "niet van toepassing",
    ]
    getekend: list[str] = []
    origineel = Drawing.text

    def tekst(self: Any, content: Any, *args: Any, **kwargs: Any) -> float:
        getekend.append(str(content))
        return origineel(self, content, *args, **kwargs)

    monkeypatch.setattr(Drawing, "text", tekst)
    render(data)
    slotpagina = getekend[getekend.index("Welke bron eerst?") :]
    assert all(regel in slotpagina for regel in (pagina["kop"], *pagina["uitleg"]))
    assert "Alle posten (7)" in slotpagina


@pytest.mark.parametrize(
    ("herkomst", "verwacht"),
    [
        ({"reden": "Jaarverslag p. 12."}, "analistinvoer"),
        (
            {
                "verwijzing": {"snapshot": "netto_omzet"},
                "oorsprong": "bevestigd",
                "bronnen": [{"bron": "esef"}, {"bron": "document"}],
            },
            "bevestigd",
        ),
        (
            {
                "verwijzing": {"snapshot": "kas"},
                "oorsprong": "bevestigd",
                "bronnen": [{"bron": "esef"}],
            },
            "één bron",
        ),
        (
            {
                "verwijzing": {"snapshot": "bruto_schuld"},
                "oorsprong": "afgeleid",
                "bronnen": [{"bron": "esef"}, {"bron": "eodhd"}],
            },
            "afgeleid",
        ),
        (
            {
                "verwijzing": {"snapshot": "aandelen_uitstaand"},
                "oorsprong": "keuze",
                "bronnen": [{"bron": "eodhd"}],
                "keuze": "c1",
            },
            "keuze",
        ),
    ],
)
def test_zekerheid_volgt_opgeslagen_herkomst(herkomst: Any, verwacht: str) -> None:
    assert zekerheid(herkomst)[0] == verwacht
