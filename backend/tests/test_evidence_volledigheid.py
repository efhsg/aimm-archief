"""Volledigheidscontrole (F2.7) met twee synthetische Ahold-snapshots; geen echte data.

Het volledige snapshot heeft voor elk begrip een gekozen waarneming over de hele
kalender; de controle kiest zelf welke perioden nodig zijn. Het onvolledige snapshot
mist de capex van het laatste afgesloten boekjaar 2024 en heeft een conflicterende
aandelenstand op de peildatum (leverancier tegenover handmatig, zonder keuze).
"""

from collections.abc import Callable
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal
from uuid import UUID

import pytest

from aimm.application.bootstrap import VERPLICHTING
from aimm.evidence.catalog import CATALOG, CATALOG_VERSION
from aimm.evidence.completeness import (
    check_completeness,
    confirm,
    couple_financials,
    expand,
    snapshot_values,
)
from aimm.evidence.contracts import (
    CombinationResult,
    CompletenessInput,
    CompletenessResult,
    Concept,
    FinancialObservation,
    FinancialPeriodKind,
    FiscalPeriod,
    IncompleteCalendarError,
    Observation,
    ObservationSource,
    PeriodLink,
    PeriodRequirement,
    ReportingPeriod,
    SourceValue,
)

COMPANY = UUID("00000000-0000-4000-8000-0000000000a1")
PEILDATUM = date(2025, 11, 5)
_DAY = timedelta(days=1)


def _calendar() -> tuple[ReportingPeriod, ...]:
    """Boekjaren 2019 t/m 2026 van 52/53 weken (2020 en 2026: 53)."""
    periods: list[ReportingPeriod] = []
    start = date(2018, 12, 31)
    for year in range(2019, 2027):
        end = start + timedelta(weeks=53 if year in (2020, 2026) else 52) - _DAY
        periods.append(ReportingPeriod("boekjaar", str(year), start, end))
        start = end + _DAY
    return tuple(periods)


CALENDAR = _calendar()


def _concept(key: str) -> Concept:
    return next(c for c in CATALOG if c.key == key)


def _observations(concept: Concept, number: int) -> list[Observation]:
    """Gekozen synthetische waarnemingen over de hele kalender, in de vorm die het begrip vraagt."""
    need = concept.periods
    source: ObservationSource = (
        "document" if concept.expected_source in ("D", "D/H") else "leverancier"
    )

    def make(
        value: Decimal | str, period: ReportingPeriod | None = None, on_date: date | None = None
    ) -> Observation:
        return Observation(
            concept.key,
            value,
            concept.unit,
            "EUR" if concept.unit in ("bedrag", "bedrag_per_aandeel") else None,
            source,
            chosen=True,
            period=period,
            on_date=on_date,
            document_confirmed=concept.expected_source == "E→D",
        )

    def value(index: int, period: ReportingPeriod | None = None) -> Decimal | str:
        if concept.unit == "tekst":
            return "synthetisch"
        if concept.unit == "weken" and period is not None:
            return Decimal(period.weeks)
        return Decimal(1_000_000 * number + index)

    result: list[Observation] = []
    periods = [p for p in CALENDAR if p.kind == "boekjaar"] if need.fiscal_years else []
    values = {p: value(i, p) for i, p in enumerate(periods)}
    result.extend(make(values[p], period=p) for p in periods)
    dates = {p.end for p in CALENDAR if p.kind == "boekjaar"} if need.year_ends else set()
    dates |= {PEILDATUM} if need.reference_date else set()
    for index, day in enumerate(sorted(dates)):
        result.append(make(value(index), on_date=day))
    if need.series_from or need.series_years:
        series = ReportingPeriod("reeks", "synthetisch", date(2010, 1, 1), PEILDATUM)
        result.append(make("synthetische reeks", period=series))
    return result


def complete_snapshot() -> CompletenessInput:
    observations = [o for n, c in enumerate(CATALOG, 1) for o in _observations(c, n)]
    return CompletenessInput(COMPANY, PEILDATUM, CALENDAR, tuple(observations), currency="EUR")


