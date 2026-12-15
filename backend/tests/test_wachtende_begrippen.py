"""Waarop een open vereiste regel zonder documentwaarde wacht (spec 37), zonder database.

Risico: Bevestiging noemt een verkeerde oorzaak, of geeft een wacht aan een regel waar
`attention` al zegt waarom (een documentwaarde of een begrip met bron E).
Ook: cijfers lezen vraagt `bruto_schuld_totaal` alleen zonder getelde bronwaarde.
"""

from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from unittest.mock import Mock, patch
from uuid import uuid4

import pytest
from test_aandelenstand_peildatum import _split
from test_bevestiging import eodhd
from test_kwartaalopening_document import _bericht, _berichtbalans
from test_modelvorm import _evidence

from aimm.application.bootstrap import VERPLICHTING
from aimm.application.evidence import Evidence
from aimm.evidence.contracts import (
    CalculationCurrency,
    ConfirmationResult,
    DeliveryRevision,
    Document,
    DocumentExtraction,
    FigureRejection,
    FigureRequest,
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
    SecFact,
    SourceListings,
    SourceValue,
)
from aimm.normalization.api import FiscalInputs
from aimm.normalization.completeness import confirm, open_requirements, overview, row_waits

_NOW = datetime(2026, 12, 4, tzinfo=UTC)
_CALENDAR = tuple(
    FiscalPeriod("boekjaar", str(year), date(year, 1, 1), date(year, 12, 31), "ESEF")
    for year in range(2019, 2026)
)
_REFERENCE = date(2026, 6, 1)
_2025 = ReportPeriod("boekjaar", "2025", date(2025, 1, 1), date(2025, 12, 31))
_KEY = ("netto_omzet", "2025")


def _rows() -> tuple[OverviewRow, ...]:
    return overview(
        _CALENDAR,
        ConfirmationResult((), ()),
        (),
        reference_date=_REFERENCE,
        obligations=VERPLICHTING,
    ).rows


def _search(
    *candidates: ReportCandidateResult, periods: tuple[ReportPeriod, ...] = (_2025,)
) -> ReportSearch:
    return ReportSearch(
        uuid4(), uuid4(), "gereed", _NOW, "codex", periods, _NOW, None, None, None, candidates
    )


