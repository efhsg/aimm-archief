"""Normalisatie van een opgeslagen levering (EODHD of een rapportage) naar feiten; pure
functies.

Getallen worden direct als decimaal gelezen, nooit via float; leeg (`null` of `""`) blijft
leeg. Een afwijkende vorm is een `InvalidDeliveryError` met de plek in de levering.
"""

import json
import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from typing import Literal

from iso4217 import Currency

from aimm.evidence.contracts import (
    CapitalAction,
    CheckOutcome,
    Dataset,
    FilingCheck,
    FinancialObservation,
    FinancialPeriodKind,
    InvalidDeliveryError,
    NormalizedFacts,
    PriceObservation,
    ReportDataset,
)

_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_CURRENCY = re.compile(r"[A-Z]{3}")


def _reject_constant(name: str) -> object:
    raise InvalidDeliveryError(f"ongeldig getal {name}")


def parse_payload(text: str) -> object:
    """JSON met decimale getallen; NaN en Infinity zijn ongeldig."""
    try:
        return json.loads(text, parse_float=Decimal, parse_constant=_reject_constant)
    except json.JSONDecodeError:
        raise InvalidDeliveryError("geen JSON") from None


def normalize(
    dataset: Dataset | ReportDataset, payload_text: str, listing_currency: str
) -> NormalizedFacts:
    """Feiten uit de opgeslagen payload."""
    payload = parse_payload(payload_text)
    normalizers: dict[Dataset | ReportDataset, Callable[[object, str], NormalizedFacts]] = {
        "eod": _eod,
        "div": _dividends,
        "splits": _splits,
        "fundamentals": _fundamentals,
        "esef": _esef,
    }
    return normalizers[dataset](payload, listing_currency)


def _rows(payload: object, dataset: str, *, allow_empty: bool) -> list[dict[str, object]]:
    if not isinstance(payload, list):
        raise InvalidDeliveryError(f"{dataset}: verwacht een JSON-lijst")
    if not payload and not allow_empty:
        raise InvalidDeliveryError(f"{dataset}: lege lijst")
    rows: list[dict[str, object]] = []
    for index, row in enumerate(payload):
        if not isinstance(row, dict):
            raise InvalidDeliveryError(f"{dataset}[{index}]: verwacht een object")
        rows.append(row)
    return rows


def _decimal(row: Mapping[str, object], field: str, where: str) -> Decimal | None:
    value = row.get(field)
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise InvalidDeliveryError(f"{where}.{field}: geen getal")
    try:
        number = Decimal(value.strip()) if isinstance(value, str) else value
    except InvalidOperation:
        raise InvalidDeliveryError(f"{where}.{field}: geen getal") from None
    if isinstance(number, int):
        number = Decimal(number)
    if not isinstance(number, Decimal) or not number.is_finite():
        raise InvalidDeliveryError(f"{where}.{field}: geen eindig getal")
    return number


def _date_value(row: dict[str, object], field: str, where: str) -> date | None:
    value = row.get(field)
    if value is None or value == "":
        return None
    if not isinstance(value, str) or not _DATE.fullmatch(value):
        raise InvalidDeliveryError(f"{where}.{field}: verwacht een datum JJJJ-MM-DD")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise InvalidDeliveryError(f"{where}.{field}: ongeldige datum") from None


def _required_date(row: dict[str, object], field: str, where: str) -> date:
    value = _date_value(row, field, where)
    if value is None:
        raise InvalidDeliveryError(f"{where}.{field}: ontbreekt")
    return value


def _eod(payload: object, currency: str) -> NormalizedFacts:
    prices: list[PriceObservation] = []
    seen: set[date] = set()
    for index, row in enumerate(_rows(payload, "eod", allow_empty=False)):
        where = f"eod[{index}]"
        trade_date = _required_date(row, "date", where)
        if trade_date in seen:
            raise InvalidDeliveryError(f"{where}.date: dubbele handelsdag {trade_date}")
        seen.add(trade_date)
        prices.append(
            PriceObservation(
                trade_date=trade_date,
                open=_decimal(row, "open", where),
                high=_decimal(row, "high", where),
                low=_decimal(row, "low", where),
                close=_decimal(row, "close", where),
                adjusted_close=_decimal(row, "adjusted_close", where),
                volume=_decimal(row, "volume", where),
                currency=currency,
            )
        )
    return NormalizedFacts(prices=tuple(sorted(prices, key=lambda price: price.trade_date)))


def _dividends(payload: object, listing_currency: str) -> NormalizedFacts:
    # Een lege dividendlijst betekent bij EODHD meestal "niet gevonden" of een verkeerde
    # from-datum, niet "geen dividend" (canonical-validatie §3).
    actions: list[CapitalAction] = []
    for index, row in enumerate(_rows(payload, "div", allow_empty=False)):
        where = f"div[{index}]"
        currency = row.get("currency")
        if currency is None or currency == "":
            # Geen valuta in de levering: die van de notering, nooit een standaardwaarde.
            currency = listing_currency
        if not isinstance(currency, str) or not _CURRENCY.fullmatch(currency):
            raise InvalidDeliveryError(f"{where}.currency: verwacht een ISO 4217-code")
        period = row.get("period")
        if period is not None and not isinstance(period, str):
            raise InvalidDeliveryError(f"{where}.period: verwacht tekst")
        actions.append(
            CapitalAction(
                kind="dividend",
                ex_date=_required_date(row, "date", where),
                declaration_date=_date_value(row, "declarationDate", where),
                record_date=_date_value(row, "recordDate", where),
                payment_date=_date_value(row, "paymentDate", where),
                dividend_period=period or None,
                # `value` is door de leverancier herrekend; het ontvangen bedrag is
                # `unadjustedValue` (canonical-validatie §3).
                amount=_decimal(row, "unadjustedValue", where),
                currency=currency,
            )
        )
    return NormalizedFacts(capital_actions=tuple(actions))


def _splits(payload: object, _: str) -> NormalizedFacts:
    # Een lege splitsingenlijst betekent: geen splitsingen.
    actions: list[CapitalAction] = []
    for index, row in enumerate(_rows(payload, "splits", allow_empty=True)):
        where = f"splits[{index}]"
        ratio = row.get("split")
        parts = ratio.split("/") if isinstance(ratio, str) else []
        if len(parts) != 2:
            raise InvalidDeliveryError(f"{where}.split: verwacht teller/noemer")
        terms = {"numerator": parts[0], "denominator": parts[1]}
        numerator = _decimal(terms, "numerator", where)
        denominator = _decimal(terms, "denominator", where)
        if numerator is None or denominator is None or numerator <= 0 or denominator <= 0:
            raise InvalidDeliveryError(f"{where}.split: teller en noemer moeten positief zijn")
        actions.append(
            CapitalAction(
                kind="split",
                ex_date=_required_date(row, "date", where),
                numerator=numerator,
                denominator=denominator,
            )
        )
    return NormalizedFacts(capital_actions=tuple(actions))


# Mapping van `fundamentals` naar begrippen (canonical-validatie §2/§3): begrip, sectie
# onder `Financials`, veld en factor. Bewust niet gemapt, met reden:
# - `bruto_schuld_zonder_leases`: de documentafleiding heeft voorkeur; geen impliciete
#   mapping van `shortLongTermDebtTotal` of `shortTermDebt`.
# - `leasebetalingen`, `leaseaflossingen`: geen passende post;
#   `otherCashflowsFromFinancingActivities` is afgewezen.
# - `opname_schuld`, `aflossing_schuld`: `netBorrowings` is netto.
# - `minderheidsbelangen`: `minorityInterest` staat structureel op nul.
# - `resultaat_voor_belasting`: `incomeBeforeTax` telt het aandeel in joint ventures en
#   deelnemingen mee; de gerapporteerde waarde komt uit het document.
# - Onbruikbaar: `freeCashFlow`, `ebit`, `Highlights.EBITDA`; ook `taxProvision`,
#   `Cash_Flow.depreciation` en `reconciledDepreciation` niet. `Earnings` en `Highlights`
#   vallen buiten deze normalisatie.
_FINANCIALS: tuple[tuple[str, str, str, int], ...] = (
    ("netto_omzet", "Income_Statement", "totalRevenue", 1),
    ("brutomarge", "Income_Statement", "grossProfit", 1),
    ("bedrijfsresultaat_ifrs", "Income_Statement", "operatingIncome", 1),
    ("afschrijvingen_amortisatie", "Income_Statement", "depreciationAndAmortization", 1),
    ("rentelasten_totaal", "Income_Statement", "interestExpense", 1),
    ("rentebaten", "Income_Statement", "interestIncome", 1),
    ("belastinglast", "Income_Statement", "incomeTaxExpense", 1),
    ("nettowinst_gewone_aandeelhouders", "Income_Statement", "netIncome", 1),
    ("resultaat_beeindigde_activiteiten", "Income_Statement", "discontinuedOperations", 1),
    ("aandelengebaseerde_beloning", "Cash_Flow", "stockBasedCompensation", 1),
    ("operationele_kasstroom", "Cash_Flow", "totalCashFromOperatingActivities", 1),
    ("capex_totaal", "Cash_Flow", "capitalExpenditures", 1),  # positief is uitgave
    ("mutatie_werkkapitaal", "Cash_Flow", "changeInWorkingCapital", 1),
    ("betaald_dividend", "Cash_Flow", "dividendsPaid", 1),  # positief is uitgave
    # Saldo, negatief is netto inkoop; het begrip is netto inkoop, positief is uitgaand.
    ("inkoop_eigen_aandelen", "Cash_Flow", "salePurchaseOfStock", -1),
    # `cashAndEquivalents` is bij Ahold leeg; de definitie van `cash` wisselt per jaar (E→D).
    ("liquide_middelen", "Balance_Sheet", "cash", 1),
    ("kortlopende_beleggingen", "Balance_Sheet", "shortTermInvestments", 1),
    ("leaseverplichtingen", "Balance_Sheet", "capitalLeaseObligations", 1),
    ("voorraden", "Balance_Sheet", "inventory", 1),
    ("handelsvorderingen", "Balance_Sheet", "netReceivables", 1),
    ("schulden_aan_leveranciers", "Balance_Sheet", "accountsPayable", 1),
    ("eigen_vermogen", "Balance_Sheet", "totalStockholderEquity", 1),
)
_FINANCIAL_PERIODS: tuple[tuple[str, FinancialPeriodKind], ...] = (
    ("yearly", "boekjaar"),
    ("quarterly", "kwartaal"),
)
_SHARE_PERIODS: tuple[tuple[str, FinancialPeriodKind], ...] = (
    ("annual", "boekjaar"),
    ("quarterly", "kwartaal"),
)


