"""Normalisatie van een opgeslagen EODHD-levering naar feiten; pure functies.

Getallen worden direct als decimaal gelezen, nooit via float; leeg (`null` of `""`) blijft
leeg. Een afwijkende vorm is een `InvalidDeliveryError` met de plek in de levering.
"""

import json
import re
from collections.abc import Callable, Mapping
from datetime import date
from decimal import Decimal, InvalidOperation

from aimm.evidence.contracts import (
    CapitalAction,
    Dataset,
    FinancialObservation,
    FinancialPeriodKind,
    InvalidDeliveryError,
    NormalizedFacts,
    PriceObservation,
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


def normalize(dataset: Dataset, payload_text: str, listing_currency: str) -> NormalizedFacts:
    """Feiten uit de opgeslagen payload."""
    payload = parse_payload(payload_text)
    normalizers: dict[Dataset, Callable[[object, str], NormalizedFacts]] = {
        "eod": _eod,
        "div": _dividends,
        "splits": _splits,
        "fundamentals": _fundamentals,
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
# - `opname_aflossing_schuld_bruto`: `netBorrowings` is netto.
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
