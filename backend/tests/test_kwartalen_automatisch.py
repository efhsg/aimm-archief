"""Kwartalen via kalendervoorstel en jaarsom (esef-leidend-3): pure functies, synthetische
bedragen; Meetbare acceptatie 1-6, 8 en 9 van `.ai/features/kwartalen-automatisch`.

Risico's: een kwartaal dat zonder bewezen totaal automatisch telt (ook bij een jaaranker
van alleen EODHD, twee gelijke kwartalen of een controleblokkade), een afrondingsverschil
dat de jaarsom of R3 ten onrechte laat falen of slagen, een kwartaalvoorstel met verkeerde
datums of dat een bestaand kwartaal overlapt, en een kalendertekort over kwartalen die
niet meer vereist zijn.
"""

import json
from collections.abc import Sequence
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from aimm.evidence.api import QUARTER_RULE_MONTHS, QUARTER_RULE_WEEKS, propose_quarters
from aimm.evidence.completeness import (
    EsefRounding,
    check_completeness,
    confirm,
    current_choices,
    document_rounding,
    overview,
    snapshot_observations,
    snapshot_rulings,
    snapshot_values,
    source_rounding,
    with_annual_sum,
)
from aimm.evidence.contracts import (
    Choice,
    CompletenessInput,
    Confirmation,
    FigureEvidence,
    FilingCheck,
    FinancialObservation,
    FiscalPeriod,
    ManualObservation,
    Observation,
    ObservationSource,
    SnapshotValue,
    SourceKind,
    SourceValue,
)
from aimm.evidence.normalization import esef_rounding

_COMPANY = uuid4()
_NOW = datetime(2026, 11, 15, tzinfo=UTC)
PEILDATUM = date(2026, 11, 15)
P2024 = "2024-01-01T00:00:00/2024-12-30T00:00:00"
P2025 = "2024-12-30T00:00:00/2025-12-29T00:00:00"


def _year(label: str, start: date, end: date) -> FiscalPeriod:
    return FiscalPeriod(_COMPANY, "boekjaar", label, start, end, "ESEF", None, _NOW)


Y2024 = _year("2024", date(2024, 1, 1), date(2024, 12, 29))
Y2025 = _year("2025", date(2024, 12, 30), date(2025, 12, 28))


def _confirmed(*years: FiscalPeriod) -> tuple[FiscalPeriod, ...]:
    """De boekjaren met hun voorgestelde kwartalen, bevestigd zonder EODHD-sleutel."""
    quarters = tuple(
        FiscalPeriod(_COMPANY, "kwartaal", p.label, p.start, p.end, p.rule, None, _NOW)
        for p in propose_quarters(years)
    )
    return (*years, *quarters)


CALENDAR = _confirmed(Y2024, Y2025)
# EODHD-kwartaalsleutels zijn kalenderkwartaaleinden.
_KEYS = {
    "2024": (date(2024, 3, 31), date(2024, 6, 30), date(2024, 9, 30), date(2024, 12, 31)),
    "2025": (date(2025, 3, 31), date(2025, 6, 30), date(2025, 9, 30), date(2025, 12, 31)),
}
_PATHS = {"2024": f"ifrs-full:Revenue {P2024}", "2025": f"ifrs-full:Revenue {P2025}"}
_SIX = Decimal(500_000)  # halve eenheid van decimals -6


def esef(concept: str, ifrs: str, amount: str, year: FiscalPeriod = Y2025) -> SourceValue:
    """Een ESEF-jaarwaarde met het bronpad van `_esef`: filing, concept en periode."""
    path = _PATHS[year.label].replace("Revenue", ifrs)
    return SourceValue(
        "esef",
        "F1",
        FinancialObservation(
            concept, "boekjaar", year.end, Decimal(amount), "bedrag", "EUR", f"F1 {path}",
            period_start=year.start, report_id="F1",
        ),
    )  # fmt: skip


def eodhd_year(concept: str, amount: str, year: FiscalPeriod = Y2025) -> SourceValue:
    key = date(int(year.label), 12, 31)
    return SourceValue(
        "eodhd",
        "L1",
        FinancialObservation(
            concept, "boekjaar", key, Decimal(amount), "bedrag", "EUR", f"L1 {concept} {key}"
        ),
    )


