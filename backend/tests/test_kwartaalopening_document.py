"""Bewaarde kwartaalwaarden vullen de opening aan. De opening mag geen kwartalen mengen
en de TTM moet de juiste vergelijkende periode gebruiken.
"""

import json
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import cast
from uuid import uuid4

import pytest
from test_aannames_beeld import _run
from test_eerste_analyse import Omgeving
from test_marktinvoer import PROFIEL, P, aannames
from test_opening_peildatum import (
    AHOLD_Q3,
    KWARTAAL,
    VORIG_KWARTAAL,
    Y2025,
    _jaaromzet,
    _kwartaalrij,
    _selectie,
    _vorige_ttm_levering,
    _zonder_opening,
)

from aimm.analytics.analyse import aannames_in_beeld
from aimm.analytics.run_contracts import Document
from aimm.analytics.runs import los_op
from aimm.application.use_cases import snapshot_invoer
from aimm.evidence.contracts import (
    FigureProposal,
    FigureQuestion,
    FiscalPeriod,
    ManualObservation,
    SnapshotSource,
    SnapshotValue,
    SourceValue,
)
from aimm.normalization.api import _period_mismatch
from aimm.normalization.completeness import _CONCEPTS, opening_balance, opening_values, ttm_values
from aimm.normalization.figures import check_cells, column_dates
from aimm.normalization.mapping import quarter_filing_dates

D = Decimal
ONTBREKEND = ("liquide_middelen", "schulden_aan_leveranciers")


def _documentstand(concept: str, einde: date, waarde: Decimal) -> ManualObservation:
    return ManualObservation(
        id=uuid4(),
        company_id=uuid4(),
        concept=concept,
        period_kind="kwartaal",
        period_label="2026-Q3",
        period_start=None,
        period_end=einde,
        value=waarde,
        unit="bedrag",
        currency="EUR",
        document_id=uuid4(),
        document_security_id=uuid4(),
        filename="q3.txt",
        media_type="text/plain",
        position=2,
        reason="Automatisch uit document",
        recorded_at=datetime(2026, 11, 1, tzinfo=UTC),
    )


def _deels() -> list[SourceValue]:
    rijen = [_kwartaalrij(c, VORIG_KWARTAAL, v) for c, v in AHOLD_Q3.items()]
    return rijen + [
        _kwartaalrij(c, KWARTAAL, v) for c, v in AHOLD_Q3.items() if c not in ONTBREKEND
    ]


@pytest.mark.parametrize("einde", [date(2026, 9, 27), VORIG_KWARTAAL])
def test_documentwaarde_binnen_31_dagen_vult_de_opening_aan(einde: date) -> None:
    documenten = [_documentstand(c, einde, AHOLD_Q3[c]) for c in ONTBREKEND]
    waarden, uitspraken, posten = opening_balance(
        (Y2025,), _deels(), P, currency="EUR", manual=documenten
    )
    if einde == VORIG_KWARTAAL:  # een ander kwartaal vult niet aan: de opening slaat over
        assert uitspraken == ()
        assert {s.on_date for v in waarden for s in v.sources} == {VORIG_KWARTAAL}
        assert all("schulden_aan_leveranciers ontbreekt" in str(v.notice) for v in waarden)
        return
    assert uitspraken == ()
    assert {v.concept: v.value for v in waarden} == AHOLD_Q3
    assert posten["liquide_middelen"].source_date == einde
    assert posten["liquide_middelen"].reason is None
    assert posten["bruto_schuld_totaal"].source_date == KWARTAAL
    # Alle vijf posten delen de EODHD-balansdatum; de aangevulde rusten op het document.
    assert {s.on_date for v in waarden for s in v.sources} == {KWARTAAL}
    bronnen = {v.concept: v.sources[0].source for v in waarden}
    assert {c for c, s in bronnen.items() if s == "document"} == set(ONTBREKEND)
    assert all(v.document_confirmed == (v.concept in ONTBREKEND) for v in waarden)