def _document(run: FigureRun | None = None) -> Document:
    document = Document(
        uuid4(), uuid4(), "ar25.pdf", "application/pdf", 1, "a" * 64, _NOW, "jaarverslag", None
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


def _found(document: Document, period: ReportPeriod = _2025) -> ReportSearch:
    return _search(
        ReportCandidateResult("https://x/ar25.pdf", period.label, "toegevoegd", None, document.id),
        periods=(period,),
    )


def _wait(searches: tuple[ReportSearch, ...], documents: tuple[Document, ...]) -> RowWait | None:
    return row_waits(_rows(), searches, documents).get(_KEY)


def test_open_periode_geeft_ontbreekt_gedekt_niet() -> None:
    skipped = ReportCandidateResult("http://x/ar25.pdf", "2025", "overgeslagen", "geen https-adres")
    assert _wait((_search(skipped),), ()) == RowWait("ontbreekt", "2025", candidate=skipped)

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
    rejection = FigureRejection("netto_omzet", "2025", 2, "tabel onleesbaar")
    document = _pages(_document(_run("gereed", rejection)), 2)
    assert _wait((_found(document),), (document,)) == RowWait(
        "afgewezen", "2025", document.id, "jaarverslag", "2025", 2, "tabel onleesbaar"
    )

    failed = _document(replace(_run("mislukt", rejection), reason="time-out"))
    wait = _wait((_found(failed),), (failed,))
    assert wait is not None
    assert (wait.kind, wait.reason) == ("lezen", "cijfers lezen mislukt: time-out")


def test_afwijzing_buiten_het_uitgelezen_document_heeft_geen_positie() -> None:
    """Positie 3 en 0 in twee pagina's, of een onbekend aantal: Bevestiging valt terug op
    Documenten, met document en afwijsreden."""
    for position, count in ((3, 2), (0, 2), (2, None)):
        rejection = FigureRejection("netto_omzet", "2025", position, "tabel onleesbaar")
        document = _pages(_document(_run("gereed", rejection)), count)
        assert _wait((_found(document),), (document,)) == RowWait(
            "afgewezen", "2025", document.id, "jaarverslag", "2025", None, "tabel onleesbaar"
        ), (position, count)


def test_gedekt_zonder_gereed_run_is_lezen_met_gereed_run_geen_waarde() -> None:
    unread = _document()
    assert _wait((_found(unread),), (unread,)) == RowWait(
        "lezen", "2025", unread.id, "jaarverslag", "2025", reason="nog niet gelezen"
    )

    read = _document(_run("gereed"))
    assert _wait((_found(read),), (read,)) == RowWait(
        "geen_waarde", "2025", read.id, "jaarverslag", "2025", read_at=_NOW
    )


def test_ongevraagd_label_is_niet_gezocht_gevraagd_niet() -> None:
    assert _wait((), ()) == RowWait("niet_gezocht", "2025")

    other = ReportPeriod("boekjaar", "2024", date(2024, 1, 1), date(2024, 12, 31))
    assert _wait((_search(periods=(other,)),), ()) == RowWait("niet_gezocht", "2025")
    assert _wait((_search(),), ()) == RowWait("ontbreekt", "2025", candidate=None)


def test_documentwaarde_en_bron_e_krijgen_geen_wacht() -> None:
    rows = _rows()
    observation = FinancialObservation(
        "netto_omzet", "boekjaar", date(2025, 12, 31), Decimal(1), "bedrag", "EUR", "ar25.pdf p. 1"
    )
    value = OverviewValue(SourceValue("document", str(uuid4()), observation), None)
    waiting = tuple(
        replace(row, status="één bron", values=(value,))
        if (row.concept, row.calendar_label) == _KEY
        else row
        for row in rows
    )
    waits = row_waits(waiting, (), ())
    assert _KEY not in waits
    assert ("netto_omzet", "2022") not in waits

    open_rows = open_requirements(rows)
    omzet = [row for row in open_rows if row.concept == "netto_omzet"]
    assert [row.calendar_label for row in omzet] == ["2025"]
    assert not any(row.concept == "rentelasten_totaal" for row in open_rows)
    assert not open_requirements([replace(omzet[0], concept="slotkoers")])
    assert any(row.concept == "segmentcijfers" for row in rows)
    assert not any(row.concept == "segmentcijfers" for row in open_rows)
    assert any(row.concept == "contractverplichtingen" for row in rows)
    assert not any(row.concept == "contractverplichtingen" for row in open_rows)


def test_bruto_schuld_totaal_alleen_zonder_getelde_bronwaarde_aan_het_document() -> None:
    # Bugfix dataset-voor-elk-aandeel, regel 2: zonder EODHD- en ESEF-waarde vraagt cijfers
    # lezen het totaal aan het jaarverslag; een getelde EODHD-waarde blijft ongemoeid.
    rows = _rows()
    year_end = date(2025, 12, 31)
    asked = {row.on_date for row in open_requirements(rows) if row.concept == "bruto_schuld_totaal"}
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
        for row in open_requirements(counted)
    )


