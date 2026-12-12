"""Kwartaalopening uit het kwartaalbericht: een deels geldige EODHD-kwartaalbalans vraagt de
ontbrekende posten aan het kwartaalbericht en een documentwaarde vult de opening aan.

Risico's: een opening die posten van verschillende kwartalen mengt, een volledige balans die
toch iets extra vraagt of anders uitkomt, een balans zonder geldige post die toch opent, en een
documentwaarde die de opening niet haalt, zodat de TTM-omzet ontbreekt.
"""

import json
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from test_documentcijfers_integration import ScriptedReader, _values, reader, runtime
from test_evidence_integration import FakeEodhd, _import
from test_marktinvoer import P
from test_opening_peildatum import (
    AHOLD_Q3,
    KWARTAAL,
    VORIG_KWARTAAL,
    Y2025,
    _kwartaalrij,
    _ttm_levering,
)
from test_security_identity import AHOLD
from test_waarneming_integration import _HEADERS, _client, _documents, _record, _security

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.evidence.actualiteit import periods_until, search_labels
from aimm.evidence.api import _period_mismatch
from aimm.evidence.completeness import _CONCEPTS, opening_gaps, opening_values, ttm_values
from aimm.evidence.contracts import (
    FigureProposal,
    FigureQuestion,
    FiscalPeriod,
    ManualObservation,
    ReportCandidateResult,
    ReportPeriod,
    ReportSearch,
    SnapshotSource,
    SnapshotValue,
    SourceValue,
)
from aimm.evidence.figures import check_cells, column_dates
from aimm.evidence.normalization import quarter_filing_dates

__all__ = ("reader", "runtime")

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


def test_alleen_ontbrekende_posten_van_een_deels_geldige_balans_worden_gevraagd() -> None:
    assert opening_gaps((Y2025,), _deels(), P, currency="EUR") == (KWARTAAL, ONTBREKEND)
    volledig = [_kwartaalrij(c, KWARTAAL, v) for c, v in AHOLD_Q3.items()]
    assert opening_gaps((Y2025,), volledig, P, currency="EUR") is None
    zonder = [_kwartaalrij("eigen_vermogen", KWARTAAL, D(1))]
    assert opening_gaps((Y2025,), zonder, P, currency="EUR") is None


@pytest.mark.parametrize("einde", [date(2026, 9, 27), VORIG_KWARTAAL])
def test_documentwaarde_binnen_31_dagen_vult_de_opening_aan(einde: date) -> None:
    documenten = [_documentstand(c, einde, AHOLD_Q3[c]) for c in ONTBREKEND]
    waarden, uitspraken = opening_values((Y2025,), _deels(), P, currency="EUR", manual=documenten)
    if einde == VORIG_KWARTAAL:  # een ander kwartaal vult niet aan: de opening slaat over
        assert uitspraken == ()
        assert {s.on_date for v in waarden for s in v.sources} == {VORIG_KWARTAAL}
        assert all("schulden_aan_leveranciers ontbreekt" in str(v.notice) for v in waarden)
        return
    assert uitspraken == ()
    assert {v.concept: v.value for v in waarden} == AHOLD_Q3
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