def quarters(concept: str, amounts: Sequence[str], year: str = "2025") -> list[SourceValue]:
    """EODHD-kwartaalwaarden op kalenderkwartaalsleutels; zonder periodebegin, zoals EODHD."""
    return [
        SourceValue(
            "eodhd",
            "L1",
            FinancialObservation(
                concept, "kwartaal", key, Decimal(amount), "bedrag", "EUR", f"L1 {concept} {key}"
            ),
        )
        for key, amount in zip(_KEYS[year], amounts, strict=False)
    ]


def rounding(concept: str = "Revenue", year: str = "2025", decimals: int = -6) -> EsefRounding:
    """De afronding zoals `esef_rounding` haar uit de opgeslagen filing leest."""
    item = {
        "value": "1",
        "decimals": decimals,
        "dimensions": {
            "concept": f"ifrs-full:{concept}",
            "entity": "scheme:LEI1",
            "period": P2024 if year == "2024" else P2025,
            "unit": "iso4217:EUR",
        },
    }
    namespaces = {"ifrs-full": "https://xbrl.ifrs.org/taxonomy/2024-03-27/ifrs-full"}
    payload = {"documentInfo": {"namespaces": namespaces}, "facts": {"f1": item}}
    return esef_rounding(json.dumps(payload), "F1")


def run(  # noqa: PLR0913 — de invoer blijft expliciet
    values: list[SourceValue],
    esef_round: EsefRounding | None = None,
    *,
    choices: Sequence[Choice] = (),
    checks: Sequence[FilingCheck] = (),
    manual: Sequence[ManualObservation] = (),
    calendar: tuple[FiscalPeriod, ...] = CALENDAR,
    reference_date: date = PEILDATUM,
) -> tuple[dict[tuple[str, object], Confirmation], tuple[SnapshotValue, ...], dict[object, str]]:
    """Bevestiging met jaarsom, wat een nieuw snapshot opneemt en zijn volledigheid."""
    current = current_choices(choices, (), calendar)
    result = with_annual_sum(
        confirm(calendar, values, manual, checks),
        current,
        calendar,
        reference_date=reference_date,
        checks=checks,
        rounding=esef_round,
    )
    taken = snapshot_values(result.confirmations, current)
    completeness = check_completeness(
        CompletenessInput(
            _COMPANY,
            reference_date,
            tuple(p.period for p in calendar),
            snapshot_observations(taken, current, checks, esef_round),
            snapshot_rulings(result.confirmations, current),
        )
    )
    found: dict[tuple[str, object], Confirmation] = {
        (c.concept, c.period.label if c.period is not None else c.on_date): c
        for c in result.confirmations
    }
    statuses: dict[object, str] = {
        (c.concept, c.period.label): c.status for c in completeness.combinations if c.period
    }
    return found, taken, statuses


def _status(found: dict[tuple[str, object], Confirmation], concept: str, year: str) -> list[str]:
    return [found[concept, f"{year}-Q{n}"].status for n in range(1, 5)]


# --- Kalendervoorstel (Meetbare acceptatie 1, 2 en 9) ------------------------------------


def test_ma1_kwartaalvoorstellen_volgen_weken_of_maanden() -> None:
    weekly = propose_quarters([Y2025])
    long_year = propose_quarters([_year("2020", date(2019, 12, 30), date(2021, 1, 3))])
    monthly = propose_quarters([_year("2025", date(2025, 1, 1), date(2025, 12, 31))])

    assert [(p.label, p.start, p.end) for p in weekly] == [
        ("2025-Q1", date(2024, 12, 30), date(2025, 3, 30)),
        ("2025-Q2", date(2025, 3, 31), date(2025, 6, 29)),
        ("2025-Q3", date(2025, 6, 30), date(2025, 9, 28)),
        ("2025-Q4", date(2025, 9, 29), date(2025, 12, 28)),
    ]
    assert {(p.year, p.rule) for p in weekly} == {("2025", QUARTER_RULE_WEEKS)}
    q4 = long_year[-1]
    assert (q4.start, q4.end, (q4.end - q4.start).days + 1) == (
        date(2020, 9, 28),
        date(2021, 1, 3),
        98,
    )
    assert [(p.start, p.end) for p in monthly] == [
        (date(2025, 1, 1), date(2025, 3, 31)),
        (date(2025, 4, 1), date(2025, 6, 30)),
        (date(2025, 7, 1), date(2025, 9, 30)),
        (date(2025, 10, 1), date(2025, 12, 31)),
    ]
    assert {p.rule for p in monthly} == {QUARTER_RULE_MONTHS}


