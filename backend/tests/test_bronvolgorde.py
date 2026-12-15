"""Bronvolgorde zonder keuzes (besluit D2): pure functies, synthetische waarden.

Risico's: een lager geplaatste bron die telt terwijl een hogere geldig is, een verschil dat
zonder melding verdwijnt (ook binnen één bron, ook in het snapshot), een correctie die haar
betwiste bron niet vervangt of een herpresentatie overleeft, een ouder document dat wint, een
ongeldige waarde als terugval, een mislukte filingtoets die een geldige ESEF-waarde
tegenhoudt, en oudere guidance die verdwijnt naast een nieuwer bericht zonder vooruitblik.
"""

from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from test_evidence_volledigheid import CALENDAR, COMPANY, PEILDATUM

from aimm.application.bootstrap import VERPLICHTING
from aimm.evidence.contracts import (
    CompletenessInput,
    Confirmation,
    DisputableSource,
    DisputedValue,
    FilingCheck,
    FinancialObservation,
    FiscalPeriod,
    ManualObservation,
    SourceKind,
    SourceValue,
)
from aimm.normalization.api import disputed_value
from aimm.normalization.completeness import (
    check_completeness,
    confirm,
    invalid_rulings,
    snapshot_observations,
    snapshot_values,
)

_NOW = datetime(2026, 11, 10, tzinfo=UTC)
_YEAR = next(p for p in CALENDAR if p.label == "2024")
_FISCAL = (FiscalPeriod("boekjaar", _YEAR.label, _YEAR.start, _YEAR.end, "ESEF"),)
_ORIGIN: dict[SourceKind, str] = {"esef": "F1", "sec": "S1", "eodhd": "L1", "document": ""}


def _source(source: SourceKind, amount: str, origin: str | None = None) -> SourceValue:
    origin = origin or _ORIGIN[source]
    return SourceValue(
        source,
        origin,
        FinancialObservation(
            "netto_omzet",
            "boekjaar",
            _YEAR.end,
            Decimal(amount),
            "bedrag",
            "EUR",
            f"{origin} netto_omzet",
            period_start=_YEAR.start,
            report_id=origin if source == "esef" else None,
        ),
    )


def _document(  # noqa: PLR0913 — elke waarneming in de gevallen hieronder
    amount: str,
    *,
    corrects: DisputableSource | None = None,
    disputed: str = "1",
    document_id: UUID | None = None,
    id: UUID | None = None,
    end: date = _YEAR.end,
    concept: str = "netto_omzet",
) -> ManualObservation:
    """Een documentwaarde over 2024; `end` is het einde van een stroom die alleen het
    document dateert (een tweede waarde op hetzelfde document over een latere periode)."""
    return ManualObservation(
        id=id or uuid4(),
        company_id=COMPANY,
        concept=concept,
        period_kind="boekjaar",
        period_label=_YEAR.label,
        period_start=_YEAR.start,
        period_end=end,
        value=Decimal(amount),
        unit="bedrag",
        currency="EUR",
        document_id=document_id or uuid4(),
        document_security_id=uuid4(),
        filename="jaarverslag.pdf",
        media_type="application/pdf",
        position=3,
        reason="resultatenrekening",
        recorded_at=_NOW,
        disputed=None
        if corrects is None
        else DisputedValue(
            corrects, _ORIGIN[corrects], f"{_ORIGIN[corrects]} x", Decimal(disputed)
        ),
    )


def _revenue(
    sources: dict[SourceKind, str],
    manual: tuple[ManualObservation, ...] = (),
    checks: tuple[FilingCheck, ...] = (),
    *,
    extra: tuple[SourceValue, ...] = (),
    document_ends: dict[UUID, date] | None = None,
) -> Confirmation:
    values = [_source(s, amount) for s, amount in sources.items() if s != "document"]
    if "document" in sources:
        manual = (*manual, _document(sources["document"]))
    ends = {"F1": _YEAR.end, "F2": date(2025, 12, 28)}
    found = confirm(
        _FISCAL,
        [*values, *extra],
        manual,
        checks,
        ends,
        currency="EUR",
        document_ends=document_ends,
    )
    (item,) = [c for c in found.confirmations if c.concept == "netto_omzet"]
    return item


def _counted(item: Confirmation) -> tuple[str, Decimal]:
    lead = item.values[0]
    return lead.source, lead.observation.value