def test_een_nul_in_het_document_vult_de_opening_aan() -> None:
    """Een expliciet gedrukte nul (met citaat) is geen onbevestigde leveranciersnul; een
    EODHD-nul op een openingspost blijft ongeldig."""
    documenten = [_documentstand(c, KWARTAAL, D(0)) for c in ONTBREKEND]
    waarden, uitspraken = opening_values((Y2025,), _deels(), P, currency="EUR", manual=documenten)
    assert uitspraken == ()
    assert {v.concept: v.value for v in waarden if v.concept in ONTBREKEND} == {
        c: D(0) for c in ONTBREKEND
    }
    rijen = [*_deels(), _kwartaalrij("schulden_aan_leveranciers", KWARTAAL, D(0))]
    alleen_kas = documenten[:1]
    waarden, uitspraken = opening_values((Y2025,), rijen, P, currency="EUR", manual=alleen_kas)
    assert uitspraken == ()
    assert {s.on_date for v in waarden for s in v.sources} == {VORIG_KWARTAAL}
    assert all("leveranciersnul" in str(v.notice) for v in waarden)


@pytest.mark.parametrize(
    ("kop", "datums"),
    [
        ("Sep 27, 2026", (date(2026, 9, 27),)),
        ("27 september 2026", (date(2026, 9, 27),)),
        ("2026-09-27", (date(2026, 9, 27),)),
        ("September 2026", (date(2026, 9, 30),)),
        ("Q3 2026", ()),
        ("30/09/2026", (date(2026, 9, 30),)),
        ("30-09-2026", (date(2026, 9, 30),)),
        ("30.09.2026", (date(2026, 9, 30),)),
        ("05/09/2026", ()),  # dag en maand allebei 12 of lager: dubbelzinnig
    ],
)
def test_kolomkop_noemt_haar_balansdatum(kop: str, datums: tuple[date, ...]) -> None:
    assert column_dates(kop) == datums


# De balanspassage van de ASML Financial Statements US GAAP Q3 2026 (EX-99.3) zoals de extractie
# haar levert: de kolomkoppen staan gesplitst ("Dec 31, Sep 27," ... "2025 2026").
ASML_BALANS = (
    "Dec 31, Sep 27, (Unaudited, €, in millions) 2025 2026 Assets Cash and cash equivalents "
    "12,916.0 8,030.9 Short-term investments 405.9 4,704.2 Accounts receivable, net 3,023.0 "
    "9,252.8 Inventories, net 11,429.3 11,907.3 Total current assets 30,616.1 37,025.9 "
    "Dec 31, Sep 27, (Unaudited, €, in millions) 2025 2026 Liabilities and shareholders' "
    "equity Current liabilities 24,263.9 24,904.3 Total current liabilities 24,263.9 24,904.3"
)


@pytest.mark.parametrize(
    ("kop", "getoond", "reden"),
    [
        ("Sep 27, 2026", "8,030.9", None),
        ("Dec 31, 2025", "12,916.0", "geen balansdatum binnen 31 dagen van 2026-09-30"),
    ],
)
def test_asml_balanskolom_van_27_september_telt_voor_2026_q3(
    kop: str, getoond: str, reden: str | None
) -> None:
    """De kolom van 27 september staat binnen 31 dagen van 30 september, ook al staat de kop in
    de echte passage gesplitst; de vergelijkende kolom van 31 december 2025 telt niet."""
    vraag = FigureQuestion("liquide_middelen", "", "", "2026-Q3", None, KWARTAAL, 31)
    periode = FiscalPeriod("kwartaal", "2026-Q3", date(2026, 7, 1), KWARTAAL, "document")
    voorstel = FigureProposal(
        "liquide_middelen", "2026-Q3", 1, "Cash and cash equivalents", kop, getoond,
        1_000_000, "EUR",
    )  # fmt: skip
    # De extractie scheidt de cellen met één spatie; label en getal binden toch (R2-F2).
    gecontroleerd = check_cells(voorstel, (ASML_BALANS,), _CONCEPTS["liquide_middelen"])
    assert not isinstance(gecontroleerd, str), gecontroleerd
    assert gecontroleerd[0][1].value == D(getoond.replace(",", "")) * 1_000_000
    afwijking = _period_mismatch(vraag, periode, voorstel)
    assert afwijking is None if reden is None else reden in (afwijking or "")


