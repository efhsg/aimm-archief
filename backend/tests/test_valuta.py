"""Valuta als gegeven (spec 11): bronregel van de rekenvaluta en omrekening van koersen."""

import json
from datetime import date, timedelta
from decimal import Decimal
from typing import cast
from uuid import uuid4

from test_esef_normalization import END, YEAR, fact, xbrl

from aimm.analytics.api import koers_in_rekenvaluta, rendement_op_p0
from aimm.application.use_cases import WISSELKOERS_ONTBREEKT, koers_omgerekend, p0_weigering
from aimm.evidence.completeness import check_completeness
from aimm.evidence.contracts import (
    CalculationCurrency,
    CompletenessInput,
    ExchangeRate,
    Observation,
    ReportingPeriod,
    Snapshot,
    SnapshotCurrency,
    SnapshotSource,
    SnapshotValue,
)
from aimm.evidence.normalization import calculation_currencies, normalize

JAAREINDE = date(2025, 12, 28)  # het inclusieve einde van END
BOEKJAAR = ReportingPeriod("boekjaar", "2025", date(2024, 12, 30), JAAREINDE)


def _jaar(*feiten: dict[str, object]) -> str | None:
    return calculation_currencies(xbrl(*feiten)).get(JAAREINDE)


def _omzet(valuta: str | None, omzet_valuta: str = "EUR") -> tuple[str, tuple[str, ...]]:
    """Status en redenen van netto-omzet 2025 in `omzet_valuta` bij rekenvaluta `valuta`."""
    uitkomst = check_completeness(
        CompletenessInput(
            uuid4(),
            date(2026, 3, 1),
            (BOEKJAAR,),
            (
                Observation(
                    "netto_omzet",
                    Decimal(284312000000),
                    "bedrag",
                    omzet_valuta,
                    "leverancier",
                    chosen=True,
                    period=BOEKJAAR,
                    esef=True,
                ),
            ),
            currency=valuta,
        )
    )
    (combinatie,) = (
        c for c in uitkomst.combinations if c.concept == "netto_omzet" and c.period == BOEKJAAR
    )
    return combinatie.status, combinatie.reasons


def test_rekenvaluta_volgt_balanstotaal_en_jaarresultaat_niet_de_toelichting() -> None:
    usd = "iso4217:USD"
    eur = "iso4217:EUR"
    toelichting = [
        fact("Revenue", "1", unit=eur),
        fact("Inventories", "2", END, unit=eur),
        fact("TradeAndOtherCurrentPayables", "3", END, unit=eur),
        # Een dimensionaal jaarresultaat in EUR is toelichting, geen geconsolideerd cijfer.
        fact("ProfitLoss", "4", unit=eur, **{"ifrs-full:SegmentsAxis": "vrzn:EuropaMember"}),
    ]
    assert (
        _jaar(fact("Assets", "9", END, unit=usd), fact("ProfitLoss", "5", unit=usd), *toelichting)
        == "USD"
    )
    # EUR-omzet telt niet bij rekenvaluta USD; in USD telt zij wel.
    assert _omzet("USD") == ("ongeldig", ("valuta EUR, rekenvaluta USD",))
    assert _omzet("USD", "USD")[0] == "beschikbaar"


def test_ongelijke_valuta_of_ontbrekend_bewijs_geeft_rekenvaluta_onbekend() -> None:
    usd = "iso4217:USD"
    assert _jaar(fact("Assets", "9", END, unit=usd), fact("ProfitLoss", "5", YEAR)) is None
    assert _jaar(fact("Assets", "9", END, unit=usd)) is None
    assert _omzet(None) == ("ongeldig", ("rekenvaluta onbekend",))


# Fictief: een notering in pence (GBP, koerseenheid 0,01) bij rekenvaluta USD.
HANDELSDAG = date(2026, 11, 27)
PEILDATUM = date(2026, 11, 30)


def _snapshot(koersen: dict[date, Decimal]) -> Snapshot:
    """Alleen wat de omrekening leest: slotkoers op de peildatum en de snapshotvaluta."""
    slotkoers = SnapshotValue(
        "slotkoers",
        None,
        PEILDATUM,
        Decimal(2500),
        "bedrag_per_aandeel",
        "GBP",
        "bevestigd",
        (SnapshotSource("eodhd", str(uuid4()), f"{HANDELSDAG}.close", Decimal(2500), HANDELSDAG),),
        document_confirmed=False,
    )
    valuta = SnapshotCurrency(
        CalculationCurrency("USD", "2025"),
        "GBP",
        Decimal("0.01"),
        "GBPUSD",
        uuid4(),
        tuple(ExchangeRate(dag, koers) for dag, koers in koersen.items()),
    )
    return cast(
        Snapshot,
        type("S", (), {"values": (slotkoers,), "reference_date": PEILDATUM, "currency": valuta}),
    )


def _dividend() -> tuple[Decimal, str]:
    levering = [{"date": "2026-08-14", "unadjustedValue": "27.03", "currency": "GBX"}]
    (actie,) = normalize("div", json.dumps(levering), "GBP", Decimal("0.01")).capital_actions
    assert actie.amount is not None
    return actie.amount, actie.currency or ""


def test_p0_en_rendement_met_de_wisselkoers_van_de_handelsdag() -> None:
    snapshot = _snapshot({HANDELSDAG: Decimal("1.25"), PEILDATUM: Decimal("1.30")})
    gevonden = koers_omgerekend(snapshot, Decimal(2500), "GBP", HANDELSDAG)
    assert gevonden is not None
    p0, herkomst = gevonden
    assert p0.waarde == Decimal("31.25")
    assert (herkomst["valutapaar"], herkomst["fx_datum"]) == ("GBP → USD", "2026-11-27")
    dividend, valuta = _dividend()
    assert (dividend, valuta) == (Decimal("0.2703"), "GBP")
    rendement = rendement_op_p0(dividend, valuta, "GBP", "USD", p0)
    assert rendement is not None
    assert rendement * 100 == Decimal("1.0812")
    assert p0_weigering(snapshot) is None


def test_zonder_wisselkoers_op_de_handelsdag_niet_beschikbaar() -> None:
    dag = timedelta(days=1)
    koersen = {HANDELSDAG - dag: Decimal("1.24"), HANDELSDAG + dag: Decimal("1.26")}
    p0 = koers_in_rekenvaluta(Decimal(2500), "GBP", Decimal("0.01"), HANDELSDAG, "USD", koersen)
    assert (p0.waarde, p0.wisselkoers) == (None, None)
    assert p0.reden is not None and "ontbreekt" in p0.reden
    dividend, valuta = _dividend()
    assert rendement_op_p0(dividend, valuta, "GBP", "USD", p0) is None
    assert p0_weigering(_snapshot(koersen)) == WISSELKOERS_ONTBREEKT
