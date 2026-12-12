"""Nieuwste kwartaal uit de SEC-10-Q-feiten (bugfix kwartaal-uit-sec-10q).

Risico's: een 10-Q die niet normaliseert of een segmentfeit meetelt, een snapshot dat bij een
onbruikbare EODHD-rij een kwartaal achter blijft terwijl het 10-Q de balans geeft, een melding
die een gelezen post als ontbrekend noemt, en een TTM die niet boekjaar + YTD - vorige YTD uit
één bericht telt of een afwijkende EODHD-waarde stil overschrijft.
"""

import json
from datetime import date
from decimal import Decimal

from test_marktinvoer import P
from test_opening_peildatum import AHOLD_Q3, KWARTAAL, VORIG_KWARTAAL, Y2025, _kwartaalrij
from test_opening_peildatum import _ttm_levering as ttm_levering

from aimm.evidence.completeness import opening_values, ttm_values
from aimm.evidence.contracts import SnapshotSource, SnapshotValue, SourceValue
from aimm.evidence.normalization import (
    normalize,
    quarter_balance_keys,
    sec_filings,
    sec_quarter_financials,
)

D = Decimal
ACCN = "0001397187-26-000150"
EINDE = date(2026, 9, 27)  # binnen 31 dagen van de EODHD-sleutel 30 september
BALANS = {
    "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents": "liquide_middelen",
    "ReceivablesNetCurrent": "handelsvorderingen",
    "InventoryNet": "voorraden",
    "AccountsPayableCurrent": "schulden_aan_leveranciers",
}


def _feit(val: int, end: date, start: date | None = None, **extra: object) -> dict[str, object]:
    rij = {"end": str(end), "accn": ACCN, "form": "10-Q", "filed": "2026-12-08", "val": val}
    return rij | ({} if start is None else {"start": str(start)}) | extra


def _tienq(einde: date, unit: str, *, zonder: str = "", **stromen: list[dict[str, object]]) -> str:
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
    tags.pop(zonder, None)
    tags |= stromen
    feiten = {tag: {"units": {unit: rijen}} for tag, rijen in tags.items()}
    feiten["CommonStockSharesOutstanding"] = {"units": {"shares": [_feit(104_013_000, einde)]}}
    return json.dumps({"facts": {"us-gaap": feiten}})


def _sec(payload: str) -> tuple[SourceValue, ...]:
    return tuple(
        SourceValue("sec", "S1", f) for f in sec_quarter_financials(sec_filings(payload, "10-Q"))
    )


def test_regel1_10q_normaliseert_met_datum_en_accession_zonder_segmentfeit() -> None:
    payload = _tienq(EINDE, "USD", Revenues=[_feit(900, EINDE, date(2025, 12, 29))])
    assert sec_filings(payload) == {}  # de 10-K-selectie blijft zonder 10-Q
    feiten = {f.concept: f for f in sec_quarter_financials(sec_filings(payload, "10-Q"))}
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
    assert "geen tag voor leningen in het 10-Q" in schuld.source_path
    assert feiten["aandelen_uitstaand"].value == D(104_013_000)
    omzet = feiten["netto_omzet"]
    assert (omzet.period_start, omzet.provider_key, omzet.value) == (
        date(2025, 12, 29),
        EINDE,
        D(900),
    )

    # Alleen een segmentfeit: de post ontbreekt.
    segment = _tienq(EINDE, "USD", zonder="AccountsPayableCurrent")
    segment = segment.replace(
        '"InventoryNet"', '"AccountsPayableCurrent": {"units": {"USD": [{"end": "2026-09-27", '
        '"accn": "x", "form": "10-Q", "filed": "2026-12-08", "val": 5, "segment": {"a": 1}}]}}, '
        '"InventoryNet"',
    )  # fmt: skip
    begrippen = {f.concept for f in sec_quarter_financials(sec_filings(segment, "10-Q"))}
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
    sec = _sec(_tienq(EINDE, "EUR", zonder="AccountsPayableCurrent"))
    waarden, uitspraken = opening_values((Y2025,), vorig, P, (KWARTAAL,), "EUR", quarterly=sec)
    assert uitspraken == ()
    assert {(s.source, s.on_date) for v in waarden for s in v.sources} == {
        ("eodhd", VORIG_KWARTAAL)
    }
    melding = f"kwartaalbalans {KWARTAAL} niet bruikbaar (schulden_aan_leveranciers ontbreekt)"
    assert all(str(v.notice).startswith(melding + ";") for v in waarden)


def _omzet_ttm(ytd: int) -> tuple[SnapshotValue | None, dict[str, str]]:
    """De TTM-omzet op de opening uit een 10-Q van 30 september naast vier EODHD-kwartalen
    (EODHD-TTM 471.098 mln, boekjaar 376.878,4 mln)."""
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
        _feit(vorig + ytd, KWARTAAL, date(2026, 1, 1)),
        _feit(vorig, date(2025, 9, 30), date(2025, 1, 1)),
        _feit(1, KWARTAAL, date(2026, 7, 1)),  # het losse kwartaal telt niet
    ]
    sec = _sec(_tienq(KWARTAAL, "USD", Revenues=omzet))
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
    assert [s.source for s in omzet.sources] == ["sec", "sec", "document"]
    assert {s.on_date for s in omzet.sources} == {KWARTAAL}
    assert omzet.notice is None


def test_regel3_afwijkende_eodhd_route_is_een_melding_en_overschrijft_niets() -> None:
    omzet, _ = _omzet_ttm(100_000_000_000)
    assert omzet is not None
    assert omzet.value == D(476878400000)  # de YTD-route telt (bronvolgorde)
    assert omzet.sources[0].source == "sec"
    assert "EODHD 471098000000" in str(omzet.notice) and "0,5%" in str(omzet.notice)
