"""ESEF leidend (bronregel esef-leidend-2): pure functies, synthetische bedragen.

Risico's: een ESEF-waarde die zonder handwerk niet telt, een EODHD-waarde die een conflict
of een opname veroorzaakt, een onopgelost documentconflict of een mislukte rekencontrole
die toch in een snapshot telt (ook via een tweede filing of opnieuw kiezen), een blokkade
die te veel blokkeert, een fictieve aansluiting over periode, valuta, dimensie of
namespace, en misvormde controle-invoer die een exception geeft in plaats van een uitkomst.
Esef-leidend-2: een herpresentatie die niet de laatste filing laat tellen of een afwijkend
document negeert, en een EODHD-waarde die zonder keuze telt bij een kwartaal.
"""

import json
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

import pytest

from aimm.application.bootstrap import VERPLICHTING
from aimm.evidence.completeness import (
    check_completeness,
    confirm,
    current_choices,
    overview,
    snapshot_observations,
    snapshot_rulings,
    snapshot_values,
)
from aimm.evidence.contracts import (
    CheckOutcome,
    Choice,
    CombinationResult,
    CompletenessInput,
    FilingCheck,
    FinancialObservation,
    FinancialPeriodKind,
    FiscalPeriod,
    ManualObservation,
    OverviewRow,
    SnapshotValue,
    SourceKind,
    SourceValue,
)
from aimm.evidence.normalization import gross_profit_checks

_COMPANY = uuid4()
_NOW = datetime(2026, 11, 11, tzinfo=UTC)
Y2024 = FiscalPeriod("boekjaar", "2024", date(2024, 1, 1), date(2024, 12, 29), "ESEF")
Y2025 = FiscalPeriod("boekjaar", "2025", date(2024, 12, 30), date(2025, 12, 28), "ESEF")
CALENDAR = (Y2024, Y2025)
PEILDATUM = date(2026, 3, 31)

# --- De rekencontrole op een opgeslagen filing -------------------------------------------

IFRS = "https://xbrl.ifrs.org/taxonomy/2024-03-27/ifrs-full"
NAMESPACES = {
    "ifrs-full": IFRS,
    "iso4217": "http://www.xbrl.org/2003/iso4217",
    "scheme": "http://standards.iso.org/iso/17442",
    "ext": "http://ext.example/2025",
}
P2024 = "2024-01-01T00:00:00/2024-12-30T00:00:00"
P2025 = "2024-12-30T00:00:00/2025-12-29T00:00:00"


def fact(concept: str, value: object, decimals: object = 0, **dimensions: str) -> dict[str, Any]:
    """Een xBRL-JSON-feit; `decimals=None` laat het veld weg."""
    item: dict[str, Any] = {
        "value": value,
        "dimensions": {
            "concept": concept if ":" in concept else f"ifrs-full:{concept}",
            "entity": "scheme:LEI1",
            "period": P2024,
            "unit": "iso4217:EUR",
        }
        | dimensions,
    }
    if decimals is not None:
        item["decimals"] = decimals
    return item


def checks(*facts: dict[str, Any]) -> tuple[FilingCheck, ...]:
    facts_by_id = {f"f{number}": item for number, item in enumerate(facts)}
    payload = {"documentInfo": {"namespaces": NAMESPACES}, "facts": facts_by_id}
    return gross_profit_checks(json.dumps(payload), "F1")


def test_controle_slaagt_bij_omzet_min_kostprijs_is_brutomarge() -> None:
    (check,) = checks(fact("Revenue", "100"), fact("CostOfSales", "60"), fact("GrossProfit", "40"))

    assert (check.outcome, check.difference, check.tolerance) == (
        "geslaagd",
        Decimal(0),
        Decimal("1.5"),
    )
    assert (check.report_id, check.start, check.end, check.currency) == (
        "F1",
        Y2024.start,
        Y2024.end,
        "EUR",
    )
    assert check.paths == tuple(
        f"F1 ifrs-full:{c} {P2024}" for c in ("Revenue", "CostOfSales", "GrossProfit")
    )


@pytest.mark.parametrize(
    ("gross", "decimals", "expected"),
    [("41", None, "geslaagd"), ("42", None, "mislukt")],
)
def test_tolerantie_is_de_som_van_de_afrondingsafstanden(
    gross: str, decimals: object, expected: str
) -> None:
    (check,) = checks(
        fact("Revenue", "100"), fact("CostOfSales", "60"), fact("GrossProfit", gross, decimals)
    )

    assert (check.outcome, check.tolerance) == (expected, Decimal(1))


def test_controle_rekent_met_de_omzet_zonder_accijns() -> None:
    (check,) = checks(  # Diageo 2026, in miljoenen
        fact("Revenue", "27762"),
        fact("ext:ExciseDuties", "8119"),
        fact("ext:NetSales", "19643"),
        fact("CostOfSales", "7962"),
        fact("GrossProfit", "11681"),
    )

    assert (check.outcome, check.difference) == ("geslaagd", Decimal(0))