def incomplete_snapshot() -> CompletenessInput:
    """Zonder capex 2024 en met een conflicterende aandelenstand op de peildatum."""
    kept = [
        o
        for o in complete_snapshot().observations
        if not (o.concept == "capex_totaal" and o.period and o.period.label == "2024")
        and not (o.concept == "aandelen_uitstaand" and o.on_date == PEILDATUM)
    ]
    shares = Observation(
        "aandelen_uitstaand",
        Decimal(900_000_000),
        "aantal",
        None,
        "leverancier",
        chosen=False,
        on_date=PEILDATUM,
    )
    manual = replace(shares, value=Decimal(899_123_456), source="handmatig")
    return CompletenessInput(COMPANY, PEILDATUM, CALENDAR, (*kept, shares, manual), currency="EUR")


def _deviations(result: CompletenessResult) -> list[tuple[str, str, str | date | None]]:
    """(begrip, status, periodelabel of datum) per afwijking."""
    return [
        (c.concept, c.status, c.period.label if c.period is not None else c.on_date)
        for c in result.deviations
    ]


def test_volledigheid_volledig_snapshot_is_volledig_met_alleen_beschikbaar() -> None:
    result = check_completeness(complete_snapshot(), VERPLICHTING)

    assert result.outcome == "volledig"
    assert result.deviations == ()
    assert {c.obligation for c in result.combinations} == {"V", "O"}
    assert result.catalog_version == CATALOG_VERSION


def test_volledigheid_onvolledig_snapshot_mist_capex_en_conflicteert_aandelenstand() -> None:
    result = check_completeness(incomplete_snapshot(), VERPLICHTING)

    assert result.outcome == "onvolledig"
    assert _deviations(result) == [
        ("capex_totaal", "ontbrekend", "2024"),
        ("aandelen_uitstaand", "conflicterend", PEILDATUM),
    ]
    assert [c.value for c in result.deviations] == [None, None]  # geen nul, geen benadering
    summaries = {s.obligation: s for s in result.obligations}
    assert tuple(summaries) == ("V", "O")
    assert summaries["V"].required - summaries["V"].available == 2
    assert summaries["O"].required == summaries["O"].available


def test_volledigheid_andere_valuta_eenheid_of_kalenderperiode_is_ongeldig() -> None:
    snapshot = complete_snapshot()
    year_2024 = next(p for p in CALENDAR if p.label == "2024")
    calendar_year = ReportingPeriod("boekjaar", "2024", date(2024, 1, 1), date(2024, 12, 31))

    def changed(o: Observation) -> Observation:
        if o.period != year_2024:
            return o
        if o.concept == "netto_omzet":
            return replace(o, currency="USD")
        if o.concept == "operationele_kasstroom":
            return replace(o, unit="aantal")
        if o.concept == "mutatie_werkkapitaal":
            return replace(o, period=calendar_year)  # kalenderdatums zoals EODHD ze geeft
        return o

    result = check_completeness(
        replace(snapshot, observations=tuple(map(changed, snapshot.observations))), VERPLICHTING
    )

    assert result.outcome == "onvolledig"
    assert _deviations(result) == [
        ("netto_omzet", "ongeldig", "2024"),
        ("operationele_kasstroom", "ongeldig", "2024"),
        ("mutatie_werkkapitaal", "ongeldig", "2024"),
    ]
    for combination, rule in zip(result.deviations, ("valuta", "eenheid", "kalender"), strict=True):
        assert rule in combination.reasons[0]
    assert all(c.value is None for c in result.deviations)


@pytest.mark.parametrize(
    ("source", "confirmed", "available"),
    [("leverancier", False, False), ("leverancier", True, True)],
)
def test_volledigheid_leaseaflossingen_vragen_documentbevestiging(
    source: ObservationSource, confirmed: bool, available: bool
) -> None:
    """E→D blijft: het leveranciersaggregaat is afgewezen, dus alleen na documentbevestiging."""
    snapshot = complete_snapshot()
    lease = next(
        o
        for o in snapshot.observations
        if o.concept == "leaseaflossingen" and o.period and o.period.label == "2024"
    )
    changed = replace(lease, source=source, document_confirmed=confirmed)
    observations = tuple(changed if o is lease else o for o in snapshot.observations)

    result = check_completeness(replace(snapshot, observations=observations), VERPLICHTING)

    [combination] = [
        c
        for c in result.combinations
        if c.concept == "leaseaflossingen" and c.period and c.period.label == "2024"
    ]
    assert combination.status == ("beschikbaar" if available else "ongeldig")
    assert combination.value == (lease.value if available else None)