def test_zoeken_en_lezen_volgen_hetzelfde_gat_ook_met_peildatum() -> None:
    store = Mock()
    document = _kwartaalbericht(store)
    store.passages.return_value = ("Net sales",)
    evidence = Evidence(store, Mock(), obligations={"netto_omzet": VERPLICHTING["netto_omzet"]})
    bedrijf, effect = uuid4(), document.security_id
    listings = SourceListings(None, uuid4())
    vorig = ReportPeriod("boekjaar", "2024", date(2024, 1, 1), date(2024, 12, 31))
    open_vorig = _search(periods=(vorig,))

    def vraag(*searches: ReportSearch) -> FigureRequest:
        store.report_searches.return_value = [open_vorig, *searches]
        request = evidence.figure_request(
            bedrijf, effect, document.id, uuid4(), listings, _NOW, "Proef"
        )
        assert isinstance(request, FigureRequest)
        assert not request.texts
        return request

    inputs = FiscalInputs(
        _CALENDAR,
        (),
        (),
        (),
        ConfirmationResult((), ()),
        CalculationCurrency("EUR", "2025"),
        {},
        {},
    )
    with patch.object(evidence, "_read", return_value=(Mock(), inputs)) as read:
        assert not vraag(_found(document, vorig)).questions
        q4 = ReportPeriod("kwartaal", "2025-Q4", date(2025, 10, 1), _2025.end)
        assert not vraag(_found(document, q4)).questions
        assert not vraag(_found(document, replace(_2025, start=q4.start))).questions
        stand = replace(
            _bericht("voorraden", Decimal(1), (None, q4.end)),
            document_id=document.id,
            period_label=q4.label,
        )
        read.return_value = Mock(), replace(inputs, manual=(stand,))
        assert not vraag().questions
        assert [q.period for q in vraag(_found(document)).questions] == [_2025.label]
        read.return_value = Mock(), inputs
        search = evidence.start_report_search(effect, bedrijf, listings, "codex", _NOW, _REFERENCE)
        assert search.periods == (_2025,)
        for request in (vraag(_found(document)), vraag()):
            assert [(q.concept, q.period) for q in request.questions] == [_KEY]

        waarde = eodhd("netto_omzet", "100")
        read.return_value = Mock(), replace(inputs, confirmation=confirm(_CALENDAR, (waarde,)))
        assert not vraag(_found(document)).questions
        search = evidence.start_report_search(effect, bedrijf, listings, "codex", _NOW, _REFERENCE)
        assert search.periods == () and search.reason == "niets te zoeken"

    # De balansdatum van Q4 dekt wel de voorraadstand op het jaareinde.
    verplicht = {k: VERPLICHTING[k] for k in ("voorraden", "netto_omzet")}
    evidence = Evidence(store, Mock(), obligations=verplicht)
    with patch.object(evidence, "_read", return_value=(Mock(), inputs)) as read:
        (post,) = vraag(_found(document, q4)).questions
        assert (post.concept, post.start, post.end) == ("voorraden", None, q4.end)
        # De opgeslagen jaarultimo bewijst geen jaaromzet in dit kwartaalbericht.
        jaarstand = replace(stand, period_kind="boekjaar", period_label=post.period)
        read.return_value = (
            Mock(),
            replace(
                inputs,
                manual=(jaarstand,),
                confirmation=confirm(_CALENDAR, (), (jaarstand,), currency="EUR"),
            ),
        )
        assert not vraag(_found(document, q4)).questions
        assert [q.concept for q in vraag(_found(document)).questions] == ["netto_omzet"]


def _kwartaalbericht(store: Mock) -> Document:
    document = replace(_pages(_document(), 1), source_type="kwartaalbericht")
    store.document.return_value = (document, None)
    store.documents.return_value = [document]
    store.report_search_periods.return_value = {}
    store.start_report_search.side_effect = lambda search: search
    store.passages.return_value = ("Shares outstanding",)
    return document


