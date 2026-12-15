"""Nieuwste kwartaal uit de SEC-10-Q-feiten (bugfix kwartaal-uit-sec-10q).

Risico's: een 10-Q die niet normaliseert of een segmentfeit meetelt, een snapshot dat bij een
onbruikbare EODHD-rij een kwartaal achter blijft terwijl het 10-Q de balans geeft, een melding
die een gelezen post als ontbrekend noemt, en een TTM die niet boekjaar + YTD - vorige YTD uit
één bericht telt of een afwijkende EODHD-waarde stil overschrijft.
"""

import json
from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest
from test_kwartaalopening_document import BERICHT, VORIG_YTD, YTD, _bericht, _berichtbalans
from test_marktinvoer import P
from test_opening_peildatum import AHOLD_Q3, KWARTAAL, VORIG_KWARTAAL, Y2025, _kwartaalrij
from test_opening_peildatum import _ttm_levering as ttm_levering

from aimm.evidence.contracts import SnapshotSource, SnapshotValue, SourceValue
from aimm.normalization.api import _document_shares
from aimm.normalization.completeness import opening_values, ttm_values
from aimm.normalization.mapping import (
    normalize,
    quarter_balance_keys,
    sec_filings,
    sec_quarter_financials,
)

D = Decimal
ACCN = "0001397187-26-000150"
EINDE = date(2026, 9, 27)  # binnen 31 dagen van de EODHD-sleutel 30 september
GEPUBLICEERD = date(2026, 11, 5)  # vóór de peildatum P (28 november)
BALANS = {
    "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents": "liquide_middelen",
    "ReceivablesNetCurrent": "handelsvorderingen",
    "InventoryNet": "voorraden",
    "AccountsPayableCurrent": "schulden_aan_leveranciers",
}


def _feit(val: int, end: date, start: date | None = None, **extra: object) -> dict[str, object]:
    rij = {"end": str(end), "accn": ACCN, "form": "10-Q", "filed": str(GEPUBLICEERD), "val": val}
    return rij | ({} if start is None else {"start": str(start)}) | extra