def test_volledigheid_periodeuitvouwing_vijf_afgesloten_boekjaren() -> None:
    revenue = expand(_concept("netto_omzet"), CALENDAR, PEILDATUM)
    years = [p for p in revenue if isinstance(p, ReportingPeriod) and p.kind == "boekjaar"]

    assert [(p.label, p.weeks) for p in years] == [
        ("2020", 53),
        ("2021", 52),
        ("2022", 52),
        ("2023", 52),
        ("2024", 52),
    ]
    assert years[0].end == date(2021, 1, 3)  # boekjaar 2020 eindigt in 2021
    assert len(revenue) == len(years)  # geen kwartalen

    shares = expand(_concept("aandelen_uitstaand"), CALENDAR, PEILDATUM)
    assert shares[0] == date(2021, 1, 3)  # jaarultimo uit de kalender, niet 31 december
    assert shares[-1] == PEILDATUM
    assert len(shares) == len(set(shares)) == 6  # 5 jaarultimo's en de peildatum
    stocks = expand(_concept("voorraden"), CALENDAR, PEILDATUM)
    # Vijf jaarultimo's, geen tussentijdse stand; sinds catalogus 18 ook de openingsdatum op de
    # peildatum, gewenst en niet vereist (spec 33).
    assert stocks == (*(p.end for p in years), PEILDATUM)
    vereist = VERPLICHTING["voorraden"]  # spec 41: alleen het laatste jaareinde
    assert (vereist.year_ends, vereist.reference_date) == (1, False)

    with pytest.raises(IncompleteCalendarError):
        expand(_concept("netto_omzet"), CALENDAR[:4], PEILDATUM)


@pytest.mark.parametrize("with_latest", [True, False])
def test_volledigheid_verplicht_alleen_het_laatste_boekjaar(with_latest: bool) -> None:
    """Spec 41: een verplichting voor het laatste boekjaar maakt een ouder jaar optioneel."""
    revenue = [
        o
        for o in _observations(_concept("netto_omzet"), 1)
        if o.period is not None and o.period.label == "2024" and with_latest
    ]
    snapshot = CompletenessInput(COMPANY, PEILDATUM, CALENDAR, tuple(revenue), currency="EUR")
    latest = PeriodRequirement("laatste boekjaar", fiscal_years=1)

    result = check_completeness(snapshot, {"netto_omzet": latest})

    latest_year, older_year = (_at(result, "netto_omzet", y) for y in ("2024", "2023"))
    assert (latest_year.status, latest_year.obligation) == (
        "beschikbaar" if with_latest else "ontbrekend",
        "V",
    )
    assert (older_year.status, older_year.obligation) == ("ontbrekend", "O")
    assert result.outcome == ("volledig" if with_latest else "onvolledig")


# --- Bronregels R1 tot en met R4 (F2.7-normalisatie) -------------------------------------


def _changed(
    snapshot: CompletenessInput, change: Callable[[Observation], Observation | None]
) -> CompletenessInput:
    """Het snapshot met elke waarneming door `change`; None laat haar weg."""
    kept = (change(o) for o in snapshot.observations)
    return replace(snapshot, observations=tuple(o for o in kept if o is not None))


def _at(result: CompletenessResult, key: str, where: str | date) -> CombinationResult:
    return next(
        c
        for c in result.combinations
        if c.concept == key
        and (
            c.on_date == where if isinstance(where, date) else c.period and c.period.label == where
        )
    )


def _period(label: str) -> ReportingPeriod:
    return next(p for p in CALENDAR if p.label == label)


@pytest.mark.parametrize("confirmed", [False, True])
def test_volledigheid_r1_leveranciersnul_telt_pas_na_bevestiging(confirmed: bool) -> None:
    year_end = _period("2024").end
    snapshot = _changed(
        complete_snapshot(),
        lambda o: (
            replace(o, value=Decimal(0), document_confirmed=confirmed)
            if o.concept == "eigen_vermogen" and o.on_date == year_end
            else o
        ),
    )

    combination = _at(check_completeness(snapshot, VERPLICHTING), "eigen_vermogen", year_end)

    if confirmed:
        assert (combination.status, combination.value) == ("beschikbaar", Decimal(0))
    else:  # sinds versie 5 is eigen_vermogen E→D: ook onbevestigd
        assert (combination.status, combination.value) == ("ongeldig", None)
        assert any("leveranciersnul" in reason for reason in combination.reasons)


