"""Normalisatie van een opgeslagen levering (EODHD of een rapportage) naar feiten; pure
functies.

Getallen worden direct als decimaal gelezen, nooit via float; leeg (`null` of `""`) blijft
leeg. Een afwijkende vorm is een `InvalidDeliveryError` met de plek in de levering.
"""

import json
import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from typing import Literal

from iso4217 import Currency

from aimm.evidence.contracts import (
    SEC_YEAR_DAYS,
    CapitalAction,
    CheckOutcome,
    DeliveryExtract,
    EodhdDataset,
    EsefDebt,
    FilingCheck,
    FinancialObservation,
    FinancialPeriodKind,
    FiscalPeriod,
    InvalidDeliveryError,
    NormalizedFacts,
    PriceObservation,
    ReportDataset,
    SecFact,
    SecFilings,
    SnapshotSource,
    quote_subunit,
)
from aimm.normalization.payload import parse_esef_payload, parse_payload

_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_CURRENCY = re.compile(r"[A-Z]{3}")


def normalize(
    dataset: EodhdDataset | ReportDataset,
    payload_text: str,
    listing_currency: str,
    quote_unit: Decimal = Decimal(1),
) -> NormalizedFacts:
    """Feiten uit de opgeslagen payload. Een wisselkoers heeft de vorm van een koersreeks;
    `listing_currency` is dan de valuta waarin de koers luidt."""
    payload = parse_payload(payload_text)
    if dataset == "div":
        return _dividends(payload, listing_currency, quote_unit)
    normalizers: dict[EodhdDataset | ReportDataset, Callable[[object, str], NormalizedFacts]] = {
        "eod": _eod,
        "wisselkoers": _eod,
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


def _dividends(payload: object, listing_currency: str, quote_unit: Decimal) -> NormalizedFacts:
    # Een lege lijst bij een geldig verzoek (vaste from-datum) betekent geen dividend sinds
    # die datum, net als bij splitsingen (besluit Erwin, canonical-validatie §3).
    actions: list[CapitalAction] = []
    for index, row in enumerate(_rows(payload, "div", allow_empty=True)):
        where = f"div[{index}]"
        amount = _decimal(row, "unadjustedValue", where)
        currency = row.get("currency")
        subunit = quote_subunit(currency) if isinstance(currency, str) else None
        if currency is None or currency == "":
            # Geen valuta in de levering: die van de notering in haar koerseenheid (een
            # pence-notering levert pence), nooit een standaardwaarde.
            currency = listing_currency
            amount = None if amount is None else amount * quote_unit
        elif subunit is not None:
            currency, factor = subunit
            amount = None if amount is None else amount * factor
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
                amount=amount,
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
        # Ook zonder verhouding blijft de ex-datum een breuk in de reeks.
        numerator = denominator = None
        if len(parts) == 2:
            terms = {"numerator": parts[0], "denominator": parts[1]}
            try:
                numerator = _decimal(terms, "numerator", where)
                denominator = _decimal(terms, "denominator", where)
            except InvalidDeliveryError:
                numerator = denominator = None
            if numerator is None or denominator is None or numerator <= 0 or denominator <= 0:
                numerator = denominator = None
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
# - `bruto_schuld_zonder_leases`: geen veld; de volledigheidscontrole leidt het af uit
#   `bruto_schuld_totaal` (`shortLongTermDebtTotal`, inclusief leases) min
#   `leaseverplichtingen` van dezelfde levering. Geen mapping van `shortTermDebt`.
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
    ("bruto_schuld_totaal", "Balance_Sheet", "shortLongTermDebtTotal", 1),
    ("voorraden", "Balance_Sheet", "inventory", 1),
    ("handelsvorderingen", "Balance_Sheet", "netReceivables", 1),
    ("schulden_aan_leveranciers", "Balance_Sheet", "accountsPayable", 1),
    ("eigen_vermogen", "Balance_Sheet", "totalStockholderEquity", 1),
)
# `bruto_schuld_totaal` staat ook per kwartaal in de feiten (spec 33, normalisatieversie 4):
# alleen de openingsdatum gebruikt die. Een kwartaalsleutel koppelt nooit aan een boekjaar, dus
# de jaareinden en de afleiding van `bruto_schuld_zonder_leases` lezen alleen de jaarsectie.
# Een onleesbare kwartaalwaarde ervan (zoals "N/A") of een zonder bruikbare rijvaluta
# ontbreekt: de levering bleef daarvoor geldig, en de opening valt dan terug op het
# boekjaareinde (`quarter_balance_keys` houdt de sleutel wel).
TTM_CONCEPTS = (
    "netto_omzet",
    "bedrijfsresultaat_ifrs",
    "afschrijvingen_amortisatie",
    "capex_totaal",
    "aandelengebaseerde_beloning",
)
# De TTM-omzet een jaar eerder (aannames in beeld): de groei over de laatste twaalf maanden.
# Ze staat op de einddatum van haar vier kwartalen en telt in geen analyse.
PRIOR_TTM_CONCEPT = "netto_omzet"
_QUARTER_OPTIONAL = frozenset({"bruto_schuld_totaal", "kortlopende_beleggingen", *TTM_CONCEPTS})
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
    `currency_symbol` van de rij."""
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
                optional = kind == "kwartaal" and concept in _QUARTER_OPTIONAL
                found += _amount(
                    (concept, section_name, field, factor),
                    row,
                    (kind, provider_key, row_where),
                    optional=optional,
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


def _quarter_start(row: Mapping[str, object], key: date) -> date | None:
    # De kwartaalsleutel alleen bewijst geen begin en onderscheidt een kwartaal niet van YTD.
    for first, last in (
        ("periodStart", "periodEnd"),
        ("period_start", "period_end"),
        ("startDate", "endDate"),
    ):
        begin, end = row.get(first), row.get(last)
        if isinstance(begin, str) and end == key.isoformat():
            try:
                start = date.fromisoformat(begin)
            except ValueError:
                return None
            return start if start < key else None
    return None


def _amount(
    mapping: tuple[str, str, str, int],
    row: Mapping[str, object],
    place: tuple[FinancialPeriodKind, date, str],
    *,
    optional: bool,
) -> list[FinancialObservation]:
    """De waarneming van één veld van een rij (`place`: soort, sleutel en vindplaats), of geen;
    `optional`: een onleesbaar getal geeft geen waarneming in plaats van een ongeldige levering."""
    concept, _, field, factor = mapping
    kind, provider_key, row_where = place
    currency = _row_currency(row)
    if currency is None:
        return []
    try:
        value = _decimal(row, field, row_where)
        if value is None:
            return []
    except InvalidDeliveryError:
        if optional:
            return []
        raise
    path = f"{row_where}.{field}"
    if concept == "bruto_schuld_totaal":
        # Alleen een exacte aansluiting op de leningen bewijst dat de leases nog ontbreken.
        long_term, short_term, lease = _debt_parts(row, row_where)
        if (
            value > 0
            and long_term is not None
            and long_term >= 0
            and short_term is not None
            and short_term >= 0
            and lease is not None
            and lease > 0
            and value == long_term + short_term
        ):
            path += (
                f" {value} (longTermDebt {long_term} + shortLongTermDebt {short_term})"
                f" + capitalLeaseObligations {lease}"
            )
            value += lease
    return [
        FinancialObservation(
            concept=concept,
            period_kind=kind,
            provider_key=provider_key,
            value=value if factor == 1 else Decimal(0) - value,
            unit="bedrag",
            currency=currency,
            source_path=path,
            period_start=_quarter_start(row, provider_key)
            if kind == "kwartaal" and concept in TTM_CONCEPTS
            else None,
        )
    ]


def quarter_balance_keys(payload_text: str) -> tuple[date, ...]:
    """De sleutels van `Financials.Balance_Sheet.quarterly` in een fundamentals-levering, ook
    van rijen zonder genormaliseerde post (spec 33: de nieuwste kwartaalbalans bepaalt de
    openingsdatum). Een onleesbare levering of sleutel geeft niets."""
    try:
        payload = parse_payload(payload_text)
    except InvalidDeliveryError:
        return ()
    financials = payload.get("Financials") if isinstance(payload, dict) else None
    sheet = financials.get("Balance_Sheet") if isinstance(financials, dict) else None
    quarterly = sheet.get("quarterly") if isinstance(sheet, dict) else None
    if not isinstance(quarterly, dict):
        return ()
    keys: list[date] = []
    for key, row in quarterly.items():
        if isinstance(row, dict) and _DATE.fullmatch(key):
            try:
                keys.append(date.fromisoformat(key))
            except ValueError:
                continue
    return tuple(sorted(keys))


def quarter_filing_dates(payload_text: str) -> dict[date, date]:
    """Per kwartaalsleutel van `Financials` in een fundamentals-levering de vroegste
    `filing_date` die een rij noemt: het publicatiesignaal voor de zoekrun, ook bij een rij
    zonder bruikbare post. Een onleesbare levering, sleutel of datum geeft niets."""
    try:
        payload = parse_payload(payload_text)
    except InvalidDeliveryError:
        return {}
    financials = payload.get("Financials") if isinstance(payload, dict) else None
    found: dict[date, date] = {}
    for statement in financials.values() if isinstance(financials, dict) else ():
        quarterly = statement.get("quarterly") if isinstance(statement, dict) else None
        for key, row in quarterly.items() if isinstance(quarterly, dict) else ():
            filed = row.get("filing_date") if isinstance(row, dict) else None
            if not (_DATE.fullmatch(key) and isinstance(filed, str) and _DATE.fullmatch(filed)):
                continue
            try:
                day, published = date.fromisoformat(key), date.fromisoformat(filed)
            except ValueError:
                continue
            found[day] = min(published, found.get(day, published))
    return found


def sec_extract(payload_text: str) -> DeliveryExtract:
    """Lees de jaar- en kwartaalfeiten uit dezelfde SEC-levering."""
    return DeliveryExtract(
        sec_filings=sec_filings(payload_text), sec_quarters=sec_filings(payload_text, "10-Q")
    )


def delivery_extract(dataset: str, payload_text: str, report_id: str | None) -> DeliveryExtract:
    """Wat leesroutes uit een levering van fundamentals, ESEF of SEC nodig hebben
    (`DeliveryExtract`); een andere dataset of een onleesbare levering geeft (deels) leeg,
    zoals de afzonderlijke afleidingen. `report_id` is de rapportage van een ESEF-levering."""
    if dataset == "fundamentals":
        try:
            payload = parse_payload(payload_text)
        except InvalidDeliveryError:
            payload = None
        general = payload.get("General") if isinstance(payload, dict) else None
        general = general if isinstance(general, dict) else {}
        address = general.get("AddressData")
        cik = str(general.get("CIK"))
        return DeliveryExtract(
            country=_text(address.get("Country")) if isinstance(address, dict) else None,
            sector=_text(general.get("Sector")),
            industry=_text(general.get("Industry")),
            cik=cik.zfill(10) if re.fullmatch(r"[0-9]{1,10}", cik) and int(cik) else None,
            model_scope_reason=model_scope_reason(payload),
            year_currencies=eodhd_year_currencies(payload_text),
            debt_parts=debt_parts(payload_text),
            quarter_balance_keys=quarter_balance_keys(payload_text),
            quarter_filing_dates=quarter_filing_dates(payload_text),
        )
    if dataset == "esef":
        report = report_id or "?"
        return DeliveryExtract(
            calculation_currencies=calculation_currencies(payload_text),
            checks=gross_profit_checks(payload_text, report),
            esef_debt=esef_debt_parts(payload_text, report),
            contract_signals=esef_contract_signals(payload_text),
        )
    if dataset == "sec":
        try:
            return sec_extract(payload_text)
        except InvalidDeliveryError:
            return DeliveryExtract()
    return DeliveryExtract()


def _text(value: object) -> str | None:
    return value if isinstance(value, str) else None


_OUT_OF_SCOPE = {"Banks": "Bank", "Insurance": "Verzekeraar"}


def model_scope_reason(fundamentals: object) -> str | None:
    """Waarom het aandeel buiten de modelvorm valt (MVP, Eén financieel contract): een bank
    of verzekeraar volgens GICS-industriegroep `General.GicGroup` (Banks 4010, Insurance
    4030). None binnen de modelvorm, ook zonder `General` of `GicGroup`."""
    general = fundamentals.get("General") if isinstance(fundamentals, dict) else None
    group = general.get("GicGroup") if isinstance(general, dict) else None
    soort = _OUT_OF_SCOPE.get(group) if isinstance(group, str) else None
    if soort is None:
        return None
    return f"{soort} (GICS {group}): het rekenmodel is gemaakt voor niet-financiële ondernemingen."


# De EODHD-delen waarmee Evidence `shortLongTermDebtTotal` vergelijkt.
DEBT_PARTS = ("longTermDebt", "shortLongTermDebt", "capitalLeaseObligations")


def _debt_parts(row: Mapping[str, object], key: str) -> tuple[Decimal | None, ...]:
    parts: list[Decimal | None] = []
    for field in DEBT_PARTS:
        try:
            parts.append(_decimal(row, field, key))
        except InvalidDeliveryError:
            parts.append(None)
    return tuple(parts)


def debt_parts(payload_text: str) -> dict[date, tuple[Decimal | None, ...]]:
    """Per sleutel van `Financials.Balance_Sheet.yearly` in een fundamentals-levering de
    velden van `DEBT_PARTS` (None als een veld leeg of onleesbaar is). Een onleesbare
    levering of sleutel geeft niets."""
    try:
        payload = parse_payload(payload_text)
    except InvalidDeliveryError:
        return {}
    financials = payload.get("Financials") if isinstance(payload, dict) else None
    sheet = financials.get("Balance_Sheet") if isinstance(financials, dict) else None
    yearly = sheet.get("yearly") if isinstance(sheet, dict) else None
    if not isinstance(yearly, dict):
        return {}
    found: dict[date, tuple[Decimal | None, ...]] = {}
    for key, row in yearly.items():
        if not isinstance(row, dict) or not _DATE.fullmatch(key):
            continue
        try:
            found[date.fromisoformat(key)] = _debt_parts(row, key)
        except ValueError:
            continue
    return found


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


def _row_currency(row: Mapping[str, object]) -> str | None:
    currency = row.get("currency_symbol")
    return currency if isinstance(currency, str) and _CURRENCY.fullmatch(currency) else None


def eodhd_year_currencies(payload_text: str) -> dict[date, str | None]:
    """Jaarsleutels met een balanstotaal en jaarresultaat, elk met een bruikbare rijvaluta.
    De sleutel blijft staan bij verschillende valuta, met None als rekenvaluta."""
    try:
        payload = parse_payload(payload_text)
        financials = (
            _object(payload, "Financials", "Financials") if isinstance(payload, dict) else {}
        )
        balance = _object(financials, "Balance_Sheet", "Financials.Balance_Sheet")
        income = _object(financials, "Income_Statement", "Financials.Income_Statement")
        assets = _object(balance, "yearly", "Financials.Balance_Sheet.yearly")
        results = _object(income, "yearly", "Financials.Income_Statement.yearly")
    except InvalidDeliveryError:
        return {}
    years: dict[date, str | None] = {}
    for key in assets.keys() & results.keys():
        asset, result = assets[key], results[key]
        if not isinstance(asset, dict) or not isinstance(result, dict):
            continue
        balance_currency, income_currency = _row_currency(asset), _row_currency(result)
        if balance_currency is None or income_currency is None:
            continue
        try:
            end = _key_date(key, key)
            if (
                _decimal(asset, "totalAssets", key) is not None
                and _decimal(result, "netIncome", key) is not None
            ):
                years[end] = balance_currency if balance_currency == income_currency else None
        except InvalidDeliveryError:
            continue
    return years


# --- Gedeponeerde rapportages: mappingtabel per taxonomie --------------------------------
# De kern kent alleen getagde feiten en een tabel; het lezen van de vorm (xBRL-JSON bij
# ESEF) en afleidingen die alleen in één regio voorkomen horen bij die regio.

ReportPeriodKind = Literal["stroom", "stand"]
# een: één concept; som: alle onderdelen samen, anders niets; verschil: het eerste concept
# min de overige, alleen met alle concepten in dezelfde valuta, anders niets; aftrek: het
# eerste concept min de overige die er zijn (een ontbrekend concept telt als nul), zonder
# het eerste niets en alleen in één valuta; terugval: het eerste concept dat er voor die
# periode is, ook als nil (dan geen waarneming); nul: 0 als alleen het eerste concept er is.
Combination = Literal["een", "som", "verschil", "aftrek", "terugval", "nul"]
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


_SEC_LEASES = ("leasebetalingen", "leaseaflossingen")
_SEC_LEASE_PRINCIPAL = TaxonomyMapping(
    "leasebetalingen", ("FinanceLeasePrincipalPayments",), "stroom"
)
_SEC_LEASE_SCHEDULE = TaxonomyMapping(
    "leasebetalingen", ("FinanceLeaseLiabilityPaymentsDueNextTwelveMonths",), "stand"
)
_SEC_VIE_MINORITY = "NoncontrollingInterestInVariableInterestEntity"

# SEC Company Facts bevat standaardtaxonomie-feiten op ondernemingsniveau. Voor de
# afwezigheidsproef tellen ook ongemapte tags van de geselecteerde 10-K.
_SEC_MAPPINGS = (
    TaxonomyMapping(
        "resultaat_voor_belasting",
        (
            "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments",
            "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
        ),
        "stroom",
    ),
    TaxonomyMapping("minderheidsbelangen", ("MinorityInterest", _SEC_VIE_MINORITY), "stand"),
    _SEC_LEASE_PRINCIPAL,
    replace(_SEC_LEASE_PRINCIPAL, concept="leaseaflossingen"),
    TaxonomyMapping("voorraden", ("InventoryNet",), "stand"),
    TaxonomyMapping(
        "kortlopende_beleggingen", ("ShortTermInvestments", "MarketableSecuritiesCurrent"), "stand"
    ),
    TaxonomyMapping(
        "handelsvorderingen", ("AccountsReceivableNetCurrent", "ReceivablesNetCurrent"), "stand"
    ),
    # De tweede tag telt geblokkeerde kas mee: dan staat `_SEC_CASH_NOTE` in het bronpad.
    TaxonomyMapping(
        "liquide_middelen",
        (
            "CashAndCashEquivalentsAtCarryingValue",
            "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",
        ),
        "stand",
    ),
    TaxonomyMapping(
        "contractverplichtingen",
        ("ContractWithCustomerLiabilityCurrent", "DeferredRevenueCurrent"),
        "stand",
    ),
    TaxonomyMapping("betaalde_rente_buiten_cfo", (), "stroom"),
    # AF-11: de 10-K staaft het betaalde dividend met haar indieningsdatum.
    TaxonomyMapping(
        "betaald_dividend", ("PaymentsOfDividends", "PaymentsOfDividendsCommonStock"), "stroom"
    ),
    # Rentebaten zonder herwaardering of overig resultaat (AF-13).
    TaxonomyMapping("rentebaten", ("InterestIncomeOther", "InvestmentIncomeInterest"), "stroom"),
)

# Bruto schuld inclusief leases op de 10-K-balans (AF-14): per leasepost het subtotaal, anders
# beide onderdelen. Een leasepost telt als nul als de 10-K geen tag met dat voorvoegsel heeft.
# De leningen volgen `_sec_loans`.
_SEC_DEBT_PARTS = (
    (
        "OperatingLeaseLiability",
        ("OperatingLeaseLiabilityCurrent", "OperatingLeaseLiabilityNoncurrent"),
        "OperatingLease",
    ),
    (
        "FinanceLeaseLiability",
        ("FinanceLeaseLiabilityCurrent", "FinanceLeaseLiabilityNoncurrent"),
        "FinanceLease",
    ),
)
_SEC_SHORT_DEBT = ("CommercialPaper", "ShortTermBorrowings")
_SEC_LOAN_TAGS = ("LongTermDebt", "LongTermDebtCurrent", "LongTermDebtNoncurrent", "DebtCurrent")
# Langlopende leningen buiten `_SEC_LOAN_TAGS`: met een van deze tags beslist `_sec_loans`.
_SEC_LONG_DEBT = (
    "LongTermNotesPayable",
    "ConvertibleNotesPayable",
    "SeniorNotes",
    "LongTermLineOfCredit",
    "OtherLongTermDebtNoncurrent",
)
# Het einde benoemt de balanspost. Zo vallen bijvoorbeeld DebtInstrumentFaceAmount
# en LineOfCreditFacilityMaximumBorrowingCapacity buiten de leningstanden.
_SEC_OTHER_DEBT = re.compile(
    r"(?:Debt(?:And(?:Capital|Finance)LeaseObligations)?|DebtInstrumentCarryingAmount|"
    r"Borrowings|(?:Notes|Loans|Bonds|Mortgages)Payable(?:ToRelatedParties)?|"
    r"Lines?OfCredit(?:FacilityAmountOutstanding)?|CommercialPaper|SeniorNotes|"
    r"ConvertibleNotes|Debentures)(?:Current|Noncurrent)?$"
)
_SEC_CASH_NOTE = " · inclusief eventueel geblokkeerde kas"

# 10-Q (kwartaal-uit-sec-10q): de openingsposten, kortlopende beleggingen en de aandelenstand op
# de eigen balansdatum en de stromen van `TTM_CONCEPTS` met begin- en einddatum (ook de YTD).
_SEC_QUARTER_STOCKS = (
    *(m for m in _SEC_MAPPINGS if m.concept in ("voorraden", "kortlopende_beleggingen")),
    *(m for m in _SEC_MAPPINGS if m.concept in ("handelsvorderingen", "liquide_middelen")),
    TaxonomyMapping("schulden_aan_leveranciers", ("AccountsPayableCurrent",), "stand"),
)
_SEC_QUARTER_FLOWS = (
    TaxonomyMapping(
        "netto_omzet",
        ("RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet"),
        "stroom",
    ),
    TaxonomyMapping("bedrijfsresultaat_ifrs", ("OperatingIncomeLoss",), "stroom"),
    TaxonomyMapping(
        "afschrijvingen_amortisatie",
        ("DepreciationDepletionAndAmortization", "DepreciationAndAmortization"),
        "stroom",
    ),
    TaxonomyMapping("capex_totaal", ("PaymentsToAcquirePropertyPlantAndEquipment",), "stroom"),
    TaxonomyMapping("aandelengebaseerde_beloning", ("ShareBasedCompensation",), "stroom"),
)

# Per begrip: welke tag bewijst aanwezigheid en waarom mag anders een nul worden opgenomen?
_SEC_ZEROS: dict[str, tuple[Callable[[str], bool], str]] = {
    "minderheidsbelangen": (
        lambda tag: "MinorityInterest" in tag or "NoncontrollingInterest" in tag,
        "geen tag voor minderheidsbelangen op balansdatum",
    ),
    "leasebetalingen": (
        lambda tag: tag.startswith("FinanceLease"),
        "geen tag voor financiële leases in de 10-K",
    ),
    "voorraden": (lambda tag: "Inventor" in tag, "geen voorraadtag op balansdatum"),
    "betaalde_rente_buiten_cfo": (lambda _: False, "betaalde rente valt onder US GAAP in CFO"),
}
_SEC_END_DAYS = 7

# Zonder kortlopend bedrag blijft `contractverplichtingen` afwezig; tagt de opgeslagen bron de
# post wel, dan noemt het snapshot dat met `CONTRACT_NOTICE`.
_SEC_CONTRACT_TAGS = ("ContractWithCustomerLiability", "DeferredRevenue")
_ESEF_CONTRACT_TAGS = ("ContractLiabilit", "DeferredIncome")


def sec_contract_signal(filings: SecFilings, end: date) -> bool:
    """De 10-K met de balans rond `end` tagt contractverplichtingen op die balansdatum."""
    filing = _sec_filing(filings, end, balance="vergelijkend")
    return filing is not None and any(
        tag in fact.tag for fact in filing[2] for tag in _SEC_CONTRACT_TAGS
    )


def esef_contract_signals(payload_text: str) -> frozenset[date]:
    """De balansdata met een numeriek feit met `ContractLiabilit` of `DeferredIncome` in de
    naam, ook een extensie of een feit met dimensies. Een onleesbare levering geeft niets."""
    try:
        payload = parse_payload(payload_text)
        facts = _object(payload, "facts", "facts") if isinstance(payload, dict) else {}
    except InvalidDeliveryError:
        return frozenset()
    found: set[date] = set()
    for fact_id, raw in facts.items():
        dimensions = raw.get("dimensions") if isinstance(raw, dict) else None
        if not isinstance(dimensions, dict) or "unit" not in dimensions:
            continue
        concept, period = dimensions.get("concept"), dimensions.get("period")
        if not isinstance(concept, str) or not isinstance(period, str):
            continue
        if not any(tag in concept.partition(":")[2] for tag in _ESEF_CONTRACT_TAGS):
            continue
        try:
            start, end = _xbrl_period(period, fact_id)
        except InvalidDeliveryError:
            continue
        if start is None:
            found.add(end)
    return frozenset(found)


def sec_filings(payload_text: str, form: str = "10-K") -> SecFilings:
    """Groepeer dimensieloze us-gaap-feiten per oorspronkelijk bericht van `form`."""
    payload = parse_payload(payload_text)
    facts = payload.get("facts") if isinstance(payload, dict) else None
    if not isinstance(facts, dict):
        raise InvalidDeliveryError("SEC: verwacht een facts-object")
    taxonomy = facts.get("us-gaap", {})
    if not isinstance(taxonomy, dict):
        raise InvalidDeliveryError("SEC: verwacht een us-gaap-taxonomie")
    filings: SecFilings = {}
    for tag, data in taxonomy.items():
        units = data.get("units") if isinstance(data, dict) else None
        if not isinstance(units, dict):
            raise InvalidDeliveryError(f"SEC {tag}: verwacht eenheden")
        for unit, rows in units.items():
            for row in _rows(rows, f"SEC {tag}.{unit}", allow_empty=True):
                if row.get("form") != form or row.get("dimensions") or row.get("segment"):
                    continue
                filed = _date_value(row, "filed", tag)
                end = _date_value(row, "end", tag)
                accession = row.get("accn")
                if filed is None or end is None or not isinstance(accession, str) or not accession:
                    raise InvalidDeliveryError(f"SEC {tag}: {form} mist datum of accession")
                start = _date_value(row, "start", tag)
                filings.setdefault((filed, accession), []).append(
                    SecFact(tag, unit, start, end, _decimal(row, "val", f"SEC {tag}"))
                )
    return filings


def _sec_filing(
    filings: SecFilings,
    end: date,
    *,
    filed_before: date | None = None,
    balance: Literal["eigen", "vergelijkend"] | None = None,
) -> tuple[str, list[SecFact], list[SecFact]] | None:
    for (filed, accession), facts in sorted(filings.items(), reverse=True):
        if filed_before is not None and filed >= filed_before:
            continue
        annual = [
            fact
            for fact in facts
            if (fact.start is None if balance else fact.annual)
            and abs((fact.end - end).days) <= _SEC_END_DAYS
        ]
        if not annual:
            continue
        if balance == "eigen":
            # Een stand na de indiening kan een raming zijn, geen eigen balansdatum.
            balance_end = max(
                (fact.end for fact in facts if fact.start is None and fact.end <= filed),
                default=None,
            )
            annual = [fact for fact in annual if fact.end == balance_end]
            if not annual:
                continue
        elif balance == "vergelijkend":
            balance_end = max(fact.end for fact in facts if fact.start is None)
            if (balance_end - end).days > _YEAR_DAYS[-1] + _SEC_END_DAYS:
                continue
        return accession, facts, annual
    return None


def _sec_shares(filings: SecFilings, year: FiscalPeriod) -> FinancialObservation | None:
    filing = _sec_filing(filings, year.end, balance="eigen")
    if filing is None:
        return None
    accession, _, balance = filing
    if year.source.startswith("ESEF:") and balance[0].end != year.end:
        return None  # ESEF heeft al een werkelijke verslagdatum.
    tag = "CommonStockSharesOutstanding"
    for fact in balance:
        if fact.tag == tag and fact.unit == "shares" and fact.value is not None:
            return FinancialObservation(
                "aandelen_uitstaand",
                "boekjaar",
                fact.end,
                fact.value,
                "aantal",
                None,
                f"10-K {accession} · us-gaap:{tag} · {fact.end}",
                report_id=accession,
            )
    return None


def _sec_lease_schedule(
    filings: SecFilings,
    year: FiscalPeriod,
    eodhd_end: date,
    currency: str | None,
) -> tuple[str, tuple[SecFact, Decimal]] | None:
    # Het begin van het doeljaar volgt op de vorige balansdatum. De jaarduur sluit
    # een overgeslagen boekjaar in de EODHD-kalender uit.
    if year.start == date.min or (year.end - year.start).days + 1 not in SEC_YEAR_DAYS:
        return None
    previous_end = year.start - timedelta(days=1)
    # De vorige 10-K was beschikbaar vóór het doeleinde, ook bij een 52/53-wekenjaar.
    # Zo kan een vergelijkend feit uit de 10-K van het doeljaar haar niet vervangen.
    previous = _sec_filing(
        filings, previous_end, filed_before=eodhd_end - timedelta(days=_SEC_END_DAYS)
    )
    if previous is None:
        return None
    accession, _, annual = previous
    tag = _SEC_LEASE_SCHEDULE.sources[0]
    match = _sec_amount(
        _SEC_LEASE_SCHEDULE,
        {tag: [fact for fact in annual if fact.tag == tag]},
        previous_end,
        currency,
        lease=True,
    )
    return None if match is None else (accession, match)


def sec_financials(
    filings: SecFilings,
    year: FiscalPeriod,
    eodhd_end: date | None,
    currency: str | None,
) -> tuple[FinancialObservation, ...]:
    """SEC-jaarfeiten en standen, met de aandelenstand uit de eigen 10-K."""
    shares = _sec_shares(filings, year)
    found = [] if shares is None else [shares]
    if eodhd_end is None or (filing := _sec_filing(filings, eodhd_end)) is None:
        return tuple(found)
    accession, facts, annual = filing
    balance_filing = _sec_filing(filings, eodhd_end, balance="vergelijkend")
    balance_accession, _, balance = balance_filing or (None, [], [])
    by_tag: dict[str, list[SecFact]] = {}
    for fact in annual:
        by_tag.setdefault(fact.tag, []).append(fact)
    stocks: dict[str, list[SecFact]] = {}
    for fact in balance:
        stocks.setdefault(fact.tag, []).append(fact)
    tags = {fact.tag for fact in facts}
    principal = _sec_amount(_SEC_LEASE_PRINCIPAL, by_tag, eodhd_end, currency, lease=True)
    has_finance_leases = any(map(_SEC_ZEROS["leasebetalingen"][0], tags))
    schedule = (
        _sec_lease_schedule(filings, year, eodhd_end, currency)
        if principal is None and has_finance_leases
        else None
    )
    for mapping in _SEC_MAPPINGS:
        stock = mapping.kind == "stand"
        report_id = balance_accession if stock else accession
        if report_id is None:
            continue
        note = ""
        if mapping.concept in _SEC_LEASES:
            match = principal
            if schedule is not None:
                report_id, match = schedule
                note = " · toen geplande betalingen"
        else:
            match = _sec_amount(mapping, stocks if stock else by_tag, eodhd_end, currency)
        unit: str | None
        if match is not None and (
            match[0].tag != _SEC_VIE_MINORITY or _sec_balance_closes(match[0], stocks)
        ):
            fact, amount = match
            start = "" if fact.start is None else f"{fact.start}/"
            note += _SEC_CASH_NOTE if fact.tag == _sec_restricted_cash(mapping) else ""
            path = f"10-K {report_id} · us-gaap:{fact.tag} · {start}{fact.end}{note}"
            unit = fact.unit
        elif mapping.concept in _SEC_ZEROS:
            present, reason = _SEC_ZEROS[mapping.concept]
            if any(map(present, stocks if stock else tags)):
                continue
            amount, unit = Decimal(0), currency
            path = f"10-K {report_id} · {reason}"
        else:
            continue
        found.append(
            FinancialObservation(
                mapping.concept,
                "boekjaar",
                year.end,
                amount,
                "bedrag",
                unit,
                path,
                None if stock else year.start,
                report_id,
                # ASC 842-20-45-5. Een aflossingsschema bewijst geen betaling.
                lease_outside_cfo=principal is not None
                if mapping.concept == "leasebetalingen" and schedule is None
                else None,
            )
        )
    found.extend(_sec_debt_observation(balance_filing, year, currency))
    return tuple(found)


def _sec_restricted_cash(mapping: TaxonomyMapping) -> str | None:
    return mapping.sources[-1] if mapping.concept == "liquide_middelen" else None


def _sec_quarter_fact(
    accession: str, concept: str, fact: SecFact, value: Decimal, note: str = ""
) -> FinancialObservation:
    amount = fact.unit != "shares"
    start = "" if fact.start is None else f"{fact.start}/"
    return FinancialObservation(
        concept,
        "kwartaal",
        fact.end,
        value,
        "bedrag" if amount else "aantal",
        fact.unit if amount else None,
        f"10-Q {accession} · us-gaap:{fact.tag} · {start}{fact.end}{note}",
        fact.start,
        accession,
    )


def sec_quarter_financials(
    quarters: SecFilings, published_by: date, *, debt_notices: dict[date, str] | None = None
) -> tuple[FinancialObservation, ...]:
    """Per oorspronkelijk 10-Q (kwartaal-uit-sec-10q): de openingsposten, kortlopende
    beleggingen en `CommonStockSharesOutstanding` op haar eigen balansdatum, bruto schuld
    inclusief leases als bij de 10-K (AF-14), en per `TTM_CONCEPTS`-stroom elk getagd tijdvak
    van de eerste tag die het bericht heeft. Soort `kwartaal`, met begin, einde en accession.
    Alleen een 10-Q dat uiterlijk op `published_by` (de peildatum) is ingediend telt."""
    found: list[FinancialObservation] = []
    for (filed, accession), facts in sorted(quarters.items()):
        if filed > published_by:
            continue
        end = max((f.end for f in facts if f.start is None and f.end <= filed), default=None)
        if end is None:
            continue
        balance = [f for f in facts if f.start is None and f.end == end]
        stocks: dict[str, list[SecFact]] = {}
        for fact in balance:
            stocks.setdefault(fact.tag, []).append(fact)

        currency = None
        for mapping in _SEC_QUARTER_STOCKS:
            match = _sec_amount(mapping, stocks, end, None)
            if match is not None:
                fact, value = match
                currency = currency or fact.unit
                note = _SEC_CASH_NOTE if fact.tag == _sec_restricted_cash(mapping) else ""
                found.append(_sec_quarter_fact(accession, mapping.concept, fact, value, note))
        shares = next(
            (
                f
                for f in stocks.get("CommonStockSharesOutstanding", ())
                if f.unit == "shares" and f.value is not None
            ),
            None,
        )
        if shares is not None and shares.value is not None:
            found.append(_sec_quarter_fact(accession, "aandelen_uitstaand", shares, shares.value))
        debt = _sec_debt_total((accession, facts, balance), currency, "10-Q", debt_notices)
        if currency is not None and not isinstance(debt, str):
            total, path = debt
            found.append(
                FinancialObservation(
                    "bruto_schuld_totaal",
                    "kwartaal",
                    end,
                    total,
                    "bedrag",
                    currency,
                    path,
                    report_id=accession,
                )
            )
        for mapping in _SEC_QUARTER_FLOWS:
            for tag in mapping.sources:
                flows = {
                    (f.start, f.end): f
                    for f in reversed(facts)
                    if f.tag == tag
                    and f.start is not None
                    and f.value is not None
                    and _CURRENCY.fullmatch(f.unit)
                }
                if flows:
                    found.extend(
                        _sec_quarter_fact(accession, mapping.concept, f, f.value)
                        for f in flows.values()
                        if f.value is not None
                    )
                    break
    return tuple(found)


def _sec_debt_observation(
    filing: tuple[str, list[SecFact], list[SecFact]] | None,
    year: FiscalPeriod,
    currency: str | None,
) -> tuple[FinancialObservation, ...]:
    debt = None if filing is None else _sec_debt_total(filing, currency)
    if filing is None or isinstance(debt, str) or debt is None:
        return ()
    amount, path = debt
    return (
        FinancialObservation(
            "bruto_schuld_totaal",
            "boekjaar",
            year.end,
            amount,
            "bedrag",
            currency,
            path,
            report_id=filing[0],
        ),
    )


def sec_debt_notice(filings: SecFilings, end: date, currency: str | None) -> str | None:
    """Waarom de 10-K met de balans rond `end` geen bruto schuld inclusief leases geeft."""
    filing = _sec_filing(filings, end, balance="vergelijkend")
    debt = None if filing is None else _sec_debt_total(filing, currency)
    if filing is None or not isinstance(debt, str):
        return None
    return f"10-K {filing[0]} geeft geen bruto schuld inclusief leases: {debt}; EODHD telt"


def _sec_other_debt(rows: list[SecFact], day: date) -> str | None:
    """Een positieve leningstand naast de kortlopende posten die we al tellen."""
    for row in rows:
        if row.end != day or row.value is None or row.value <= 0:
            continue
        if row.tag not in _SEC_SHORT_DEBT and _SEC_OTHER_DEBT.search(row.tag):
            return row.tag
    return None


def _sec_debt_total(
    filing: tuple[str, list[SecFact], list[SecFact]],
    currency: str | None,
    form: str = "10-K",
    debt_notices: dict[date, str] | None = None,
) -> tuple[Decimal, str] | str:
    """Leningen plus leases op één balansdatum en in `currency`, met vindplaats; anders de
    reden. Alleen zonder andere positieve leningstand volstaat de kortlopende schuld.
    Voor de kwartaalopening bewaart `debt_notices` de onbekende schuldpost per balansdatum."""
    accession, facts, balance = filing
    rows = [f for f in balance if f.unit == currency and f.value is not None]
    if not rows:
        return f"geen balansfeiten in {currency or 'onbekende valuta'}"
    day = max(f.end for f in rows)
    amounts = {f.tag: f.value for f in rows if f.end == day and f.value is not None}
    tags = {f.tag for f in facts}
    named = "de 10-K" if form == "10-K" else f"het {form}"
    if tags & {*_SEC_LOAN_TAGS, *_SEC_LONG_DEBT}:
        loans = _sec_loans(amounts, day)
    elif other := _sec_other_debt(rows, day):
        reason = f"us-gaap:{other} op {day} valt buiten de getelde leningen"
        if debt_notices is not None:
            debt_notices[day] = f"{form} {accession} geeft geen bruto schuld: {reason}"
        return reason
    else:
        loans = _sec_short_debt(amounts)
        if not isinstance(loans, str):
            loans.insert(0, (f"geen tag voor langlopende leningen in {named}", Decimal(0)))
    if isinstance(loans, str):
        return loans
    parts = loans
    for total, pieces, lease in _SEC_DEBT_PARTS:
        if total in amounts:
            parts.append((f"us-gaap:{total}", amounts[total]))
        elif all(piece in amounts for piece in pieces):
            parts.extend((f"us-gaap:{piece}", amounts[piece]) for piece in pieces)
        elif not any(tag.startswith(lease) for tag in tags):
            parts.append((f"geen tag voor {lease} in {named}", Decimal(0)))
        else:
            return f"us-gaap:{total} of {' + '.join(pieces)} ontbreekt op {day}"
    shown = " + ".join(f"{name} {amount}" for name, amount in parts)
    total_debt = sum((amount for _, amount in parts), Decimal(0))
    return total_debt, f"{form} {accession} · {shown} · {day}"


def _sec_loans(amounts: Mapping[str, Decimal], day: date) -> list[tuple[str, Decimal]] | str:
    """Lang- en kortlopende leningen, elk één keer; anders de reden. `LongTermDebt` telt als
    subtotaal als de onderdelen het precies optellen of als geen kortlopend deel boven nul
    getagd is; anders tellen beide onderdelen. Een getagde `DebtCurrent` moet aansluiten op
    het getelde kortlopende deel."""
    total = amounts.get("LongTermDebt")
    current = amounts.get("LongTermDebtCurrent")
    noncurrent = amounts.get("LongTermDebtNoncurrent")
    pieces = None if current is None or noncurrent is None else current + noncurrent
    loans: list[tuple[str, Decimal]]
    if total is not None and (total == pieces or not (current or amounts.get("DebtCurrent"))):
        loans = [("us-gaap:LongTermDebt", total)]
    elif current is not None and noncurrent is not None:
        loans = [
            ("us-gaap:LongTermDebtCurrent", current),
            ("us-gaap:LongTermDebtNoncurrent", noncurrent),
        ]
    else:
        return f"leningen niet aantoonbaar inclusief kortlopend deel op {day}"
    short = _sec_short_debt(amounts)
    if isinstance(short, str):
        return short
    loans.extend(short)
    counted = (current or Decimal(0)) + sum((amount for _, amount in short), Decimal(0))
    debt_current = amounts.get("DebtCurrent")
    if debt_current is not None and debt_current != counted:
        return (
            f"us-gaap:DebtCurrent {debt_current} sluit niet aan op het getelde kortlopende "
            f"deel {counted} op {day}"
        )
    return loans


def _sec_short_debt(amounts: Mapping[str, Decimal]) -> list[tuple[str, Decimal]] | str:
    """De getagde kortlopende schuld uit `_SEC_SHORT_DEBT`, één keer; leeg zonder tag. Twee
    verschillende bedragen zijn niet aantoonbaar afzonderlijk: dan de reden."""
    short = [(tag, amounts[tag]) for tag in _SEC_SHORT_DEBT if tag in amounts]
    if len(short) == len(_SEC_SHORT_DEBT) and short[0][1] != short[1][1]:
        return f"{' en '.join(_SEC_SHORT_DEBT)} zijn niet aantoonbaar afzonderlijk"
    return [(f"us-gaap:{tag}", amount) for tag, amount in short[:1]]


def _sec_balance_closes(fact: SecFact, stocks: Mapping[str, list[SecFact]]) -> bool:
    """Toets de balanstotalen voor de datum en valuta van het feit uit deze 10-K."""
    total, liabilities, equity = (
        next(
            (
                row.value
                for row in stocks.get(tag, ())
                if row.end == fact.end and row.unit == fact.unit and row.value is not None
            ),
            None,
        )
        for tag in ("LiabilitiesAndStockholdersEquity", "Liabilities", "StockholdersEquity")
    )
    return liabilities is not None and equity is not None and total == liabilities + equity


def _sec_amount(
    mapping: TaxonomyMapping,
    by_tag: Mapping[str, list[SecFact]],
    end: date,
    currency: str | None,
    *,
    lease: bool = False,
) -> tuple[SecFact, Decimal] | None:
    for tag in mapping.sources:
        facts = sorted(
            (
                fact
                for fact in by_tag.get(tag, ())
                if (fact.start is None) == (mapping.kind == "stand")
                and _CURRENCY.fullmatch(fact.unit)
            ),
            key=lambda fact: (abs((fact.end - end).days), fact.unit != currency),
        )
        for fact in facts:
            if fact.value is not None and (
                not lease or (fact.value >= 0 and currency in (None, fact.unit))
            ):
                return fact, fact.value
    return None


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
    elif mapping.combination == "nul":
        if parts[0] is None or len(present) != 1:
            return None  # nul alleen met het eerste concept en zonder de andere
        value = Decimal(0)
        path = f"{parts[0].path} zonder " + " en ".join(mapping.sources[1:])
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
        gross_buyback=first.value if mapping.concept == "inkoop_eigen_aandelen" else None,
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
    # Zonder toerekening aan aandeelhouders telt de IFRS-winst min het minderheidsaandeel.
    # ESEF tagt elk getal van de primaire overzichten; zonder minderheidstag is dat aandeel nul.
    TaxonomyMapping(
        "nettowinst_gewone_aandeelhouders",
        ("ifrs-full:ProfitLoss", "ifrs-full:ProfitLossAttributableToNoncontrollingInterests"),
        "stroom",
        "aftrek",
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
    # Onder IFRS geactiveerde ontwikkeling telt mee als immateriële investering.
    TaxonomyMapping(
        "capex_totaal",
        (
            "ifrs-full:PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities",
            "ifrs-full:PurchaseOfIntangibleAssetsClassifiedAsInvestingActivities",
        ),
        "stroom",
        "som",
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
    # Betaalde rente buiten CFO (spec 41, variant A): de financieringsregel, en 0 als de filing
    # rente alleen operationeel toont. Geen dubbeltelling met `leasebetalingen`: beide zijn
    # regels van één kasstroomoverzicht, en een overzicht toont elke betaling één keer.
    TaxonomyMapping(
        "betaalde_rente_buiten_cfo",
        ("ifrs-full:InterestPaidClassifiedAsFinancingActivities",),
        "stroom",
    ),
    TaxonomyMapping(
        "betaalde_rente_buiten_cfo",
        (
            "ifrs-full:InterestPaidClassifiedAsOperatingActivities",
            "ifrs-full:InterestPaidClassifiedAsFinancingActivities",
        ),
        "stroom",
        "nul",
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
    # Het kortlopende deel; anders het totaal min het langlopende deel, dat het kortlopende
    # bedrag eenduidig aanwijst. Een totaal zonder looptijd telt niet (`CONTRACT_NOTICE`).
    TaxonomyMapping("contractverplichtingen", ("ifrs-full:CurrentContractLiabilities",), "stand"),
    TaxonomyMapping(
        "contractverplichtingen",
        ("ifrs-full:ContractLiabilities", "ifrs-full:NoncurrentContractLiabilities"),
        "stand",
        "verschil",
    ),
    TaxonomyMapping("eigen_vermogen", ("ifrs-full:EquityAttributableToOwnersOfParent",), "stand"),
    # Getagd, anders het restant van de balans: passiva min vreemd vermogen min het eigen
    # vermogen van de aandeelhouders, alleen met alle vier. Tagt de filing alleen het totale
    # eigen vermogen, zonder minderheidsbelangen en zonder het deel van de aandeelhouders,
    # dan is het nul (zoals de niet-getagde uitgifte bij netto inkoop).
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
    TaxonomyMapping(
        "minderheidsbelangen",
        (
            "ifrs-full:Equity",
            "ifrs-full:NoncontrollingInterests",
            "ifrs-full:EquityAttributableToOwnersOfParent",
        ),
        "stand",
        "nul",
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


@dataclass(frozen=True, slots=True)
class Amount:
    """Een niet-dimensionaal geldbedrag over een periode uit een filing."""

    concept: tuple[str, str]  # namespace en lokale naam
    value: Decimal
    decimals: int | None  # None: oneindige precisie
    path: str  # concept en periode zoals in de rapportage

    @property
    def extension(self) -> bool:
        return _IFRS_NAMESPACE.fullmatch(self.concept[0]) is None


def filing_amounts(
    namespaces: Mapping[str, object], facts: Mapping[str, object], *, entity: bool = False
) -> dict[tuple[object, ...], list[Amount]]:
    """De niet-dimensionale geldbedragen over een periode per (begin, einde, valuta); met
    `entity` per (entiteit, begin, einde, valuta). Een onleesbaar feit telt niet."""
    found: dict[tuple[object, ...], list[Amount]] = {}
    for fact_id, raw in facts.items():
        dimensions = raw.get("dimensions") if isinstance(raw, dict) else None
        if not isinstance(raw, dict) or not isinstance(dimensions, dict):
            continue
        concept, period = dimensions.get("concept"), dimensions.get("period")
        decimals = raw.get("decimals")
        if not (
            _CORE_ASPECTS.issuperset(dimensions)
            and isinstance(concept, str)
            and isinstance(period, str)
            and (decimals is None or (isinstance(decimals, int) and not isinstance(decimals, bool)))
        ):
            continue
        prefix, _, local = concept.partition(":")
        namespace = namespaces.get(prefix)
        if not isinstance(namespace, str):
            continue
        where = f"facts.{fact_id}"
        try:
            start, end = _xbrl_period(period, where)
            currency = _xbrl_currency(namespaces, dimensions.get("unit"), where)
            value = _decimal(raw, "value", where)
        except InvalidDeliveryError, TypeError, OverflowError:
            continue
        if start is None or value is None:
            continue
        key: tuple[object, ...] = (start, end, currency)
        if entity:
            key = (dimensions.get("entity"), *key)
        amount = Amount((namespace, local), value, decimals, f"{concept} {period}")
        found.setdefault(key, []).append(amount)
    return found


def _names(amount: Amount) -> tuple[bool, bool]:
    """Noemt de naam omzet of verkoop, en noemt hij accijns."""
    name = amount.concept[1].lower()
    return ("revenue" in name or "sales" in name), "excise" in name


def net_revenue(
    revenue: Decimal, path: str, amounts: Sequence[Amount]
) -> tuple[Decimal, str, Amount | None]:
    """De netto-omzet zonder accijns met vindplaats en het feit met die waarde (None als de
    omzet blijft), uit `ifrs-full:Revenue` en de bedragen van dezelfde filing, periode en
    valuta: het enige accijnsvrije omzetbedrag van een extensie; anders omzet min het enige
    accijnsbedrag van een extensie, als dat verschil zelf als bedrag in de filing staat; anders
    de omzet. Een kandidaat telt alleen groter dan nul en kleiner dan de omzet; één concept met
    één waarde is één kandidaat, met zijn nauwkeurigste voorkomen. Het verschil staaft alleen
    een ander concept dan de accijns. Eén selectie voor de ESEF-normalisatie en de
    brutomargecontrole."""
    precise = sorted(amounts, key=lambda a: _distance(a.decimals))  # nauwkeurigste eerst
    found: dict[tuple[tuple[str, str], Decimal], Amount] = {}
    for amount in precise:
        if amount.extension and 0 < amount.value < revenue:
            found.setdefault((amount.concept, amount.value), amount)
    candidates = found.values()
    net = [a for a in candidates if _names(a) == (True, True)]
    if len(net) == 1:
        return net[0].value, net[0].path, net[0]
    excise = [a for a in candidates if _names(a) == (False, True)]
    if len(excise) == 1:
        value = revenue - excise[0].value
        same = next(
            (a for a in precise if a.value == value and a.concept != excise[0].concept), None
        )
        if same is not None:
            return value, f"{path} - {excise[0].path} = {same.path}", same
    return revenue, path, None


def select_esef(payload: str, expected: str | None = None) -> str:
    """Dezelfde selectie voor nieuwe downloads en al gefilterde historische leveringen."""
    document = parse_esef_payload(payload)
    if not isinstance(document, dict) or not isinstance(document.get("facts"), dict):
        raise InvalidDeliveryError("esef: verwacht een xBRL-JSON-object met facts")
    info = document.get("documentInfo")
    namespaces = info.get("namespaces") if isinstance(info, dict) else None
    facts = {}
    entities: set[str] = set()
    for key, fact in document["facts"].items():
        dimensions = fact.get("dimensions") if isinstance(fact, dict) else None
        if not isinstance(dimensions, dict):
            continue
        concept = dimensions.get("concept")
        if not (
            "unit" in dimensions
            or esef_mapped(namespaces, concept)
            or esef_retained_block(namespaces, concept)
        ):
            continue
        facts[key] = fact
        entity = dimensions.get("entity")
        if isinstance(entity, str) and not esef_segment_block(namespaces, concept):
            entities.add(entity.rpartition(":")[2])
    if expected is not None and entities != {expected}:
        found = ", ".join(sorted(entities)) or "geen"
        raise InvalidDeliveryError(
            f"andere onderneming in de rapportage: {found}, verwacht {expected}"
        )
    return json.dumps({"documentInfo": info, "facts": facts}, ensure_ascii=False)


def _esef(payload: object, _: str) -> NormalizedFacts:
    """Financiële waarnemingen uit xBRL-JSON; valuta en eenheid komen alleen uit het feit."""
    if not isinstance(payload, dict):
        raise InvalidDeliveryError("esef: verwacht een xBRL-JSON-object")
    info = _object(payload, "documentInfo", "documentInfo")
    namespaces = _object(info, "namespaces", "documentInfo.namespaces")
    facts = _object(payload, "facts", "facts")
    tagged: list[TaggedFact] = []
    nil: list[FactKey] = []
    tagged_leis: set[str] = set()
    for fact_id, raw in facts.items():
        fact = _esef_fact(namespaces, f"facts.{fact_id}", raw)
        if isinstance(fact, TaggedFact):
            tagged.append(fact)
            if isinstance(raw, dict) and isinstance(entity := raw["dimensions"].get("entity"), str):
                tagged_leis.add(entity.rpartition(":")[2])
        elif fact is not None:
            nil.append(fact)
    financials = tagged_financials(tagged, IFRS_ESEF, nil)
    amounts = filing_amounts(namespaces, facts)
    financials = tuple(
        _without_excise(o, amounts.get((o.period_start, o.provider_key, o.currency), []))
        if o.concept == "netto_omzet"
        else o
        for o in financials
    )
    shares = tagged_shares(namespaces, facts)
    taken = {(o.concept, o.provider_key) for o in shares}
    shares += tuple(
        o for o in weighted_shares(namespaces, facts) if (o.concept, o.provider_key) not in taken
    )
    return NormalizedFacts(
        financials=financials
        + shares
        + underlying_operating_income(namespaces, facts, financials, tagged_leis)
    )


def _without_excise(
    observation: FinancialObservation, amounts: Sequence[Amount]
) -> FinancialObservation:
    """De netto-omzet zonder accijns, na de controle op tegenstrijdige omzetfeiten."""
    value, path, _ = net_revenue(observation.value, observation.source_path, amounts)
    return replace(observation, value=value, source_path=path)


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


def _esef_rounding(
    namespaces: Mapping[str, object], facts: Mapping[str, object]
) -> dict[str, Decimal | None]:
    found: dict[str, Decimal | None] = {}
    for raw in facts.values():
        if not isinstance(raw, dict):
            continue
        dimensions = raw.get("dimensions")
        if not isinstance(dimensions, dict) or not _CORE_ASPECTS.issuperset(dimensions):
            continue
        concept, period = dimensions.get("concept"), dimensions.get("period")
        if not isinstance(concept, str) or not isinstance(period, str):
            continue
        if _esef_source(namespaces, concept) is None:
            continue
        decimals = raw.get("decimals")
        valid = decimals if isinstance(decimals, int) and not isinstance(decimals, bool) else None
        key = f"{concept} {period}"
        try:
            distance: Decimal | None = _distance(valid)
        except ArithmeticError:  # decimal: Overflow, bijvoorbeeld decimals -1000001
            distance = None
        known = [d for d in (found.get(key, distance), distance) if d is not None]
        found[key] = min(known, default=None)
    return found


# Rekenvaluta (besluit valuta): de valuta van het geconsolideerde balanstotaal en
# jaarresultaat, zonder dimensies.
_CALCULATION_ASSETS = "ifrs-full:Assets"
_CALCULATION_RESULT = "ifrs-full:ProfitLoss"


def calculation_currencies(payload_text: str) -> dict[date, str | None]:
    """Per jaareinde in deze ESEF-levering de rekenvaluta: de ene valuta van het
    niet-dimensionale `ifrs-full:Assets` op dat einde én van `ifrs-full:ProfitLoss` over het
    jaar tot dat einde. Ontbreekt een van beide, of verschilt de valuta, dan None (onbekend).
    Andere feiten (ook een toelichting in een andere valuta) tellen niet. Een onleesbare
    levering geeft geen jaareinden."""
    try:
        payload = parse_payload(payload_text)
        if not isinstance(payload, dict):
            return {}
        info = _object(payload, "documentInfo", "documentInfo")
        namespaces = _object(info, "namespaces", "documentInfo.namespaces")
        facts = _object(payload, "facts", "facts")
    except InvalidDeliveryError:
        return {}
    found: dict[tuple[str, date], set[str]] = {}
    for fact_id, raw in facts.items():
        if not isinstance(raw, dict) or not isinstance(dimensions := raw.get("dimensions"), dict):
            continue
        concept, period = dimensions.get("concept"), dimensions.get("period")
        if not _CORE_ASPECTS.issuperset(dimensions) or not isinstance(concept, str):
            continue
        name = _ifrs_name(namespaces, concept)
        if name not in (_CALCULATION_ASSETS, _CALCULATION_RESULT) or not isinstance(period, str):
            continue
        try:
            start, end = _xbrl_period(period, fact_id)
            currency = _xbrl_currency(namespaces, dimensions.get("unit"), fact_id)
        except InvalidDeliveryError:
            continue
        flow = name == _CALCULATION_RESULT
        if (start is None) == flow:
            continue  # het balanstotaal is een stand, het resultaat een stroom
        if start is not None and (end - start).days + 1 not in _YEAR_DAYS:
            continue
        found.setdefault((name, end), set()).add(currency)
    ends = {end for _, end in found}
    result: dict[date, str | None] = {}
    for end in ends:
        assets = found.get((_CALCULATION_ASSETS, end), set())
        profit = found.get((_CALCULATION_RESULT, end), set())
        currencies = assets | profit
        known = assets and profit and len(currencies) == 1
        result[end] = next(iter(currencies)) if known else None
    return result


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


def esef_retained_block(namespaces: object, concept: object) -> bool:
    """De adapter bewaart de EPS- en segmenttoelichting ongewijzigd voor afleidingen."""
    return (
        isinstance(namespaces, dict)
        and isinstance(concept, str)
        and _ifrs_name(namespaces, concept) in (_EPS_BLOCK, _SEGMENT_BLOCK)
    )


def esef_segment_block(namespaces: object, concept: object) -> bool:
    """De segmenttoelichting hoort alleen bij de afleiding uit het tekstblok."""
    return (
        isinstance(namespaces, dict)
        and isinstance(concept, str)
        and _ifrs_name(namespaces, concept) == _SEGMENT_BLOCK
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


_BORROWINGS = "Borrowings"
_NONCURRENT_BORROWINGS = ("NoncurrentPortionOfNoncurrentBorrowings", "LongtermBorrowings")
_CURRENT_BORROWINGS = "CurrentBorrowingsAndCurrentPortionOfNoncurrentBorrowings"
_CURRENT_PORTION = ("CurrentPortionOfNoncurrentBorrowings", "CurrentPortionOfLongtermBorrowings")
_SHORT_BORROWINGS = "ShorttermBorrowings"
_LEASE_LIABILITIES = "LeaseLiabilities"
_LEASE_PARTS = ("NoncurrentLeaseLiabilities", "CurrentLeaseLiabilities")
_DEBT_TAGS = frozenset(
    f"ifrs-full:{tag}"
    for tag in (
        _BORROWINGS,
        *_NONCURRENT_BORROWINGS,
        _CURRENT_BORROWINGS,
        *_CURRENT_PORTION,
        _SHORT_BORROWINGS,
        _LEASE_LIABILITIES,
        *_LEASE_PARTS,
    )
)


def esef_debt_parts(payload_text: str, report_id: str) -> dict[date, dict[str, EsefDebt]]:
    """De schuld met haar feiten, per balansdatum en valuta in één filing.

    Elke gerapporteerde balansdatum staat in de uitkomst, ook zonder bruikbare schuld.
    Een onvolledige of tegenstrijdige groep geeft geen waarde voor haar valuta.
    """
    try:
        payload = parse_payload(payload_text)
        if not isinstance(payload, dict):
            return {}
        info = _object(payload, "documentInfo", "documentInfo")
        namespaces = _object(info, "namespaces", "documentInfo.namespaces")
        facts = _object(payload, "facts", "facts")
    except InvalidDeliveryError:
        return {}
    groups: dict[date, dict[str, dict[str, set[Decimal]]]] = {}
    for fact_id, raw in facts.items():
        if not isinstance(raw, dict) or not isinstance(dimensions := raw.get("dimensions"), dict):
            continue
        concept, period = dimensions.get("concept"), dimensions.get("period")
        if not isinstance(period, str) or "/" in period:
            continue
        try:
            _, end = _xbrl_period(period, fact_id)
        except InvalidDeliveryError, OverflowError:
            continue
        currencies = groups.setdefault(end, {})
        if not (
            _CORE_ASPECTS.issuperset(dimensions)
            and isinstance(concept, str)
            and (name := _ifrs_name(namespaces, concept)) is not None
            and name in _DEBT_TAGS
        ):
            continue
        try:
            currency = _xbrl_currency(namespaces, dimensions.get("unit"), fact_id)
            value = _decimal(raw, "value", fact_id)
        except InvalidDeliveryError:
            continue
        if value is not None:
            group = currencies.setdefault(currency, {})
            group.setdefault(name.removeprefix("ifrs-full:"), set()).add(value)
    return {
        day: {
            currency: debt
            for currency, tags in currencies.items()
            if (debt := _esef_debt_sources(report_id, tags)) is not None
        }
        for day, currencies in groups.items()
    }


def _esef_debt_sources(report_id: str, tags: Mapping[str, set[Decimal]]) -> EsefDebt | None:
    if any(len(values) > 1 for values in tags.values()):
        return None
    loans: tuple[str, ...]
    if _BORROWINGS in tags:
        loans = (_BORROWINGS,)
    else:
        noncurrent = next((tag for tag in _NONCURRENT_BORROWINGS if tag in tags), None)
        current: tuple[str, ...]
        if _CURRENT_BORROWINGS in tags:
            current = (_CURRENT_BORROWINGS,)
        else:
            portion = next((tag for tag in _CURRENT_PORTION if tag in tags), None)
            current = tuple(
                tag for tag in (portion, _SHORT_BORROWINGS) if tag is not None and tag in tags
            )
        if noncurrent is None or not current:
            return None
        loans = (noncurrent, *current)
    leases = (
        (_LEASE_LIABILITIES,)
        if _LEASE_LIABILITIES in tags
        else tuple(tag for tag in _LEASE_PARTS if tag in tags)
    )
    sources = tuple(
        SnapshotSource("esef", report_id, f"ifrs-full:{tag}", next(iter(tags[tag])))
        for tag in (*loans, *leases)
    )
    try:
        return sum((source.value for source in sources), Decimal(0)), sources
    except ArithmeticError:
        return None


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


# Getagde gewogen aantallen gaan vóór de EPS-toelichting (esef-tags-en-grote-jaarverslagen).
_SHARE_TAGS = {
    "ifrs-full:WeightedAverageShares": "gewogen_gemiddeld_aantal_aandelen",
    "ifrs-full:AdjustedWeightedAverageShares": "gewogen_gemiddeld_aantal_aandelen_verwaterd",
}


def tagged_shares(
    namespaces: Mapping[str, object], facts: Mapping[str, object]
) -> tuple[FinancialObservation, ...]:
    """Gewoon en verwaterd gewogen gemiddeld aantal aandelen uit hun tags: niet-dimensionaal,
    in aandelen, positief en over een boekjaar. Twee verschillende waarden voor één periode
    geven geen waarneming; een nil- of onleesbaar feit telt niet."""
    values: dict[tuple[str, date, date], set[Decimal]] = {}
    paths: dict[tuple[str, date, date], str] = {}
    for fact_id, raw in facts.items():
        dimensions = raw.get("dimensions") if isinstance(raw, dict) else None
        if not isinstance(raw, dict) or not isinstance(dimensions, dict):
            continue
        concept, period, unit = (dimensions.get(k) for k in ("concept", "period", "unit"))
        if not isinstance(concept, str) or not isinstance(period, str):
            continue
        name = _SHARE_TAGS.get(_ifrs_name(namespaces, concept) or "")
        if name is None or not _CORE_ASPECTS.issuperset(dimensions):
            continue
        if not isinstance(unit, str) or "/" in unit or unit.rpartition(":")[2] != "shares":
            continue
        try:
            start, end = _xbrl_period(period, f"facts.{fact_id}")
            value = _decimal(raw, "value", f"facts.{fact_id}")
        except InvalidDeliveryError:
            continue
        if value is None or value <= 0 or start is None:
            continue
        if (end - start).days + 1 in _YEAR_DAYS:
            values.setdefault((name, start, end), set()).add(value)
            paths[name, start, end] = f"{concept} {period}"
    return tuple(
        FinancialObservation(
            concept=name,
            period_kind="boekjaar",
            provider_key=end,
            value=min(found),
            unit="aantal",
            currency=None,
            source_path=paths[name, start, end],
            period_start=start,
        )
        for (name, start, end), found in sorted(values.items(), key=lambda item: item[0][2])
        if len(found) == 1
    )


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


# --- Underlying bedrijfsresultaat uit de segmenttoelichting -----------------------------

_SEGMENT_BLOCK = "ifrs-full:DisclosureOfEntitysReportableSegmentsExplanatory"
_OPERATING_LABELS = ("operating income", "operating income (loss)")
_UNDERLYING_LABELS = ("underlying operating income", "underlying operating income (loss)")

# Tabelrijen met de oorspronkelijke kolomnummers uit de gedeelde HTML-parser.
type _TableRow = dict[int, str]


def underlying_operating_income(
    namespaces: Mapping[str, object],
    facts: Mapping[str, object],
    financials: Sequence[FinancialObservation],
    tagged_leis: set[str],
) -> tuple[FinancialObservation, ...]:
    """Koppel een segmenttabel aan een getagd boekjaar en controleer het groepstotaal."""
    try:
        anchors = [
            item
            for item in financials
            if item.concept == "bedrijfsresultaat_ifrs" and item.currency == "EUR"
        ]
        if not anchors or len(tagged_leis) != 1:
            return ()
        tables = _segment_tables(namespaces, facts, next(iter(tagged_leis)))
        if not tables:
            return ()
        rounding = _esef_rounding(namespaces, facts)
        # Eerst per boekjaar de tabellen tellen die op het getagde bedrijfsresultaat passen.
        candidates: dict[date, list[tuple[str, list[_TableRow], int]]] = {}
        for path, rows in tables:
            operating = [row for row in rows if _label(row)[1] in _OPERATING_LABELS]
            years = [
                anchor
                for anchor in anchors
                if any(_matches_operating(row, anchor, rounding) for row in operating)
            ]
            for anchor in years:
                candidates.setdefault(anchor.provider_key, []).append((path, rows, len(years)))
        # Pas bij precies één kandidaat bepalen kop, laatste cel en som of er een waarde is.
        return tuple(
            item
            for anchor in anchors
            if len(found := candidates.get(anchor.provider_key, [])) == 1
            and found[0][2] == 1
            and (item := _underlying_total(anchor, found[0][0], found[0][1])) is not None
        )
    except Exception:  # een fout in het tekstblok raakt de getagde feiten nooit
        return ()


def _segment_tables(
    namespaces: Mapping[str, object], facts: Mapping[str, object], lei: str
) -> list[tuple[str, list[_TableRow]]]:
    tables: list[tuple[str, list[_TableRow]]] = []
    for raw in facts.values():
        dimensions = raw.get("dimensions") if isinstance(raw, dict) else None
        if not isinstance(raw, dict) or not isinstance(dimensions, dict):
            continue
        concept, period = dimensions.get("concept"), dimensions.get("period")
        if (
            not _TEXT_ASPECTS.issuperset(dimensions)
            or not isinstance(concept, str)
            or not esef_segment_block(namespaces, concept)
            or not isinstance(entity := dimensions.get("entity"), str)
            or entity.rpartition(":")[2] != lei
            or not isinstance(period, str)
            or not isinstance(html := raw.get("value"), str)
        ):
            continue
        rows: dict[int, dict[int, _TableRow]] = {}
        for table, row, column, content in _table_cells(html):
            rows.setdefault(table, {}).setdefault(row, {})[column] = content
        tables.extend(
            (f"{concept} {period} tabel {table}", list(by_row.values()))
            for table, by_row in rows.items()
        )
    return tables


def _matches_operating(
    row: _TableRow,
    anchor: FinancialObservation,
    rounding: Mapping[str, Decimal | None],
) -> bool:
    group = max(row)
    if group <= _label(row)[0]:
        return False
    total = _read_cell("", row[group], english=True)
    tagged_margin = rounding.get(anchor.source_path)
    if total is None or tagged_margin is None:
        return False
    ((value, margin),) = total.readings
    value = -value if total.negative else value
    return abs(value.scaleb(6) - anchor.value) <= max(margin.scaleb(6), tagged_margin)


def _label(row: _TableRow) -> tuple[int, str]:
    """Kolom en tekst van de eerste niet-lege cel, in kleine letters; een lege rij: (0, "")."""
    for column in sorted(row):
        if text := row[column]:
            return column, text.casefold()
    return 0, ""


def _underlying_total(
    anchor: FinancialObservation, path: str, rows: list[_TableRow]
) -> FinancialObservation | None:
    operating = [row for row in rows if _label(row)[1] in _OPERATING_LABELS]
    underlying = [row for row in rows if _label(row)[1] in _UNDERLYING_LABELS]
    if len(operating) != 1 or len(underlying) != 1:
        return None
    group = max(operating[0])
    if not any(_label(row)[1] == "€ million" and max(row) == group for row in rows):
        return None
    row = underlying[0]
    label = _label(row)[0]
    if max(row) != group or group - label < 2:
        return None
    amounts = []
    for column in sorted(column for column in row if column > label):
        cell = _read_cell("", row[column], english=True)
        if cell is None:
            return None
        ((value, _),) = cell.readings
        amounts.append(-value if cell.negative else value)
    if amounts[-1] != sum(amounts[:-1]):
        return None
    return FinancialObservation(
        concept="underlying_bedrijfsresultaat",
        period_kind="boekjaar",
        provider_key=anchor.provider_key,
        value=_whole(amounts[-1].scaleb(6)),
        unit="bedrag",
        currency=anchor.currency,
        source_path=f"{path} {row[label]}",
        period_start=anchor.period_start,
    )


def _columns(where: str, html: str) -> list[list[_Cell]]:
    """De cellen met getal per tabelkolom van het blok."""
    columns: dict[tuple[int, int], list[_Cell]] = {}
    for table, row, column, text in _table_cells(html):
        cell = _read_cell(f"{where} tabel {table} rij {row} kolom {column}", text)
        if cell is not None:
            columns.setdefault((table, column), []).append(cell)
    return list(columns.values())


def _table_cells(html: str) -> list[tuple[int, int, int, str]]:
    parser = _TableCells()
    parser.feed(html)
    parser.close()
    return parser.cells


def _read_cell(where: str, text: str, *, english: bool = False) -> _Cell | None:
    """Een getal met punt of komma als decimaalteken, met of zonder teken, haakjes of
    voetnootteken. Bij `english` geldt alleen de Engelse schrijfwijze. Geen getal: None."""
    match = _CELL_NUMBER.fullmatch(text)
    if match is None or (match[1] is None) != (match[4] is None):
        return None
    number = match[3]
    written: set[str] = set()
    if _PLAIN.fullmatch(number):
        written.add(number)
    if _ENGLISH.fullmatch(number):
        written.add(number.replace(",", ""))
    if not english and _DUTCH.fullmatch(number):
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
        self._structure: list[str] = []  # open table, tr, td en th, binnenste laatst
        self._open: list[list[int]] = []  # per open tabel: nummer, rij, volgende kolom
        self._text: list[list[str] | None] = []  # per open tabel: tekst van de open cel
        self._at: list[tuple[int, int, int]] = []  # per open tabel: plek van de open cel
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
            self._text[-1] = None
        elif tag == "table":
            self._open.pop()
            self._text.pop()
            self._at.pop()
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


def gross_profit_checks(
    payload_text: str, report_id: str, *, net: bool = True
) -> tuple[FilingCheck, ...]:
    """Per jaarperiode en valuta van deze filing: `Revenue - CostOfSales = GrossProfit`,
    met `net` de omzet zonder accijns van `net_revenue`, zoals de normalisatie haar opslaat
    (vanaf rapportversie 9); zonder `net` de omzet van een oudere normalisatie.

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
    amounts = filing_amounts(namespaces, facts, entity=True) if net else {}
    return tuple(
        _gross_profit(report_id, key, groups[key], amounts.get(key, []))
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


def _gross_profit(
    report_id: str, key: _CheckKey, facts: list[_CheckFact], amounts: Sequence[Amount]
) -> FilingCheck:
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
            path, decimals = fact.path, fact.decimals
            if role == "omzet":  # zonder accijns, zoals de ESEF-normalisatie
                value, path, used = net_revenue(value, path, amounts)
                decimals = decimals if used is None else used.decimals
            chosen[role] = (value, _distance(decimals), path)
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
