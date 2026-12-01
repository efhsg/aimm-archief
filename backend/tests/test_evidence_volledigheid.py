"""Volledigheidscontrole (F2.7) met twee synthetische Ahold-snapshots; geen echte data.

Het volledige snapshot heeft voor elk begrip een gekozen waarneming over de hele
kalender; de controle kiest zelf welke perioden nodig zijn. Het onvolledige snapshot
mist de capex van boekjaar 2022 en heeft een conflicterende aandelenstand op de
peildatum (leverancier tegenover handmatig, zonder keuze).
"""

import json
import socket
from collections.abc import Callable
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal
from uuid import UUID

import pytest
from test_evidence_normalization import fundamentals_payload

from aimm.evidence.catalog import CATALOG, CATALOG_VERSION
from aimm.evidence.completeness import check_completeness, couple_financials, expand
from aimm.evidence.contracts import (
    CombinationResult,
    CompletenessInput,
    CompletenessResult,
    Concept,
    FinancialObservation,
    FinancialPeriodKind,
    IncompleteCalendarError,
    Observation,
    ObservationSource,
    PeriodLink,
    ReportingPeriod,
)
from aimm.evidence.normalization import normalize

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
    kinds |= {"kwartaal"} if need.quarter_years else set()
    periods = [p for p in CALENDAR if p.kind in kinds]
    values = {p: value(i, p) for i, p in enumerate(periods)}
    if concept.unit == "bedrag" and kinds == {"boekjaar", "kwartaal"}:
        # Kwartalen tellen op tot het jaar, anders zijn ze conflicterend (R3).
        for year in (p for p in periods if p.kind == "boekjaar"):
            values[year] = sum(
                (
                    Decimal(v)
                    for q, v in values.items()
                    if q.kind == "kwartaal" and year.start <= q.start and q.end <= year.end
                ),
                Decimal(0),
            )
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


def _only(result: CompletenessResult, key: str) -> list[CombinationResult]:
    return [c for c in result.combinations if c.concept == key]


def _deviations(result: CompletenessResult) -> list[tuple[str, str, str | date | None]]:
    """(begrip, status, periodelabel of datum) per afwijking."""
    return [
        (c.concept, c.status, c.period.label if c.period is not None else c.on_date)
        for c in result.deviations
    ]


def test_volledigheid_volledig_snapshot_is_volledig_met_alleen_beschikbaar() -> None:
    result = check_completeness(complete_snapshot())

    assert result.outcome == "volledig"
    assert result.deviations == ()
    assert {c.obligation for c in result.combinations} == {"V", "O"}
    assert result.catalog_version == CATALOG_VERSION


def test_volledigheid_onvolledig_snapshot_mist_capex_en_conflicteert_aandelenstand() -> None:
    result = check_completeness(incomplete_snapshot())

    assert result.outcome == "onvolledig"
    assert _deviations(result) == [
        ("capex_totaal", "ontbrekend", "2022"),
        ("aandelen_uitstaand", "conflicterend", PEILDATUM),
    ]
    assert [c.value for c in result.deviations] == [None, None]  # geen nul, geen benadering
    summaries = {s.obligation: s for s in result.obligations}
    assert tuple(summaries) == ("V", "O")
    assert summaries["V"].required - summaries["V"].available == 2
    assert summaries["O"].required == summaries["O"].available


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


