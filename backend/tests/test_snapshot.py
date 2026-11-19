"""Keuze en snapshot (F2.9) in de rekenkern: pure functies, synthetische waarden.

Risico's: een bronwaarde die na een herimport afwijkt van de keuze maar niet als conflict
verschijnt, een gekozen leverancierswaarde die zonder gelijke documentwaarde toch telt, een
conflict of één bron zonder keuze die in het snapshot belandt, een vervallen keuze die
(of waarvan de voorganger) toch telt, ook na een gecorrigeerde kalenderperiode, en een te
korte kalender die het snapshot blokkeert in plaats van het onvolledig te maken.
"""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from test_evidence_volledigheid import CALENDAR, COMPANY, PEILDATUM, _observations

from aimm.evidence.catalog import CATALOG
from aimm.evidence.completeness import (
    check_completeness,
    current_choices,
    overview,
    snapshot_observations,
    snapshot_values,
    with_choices,
)
from aimm.evidence.contracts import (
    Choice,
    CompletenessInput,
    CompletenessResult,
    Confirmation,
    ConfirmationResult,
    ConfirmationStatus,
    FinancialObservation,
    FiscalPeriod,
    ManualObservation,
    SourceKind,
    SourceValue,
)

_NOW = datetime(2026, 11, 10, tzinfo=UTC)
YEAR = next(p for p in CALENDAR if p.label == "2024")
FISCAL = (
    FiscalPeriod(COMPANY, "boekjaar", YEAR.label, YEAR.start, YEAR.end, "synthetisch", None, _NOW),
)


def _value(concept: str, source: SourceKind, value: Decimal, unit: str = "bedrag") -> SourceValue:
    currency = "EUR" if unit == "bedrag" else None
    return SourceValue(
        source,
        f"{source}-1",
        FinancialObservation(
            concept,
            "boekjaar",
            YEAR.end,
            value,
            "aantal" if unit == "aantal" else "bedrag",
            currency,
            f"synthetisch.{source}",
        ),
    )


def _confirmation(
    concept: str, status: ConfirmationStatus, *values: tuple[SourceKind, int]
) -> Confirmation:
    return Confirmation(
        concept,
        YEAR,
        None,
        status,
        tuple(_value(concept, s, Decimal(v)) for s, v in values),
        counted=("esef-1",),  # de ESEF-waarde telt, zoals `confirm` haar zet
    )


def _choice(concept: str, source: SourceKind, value: int, origin: str | None = None) -> Choice:
    return Choice(
        id=uuid4(),
        company_id=COMPANY,
        concept=concept,
        period_kind="boekjaar",
        period_label=YEAR.label,
        period_start=YEAR.start,
        period_end=YEAR.end,
        value=Decimal(value),
        unit="bedrag",
        currency="EUR",
        source=source,
        origin=origin or f"{source}-1",
        source_path=f"synthetisch.{source}",
        reason="synthetisch",
        recorded_at=_NOW,
    )


def _withdrawn_observation(observation_id: UUID) -> ManualObservation:
    return ManualObservation(
        id=observation_id,
        company_id=COMPANY,
        concept="netto_omzet",
        period_kind="boekjaar",
        period_label=YEAR.label,
        period_start=YEAR.start,
        period_end=YEAR.end,
        value=Decimal(1),
        unit="bedrag",
        currency="EUR",
        document_id=uuid4(),
        document_security_id=uuid4(),
        filename="bron.txt",
        media_type="text/plain",
        position=1,
        reason="synthetisch",
        recorded_at=_NOW,
        withdrawn_at=_NOW,
        withdrawal_reason="tikfout",
    )


def _check(confirmations: list[Confirmation], choices: list[Choice]) -> CompletenessResult:
    current = current_choices(choices, (), FISCAL)
    values = snapshot_values(confirmations, current)
    return check_completeness(
        CompletenessInput(COMPANY, PEILDATUM, CALENDAR, snapshot_observations(values, current))
    )


