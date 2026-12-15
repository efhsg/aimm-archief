"""Valuta als gegeven (spec 11): bronregel van de rekenvaluta en omrekening van koersen."""

import json
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import cast
from unittest.mock import MagicMock
from uuid import UUID, uuid4

import pytest
from pydantic import TypeAdapter
from rapport_fixture import rapportinvoer
from test_esef_leidend import rows, value
from test_esef_leidend import snapshot as snapshot_uit_bronnen
from test_esef_normalization import END, YEAR, fact, xbrl

from aimm.analytics.analyse import dagkoers, koersbereik, snapshot_invoer
from aimm.analytics.decision import uitkeringsrendement
from aimm.application.bootstrap import VERPLICHTING
from aimm.application.evidence import Evidence
from aimm.application.use_cases import WISSELKOERS_ONTBREEKT, koers_omgerekend, p0_weigering
from aimm.evidence.adapters.postgres import PostgresEvidenceStore
from aimm.evidence.contracts import (
    AnalysisContext,
    CalculationCurrency,
    CompletenessInput,
    DocumentActualiteit,
    ExchangeRate,
    FinancialObservation,
    NormalizedFacts,
    Observation,
    PriceObservation,
    ReportImport,
    ReportingPeriod,
    ReportReference,
    Selection,
    Snapshot,
    SnapshotCurrency,
    SnapshotSource,
    SnapshotValue,
    SourceListings,
    Unit,
)
from aimm.normalization.api import CONCEPTS, MARKET_KEYS, with_price_factors
from aimm.normalization.completeness import check_completeness
from aimm.normalization.mapping import calculation_currencies, delivery_extract, normalize
from aimm.normalization.supplements import with_meaning

JAAREINDE = date(2025, 12, 28)  # het inclusieve einde van END
BOEKJAAR = ReportingPeriod("boekjaar", "2025", date(2024, 12, 30), JAAREINDE)


def _jaar(*feiten: dict[str, object]) -> str | None:
    return calculation_currencies(xbrl(*feiten)).get(JAAREINDE)