def test_verplichte_aandelenstand_zonder_kwartaalopening() -> None:
    evidence = _evidence(None)
    store = evidence._store
    assert isinstance(store, Mock)
    document = _kwartaalbericht(store)
    bedrijf, effect = uuid4(), document.security_id
    listings = SourceListings(None, uuid4(), "EUR")
    kwartaal = ReportPeriod("kwartaal", "2026-Q3", date(2026, 7, 1), date(2026, 9, 30))
    begrip = "aandelen_uitstaand"

    def gevraagd(now: datetime = _NOW, periode: ReportPeriod = kwartaal) -> bool:
        store.report_searches.return_value = [_found(document, periode)]
        search = evidence.start_report_search(effect, bedrijf, listings, "codex", now, now.date())
        request = evidence.figure_request(
            bedrijf, effect, document.id, uuid4(), listings, now, "Proef"
        )
        assert isinstance(request, FigureRequest)
        assert not request.texts
        assert [(q.concept, q.period, q.end) for q in request.questions] == (
            [(begrip, periode.label, periode.end)] if periode in search.periods else []
        )
        return periode in search.periods

    # Q3 is afgesloten, maar Q2 kan de stand nog leveren zolang Q3 niet is gepubliceerd.
    q2 = ReportPeriod("kwartaal", "2026-Q2", date(2026, 4, 1), date(2026, 6, 30))
    oktober = datetime(2026, 10, 10, tzinfo=UTC)
    assert gevraagd(oktober, q2)
    assert gevraagd(oktober, kwartaal)
    assert gevraagd(oktober.replace(day=28), q2)
    assert not gevraagd(oktober.replace(day=29), q2)
    stand = FinancialObservation(
        begrip, "kwartaal", date(2026, 6, 30), Decimal(100), "aantal", None, "shares"
    )
    grens = _NOW.date() - timedelta(days=120)
    for einde, aantal, verwacht in (
        (grens, 100, False),
        (grens - timedelta(days=1), 100, True),
        (kwartaal.end, 0, True),
    ):
        rij = replace(stand, provider_key=einde, value=Decimal(aantal))
        store.share_candidates.return_value = ((DeliveryRevision(uuid4(), 1, _NOW, _NOW), rij),)
        assert gevraagd() is verwacht
    sec = SourceValue("sec", str(uuid4()), replace(stand, provider_key=kwartaal.end))
    with patch("aimm.application.evidence.quarter_values", return_value=((sec,), {})):
        assert not gevraagd()
    feiten = store.facts.return_value
    store.facts.return_value = replace(feiten, capital_actions=(_split(date(2026, 10, 1)),))
    assert not gevraagd()
    store.facts.return_value = feiten
    store.manual_observations.return_value = [
        replace(o, period_label="2026-Q2", period_end=stand.provider_key) for o in _berichtbalans()
    ]
    assert not gevraagd()
    store.facts.return_value = replace(feiten, capital_actions=(_split(date(2026, 7, 1)),))
    assert not gevraagd(oktober, q2)
    assert gevraagd()
    store.facts.return_value = feiten
    opgeslagen = replace(
        _bericht(begrip, Decimal(104)),
        company_id=bedrijf,
        document_id=document.id,
        document_security_id=effect,
        period_end=kwartaal.end,
    )
    store.manual_observations.return_value = [replace(opgeslagen, withdrawn_at=_NOW)]
    assert gevraagd()
    store.manual_observations.return_value = [opgeslagen]
    assert not gevraagd()


def test_ongeldige_eodhd_stand_verdringt_geen_bruikbaar_kwartaal() -> None:
    store = _evidence(None)._store
    assert isinstance(store, Mock)
    begrip = "aandelen_uitstaand"
    evidence = Evidence(store, Mock(), obligations={begrip: VERPLICHTING[begrip]})
    document = _kwartaalbericht(store)
    bedrijf, effect, levering = uuid4(), document.security_id, uuid4()
    listings = SourceListings(None, uuid4(), "EUR")
    q2 = ReportPeriod("kwartaal", "2026-Q2", date(2026, 4, 1), date(2026, 6, 30))
    store.report_searches.return_value = [_found(document, q2)]
    stand = FinancialObservation(begrip, "kwartaal", q2.end, Decimal(100), "aantal", None, "shares")
    nul = replace(stand, provider_key=date(2026, 9, 30), value=Decimal(0))
    store.share_candidates.return_value = (
        (DeliveryRevision(levering, 1, _NOW, _NOW), stand),
        (DeliveryRevision(uuid4(), 1, _NOW, _NOW), nul),
        (
            DeliveryRevision(uuid4(), 1, _NOW - timedelta(days=1), _NOW),
            replace(nul, value=Decimal(99)),
        ),
    )
    oktober = datetime(2026, 10, 10, tzinfo=UTC)

    def gezocht(now: datetime) -> bool:
        search = evidence.start_report_search(effect, bedrijf, listings, "codex", now, now.date())
        return bool(search.periods)

    assert not gezocht(oktober)
    request = evidence.figure_request(
        bedrijf, effect, document.id, uuid4(), listings, oktober, "Proef"
    )
    assert isinstance(request, FigureRequest) and not request.questions
    snapshot = evidence.prepare_selection(bedrijf, oktober.date(), oktober, listings).freeze()
    (waarde,) = [v for v in snapshot.values if v.concept == begrip and v.on_date == oktober.date()]
    assert (waarde.value, waarde.sources[0].origin) == (stand.value, str(levering))

    assert not gezocht(oktober.replace(day=28))
    assert gezocht(oktober.replace(day=29))
    feiten = store.facts.return_value
    store.facts.return_value = replace(feiten, capital_actions=(_split(date(2026, 7, 1)),))
    assert gezocht(oktober)


