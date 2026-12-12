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
from aimm.evidence.api import _period_mismatch
from aimm.evidence.completeness import _CONCEPTS, opening_gaps, opening_values
from aimm.evidence.contracts import (
    FigureProposal,
    FigureQuestion,
    FiscalPeriod,
    ManualObservation,
    SourceValue,
)
from aimm.evidence.figures import check_cells, column_dates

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