def test_controle_volgt_precisie_en_versie_van_de_netto_omzet() -> None:
    facts = (
        fact("Revenue", "100", -1),
        fact("ext:RevenueLessExciseTaxExpense", "82", None),
        fact("ext:RevenueLessExciseTaxExpense", "82", -1),  # het nauwkeurigste voorkomen telt
        fact("CostOfSales", "50", None),
        fact("GrossProfit", "30", None),
    )
    (net,) = checks(*facts)
    payload = {"documentInfo": {"namespaces": NAMESPACES}, "facts": dict(enumerate(facts))}
    (gross,) = gross_profit_checks(json.dumps(payload), "F1", net=False)

    assert (net.outcome, net.tolerance) == ("mislukt", Decimal(0))
    assert (gross.outcome, gross.difference) == ("mislukt", Decimal(20))


def test_hetzelfde_accijnsfeit_staaft_het_verschil_niet() -> None:
    (check,) = checks(
        fact("Revenue", "100"),
        fact("ext:ExciseDuties", "50"),
        fact("ext:ExciseDuties", "50", None),
        fact("CostOfSales", "30"),
        fact("GrossProfit", "20"),
    )

    assert (check.outcome, check.difference) == ("mislukt", Decimal(50))


# --- De bronregel in bevestiging en snapshot ---------------------------------------------


def value(  # noqa: PLR0913 — de waarnemingsvelden blijven expliciet
    concept: str,
    amount: str,
    source: SourceKind = "esef",
    *,
    period: FiscalPeriod = Y2024,
    origin: str = "F1",
    currency: str = "EUR",
) -> SourceValue:
    return SourceValue(
        source,
        origin,
        FinancialObservation(
            concept,
            "boekjaar",
            period.end,
            Decimal(amount),
            "bedrag",
            currency,
            f"{origin} {concept}",
            period_start=period.start,
            report_id=origin if source == "esef" else None,
        ),
    )


def document(concept: str, amount: str, period: FiscalPeriod = Y2024) -> ManualObservation:
    return ManualObservation(
        id=uuid4(),
        company_id=_COMPANY,
        concept=concept,
        period_kind=period.kind,
        period_label=period.label,
        period_start=period.start,
        period_end=period.end,
        value=Decimal(amount),
        unit="bedrag",
        currency="EUR",
        document_id=uuid4(),
        document_security_id=uuid4(),
        filename="jaarverslag.pdf",
        media_type="application/pdf",
        position=3,
        reason="resultatenrekening",
        recorded_at=_NOW,
    )


def check(outcome: CheckOutcome, period: FiscalPeriod = Y2024, filing: str = "F1") -> FilingCheck:
    return FilingCheck(filing, period.start, period.end, "EUR", outcome, "synthetisch")


def choice(  # noqa: PLR0913 — de keuzevelden blijven expliciet
    concept: str,
    source: SourceKind,
    amount: str,
    origin: str = "F1",
    *,
    period: FiscalPeriod = Y2024,
    number: int = 7,
) -> Choice:
    return Choice(
        id=UUID(int=number),
        company_id=_COMPANY,
        concept=concept,
        period_kind=period.kind,
        period_label=period.label,
        period_start=period.start,
        period_end=period.end,
        value=Decimal(amount),
        unit="bedrag",
        currency="EUR",
        source=source,
        origin=origin,
        source_path=f"{origin} {concept}",
        reason="eerder gekozen",
        recorded_at=_NOW,
    )


def snapshot(  # noqa: PLR0913 — de invoer blijft expliciet
    values: list[SourceValue],
    manual: list[ManualObservation] | None = None,
    found: list[FilingCheck] | None = None,
    choices: list[Choice] | None = None,
    calendar: tuple[FiscalPeriod, ...] = CALENDAR,
    *,
    ends: dict[str, date] | None = None,
    currency: str = "EUR",
) -> tuple[tuple[SnapshotValue, ...], dict[tuple[str, object], CombinationResult]]:
    """Wat een nieuw snapshot opneemt, en de volledigheid per (begrip, periodelabel of datum)."""
    manual = manual or []
    current = current_choices(choices or [], manual, calendar, currency=currency)
    confirmations = confirm(
        calendar, values, manual, found or [], ends, currency=currency
    ).confirmations
    taken = snapshot_values(confirmations, current)
    result = check_completeness(
        CompletenessInput(
            _COMPANY,
            PEILDATUM,
            tuple(p.period for p in calendar),
            snapshot_observations(taken, current, found or []),
            snapshot_rulings(confirmations, current),
            currency=currency,
        ),
        VERPLICHTING,
    )
    return taken, {
        (c.concept, c.period.label if c.period is not None else c.on_date): c
        for c in result.combinations
    }