def test_ma2_bevestigde_kwartalen_koppelen_aan_de_eodhd_sleutel() -> None:
    values = quarters("netto_omzet", ["1", "2", "3", "4"])

    result = confirm(CALENDAR, values)

    linked = {
        c.values[0].observation.provider_key: c.period.label
        for c in result.confirmations
        if c.period is not None
    }
    assert linked[date(2025, 3, 31)] == "2025-Q1"
    assert linked[date(2025, 12, 31)] == "2025-Q4"
    assert result.uncoupled == ()


def test_ma9_een_voorstel_dat_een_bestaand_kwartaal_overlapt_verschijnt_niet() -> None:
    q1 = next(p for p in CALENDAR if p.label == "2025-Q1")
    other = replace(q1, label="2025-Q2", start=date(2025, 3, 31), end=date(2025, 6, 22))

    assert [p.label for p in propose_quarters((Y2025, q1))] == ["2025-Q2", "2025-Q3", "2025-Q4"]
    # Een ander vastgelegd kwartaal overlapt Q2; Q3 en Q4 blijven bevestigbaar.
    assert [p.label for p in propose_quarters((Y2025, q1, other))] == ["2025-Q3", "2025-Q4"]
    assert propose_quarters(CALENDAR) == ()


# --- Jaarsom (Meetbare acceptatie 3, 4 en 8) ---------------------------------------------

_AHOLD_2025 = ["23276000000", "23092000000", "22494000000", "23490000000"]  # som 92352000000


def test_ma3_kwartalen_die_optellen_tot_het_esef_jaar_zijn_leidend_en_tellen() -> None:
    values = [esef("netto_omzet", "Revenue", "92352000000"), *quarters("netto_omzet", _AHOLD_2025)]

    found, taken, statuses = run(values, rounding())

    assert _status(found, "netto_omzet", "2025") == ["leidend"] * 4
    notice = found["netto_omzet", "2025-Q1"].notice
    assert notice is not None and "jaarsom" in notice
    counted = [v for v in taken if v.period is not None and v.period.kind == "kwartaal"]
    assert [(v.period.label, v.origin) for v in counted if v.period is not None] == [
        (f"2025-Q{n}", "bevestigd") for n in range(1, 5)
    ]
    assert {statuses["netto_omzet", f"2025-Q{n}"] for n in range(1, 5)} == {"beschikbaar"}


_WC = (
    "CashFlowsFromUsedInOperations",
    "CashFlowsFromUsedInOperationsBeforeChangesInWorkingCapital",
)


def test_mutatie_werkkapitaal_uit_esef_is_het_jaaranker_voor_de_eodhd_kwartalen() -> None:
    """Ahold 2025: ESEF 7.488 - 7.325 = 163 mln, EODHD-jaar 164 mln en vier kwartalen."""
    path = f"F1 ifrs-full:{_WC[0]} {P2025} - ifrs-full:{_WC[1]} {P2025}"
    annual = esef("mutatie_werkkapitaal", _WC[0], "163000000")
    annual = replace(annual, observation=replace(annual.observation, source_path=path))
    values = [
        annual,
        eodhd_year("mutatie_werkkapitaal", "164000000"),
        *quarters("mutatie_werkkapitaal", ["-466000000", "-29000000", "-286000000", "945000000"]),
    ]
    esef_round = {**rounding(_WC[0]), **rounding(_WC[1])}

    found, taken, _ = run(values, esef_round)

    year = found["mutatie_werkkapitaal", "2025"]
    assert year.status == "leidend"
    assert year.notice is not None and "EODHD" in year.notice
    assert _status(found, "mutatie_werkkapitaal", "2025") == ["leidend"] * 4
    (counted,) = [v for v in taken if v.period is not None and v.period.label == "2025"]
    assert counted.value == Decimal(163000000)
    # De afronding van het verschil is de som van beide halve afrondingseenheden.
    (esef_source,) = [s for s in counted.sources if s.source == "esef"]
    assert source_rounding(esef_source, esef_round) == 2 * _SIX


