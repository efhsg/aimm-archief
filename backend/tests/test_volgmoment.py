"""Volgmoment uit kalender en ongeronde opgeslagen grensafstanden, inclusief PDF-terugval."""

import re
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Literal, cast
from uuid import uuid4

import pytest
from rapport_fixture import rapportinvoer, run_document

from aimm.application.rapport_schema import _context, _volgmoment, schema8
from aimm.equity_intelligence.contracts import Onderbouwingsregel
from aimm.evidence.contracts import FiscalPeriod
from aimm.report import cover, render
from aimm.report.canvas import Drawing


@pytest.mark.parametrize("gedeeld_met", [None, "kwaliteitsoordeel", "kans", "risico"])
def test_historische_volgmomentbron_alleen_bij_gebruik_door_ander_oordeel(
    gedeeld_met: str | None, tmp_path: Path
) -> None:
    invoer = replace(rapportinvoer(), kalender=kalender())
    assert invoer.aanbeveling is not None
    basis = invoer.aanbeveling.onderbouwing[0]
    eigen, gedeeld = basis.bronnen
    regels = [
        Onderbouwingsregel("volgmoment", "Historische publicatie: opnieuw kijken.", (gedeeld,))
    ]
    for veld in ("kwaliteitsoordeel", "kans", "risico"):
        regels.append(
            replace(
                basis,
                veld=cast(Any, veld),
                bronnen=(gedeeld,) if veld == gedeeld_met else (eigen,),
            )
        )
    invoer = replace(invoer, aanbeveling=replace(invoer.aanbeveling, onderbouwing=tuple(regels)))
    data = schema8(invoer)
    bronnen = {b["id"]: b for b in data["sources7"]}
    publicatie = [
        b for b in bronnen.values() if b["kind"] == "document" and b["location"] == "passage 1"
    ]
    assert bool(publicatie) == (gedeeld_met is not None)
    namen = {"kwaliteitsoordeel": "Kwaliteit", "kans": "Kans", "risico": "Risico"}
    for rij in data["audit_page"]["prepared"]["risks"]:
        if rij["name"] == "Volgmoment":
            assert rij["signal"] == "M" and rij["source_refs"] == []
        else:
            assert rij["signal"] == "O"
            assert [bronnen[n]["location"] for n in rij["source_refs"]] == [
                "passage 1" if rij["name"] == namen.get(gedeeld_met or "") else "passage 2"
            ]
    (tmp_path / "historisch-volgmoment.pdf").write_bytes(render(data))


@pytest.mark.parametrize("koop,houd", [("-.02", ".10"), (".10", "-.02"), (".02", "-.02")])
@pytest.mark.parametrize("foutpagina", [None, 1, 5])
def test_ketenproef_eist_exacte_drempelset_binnen_volgmoment(
    koop: str, houd: str, foutpagina: int | None
) -> None:
    """Voer de echte heredoc-controle uit, ook met extra/ontbrekende grens op beide pagina's."""
    invoer = replace(rapportinvoer(), kalender=kalender())
    run: Any = invoer.run.uitvoer
    for veld, afstand in (("koopgrens", koop), ("houdprijs", houd)):
        run["grensafstanden"][veld]["waarde"] = Decimal(afstand)
    kop = "proefperiode-bericht · uiterlijk proefdatum"
    run["afstanden"] = run["grensafstanden"]
    run["koopgrens"] = run["gewogen"]["koopgrens"]

    def euro(waarde: Any) -> str:
        return "€" + f"{waarde:.2f}".replace(".", ",")

    drempels = [
        f"slotkoers op of onder {euro(run['koopgrens']['waarde'])} (K(q)) → KOPEN (M)",
        f"slotkoers boven {euro(run['houdprijs']['waarde'])} (K(houdgrens)) → VERKOPEN (M)",
    ]
    gekozen = [
        drempels[i]
        for i, afstand in enumerate((koop, houd))
        if abs(Decimal(afstand)) == min(abs(Decimal(koop)), abs(Decimal(houd)))
    ]
    paginas = ["", "", "", "", ""]
    for nr, begin, einde in (
        (1, "VOLGMOMENT · M ", "F feit · M model · O oordeel"),
        (5, "Volgmoment M ", "Kwaliteit O"),
    ):
        getoond = gekozen.copy()
        if nr == foutpagina:
            getoond = drempels.copy() if len(gekozen) == 1 else gekozen[:1]
        # Beide drempels elders zijn toegestaan en kunnen een fout binnen het blok niet maskeren.
        paginas[nr - 1] = " ".join([*drempels, begin + kop, *getoond, einde, *drempels])
    script = (Path(__file__).parents[2] / "scripts/verify-ahold-keten-live.sh").read_text()
    controle = 'afstanden = run["afstanden"]' + script.split('afstanden = run["afstanden"]', 1)[1]
    controle = controle.split("# Rendement, prijs", 1)[0]
    context = {
        "run": run,
        "paginas": paginas,
        "D": Decimal,
        "re": re,
        "euro": euro,
        "bruikbaar": lambda m: m["status"] == "bruikbaar" and m["waarde"] is not None,
        "staat": lambda tekst, waar=paginas[0], *args: tekst in waar or pytest.fail(tekst),
    }
    if foutpagina is None:
        exec(compile(controle, "voorpagina-controle.py", "exec"), context)  # noqa: S102 — eigen proefcode
    else:
        with pytest.raises(AssertionError, match="Volgmoment-drempelset"):
            exec(compile(controle, "voorpagina-controle.py", "exec"), context)  # noqa: S102 — eigen proefcode