@pytest.mark.parametrize("legacy", ["keuze", "ingetrokken waarneming"])
def test_bevestiging_negeert_verwijderd_capexbegrip(legacy: str) -> None:
    concept = "capex_onderhoud_groei"
    manual = (
        (replace(_withdrawn_observation(uuid4()), concept=concept),)
        if legacy == "ingetrokken waarneming"
        else ()
    )
    choices = (_choice(concept, "document", 1),) if legacy == "keuze" else ()
    result = overview(
        FISCAL, ConfirmationResult((), ()), manual, choices,
        current_choices(choices, manual, FISCAL), reference_date=PEILDATUM,
    )  # fmt: skip
    assert result.rows
    assert all(row.concept != concept for row in result.rows)


def test_snapshot_alle_v_bedragen_en_aantallen_bevestigd_zijn_beschikbaar() -> None:
    concepts = [
        c for c in CATALOG if c.required_periods is not None and c.unit in ("bedrag", "aantal")
    ]
    confirmations = [
        Confirmation(
            o.concept,
            o.period,
            o.on_date,
            "bevestigd",
            tuple(_value(o.concept, s, Decimal(o.value), c.unit) for s in ("esef", "eodhd")),
            counted=("esef-1",),
        )
        for n, c in enumerate(concepts, 1)
        for o in _observations(c, n)
    ]

    values = snapshot_values(confirmations, {})
    result = check_completeness(
        CompletenessInput(COMPANY, PEILDATUM, CALENDAR, snapshot_observations(values, {}))
    )

    keys = {c.key for c in concepts}
    statuses = {
        (c.concept, c.status)
        for c in result.combinations
        if c.concept in keys and c.obligation == "V"
    }
    assert statuses == {(key, "beschikbaar") for key in keys}
    assert {v.origin for v in values} == {"bevestigd"}
    assert all(len(v.sources) == 2 for v in values)


@pytest.mark.parametrize("concept", ["netto_omzet", "resultaat_voor_belasting"])
@pytest.mark.parametrize("document", [100, 95])
def test_snapshot_gekozen_eodhd_waarde_telt_alleen_met_gelijke_documentwaarde(
    concept: str, document: int
) -> None:
    """Ook bij een D-begrip: een gekozen leverancierswaarde bij een conflict heeft het
    document nodig."""
    conflict = _confirmation(
        concept, "conflict", ("esef", 90), ("eodhd", 100), ("document", document)
    )

    result = _check([conflict], [_choice(concept, "eodhd", 100)])

    [combination] = [c for c in result.combinations if c.concept == concept and c.period == YEAR]
    if document == 100:
        assert (combination.status, combination.value) == ("beschikbaar", Decimal(100))
    else:
        assert combination.status == "ongeldig"
        assert combination.value is None


def test_snapshot_neemt_keuze_en_bevestigd_op_en_laat_conflict_en_een_bron_zonder_keuze_weg() -> (
    None
):
    confirmations = [
        _confirmation("netto_omzet", "conflict", ("eodhd", 100), ("document", 99)),
        _confirmation("bedrijfsresultaat_ifrs", "bevestigd", ("esef", 7), ("eodhd", 7)),
        _confirmation("operationele_kasstroom", "conflict", ("eodhd", 5), ("document", 6)),
        _confirmation("resultaat_voor_belasting", "één bron", ("document", 3)),
        _confirmation("belastinglast", "één bron", ("document", 4)),
    ]
    choices = [
        _choice("netto_omzet", "document", 99, "document-1"),
        _choice("belastinglast", "document", 4, "document-1"),
    ]

    values = snapshot_values(confirmations, current_choices(choices, (), FISCAL))

    # ESEF en EODHD gelijk: automatisch opgenomen, maar geen document draagt de waarde.
    assert [(v.concept, v.value, v.origin, v.document_confirmed) for v in values] == [
        ("netto_omzet", Decimal(99), "keuze", True),
        ("bedrijfsresultaat_ifrs", Decimal(7), "bevestigd", False),
        ("belastinglast", Decimal(4), "keuze", True),
    ]
    assert values[0].choice_id == choices[0].id


