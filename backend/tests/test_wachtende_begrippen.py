"""Waarop een open vereiste regel zonder documentwaarde wacht (spec 37), zonder database.

Risico: Bevestiging noemt een verkeerde oorzaak, of geeft een wacht aan een regel waar
`attention` al zegt waarom (een documentwaarde of een begrip met bron E).
Ook: cijfers lezen vraagt `bruto_schuld_totaal` alleen zonder getelde bronwaarde.
"""

from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import uuid4

from aimm.application.bootstrap import GELEZEN, VERPLICHTING
from aimm.evidence.completeness import open_requirements, overview, row_waits
from aimm.evidence.contracts import (
    ConfirmationResult,
    Document,
    DocumentExtraction,
    FigureRejection,
    FigureRun,
    FigureRunStatus,
    FinancialObservation,
    FiscalPeriod,
    OverviewRow,
    OverviewValue,
    ReportCandidateResult,
    ReportPeriod,
    ReportSearch,
    RowWait,
    SourceValue,
)

_NOW = datetime(2026, 12, 4, tzinfo=UTC)
_CALENDAR = tuple(
    FiscalPeriod("boekjaar", str(year), date(year, 1, 1), date(year, 12, 31), "ESEF")
    for year in range(2019, 2026)
)
_REFERENCE = date(2026, 6, 1)
_2023 = ReportPeriod("boekjaar", "2023", date(2023, 1, 1), date(2023, 12, 31))
_KEY = ("netto_omzet", "2023")


def _rows() -> tuple[OverviewRow, ...]:
    return overview(
        _CALENDAR,
        ConfirmationResult((), ()),
        (),
        reference_date=_REFERENCE,
        obligations=VERPLICHTING,
    ).rows


def _search(
    *candidates: ReportCandidateResult, periods: tuple[ReportPeriod, ...] = (_2023,)
) -> ReportSearch:
    return ReportSearch(
        uuid4(), uuid4(), "gereed", _NOW, "codex", periods, _NOW, None, None, None, candidates
    )


def _document(run: FigureRun | None = None) -> Document:
    document = Document(
        uuid4(), uuid4(), "ar23.pdf", "application/pdf", 1, "a" * 64, _NOW, "jaarverslag", None
    )
    return (
        document
        if run is None
        else replace(document, figures=replace(run, document_id=document.id))
    )


def _run(status: FigureRunStatus, *rejections: FigureRejection) -> FigureRun:
    return FigureRun(
        uuid4(),
        uuid4(),
        status,
        _NOW,
        "codex",
        _NOW,
        rejections=rejections,
    )


def _found(document: Document) -> ReportSearch:
    return _search(
        ReportCandidateResult("https://x/ar23.pdf", "2023", "toegevoegd", None, document.id)
    )


def _wait(searches: tuple[ReportSearch, ...], documents: tuple[Document, ...]) -> RowWait | None:
    return row_waits(_CALENDAR, _rows(), _REFERENCE, searches, documents, GELEZEN).get(_KEY)


def test_open_periode_geeft_ontbreekt_gedekt_niet() -> None:
    skipped = ReportCandidateResult("http://x/ar23.pdf", "2023", "overgeslagen", "geen https-adres")
    assert _wait((_search(skipped),), ()) == RowWait("ontbreekt", "2023", candidate=skipped)

    document = _document(_run("gereed"))
    wait = _wait((_found(document),), (document,))
    assert wait is not None
    assert wait.kind != "ontbreekt"


def _pages(document: Document, count: int | None) -> Document:
    extraction = DocumentExtraction(
        document.id, uuid4(), "gereed", "pdf", "1", count, 0, None, _NOW, _NOW, has_text=True
    )
    return replace(document, extraction=extraction)


def test_afwijzing_in_gereed_run_geeft_afgewezen_in_mislukte_niet() -> None:
    rejection = FigureRejection("netto_omzet", "2023", 2, "tabel onleesbaar")
    document = _pages(_document(_run("gereed", rejection)), 2)
    assert _wait((_found(document),), (document,)) == RowWait(
        "afgewezen", "2023", document.id, "jaarverslag", "2023", 2, "tabel onleesbaar"
    )

    failed = _document(replace(_run("mislukt", rejection), reason="time-out"))
    wait = _wait((_found(failed),), (failed,))
    assert wait is not None
    assert (wait.kind, wait.reason) == ("lezen", "cijfers lezen mislukt: time-out")