def _fundamentals(payload: object, _: str) -> NormalizedFacts:
    """Financiële waarnemingen per begrip en leveranciersperiode; de valuta komt alleen uit
    `currency_symbol` van de sectie, nooit uit een standaard of de notering."""
    if not isinstance(payload, dict) or not isinstance(payload.get("General"), dict):
        raise InvalidDeliveryError("fundamentals: verwacht een object met General")
    financials = _object(payload, "Financials", "Financials")
    found: list[FinancialObservation] = []
    for concept, section_name, field, factor in _FINANCIALS:
        where = f"Financials.{section_name}"
        section = _object(financials, section_name, where)
        for period_name, kind in _FINANCIAL_PERIODS:
            for key, row in _object(section, period_name, f"{where}.{period_name}").items():
                row_where = f"{where}.{period_name}.{key}"
                provider_key = _key_date(key, row_where)
                if not isinstance(row, dict):
                    raise InvalidDeliveryError(f"{row_where}: verwacht een object")
                value = _decimal(row, field, row_where)
                if value is None:
                    continue
                found.append(
                    FinancialObservation(
                        concept=concept,
                        period_kind=kind,
                        provider_key=provider_key,
                        value=value if factor == 1 else Decimal(0) - value,
                        unit="bedrag",
                        currency=_section_currency(section, where),
                        source_path=f"{row_where}.{field}",
                    )
                )
    shares = _object(payload, "outstandingShares", "outstandingShares")
    for period_name, kind in _SHARE_PERIODS:
        where = f"outstandingShares.{period_name}"
        seen: set[date] = set()
        for key, row in _object(shares, period_name, where).items():
            row_where = f"{where}.{key}"
            if not isinstance(row, dict):
                raise InvalidDeliveryError(f"{row_where}: verwacht een object")
            provider_key = _required_date(row, "dateFormatted", row_where)
            value = _decimal(row, "shares", row_where)
            if value is None:
                continue
            if provider_key in seen:
                raise InvalidDeliveryError(f"{row_where}.dateFormatted: dubbel {provider_key}")
            seen.add(provider_key)
            found.append(
                FinancialObservation(
                    concept="aandelen_uitstaand",
                    period_kind=kind,
                    provider_key=provider_key,
                    value=value,
                    unit="aantal",
                    currency=None,
                    source_path=f"{row_where}.shares",
                )
            )
    return NormalizedFacts(financials=tuple(found))


def _object(parent: Mapping[str, object], name: str, where: str) -> Mapping[str, object]:
    """Een deelobject; ontbreekt het of is het leeg (EODHD geeft dan soms `[]`), dan leeg."""
    value = parent.get(name)
    if value is None or value == []:
        return {}
    if not isinstance(value, dict):
        raise InvalidDeliveryError(f"{where}: verwacht een object")
    return value


def _key_date(key: str, where: str) -> date:
    try:
        if _DATE.fullmatch(key):
            return date.fromisoformat(key)
    except ValueError:
        pass
    raise InvalidDeliveryError(f"{where}: sleutel is geen datum JJJJ-MM-DD")


def _section_currency(section: Mapping[str, object], where: str) -> str:
    currency = section.get("currency_symbol")
    if not isinstance(currency, str) or not _CURRENCY.fullmatch(currency):
        raise InvalidDeliveryError(f"{where}.currency_symbol: verwacht een ISO 4217-code")
    return currency


# --- Gedeponeerde rapportages: mappingtabel per taxonomie --------------------------------
# De kern kent alleen getagde feiten en een tabel; het lezen van de vorm (xBRL-JSON bij
# ESEF) en afleidingen die alleen in één regio voorkomen horen bij die regio.

ReportPeriodKind = Literal["stroom", "stand"]
# een: één concept; som: alle onderdelen samen, anders niets; verschil: het eerste concept
# min de overige, alleen met alle concepten in dezelfde valuta, anders niets; aftrek: het
# eerste concept min de overige die er zijn (een ontbrekend concept telt als nul), zonder
# het eerste niets en alleen in één valuta; terugval: het eerste concept dat er voor die
# periode is, ook als nil (dan geen waarneming).
Combination = Literal["een", "som", "verschil", "aftrek", "terugval"]
# Een stroom telt alleen over een boekjaar: 52 of 53 weken of een kalenderjaar.
_YEAR_DAYS = range(364, 372)


@dataclass(frozen=True, slots=True)
class TaggedFact:
    """Eén niet-dimensionaal numeriek feit uit een rapportage, in gewone waarden.

    `concept` is de naam zoals de tabel die kent; `start` (inclusief) is None bij een
    stand, `end` is inclusief. `report_id` is None als de levering één rapportage is.
    `where` wijst het feit aan voor een foutmelding, `path` is het bronpad (concept en
    periode zoals in de rapportage).
    """

    report_id: str | None
    concept: str
    start: date | None
    end: date
    value: Decimal
    currency: str
    where: str
    path: str


@dataclass(frozen=True, slots=True)
class TaxonomyMapping:
    """Eén regel van een mappingtabel: catalogusbegrip, concepten, soort en combinatie."""

    concept: str
    sources: tuple[str, ...]
    kind: ReportPeriodKind
    combination: Combination = "een"


# Rapportage, concept, begin (None bij een stand) en einde, beide inclusief.
type FactKey = tuple[str | None, str, date | None, date]


def tagged_financials(
    facts: Iterable[TaggedFact],
    table: Sequence[TaxonomyMapping],
    nil: Iterable[FactKey] = (),
) -> tuple[FinancialObservation, ...]:
    """Waarnemingen per rapportage, begrip en periode volgens de tabel.

    `nil` wijst de aanwezige nil-feiten aan: die geven geen waarneming, maar ontbreken
    ook niet, zodat een terugval niet naar het volgende concept gaat.

    Een stroom telt alleen over een boekjaar, een stand alleen op een datum. Gelijke feiten
    binnen een rapportage tellen één keer; een verschil binnen een rapportage, of twee
    jaarduren met dezelfde einddatum en een ander begin, maakt de levering ongeldig.
    Tussen rapportages is een verschil een herpresentatie: twee waarnemingen.

    Meerdere regels voor één begrip zijn alternatieven in tabelvolgorde: een volgende regel
    telt alleen als de eerdere voor die periode geen waarneming gaf en geen nil-feit raakte.
    """
    kinds = {source: mapping.kind for mapping in table for source in mapping.sources}
    found: dict[FactKey, TaggedFact] = {}
    nils = set(nil)
    starts: dict[tuple[str | None, str, date], date] = {}
    for fact in facts:
        kind = kinds.get(fact.concept)
        if kind is None or (kind == "stand") != (fact.start is None):
            continue
        if fact.start is not None and (fact.end - fact.start).days + 1 not in _YEAR_DAYS:
            continue
        key = (fact.report_id, fact.concept, fact.start, fact.end)
        known = found.get(key)
        if known is not None:
            if (known.value, known.currency) != (fact.value, fact.currency):
                raise InvalidDeliveryError(
                    f"{fact.where}: {fact.path} heeft twee waarden "
                    f"({known.value} {known.currency} en {fact.value} {fact.currency})"
                )
            continue
        if fact.start is not None:
            other = starts.setdefault((fact.report_id, fact.concept, fact.end), fact.start)
            if other != fact.start:
                raise InvalidDeliveryError(
                    f"{fact.where}: {fact.concept} heeft twee jaarduren tot {fact.end} "
                    f"(vanaf {other} en vanaf {fact.start})"
                )
        found[key] = fact
    periods = sorted(
        {(report_id, start, end) for report_id, _, start, end in found},
        key=lambda period: (period[0] or "", period[2]),
    )
    return tuple(
        observation
        for report_id, start, end in periods
        for observation in _period_observations(table, found, nils, (report_id, start, end))
    )


def _period_observations(
    table: Sequence[TaxonomyMapping],
    found: Mapping[FactKey, TaggedFact],
    nils: set[FactKey],
    period: tuple[str | None, date | None, date],
) -> list[FinancialObservation]:
    """De waarnemingen van één rapportage en periode; per begrip de eerste regel die een
    waarneming geeft of een nil-feit raakt."""
    report_id, start, end = period
    observations: list[FinancialObservation] = []
    decided: set[str] = set()  # begrippen met een waarneming of een geraakt nil-feit
    for mapping in table:
        if mapping.concept in decided:
            continue
        keys = [(report_id, source, start, end) for source in mapping.sources]
        if mapping.combination == "terugval":
            keys = next(([key] for key in keys if key in found or key in nils), [])
        if any(key in nils for key in keys):
            decided.add(mapping.concept)  # een geraakt nil-feit: geen waarde, ook niet als nul
            continue
        observation = _combine(mapping, [found.get(key) for key in keys])
        if observation is not None:
            observations.append(observation)
            decided.add(mapping.concept)
    return observations