@pytest.mark.parametrize(
    ("label", "getoond", "regel"),
    [
        ("Cash and cash equivalents", "405.9", ASML_BALANS),  # getal van de volgende regel
        ("Cash and cash equivalents", "916.0", ASML_BALANS),  # deel van een cel
        ("Total assets", "234", "Total assets 1 234 5 678 Equity 9"),  # duizendtalspatie
    ],
)
def test_enkele_spatie_bindt_alleen_een_hele_cel_na_het_label(
    label: str, getoond: str, regel: str
) -> None:
    voorstel = FigureProposal(
        "liquide_middelen", "2026-Q3", 1, label, "Sep 27, 2026", getoond, 1_000_000, "EUR"
    )
    pagina = "Sep 27, (Unaudited, €, in millions) 2026 " + regel
    assert isinstance(check_cells(voorstel, (pagina,), _CONCEPTS["liquide_middelen"]), str)


@pytest.mark.parametrize(
    ("kop", "telt"), [("30/09/2026", True), ("31/12/2025", False), ("05/09/2026", False)]
)
def test_numerieke_kolomkop_telt_alleen_binnen_31_dagen(kop: str, *, telt: bool) -> None:
    """Een kolom 30/09/2026 draagt 2026-Q3; de vergelijkingskolom 31/12/2025 en een
    dubbelzinnige numerieke datum nooit."""
    vraag = FigureQuestion("schulden_aan_leveranciers", "", "", "2026-Q3", None, KWARTAAL, 31)
    periode = FiscalPeriod("kwartaal", "2026-Q3", date(2026, 7, 1), KWARTAAL, "document")
    voorstel = FigureProposal(
        "schulden_aan_leveranciers", "2026-Q3", 1, "Trade payables", kop, "2,500",
        1_000_000, "EUR",
    )  # fmt: skip
    assert (_period_mismatch(vraag, periode, voorstel) is None) == telt


# --- Nieuwste kwartaal uit het kwartaalbericht (bugfix nieuwste-kwartaal-uit-kwartaalbericht) ---

BERICHT = date(2026, 9, 27)  # 2026-Q3 van het 52/53-weekse boekjaar na Y2025
BERICHT_ID = uuid4()
YTD = (date(2025, 12, 29), BERICHT)
VORIG_YTD = (Y2025.start, date(2025, 9, 28))


def test_filing_date_is_het_publicatiesignaal_van_een_kwartaalrij() -> None:
    levering = {
        "Financials": {
            "Balance_Sheet": {"quarterly": {"2026-10-31": {"filing_date": "2026-12-08"}}},
            "Income_Statement": {"quarterly": {"2026-10-31": {"filing_date": "2026-12-09"}}},
            "Cash_Flow": {"quarterly": {"2026-08-02": {"filing_date": None}}},
        }
    }
    assert quarter_filing_dates(json.dumps(levering)) == {date(2026, 10, 31): date(2026, 12, 8)}


def _bericht(
    concept: str,
    waarde: Decimal,
    periode: tuple[date | None, date] = (None, BERICHT),
) -> ManualObservation:
    start, einde = periode
    stand = replace(
        _documentstand(concept, einde, waarde), period_start=start, document_id=BERICHT_ID
    )
    if concept == "aandelen_uitstaand":
        return replace(stand, unit="aantal", currency=None)
    return stand


def _berichtbalans(posten: int = 5) -> list[ManualObservation]:
    balans = [_bericht(c, v) for c, v in list(AHOLD_Q3.items())[:posten]]
    return [*balans, _bericht("aandelen_uitstaand", D(104_000_000))]


@pytest.mark.parametrize("sleutels", [(), (KWARTAAL,)], ids=["zonder rij", "nul geldig"])
def test_kwartaalbericht_opent_zonder_bruikbare_eodhd_balans(sleutels: tuple[date, ...]) -> None:
    vorig = [_kwartaalrij(c, VORIG_KWARTAAL, v) for c, v in AHOLD_Q3.items()]
    waarden, uitspraken = opening_values(
        (Y2025,), vorig, P, sleutels, "EUR", manual=_berichtbalans()
    )
    assert uitspraken == ()
    aandelen = {"aandelen_uitstaand": D(104_000_000)}
    assert {v.concept: v.value for v in waarden} == AHOLD_Q3 | aandelen
    assert {(s.source, s.on_date) for v in waarden for s in v.sources} == {("document", BERICHT)}
    # Met vier berichtposten blijft de terugval van run 490: opening op het vorige kwartaal.
    waarden, _ = opening_values((Y2025,), vorig, P, sleutels, "EUR", manual=_berichtbalans(4))
    assert {(s.source, s.on_date) for v in waarden for s in v.sources} == {
        ("eodhd", VORIG_KWARTAAL)
    }