def test_de_eerste_geldige_bron_telt_en_elk_verschil_is_een_melding() -> None:  # noqa: PLR0915
    every: dict[SourceKind, str] = {"esef": "100", "sec": "101", "document": "102", "eodhd": "103"}
    all_four = _revenue(every)
    assert _counted(all_four) == ("esef", Decimal(100))
    assert all_four.notice is not None
    assert all(f"wijkt af: {n} EUR" in all_four.notice for n in ("101", "102", "103"))
    # R1-F1: de melding staat in het snapshot zelf.
    (stored,) = snapshot_values((all_four,))
    assert stored.notice == all_four.notice

    assert _counted(_revenue({"sec": "101", "document": "102", "eodhd": "103"})) == (
        "sec",
        Decimal(101),
    )
    assert _counted(_revenue({"document": "102", "eodhd": "103"})) == ("document", Decimal(102))

    eodhd_only = _revenue({"eodhd": "103"})
    assert _counted(eodhd_only) == ("eodhd", Decimal(103))
    assert eodhd_only.notice == "EODHD 103 EUR telt zonder document"

    # Een correctie neemt de plaats in van de bron die zij betwist.
    corrections: tuple[tuple[DisputableSource, dict[SourceKind, str]], ...] = (
        ("esef", {"esef": "100", "eodhd": "103"}),
        ("sec", {"sec": "101", "eodhd": "103"}),
    )
    for corrects, rest in corrections:
        corrected = _revenue(rest, (_document("99", corrects=corrects, disputed=rest[corrects]),))
        assert _counted(corrected) == ("document", Decimal(99))
        assert f"correctie op {corrects.upper()} 99 EUR telt" in (corrected.notice or "")

    # R1-F4: herpresenteert een nieuwere filing het betwiste cijfer, dan telt die filing; ook als
    # alleen de nieuwe filing er nog is. De correctie wordt een gewone documentwaarde.
    correction = _document("99", corrects="esef", disputed="100")
    restated = _source("esef", "105", "F2")
    variants: tuple[dict[SourceKind, str], ...] = ({"esef": "100"}, {})
    for sources in variants:
        after = _revenue(sources, (correction,), extra=(restated,))
        assert _counted(after) == ("esef", Decimal(105))
        assert "correctie op ESEF wijkt af: 99 EUR" in (after.notice or "")
    # Herhaalt de nieuwere filing de betwiste waarde, dan blijft de correctie tellen.
    repeated = _revenue({}, (correction,), extra=(_source("esef", "100", "F2"),))
    assert _counted(repeated) == ("document", Decimal(99))

    # R1-F3: bij een herpresentatie corrigeert een waarneming de ESEF-waarde die telt, zonder
    # eerdere keuze.
    ends = {"F1": _YEAR.end, "F2": date(2025, 12, 28)}
    both = (_source("esef", "100"), restated)
    disputed = disputed_value(_FISCAL, both, "netto_omzet", _FISCAL[0], "esef", ends)
    assert (disputed.origin, disputed.value) == ("F2", Decimal(105))

    # Binnen de documenten telt het document over de laatste verslagperiode.
    older, newer = uuid4(), uuid4()
    later = _document("1", document_id=newer, end=date(2025, 12, 28), concept="liquide_middelen")
    documents = (_document("102", document_id=older), _document("104", document_id=newer), later)
    within = _revenue({}, documents)
    assert _counted(within) == ("document", Decimal(104))
    assert "document wijkt af: 102 EUR" in (within.notice or "")

    # R1-F5: alleen cijfers over 2024 uit jaarverslag 2024 en 2025; de zoekrun dateert het
    # jaarverslag 2025, dat wint ook als zijn waarneming-ID achteraan sorteert.
    first, last = UUID(int=1), UUID(int=2**128 - 1)
    report_2024 = _document("102", document_id=older, id=first)
    report_2025 = _document("104", document_id=newer, id=last)
    comparative = _revenue(
        {}, (report_2024, report_2025), document_ends={newer: date(2025, 12, 28)}
    )
    assert _counted(comparative) == ("document", Decimal(104))

    # R1-F6: een ongeldige waarde (negatieve omzet) valt nooit terug; ze is `ongeldig`.
    negative = _revenue({"eodhd": "-5"})
    assert snapshot_values((negative,)) == ()
    (ruling,) = invalid_rulings((negative,))
    assert (ruling.status, "EODHD -5 EUR" in ruling.reason) == ("ongeldig", True)

    # R1-F7: een verschil binnen één bron is een melding, ook als een hogere bron telt.
    spread = _revenue(
        {"esef": "1000"},
        (_document("996", document_id=older), _document("1004", document_id=newer)),
    )
    assert _counted(spread) == ("esef", Decimal(1000))
    assert "document verschilt onderling: " in (spread.notice or "")
    # R2-F3: een correctie hoort bij de documentwaarden; ook dat verschil is een melding.
    mixed = _revenue(
        {"esef": "1000", "eodhd": "1000"},
        (_document("996"), _document("1004", corrects="eodhd", disputed="1000")),
    )
    assert "document verschilt onderling: " in (mixed.notice or "")

    # Een mislukte filingtoets houdt een geldige ESEF-waarde niet tegen.
    failed = FilingCheck("F1", _YEAR.start, _YEAR.end, "EUR", "mislukt", "synthetisch")
    blocked = _revenue({"esef": "100"}, checks=(failed,))
    assert _counted(blocked) == ("esef", Decimal(100))
    assert "filingtoets" in (blocked.notice or "")
    (taken,) = snapshot_values((blocked,))
    result = check_completeness(
        CompletenessInput(
            COMPANY, PEILDATUM, CALENDAR, snapshot_observations((taken,)), currency="EUR"
        ),
        VERPLICHTING,
    )
    (revenue,) = [
        c
        for c in result.combinations
        if c.concept == "netto_omzet" and c.period is not None and c.period.label == "2024"
    ]
    assert (revenue.status, revenue.value) == ("beschikbaar", Decimal(100))