def _combine(
    mapping: TaxonomyMapping, parts: list[TaggedFact | None]
) -> FinancialObservation | None:
    present = [part for part in parts if part is not None]
    if not present:
        return None
    if mapping.combination == "som":
        if len(present) != len(parts):
            return None  # een som telt alleen met alle onderdelen
        currencies = {part.currency for part in present}
        if len(currencies) != 1:
            raise InvalidDeliveryError(
                f"{present[0].where}: {mapping.concept} telt bedragen in "
                f"verschillende valuta op ({', '.join(sorted(currencies))})"
            )
        value = sum((part.value for part in present), Decimal(0))
        path = " + ".join(part.path for part in present)
    elif mapping.combination in ("verschil", "aftrek"):
        if parts[0] is None or len({part.currency for part in present}) != 1:
            return None  # een verschil telt alleen vanaf het eerste concept, in één valuta
        if mapping.combination == "verschil" and len(present) != len(parts):
            return None  # een verschil telt alleen met alle concepten
        value = present[0].value - sum((part.value for part in present[1:]), Decimal(0))
        path = " - ".join(part.path for part in present)
    else:
        value, path = present[0].value, present[0].path
    first = present[0]
    return FinancialObservation(
        concept=mapping.concept,
        period_kind="boekjaar",
        provider_key=first.end,
        value=value,
        unit="bedrag",
        currency=first.currency,
        source_path=f"{first.report_id} {path}" if first.report_id is not None else path,
        period_start=first.start,
        report_id=first.report_id,
    )


# Mappingtabel voor de taxonomie IFRS-ESEF (besluit 9, ESEF-proef van 8 november 2026).
# De tabel geldt voor elke onderneming met een ESEF-identifier; een ruimer of ander gebruik
# van een concept is een mappingbesluit per begrip, tot dan vangt F2.9 het op (ESEF telt
# pas als een tweede bron hetzelfde zegt). Uitgaven en lasten staan positief, net als in
# de catalogus; er is geen omrekening. Bewust niet gemapt, met reden uit de proef:
# - `leaseverplichtingen`: zit in de overige financiële verplichtingen.
# - `aandelen_uitstaand`: niet getagd.
# - De netto mutatie van kortlopende schuld
#   (`CashFlowsFromUsedInIncreaseDecreaseInCurrentBorrowings`): `opname_schuld` en
#   `aflossing_schuld` zijn bruto; een netto mutatie is geen opname of aflossing.
# `InterestExpenseOnLeaseLiabilities` telt twee keer: als `leaserente` en als deel van
# `rentelasten_totaal`. `EquityAttributableToOwnersOfParent` telt als `eigen_vermogen` en
# in de afleiding van `minderheidsbelangen`.
# `afschrijvingen_amortisatie` zonder tag komt uit het tekstblok met de kosten naar aard
# (`expense_depreciation`, esef-toelichtingen).
IFRS_ESEF: tuple[TaxonomyMapping, ...] = (
    TaxonomyMapping("netto_omzet", ("ifrs-full:Revenue",), "stroom"),
    TaxonomyMapping("brutomarge", ("ifrs-full:GrossProfit",), "stroom"),
    TaxonomyMapping(
        "bedrijfsresultaat_ifrs", ("ifrs-full:ProfitLossFromOperatingActivities",), "stroom"
    ),
    TaxonomyMapping(
        "afschrijvingen_amortisatie", ("ifrs-full:DepreciationAndAmortisationExpense",), "stroom"
    ),
    TaxonomyMapping(
        "afschrijvingen_amortisatie",
        ("ifrs-full:DepreciationExpense", "ifrs-full:AmortisationExpense"),
        "stroom",
        "som",
    ),
    TaxonomyMapping(
        "aandelengebaseerde_beloning", ("ifrs-full:AdjustmentsForSharebasedPayments",), "stroom"
    ),
    TaxonomyMapping(
        "rentelasten_totaal",
        ("ifrs-full:InterestExpense", "ifrs-full:InterestExpenseOnLeaseLiabilities"),
        "stroom",
        "som",
    ),
    TaxonomyMapping("leaserente", ("ifrs-full:InterestExpenseOnLeaseLiabilities",), "stroom"),
    TaxonomyMapping("rentebaten", ("ifrs-full:RevenueFromInterest",), "stroom"),
    TaxonomyMapping("resultaat_voor_belasting", ("ifrs-full:ProfitLossBeforeTax",), "stroom"),
    TaxonomyMapping("belastinglast", ("ifrs-full:IncomeTaxExpenseContinuingOperations",), "stroom"),
    TaxonomyMapping(
        "nettowinst_gewone_aandeelhouders",
        ("ifrs-full:ProfitLossAttributableToOwnersOfParent",),
        "stroom",
    ),
    TaxonomyMapping(
        "resultaat_beeindigde_activiteiten",
        ("ifrs-full:ProfitLossFromDiscontinuedOperations",),
        "stroom",
    ),
    TaxonomyMapping(
        "operationele_kasstroom", ("ifrs-full:CashFlowsFromUsedInOperatingActivities",), "stroom"
    ),
    TaxonomyMapping(
        "mutatie_werkkapitaal",
        (
            "ifrs-full:CashFlowsFromUsedInOperations",
            "ifrs-full:CashFlowsFromUsedInOperationsBeforeChangesInWorkingCapital",
        ),
        "stroom",
        "verschil",
    ),
    # Bij Ahold dekt deze tag ook immateriële activa: de onderneming gebruikt hem ruimer
    # dan de naam. De mapping blijft; F2.9 bevestigt de waarde tegen een tweede bron.
    TaxonomyMapping(
        "capex_totaal",
        ("ifrs-full:PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities",),
        "stroom",
    ),
    TaxonomyMapping(
        "leasebetalingen",
        ("ifrs-full:PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities",),
        "stroom",
    ),
    TaxonomyMapping(
        "betaald_dividend", ("ifrs-full:DividendsPaidClassifiedAsFinancingActivities",), "stroom"
    ),
    # Netto inkoop: inkoop min de getagde uitgifte. ESEF tagt elk getal van de primaire
    # overzichten, dus een niet-getagde uitgifte is nul (keuze 1 van esef-toelichtingen);
    # restrisico is een uitgifte onder de overige financieringsstromen.
    TaxonomyMapping(
        "inkoop_eigen_aandelen",
        (
            "ifrs-full:PaymentsToAcquireOrRedeemEntitysShares",
            "ifrs-full:ProceedsFromIssuingShares",
            "ifrs-full:ProceedsFromSaleOrIssueOfTreasuryShares",
        ),
        "stroom",
        "aftrek",
    ),
    TaxonomyMapping(
        "opname_schuld",
        ("ifrs-full:ProceedsFromBorrowingsClassifiedAsFinancingActivities",),
        "stroom",
    ),
    TaxonomyMapping(
        "aflossing_schuld",
        ("ifrs-full:RepaymentsOfBorrowingsClassifiedAsFinancingActivities",),
        "stroom",
    ),
    # Kas zonder geblokkeerde kas; rapporteert de onderneming geen verschil, dan de kas.
    TaxonomyMapping(
        "liquide_middelen",
        (
            "ifrs-full:CashAndCashEquivalentsIfDifferentFromStatementOfFinancialPosition",
            "ifrs-full:CashAndCashEquivalents",
        ),
        "stand",
        "terugval",
    ),
    TaxonomyMapping("kortlopende_beleggingen", ("ifrs-full:OtherCurrentFinancialAssets",), "stand"),
    TaxonomyMapping("voorraden", ("ifrs-full:Inventories",), "stand"),
    TaxonomyMapping("handelsvorderingen", ("ifrs-full:TradeAndOtherCurrentReceivables",), "stand"),
    TaxonomyMapping(
        "schulden_aan_leveranciers", ("ifrs-full:TradeAndOtherCurrentPayables",), "stand"
    ),
    TaxonomyMapping("eigen_vermogen", ("ifrs-full:EquityAttributableToOwnersOfParent",), "stand"),
    # Getagd, anders het restant van de balans: passiva min vreemd vermogen min het eigen
    # vermogen van de aandeelhouders, alleen met alle vier.
    TaxonomyMapping("minderheidsbelangen", ("ifrs-full:NoncontrollingInterests",), "stand"),
    TaxonomyMapping(
        "minderheidsbelangen",
        (
            "ifrs-full:EquityAndLiabilities",
            "ifrs-full:NoncurrentLiabilities",
            "ifrs-full:CurrentLiabilities",
            "ifrs-full:EquityAttributableToOwnersOfParent",
        ),
        "stand",
        "verschil",
    ),
)

# Een concept telt alleen uit de IFRS-namespace (welk jaar ook), nooit op het voorvoegsel.
_IFRS_NAMESPACE = re.compile(
    r"https?://xbrl\.ifrs\.org/taxonomy/[0-9]{4}-[0-9]{2}-[0-9]{2}/ifrs-full"
)
_ISO4217_NAMESPACE = "http://www.xbrl.org/2003/iso4217"
# Niet-dimensionaal: geen andere aspecten dan deze.
_CORE_ASPECTS = frozenset({"concept", "entity", "period", "unit"})
_ESEF_SOURCES = frozenset(source for mapping in IFRS_ESEF for source in mapping.sources)


