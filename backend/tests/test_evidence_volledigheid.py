"""Volledigheidscontrole (F2.7) met twee synthetische Ahold-snapshots; geen echte data.

Het volledige snapshot heeft voor elk begrip een gekozen waarneming over de hele
kalender; de controle kiest zelf welke perioden nodig zijn. Het onvolledige snapshot
mist de capex van boekjaar 2022 en heeft een conflicterende aandelenstand op de
peildatum (leverancier tegenover handmatig, zonder keuze).
"""

import socket
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from uuid import UUID

import pytest

from aimm.evidence.catalog import CATALOG, CATALOG_VERSION
from aimm.evidence.completeness import check_completeness, expand
from aimm.evidence.contracts import (
    CompletenessInput,
    CompletenessResult,
    Concept,
    IncompleteCalendarError,
    Observation,
    ObservationSource,
    ReportingPeriod,
)

COMPANY = UUID("00000000-0000-4000-8000-0000000000a1")
PEILDATUM = date(2025, 11, 5)
_DAY = timedelta(days=1)


def _calendar() -> tuple[ReportingPeriod, ...]:
    """Boekjaren 2019 t/m 2026 van 52/53 weken (2020 en 2026: 53), kwartalen 13/13/13/rest."""
    periods: list[ReportingPeriod] = []
    start = date(2018, 12, 31)
    for year in range(2019, 2027):
        end = start + timedelta(weeks=53 if year in (2020, 2026) else 52) - _DAY
        periods.append(ReportingPeriod("boekjaar", str(year), start, end))
        quarter_start = start
        for quarter in range(1, 5):
            quarter_end = end if quarter == 4 else quarter_start + timedelta(weeks=13) - _DAY
            periods.append(
                ReportingPeriod("kwartaal", f"{year}-Q{quarter}", quarter_start, quarter_end)
            )
            quarter_start = quarter_end + _DAY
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
            concept.currency,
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
    kinds = {"boekjaar"} if need.fiscal_years else set()
    kinds |= {"kwartaal"} if need.quarters else set()
    for index, period in enumerate(p for p in CALENDAR if p.kind in kinds):
        result.append(make(value(index, period), period=period))
    dates = {p.end for p in CALENDAR if p.kind == "boekjaar"} if need.year_ends else set()
    dates |= {p.end for p in CALENDAR if p.kind == "kwartaal"} if need.quarter_ends else set()
    dates |= {PEILDATUM} if need.reference_date else set()
    for index, day in enumerate(sorted(dates)):
        result.append(make(value(index), on_date=day))
    if need.series_from or need.series_years:
        series = ReportingPeriod("reeks", "synthetisch", date(2010, 1, 1), PEILDATUM)
        result.append(make("synthetische reeks", period=series))
    return result


def complete_snapshot() -> CompletenessInput:
    observations = [o for n, c in enumerate(CATALOG, 1) for o in _observations(c, n)]
    return CompletenessInput(COMPANY, PEILDATUM, CALENDAR, tuple(observations))