@pytest.mark.integration
def test_cijferrun_vraagt_ontbrekende_posten_en_snapshot_opent_op_het_kwartaal(
    runtime: Runtime, reader: ScriptedReader, capsys: pytest.CaptureFixture[str]
) -> None:
    """De EODHD-balans van 30 september mist kas en schulden aan leveranciers. De cijferrun op
    een kwartaalbericht vraagt beide per 2026-Q3, ook bij opnieuw lezen nadat er alleen een
    jaarstand per 31 december 2025 uit kwam. De kolom van 27 september telt voor 2026-Q3, de
    vergelijkende kolom van 31 december 2025 niet. Een gedrukte nul telt; Bevestiging toont de
    posten met citaat en een nieuw snapshot opent op 30 september met TTM-omzet uit EODHD."""
    aandeel = replace(AHOLD, listings=(replace(AHOLD.listings[0], currency="USD"),))
    effect = _security(runtime, aandeel, ("eodhd", "VRZN.AS"))
    levering, _ = _ttm_levering("ttm")
    payload = json.loads(levering)
    balans = payload["Financials"]["Balance_Sheet"]["quarterly"][str(KWARTAAL)]
    balans.pop("cash")
    balans.pop("accountsPayable")
    fake = FakeEodhd()
    fake.answers["fundamentals"] = (200, json.dumps(payload).encode())
    _import(runtime, fake, effect, "fundamentals")

    tekst = (
        b"Quarterly report Q3 2026, synthetisch.\n\n"
        b"US$ million            Sep 27, 2026     Dec 31, 2025\n"
        b"Cash and cash equivalents   56,334   50,000\nInventories   10   12\n"
        b"Accounts payable   0   2,400\n"
    )
    reader.script.append(_values())
    client = _client(runtime)
    response = client.post(
        _documents(effect),
        params={"filename": "q3.txt", "source_type": "kwartaalbericht"},
        content=tekst,
        headers=_HEADERS | {"Content-Type": "text/plain"},
    )
    assert response.status_code in {200, 201}, response.text
    document_id = response.json()["id"]

    def gevraagd(index: int) -> set[tuple[str, str, date | None, date, int]]:
        return {
            (q.concept, q.period, q.start, q.end, q.margin_days)
            for q in reader.requests[index].questions
            if q.period == "2026-Q3"
        }

    verwacht = {(c, "2026-Q3", None, KWARTAAL, 31) for c in ONTBREKEND}
    assert gevraagd(0) == verwacht  # voorraden is geldig en wordt niet gevraagd

    # Alleen een jaarstand per 31 december 2025 uit dit bericht sluit het niet uit (R1-F3).
    status, _, fout = _record(
        runtime, capsys, effect, document_id, "--valuta", "USD",
        concept="voorraden", period="2025", value="12000000",
    )  # fmt: skip
    assert status == 0, fout
    reader.script.append(
        _values(
            FigureProposal(
                "liquide_middelen", "2026-Q3", 2, "Cash and cash equivalents",
                "Dec 31, 2025", "50,000", 1_000_000, "USD",
            ),
            FigureProposal(
                "liquide_middelen", "2026-Q3", 2, "Cash and cash equivalents",
                "Sep 27, 2026", "56,334", 1_000_000, "USD",
            ),
            FigureProposal(
                "schulden_aan_leveranciers", "2026-Q3", 2, "Accounts payable",
                "Sep 27, 2026", "0", 1_000_000, "USD",
            ),
        )
    )  # fmt: skip
    now = datetime.now(UTC)
    run = use_cases.start_figure_run(runtime.evidence, effect, UUID(document_id), "claude", now)
    klaar = use_cases.run_figure_run(
        runtime.securities, runtime.evidence, reader, effect, UUID(document_id), run.id,
        lambda: datetime.now(UTC), recovery=runtime.figure_run_recovery,
    )  # fmt: skip
    assert gevraagd(1) == verwacht
    assert klaar is not None and klaar.status == "gereed", klaar
    (afgewezen,) = [r for r in klaar.rejections if r.period == "2026-Q3"]
    assert afgewezen.concept == "liquide_middelen"
    assert "geen balansdatum binnen 31 dagen van 2026-09-30" in afgewezen.reason

    view = use_cases.confirmation(runtime.securities, runtime.evidence, effect, now)
    regels = {r.concept: r for r in view.overview.rows if r.on_date == KWARTAAL}
    for concept in ONTBREKEND:
        (waarde,) = regels[concept].values
        assert waarde.observation is not None and waarde.observation.quote
        assert regels[concept].calendar_label == "2026-Q3"
    assert regels["liquide_middelen"].values[0].value.observation.value == D(56334000000)

    snapshot = use_cases.make_snapshot(
        runtime.securities, runtime.normalization, effect, now.date(), now
    ).snapshot
    opening = {
        v.concept: v
        for v in snapshot.values
        if v.on_date == now.date() and v.period is None and v.sources[0].on_date == KWARTAAL
    }
    leveranciers = opening["schulden_aan_leveranciers"]
    assert leveranciers.value == D(0) and leveranciers.sources[0].source == "document"
    assert leveranciers.sources[0].quote and "Accounts payable" in leveranciers.sources[0].quote
    assert opening["liquide_middelen"].value == D(56334000000)
    assert opening["netto_omzet"].sources[0].source == "eodhd"


