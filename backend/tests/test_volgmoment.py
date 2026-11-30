"""Volgmoment uit kalender en ongeronde opgeslagen grensafstanden, inclusief PDF-terugval."""

from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Literal, cast
from uuid import uuid4

import pytest
from rapport_fixture import rapportinvoer, run_document

from aimm.application.rapport_schema import _context, _volgmoment, schema8
from aimm.evidence.contracts import FiscalPeriod
from aimm.report import cover, render
from aimm.report.canvas import Drawing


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