def _revenue(annual: str, amounts: Sequence[str], year: FiscalPeriod = Y2025) -> list[SourceValue]:
    return [
        esef("netto_omzet", "Revenue", annual, year),
        *quarters("netto_omzet", amounts, year.label),
    ]


@pytest.mark.parametrize(
    ("last", "esef_round", "expected"),
    [
        ("23492500000", True, "leidend"),  # verschil 2,5 mln is precies de marge
        ("23492500001", True, "één bron"),
        ("23492500000", False, "één bron"),  # zonder ESEF-afronding is de marge 2 mln
    ],
)
def test_de_marge_is_de_som_van_de_halve_afrondingseenheden(
    last: str, esef_round: bool, expected: str
) -> None:
    values = _revenue("92352000000", [*_AHOLD_2025[:3], last])

    found, _, _ = run(values, rounding() if esef_round else None)

    assert _status(found, "netto_omzet", "2025") == [expected] * 4


def _document_quarter(label: str, amount: str) -> ManualObservation:
    period = next(p for p in CALENDAR if p.label == label)
    return ManualObservation(
        id=uuid4(), company_id=_COMPANY, concept="netto_omzet", period_kind="kwartaal",
        period_label=label, period_start=period.start, period_end=period.end,
        value=Decimal(amount), unit="bedrag", currency="EUR", document_id=uuid4(),
        document_security_id=uuid4(), filename="kwartaalbericht.pdf",
        media_type="application/pdf", position=1, reason="synthetisch", recorded_at=_NOW,
    )  # fmt: skip


def test_ma4_kwartalen_buiten_de_marge_blijven_een_bron() -> None:
    cfo = "CashFlowsFromUsedInOperatingActivities"
    annual = esef("operationele_kasstroom", cfo, "6989000000")
    amounts = ["1500000000", "1700000000", "1800000000", "1985000000"]  # som 6985000000

    found, taken, statuses = run(
        [annual, *quarters("operationele_kasstroom", amounts)],
        rounding(cfo),
    )

    assert _status(found, "operationele_kasstroom", "2025") == ["één bron"] * 4
    assert found["operationele_kasstroom", "2025-Q1"].notice is None
    assert not [v for v in taken if v.period is not None and v.period.kind == "kwartaal"]
    assert statuses["operationele_kasstroom", "2025-Q1"] != "beschikbaar"


def test_ma4_zonder_vier_kwartalen_of_getelde_jaarwaarde_blijft_een_bron() -> None:
    missing, _, _ = run(_revenue("92352000000", _AHOLD_2025[:3]), rounding())
    without_year, _, _ = run(quarters("netto_omzet", _AHOLD_2025))

    assert [missing["netto_omzet", f"2025-Q{n}"].status for n in range(1, 4)] == ["één bron"] * 3
    assert _status(without_year, "netto_omzet", "2025") == ["één bron"] * 4


def test_ma8_jaaranker_van_alleen_eodhd_of_twee_gelijke_kwartalen_blijft_een_bron() -> None:
    eodhd_only, _, _ = run([eodhd_year("netto_omzet", "92352000000"),
                            *quarters("netto_omzet", _AHOLD_2025)])  # fmt: skip
    equal = ["23000000000", "23000000000", "23176000000", "23176000000"]  # som 92352000000
    twins, _, _ = run(_revenue("92352000000", equal), rounding())

    assert eodhd_only["netto_omzet", "2025"].status == "leidend"  # het jaar telt wel
    assert _status(eodhd_only, "netto_omzet", "2025") == ["één bron"] * 4
    assert _status(twins, "netto_omzet", "2025") == ["één bron"] * 4


