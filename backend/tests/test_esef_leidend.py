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
Y2024 = FiscalPeriod(
    _COMPANY, "boekjaar", "2024", date(2024, 1, 1), date(2024, 12, 29), "ESEF", None, _NOW
)
Y2025 = FiscalPeriod(
    _COMPANY, "boekjaar", "2025", date(2024, 12, 30), date(2025, 12, 28), "ESEF", None, _NOW
)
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


def outcome(*facts: dict[str, Any]) -> list[tuple[str, str]]:
    return [(c.outcome, c.reason) for c in checks(*facts)]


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
    [
        ("41", None, "geslaagd"),  # tolerantie 0,5 + 0,5 + 0 = 1
        ("42", None, "mislukt"),
        ("39", None, "geslaagd"),
    ],
)
def test_tolerantie_is_de_som_van_de_afrondingsafstanden(
    gross: str, decimals: object, expected: str
) -> None:
    (check,) = checks(
        fact("Revenue", "100"), fact("CostOfSales", "60"), fact("GrossProfit", gross, decimals)
    )

    assert (check.outcome, check.tolerance) == (expected, Decimal(1))


def test_zonder_decimals_is_de_tolerantie_nul() -> None:
    def gross(value: str) -> str:
        facts = (fact("Revenue", "100", None), fact("CostOfSales", "60", None))
        (check,) = checks(*facts, fact("GrossProfit", value, None))
        assert check.tolerance == 0
        return check.outcome

    assert (gross("40"), gross("40.01")) == ("geslaagd", "mislukt")


def test_ontbrekende_of_nil_kostprijs_is_niet_uitvoerbaar() -> None:
    revenue, gross = fact("Revenue", "100"), fact("GrossProfit", "40")

    assert outcome(revenue, gross) == [("niet uitvoerbaar", "kostprijs ontbreekt")]
    assert outcome(revenue, fact("CostOfSales", None), gross) == [
        ("niet uitvoerbaar", "kostprijs is nil")
    ]


@pytest.mark.parametrize(
    "cost",
    [
        fact("CostOfSales", "60", period=P2025),  # andere periode
        fact("CostOfSales", "60", unit="iso4217:USD"),  # andere valuta
        fact("CostOfSales", "60", **{"ifrs-full:SegmentsAxis": "ifrs-full:X"}),  # dimensie
        fact("ext:CostOfSales", "60"),  # andere namespace
        fact("CostOfSales", "60", entity="scheme:ANDER"),  # andere entiteit
    ],
)
def test_geen_fictieve_aansluiting_over_periode_valuta_dimensie_of_namespace(
    cost: dict[str, Any],
) -> None:
    found = checks(fact("Revenue", "100"), cost, fact("GrossProfit", "40"))

    assert [c.outcome for c in found if c.start == Y2024.start and c.currency == "EUR"] == [
        "niet uitvoerbaar"
    ]
    assert all(c.outcome == "niet uitvoerbaar" for c in found)


@pytest.mark.parametrize(
    ("cost", "reason"),
    [
        (fact("CostOfSales", "zestig"), "facts.f1.value: geen getal"),
        (fact("CostOfSales", True), "facts.f1.value: geen getal"),
        (fact("CostOfSales", "NaN"), "facts.f1.value: geen eindig getal"),
        (fact("CostOfSales", "60", 0.5), "facts.f1.decimals: ongeldige precisie Decimal('0.5')"),
        (fact("CostOfSales", "60", "INF"), "facts.f1.decimals: ongeldige precisie 'INF'"),
        (fact("CostOfSales", "60", True), "facts.f1.decimals: ongeldige precisie True"),
    ],
)
def test_misvormde_kostprijs_geeft_fout_met_vindplaats(cost: dict[str, Any], reason: str) -> None:
    (check,) = checks(fact("Revenue", "100"), cost, fact("GrossProfit", "40"))

    assert (check.outcome, check.reason, check.blocks) == ("fout", reason, True)
    assert check.paths == (f"F1 ifrs-full:CostOfSales {P2024}",)