def _omzet(
    valuta: str | None,
    omzet_valuta: str = "EUR",
    begrip: str = "netto_omzet",
    eenheid: Unit = "bedrag",
) -> tuple[str, tuple[str, ...]]:
    """Status en redenen van netto-omzet 2025 (of `begrip`) in `omzet_valuta` bij rekenvaluta
    `valuta`."""
    uitkomst = check_completeness(
        CompletenessInput(
            uuid4(),
            date(2026, 3, 1),
            (BOEKJAAR,),
            (
                Observation(
                    begrip,
                    Decimal(284312000000),
                    eenheid,
                    omzet_valuta,
                    "leverancier",
                    chosen=True,
                    period=BOEKJAAR,
                    esef=True,
                ),
            ),
            currency=valuta,
        ),
        VERPLICHTING,
    )
    (combinatie,) = (
        c for c in uitkomst.combinations if c.concept == begrip and c.period == BOEKJAAR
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


def test_winst_per_aandeel_telt_alleen_in_de_rekenvaluta(monkeypatch: pytest.MonkeyPatch) -> None:
    """2 EUR winst per aandeel bij rekenvaluta USD: afgekeurd in Bevestiging en buiten elke
    analyse; een koers houdt haar noteringsvaluta en een oud snapshot al zijn waarden."""
    wpa = "wpa_verwaterd_underlying"
    assert _omzet("USD", "EUR", wpa, "bedrag_per_aandeel") == (
        "ongeldig",
        ("valuta EUR, rekenvaluta USD",),
    )
    assert _omzet("USD", "USD", wpa, "bedrag_per_aandeel")[0] == "beschikbaar"
    snapshot = _snapshot({HANDELSDAG: Decimal("1.25")})
    slotkoers = snapshot.values[0]

    def waarde(valuta: str) -> SnapshotValue:
        return replace(slotkoers, concept=wpa, currency=valuta, period=BOEKJAAR, on_date=None)

    basis = rapportinvoer().snapshot
    selectie = Selection(
        basis.id,
        basis.company_id,
        snapshot.reference_date,
        basis.catalog_version,
        basis.recorded_at,
        (waarde("EUR"), waarde("USD"), slotkoers),
        basis.completeness,
        currency=snapshot.currency,
    )
    adapter = TypeAdapter(Selection)
    opgeslagen = adapter.dump_json(with_meaning(selectie, CONCEPTS, MARKET_KEYS))
    monkeypatch.setattr("aimm.normalization.supplements.in_calculation_currency", lambda _: False)
    nieuw = with_meaning(selectie, CONCEPTS, MARKET_KEYS)
    assert nieuw.values[0].use == "analyse"
    vast = adapter.validate_json(opgeslagen).freeze()
    assert vast.values[0].exclusion == "valuta EUR, rekenvaluta USD"
    assert [v.use for v in vast.values] == ["uitgesloten", "analyse", "analyse"]
    invoer = snapshot_invoer(vast)
    assert [v.herkomst["valuta"] for v in invoer.zoek(wpa)] == ["USD"]
    assert invoer.zoek("slotkoers")
    historie = next(r for r in invoer.historie if r["jaar"] == "2025")
    assert cast(dict[str, dict[str, str]], historie["herkomst"])[wpa]["valuta"] == "USD"
    oud = replace(selectie.freeze(), currency=None)
    assert len(snapshot_invoer(oud).zoek(wpa)) == 2


def test_een_geldige_bron_in_de_rekenvaluta_telt_boven_esef_in_een_andere_valuta() -> None:
    """ESEF 100 EUR telt niet bij rekenvaluta USD; EODHD 110 USD telt en komt in het snapshot."""
    bronnen = [value("netto_omzet", "100"), value("netto_omzet", "110", "eodhd", currency="USD")]
    genomen, volledigheid = snapshot_uit_bronnen(bronnen, currency="USD")
    (omzet,) = [v for v in genomen if v.concept == "netto_omzet"]
    assert (omzet.value, omzet.currency) == (Decimal(110), "USD")
    assert [s.source for s in omzet.sources] == ["eodhd"]
    assert volledigheid["netto_omzet", "2024"].status == "beschikbaar"
    # Alleen een EUR-bron: niets valt terug; de volledigheid meldt bron, waarde en valuta.
    eur = [value("netto_omzet", "100")]
    assert rows(eur, currency="USD")["netto_omzet", "2024"].attention is None
    _, alleen_eur = snapshot_uit_bronnen(eur, currency="USD")
    assert alleen_eur["netto_omzet", "2024"].reasons == (
        "ESEF 100 EUR: valuta EUR, rekenvaluta USD",
    )


def test_ongelijke_valuta_of_ontbrekend_bewijs_geeft_rekenvaluta_onbekend() -> None:
    usd = "iso4217:USD"
    assert _jaar(fact("Assets", "9", END, unit=usd), fact("ProfitLoss", "5", YEAR)) is None
    assert _jaar(fact("Assets", "9", END, unit=usd)) is None
    assert _omzet(None) == ("ongeldig", ("rekenvaluta onbekend",))


def test_rekenvaluta_komt_uit_de_jaarfiling_niet_uit_een_nieuwere_halfjaarfiling() -> None:
    """Bugfix rekenvaluta-uit-jaarfiling: een nieuwere halfjaarfiling (zoals bij Novo Nordisk)
    maakt de rekenvaluta niet onbekend; zonder jaarfiling blijft ze onbekend."""
    dkk, registered = "iso4217:DKK", datetime(2026, 8, 1, tzinfo=UTC)
    # Per filing: periode-einde (inclusief), stroomperiode en balansdatum in xBRL-JSON.
    filings = {
        "jaar": (JAAREINDE, YEAR, END),
        "half": (date(2026, 6, 28), "2025-12-29T00:00:00/2026-06-29T00:00:00", "2026-06-29"),
    }
    deliveries = {uuid4(): name for name in filings}
    by_name = {name: delivery for delivery, name in deliveries.items()}

    def imports(*names: str) -> list[ReportImport]:
        return [
            ReportImport(
                uuid4(), "esef", "esef", uuid4(), "LEI",
                ReportReference(name, filings[name][0], registered, "pakket"),
                JAAREINDE, date(2026, 6, 28), registered, 1, "published", None,
                by_name[name], None, None, 2, None,
            )
            for name in names
        ]  # fmt: skip

    def facts(delivery_id: UUID, _version: int) -> NormalizedFacts:
        name = deliveries[delivery_id]
        end, period, _ = filings[name]
        start = date.fromisoformat(period[:10])
        omzet = FinancialObservation(
            "netto_omzet", "boekjaar", end, Decimal(1), "bedrag", "DKK", "f-1", start, name
        )
        return NormalizedFacts(financials=(omzet,))

    def payload(delivery_id: UUID) -> str:
        _, period, balance = filings[deliveries[delivery_id]]
        return xbrl(
            fact("Assets", "9", balance, unit=dkk), fact("ProfitLoss", "5", period, unit=dkk)
        )

    store = MagicMock(spec=PostgresEvidenceStore)
    store.facts.side_effect = facts
    store.delivery_extract.side_effect = lambda delivery_id, _: delivery_extract(
        "esef", payload(delivery_id), None
    )
    evidence = Evidence(store, MagicMock())
    listings = SourceListings(uuid4(), None, "DKK")
    day = date(2026, 12, 7)

    store.report_imports.return_value = imports("jaar", "half")
    assert evidence.calculation_currency(listings, day) == CalculationCurrency("DKK", "2025")
    store.report_imports.return_value = imports("half")
    assert evidence.calculation_currency(listings, day) == CalculationCurrency(None, None)


# Fictief: een notering in pence (GBP, koerseenheid 0,01) bij rekenvaluta USD.
HANDELSDAG = date(2026, 11, 27)
PEILDATUM = date(2026, 11, 30)


def _snapshot(
    koersen: dict[date, Decimal], target: str | None = "USD", context: AnalysisContext | None = None
) -> Snapshot:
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
        CalculationCurrency(target, "2025"),
        "GBP",
        Decimal("0.01"),
        "GBPUSD" if koersen else None,
        uuid4() if koersen else None,
        tuple(ExchangeRate(dag, koers) for dag, koers in koersen.items()),
    )
    basis = rapportinvoer().snapshot
    selectie = Selection(
        basis.id,
        basis.company_id,
        PEILDATUM,
        basis.catalog_version,
        basis.recorded_at,
        (slotkoers,),
        basis.completeness,
        currency=valuta,
        analysis=context,
    )
    return with_price_factors(selectie).freeze()