def _esef(payload: object, _: str) -> NormalizedFacts:
    """Financiële waarnemingen uit xBRL-JSON; valuta en eenheid komen alleen uit het feit."""
    if not isinstance(payload, dict):
        raise InvalidDeliveryError("esef: verwacht een xBRL-JSON-object")
    info = _object(payload, "documentInfo", "documentInfo")
    namespaces = _object(info, "namespaces", "documentInfo.namespaces")
    facts = _object(payload, "facts", "facts")
    tagged: list[TaggedFact] = []
    nil: list[FactKey] = []
    for fact_id, raw in facts.items():
        fact = _esef_fact(namespaces, f"facts.{fact_id}", raw)
        if isinstance(fact, TaggedFact):
            tagged.append(fact)
        elif fact is not None:
            nil.append(fact)
    financials = tagged_financials(tagged, IFRS_ESEF, nil)
    depreciation = expense_depreciation(namespaces, facts, financials, nil)
    return NormalizedFacts(
        financials=financials + depreciation + weighted_shares(namespaces, facts)
    )


def _esef_fact(
    namespaces: Mapping[str, object], where: str, raw: object
) -> TaggedFact | FactKey | None:
    """Het feit als het meetelt: niet-dimensionaal en met een gemapt IFRS-concept.

    Een nil-feit geeft alleen zijn sleutel: het is aanwezig, maar geen waarneming.
    """
    if not isinstance(raw, dict):
        raise InvalidDeliveryError(f"{where}: verwacht een object")
    dimensions = _object(raw, "dimensions", f"{where}.dimensions")
    if not _CORE_ASPECTS.issuperset(dimensions):
        return None
    concept = dimensions.get("concept")
    if not isinstance(concept, str):
        raise InvalidDeliveryError(f"{where}.dimensions.concept: verwacht een naam")
    name = _esef_source(namespaces, concept)
    if name is None:
        return None
    period = dimensions.get("period")
    if not isinstance(period, str):
        raise InvalidDeliveryError(f"{where}.dimensions.period: verwacht een periode")
    start, end = _xbrl_period(period, f"{where}.dimensions.period")
    if raw.get("value") is None:
        return (None, name, start, end)  # nil: aanwezig, geen waarneming
    value = _decimal(raw, "value", where)
    if value is None:
        raise InvalidDeliveryError(f"{where}.value: geen getal")
    currency = _xbrl_currency(namespaces, dimensions.get("unit"), f"{where}.dimensions.unit")
    return TaggedFact(None, name, start, end, value, currency, where, f"{concept} {period}")


def esef_rounding(payload_text: str, report_id: str) -> dict[tuple[str, str], Decimal | None]:
    """De halve afrondingseenheid van elk gemapt, niet-dimensionaal feit in een opgeslagen
    ESEF-levering (esef-leidend-3): 0,5 x 10^(-decimals), zonder `decimals` nul, None als ze
    niet te berekenen is. De sleutel is
    (`report_id`, concept en periode zoals in het bronpad van `_esef`); bij twee gelijke
    feiten telt de nauwkeurigste. De levering is al genormaliseerd; een afwijkende vorm geeft
    hier geen fout, alleen geen afronding (nul: exact)."""
    try:
        payload = parse_payload(payload_text)
    except InvalidDeliveryError:
        return {}
    info = payload.get("documentInfo") if isinstance(payload, dict) else None
    namespaces = info.get("namespaces") if isinstance(info, dict) else None
    facts = payload.get("facts") if isinstance(payload, dict) else None
    if not isinstance(namespaces, dict) or not isinstance(facts, dict):
        return {}
    found: dict[tuple[str, str], Decimal | None] = {}
    for raw in facts.values():
        dimensions = raw.get("dimensions") if isinstance(raw, dict) else None
        if not isinstance(dimensions, dict) or not _CORE_ASPECTS.issuperset(dimensions):
            continue
        concept, period = dimensions.get("concept"), dimensions.get("period")
        if not isinstance(concept, str) or not isinstance(period, str):
            continue
        if _esef_source(namespaces, concept) is None:
            continue
        decimals = raw.get("decimals")
        valid = decimals if isinstance(decimals, int) and not isinstance(decimals, bool) else None
        key = (report_id, f"{concept} {period}")
        try:
            distance: Decimal | None = _distance(valid)
        except ArithmeticError:  # decimal: Overflow, bijvoorbeeld decimals -1000001
            distance = None
        known = [d for d in (found.get(key, distance), distance) if d is not None]
        found[key] = min(known, default=None)
    for amount in _expense_amounts(namespaces, facts):  # het bronpad noemt cel en schaal
        found[(report_id, amount.path)] = amount.rounding
    return found


def esef_mapped(namespaces: object, concept: object) -> bool:
    """Het concept staat (op zijn namespace) in de tabel IFRS-ESEF.

    De adapter bewaart zo'n feit ook zonder eenheid in de ruwe levering, zodat de
    normalisatie een geldbedrag zonder geldige eenheid kan afkeuren.
    """
    return (
        isinstance(namespaces, dict)
        and isinstance(concept, str)
        and _esef_source(namespaces, concept) is not None
    )


def esef_text_block(namespaces: object, concept: object) -> bool:
    """Het concept is een tekstblok dat de normalisatie leest: de EPS-toelichting of de
    kosten naar aard. De adapter bewaart alleen deze tekstblokken, ongewijzigd, zodat
    `weighted_shares` en `expense_depreciation` reproduceerbaar zijn."""
    return (
        isinstance(namespaces, dict)
        and isinstance(concept, str)
        and _ifrs_name(namespaces, concept) in (_EPS_BLOCK, _EXPENSES_BLOCK)
    )


def _esef_source(namespaces: Mapping[str, object], concept: str) -> str | None:
    """De naam in de tabel IFRS-ESEF; None voor een ander concept of een andere namespace."""
    name = _ifrs_name(namespaces, concept)
    return name if name in _ESEF_SOURCES else None


def _ifrs_name(namespaces: Mapping[str, object], concept: str) -> str | None:
    """`ifrs-full:<naam>` voor een concept uit de IFRS-namespace; anders None."""
    prefix, _, local = concept.partition(":")
    namespace = namespaces.get(prefix)
    if not isinstance(namespace, str) or not _IFRS_NAMESPACE.fullmatch(namespace):
        return None
    return f"ifrs-full:{local}"


def _xbrl_period(period: str, where: str) -> tuple[date | None, date]:
    """Begin en einde inclusief; het einde van xBRL-JSON (ook een stand) is exclusief."""
    begin, _, end = period.rpartition("/")
    try:
        end_at = datetime.fromisoformat(end)
        begin_at = datetime.fromisoformat(begin) if begin else None
    except ValueError:
        raise InvalidDeliveryError(f"{where}: ongeldige periode {period}") from None
    if begin_at is not None and end_at < begin_at:
        raise InvalidDeliveryError(f"{where}: einde vóór begin in {period}")
    inclusive_end = (end_at - timedelta(microseconds=1)).date()
    return (None if begin_at is None else begin_at.date()), inclusive_end


def _xbrl_currency(namespaces: Mapping[str, object], unit: object, where: str) -> str:
    """De ISO 4217-code van een geldbedrag; elke andere eenheid maakt de levering ongeldig."""
    prefix, _, code = unit.partition(":") if isinstance(unit, str) else ("", "", "")
    if namespaces.get(prefix) == _ISO4217_NAMESPACE and _CURRENCY.fullmatch(code):
        try:
            Currency(code)
        except ValueError:
            pass
        else:
            return code
    raise InvalidDeliveryError(f"{where}: geen geldige ISO 4217-eenheid ({unit})")


# --- Gewogen gemiddeld aantal aandelen uit de EPS-toelichting (esef-gewogen-aandelen) -----
# ESEF tagt het aantal niet los; het staat in de tabel van het tekstblok met de
# EPS-toelichting. Een getal telt alleen als een rekencontrole tegen getagde feiten het
# eenduidig aanwijst: in de kolom van de getagde nettowinst (NI) moet NI / aantal de getagde
# winst per aandeel (EPS) geven, en geen ander paar cellen uit die kolom mag dat ook doen.
# Een onterechte waarde is erger dan een ontbrekende: elke twijfel geeft geen waarneming.

_EPS_BLOCK = "ifrs-full:DisclosureOfEarningsPerShareExplanatory"
_EPS_NI = "ifrs-full:ProfitLossAttributableToOwnersOfParent"
_EPS_FACTS = {
    "gewogen_gemiddeld_aantal_aandelen": "ifrs-full:BasicEarningsLossPerShare",
    "gewogen_gemiddeld_aantal_aandelen_verwaterd": "ifrs-full:DilutedEarningsLossPerShare",
}
_BASIC, _DILUTED = _EPS_FACTS
# Een tekstblok heeft naast de kernaspecten een taal, en geen eenheid.
_TEXT_ASPECTS = _CORE_ASPECTS | {"language"}
_CELL_SCALES = (0, 3, 6)  # macht van tien: eenheden, duizenden, miljoenen
# Min, minteken (U+2212) of kastlijn (U+2013); een voetnootteken achter het getal.
_CELL_NUMBER = re.compile(
    r"(\()?\s*([-\u2212\u2013+])?\s*([0-9][0-9.,]*)\s*(\))?\s*[*\u2020\u2021\u2070\u00b9\u00b2\u00b3\u2074-\u2079]*"
)
_NEGATIVE = frozenset("-\u2212\u2013")
_TIMES = "\N{MULTIPLICATION SIGN}"
_PLAIN = re.compile(r"[0-9]+")
_ENGLISH = re.compile(r"[0-9]{1,3}(?:,[0-9]{3})+(?:\.[0-9]+)?|[0-9]+\.[0-9]+")
_DUTCH = re.compile(r"[0-9]{1,3}(?:\.[0-9]{3})+(?:,[0-9]+)?|[0-9]+,[0-9]+")
_MAX_SPAN = 1000  # colspan en rowspan; rowspan 0 loopt door tot het einde van de tabel