# --- Nieuwste kwartaal uit het kwartaalbericht (bugfix nieuwste-kwartaal-uit-kwartaalbericht) ---
# Risico's: een zoekrun die een gepubliceerd kwartaal pas na 60 dagen vraagt, een snapshot dat
# bij een onbruikbare of ontbrekende EODHD-rij een kwartaal achter blijft, en een TTM die het
# bericht niet volgens boekjaar + YTD - vorig YTD optelt.

BERICHT = date(2026, 9, 27)  # 2026-Q3 van het 52/53-weekse boekjaar na Y2025
BERICHT_ID = uuid4()
YTD = (date(2025, 12, 29), BERICHT)
VORIG_YTD = (Y2025.start, date(2025, 9, 28))


def _lulu_zoekrun(gedekt: tuple[str, ...], gepubliceerd: tuple[date, ...]) -> set[str]:
    lulu = FiscalPeriod("boekjaar", "2025", date(2025, 2, 3), date(2026, 2, 1), "EODHD:proef")
    peildatum = date(2026, 12, 9)  # Q3 eindigt 1 november: 38 dagen, binnen de 60
    perioden = {p.label: p for p in periods_until((lulu,), peildatum)}
    dekking = {perioden[label]: uuid4() for label in gedekt}
    return search_labels((lulu,), dekking, peildatum, gepubliceerd)


def test_zoekrun_vraagt_een_gepubliceerd_kwartaal_voor_dag_60_alleen_zonder_bericht() -> None:
    gedekt = ("2025-Q3", "2026-Q2")
    assert "2026-Q3" not in _lulu_zoekrun(gedekt, ())
    # EODHD-rij 31 oktober met filing_date 8 december: het 10-Q van 1 november is er.
    assert "2026-Q3" in _lulu_zoekrun(gedekt, (date(2026, 10, 31),))
    # Een signaal van lang geleden haalt geen oud kwartaal terug.
    assert "2024-Q3" not in _lulu_zoekrun(gedekt, (date(2024, 10, 31),))
    assert "2026-Q3" not in _lulu_zoekrun((*gedekt, "2026-Q3"), (date(2026, 10, 31),))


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