def test_gelijke_en_onbekende_valuta_blijven_onderscheiden() -> None:
    for target, expected in (
        ("GBP", (Decimal(25), Decimal(1), None)),
        (None, (None, None, "rekenvaluta onbekend")),
    ):
        snapshot = _snapshot({}, target)
        gevonden = koers_omgerekend(snapshot, Decimal(2500), "GBP", HANDELSDAG)
        assert gevonden is not None
        koers, bron = gevonden
        assert (koers.waarde, koers.wisselkoers, koers.reden) == expected
        assert bron["fx_datum"] is None


def _dividend() -> tuple[Decimal, str]:
    levering = [{"date": "2026-08-14", "unadjustedValue": "27.03", "currency": "GBX"}]
    (actie,) = normalize("div", json.dumps(levering), "GBP", Decimal("0.01")).capital_actions
    assert actie.amount is not None
    return actie.amount, actie.currency or ""


def _rendement(dividend: Decimal, valuta: str, p0: Decimal, omrekening: object) -> object:
    """Het dividendrendement zoals een analyse het rekent, in rekenvaluta USD."""
    uitkeringen = {
        "dividend": {
            "grondslag": "gerealiseerd",
            "periode": "2026",
            "bron": ["Fictief dividendbericht"],
            "peildatum": "2026-08-14",
            "bedrag": dividend,
            "valuta": valuta,
        }
    }
    uitkomst = uitkeringsrendement(uitkeringen, p0, "USD", HANDELSDAG, omrekening)  # type: ignore[arg-type]
    return cast(dict[str, object], uitkomst["dividend"])["waarde"]