def test_losse_aandelenstand_blijft_leidend_na_import_voor_hetzelfde_kwartaal() -> None:
    evidence = _evidence(None)
    store = evidence._store
    assert isinstance(store, Mock)
    begrip = "aandelen_uitstaand"
    opgeslagen = _bericht(begrip, Decimal(104))
    store.manual_observations.return_value = [opgeslagen]
    store.manual_observation.return_value = opgeslagen
    bedrijf = opgeslagen.company_id
    listings = SourceListings(None, uuid4(), "EUR")
    snapshot = evidence.prepare_selection(bedrijf, _NOW.date(), _NOW, listings).freeze()
    (waarde,) = [v for v in snapshot.values if v.concept == begrip and v.on_date == _NOW.date()]
    assert (waarde.value, waarde.sources[0].origin) == (opgeslagen.value, str(opgeslagen.id))
    assert any(
        c.concept == begrip and c.on_date == _NOW.date() and c.status == "beschikbaar"
        for c in snapshot.completeness.combinations
    )

    # Later geïmporteerde EODHD-standen voor hetzelfde kwartaal blijven de lagere bron.
    for einde, aantal, melding in (
        (opgeslagen.period_end, "100", True),
        (date(2026, 9, 30), "103.48", False),
    ):
        leverancier = FinancialObservation(
            begrip, "kwartaal", einde, Decimal(aantal), "aantal", None, "shares"
        )
        store.share_candidates.return_value = (
            (DeliveryRevision(uuid4(), 1, _NOW, _NOW), leverancier),
        )
        nieuw = evidence.prepare_selection(bedrijf, _NOW.date(), _NOW, listings).freeze()
        (gekozen,) = [v for v in nieuw.values if v.concept == begrip and v.on_date == _NOW.date()]
        assert (gekozen.value, gekozen.sources[0].origin) == (opgeslagen.value, str(opgeslagen.id))
        assert (f"EODHD {aantal} (shares)" in str(gekozen.notice)) is melding

    # De bronvolgorde vergelijkt geen twee verschillende kwartalen.
    oktober = datetime(2026, 10, 10, tzinfo=UTC)
    q2 = replace(opgeslagen, period_label="2026-Q2", period_end=date(2026, 6, 30))
    store.manual_observations.return_value = [q2]
    store.manual_observation.return_value = q2
    laatste = evidence.prepare_selection(bedrijf, oktober.date(), oktober, listings).freeze()
    (actueel,) = [v for v in laatste.values if v.concept == begrip and v.on_date == oktober.date()]
    assert actueel.sources[0].source == "eodhd" and actueel.notice is None

    # Een onbevestigde nul in Q3 verdringt de nog bruikbare stand uit Q2 niet.
    store.share_candidates.return_value = (
        (DeliveryRevision(uuid4(), 1, _NOW, _NOW), replace(leverancier, value=Decimal(0))),
    )
    zonder = evidence.prepare_selection(bedrijf, oktober.date(), oktober, listings).freeze()
    (terugval,) = [v for v in zonder.values if v.concept == begrip and v.on_date == oktober.date()]
    assert terugval.sources[0].origin == str(q2.id)