def incomplete_snapshot() -> CompletenessInput:
    """Zonder capex 2022 en met een conflicterende aandelenstand op de peildatum."""
    kept = [
        o
        for o in complete_snapshot().observations
        if not (o.concept == "capex_totaal" and o.period and o.period.label == "2022")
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
    return CompletenessInput(COMPANY, PEILDATUM, CALENDAR, (*kept, shares, manual))


def _without(snapshot: CompletenessInput, key: str) -> CompletenessInput:
    kept = tuple(o for o in snapshot.observations if o.concept != key)
    return replace(snapshot, observations=kept)


def _only(result: CompletenessResult, key: str) -> list[str]:
    return [c.describe() for c in result.combinations if c.concept == key]


def test_volledigheid_volledig_snapshot_is_volledig_met_alleen_beschikbaar() -> None:
    result = check_completeness(complete_snapshot())

    assert result.outcome == "volledig"
    assert result.deviations == ()
    assert {c.obligation for c in result.combinations} == {"V", "V*", "O"}
    assert result.catalog_version == CATALOG_VERSION
    assert result.blocked_calculations == ()


def test_volledigheid_onvolledig_snapshot_mist_capex_en_conflicteert_aandelenstand() -> None:
    result = check_completeness(incomplete_snapshot())

    assert result.outcome == "onvolledig"
    assert [c.describe() for c in result.deviations] == [
        "capex_totaal (V) boekjaar 2022: ontbrekend — geen waarneming",
        "aandelen_uitstaand (V) op 2025-11-05: conflicterend — "
        "verschillende waarden zonder keuze (handmatig, leverancier)",
    ]
    assert [c.value for c in result.deviations] == [None, None]  # geen nul, geen benadering


def test_volledigheid_kiezen_lost_het_conflict_op() -> None:
    snapshot = incomplete_snapshot()
    chosen = tuple(
        replace(o, chosen=True, document_confirmed=True) if o.source == "handmatig" else o
        for o in snapshot.observations
    )

    result = check_completeness(replace(snapshot, observations=chosen))

    shares = next(
        c
        for c in result.combinations
        if c.on_date == PEILDATUM and c.concept == "aandelen_uitstaand"
    )
    assert (shares.status, shares.value) == ("beschikbaar", Decimal(899_123_456))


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
        replace(snapshot, observations=tuple(map(changed, snapshot.observations)))
    )

    assert result.outcome == "onvolledig"
    assert [c.describe() for c in result.deviations] == [
        "netto_omzet (V) boekjaar 2024: ongeldig — valuta USD, verwacht EUR",
        "operationele_kasstroom (V) boekjaar 2024: ongeldig — eenheid aantal, verwacht bedrag",
        "mutatie_werkkapitaal (V) boekjaar 2024: ongeldig — "
        "periode 2024-01-01 t/m 2024-12-31, kalender 2024-01-01 t/m 2024-12-29",
    ]
    assert all(c.value is None for c in result.deviations)


@pytest.mark.parametrize("source", ["leverancier", "handmatig"])
def test_volledigheid_e_naar_d_telt_pas_na_documentbevestiging(source: ObservationSource) -> None:
    snapshot = complete_snapshot()
    unconfirmed = tuple(
        replace(o, document_confirmed=False, source=source)
        if o.concept == "capex_totaal" and o.period and o.period.label == "2024"
        else o
        for o in snapshot.observations
    )

    result = check_completeness(replace(snapshot, observations=unconfirmed))

    assert [c.describe() for c in result.deviations] == [
        "capex_totaal (V) boekjaar 2024: ongeldig — waarde niet bevestigd tegen het document",
    ]