def rows(  # noqa: PLR0913 — de invoer blijft expliciet
    values: list[SourceValue],
    manual: list[ManualObservation] | None = None,
    found: list[FilingCheck] | None = None,
    choices: list[Choice] | None = None,
    calendar: tuple[FiscalPeriod, ...] = CALENDAR,
    *,
    ends: dict[str, date] | None = None,
    currency: str = "EUR",
) -> dict[tuple[str, str], OverviewRow]:
    """Het overzicht in het dossier per (begrip, periode), uit dezelfde invoer als `snapshot`."""
    manual = manual or []
    current = current_choices(choices or [], manual, calendar, currency=currency)
    result = confirm(calendar, values, manual, found or [], ends, currency=currency)
    shown = overview(
        calendar, result, manual, choices or [], current, reference_date=PEILDATUM,
        checks=found or [], currency=currency, obligations=VERPLICHTING,
    )  # fmt: skip
    return {(r.concept, r.period.label): r for r in shown.rows if r.period is not None}


def test_ac1_alleen_esef_telt_zonder_waarneming_of_keuze() -> None:
    (item,) = confirm(CALENDAR, [value("resultaat_voor_belasting", "300")]).confirmations
    taken, result = snapshot([value("resultaat_voor_belasting", "300")])

    assert (item.status, item.automatic) == ("leidend", True)
    (taken_value,) = taken
    assert (taken_value.value, taken_value.origin, taken_value.document_confirmed) == (
        Decimal(300),
        "bevestigd",
        False,
    )
    assert [s.source for s in taken_value.sources] == ["esef"]
    assert result["resultaat_voor_belasting", "2024"].status == "beschikbaar"


def test_ac2_eodhd_informatief_document_bevestigt_of_conflicteert() -> None:
    sources = [value("netto_omzet", "100"), value("netto_omzet", "101", "eodhd", origin="L1")]

    taken, result = snapshot(sources)
    _, same = snapshot(sources, [document("netto_omzet", "100")])
    _, other = snapshot(sources, [document("netto_omzet", "99")])
    other_doc = document("netto_omzet", "99")
    chosen = choice("netto_omzet", "document", "99", str(other_doc.id))
    _, resolved = snapshot(sources, [other_doc], choices=[chosen])

    (revenue,) = taken
    assert [(s.source, s.value) for s in revenue.sources] == [("esef", Decimal(100))]
    assert result["netto_omzet", "2024"].status == "beschikbaar"
    assert same["netto_omzet", "2024"].status == "beschikbaar"
    assert (other["netto_omzet", "2024"].status, other["netto_omzet", "2024"].value) == (
        "conflicterend",
        None,
    )
    assert (resolved["netto_omzet", "2024"].status, resolved["netto_omzet", "2024"].value) == (
        "beschikbaar",
        Decimal(99),
    )


def _ac5_values() -> list[SourceValue]:
    """Omzet, brutomarge en kasstroom 2024 in twee filings met gelijke waarden, plus omzet
    2025; alleen de controle van filing F2 over 2024 mislukt."""
    return [
        *(
            value(concept, amount, origin=filing)
            for filing in ("F1", "F2")
            for concept, amount in (
                ("netto_omzet", "100"),
                ("brutomarge", "40"),
                ("operationele_kasstroom", "7"),
            )
        ),
        value("netto_omzet", "120", period=Y2025),
    ]


_AC5_KEYS = [
    ("netto_omzet", "2024"),
    ("brutomarge", "2024"),
    ("operationele_kasstroom", "2024"),
    ("netto_omzet", "2025"),
]
_AC5_CHECKS = [check("geslaagd"), check("mislukt", filing="F2"), check("geslaagd", Y2025)]


def test_ac5_mislukte_controle_blokkeert_alleen_omzet_en_brutomarge_van_die_periode() -> None:
    confirmations = confirm(CALENDAR, _ac5_values(), [], _AC5_CHECKS).confirmations
    _, result = snapshot(_ac5_values(), found=_AC5_CHECKS)

    blocked = {(c.concept, c.period.label if c.period else "") for c in confirmations if c.blocked}
    assert blocked == {("netto_omzet", "2024"), ("brutomarge", "2024")}
    assert {key: result[key].status for key in _AC5_KEYS} == {
        ("netto_omzet", "2024"): "ongeldig",  # ook met een gelijke tweede filing
        ("brutomarge", "2024"): "ongeldig",
        ("operationele_kasstroom", "2024"): "beschikbaar",
        ("netto_omzet", "2025"): "beschikbaar",
    }
    assert "mislukt" in result["netto_omzet", "2024"].reasons[0]