_MIXED = "2024-01-01T00:00:00/2024-12-30T00:00:00Z"  # begin zonder, einde met tijdzone
_YEAR_ONE = "0001-01-01T00:00:00/0001-01-01T00:00:00"  # einde - 1 µs valt buiten het bereik


def _year_2024(cost: dict[str, Any], revenue: object = 0) -> list[dict[str, Any]]:
    return [fact("Revenue", "100", revenue), cost, fact("GrossProfit", "40")]


@pytest.mark.parametrize(
    ("facts", "start"),
    [
        (_year_2024(fact("CostOfSales", "60", period=_MIXED)), Y2024.start),
        (_year_2024(fact("CostOfSales", "60", period=_YEAR_ONE)), date(1, 1, 1)),
        (_year_2024(fact("CostOfSales", "60", -1000001)), Y2024.start),
        (_year_2024(fact("CostOfSales", "60", 10**7)), Y2024.start),
        (_year_2024(fact("CostOfSales", "1E+1000000")), Y2024.start),
        (_year_2024(fact("CostOfSales", "60", -1000000), -1000000), Y2024.start),
    ],
)
def test_onleesbare_periode_of_onberekenbare_waarde_geeft_fout_voor_alleen_die_groep(
    facts: list[dict[str, Any]], start: date
) -> None:
    valid = (fact(c, v, period=P2025) for c, v in (("Revenue", "100"), ("CostOfSales", "60")))
    found = checks(*valid, fact("GrossProfit", "40", period=P2025), *facts)

    (failed,) = [c for c in found if c.outcome == "fout"]
    assert failed.start == start
    assert any(path.startswith("F1 ifrs-full:CostOfSales ") for path in failed.paths)
    assert [c.outcome for c in found if c.start == Y2025.start] == ["geslaagd"]