@dataclass(frozen=True, slots=True)
class _Cell:
    """Een tabelcel met getal: de tekst, of er een teken stond, en de lezingen als
    (waarde zonder teken, afrondingsafstand zoals geschreven)."""

    where: str  # blok, tabel, rij en kolom
    text: str
    negative: bool
    readings: tuple[tuple[Decimal, Decimal], ...]


@dataclass(frozen=True, slots=True)
class _Tagged:
    """Een getagd feit dat de controle gebruikt: waarde en `decimals`."""

    value: Decimal
    decimals: int


def weighted_shares(
    namespaces: Mapping[str, object], facts: Mapping[str, object]
) -> tuple[FinancialObservation, ...]:
    """Gewoon en verwaterd gewogen gemiddeld aantal aandelen per boekjaar van deze filing.

    Per boekjaar Y met een niet-dimensionale NI: een NI-cel is een tabelcel waarvan een
    lezing, met schaal 1, 10^3 of 10^6, binnen de afronding van de cel gelijk is aan |NI|; haar
    kolom is een NI-kolom. Een paar (m, n) van twee cellen uit zo'n kolom past bij EPS als
    |m/n - |EPS|| <= 0,5 x 10^-d + (m/n)(r_m + r_n), met m in de schaal van de NI-cel (de
    NI-cel zelf als |NI|), n > 0 zonder teken, d de `decimals` van EPS en r de relatieve
    afronding. Een andere teller m telt alleen mee als 1/2 x |NI| <= m <= 2 x |NI|.
    Passen alleen paren met de NI-cel als teller en geven die één waarde, dan is
    dat het aantal; geven ze bij gewone en verwaterde EPS dezelfde twee waarden, dan is de
    kleinste het gewone (IFRS 33). Anders, of bij een verwaterd aantal kleiner dan het
    gewone, geen waarneming. Een niet afgesloten table, tr, td of th maakt het blok misvormd:
    dan geen waarneming.

    Deze afleiding raakt de getagde feiten nooit: elke fout geeft geen waarneming.
    """
    try:
        return _weighted_shares(namespaces, facts)
    except Exception:  # een fout in het tekstblok raakt de getagde feiten nooit
        return ()


# Getagde feiten per (concept, begin, einde); None is nil, onleesbaar of zonder `decimals`.
type _EpsFacts = dict[tuple[str, date, date], list[_Tagged | None]]


def _weighted_shares(
    namespaces: Mapping[str, object], facts: Mapping[str, object]
) -> tuple[FinancialObservation, ...]:
    tagged, blocks = _eps_inputs(namespaces, facts)
    if not blocks:
        return ()
    columns = [column for where, html in blocks for column in _columns(where, html)]
    found: list[FinancialObservation] = []
    for (name, start, end), entries in sorted(tagged.items(), key=lambda item: item[0][2]):
        if name != _EPS_NI:
            continue
        ni = _one(entries)
        if ni is None or ni.value == 0:
            continue
        counts = {
            key: _eps_fits(columns, ni, eps, eps_concept)
            for key, eps_concept in _EPS_FACTS.items()
            if (eps := _one(tagged.get((eps_concept, start, end), []))) is not None
            and (eps.value > 0) == (ni.value > 0)
            and eps.value != 0
        }
        for key, (value, path) in _decide(counts).items():
            found.append(
                FinancialObservation(
                    concept=key,
                    period_kind="boekjaar",
                    provider_key=end,
                    value=value,
                    unit="aantal",
                    currency=None,
                    source_path=path,
                    period_start=start,
                )
            )
    return tuple(found)


def _eps_inputs(
    namespaces: Mapping[str, object], facts: Mapping[str, object]
) -> tuple[_EpsFacts, list[tuple[str, str]]]:
    """De niet-dimensionale NI- en EPS-feiten over een jaarduur, en de EPS-blokken als
    (bronpad, html)."""
    tagged: _EpsFacts = {}
    blocks: list[tuple[str, str]] = []
    for raw in facts.values():
        dimensions = raw.get("dimensions") if isinstance(raw, dict) else None
        if not isinstance(raw, dict) or not isinstance(dimensions, dict):
            continue
        concept, period = dimensions.get("concept"), dimensions.get("period")
        if not isinstance(concept, str) or not isinstance(period, str):
            continue
        name = _ifrs_name(namespaces, concept)
        if name == _EPS_BLOCK and _TEXT_ASPECTS.issuperset(dimensions):
            if isinstance(value := raw.get("value"), str):
                blocks.append((f"{concept} {period}", value))
        elif name in (_EPS_NI, *_EPS_FACTS.values()) and _CORE_ASPECTS.issuperset(dimensions):
            try:
                start, end = _xbrl_period(period, "")
            except InvalidDeliveryError, TypeError, OverflowError:
                continue
            if start is not None and (end - start).days + 1 in _YEAR_DAYS:
                tagged.setdefault((name, start, end), []).append(_eps_tagged(raw))
    return tagged, blocks


def _eps_tagged(raw: Mapping[str, object]) -> _Tagged | None:
    """Waarde en `decimals`; None bij nil, een onleesbare waarde of zonder `decimals`."""
    decimals = raw.get("decimals")
    if isinstance(decimals, bool) or not isinstance(decimals, int):
        return None
    try:
        value = _decimal(raw, "value", "")
    except InvalidDeliveryError:
        return None
    return None if value is None else _Tagged(value, decimals)


def _one(entries: Sequence[_Tagged | None]) -> _Tagged | None:
    """Het feit als de filing er precies één waarde voor heeft, alle met `decimals`."""
    if not entries or any(entry is None for entry in entries):
        return None
    present = [entry for entry in entries if entry is not None]
    if len({entry.value for entry in present}) != 1:
        return None
    return max(present, key=lambda entry: entry.decimals)


# Per uitkomst: de waarden n uit paren met de NI-cel als teller (met bronpad), en of een paar
# met een andere teller paste.
type _Fits = tuple[dict[Decimal, str], bool]


def _decide(counts: Mapping[str, _Fits]) -> dict[str, tuple[Decimal, str]]:
    """Gewoon en verwaterd volgens keuze 3; een verwaterd aantal is nooit kleiner."""
    clean = {key: values for key, (values, other) in counts.items() if not other and values}
    chosen = {key: next(iter(values.items())) for key, values in clean.items() if len(values) == 1}
    basic, diluted = clean.get(_BASIC), clean.get(_DILUTED)
    if (
        basic is not None
        and diluted is not None
        and len(basic) == 2
        and basic.keys() == diluted.keys()
    ):
        low, high = sorted(basic)
        chosen = {_BASIC: (low, basic[low]), _DILUTED: (high, diluted[high])}
    if _BASIC in chosen and _DILUTED in chosen and chosen[_DILUTED][0] < chosen[_BASIC][0]:
        return {}
    return chosen


def _eps_fits(columns: Sequence[list[_Cell]], ni: _Tagged, eps: _Tagged, eps_concept: str) -> _Fits:
    """De passende paren (m, n) in de NI-kolommen bij één EPS."""
    ni_abs, eps_abs = abs(ni.value), abs(eps.value)
    eps_margin = _HALF.scaleb(-eps.decimals)
    ni_rounding = _HALF.scaleb(-ni.decimals) / ni_abs
    # Een andere teller telt alleen in dit bereik: anders past bijvoorbeeld "4" (miljoen) /
    # "2024" (duizend) binnen de ruime afronding van "4" bij de EPS van Ahold over 2024.
    low, high = ni_abs / 2, ni_abs * 2
    values: dict[Decimal, str] = {}
    other = False
    for cells in columns:
        ni_cells = {
            scale: {index for index, cell in enumerate(cells) if _is_ni(cell, ni_abs, scale)}
            for scale in _CELL_SCALES
        }
        for scale, at_scale in ni_cells.items():
            if not at_scale:
                continue
            for i, top in enumerate(cells):
                numerators = (
                    [(ni_abs, ni_rounding)]
                    if i in at_scale
                    else [
                        (m, e / a)
                        for a, e in top.readings
                        if a > 0 and low <= (m := a.scaleb(scale)) <= high
                    ]
                )
                for j, bottom in enumerate(cells):
                    if i == j or bottom.negative:
                        continue
                    for m, r_m in numerators:
                        for n, r_n, shift in _denominators(bottom):
                            ratio = m / n
                            if abs(ratio - eps_abs) > eps_margin + ratio * (r_m + r_n):
                                continue
                            if i not in at_scale:
                                other = True
                            else:
                                values.setdefault(
                                    _whole(n),
                                    _shares_path(
                                        bottom,
                                        scale=shift,
                                        ni=ni,
                                        n=n,
                                        ratio=ratio,
                                        eps=eps,
                                        eps_concept=eps_concept,
                                    ),
                                )
    return values, other


def _is_ni(cell: _Cell, ni_abs: Decimal, scale: int) -> bool:
    return any(abs(a.scaleb(scale) - ni_abs) <= e.scaleb(scale) for a, e in cell.readings)


def _denominators(cell: _Cell) -> list[tuple[Decimal, Decimal, int]]:
    """Kandidaat-aantallen n > 0 met relatieve afronding en schaal."""
    return [
        (a.scaleb(scale), e / a, scale) for a, e in cell.readings if a > 0 for scale in _CELL_SCALES
    ]


def _whole(value: Decimal) -> Decimal:
    """Een geheel aantal zonder exponent of nullen achter de komma."""
    return value.quantize(Decimal(1)) if value == value.to_integral_value() else value