def kalender() -> tuple[FiscalPeriod, ...]:
    return tuple(
        FiscalPeriod(
            uuid4(),
            cast(Literal["boekjaar", "kwartaal"], kind),
            label,
            date(2026, 1, 1),
            end,
            "proef",
            None,
            datetime(2026, 1, 1, tzinfo=UTC),
        )
        for kind, label, end in (
            ("boekjaar", "2026", date(2026, 12, 31)),
            ("kwartaal", "2026-Q1", date(2026, 3, 31)),
            ("kwartaal", "2026-Q2", date(2026, 6, 30)),
            ("kwartaal", "2026-Q3", date(2026, 9, 30)),
            ("kwartaal", "2026-Q4", date(2026, 12, 31)),
        )
    )


@pytest.mark.parametrize(
    "dag,kop",
    [
        (date(2026, 5, 29), "2026-Q1-bericht · uiterlijk 30 mei 2026"),
        (date(2026, 5, 30), "2026-Q2-bericht · uiterlijk 29 aug 2026"),
        (date(2027, 4, 29), "2026-bericht · uiterlijk 30 apr 2027"),
        (date(2027, 4, 30), "2027-Q1-bericht · uiterlijk 30 mei 2027"),
    ],
)
def test_publicatiegrens_is_strikt_na_koersdatum(dag: date, kop: str) -> None:
    ctx = _context(replace(rapportinvoer(), kalender=kalender()))
    ctx.koersdatum = dag
    assert _volgmoment(ctx).splitlines()[0] == kop


def test_kwartaal_wint_bij_gelijke_publicatiegrens() -> None:
    jaar, kwartaal, *_ = kalender()
    kwartaal = replace(kwartaal, end=date(2027, 3, 1))
    ctx = _context(replace(rapportinvoer(), kalender=(jaar, kwartaal)))
    ctx.koersdatum = date(2027, 4, 29)
    assert _volgmoment(ctx).startswith("2026-Q1-bericht · uiterlijk 30 apr 2027")


@pytest.mark.parametrize(
    "koop,houd,verwacht",
    [
        (".10", "-.02", ("K(houdgrens)",)),
        ("-.02", ".10", ("K(q)",)),
        (".02", "-.02", ("K(q)", "K(houdgrens)")),
    ],
)
def test_dichtstbijzijnde_grens_op_opgeslagen_precisie(
    koop: str, houd: str, verwacht: tuple[str, ...]
) -> None:
    run: Any = run_document()
    for veld, afstand in (("koopgrens", koop), ("houdprijs", houd)):
        run["grensafstanden"][veld]["waarde"] = Decimal(afstand)
    tekst = _volgmoment(_context(rapportinvoer(run)))
    for naam in ("K(q)", "K(houdgrens)"):
        assert (naam in tekst) == (naam in verwacht)


@pytest.mark.parametrize("variant", ["kalender", "geen_kalender", "geblokkeerd", "oud", "zone"])
def test_pdf_zonder_aanbeveling_behoudt_waarden_en_statussen(
    variant: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    run: Any = run_document()
    if variant == "geblokkeerd":
        for veld in ("koopgrens", "houdprijs"):
            run["grensafstanden"][veld] = {
                "waarde": None,
                "status": "geblokkeerd",
                "redenen": ["Eigen reden " + veld],
            }
    if variant == "oud":
        del run["grensafstanden"]
    if variant == "zone":
        run["modelzone"] = {"waarde": None, "status": "geblokkeerd", "redenen": ["Eigen zonereden"]}
    invoer = replace(
        rapportinvoer(run),
        aanbeveling=None,
        kalender=() if variant == "geen_kalender" else kalender(),
    )
    data = schema8(invoer)
    tekst = data["cover"]["judgments"][-1]["text"]
    rij = next(r for r in data["audit_page"]["prepared"]["risks"] if r["name"] == "Volgmoment")
    assert rij["signal"] == "M" and rij["detail"] == tekst
    if variant == "geblokkeerd":
        assert "geblokkeerd: Eigen reden koopgrens" in tekst
        assert "geblokkeerd: Eigen reden houdprijs" in tekst
    elif variant == "oud":
        assert "niet in deze versie" in tekst
    elif variant == "zone":
        assert "modelzone geblokkeerd: Eigen zonereden" in tekst
    else:
        assert "slotkoers op of onder €100,00 (K(q))" in tekst
    assert tekst.startswith(
        "geen boekjaarkalender"
        if variant == "geen_kalender"
        else "2026-Q3-bericht · uiterlijk 29 nov 2026"
    )
    getekend: dict[int, list[str]] = {1: [], 5: []}
    cover_text, audit_text = cover.Pen.text, Drawing.text

    def p1(self: Any, content: Any, *args: Any, **kwargs: Any) -> float:
        getekend[1].append(str(content))
        return cover_text(self, content, *args, **kwargs)

    def p5(self: Any, content: Any, *args: Any, **kwargs: Any) -> float:
        if self.prefix == "Verantwoording":
            getekend[5].append(str(content))
        return audit_text(self, content, *args, **kwargs)

    monkeypatch.setattr(cover.Pen, "text", p1)
    monkeypatch.setattr(Drawing, "text", p5)
    (tmp_path / "volgmoment.pdf").write_bytes(render(data))
    assert "VOLGMOMENT · M" in getekend[1]
    for deel in tekst.splitlines():
        assert deel in getekend[1]
        assert any(deel in regel for regel in getekend[5])