def test_vijandige_invoer_geeft_geen_exception() -> None:
    hostile: list[str] = [
        "geen json",
        "[]",
        json.dumps({"documentInfo": [], "facts": {}}),
        json.dumps({"documentInfo": {"namespaces": NAMESPACES}, "facts": []}),
        json.dumps(
            {
                "documentInfo": {"namespaces": NAMESPACES},
                "facts": {
                    "a": "tekst",
                    "b": {"dimensions": "x"},
                    "c": {"value": "1", "dimensions": {"concept": 3, "period": P2024}},
                    "d": fact("Revenue", "100", period="gisteren"),
                    "e": fact("Revenue", {"x": 1}),
                },
            }
        ),
    ]

    results = [gross_profit_checks(text, "F1") for text in hostile]

    assert results[:4] == [(), (), (), ()]
    assert [c.outcome for c in results[4]] == ["fout"]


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
) -> tuple[tuple[SnapshotValue, ...], dict[tuple[str, object], CombinationResult]]:
    """Wat een nieuw snapshot opneemt, en de volledigheid per (begrip, periodelabel of datum)."""
    manual = manual or []
    current = current_choices(choices or [], manual, calendar)
    confirmations = confirm(calendar, values, manual, found or [], ends).confirmations
    taken = snapshot_values(confirmations, current)
    result = check_completeness(
        CompletenessInput(
            _COMPANY,
            PEILDATUM,
            tuple(p.period for p in calendar),
            snapshot_observations(taken, current, found or []),
            snapshot_rulings(confirmations, current),
        )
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
) -> dict[tuple[str, str], OverviewRow]:
    """Het overzicht in het dossier per (begrip, periode), uit dezelfde invoer als `snapshot`."""
    manual = manual or []
    current = current_choices(choices or [], manual, calendar)
    result = confirm(calendar, values, manual, found or [], ends)
    shown = overview(
        calendar, result, manual, choices or [], current, reference_date=PEILDATUM,
        checks=found or [],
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
    assert (other["netto_omzet", "2024"].status, other["netto_omzet", "2024"].reasons) == (
        "conflicterend",
        ("esef 100, document 99",),
    )
    assert (resolved["netto_omzet", "2024"].status, resolved["netto_omzet", "2024"].value) == (
        "beschikbaar",
        Decimal(99),
    )


def test_ac3_esef_nul_telt_wel_en_een_eodhd_nul_alleen_niet() -> None:
    _, eodhd_zero = snapshot([value("resultaat_voor_belasting", "0", "eodhd", origin="L1")])
    _, zero = snapshot([value("resultaat_voor_belasting", "0")])
    _, usd = snapshot([value("resultaat_voor_belasting", "5", currency="USD")])

    assert eodhd_zero["resultaat_voor_belasting", "2024"].status == "ongeldig"  # R1 blijft
    zero_result = zero["resultaat_voor_belasting", "2024"]
    assert (zero_result.status, zero_result.value) == ("beschikbaar", Decimal(0))
    assert usd["resultaat_voor_belasting", "2024"].status == "ongeldig"  # geen stille conversie


def test_herpresentatie_zonder_bekend_periode_einde_blijft_conflicterend() -> None:
    _, result = snapshot(
        [value("netto_omzet", "100", origin="F1"), value("netto_omzet", "99", origin="F2")]
    )

    assert (result["netto_omzet", "2024"].status, result["netto_omzet", "2024"].reasons) == (
        "conflicterend",
        ("herpresentatie: filing F1 100, filing F2 99",),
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


def test_ac5_gelijke_documentwaarde_draagt_alleen_omzet_en_de_bevinding_blijft() -> None:
    manual = [document("netto_omzet", "100")]

    (revenue,) = [
        c
        for c in confirm(CALENDAR, _ac5_values(), manual, _AC5_CHECKS).confirmations
        if c.concept == "netto_omzet" and c.period == Y2024.period
    ]
    taken, result = snapshot(_ac5_values(), manual, _AC5_CHECKS)

    assert (revenue.status, revenue.blocked, revenue.automatic) == ("bevestigd", None, True)
    assert [c.outcome for c in revenue.checks] == ["geslaagd", "mislukt"]
    assert result["netto_omzet", "2024"].status == "beschikbaar"
    assert result["brutomarge", "2024"].status == "ongeldig"
    (taken_revenue,) = [v for v in taken if v.concept == "netto_omzet" and v.period == Y2024.period]
    assert taken_revenue.document_confirmed
    assert [s.source for s in taken_revenue.sources] == ["esef", "esef", "document"]


def test_ac5_en_ac6_een_esef_keuze_telt_alleen_zonder_blokkade_of_met_document() -> None:
    sources = [value("netto_omzet", "100"), value("netto_omzet", "101", "eodhd", origin="L1")]
    old = [choice("netto_omzet", "esef", "100")]  # uit een eerder ESEF/EODHD-conflict

    taken, passing = snapshot(sources, choices=old, found=[check("geslaagd")])
    _, failing = snapshot(sources, choices=old, found=[check("mislukt")])
    _, carried = snapshot(
        sources, [document("netto_omzet", "100")], [check("mislukt")], choices=old
    )

    (kept,) = taken
    assert (kept.origin, kept.choice_id, kept.choice_reason) == (
        "keuze",
        UUID(int=7),
        "eerder gekozen",
    )
    assert passing["netto_omzet", "2024"].status == "beschikbaar"
    assert failing["netto_omzet", "2024"].status == "ongeldig"
    assert carried["netto_omzet", "2024"].status == "beschikbaar"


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


def test_bij_een_blokkade_is_alleen_de_documentwaarde_kiesbaar() -> None:
    manual = [document("netto_omzet", "99")]

    row = rows([value("netto_omzet", "100")], manual, [check("mislukt")])["netto_omzet", "2024"]

    assert row.status == "conflict"
    assert [(v.value.source, v.choosable) for v in row.values] == [
        ("esef", False),
        ("document", True),
    ]


def test_alleen_leidend_zonder_blokkade_telt_automatisch() -> None:
    sources = [value("netto_omzet", "100")]

    free = rows(sources)["netto_omzet", "2024"]
    held = rows(sources, found=[check("mislukt")])["netto_omzet", "2024"]

    assert (free.status, free.automatic, free.blocked) == ("leidend", True, None)
    assert (held.status, held.automatic, held.usable) == ("leidend", False, False)
    assert held.blocked is not None


def test_een_door_een_document_opgeheven_blokkade_staat_niet_open() -> None:
    sources = [value("netto_omzet", "100")]
    other = document("netto_omzet", "99")
    chosen = choice("netto_omzet", "document", "99", str(other.id))

    equal = rows(sources, [document("netto_omzet", "100")], [check("mislukt")])
    by_choice = rows(sources, [other], [check("mislukt")], [chosen])

    for row in (equal["netto_omzet", "2024"], by_choice["netto_omzet", "2024"]):
        assert (row.blocked, row.usable, row.attention) == (None, True, None)
        assert row.block_lifted is not None
        assert [c.outcome for c in row.checks] == ["mislukt"]  # zichtbaar onder Alles


@pytest.mark.parametrize("sources", [[], [value("netto_omzet", "101", "eodhd", origin="L1")]])
def test_een_esef_keuze_zonder_actuele_esef_waarde_blijft_geblokkeerd(
    sources: list[SourceValue],
) -> None:
    """Na een herimport zonder omzetfeit (nil) koppelt de controle nog aan de periode."""
    sources = [value("brutomarge", "40"), *sources]
    old = [choice("netto_omzet", "esef", "100")]
    failing = [check("fout")]
    manual = [document("netto_omzet", "100")]

    _, blocked = snapshot(sources, found=failing, choices=old)
    _, carried = snapshot(sources, manual, failing, choices=old)
    shown = rows(sources, found=failing, choices=old)["netto_omzet", "2024"]
    supported = rows(sources, manual, failing, choices=old)["netto_omzet", "2024"]

    assert blocked["netto_omzet", "2024"].status == "ongeldig"
    assert "fout" in blocked["netto_omzet", "2024"].reasons[0]
    assert (shown.usable, shown.attention) == (False, "controleblokkade")
    assert [c.outcome for c in shown.checks] == ["fout"]
    assert carried["netto_omzet", "2024"].status == "beschikbaar"
    assert (supported.usable, supported.attention) == (True, None)


@pytest.mark.parametrize(
    ("amount", "currency", "problem"),
    [("300", "USD", "valuta USD, verwacht EUR"), ("-1", "EUR", "teken past niet bij het begrip")],
)
def test_overzicht_telt_alleen_wat_het_snapshot_als_geldig_opneemt(
    amount: str, currency: str, problem: str
) -> None:
    sources = [value("netto_omzet", amount, currency=currency)]

    _, result = snapshot(sources)
    row = rows(sources)["netto_omzet", "2024"]

    assert (result["netto_omzet", "2024"].status, row.status) == ("ongeldig", "leidend")
    assert problem in result["netto_omzet", "2024"].reasons
    assert (row.usable, row.attention) == (False, f"ongeldige waarde: {problem}")


_QUARTERS_2024 = tuple(
    FiscalPeriod(_COMPANY, "kwartaal", f"2024-Q{n}", start, end, "ESEF", None, _NOW)
    for n, (start, end) in enumerate(
        [
            (date(2024, 1, 1), date(2024, 3, 31)),
            (date(2024, 4, 1), date(2024, 6, 30)),
            (date(2024, 7, 1), date(2024, 9, 29)),
            (date(2024, 9, 30), date(2024, 12, 29)),
        ],
        start=1,
    )
)


@pytest.mark.parametrize(("annual", "adds_up"), [("101", False), ("100", True)])
def test_overzicht_volgt_de_kwartaalaansluiting_van_het_snapshot(
    annual: str, adds_up: bool
) -> None:
    """R3: vier gekozen documentkwartalen die niet optellen tot het ESEF-jaar tellen in het
    overzicht niet mee en vragen aandacht, net als in het snapshot."""
    calendar = (*CALENDAR, *_QUARTERS_2024)
    manual = [document("netto_omzet", "25", q) for q in _QUARTERS_2024]
    chosen = [
        choice("netto_omzet", "document", "25", str(d.id), period=q, number=n)
        for n, (d, q) in enumerate(zip(manual, _QUARTERS_2024, strict=True), start=10)
    ]
    sources = [value("netto_omzet", annual)]

    _, result = snapshot(sources, manual, choices=chosen, calendar=calendar)
    shown = rows(sources, manual, choices=chosen, calendar=calendar)

    for q in _QUARTERS_2024:
        key = ("netto_omzet", q.label)
        assert (result[key].status == "beschikbaar") is adds_up
        assert (shown[key].usable, shown[key].attention is None) == (adds_up, adds_up)
        if not adds_up:
            assert shown[key].attention == f"onopgelost conflict: {result[key].reasons[0]}"
    year = ("netto_omzet", "2024")
    assert (result[year].status, shown[year].usable, shown[year].attention) == (
        "beschikbaar",
        True,
        None,
    )


def test_een_gekozen_eodhd_waarde_vraagt_nog_steeds_het_document() -> None:
    sources = [value("netto_omzet", "100"), value("netto_omzet", "101", "eodhd", origin="L1")]

    _, result = snapshot(sources, choices=[choice("netto_omzet", "eodhd", "101", "L1")])

    assert result["netto_omzet", "2024"].status == "ongeldig"


def test_een_gekozen_eodhd_waarde_gelijk_aan_esef_vraagt_nog_steeds_het_document() -> None:
    """De gelijke ESEF-waarde staat bij de bronnen, maar de keuze telt als EODHD-keuze."""
    sources = [value("netto_omzet", "100"), value("netto_omzet", "100", "eodhd", origin="L1")]
    manual = [document("netto_omzet", "99")]
    chosen = [choice("netto_omzet", "eodhd", "100", "L1")]

    taken, result = snapshot(sources, manual, [check("geslaagd")], chosen)
    row = rows(sources, manual, [check("geslaagd")], chosen)["netto_omzet", "2024"]

    (kept,) = taken
    assert [s.source for s in kept.sources] == ["esef", "eodhd"]
    assert result["netto_omzet", "2024"].status == "ongeldig"
    assert (row.usable, row.attention is not None) == (False, True)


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
    assert f"filing F1 {_OLD} EUR" in item.notice
    assert f"filing F2 {_NEW} EUR" in item.notice
    assert "filing F2 telt" in item.notice
    assert confirmed.status == "bevestigd"
    (revenue,) = taken
    assert (revenue.value, [(s.source, s.origin) for s in revenue.sources]) == (
        Decimal(_NEW),
        [("esef", "F2")],
    )
    assert result["netto_omzet", "2024"].status == "beschikbaar"


def test_lev2_ac2_afwijkend_document_of_gelijk_periode_einde_blijft_een_conflict() -> None:
    _, other = snapshot(_restated(), [document("netto_omzet", _OLD)], ends=_ENDS)
    _, equal = snapshot(_restated(), [document("netto_omzet", _NEW)], ends=_ENDS)
    (tie,) = confirm(
        CALENDAR, _restated(), filing_ends={"F1": _ENDS["F2"], "F2": _ENDS["F2"]}
    ).confirmations

    assert other["netto_omzet", "2024"].status == "conflicterend"
    assert equal["netto_omzet", "2024"].status == "beschikbaar"
    assert tie.status == "conflict"


@pytest.mark.parametrize(
    ("failing", "status"), [("F0", "beschikbaar"), ("F1", "beschikbaar"), ("F2", "ongeldig")]
)
def test_lev2_ac3_alleen_de_controle_van_de_getelde_filing_blokkeert(
    failing: str, status: str
) -> None:
    """Drie filings: F0 en F2 geven dezelfde waarde, F1 wijkt af; alleen F2 telt."""
    values = [value("netto_omzet", _NEW, origin="F0"), *_restated()]
    ends = {"F0": date(2023, 12, 31), **_ENDS}
    found = [check("mislukt" if f == failing else "geslaagd", filing=f) for f in ends]

    (item,) = confirm(CALENDAR, values, [], found, ends).confirmations
    taken, result = snapshot(values, found=found, ends=ends)
    row = rows(values, found=found, ends=ends)["netto_omzet", "2024"]

    assert (item.blocked is None) is (status == "beschikbaar")
    assert result["netto_omzet", "2024"].status == status
    assert row.usable is (status == "beschikbaar")
    assert [[(s.source, s.origin) for s in v.sources] for v in taken] == (
        [[("esef", "F2")]] if status == "beschikbaar" else []
    )


@pytest.mark.parametrize(
    ("failing", "status"), [("F0", "beschikbaar"), ("F1", "beschikbaar"), ("F2", "ongeldig")]
)
def test_lev2_ac3_bij_een_keuze_draagt_een_oudere_filing_niet(failing: str, status: str) -> None:
    """Zoals hierboven, met een keuze voor de getelde filing F2: F0 geeft dezelfde waarde,
    maar telt niet, dus draagt ze de keuze niet en blokkeert haar controle niet."""
    values = [value("netto_omzet", _NEW, origin="F0"), *_restated()]
    ends = {"F0": date(2023, 12, 31), **_ENDS}
    found = [check("mislukt" if f == failing else "geslaagd", filing=f) for f in ends]
    chosen = [choice("netto_omzet", "esef", _NEW, "F2")]

    taken, result = snapshot(values, found=found, choices=chosen, ends=ends)
    row = rows(values, found=found, choices=chosen, ends=ends)["netto_omzet", "2024"]

    assert result["netto_omzet", "2024"].status == status
    assert row.usable is (status == "beschikbaar")
    assert [[(s.source, s.origin) for s in v.sources] for v in taken] == [[("esef", "F2")]]


def test_lev2_een_keuze_gaat_voor_op_de_herpresentatie() -> None:
    chosen = [choice("netto_omzet", "esef", _OLD, "F1")]

    taken, result = snapshot(_restated(), choices=chosen, ends=_ENDS)

    (kept,) = taken
    assert (kept.origin, kept.value) == ("keuze", Decimal(_OLD))
    assert result["netto_omzet", "2024"].status == "beschikbaar"


Q4_2024 = FiscalPeriod(
    _COMPANY, "kwartaal", "2024-Q4", date(2024, 9, 30), date(2024, 12, 29), "ESEF", None, _NOW
)


def _eodhd(
    concept: str, amount: str, kind: FinancialPeriodKind = "boekjaar", *, stock: bool = False
) -> SourceValue:
    period = Q4_2024 if kind == "kwartaal" else Y2024
    return SourceValue(
        "eodhd",
        "L1",
        FinancialObservation(
            concept, kind, period.end, Decimal(amount), "bedrag", "EUR", f"L1 {concept}",
            period_start=None if stock else period.start,
        ),
    )  # fmt: skip


def test_lev2_ac4_eodhd_alleen_telt_bij_een_boekjaar_niet_bij_een_kwartaal() -> None:
    calendar = (*CALENDAR, Q4_2024)
    sources = [
        _eodhd("afschrijvingen_amortisatie", "50"),  # stroom, verwachte bron E→D
        _eodhd("voorraden", "70", stock=True),  # stand op het boekjaareinde
        _eodhd("netto_omzet", "25", "kwartaal"),
    ]

    statuses = {
        (c.concept, c.period.kind if c.period else "datum"): c.status
        for c in confirm(calendar, sources).confirmations
    }
    taken, result = snapshot(sources, calendar=calendar)

    assert statuses == {
        ("afschrijvingen_amortisatie", "boekjaar"): "leidend",
        ("voorraden", "datum"): "leidend",
        ("netto_omzet", "kwartaal"): "één bron",
    }
    assert {(v.concept, v.origin, tuple(s.source for s in v.sources)) for v in taken} == {
        ("afschrijvingen_amortisatie", "bevestigd", ("eodhd",)),
        ("voorraden", "bevestigd", ("eodhd",)),
    }
    assert result["afschrijvingen_amortisatie", "2024"].status == "beschikbaar"
    assert result["voorraden", Y2024.end].status == "beschikbaar"
    assert result["netto_omzet", "2024-Q4"].status != "beschikbaar"