def test_snapshot_vervallen_keuze_telt_niet_en_de_vorige_keuze_ook_niet() -> None:
    first, second = UUID(int=1), UUID(int=2)
    choices = [
        _choice("netto_omzet", "document", 99, str(first)),
        _choice("netto_omzet", "document", 98, str(second)),
    ]
    conflict = _confirmation("netto_omzet", "conflict", ("eodhd", 100), ("document", 99))

    current = current_choices(choices, (_withdrawn_observation(second),), FISCAL)
    withdrawn = current_choices([choices[0], replace(choices[1], withdrawn_at=_NOW)], (), FISCAL)

    [item] = current.values()
    assert (item.choice.id, item.expired) == (choices[1].id, True)
    assert snapshot_values([conflict], current) == ()
    [item] = withdrawn.values()
    assert (item.choice.id, item.expired) == (choices[0].id, False)


def test_keuze_vervalt_bij_een_ander_begin_of_zonder_periode_in_de_kalender() -> None:
    flow = _choice("netto_omzet", "document", 99)
    stock = replace(_choice("liquide_middelen", "document", 99), period_start=None)
    shifted = tuple(replace(p, start=p.start + timedelta(days=1)) for p in FISCAL)

    def expired(calendar: tuple[FiscalPeriod, ...]) -> list[bool]:
        return [c.expired for c in current_choices([flow, stock], (), calendar).values()]

    assert expired(FISCAL) == [False, False]
    assert expired(shifted) == [True, False]  # een stand kent alleen haar einde
    assert expired(()) == [True, True]


def test_bevestiging_toont_een_bronwaarde_die_afwijkt_van_de_keuze_als_conflict() -> None:
    # Gekozen EODHD 100 tegenover document 99; na een herimport geeft EODHD ook 99.
    agreed = _confirmation("netto_omzet", "bevestigd", ("eodhd", 99), ("document", 99))
    single = _confirmation("belastinglast", "één bron", ("eodhd", 4))
    choices = [_choice("netto_omzet", "eodhd", 100), _choice("belastinglast", "eodhd", 4)]

    [revenue, tax] = with_choices(
        ConfirmationResult((agreed, single), ()), current_choices(choices, (), FISCAL)
    ).confirmations
    expired = with_choices(
        ConfirmationResult((agreed,), ()),
        current_choices([_choice("netto_omzet", "document", 100, str(UUID(int=3)))],
                        (_withdrawn_observation(UUID(int=3)),), FISCAL),
    ).confirmations  # fmt: skip

    assert revenue.status == "conflict"
    assert tax == single  # de keuze is gelijk aan de bronwaarde
    assert expired == (agreed,)  # een vervallen keuze telt niet


def test_snapshot_kalender_met_te_weinig_perioden_is_onvolledig_met_reden() -> None:
    years = tuple(p for p in CALENDAR if p.kind == "boekjaar" and p.label in ("2023", "2024"))
    confirmed = _confirmation("netto_omzet", "bevestigd", ("esef", 1), ("eodhd", 1))

    result = check_completeness(
        CompletenessInput(
            COMPANY,
            PEILDATUM,
            years,
            snapshot_observations(snapshot_values([confirmed], {}), {}),
        )
    )

    revenue = [
        (c.period.label if c.period else None, c.status, bool(c.reasons))
        for c in result.combinations
        if c.concept == "netto_omzet"
    ]
    assert result.outcome == "onvolledig"
    # De kalender mist boekjaren en kwartalen: elk gat is een ontbrekende combinatie met reden.
    assert revenue == [
        ("2023", "ontbrekend", True),
        ("2024", "beschikbaar", False),
        (None, "ontbrekend", True),
        (None, "ontbrekend", True),
        (None, "ontbrekend", True),
    ]