def test_volledigheid_r2_teken_negatieve_capex_ongeldig_netto_uitgifte_bruikbaar() -> None:
    def negative(o: Observation) -> Observation:
        if o.period == _period("2020") and o.concept in ("capex_totaal", "inkoop_eigen_aandelen"):
            return replace(o, value=Decimal(-5))
        return o

    result = check_completeness(_changed(complete_snapshot(), negative), VERPLICHTING)

    assert _deviations(result) == [("capex_totaal", "ongeldig", "2020")]
    assert "teken" in result.deviations[0].reasons[0]
    assert _at(result, "inkoop_eigen_aandelen", "2020").value == Decimal(-5)


# --- Koppeling aan verslagperioden --------------------------------------------------------

_YEAR_2025 = ReportingPeriod("boekjaar", "2025", date(2024, 12, 30), date(2025, 12, 28))
_Q4_2025 = ReportingPeriod("kwartaal", "2025-Q4", date(2025, 9, 29), date(2025, 12, 28))
_KEY = date(2025, 12, 31)
_LINKS = (PeriodLink("boekjaar", _KEY, _YEAR_2025), PeriodLink("kwartaal", _KEY, _Q4_2025))


def _financial(
    concept: str, kind: FinancialPeriodKind, value: int = 100, currency: str = "EUR"
) -> FinancialObservation:
    unit: Literal["bedrag", "aantal"] = "aantal" if concept == "aandelen_uitstaand" else "bedrag"
    return FinancialObservation(
        concept, kind, _KEY, Decimal(value), unit, currency, f"synthetisch.{concept}"
    )


def test_volledigheid_koppeling_jaar_en_q4_met_dezelfde_sleutel() -> None:
    late = replace(_financial("aandelen_uitstaand", "boekjaar"), provider_key=date(2026, 12, 31))

    year, quarter = couple_financials(
        [_financial("netto_omzet", "boekjaar"), _financial("netto_omzet", "kwartaal"), late],
        _LINKS,
    )

    assert (year.period, year.quarterly) == (_YEAR_2025, False)
    assert (quarter.period, quarter.quarterly) == (_Q4_2025, True)
    assert {(o.source, o.chosen, o.document_confirmed) for o in (year, quarter)} == {
        ("leverancier", False, False)
    }


@pytest.mark.parametrize(
    ("end", "quarter", "source", "expected"),
    [
        (date(2025, 9, 30), date(2025, 9, 30), "EODHD", 200),
        (date(2025, 9, 27), date(2025, 9, 30), "ESEF", 200),
        (date(2025, 9, 27), date(2025, 9, 30), "EODHD", None),
        (date(2026, 1, 26), _KEY, "EODHD", None),
        (_KEY, _KEY, "EODHD", 100),
        (_YEAR_2025.end, _KEY, "ESEF", 100),
    ],
)
def test_kwartaalaandelen_tellen_alleen_als_jaarstand_op_het_boekjaareinde(
    end: date, quarter: date, source: str, expected: int | None
) -> None:
    year = FiscalPeriod("boekjaar", "2025", end - timedelta(days=364), end, f"{source}: {end}")
    annual = replace(_financial("aandelen_uitstaand", "boekjaar"), currency=None)
    quarterly = replace(
        _financial("aandelen_uitstaand", "kwartaal", 200),
        provider_key=quarter,
        currency=None,
        source_path="outstandingShares.quarterly.0.shares",
    )
    revenue = replace(_financial("netto_omzet", "kwartaal"), provider_key=quarter)
    rows: tuple[FinancialObservation, ...] = (quarterly, revenue)
    if end.month != 1:
        rows += (annual,)
    if end == _YEAR_2025.end:
        rows += (replace(_financial("netto_omzet", "boekjaar"), provider_key=end),)
    confirmed = confirm((year,), (SourceValue("eodhd", "fundamentals", row) for row in rows))
    values = snapshot_values(confirmed.confirmations, {})

    if expected is None:
        assert confirmed.confirmations == () and values == ()
    else:
        (value,) = values
        assert (value.concept, value.on_date, value.value) == (
            "aandelen_uitstaand",
            end,
            Decimal(expected),
        )
        (origin,) = value.sources
        assert origin.source_path == (quarterly if expected == 200 else annual).source_path


@pytest.mark.parametrize(
    "links",
    [(*_LINKS, PeriodLink("boekjaar", _KEY, replace(_YEAR_2025, label="2026")))],
    ids=["herhaald paar"],
)
def test_volledigheid_koppeling_ongeldige_links(links: tuple[PeriodLink, ...]) -> None:
    with pytest.raises(ValueError, match="periodekoppeling"):
        couple_financials([], links)


# --- Keten: normaliseren, koppelen en controleren ------------------------------------------