def _shares_path(  # noqa: PLR0913 — elk deel staat in het bronpad
    cell: _Cell,
    *,
    scale: int,
    ni: _Tagged,
    n: Decimal,
    ratio: Decimal,
    eps: _Tagged,
    eps_concept: str,
) -> str:
    """Blok, cel, schaal en de controle, bijvoorbeeld `... cel "901" x 10^6; 2264000000 /
    901000000 = 2,513 ≈ BasicEarningsLossPerShare 2,51` (met het teken voor maal)."""

    def shown(value: Decimal) -> str:
        return f"{value:f}".replace(".", ",")

    signed = ratio if ni.value > 0 else -ratio
    rounded = signed.quantize(Decimal(1).scaleb(-(max(eps.decimals, 0) + 1)))
    return (
        f'{cell.where} cel "{cell.text}" {_TIMES} 10^{scale}; '
        f"{shown(_whole(ni.value))} / {shown(_whole(n))} = "
        f"{shown(rounded)} ≈ {eps_concept.partition(':')[2]} {shown(eps.value)}"
    )


def _columns(where: str, html: str) -> list[list[_Cell]]:
    """De cellen met getal per tabelkolom van het blok."""
    parser = _TableCells()
    parser.feed(html)
    parser.close()
    columns: dict[tuple[int, int], list[_Cell]] = {}
    for table, row, column, text in parser.cells:
        cell = _read_cell(f"{where} tabel {table} rij {row} kolom {column}", text)
        if cell is not None:
            columns.setdefault((table, column), []).append(cell)
    return list(columns.values())


def _read_cell(where: str, text: str) -> _Cell | None:
    """Een getal met punt of komma als decimaalteken, met of zonder teken, haakjes of
    voetnootteken; beide schrijfwijzen gelden als lezing. Geen getal: None."""
    match = _CELL_NUMBER.fullmatch(text)
    if match is None or (match[1] is None) != (match[4] is None):
        return None
    number = match[3]
    written: set[str] = set()
    if _PLAIN.fullmatch(number):
        written.add(number)
    if _ENGLISH.fullmatch(number):
        written.add(number.replace(",", ""))
    if _DUTCH.fullmatch(number):
        written.add(number.replace(".", "").replace(",", "."))
    if not written:
        return None
    readings = tuple(
        sorted(
            (value, _HALF.scaleb(int(value.as_tuple().exponent)))
            for value in (Decimal(item) for item in written)
        )
    )
    negative = match[1] is not None or match[2] in _NEGATIVE
    return _Cell(where, text, negative, readings)