def test_een_keuzesnapshot_bewaart_alle_dragende_bronnen() -> None:
    sources = [value("netto_omzet", "100"), value("netto_omzet", "100", origin="F2")]
    old = [choice("netto_omzet", "esef", "100")]

    taken, _ = snapshot(sources, [document("netto_omzet", "100")], [check("mislukt")], old)

    (kept,) = taken
    assert (kept.origin, kept.choice_id, kept.choice_reason) == (
        "keuze",
        UUID(int=7),
        "eerder gekozen",
    )
    assert [(s.source, s.origin) for s in kept.sources][:2] == [("esef", "F1"), ("esef", "F2")]
    assert [s.source for s in kept.sources] == ["esef", "esef", "document"]
    assert kept.document_confirmed


# --- Esef-leidend-2: herpresentatie en EODHD-jaarwaarden ----------------------------------

_ENDS = {"F1": date(2024, 12, 29), "F2": date(2025, 12, 28)}
_OLD, _NEW = "88649000000", "88734000000"


def _restated(concept: str = "netto_omzet") -> list[SourceValue]:
    """Boekjaar 2024 in de eigen filing F1 en aangepast als vergelijkend cijfer in F2."""
    return [value(concept, _OLD, origin="F1"), value(concept, _NEW, origin="F2")]


def test_lev2_ac1_bij_een_herpresentatie_telt_de_laatste_filing() -> None:
    (item,) = confirm(CALENDAR, _restated(), filing_ends=_ENDS).confirmations
    (confirmed,) = confirm(
        CALENDAR, [*_restated(), value("netto_omzet", _NEW, "eodhd", origin="L1")],
        filing_ends=_ENDS,
    ).confirmations  # fmt: skip
    taken, result = snapshot(_restated(), ends=_ENDS)

    assert (item.status, item.automatic, item.reason) == ("leidend", True, None)
    assert item.notice is not None
    assert confirmed.status == "bevestigd"
    (revenue,) = taken
    assert (revenue.value, [(s.source, s.origin) for s in revenue.sources]) == (
        Decimal(_NEW),
        [("esef", "F2")],
    )
    assert result["netto_omzet", "2024"].status == "beschikbaar"


def test_lev2_ac2_afwijkend_document_of_gelijk_periode_einde_blijft_een_conflict() -> None:
    # Meer dan 0,5% van de getelde waarde; de oude waarde ligt binnen 0,5% en bevestigt
    # (bronregel esef-leidend-7).
    _, other = snapshot(_restated(), [document("netto_omzet", "88200000000")], ends=_ENDS)
    _, old = snapshot(_restated(), [document("netto_omzet", _OLD)], ends=_ENDS)
    _, equal = snapshot(_restated(), [document("netto_omzet", _NEW)], ends=_ENDS)
    (tie,) = confirm(
        CALENDAR, _restated(), filing_ends={"F1": _ENDS["F2"], "F2": _ENDS["F2"]}
    ).confirmations

    assert other["netto_omzet", "2024"].status == "conflicterend"
    assert equal["netto_omzet", "2024"].status == old["netto_omzet", "2024"].status == "beschikbaar"
    assert tie.status == "conflict"


def _eodhd(
    concept: str, amount: str, kind: FinancialPeriodKind = "boekjaar", *, stock: bool = False
) -> SourceValue:
    period = Y2024
    return SourceValue(
        "eodhd",
        "L1",
        FinancialObservation(
            concept, kind, period.end, Decimal(amount), "bedrag", "EUR", f"L1 {concept}",
            period_start=None if stock else period.start,
        ),
    )  # fmt: skip


def test_lev2_ac4_eodhd_alleen_telt_bij_een_boekjaar_niet_bij_een_kwartaal() -> None:
    calendar = CALENDAR
    sources = [
        _eodhd("afschrijvingen_amortisatie", "50"),  # stroom, verwachte bron E→D
        _eodhd("voorraden", "70", stock=True),  # stand op het boekjaareinde
        _eodhd("netto_omzet", "25", "kwartaal"),
    ]

    confirmed = confirm(calendar, sources)
    statuses = {
        (c.concept, c.period.kind if c.period else "datum"): c.status
        for c in confirmed.confirmations
    }
    taken, result = snapshot(sources, calendar=calendar)

    assert statuses == {
        ("afschrijvingen_amortisatie", "boekjaar"): "leidend",
        ("voorraden", "datum"): "leidend",
    }
    assert [v.observation.period_kind for v in confirmed.uncoupled] == ["kwartaal"]
    assert {(v.concept, v.origin, tuple(s.source for s in v.sources)) for v in taken} == {
        ("afschrijvingen_amortisatie", "bevestigd", ("eodhd",)),
        ("voorraden", "bevestigd", ("eodhd",)),
    }
    assert result["afschrijvingen_amortisatie", "2024"].status == "beschikbaar"
    assert result["voorraden", Y2024.end].status == "beschikbaar"