def test_ma8_jaaranker_met_controleblokkade_blijft_een_bron() -> None:
    blocked = FilingCheck("F1", Y2025.start, Y2025.end, "EUR", "mislukt", "synthetisch")

    found, _, _ = run(_revenue("92352000000", _AHOLD_2025), rounding(), checks=[blocked])

    assert found["netto_omzet", "2025"].blocked is not None
    assert _status(found, "netto_omzet", "2025") == ["één bron"] * 4


def _choice(source: SourceKind, amount: str, origin: str) -> Choice:
    return Choice(
        id=UUID(int=7), company_id=_COMPANY, concept="netto_omzet", period_kind="boekjaar",
        period_label="2025", period_start=Y2025.start, period_end=Y2025.end,
        value=Decimal(amount), unit="bedrag", currency="EUR", source=source, origin=origin,
        source_path=f"{origin} pad", reason="proef", recorded_at=_NOW,
    )  # fmt: skip


def test_een_keuze_voor_de_esef_waarde_is_een_jaaranker_een_eodhd_keuze_niet() -> None:
    values = [*_revenue("92352000000", _AHOLD_2025), eodhd_year("netto_omzet", "92000000000")]
    esef_path = f"F1 {_PATHS['2025']}"
    esef_choice = replace(_choice("esef", "92352000000", "F1"), source_path=esef_path)

    by_esef, _, _ = run(values, rounding(), choices=[esef_choice])
    by_eodhd, _, _ = run(values, rounding(), choices=[_choice("eodhd", "92000000000", "L1")])

    assert _status(by_esef, "netto_omzet", "2025") == ["leidend"] * 4
    assert _status(by_eodhd, "netto_omzet", "2025") == ["één bron"] * 4


@pytest.mark.parametrize(
    ("extra", "expected"),
    [("keuze", "één bron"), ("document", "leidend"), ("verlopen keuze", "één bron")],
)
def test_ma8_een_kwartaal_met_keuze_houdt_het_jaar_een_bron(extra: str, expected: str) -> None:
    """Q1 heeft naast de EODHD-waarde een keuze: alle vier blijven zoals ze waren, ook als de
    som met de gekozen waarde zou aansluiten (R4-F1). Met een gelijke documentwaarde is Q1
    `bevestigd` en tellen de andere via de gemengde jaarsom (esef-leidend-6)."""
    values = _revenue("92352000000", _AHOLD_2025)
    q1 = next(p for p in CALENDAR if p.label == "2025-Q1")
    choice = replace(
        _choice("eodhd", "23276000000", "L1"), period_kind="kwartaal", period_label="2025-Q1",
        period_start=q1.start, period_end=q1.end if extra == "keuze" else q1.end.replace(day=1),
    )  # fmt: skip
    manual = [_document_quarter("2025-Q1", "23276000000")] if extra == "document" else []
    choices = [] if extra == "document" else [choice]

    found, _, _ = run(values, rounding(), choices=choices, manual=manual)

    assert [found["netto_omzet", f"2025-Q{n}"].status for n in range(2, 5)] == [expected] * 3


# --- Esef-leidend-5: documentkwartalen via de jaarsom ------------------------------------


def _figure_quarter(label: str, shown: str) -> ManualObservation:
    """Een automatische documentwaarde in miljoenen, zoals een figure-run haar vastlegt."""
    millions = Decimal(shown.replace(",", "")) * 1_000_000
    figure = FigureEvidence(uuid4(), f"Net sales {shown}", label, shown, 1_000_000)
    return replace(_document_quarter(label, str(millions)), figure=figure)