class _TableCells(HTMLParser):
    """Tekst per tabelcel als (tabel, rij, kolom, tekst), alles vanaf 1; de kolom telt
    `colspan` mee en slaat kolommen over die een `rowspan` uit een eerdere rij bezet; een
    `rowspan` eindigt met zijn rijgroep (`thead`, `tbody`, `tfoot`), zoals in het
    HTML-tabelmodel. Een geneste tabel is een eigen tabel; tekst in `<sup>` (een voetnoot)
    telt niet. Elke table, tr, td en th moet expliciet en in volgorde afgesloten zijn, met tr
    direct in een tabel en td of th direct in een rij; anders `ValueError` (misvormd blok)."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.cells: list[tuple[int, int, int, str]] = []
        self.widths: list[int] = []  # per cel in `cells`: de colspan
        self._structure: list[str] = []  # open table, tr, td en th, binnenste laatst
        self._open: list[list[int]] = []  # per open tabel: nummer, rij, volgende kolom
        self._text: list[list[str] | None] = []  # per open tabel: tekst van de open cel
        self._at: list[tuple[int, int, int]] = []  # per open tabel: plek van de open cel
        self._width: list[int] = []  # per open tabel: colspan van de open cel
        self._spanned: list[dict[int, int]] = []  # per open tabel: kolom -> laatste rij bezet
        self._tables = 0
        self._sup = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "table":
            self._tables += 1
            self._structure.append(tag)
            self._open.append([self._tables, 0, 1])
            self._text.append(None)
            self._at.append((0, 0, 0))
            self._width.append(1)
            self._spanned.append({})
        elif tag == "tr":
            self._expect("table")
            self._structure.append(tag)
            self._open[-1][1] += 1
            self._open[-1][2] = 1
        elif tag in ("td", "th"):
            self._expect("tr")
            self._structure.append(tag)
            table, row, column = self._open[-1]
            spanned = self._spanned[-1]
            while spanned.get(column, 0) >= row:
                column += 1
            values = dict(attrs)
            width = _span(values.get("colspan"), zero=1)
            height = _span(values.get("rowspan"), zero=_MAX_SPAN)
            if height > 1:
                for covered in range(column, column + width):
                    spanned[covered] = row + height - 1
            self._at[-1] = (table, row, column)
            self._width[-1] = width
            self._text[-1] = []
            self._open[-1][2] = column + width
        elif tag in _ROW_GROUPS:
            self._end_row_group()
        elif tag == "sup":
            self._sup += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in ("table", "tr", "td", "th"):
            self._expect(tag)
            self._structure.pop()
        if tag in ("td", "th"):
            text = self._text[-1]
            if text is not None:
                self.cells.append((*self._at[-1], " ".join("".join(text).split())))
                self.widths.append(self._width[-1])
            self._text[-1] = None
        elif tag == "table":
            self._open.pop()
            self._text.pop()
            self._at.pop()
            self._width.pop()
            self._spanned.pop()
        elif tag in _ROW_GROUPS:
            self._end_row_group()
        elif tag == "sup":
            self._sup = max(self._sup - 1, 0)

    def handle_data(self, data: str) -> None:
        if self._open and (text := self._text[-1]) is not None and not self._sup:
            text.append(data)

    def close(self) -> None:
        super().close()
        if self._structure:
            raise ValueError(f"niet afgesloten <{self._structure[-1]}>")

    def _end_row_group(self) -> None:
        """Begin of einde van een rijgroep in de open tabel: geen rowspan reikt erover."""
        if self._structure and self._structure[-1] == "table":
            self._spanned[-1].clear()

    def _expect(self, tag: str) -> None:
        if not self._structure or self._structure[-1] != tag:
            raise ValueError(f"<{tag}> verwacht")


_ROW_GROUPS = frozenset({"thead", "tbody", "tfoot"})


def _span(value: str | None, *, zero: int) -> int:
    """Een colspan of rowspan; onleesbaar telt als 1, 0 als `zero` (HTML: colspan 1, rowspan
    tot het einde van de rijgroep)."""
    if value is None or not _PLAIN.fullmatch(value.strip()):
        return 1
    return min(int(value) or zero, _MAX_SPAN)


# --- Afschrijvingen uit de toelichting kosten naar aard (esef-toelichtingen) -------------
# Zonder getagde afschrijvingen telt de rij "Depreciation and amortization" uit het tekstblok
# met de kosten naar aard: het gepubliceerde totaal (canonieke validatie §3). De kolom en het
# jaar volgen uit de tabelkop, de eenheid ook. Elke twijfel over rij, jaar, eenheid of getal
# geeft geen waarneming; een fout in het tekstblok raakt de getagde feiten nooit.

_EXPENSES_BLOCK = "ifrs-full:DisclosureOfExpensesByNatureExplanatory"
_DEPRECIATION = "afschrijvingen_amortisatie"
_DEPRECIATION_TAGS = frozenset(
    source
    for mapping in IFRS_ESEF
    if mapping.concept == _DEPRECIATION
    for source in mapping.sources
)
_DEPRECIATION_ROW = re.compile(r"depreciation and amorti[sz]ation", re.IGNORECASE)
_YEAR_LABEL = re.compile(r"[0-9]{4}")
_REFERENCE_HEADER = re.compile(r"notes?|refs?|references?", re.IGNORECASE)
_TABLE_DATE = re.compile(
    r"\b(?:[0-9]{4}-[0-9]{2}-[0-9]{2}|"
    r"[0-9]{1,2}[\s/.-]+[a-zA-Z0-9]+[\s,/.-]+[0-9]{4}|"
    r"[a-zA-Z]+\s+[0-9]{1,2},?\s+[0-9]{4})\b"
)
# De eenheid uit de tabelkop: "€ million", "EUR thousands", "€m" of "in millions of euros".
_UNIT = re.compile(
    r"\(?\s*(?:in\s+)?(?:(?P<currency>\S+?)\s*(?P<scale>[a-z']+)|"
    r"(?P<scale_of>[a-z']+)\s+of\s+(?P<currency_of>\S+?))\s*\)?",
    re.IGNORECASE,
)
_UNIT_SCALES = {
    "thousand": 3,
    "thousands": 3,
    "'000": 3,
    "k": 3,
    "million": 6,
    "millions": 6,
    "mln": 6,
    "m": 6,
    "billion": 9,
    "billions": 9,
    "bn": 9,
}
_UNIT_CURRENCIES = {"€": "EUR", "euro": "EUR", "euros": "EUR", "£": "GBP"}


@dataclass(frozen=True, slots=True)
class _BlockAmount:
    """Een bedrag uit een tabel in een tekstblok, met bronpad en halve afrondingseenheid."""

    start: date
    end: date
    value: Decimal
    currency: str
    path: str
    rounding: Decimal


def expense_depreciation(
    namespaces: Mapping[str, object],
    facts: Mapping[str, object],
    tagged: Sequence[FinancialObservation],
    nil: Iterable[FactKey],
) -> tuple[FinancialObservation, ...]:
    """`afschrijvingen_amortisatie` per boekjaar uit het tekstblok, alleen voor een boekjaar
    zonder getagde afschrijvingen (`tagged`) en zonder nil-feit van een afschrijvingstag.

    De waarde is het bedrag zonder teken: de catalogus houdt positief als last.
    """
    taken = {(o.period_start, o.provider_key) for o in tagged if o.concept == _DEPRECIATION}
    taken |= {(start, end) for _, name, start, end in nil if name in _DEPRECIATION_TAGS}
    return tuple(
        FinancialObservation(
            concept=_DEPRECIATION,
            period_kind="boekjaar",
            provider_key=amount.end,
            value=amount.value,
            unit="bedrag",
            currency=amount.currency,
            source_path=amount.path,
            period_start=amount.start,
        )
        for amount in _expense_amounts(namespaces, facts)
        if (amount.start, amount.end) not in taken
    )


def _expense_amounts(
    namespaces: Mapping[str, object], facts: Mapping[str, object]
) -> list[_BlockAmount]:
    """De afschrijvingen per boekjaar uit alle blokken; twee verschillende bedragen voor één
    boekjaar geven geen bedrag. Een fout in een blok geeft geen bedrag."""
    try:
        periods, blocks = _expense_inputs(namespaces, facts)
        found: dict[tuple[date, date], list[_BlockAmount]] = {}
        for where, language, start, end, html in blocks:
            for amount in _block_depreciation(where, language, (start, end), periods, html):
                found.setdefault((amount.start, amount.end), []).append(amount)
    except Exception:  # een fout in het tekstblok raakt de getagde feiten nooit
        return []
    return [
        amounts[0]
        for amounts in found.values()
        if len({(a.value, a.currency) for a in amounts}) == 1
    ]


type _Period = tuple[date, date]


def _expense_inputs(
    namespaces: Mapping[str, object], facts: Mapping[str, object]
) -> tuple[set[_Period], list[tuple[str, str | None, date, date, str]]]:
    """De jaarduren van de niet-dimensionale feiten, en de blokken over een jaarduur als
    (bronpad, taal, begin, einde, html)."""
    periods: set[_Period] = set()
    blocks: list[tuple[str, str | None, date, date, str]] = []
    for raw in facts.values():
        dimensions = raw.get("dimensions") if isinstance(raw, dict) else None
        if not isinstance(raw, dict) or not isinstance(dimensions, dict):
            continue
        concept, period = dimensions.get("concept"), dimensions.get("period")
        if not isinstance(concept, str) or not isinstance(period, str):
            continue
        try:
            start, end = _xbrl_period(period, "")
        except InvalidDeliveryError, TypeError, OverflowError:
            continue
        if start is None or (end - start).days + 1 not in _YEAR_DAYS:
            continue
        if _ifrs_name(namespaces, concept) == _EXPENSES_BLOCK:
            language, html = dimensions.get("language"), raw.get("value")
            if _TEXT_ASPECTS.issuperset(dimensions) and isinstance(html, str):
                kind = language if isinstance(language, str) else None
                blocks.append((f"{concept} {period}", kind, start, end, html))
        elif _CORE_ASPECTS.issuperset(dimensions):
            periods.add((start, end))
    return periods, blocks


def _block_depreciation(
    where: str, language: str | None, period: _Period, periods: set[_Period], html: str
) -> list[_BlockAmount]:
    """De bedragen van de ene rij afschrijvingen in het blok, per jaarkolom van de jaarkop
    erboven (`_year_header`)."""
    parser = _TableCells()
    parser.feed(html)
    parser.close()
    rows: dict[tuple[int, int], list[tuple[int, int, str]]] = {}
    for (table, row, column, text), width in zip(parser.cells, parser.widths, strict=True):
        rows.setdefault((table, row), []).append((column, width, text))
    matches = [
        at for at, cells in rows.items() if any(_DEPRECIATION_ROW.fullmatch(c[2]) for c in cells)
    ]
    if len(matches) != 1:
        return []
    table, row = matches[0]
    above = sorted(r for t, r in rows if t == table and r < row)
    found = _year_header([rows[table, r] for r in above], period, periods)
    if found is None:
        return []
    header, labels = found
    units = {
        unit
        for r in above[: header + 1]
        for cell in rows[table, r]
        if (unit := _unit(cell[2])) is not None
    }
    if len(units) != 1:
        return []
    (currency, scale), english = units.pop(), _english(language)
    amounts: list[_BlockAmount] = []
    for column, width, at in labels:
        cells = [
            (c, text)
            for c, w, text in rows[table, row]
            if column <= c and c + w <= column + width and text
        ]
        if len(cells) != 1:
            continue
        (cell_column, text), amount = cells[0], _amount(cells[0][1], english)
        if amount is None:
            continue
        number, half = amount
        amounts.append(
            _BlockAmount(
                start=at[0],
                end=at[1],
                value=_whole(abs(number).scaleb(scale)),
                currency=currency,
                path=(
                    f'{where} tabel {table} rij {row} kolom {cell_column} cel "{text}" '
                    f"{_TIMES} 10^{scale}"
                ),
                rounding=half.scaleb(scale),
            )
        )
    return amounts


type _Label = tuple[int, int, _Period]  # kolom, breedte en boekjaar van een jaarkop


def _year_header(
    above: Sequence[list[tuple[int, int, str]]], period: _Period, periods: set[_Period]
) -> tuple[int, list[_Label]] | None:
    """De jaarkop boven de rij: (index in `above`, kolommen met hun boekjaar).

    Een rij is een jaarkop als elke gevulde cel een jaarlabel, verwijzing of eenheid is, met
    opeenvolgende jaren zonder dubbele; een rij met een rijlabel, zoals een kostenpost met
    bedragen van vier cijfers, is geen jaarkop. Noemen twee jaarkoppen andere jaren per
    kolom, dan is het jaar niet eenduidig: None, net als zonder kop. De boekjaren volgen
    uit `_label_periods`.
    """
    headers: list[tuple[int, list[tuple[int, int, int]]]] = []
    for index, cells in enumerate(above):
        filled = [cell for cell in cells if cell[2]]
        years = [cell for cell in filled if _YEAR_LABEL.fullmatch(cell[2])]
        if not years or any(
            cell not in years
            and _unit(cell[2]) is None
            and _REFERENCE_HEADER.fullmatch(cell[2]) is None
            for cell in filled
        ):
            continue
        year_numbers = sorted(int(text) for _, _, text in years)
        if year_numbers == list(range(year_numbers[0], year_numbers[0] + len(year_numbers))):
            headers.append((index, [(c, w, int(text)) for c, w, text in years]))
    if not headers or any(other != headers[-1][1] for _, other in headers):
        return None
    index, labels = headers[-1]
    dates: dict[int, set[date]] = {label: set() for _, _, label in labels}
    for cells in above:
        for column, width, text in cells:
            for written in _TABLE_DATE.findall(text):
                explicit = _table_date(written)
                targets = [label for c, w, label in labels if c < column + width and column < c + w]
                if not targets:
                    if len(labels) != 1:
                        return None
                    targets = [labels[0][2]]
                for label in targets:
                    dates[label].add(explicit)
    found = _label_periods([label for _, _, label in labels], period, periods, dates)
    if found is None:
        return None
    return index, [(c, w, found[label]) for c, w, label in labels if label in found]


def _label_periods(
    labels: Sequence[int], period: _Period, periods: set[_Period], dates: Mapping[int, set[date]]
) -> dict[int, _Period] | None:
    """Koppel de hele kop aan aansluitende bekende boekjaren, consequent gelabeld naar hun
    begin- of eindjaar. Expliciete kolomdatums moeten bij begin of einde passen.

    Een volledige reeks gaat voor een onvolledige. Alleen bij de blokperiode als anker mag
    een onbekende oudere jaarduur ontbreken. Twee verschillende passende koppelingen zijn
    ambigu: geen waarde. Het hoogste label alleen bewijst dus geen koppeling aan het blok.
    """
    known = {p for p in periods | {period} if p[1] <= period[1]}
    candidates: list[dict[int, _Period]] = []
    for anchor in known:
        for boundary in (0, 1):
            found: dict[int, _Period] = {}
            at: _Period | None = anchor
            for label in sorted(labels, reverse=True):
                if at is None:
                    break
                if at[boundary].year != label or not dates[label].issubset(at):
                    found = {}
                    break
                found[label] = at
                if label == min(labels):
                    break
                prior = [p for p in known if p[1] == at[0] - timedelta(days=1)]
                if len(prior) > 1:
                    found = {}
                    break
                at = prior[0] if prior else None
            if found and (len(found) == len(labels) or anchor == period):
                candidates.append(found)
    complete = [candidate for candidate in candidates if len(candidate) == len(labels)]
    matches = complete or candidates
    if not matches or any(candidate != matches[0] for candidate in matches):
        return None
    return matches[0]


def _table_date(written: str) -> date:
    """ISO of een Engelse tabeldatum; een onleesbare/ambigue datum verwerpt het blok."""
    for pattern in ("%Y-%m-%d", "%d %B %Y", "%d %b %Y", "%B %d %Y", "%b %d %Y"):
        try:
            return datetime.strptime(written.replace(",", ""), pattern).date()
        except ValueError:
            pass
    raise ValueError(f"onleesbare tabeldatum: {written}")


def _unit(text: str) -> tuple[str, int] | None:
    """Valuta en macht van tien uit een kopcel als "€ million"; anders None."""
    match = _UNIT.fullmatch(text)
    if match is None:
        return None
    code = match["currency"] or match["currency_of"]
    scale = _UNIT_SCALES.get((match["scale"] or match["scale_of"]).lower())
    currency = _UNIT_CURRENCIES.get(code.lower(), code.upper())
    if scale is None or not _CURRENCY.fullmatch(currency):
        return None
    try:
        Currency(currency)
    except ValueError:
        return None
    return currency, scale


def _english(language: str | None) -> bool | None:
    """Engels: komma scheidt duizendtallen; een andere taal: punt; onbekend: None."""
    if language is None:
        return None
    return language.lower().partition("-")[0] == "en"


def _amount(text: str, english: bool | None) -> tuple[Decimal, Decimal] | None:
    """Het getal van een cel met teken (haakjes of min is negatief) en halve
    afrondingseenheid, in de schrijfwijze van de taal; onbekende taal: alleen een eenduidig
    getal. Geen getal of twee lezingen: None."""
    match = _CELL_NUMBER.fullmatch(text)
    if match is None or (match[1] is None) != (match[4] is None):
        return None
    number = match[3]
    written: set[str] = set()
    if _PLAIN.fullmatch(number):
        written.add(number)
    if english is not False and _ENGLISH.fullmatch(number):
        written.add(number.replace(",", ""))
    if english is not True and _DUTCH.fullmatch(number):
        written.add(number.replace(".", "").replace(",", "."))
    if len(written) != 1:
        return None
    value = Decimal(written.pop())
    half = _HALF.scaleb(int(value.as_tuple().exponent))
    negative = match[1] is not None or match[2] in _NEGATIVE
    return (-value if negative else value), half


# --- Rekencontrole op een opgeslagen filing (esef-leidend-1) -----------------------------
# Leest de opgeslagen ruwe levering opnieuw, los van de normalisatie: een fout in een
# controlefeit is een controle-uitkomst, nooit een ongeldige levering of een exception.

_CHECK_FACTS = {
    "ifrs-full:Revenue": "omzet",
    "ifrs-full:CostOfSales": "kostprijs",
    "ifrs-full:GrossProfit": "brutomarge",
}
_HALF = Decimal("0.5")


@dataclass(frozen=True, slots=True)
class _CheckFact:
    role: str
    path: str
    value: Decimal | None  # None: nil
    decimals: int | None  # None: oneindige precisie (xBRL-JSON zonder `decimals`)
    error: str | None
    period_error: bool = False  # de periode is onleesbaar; de groep geeft altijd een uitkomst


# Entiteit, begin, einde (beide inclusief) en valuta.
type _CheckKey = tuple[str, date, date, str]


def gross_profit_checks(payload_text: str, report_id: str) -> tuple[FilingCheck, ...]:
    """Per jaarperiode en valuta van deze filing: `Revenue - CostOfSales = GrossProfit`.

    Alleen niet-dimensionale feiten uit de IFRS-namespace, met een jaarperiode en een
    ISO 4217-eenheid, tellen als vergelijkbaar; ze worden gegroepeerd per entiteit, periode
    en valuta. Elke groep met omzet of brutomarge geeft één uitkomst. De afrondingsafstand
    van een feit met `decimals = d` is 0,5 x 10^(-d), zonder `decimals` nul (xBRL-JSON
    2021); het verschil mag hoogstens de som van de drie afstanden zijn. Een ontbrekend of
    nil-feit geeft `niet uitvoerbaar`; een onleesbare waarde, precisie of periode, of een
    berekening die de waarden niet aankan, geeft `fout` met vindplaats, alleen voor die groep.
    Een onleesbare levering geeft geen uitkomsten.
    """
    try:
        payload = parse_payload(payload_text)
    except InvalidDeliveryError:
        return ()
    info = payload.get("documentInfo") if isinstance(payload, dict) else None
    namespaces = info.get("namespaces") if isinstance(info, dict) else None
    facts = payload.get("facts") if isinstance(payload, dict) else None
    if not isinstance(namespaces, dict) or not isinstance(facts, dict):
        return ()
    groups: dict[_CheckKey, list[_CheckFact]] = {}
    for fact_id, raw in facts.items():
        found = _check_fact(namespaces, report_id, f"facts.{fact_id}", raw)
        if found is not None:
            key, fact = found
            groups.setdefault(key, []).append(fact)
    return tuple(
        _gross_profit(report_id, key, groups[key])
        for key in sorted(groups)
        if any(fact.role != "kostprijs" or fact.period_error for fact in groups[key])
    )


def _check_fact(
    namespaces: Mapping[str, object], report_id: str, where: str, raw: object
) -> tuple[_CheckKey, _CheckFact] | None:
    """Het feit met zijn groep als het vergelijkbaar is; anders None."""
    dimensions = raw.get("dimensions") if isinstance(raw, dict) else None
    if not isinstance(raw, dict) or not isinstance(dimensions, dict):
        return None
    concept, period = dimensions.get("concept"), dimensions.get("period")
    entity, unit = dimensions.get("entity"), dimensions.get("unit")
    if not (
        _CORE_ASPECTS.issuperset(dimensions)
        and isinstance(concept, str)
        and isinstance(period, str)
        and isinstance(entity, str)
    ):
        return None
    prefix, _, local = concept.partition(":")
    namespace = namespaces.get(prefix)
    role = _CHECK_FACTS.get(f"ifrs-full:{local}")
    if role is None or not isinstance(namespace, str) or not _IFRS_NAMESPACE.fullmatch(namespace):
        return None
    try:
        currency = _xbrl_currency(namespaces, unit, where)
    except InvalidDeliveryError:
        return None
    dates = _check_period(period, where)
    if dates is None:
        return None
    start, end, error = dates
    path = f"{report_id} {concept} {period}"
    period_error = error is not None
    value: Decimal | None = None
    if raw.get("value") is not None:
        try:
            value = _decimal(raw, "value", where)
        except InvalidDeliveryError as failure:
            error = error or str(failure)
        else:
            if value is None:
                error = error or f"{where}.value: geen getal"
    decimals = raw.get("decimals")
    if decimals is not None and (isinstance(decimals, bool) or not isinstance(decimals, int)):
        error = error or f"{where}.decimals: ongeldige precisie {decimals!r}"
        decimals = None
    fact = _CheckFact(
        _CHECK_FACTS[f"ifrs-full:{local}"], path, value, decimals, error, period_error
    )
    return (entity, start, end, currency), fact


def _check_period(period: str, where: str) -> tuple[date, date, str | None] | None:
    """Begin en einde (inclusief) van een jaarperiode voor de controle, of van een periode
    die de controle niet kan lezen, met foutreden; None voor een stand, een andere periode of
    tekst die geen periode is.

    Een periode met en zonder tijdzone of buiten het datumbereik (TypeError, OverflowError in
    `_xbrl_period`) hoort zonder tijdzone bij haar jaar; lukt ook dat niet, dan gelden de
    datums zoals geschreven. Zo maakt zo'n feit alleen zijn eigen groep `fout`.
    """
    try:
        start, end = _xbrl_period(period, where)
    except InvalidDeliveryError:
        return None
    except TypeError, OverflowError:
        pass
    else:
        if start is None or (end - start).days + 1 not in _YEAR_DAYS:
            return None
        return start, end, None
    begin, _, finish = period.rpartition("/")
    if not begin:
        return None
    error = f"{where}.dimensions.period: onleesbare periode {period}"
    begin_at, end_at = (datetime.fromisoformat(p).replace(tzinfo=None) for p in (begin, finish))
    try:
        start, end = _xbrl_period(f"{begin_at.isoformat()}/{end_at.isoformat()}", where)
    except InvalidDeliveryError, OverflowError:
        return begin_at.date(), end_at.date(), error
    return (begin_at.date() if start is None else start), end, error


def _gross_profit(report_id: str, key: _CheckKey, facts: list[_CheckFact]) -> FilingCheck:
    _, start, end, currency = key

    def check(outcome: CheckOutcome, reason: str, paths: Iterable[str]) -> FilingCheck:
        return FilingCheck(report_id, start, end, currency, outcome, reason, tuple(paths))

    errors = [fact for fact in facts if fact.error is not None]
    if errors:
        return check("fout", "; ".join(str(f.error) for f in errors), (f.path for f in errors))
    chosen: dict[str, tuple[Decimal, Decimal, str]] = {}  # waarde, afstand, bronpad
    try:
        for role in ("omzet", "kostprijs", "brutomarge"):
            same = [fact for fact in facts if fact.role == role]
            present = [(fact.value, fact) for fact in same if fact.value is not None]
            values = {value for value, _ in present}
            if len(values) > 1:
                shown = ", ".join(str(value) for value in sorted(values))
                return check("fout", f"{role} heeft twee waarden ({shown})", (f.path for f in same))
            if not present:
                missing = "is nil" if same else "ontbreekt"
                return check("niet uitvoerbaar", f"{role} {missing}", (f.path for f in facts))
            # Dezelfde waarde met verschillende precisie: de nauwkeurigste telt.
            value, fact = min(present, key=lambda item: _distance(item[1].decimals))
            chosen[role] = (value, _distance(fact.decimals), fact.path)
        (revenue, *_), (cost, *_), (gross, *_) = chosen.values()
        difference = revenue - cost - gross
        tolerance = sum((distance for _, distance, _ in chosen.values()), Decimal(0))
    except ArithmeticError as failure:  # decimal: Overflow of InvalidOperation
        return check(
            "fout",
            f"berekening niet uitvoerbaar met deze waarden en precisie ({type(failure).__name__})",
            (f.path for f in facts),
        )
    outcome: CheckOutcome = "geslaagd" if abs(difference) <= tolerance else "mislukt"
    return FilingCheck(
        report_id,
        start,
        end,
        currency,
        outcome,
        f"omzet {revenue} - kostprijs {cost} - brutomarge {gross} = {difference}, "
        f"tolerantie {tolerance}",
        tuple(path for _, _, path in chosen.values()),
        difference,
        tolerance,
    )


def _distance(decimals: int | None) -> Decimal:
    """De afrondingsafstand van één feit: 0,5 x 10^(-decimals), zonder decimals nul."""
    return Decimal(0) if decimals is None else _HALF.scaleb(-decimals)