@pytest.mark.integration
@pytest.mark.parametrize("q3", ["zonder rijvaluta", "zonder rij, q2 met vier posten"])
def test_kwartaalbericht_draagt_opening_ttm_en_aandelen_zonder_bruikbare_eodhd_rij(
    runtime: Runtime, reader: ScriptedReader, q3: str
) -> None:
    """De EODHD-balansrij van 30 september heeft geen rijvaluta, zoals die van Lululemon. Een
    zoekrun vond het kwartaalbericht voor 2026-Q3; de cijferrun vraagt het de vijf posten,
    kortlopende beleggingen, aandelen en de omzet-YTD van beide jaren. Het snapshot opent op
    30 september uit het bericht, met de TTM-omzet als boekjaar + YTD - vorig YTD en de
    aandelenstand uit het bericht vóór de EODHD-kwartaalstand. Ook zonder Q3-rij, als de
    Q2-balans vier geldige posten heeft: het Q3-bericht gaat vóór de aanvulling van Q2."""
    aandeel = replace(AHOLD, listings=(replace(AHOLD.listings[0], currency="USD"),))
    effect = _security(runtime, aandeel, ("eodhd", "VRZN.AS"))
    levering, _ = _ttm_levering("ttm")
    payload = json.loads(levering)
    balansen = payload["Financials"]["Balance_Sheet"]["quarterly"]
    if q3 == "zonder rijvaluta":
        balansen[str(KWARTAAL)].pop("currency_symbol")
    else:
        balansen[str(VORIG_KWARTAAL)] = balansen.pop(str(KWARTAAL))
        balansen[str(VORIG_KWARTAAL)].pop("accountsPayable")
    fake = FakeEodhd()
    fake.answers["fundamentals"] = (200, json.dumps(payload).encode())
    _import(runtime, fake, effect, "fundamentals")

    tekst = (
        b"Quarterly report Q3 2026, synthetisch.\n\n"
        b"US$ million                   Sep 30, 2026\n"
        b"Cash and cash equivalents   5,000\nShort-term investments   50\n"
        b"Accounts receivable   200\nInventories   300\nAccounts payable   100\n"
        b"Total debt   7,000\nCommon shares outstanding (million)   104\n\n"
        b"US$ million     Nine months ended Sep 30, 2026     Nine months ended Sep 30, 2025\n"
        b"Net revenue   900   800\n"
    )
    reader.script.append(_values())
    response = _client(runtime).post(
        _documents(effect),
        params={"filename": "q3.txt", "source_type": "kwartaalbericht"},
        content=tekst,
        headers=_HEADERS | {"Content-Type": "text/plain"},
    )
    assert response.status_code in {200, 201}, response.text
    document_id = UUID(response.json()["id"])
    now = datetime.now(UTC)
    kwartaal = ReportPeriod("kwartaal", "2026-Q3", date(2026, 7, 1), KWARTAAL)
    with runtime.evidence() as evidence:
        evidence._store.start_report_search(  # een afgeronde zoekrun als proefdata
            ReportSearch(
                uuid4(), effect, "gereed", now, "codex", (kwartaal,), finished_at=now,
                candidates=(
                    ReportCandidateResult(
                        "https://example.org/q3", "2026-Q3", "al aanwezig", document_id=document_id
                    ),
                ),
            )
        )  # fmt: skip

    def cel(concept: str, label: str, getoond: str, periode: str = "2026-Q3") -> FigureProposal:
        jaar = {"2026-Q3": "2026", "2026-Q3-YTD": "2026", "2025-Q3-YTD": "2025"}[periode]
        kop = f"{'' if periode == '2026-Q3' else 'Nine months ended '}Sep 30, {jaar}"
        valuta = None if concept == "aandelen_uitstaand" else "USD"
        positie = 2 if periode == "2026-Q3" else 3  # passages, gescheiden door een lege regel
        return FigureProposal(concept, periode, positie, label, kop, getoond, 1_000_000, valuta)

    reader.script.append(
        _values(
            cel("liquide_middelen", "Cash and cash equivalents", "5,000"),
            cel("kortlopende_beleggingen", "Short-term investments", "50"),
            cel("handelsvorderingen", "Accounts receivable", "200"),
            cel("voorraden", "Inventories", "300"),
            cel("schulden_aan_leveranciers", "Accounts payable", "100"),
            cel("bruto_schuld_totaal", "Total debt", "7,000"),
            cel("aandelen_uitstaand", "Common shares outstanding (million)", "104"),
            cel("netto_omzet", "Net revenue", "900", "2026-Q3-YTD"),
            cel("netto_omzet", "Net revenue", "800", "2025-Q3-YTD"),
        )
    )
    run = use_cases.start_figure_run(runtime.evidence, effect, document_id, "claude", now)
    klaar = use_cases.run_figure_run(
        runtime.securities, runtime.evidence, reader, effect, document_id, run.id,
        lambda: datetime.now(UTC), recovery=runtime.figure_run_recovery,
    )  # fmt: skip
    gevraagd = {(q.concept, q.period, q.start, q.end) for q in reader.requests[-1].questions}
    assert ("aandelen_uitstaand", "2026-Q3", None, KWARTAAL) in gevraagd
    assert ("netto_omzet", "2026-Q3-YTD", date(2026, 1, 1), KWARTAAL) in gevraagd
    assert ("netto_omzet", "2025-Q3-YTD", date(2025, 1, 1), date(2025, 9, 30)) in gevraagd
    assert klaar is not None and klaar.status == "gereed", klaar
    assert klaar.rejections == (), klaar.rejections

    snapshot = use_cases.make_snapshot(
        runtime.securities, runtime.evidence, effect, now.date(), now
    ).snapshot
    op_peildatum = {v.concept: v for v in snapshot.values if v.on_date == now.date()}
    kas = op_peildatum["liquide_middelen"]
    assert kas.value == D(5_000_000_000)
    assert (kas.sources[0].source, kas.sources[0].on_date) == ("document", KWARTAAL)
    aandelen = op_peildatum["aandelen_uitstaand"]
    assert aandelen.value == D(104_000_000) and aandelen.sources[0].source == "document"
    (jaar,) = [v for v in snapshot.values if v.concept == "netto_omzet" and v.period is not None]
    omzet = op_peildatum["netto_omzet"]
    assert omzet.value == jaar.value + D(100_000_000)
    assert [s.source for s in omzet.sources[:2]] == ["document", "document"]
    assert all(s.quote for s in omzet.sources[:2])