def test_p0_en_rendement_met_de_wisselkoers_van_de_handelsdag() -> None:
    snapshot = _snapshot({HANDELSDAG: Decimal("1.25"), PEILDATUM: Decimal("1.30")})
    gevonden = koers_omgerekend(snapshot, Decimal(2500), "GBP", HANDELSDAG)
    assert gevonden is not None
    p0, herkomst = gevonden
    assert p0.waarde == Decimal("31.25")
    assert (herkomst["valutapaar"], herkomst["fx_datum"]) == ("GBP → USD", "2026-11-27")
    dividend, valuta = _dividend()
    assert (dividend, valuta) == (Decimal("0.2703"), "GBP")
    assert p0.waarde is not None
    rendement = _rendement(dividend, valuta, p0.waarde, herkomst)
    assert isinstance(rendement, Decimal) and rendement * 100 == Decimal("1.0812")
    assert p0_weigering(snapshot) is None
    # Een teruggelezen run geeft wisselkoers 1 als int; het rendement blijft bruikbaar.
    gelijk = {**herkomst, "wisselkoers": 1}
    assert _rendement(dividend, valuta, Decimal(25), gelijk) == Decimal("0.010812")


def test_zonder_wisselkoers_op_de_handelsdag_niet_beschikbaar() -> None:
    dag = timedelta(days=1)
    koersen = {HANDELSDAG - dag: Decimal("1.24"), HANDELSDAG + dag: Decimal("1.26")}
    gevonden = koers_omgerekend(_snapshot(koersen), Decimal(2500), "GBP", HANDELSDAG)
    assert gevonden is not None
    p0, _ = gevonden
    assert (p0.waarde, p0.wisselkoers) == (None, None)
    assert p0.reden is not None and "ontbreekt" in p0.reden
    dividend, valuta = _dividend()
    zonder_fx = {"koersvaluta": "GBP", "wisselkoers": None}
    assert _rendement(dividend, valuta, Decimal("31.25"), zonder_fx) is None
    assert p0_weigering(_snapshot(koersen)) == WISSELKOERS_ONTBREEKT


def test_koersbereik_noemt_de_ontbrekende_wisselkoers_van_een_dag() -> None:
    """P0-dag met FX, een andere dag in het venster zonder: de omrekenreden blijft staan."""
    proef = rapportinvoer()
    dagen = (HANDELSDAG, HANDELSDAG - timedelta(days=3))
    prijzen = tuple(
        PriceObservation(d, None, None, None, Decimal(2500), None, None, "GBP") for d in dagen
    )
    snapshot = _snapshot(
        {HANDELSDAG: Decimal("1.25")},
        context=AnalysisContext(proef.run.effect_id, DocumentActualiteit("onbekend"), {}, prijzen),
    )
    run = replace(
        proef.run,
        opgeloste_invoer={
            "waarden": {
                "peildatum": {
                    "jaar": HANDELSDAG.year,
                    "maand": HANDELSDAG.month,
                    "dag": HANDELSDAG.day,
                }
            },
            "herkomst": {"p0": {"verwijzing": {"snapshot": "slotkoers", "datum": str(PEILDATUM)}}},
        },
    )
    assert [dagkoers(snapshot, p, []) for p in prijzen] == [Decimal("31.25"), None]
    bereik, reden = koersbereik(run, snapshot)
    assert bereik is None
    assert reden == "Wisselkoers GBP → USD ontbreekt op de handelsdag 2026-11-24"
    volledig = _snapshot(
        {dagen[0]: Decimal("1.25"), dagen[1]: Decimal("1.30")}, context=snapshot.analysis
    )
    bereik, reden = koersbereik(run, volledig)
    assert bereik and reden is None
    assert (bereik.low.trade_date, bereik.low.close) == (dagen[0], Decimal("31.25"))
    assert (bereik.high.trade_date, bereik.high.close) == (dagen[1], Decimal("32.50"))