def test_oudere_guidance_telt_naast_een_nieuwer_bericht_zonder_vooruitblik() -> None:
    half_year = ManualObservation(
        id=uuid4(),
        company_id=COMPANY,
        concept="guidance",
        period_kind="kwartaal",
        period_label="2026-Q2",
        period_start=None,
        period_end=date(2026, 6, 30),
        value=Decimal(1),
        unit="tekst",
        currency=None,
        document_id=uuid4(),
        document_security_id=uuid4(),
        filename="halfjaar.txt",
        media_type="text/plain",
        position=1,
        reason="Automatisch uit document",
        recorded_at=_NOW,
    )
    # Het Q3-bericht levert cijfers, maar geen vooruitblik.
    q3_revenue = _document("100", end=date(2026, 9, 30))

    found = confirm(_FISCAL, (), (half_year, q3_revenue), reference_date=date(2026, 11, 1))

    (guidance,) = [c for c in found.confirmations if c.concept == "guidance"]
    (taken,) = snapshot_values((guidance,))
    assert [s.origin for s in taken.sources] == [str(half_year.id)]

    # R3-F2: een jaarverslag 2025 met guidance, gedateerd op een vergelijkend cijfer over 2024,
    # gaat voor zodra een zoekrun het aan boekjaar 2025 koppelt.
    annual = replace(half_year, id=uuid4(), document_id=uuid4(), period_end=_YEAR.end)
    q3_guidance = replace(half_year, id=uuid4(), period_end=date(2025, 9, 30))
    linked = confirm(
        _FISCAL,
        (),
        (annual, q3_guidance),
        reference_date=date(2026, 11, 1),
        document_ends={annual.document_id: date(2025, 12, 31)},
    )
    (guidance,) = [c for c in linked.confirmations if c.concept == "guidance"]
    assert guidance.values[0].origin == str(annual.id)

    # R3-F1: een waarneming op een later einde verschuift een gezocht document niet.
    searched, added = uuid4(), uuid4()
    documents = (
        _document("102", document_id=searched, id=UUID(int=1)),
        _document("1", document_id=searched, end=date(2025, 9, 27), concept="liquide_middelen"),
        _document("104", document_id=added, id=UUID(int=2)),
        _document("1", document_id=added, end=date(2025, 9, 27), concept="liquide_middelen"),
    )
    found = confirm(
        _FISCAL, (), documents, currency="EUR", document_ends={searched: date(2025, 9, 20)}
    )
    (revenue,) = [c for c in found.confirmations if c.concept == "netto_omzet"]
    assert revenue.values[0].observation.value == Decimal(104)