def test_afwijzing_buiten_het_uitgelezen_document_heeft_geen_positie() -> None:
    """Positie 3 en 0 in twee pagina's, of een onbekend aantal: Bevestiging valt terug op
    Documenten, met document en afwijsreden."""
    for position, count in ((3, 2), (0, 2), (2, None)):
        rejection = FigureRejection("netto_omzet", "2023", position, "tabel onleesbaar")
        document = _pages(_document(_run("gereed", rejection)), count)
        assert _wait((_found(document),), (document,)) == RowWait(
            "afgewezen", "2023", document.id, "jaarverslag", "2023", None, "tabel onleesbaar"
        ), (position, count)


def test_gedekt_zonder_gereed_run_is_lezen_met_gereed_run_geen_waarde() -> None:
    unread = _document()
    assert _wait((_found(unread),), (unread,)) == RowWait(
        "lezen", "2023", unread.id, "jaarverslag", "2023", reason="nog niet gelezen"
    )

    read = _document(_run("gereed"))
    assert _wait((_found(read),), (read,)) == RowWait(
        "geen_waarde", "2023", read.id, "jaarverslag", "2023", read_at=_NOW
    )


def test_ongevraagd_label_is_niet_gezocht_gevraagd_niet() -> None:
    assert _wait((), ()) == RowWait("niet_gezocht", "2023")

    other = ReportPeriod("boekjaar", "2024", date(2024, 1, 1), date(2024, 12, 31))
    assert _wait((_search(periods=(other,)),), ()) == RowWait("niet_gezocht", "2023")
    assert _wait((_search(),), ()) == RowWait("ontbreekt", "2023", candidate=None)


def test_documentwaarde_en_bron_e_krijgen_geen_wacht() -> None:
    rows = _rows()
    observation = FinancialObservation(
        "netto_omzet", "boekjaar", date(2023, 12, 31), Decimal(1), "bedrag", "EUR", "ar23.pdf p. 1"
    )
    value = OverviewValue(SourceValue("document", str(uuid4()), observation), None)
    waiting = tuple(
        replace(row, status="één bron", values=(value,))
        if (row.concept, row.calendar_label) == _KEY
        else row
        for row in rows
    )
    waits = row_waits(_CALENDAR, waiting, _REFERENCE, (), (), GELEZEN)
    assert _KEY not in waits
    assert ("netto_omzet", "2022") in waits

    open_rows = open_requirements(_CALENDAR, rows, _REFERENCE, GELEZEN)
    # Alleen wat de leesbehoefte declareert, staat open (begrippen-voor-het-oordeel).
    assert any(row.concept == "netto_omzet" for row in open_rows)
    assert any(row.concept == "segmentcijfers" for row in rows)
    assert not any(row.concept == "segmentcijfers" for row in open_rows)
    assert any(row.concept == "contractverplichtingen" for row in rows)
    assert not any(row.concept == "contractverplichtingen" for row in open_rows)


def test_bruto_schuld_totaal_alleen_zonder_getelde_bronwaarde_aan_het_document() -> None:
    # Bugfix dataset-voor-elk-aandeel, regel 2: zonder EODHD- en ESEF-waarde vraagt cijfers
    # lezen het totaal aan het jaarverslag; een getelde EODHD-waarde blijft ongemoeid.
    rows = _rows()
    year_end = date(2025, 12, 31)
    asked = {
        row.on_date
        for row in open_requirements(_CALENDAR, rows, _REFERENCE, GELEZEN)
        if row.concept == "bruto_schuld_totaal"
    }
    assert year_end in asked

    observation = FinancialObservation(
        "bruto_schuld_totaal", "boekjaar", year_end, Decimal(1), "bedrag", "EUR", "eodhd"
    )
    value = OverviewValue(SourceValue("eodhd", str(uuid4()), observation), None)
    counted = tuple(
        replace(row, status="één bron", values=(value,), usable=True)
        if row.concept == "bruto_schuld_totaal" and row.on_date == year_end
        else row
        for row in rows
    )
    assert not any(
        row.concept == "bruto_schuld_totaal" and row.on_date == year_end
        for row in open_requirements(_CALENDAR, counted, _REFERENCE, GELEZEN)
    )