def test_volledigheid_catalogus_verplicht_per_periode() -> None:
    result = check_completeness(complete_snapshot())

    assert result.catalog_version == 16
    assert {c.concept for c in result.combinations if c.obligation == "V"} == {
        "netto_omzet",
        "brutomarge",
        "bedrijfsresultaat_ifrs",
        "underlying_bedrijfsresultaat",
        "afschrijvingen_amortisatie",
        "aandelengebaseerde_beloning",
        "rentelasten_totaal",
        "rentebaten",
        "resultaat_voor_belasting",
        "belastinglast",
        "nettowinst_gewone_aandeelhouders",
        "operationele_kasstroom",
        "betaalde_rente_buiten_cfo",
        "capex_totaal",
        "leasebetalingen",
        "mutatie_werkkapitaal",
        "betaald_dividend",
        "inkoop_eigen_aandelen",
        "gewogen_gemiddeld_aantal_aandelen",
        "gewogen_gemiddeld_aantal_aandelen_verwaterd",
        "liquide_middelen",
        "bruto_schuld_zonder_leases",
        "leaseverplichtingen",
        "voorraden",
        "handelsvorderingen",
        "schulden_aan_leveranciers",
        "minderheidsbelangen",
        "pensioenverplichtingen",
        "slotkoers",
        "aandelen_uitstaand",
    }
    assert {c.key for c in CATALOG}.isdisjoint(
        {
            "capex_onderhoud_groei",
            "identiteit",
            "leverancierscode",
            "rapportagevaluta_standaard",
            "boekjaarkalender",
        }
    )
    assert {
        c.obligation
        for c in _only(result, "netto_omzet")
        if c.period and c.period.kind == "kwartaal"
    } == {"O"}
    for key in ("minderheidsbelangen", "pensioenverplichtingen"):
        assert [c.obligation for c in _only(result, key)] == ["O", "O", "O", "O", "V"]
    for key in ("slotkoers", "aandelen_uitstaand"):
        assert [c.on_date for c in _only(result, key) if c.obligation == "V"] == [PEILDATUM]


def test_volledigheid_leasebetalingen_per_jaar_zijn_verplicht() -> None:
    """Leasebesluit 7 november, los van de catalogus getoetst."""
    without_payments = check_completeness(_without(complete_snapshot(), "leasebetalingen"))
    without_principal = check_completeness(_without(complete_snapshot(), "leaseaflossingen"))

    assert without_payments.outcome == "onvolledig"
    assert {(c.concept, c.obligation) for c in without_payments.deviations} == {
        ("leasebetalingen", "V"),
        ("leasebetalingen", "O"),
    }
    assert without_principal.outcome == "volledig"
    assert {c.obligation for c in without_principal.deviations} == {"O"}


def test_volledigheid_ontbrekend_o_verandert_de_samenvatting_niet() -> None:
    result = check_completeness(_without(complete_snapshot(), "leaserente"))

    assert result.outcome == "volledig"
    assert len(_only(result, "leaserente")) == 13
    assert {c.concept for c in result.deviations} == {"leaserente"}
    summary = next(s for s in result.obligations if s.obligation == "O")
    assert summary.required - summary.available == 13


def test_volledigheid_periodeuitvouwing_vijf_boekjaren_en_kwartalen_van_twee_boekjaren() -> None:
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
    # Alleen de kwartalen van de laatste 2 afgesloten boekjaren; 2025 loopt nog.
    assert [p.label for p in quarters] == [
        "2023-Q1",
        "2023-Q2",
        "2023-Q3",
        "2023-Q4",
        "2024-Q1",
        "2024-Q2",
        "2024-Q3",
        "2024-Q4",
    ]
    assert quarters[0].weeks == 13

    shares = expand(_concept("aandelen_uitstaand"), CALENDAR, PEILDATUM)
    assert shares[0] == date(2021, 1, 3)  # jaarultimo uit de kalender, niet 31 december
    assert shares[-1] == PEILDATUM
    assert len(shares) == len(set(shares)) == 6  # 5 jaarultimo's en de peildatum
    stocks = expand(_concept("voorraden"), CALENDAR, PEILDATUM)
    assert stocks == tuple(p.end for p in years)  # geen tussentijdse stand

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

    with pytest.raises(ValueError, match="boekjaarkalender"):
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

    assert _deviations(result) == [("netto_omzet", "ongeldig", "2024")]
    assert "periodesoort" in result.deviations[0].reasons[0]
    assert result.deviations[0].value is None