@pytest.mark.parametrize(
    ("q4", "expected"),
    [
        ("23,492", "leidend"),  # som 2 mln boven het jaar; marge 5 x 0,5 mln
        ("23,492.6", None),  # som 2,6 mln erboven; marge 4 x 0,5 + 0,05 mln: net erbuiten
    ],
)
def test_ma4_documentkwartalen_tellen_via_de_jaarsom_boven_afwijkende_eodhd(
    q4: str, expected: str | None
) -> None:
    """Vier documentkwartalen (getoond in miljoenen: halve eenheid 0,5 mln, met één decimaal
    0,05 mln) en het ESEF-jaar (0,5 mln): de marge is de som van hun halve
    afrondingseenheden. Binnen de marge zijn ze `leidend` boven EODHD-kwartalen die elk 1 mln
    afwijken; daarbuiten blijft een kwartaal dat van EODHD afwijkt een conflict."""
    shown = ["23,276", "23,092", "22,494", q4]
    manual = [_figure_quarter(f"2025-Q{n}", s) for n, s in enumerate(shown, 1)]
    eodhd = quarters("netto_omzet", [str(int(a) + 1_000_000) for a in _AHOLD_2025])
    values = [esef("netto_omzet", "Revenue", "92352000000"), *eodhd]

    found, taken, statuses = run(values, {**rounding(), **document_rounding(manual)}, manual=manual)

    if expected is None:
        assert _status(found, "netto_omzet", "2025") == ["conflict"] * 4
        assert statuses["netto_omzet", "2025-Q1"] != "beschikbaar"
        return
    assert _status(found, "netto_omzet", "2025") == [expected] * 4
    q4_value = next(v for v in taken if v.period is not None and v.period.label == "2025-Q4")
    assert (q4_value.value, [s.source for s in q4_value.sources]) == (
        Decimal("23492000000"),
        ["document"],
    )
    assert statuses["netto_omzet", "2025-Q4"] == "beschikbaar"


def test_een_handmatige_documentwaarde_heeft_geen_marge() -> None:
    """Dezelfde kwartalen als handmatige waarden (exact, marge alleen die van het jaar): een
    som 2,5 mln boven het jaar sluit niet aan."""
    amounts = [*_AHOLD_2025[:3], "23492500000"]
    manual = [_document_quarter(f"2025-Q{n}", a) for n, a in enumerate(amounts, 1)]

    found, _, _ = run([esef("netto_omzet", "Revenue", "92352000000")], rounding(), manual=manual)

    assert _status(found, "netto_omzet", "2025") == ["één bron"] * 4


def test_een_lopend_boekjaar_telt_niet_via_de_jaarsom() -> None:
    values = _revenue("92352000000", _AHOLD_2025)

    found, _, _ = run(values, rounding(), reference_date=Y2025.end)

    assert _status(found, "netto_omzet", "2025") == ["één bron"] * 4


def test_esef_afronding_per_feit_de_nauwkeurigste_en_zonder_decimals_nul() -> None:
    def item(concept: str, decimals: int | None, **extra: str) -> dict[str, object]:
        dimensions = {"concept": f"ifrs-full:{concept}", "entity": "scheme:L", "period": P2025,
                      "unit": "iso4217:EUR"} | extra  # fmt: skip
        found: dict[str, object] = {"value": "1", "dimensions": dimensions}
        return found if decimals is None else found | {"decimals": decimals}

    namespaces = {"ifrs-full": "https://xbrl.ifrs.org/taxonomy/2024-03-27/ifrs-full"}
    facts = {
        "a": item("Revenue", -6),
        "b": item("Revenue", -3),
        "c": item("GrossProfit", None),
        "d": item("Inventories", -6, **{"ifrs-full:Segment": "x"}),  # dimensionaal
    }
    payload = {"documentInfo": {"namespaces": namespaces}, "facts": facts}

    found = esef_rounding(json.dumps(payload), "F9")

    assert found == {
        ("F9", f"ifrs-full:Revenue {P2025}"): Decimal(500),
        ("F9", f"ifrs-full:GrossProfit {P2025}"): Decimal(0),
    }
    assert esef_rounding("geen json", "F9") == {}