def _tienq(einde: date, unit: str, *zonder: str, **stromen: list[dict[str, object]]) -> str:
    """Een 10-Q met de vier werkkapitaalposten en de kas uit AHOLD_Q3, operationele leases als
    bruto schuld (geen leningtag), de aandelenstand en de opgegeven stromen."""
    tags: dict[str, list[dict[str, object]]] = {
        tag: [_feit(int(AHOLD_Q3[begrip]), einde)] for tag, begrip in BALANS.items()
    }
    lease = int(AHOLD_Q3["bruto_schuld_totaal"])
    tags["OperatingLeaseLiabilityCurrent"] = [_feit(lease // 10, einde)]
    tags["OperatingLeaseLiabilityNoncurrent"] = [_feit(lease - lease // 10, einde)]
    # De vergelijkende jaarbalans telt niet; een segmentfeit op de balansdatum ook niet.
    tags["InventoryNet"] += [
        _feit(1, date(2025, 12, 31)),
        _feit(2, einde, segment={"regio": "VS"}),
    ]
    for tag in zonder:
        tags.pop(tag)
    tags |= stromen
    feiten = {tag: {"units": {unit: rijen}} for tag, rijen in tags.items()}
    feiten["CommonStockSharesOutstanding"] = {"units": {"shares": [_feit(104_013_000, einde)]}}
    return json.dumps({"facts": {"us-gaap": feiten}})


def _sec(payload: str, peildatum: date = P) -> tuple[SourceValue, ...]:
    feiten = sec_quarter_financials(sec_filings(payload, "10-Q"), peildatum)
    return tuple(SourceValue("sec", "S1", f) for f in feiten)


def test_regel1_10q_normaliseert_met_datum_en_accession_zonder_segmentfeit() -> None:
    payload = _tienq(EINDE, "USD", Revenues=[_feit(900, EINDE, date(2025, 12, 29))])
    assert sec_filings(payload) == {}  # de 10-K-selectie blijft zonder 10-Q
    feiten = {f.observation.concept: f.observation for f in _sec(payload)}
    # Op een peildatum vóór de indiening telt het 10-Q nog niet (point-in-time, R1-F1).
    assert _sec(payload, date(2026, 11, 4)) == ()
    voorraden = feiten["voorraden"]
    assert (voorraden.value, voorraden.provider_key, voorraden.report_id) == (
        AHOLD_Q3["voorraden"],
        EINDE,
        ACCN,
    )
    assert voorraden.period_kind == "kwartaal"
    assert "inclusief eventueel geblokkeerde kas" in feiten["liquide_middelen"].source_path
    schuld = feiten["bruto_schuld_totaal"]
    assert schuld.value == AHOLD_Q3["bruto_schuld_totaal"]
    assert "geen tag voor langlopende leningen in het 10-Q" in schuld.source_path
    assert feiten["aandelen_uitstaand"].value == D(104_013_000)
    omzet = feiten["netto_omzet"]
    assert (omzet.period_start, omzet.provider_key, omzet.value) == (
        date(2025, 12, 29),
        EINDE,
        D(900),
    )

    # Alleen een segmentfeit: de post ontbreekt.
    segment = _tienq(EINDE, "USD", "AccountsPayableCurrent")
    segment = segment.replace(
        '"InventoryNet"', '"AccountsPayableCurrent": {"units": {"USD": [{"end": "2026-09-27", '
        '"accn": "x", "form": "10-Q", "filed": "2026-12-08", "val": 5, "segment": {"a": 1}}]}}, '
        '"InventoryNet"',
    )  # fmt: skip
    begrippen = {f.observation.concept for f in _sec(segment)}
    assert "schulden_aan_leveranciers" not in begrippen


def test_regel2_complete_10q_balans_opent_ook_bij_onbruikbare_eodhd_rij() -> None:
    vorig = [_kwartaalrij(c, VORIG_KWARTAAL, v) for c, v in AHOLD_Q3.items()]
    sec = _sec(_tienq(EINDE, "EUR"))
    waarden, uitspraken = opening_values(
        (Y2025,), vorig, P, (KWARTAAL,), "EUR", quarterly=sec
    )  # de EODHD-rij van 30 september levert geen geldige post
    assert uitspraken == ()
    assert {v.concept: v.value for v in waarden} == AHOLD_Q3 | {
        "aandelen_uitstaand": D(104_013_000)
    }
    assert {(s.source, s.on_date) for v in waarden for s in v.sources} == {("sec", EINDE)}

    # Met vier posten valt de hele opening terug, met een melding over de ene ontbrekende post.
    sec = _sec(_tienq(EINDE, "EUR", "AccountsPayableCurrent"))
    waarden, uitspraken = opening_values((Y2025,), vorig, P, (KWARTAAL,), "EUR", quarterly=sec)
    assert uitspraken == ()
    assert {(s.source, s.on_date) for v in waarden for s in v.sources} == {
        ("eodhd", VORIG_KWARTAAL)
    }
    melding = f"kwartaalbalans {KWARTAAL} niet bruikbaar (schulden_aan_leveranciers ontbreekt)"
    assert all(str(v.notice).startswith(melding + ";") for v in waarden)

    # R1-F5: zonder lening- en leasetag is de bruto schuld een gerapporteerde nul; opening blijft.
    leases = ("OperatingLeaseLiabilityCurrent", "OperatingLeaseLiabilityNoncurrent")
    sec = _sec(_tienq(EINDE, "EUR", *leases))
    waarden, _ = opening_values((Y2025,), vorig, P, (KWARTAAL,), "EUR", quarterly=sec)
    schuld = {v.concept: v for v in waarden}["bruto_schuld_totaal"]
    assert schuld.value == 0 and (schuld.sources[0].source, schuld.sources[0].on_date) == (
        "sec",
        EINDE,
    )
    assert "geen tag voor langlopende leningen in het 10-Q" in schuld.sources[0].source_path


def _omzet_ttm(
    ytd: int | None, einde: date = KWARTAAL
) -> tuple[SnapshotValue | None, dict[str, str]]:
    """De TTM-omzet op de opening uit een 10-Q tot `einde` naast vier EODHD-kwartalen tot
    30 september (EODHD-TTM 471.098 mln, boekjaar 376.878,4 mln); zonder `ytd` geen omzet-YTD
    in het 10-Q."""
    levering, boekjaar = ttm_levering("ttm")
    eodhd = tuple(
        SourceValue("eodhd", "L1", f) for f in normalize("fundamentals", levering, "USD").financials
    )
    jaar = D(376878400000)
    jaaromzet = SnapshotValue(
        "netto_omzet", boekjaar.period, None, jaar, "bedrag", "USD", "bevestigd",
        (SnapshotSource("document", "J1", "Jaarverslag 2025", jaar),), document_confirmed=True,
    )  # fmt: skip
    vorig = 300_000_000_000
    omzet = [
        _feit(vorig + (ytd or 0), einde, date(2026, 1, 1)),
        _feit(vorig, date(2025, 9, 30), date(2025, 1, 1)),
        _feit(1, einde, date(2026, 7, 1)),  # het losse kwartaal telt niet
    ]
    sec = _sec(_tienq(einde, "USD", **({} if ytd is None else {"Revenues": omzet})))
    keys = quarter_balance_keys(levering)
    opening, _ = opening_values((boekjaar,), eodhd, P, keys, "USD", quarterly=sec)
    ttm, missing = ttm_values(
        (boekjaar,), eodhd, P, opening, "USD", year_values=(jaaromzet,), quarterly=sec
    )
    waarde = next((v for v in ttm if v.concept == "netto_omzet" and v.on_date == P), None)
    return waarde, {u.concept: u.reason for u in missing}


def test_regel3_ytd_uit_een_10q_is_boekjaar_plus_ytd_min_vorige_ytd() -> None:
    omzet, _ = _omzet_ttm(94_219_600_000)  # gelijk aan de EODHD-route: geen melding
    assert omzet is not None
    assert omzet.value == D(376878400000) + D(94_219_600_000)
    assert omzet.origin == "afgeleid" and "vorig YTD" in str(omzet.formula)
    assert [s.source for s in omzet.sources] == ["sec", "sec", "document"]
    assert {s.on_date for s in omzet.sources} == {KWARTAAL}
    assert omzet.notice is None


def test_regel3_afwijkende_eodhd_route_is_een_melding_en_overschrijft_niets() -> None:
    omzet, _ = _omzet_ttm(100_000_000_000)
    assert omzet is not None
    assert omzet.value == D(476878400000)  # de YTD-route telt (bronvolgorde)
    assert omzet.sources[0].source == "sec"
    assert "EODHD 471098000000" in str(omzet.notice) and "0,5%" in str(omzet.notice)


def test_regel3_eodhd_route_draagt_de_openingsdatum_van_het_10q() -> None:
    """R1-F3: opent het 10-Q op 27 september, dan staat de EODHD-TTM tot 30 september op die
    openingsdatum, zodat de analyse haar bij de opening vindt."""
    omzet, _ = _omzet_ttm(None, EINDE)
    assert omzet is not None and omzet.value == D(471098000000)
    assert omzet.sources[0].source == "eodhd"
    assert {s.on_date for s in omzet.sources} == {EINDE}


def test_regel3_document_ytd_telt_bij_een_10q_opening_zonder_omzet_ytd() -> None:
    """R1-F2: per stroom telt het volledige YTD-paar van een bericht, ook als de kas uit het
    10-Q komt: 100 + 80 - 70 = 110 uit het kwartaalbericht."""
    jaaromzet = SnapshotValue(
        "netto_omzet", Y2025.period, None, D(100), "bedrag", "EUR", "bevestigd",
        (SnapshotSource("esef", "F1", "Revenue", D(100)),), document_confirmed=True,
    )  # fmt: skip
    ytd = [_bericht("netto_omzet", D(80), YTD), _bericht("netto_omzet", D(70), VORIG_YTD)]
    sec = _sec(_tienq(EINDE, "EUR"))
    opening, _ = opening_values((Y2025,), [], P, (), "EUR", quarterly=sec)
    assert {s.source for v in opening for s in v.sources} == {"sec"}
    ttm, _ = ttm_values(
        (Y2025,), [], P, opening, "EUR", year_values=(jaaromzet,), manual=ytd, quarterly=sec
    )
    (omzet,) = ttm
    assert omzet.value == D(110)
    assert [s.source for s in omzet.sources] == ["document", "document", "esef"]


# --- kwartaalschuld-uit-sec-10q ---


def test_regel1_zonder_langlopende_leningtag_telt_alleen_kortlopende_schuld() -> None:
    """Lululemon: `ShortTermBorrowings` 0 en leases, geen langlopende-leningtag."""
    nul = _tienq(
        EINDE,
        "EUR",
        ShortTermBorrowings=[_feit(0, EINDE)],
        LinesOfCreditCurrent=[_feit(0, EINDE)],
        LineOfCreditFacilityMaximumBorrowingCapacity=[_feit(500, EINDE)],
        DebtInstrumentFaceAmount=[_feit(100, EINDE)],
    )
    schuld = {f.observation.concept: f.observation for f in _sec(nul)}["bruto_schuld_totaal"]
    assert schuld.value == AHOLD_Q3["bruto_schuld_totaal"]
    assert "geen tag voor langlopende leningen in het 10-Q 0" in schuld.source_path
    assert "us-gaap:ShortTermBorrowings 0" in schuld.source_path

    # Met `LongTermDebt` beslist `_sec_loans` zoals nu: zonder kortlopend deel geen bruto schuld.
    lening = _tienq(EINDE, "EUR", LongTermDebt=[_feit(500, EINDE)], DebtCurrent=[_feit(100, EINDE)])
    assert "bruto_schuld_totaal" not in {f.observation.concept for f in _sec(lening)}


@pytest.mark.parametrize(
    "tag",
    [
        "NotesPayable",
        "LongTermDebtAndCapitalLeaseObligations",
        "LongTermLoansPayable",
        "SecuredDebt",
        "ConvertibleDebtNoncurrent",
        "LinesOfCreditCurrent",
        "LinesOfCreditNoncurrent",
    ],
)
def test_andere_lening_op_de_balans_geeft_eodhd_schuld_met_melding(tag: str) -> None:
    payload = _tienq(EINDE, "EUR", **{tag: [_feit(500, EINDE)]})
    meldingen: dict[date, str] = {}
    feiten = sec_quarter_financials(sec_filings(payload, "10-Q"), P, debt_notices=meldingen)
    sec = tuple(SourceValue("sec", "S1", f) for f in feiten)
    assert "bruto_schuld_totaal" not in {f.observation.concept for f in sec}
    eodhd = _kwartaalrij("bruto_schuld_totaal", KWARTAAL, D(900))
    waarden, _ = opening_values(
        (Y2025,), [eodhd], P, (KWARTAAL,), "EUR", quarterly=sec, debt_notices=meldingen
    )
    schuld = next(v for v in waarden if v.concept == "bruto_schuld_totaal")
    assert (schuld.value, schuld.sources[0].source) == (D(900), "eodhd")
    assert tag in str(schuld.notice)


def test_regel2_documentkwartaal_zonder_eodhd_rij_vult_aan_uit_de_jaarbalans() -> None:
    """R1-F6: vier documentposten, leveranciersschulden uit de jaarbalans, geen EODHD-rij."""
    vorig = [_kwartaalrij(c, VORIG_KWARTAAL, v) for c, v in AHOLD_Q3.items()]
    leveranciers = SnapshotValue(
        "schulden_aan_leveranciers", None, Y2025.end, D(8000), "bedrag", "EUR", "bevestigd",
        (SnapshotSource("esef", "F1", "TradePayables", D(8000), Y2025.end),),
        document_confirmed=True,
    )  # fmt: skip
    waarden, uitspraken = opening_values(
        (Y2025,), vorig, P, (), "EUR", manual=_berichtbalans(4), year_values=(leveranciers,)
    )
    assert uitspraken == ()
    bron = {v.concept: v.sources[0] for v in waarden}
    assert (bron["liquide_middelen"].source, bron["liquide_middelen"].on_date) == (
        "document",
        BERICHT,
    )
    assert bron["schulden_aan_leveranciers"].on_date == Y2025.end

    # Zonder kas valt dat kwartaal terug, met de bestaande melding.
    zonder_kas = [o for o in _berichtbalans(4) if o.concept != "liquide_middelen"]
    waarden, _ = opening_values(
        (Y2025,), vorig, P, (), "EUR", manual=zonder_kas, year_values=(leveranciers,)
    )
    assert {(s.source, s.on_date) for v in waarden for s in v.sources} == {
        ("eodhd", VORIG_KWARTAAL)
    }
    assert all(f"kwartaalbalans {BERICHT} niet bruikbaar" in str(v.notice) for v in waarden)


@pytest.mark.parametrize(("document", "melding"), [(D(3630180000), True), (D(3570000000), False)])
def test_regel3_documentkas_naast_10q_kas(document: Decimal, *, melding: bool) -> None:
    sec = _sec(_tienq(EINDE, "EUR"))
    kas = _bericht("liquide_middelen", document)
    waarden, _ = opening_values((Y2025,), [], P, (), "EUR", manual=[kas], quarterly=sec)
    gekozen = {v.concept: v for v in waarden}["liquide_middelen"]
    assert (gekozen.value, gekozen.sources[0].source) == (AHOLD_Q3["liquide_middelen"], "sec")
    assert (f"document {document}" in str(gekozen.notice)) is melding


@pytest.mark.parametrize(("document", "melding"), [(80, True), (85, False)])
def test_regel3_document_ttm_naast_10q_ttm(document: int, *, melding: bool) -> None:
    """SEC-TTM 100 + 85 - 70 = 115 telt; document-TTM 100 + 80 - 70 = 110 is een melding."""
    jaaromzet = SnapshotValue(
        "netto_omzet", Y2025.period, None, D(100), "bedrag", "EUR", "bevestigd",
        (SnapshotSource("esef", "F1", "Revenue", D(100)),), document_confirmed=True,
    )  # fmt: skip
    omzet = [_feit(85, YTD[1], YTD[0]), _feit(70, VORIG_YTD[1], VORIG_YTD[0])]
    sec = _sec(_tienq(EINDE, "EUR", Revenues=omzet))
    ytd = [
        _bericht("netto_omzet", D(document), YTD),
        _bericht("netto_omzet", D(70), VORIG_YTD),
    ]
    opening, _ = opening_values((Y2025,), [], P, (), "EUR", quarterly=sec)
    (ttm,), _ = ttm_values(
        (Y2025,), [], P, opening, "EUR", year_values=(jaaromzet,), manual=ytd, quarterly=sec
    )
    assert (ttm.value, ttm.sources[0].source) == (D(115), "sec")
    assert ("document 110" in str(ttm.notice)) is melding


@pytest.mark.parametrize(("eodhd", "melding"), [(112_900_000, True), (104_400_000, False)])
def test_regel3_eodhd_aandelen_naast_10q_aandelen(eodhd: int, *, melding: bool) -> None:
    aandelen = SnapshotValue(
        "aandelen_uitstaand", None, P, D(104_013_000), "aantal", None, "bevestigd",
        (SnapshotSource("sec", "S1", "10-Q · CommonStockSharesOutstanding", D(104_013_000)),),
        document_confirmed=False,
    )  # fmt: skip
    bron = SnapshotSource("eodhd", "L1", "sharesOutstanding", D(eodhd))
    markt = replace(aandelen, value=D(eodhd), sources=(bron,))
    opening, waarden, _ = _document_shares((aandelen,), (markt,), (), (markt,), (), P)
    assert waarden == () and opening[0].value == D(104_013_000)
    assert (f"EODHD {eodhd} (sharesOutstanding)" in str(opening[0].notice)) is melding