@pytest.mark.parametrize(
    ("source", "confirmed", "available"),
    [
        ("leverancier", False, False),
        ("handmatig", False, False),
        ("leverancier", True, True),
        ("document", False, True),
    ],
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

    result = check_completeness(replace(snapshot, observations=observations))

    [combination] = [
        c
        for c in result.combinations
        if c.concept == "leaseaflossingen" and c.period and c.period.label == "2024"
    ]
    assert combination.status == ("beschikbaar" if available else "ongeldig")
    assert combination.value == (lease.value if available else None)


def test_volledigheid_ontbrekend_v_ster_blokkeert_alleen_de_berekening() -> None:
    result = check_completeness(_without(complete_snapshot(), "capex_onderhoud_groei"))

    assert result.outcome == "volledig"
    assert result.blocked_calculations == ("A.5 onderhouds- en groeicapex",)
    assert {c.status for c in result.deviations} == {"ontbrekend"}
    assert {c.concept for c in result.deviations} == {"capex_onderhoud_groei"}
    summary = next(s for s in result.obligations if s.obligation == "V*")
    assert summary.required - summary.available == 13


def test_volledigheid_leasebetalingen_zijn_v_en_leasehoofdsom_v_ster() -> None:
    """Leasebesluit 7 november, los van de catalogus getoetst."""
    without_payments = check_completeness(_without(complete_snapshot(), "leasebetalingen"))
    without_principal = check_completeness(_without(complete_snapshot(), "leaseaflossingen"))

    assert without_payments.outcome == "onvolledig"
    assert {(c.concept, c.obligation) for c in without_payments.deviations} == {
        ("leasebetalingen", "V")
    }
    assert without_principal.outcome == "volledig"
    assert without_principal.blocked_calculations == (
        "Berekeningen met afzonderlijke leasehoofdsom",
    )


def test_volledigheid_ontbrekend_o_verandert_de_samenvatting_niet() -> None:
    result = check_completeness(_without(complete_snapshot(), "brutomarge"))

    assert result.outcome == "volledig"
    assert result.blocked_calculations == ()
    assert len(_only(result, "brutomarge")) == 13
    assert {c.concept for c in result.deviations} == {"brutomarge"}
    summary = next(s for s in result.obligations if s.obligation == "O")
    assert summary.required - summary.available == 13


def test_volledigheid_periodeuitvouwing_vijf_boekjaren_met_53_weken_en_acht_kwartalen() -> None:
    revenue = expand(_concept("netto_omzet"), CALENDAR, PEILDATUM)
    years = [p for p in revenue if isinstance(p, ReportingPeriod) and p.kind == "boekjaar"]
    quarters = [p for p in revenue if isinstance(p, ReportingPeriod) and p.kind == "kwartaal"]

    assert [(p.label, p.weeks) for p in years] == [
        ("2020", 53),
        ("2021", 52),
        ("2022", 52),
        ("2023", 52),
        ("2024", 52),
    ]
    assert years[0].end == date(2021, 1, 3)  # boekjaar 2020 eindigt in 2021
    assert [p.label for p in quarters] == [
        "2023-Q4",
        "2024-Q1",
        "2024-Q2",
        "2024-Q3",
        "2024-Q4",
        "2025-Q1",
        "2025-Q2",
        "2025-Q3",
    ]
    assert quarters[0].weeks == 13

    shares = expand(_concept("aandelen_uitstaand"), CALENDAR, PEILDATUM)
    assert shares[0] == date(2021, 1, 3)  # jaarultimo uit de kalender, niet 31 december
    assert shares[-1] == PEILDATUM
    assert len(shares) == len(set(shares)) == 12  # jaar- en Q4-ultimo vallen samen

    with pytest.raises(IncompleteCalendarError):
        expand(_concept("netto_omzet"), CALENDAR[:20], PEILDATUM)


def test_volledigheid_zelfde_invoer_zelfde_resultaat_zonder_netwerk(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def no_network(*args: object, **kwargs: object) -> None:
        raise AssertionError("netwerkaanroep vanuit de volledigheidscontrole")

    monkeypatch.setattr(socket.socket, "connect", no_network)
    monkeypatch.setattr(socket, "create_connection", no_network)
    snapshot = incomplete_snapshot()

    assert check_completeness(snapshot) == check_completeness(snapshot)


def test_volledigheid_meerdere_gekozen_waarnemingen_zijn_geen_eenduidige_selectie() -> None:
    snapshot = complete_snapshot()
    revenue = next(
        o
        for o in snapshot.observations
        if o.concept == "netto_omzet" and o.period and o.period.label == "2024"
    )
    duplicate = replace(revenue, source="handmatig")

    result = check_completeness(replace(snapshot, observations=(*snapshot.observations, duplicate)))

    assert [(c.concept, c.status, c.value) for c in result.deviations] == [
        ("netto_omzet", "conflicterend", None)
    ]


def test_volledigheid_samenvatting_per_verplichting() -> None:
    result = check_completeness(incomplete_snapshot())
    summaries = {s.obligation: s for s in result.obligations}

    assert tuple(summaries) == ("V", "V*", "O")
    assert summaries["V"].required - summaries["V"].available == 2
    assert summaries["V*"].required == summaries["V*"].available
    assert summaries["O"].required == summaries["O"].available


@pytest.mark.parametrize("defect", ["dubbel", "label", "omgekeerd", "overlap"])
def test_volledigheid_ongeldige_kalender_levert_geen_volledig_snapshot(defect: str) -> None:
    snapshot = complete_snapshot()
    year = next(p for p in CALENDAR if p.kind == "boekjaar" and p.label == "2024")
    if defect == "dubbel":
        calendar = (*CALENDAR, year)
    else:
        changed = {
            "label": replace(year, label="2023"),
            "omgekeerd": replace(year, start=year.end + _DAY),
            "overlap": replace(year, start=year.start - _DAY),
        }[defect]
        calendar = tuple(changed if p == year else p for p in CALENDAR)

    with pytest.raises(ValueError, match="boekjaarkalender: ongeldige of dubbele"):
        check_completeness(replace(snapshot, calendar=calendar))


def test_volledigheid_verkeerde_periodesoort_is_ongeldig() -> None:
    snapshot = complete_snapshot()
    observations = tuple(
        replace(o, period=replace(o.period, kind="kwartaal"))
        if o.concept == "netto_omzet" and o.period and o.period.label == "2024"
        else o
        for o in snapshot.observations
    )

    result = check_completeness(replace(snapshot, observations=observations))

    assert [c.describe() for c in result.deviations] == [
        "netto_omzet (V) boekjaar 2024: ongeldig — periodesoort kwartaal, verwacht boekjaar"
    ]
    assert result.deviations[0].value is None


@pytest.mark.parametrize(
    "value",
    [
        Decimal("NaN"),
        Decimal("sNaN"),
        Decimal("Infinity"),
        Decimal("-Infinity"),
        "onbekend",
        "",
        "  ",
        "123",
    ],
)
def test_volledigheid_onbruikbare_numerieke_waarde_is_ongeldig(value: Decimal | str) -> None:
    snapshot = complete_snapshot()
    observations = tuple(
        replace(o, value=value)
        if o.concept == "netto_omzet" and o.period and o.period.label == "2024"
        else o
        for o in snapshot.observations
    )

    result = check_completeness(replace(snapshot, observations=observations))

    assert result.outcome == "onvolledig"
    assert [(c.concept, c.status, c.value) for c in result.deviations] == [
        ("netto_omzet", "ongeldig", None)
    ]
    assert result.deviations[0].reasons == ("waarde moet een eindig decimaal getal zijn",)


def test_volledigheid_tekst_en_reeksverwijzingen_blijven_bruikbaar() -> None:
    snapshot = complete_snapshot()
    observations = tuple(
        replace(o, value="marge rond 4%") if o.concept == "guidance" else o
        for o in snapshot.observations
    )

    result = check_completeness(replace(snapshot, observations=observations))

    assert result.outcome == "volledig"
    assert result.deviations == ()
    assert any(c.concept == "guidance" and c.value == "marge rond 4%" for c in result.combinations)


def test_volledigheid_reeks_met_verkeerde_periodesoort_is_ongeldig() -> None:
    snapshot = complete_snapshot()
    observations = tuple(
        replace(o, period=replace(o.period, kind="boekjaar"))
        if o.concept == "slotkoers" and o.period is not None
        else o
        for o in snapshot.observations
    )

    result = check_completeness(replace(snapshot, observations=observations))

    assert result.outcome == "onvolledig"
    assert [c.describe() for c in result.deviations] == [
        "slotkoers (V) reeks 2020-11-05 t/m 2025-11-05: ongeldig — "
        "periodesoort boekjaar, verwacht reeks"
    ]
    assert result.deviations[0].value is None