def test_ttm_uit_het_kwartaalbericht_is_boekjaar_plus_ytd_min_vorig_ytd() -> None:
    jaaromzet = SnapshotValue(
        "netto_omzet", Y2025.period, None, D(100), "bedrag", "EUR", "bevestigd",
        (SnapshotSource("esef", "F1", "Revenue", D(100)),), document_confirmed=True,
    )  # fmt: skip
    ytd = [_bericht("netto_omzet", D(80), YTD), _bericht("netto_omzet", D(70), VORIG_YTD)]
    balans = _berichtbalans()
    bericht = balans + ytd
    opening, _ = opening_values((Y2025,), [], P, (), "EUR", manual=bericht)
    ttm, uitspraken = ttm_values(
        (Y2025,), [], P, opening, "EUR", year_values=(jaaromzet,), manual=bericht
    )
    (omzet,) = ttm
    assert omzet.value == D(110) and omzet.on_date == P
    assert [s.source for s in omzet.sources] == ["document", "document", "esef"]
    assert {s.on_date for s in omzet.sources} == {BERICHT}
    assert "netto_omzet" not in {u.concept for u in uitspraken}

    # Ontbreekt de vergelijkingskolom in dit bericht, dan telt een YTD uit een ander bericht niet.
    ander = replace(ytd[1], document_id=uuid4())
    for zonder_vorig in ([*balans, ytd[0]], [*balans, ytd[0], ander]):
        ttm, uitspraken = ttm_values(
            (Y2025,), [], P, opening, "EUR", year_values=(jaaromzet,), manual=zonder_vorig
        )
        assert ttm == ()
        reden = {u.concept: u.reason for u in uitspraken}["netto_omzet"]
        assert reden == "TTM ontbreekt: YTD 2025-Q3-YTD ontbreekt in het kwartaalbericht."


def test_documentdatum_blijft_in_de_bronnen_van_de_opening() -> None:
    env = Omgeving()
    dag = date(2026, 9, 27)
    documenten = [_documentstand(c, dag, AHOLD_Q3[c]) for c in ONTBREKEND]
    feiten, _, posten = opening_balance((Y2025,), _deels(), P, currency="EUR", manual=documenten)
    vast = _selectie(env, (*env.snapshot.values, *feiten), posten).freeze()
    invoer = snapshot_invoer(env.dossier, vast)
    _, opgelost = los_op(_zonder_opening(aannames()), invoer, PROFIEL)
    assert cast(Document, opgelost["openingsdatum"])["datum"] == str(KWARTAAL)
    herkomst = cast(Document, opgelost["herkomst"])
    for veld in ("opening.cash", "opening.werkkapitaal"):
        bronnen = cast(list[Document], cast(Document, herkomst[veld])["bronnen"])
        assert [b["datum"] for b in bronnen if b["bron"] == "document"] == [str(dag)]


def test_eerdere_omzet_aanwezig_maar_niet_vergelijkbaar_met_bericht() -> None:
    jaren, bronnen = _vorige_ttm_levering("400")
    jaar = _jaaromzet(jaren[-1], "440")
    ytd = [
        replace(_bericht("netto_omzet", D(bedrag), (date(j, 1, 1), date(j, 9, 30))), currency="USD")
        for j, bedrag in ((2026, 375), (2025, 330))
    ]
    balans, _, posten = opening_balance(jaren, bronnen, P, currency="USD")
    ttm, _ = ttm_values(jaren, bronnen, P, balans, "USD", year_values=(jaar,), manual=ytd)
    vast = _selectie(Omgeving(), (*balans, jaar, *ttm), posten).freeze()
    assert any(v.use == "groeivergelijking" and v.value == 430 for v in vast.values)
    assert (
        next(v for v in ttm if v.concept == "netto_omzet" and v.on_date == P).sources[0].source
        == "document"
    )
    assert vast.meaning and vast.meaning.opening and not vast.meaning.opening.revenue_pair
    beeld = aannames_in_beeld(_run(), vast, set())
    assert beeld.ttm_groei is None
    assert beeld.ttm_reden and "niet vergelijkbaar" in beeld.ttm_reden
    assert beeld.ttm_reden == vast.meaning.opening.revenue_pair_reason