@pytest.mark.parametrize(
    "value",
    [
        Decimal("NaN"),
        Decimal("sNaN"),
        Decimal("Infinity"),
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
    assert result.deviations[0].reasons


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

    assert result.outcome == "volledig"
    assert [(c.concept, c.status) for c in result.deviations] == [("slotkoers", "ongeldig")]
    assert "periodesoort" in result.deviations[0].reasons[0]
    assert result.deviations[0].value is None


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

    combination = _at(check_completeness(snapshot), "eigen_vermogen", year_end)

    if confirmed:
        assert (combination.status, combination.value) == ("beschikbaar", Decimal(0))
    else:  # sinds versie 5 is eigen_vermogen E→D: ook onbevestigd
        assert (combination.status, combination.value) == ("ongeldig", None)
        assert any("leveranciersnul" in reason for reason in combination.reasons)


def test_volledigheid_r2_teken_negatieve_capex_ongeldig_netto_uitgifte_bruikbaar() -> None:
    # Boekjaar 2020: geen vereiste kwartalen, dus geen kwartaalaansluiting (R3).
    def negative(o: Observation) -> Observation:
        if o.period == _period("2020") and o.concept in ("capex_totaal", "inkoop_eigen_aandelen"):
            return replace(o, value=Decimal(-5))
        return o

    result = check_completeness(_changed(complete_snapshot(), negative))

    assert _deviations(result) == [("capex_totaal", "ongeldig", "2020")]
    assert "teken" in result.deviations[0].reasons[0]
    assert _at(result, "inkoop_eigen_aandelen", "2020").value == Decimal(-5)


def test_volledigheid_r3_kwartalen_die_niet_optellen_zijn_conflicterend() -> None:
    def off_by_one(o: Observation) -> Observation:
        if o.concept == "netto_omzet" and o.period == _period("2024-Q2"):
            return replace(o, value=Decimal(o.value) + 1)
        return o

    result = check_completeness(_changed(complete_snapshot(), off_by_one))

    assert [(c.period.label, c.status) for c in result.deviations if c.period] == [
        ("2024-Q1", "conflicterend"),
        ("2024-Q2", "conflicterend"),
        ("2024-Q3", "conflicterend"),
        ("2024-Q4", "conflicterend"),
    ]
    assert all(c.value is None and c.reasons for c in result.deviations)
    assert _at(result, "netto_omzet", "2024").status == "beschikbaar"


@pytest.mark.parametrize("fourth", ["ontbreekt", "leveranciersnul", "niet gekozen"])
def test_volledigheid_r3_toetst_niet_zonder_vier_bruikbare_gekozen_kwartalen(fourth: str) -> None:
    labels = ("2024", "2024-Q1", "2024-Q2", "2024-Q3", "2024-Q4")

    def base(o: Observation) -> Observation | None:
        if o.concept != "netto_omzet" or o.period is None or o.period.label not in labels:
            return o
        if o.period.label == "2024":
            return replace(o, value=Decimal(100))
        if o.period.label != "2024-Q4":
            return replace(o, value=Decimal(20), quarterly=True, document_confirmed=True)
        if fourth == "ontbreekt":
            return None
        if fourth == "leveranciersnul":
            return replace(o, value=Decimal(0), quarterly=True, document_confirmed=False)
        return replace(o, value=Decimal(40), quarterly=True, document_confirmed=True, chosen=False)

    result = check_completeness(_changed(complete_snapshot(), base))

    q4 = _at(result, "netto_omzet", "2024-Q4")
    expected = {
        "ontbreekt": "ontbrekend",
        "leveranciersnul": "ongeldig",
        "niet gekozen": "ontbrekend",
    }[fourth]
    assert q4.status == expected
    assert [_at(result, "netto_omzet", label).status for label in labels[:4]] == ["beschikbaar"] * 4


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
    "links",
    [
        (*_LINKS, PeriodLink("boekjaar", _KEY, replace(_YEAR_2025, label="2026"))),
        (*_LINKS, PeriodLink("boekjaar", date(2025, 12, 30), _YEAR_2025)),
        (PeriodLink("kwartaal", _KEY, _YEAR_2025),),
    ],
    ids=["herhaald paar", "tweede link naar dezelfde periode", "soortfout"],
)
def test_volledigheid_koppeling_ongeldige_links(links: tuple[PeriodLink, ...]) -> None:
    with pytest.raises(ValueError, match="periodekoppeling"):
        couple_financials([], links)


@pytest.mark.parametrize("reverse", [False, True])
def test_volledigheid_koppeling_gelijke_jaar_en_kwartaalstand_telt_een_keer(
    reverse: bool,
) -> None:
    same = [_financial("voorraden", "boekjaar"), _financial("voorraden", "kwartaal")]
    other = [_financial("voorraden", "boekjaar"), _financial("voorraden", "kwartaal", 100, "USD")]
    if reverse:
        same.reverse()
        other.reverse()

    (single,) = couple_financials(same, _LINKS)
    both = couple_financials(other, _LINKS)

    assert (single.on_date, single.period, single.quarterly) == (_YEAR_2025.end, None, False)
    assert sorted((o.currency, o.quarterly) for o in both) == [("EUR", False), ("USD", True)]


def test_volledigheid_koppeling_q4_stand_zonder_jaarrij_houdt_kwartaalvlag() -> None:
    (stock,) = couple_financials([_financial("voorraden", "kwartaal")], _LINKS)

    assert (stock.on_date, stock.quarterly) == (_YEAR_2025.end, True)


# --- Keten: normaliseren, koppelen en controleren ------------------------------------------


def test_volledigheid_keten_normalisatie_koppeling_en_controle(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def no_network(*args: object, **kwargs: object) -> None:
        raise AssertionError("netwerk- of databaseaanroep in de keten")

    monkeypatch.setattr(socket.socket, "connect", no_network)
    monkeypatch.setattr(socket, "create_connection", no_network)
    years = [p for p in CALENDAR if p.kind == "boekjaar" and "2020" <= p.label <= "2024"]
    quarters = [p for p in CALENDAR if p.kind == "kwartaal" and "2023-Q1" <= p.label <= "2024-Q4"]

    def key(period: ReportingPeriod) -> date:
        """Kalenderlabel van de leverancier: het kalenderkwartaal- of jaareinde."""
        month = 12 if period.kind == "boekjaar" else 3 * int(period.label[-1])
        year = int(period.label[:4])
        return date(year, 12, 31) if month == 12 else date(year, month + 1, 1) - _DAY

    links = [PeriodLink("boekjaar", key(p), p) for p in years]
    links += [PeriodLink("kwartaal", key(p), p) for p in quarters]
    payload = fundamentals_payload(
        [key(p).isoformat() for p in years], [key(p).isoformat() for p in quarters]
    )
    financials = normalize("fundamentals", json.dumps(payload), "EUR").financials
    observations = tuple(replace(o, chosen=True) for o in couple_financials(financials, links))

    result = check_completeness(CompletenessInput(COMPANY, PEILDATUM, CALENDAR, observations))

    def statuses(concept: str, quarterly: bool) -> set[tuple[str, bool]]:
        """(status, reden noemt de ontbrekende bevestiging) per combinatie."""
        return {
            (c.status, any("bevestigd" in reason for reason in c.reasons))
            for c in result.combinations
            if c.concept == concept
            and c.period is not None
            and (c.period.kind == "kwartaal") == quarterly
        }

    unconfirmed = ("ongeldig", True)
    # Sinds versie 5 (besluit 8) telt geen leveranciersbedrag zonder documentbevestiging,
    # ook niet uit een jaarrij van een vroeger E-begrip.
    for concept in ("netto_omzet", "operationele_kasstroom", "belastinglast"):  # was E
        assert statuses(concept, quarterly=False) == {unconfirmed}
        assert statuses(concept, quarterly=True) == {unconfirmed}
    voorraden = {c.on_date: c.status for c in result.combinations if c.concept == "voorraden"}
    assert set(voorraden.values()) == {"ongeldig"}
    for concept in ("capex_totaal", "liquide_middelen", "inkoop_eigen_aandelen"):  # E→D
        assert {
            (c.status, any("bevestigd" in reason for reason in c.reasons))
            for c in result.combinations
            if c.concept == concept
        } == {unconfirmed}
    for concept in ("resultaat_voor_belasting", "bruto_schuld_zonder_leases", "leasebetalingen"):
        assert {c.status for c in result.combinations if c.concept == concept} == {"ontbrekend"}
    assert result.outcome == "onvolledig"