def test_sec_jaarstand_vult_q4_en_gaat_voor_een_bewaard_kwartaalbericht() -> None:
    store = _evidence(None)._store
    assert isinstance(store, Mock)
    begrip = "aandelen_uitstaand"
    evidence = Evidence(store, Mock(), obligations={begrip: VERPLICHTING[begrip]})
    now = datetime(2026, 3, 15, tzinfo=UTC)
    q4 = ReportPeriod("kwartaal", "2025-Q4", date(2025, 10, 1), date(2025, 12, 31))
    document = _kwartaalbericht(store)
    bedrijf, effect = uuid4(), document.security_id
    listings = SourceListings(None, uuid4(), "EUR")
    store.report_searches.return_value = [_found(document, q4)]
    filed = date(2026, 2, 20)
    fact = SecFact("CommonStockSharesOutstanding", "shares", None, q4.end, Decimal(104))
    store.delivery_extract.return_value = replace(
        store.delivery_extract.return_value, sec_filings={(filed, "A"): [fact]}
    )
    with patch("aimm.application.evidence.sec_delivery", return_value=uuid4()):
        search = evidence.start_report_search(effect, bedrijf, listings, "codex", now, now.date())
        assert not search.periods and search.reason == "niets te zoeken"
        request = evidence.figure_request(
            bedrijf, effect, document.id, uuid4(), listings, now, "Proef"
        )
        assert isinstance(request, FigureRequest) and not request.questions and not request.texts

        opgeslagen = replace(
            _bericht(begrip, Decimal(100)),
            period_end=q4.end,
            period_label=q4.label,
            company_id=bedrijf,
            document_id=document.id,
            document_security_id=effect,
        )
        store.manual_observations.return_value = [opgeslagen]
        store.manual_observation.return_value = opgeslagen
        snapshot = evidence.prepare_selection(bedrijf, now.date(), now, listings).freeze()
        (waarde,) = [v for v in snapshot.values if v.concept == begrip and v.on_date == now.date()]
        bron = waarde.sources[0]
        assert (waarde.value, bron.source, bron.on_date, bron.available_on) == (
            Decimal(104),
            "sec",
            q4.end,
            filed,
        )
        assert "document 100" in str(waarde.notice)


@pytest.mark.parametrize(
    ("aantal", "dag"),
    [(104, date(2026, 3, 15)), (0, date(2026, 3, 15)), (-1, date(2026, 3, 15)), (0, _2025.end)],
)
def test_documentstand_op_jaareinde_dekt_q4_en_gaat_voor_eodhd(aantal: int, dag: date) -> None:
    store = _evidence(None)._store
    assert isinstance(store, Mock)
    begrip = "aandelen_uitstaand"
    evidence = Evidence(store, Mock(), obligations={begrip: VERPLICHTING[begrip]})
    now = datetime.combine(dag, datetime.min.time(), UTC)
    feiten = store.facts.return_value
    store.facts.return_value = replace(
        feiten, financials=tuple(r for r in feiten.financials if r.concept != begrip)
    )
    document = _kwartaalbericht(store)
    bedrijf, effect = uuid4(), document.security_id
    listings = SourceListings(None, uuid4(), "EUR")
    jaar = replace(
        _bericht(begrip, Decimal(aantal)),
        company_id=bedrijf,
        document_security_id=effect,
        period_kind="boekjaar",
        period_label=_2025.label,
        period_end=_2025.end,
    )
    store.manual_observations.return_value = [jaar]
    store.manual_observation.return_value = jaar
    q4 = ReportPeriod("kwartaal", "2025-Q4", date(2025, 10, 1), jaar.period_end)
    store.report_searches.return_value = [_found(document, q4)]
    search = evidence.start_report_search(effect, bedrijf, listings, "codex", now, now.date())
    request = evidence.figure_request(bedrijf, effect, document.id, uuid4(), listings, now, "Proef")
    assert isinstance(request, FigureRequest) and not request.texts
    if aantal > 0:
        assert not search.periods and search.reason == "niets te zoeken"
        assert not request.questions
    else:
        assert q4 in search.periods
        assert [(q.concept, q.period) for q in request.questions] == [(begrip, q4.label)]

    rij = FinancialObservation(
        begrip, "kwartaal", jaar.period_end, Decimal(100), "aantal", None, "shares"
    )
    store.share_candidates.return_value = ((DeliveryRevision(uuid4(), 1, _NOW, _NOW), rij),)
    snapshot = evidence.prepare_selection(bedrijf, now.date(), now, listings).freeze()
    (stand,) = [v for v in snapshot.values if v.concept == begrip and v.on_date == now.date()]
    if aantal > 0:
        assert (stand.value, stand.sources[0].origin) == (jaar.value, str(jaar.id))
        assert "EODHD 100 (shares)" in str(stand.notice)
    else:
        assert (stand.value, stand.sources[0].source) == (rij.value, "eodhd")