def test_een_marge_die_niet_te_berekenen_is_geeft_geen_jaarsom_en_een_r3_conflict() -> None:
    """decimals -1000001 (Decimal.Overflow): geen uitzondering in bevestiging of snapshot;
    de jaarsom geldt niet en R3 geeft een conflict met reden (R4-F2)."""
    values = _revenue("92352000000", _AHOLD_2025)
    huge = rounding(decimals=-1000001)

    found, _, _ = run(values, huge)

    assert huge == {("F1", f"ifrs-full:Revenue {P2025}"): None}
    assert _status(found, "netto_omzet", "2025") == ["één bron"] * 4
    periods = {p.label: p.period for p in CALENDAR}
    chosen = [
        Observation("netto_omzet", Decimal("100000000"), "bedrag", "EUR", "leverancier",
                    chosen=True, period=periods["2025"], esef=True, rounding=None),
        *(Observation("netto_omzet", Decimal("25000000"), "bedrag", "EUR", "document",
                      chosen=True, period=periods[f"2025-Q{n}"]) for n in range(1, 5)),
    ]  # fmt: skip
    result = check_completeness(
        CompletenessInput(_COMPANY, PEILDATUM, tuple(periods.values()), tuple(chosen))
    )
    q1 = next(c for c in result.combinations
              if c.concept == "netto_omzet" and c.period == periods["2025-Q1"])  # fmt: skip
    assert q1.status == "conflicterend"
    assert q1.reasons


# --- R3 met marge (Meetbare acceptatie 6) ------------------------------------------------


@pytest.mark.parametrize(("q4", "conflict"), [("25500000", False), ("25500001", True)])
def test_ma6_r3_gebruikt_dezelfde_marge(q4: str, conflict: bool) -> None:
    """Vier gekozen documentkwartalen (exact) tegen een ESEF-jaar met decimals -6: een
    verschil tot 0,5 mln sluit aan."""
    periods = {p.label: p.period for p in CALENDAR}

    def observation(label: str, amount: str, half: Decimal = Decimal(0)) -> Observation:
        source: ObservationSource = "leverancier" if half else "document"  # jaar uit ESEF
        return Observation(
            "netto_omzet", Decimal(amount), "bedrag", "EUR", source, chosen=True,
            period=periods[label], rounding=half, esef=half > 0,
        )  # fmt: skip

    chosen = [
        observation("2025", "100000000", _SIX),
        *(observation(f"2025-Q{n}", "25000000") for n in range(1, 4)),
        observation("2025-Q4", q4),
    ]
    result = check_completeness(
        CompletenessInput(_COMPANY, PEILDATUM, tuple(periods.values()), tuple(chosen))
    )

    q1 = next(
        c
        for c in result.combinations
        if c.concept == "netto_omzet" and c.period is not None and c.period.label == "2025-Q1"
    )
    assert q1.status == ("conflicterend" if conflict else "beschikbaar")
    assert bool(q1.reasons) == conflict


# --- Vereiste perioden (Meetbare acceptatie 5) -------------------------------------------


def test_ma5_geen_kalendertekort_over_kwartalen_en_geen_lopend_kwartaal() -> None:
    q1_2026 = FiscalPeriod(
        _COMPANY, "kwartaal", "2026-Q1", date(2025, 12, 29), date(2026, 3, 29), "x", None, _NOW
    )
    calendar = (*CALENDAR, q1_2026)

    shown = overview(calendar, confirm(calendar, []), (), (), {}, reference_date=PEILDATUM)
    result = check_completeness(
        CompletenessInput(_COMPANY, PEILDATUM, tuple(p.period for p in calendar), ())
    )

    # Alleen het tekort aan boekjaren; geen tekort over kwartalen.
    [gap] = shown.gaps
    assert "boekjaarperioden" in gap.reason
    revenue = [
        c.period.label
        for c in result.combinations
        if c.concept == "netto_omzet" and c.period is not None and c.period.kind == "kwartaal"
    ]
    assert revenue == [f"{y}-Q{n}" for y in ("2024", "2025") for n in range(1, 5)]

    def dates(concept: str) -> list[date]:
        return [c.on_date for c in result.combinations if c.concept == concept and c.on_date]

    assert dates("voorraden") == [Y2024.end, Y2025.end]
    assert dates("aandelen_uitstaand") == [Y2024.end, Y2025.end, PEILDATUM]
