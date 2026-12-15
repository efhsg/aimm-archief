"""Bronverzoeken buiten de opslagtransactie."""

import json
import re
from collections.abc import Callable
from dataclasses import replace
from datetime import date
from decimal import Decimal
from typing import Protocol

from iso4217 import Currency

from aimm.evidence.contracts import (
    FX_DATASET,
    PROVIDER,
    SEARCH_QUERY_MAX_LENGTH,
    SEARCH_QUERY_MIN_LENGTH,
    SEC_COMPANYFACTS_URL,
    EodhdDataset,
    HeadlessReading,
    IdentityCandidate,
    IdentitySearch,
    InstrumentMatch,
    InvalidSearchQueryError,
    ListingProposal,
    ProviderRequest,
    ProviderResponse,
    ReportDelivery,
    ReportFinding,
    ReportingIdentifier,
    ReportReference,
    ReportSearchRequest,
    SearchExchange,
    SearchFailedError,
    SearchUnavailableError,
    WebPage,
    quote_subunit,
    years_back,
)
from aimm.evidence.contracts import fx_code as fx_code  # noqa: PLC0414 — publieke voordeur

_DIVIDENDS_FROM = date(2016, 1, 1)
_PRICE_YEARS = 5
_HTTP_OK = 200


class EodhdPort(Protocol):
    def fetch(self, request: ProviderRequest) -> ProviderResponse:
        """Precies één request; fouten komen terug in het antwoord, niet als uitzondering."""
        ...


class SearchPort(Protocol):
    def search(self, query: str, exchange: str | None = None) -> ProviderResponse:
        """Precies één zoekrequest; fouten komen terug in het antwoord, niet als uitzondering."""
        ...


class ReportingSource(Protocol):
    """Het register van gedeponeerde rapportages van één regio.

    Beide operaties geven ReportingSourceUnavailableError als het register of de
    identiteitsdienst geen bruikbaar antwoord geeft; nooit een leeg resultaat.
    """

    @property
    def provider(self) -> str:
        """De leverancier van de identifiers die deze bron levert."""
        ...

    def find_identity(self, name: str, isin: str) -> list[IdentityCandidate]:
        """Kandidaten op naam, met de controles ISIN-koppeling en rapportages aanwezig."""
        ...

    def find_reports(
        self, identifier: ReportingIdentifier, period_from: date, period_until: date
    ) -> list[ReportReference]:
        """Rapportages met een periode-einde in het bereik, grenzen inclusief."""
        ...

    def fetch_report(self, reference: ReportReference) -> ReportDelivery:
        """De ruwe levering van één rapportage; ReportingSourceUnavailableError als de
        download mislukt, InvalidDeliveryError als de inhoud onleesbaar is."""
        ...


class ReportFinder(Protocol):
    """Eén bron van de bronnenketen die kandidaat-URL's van rapporten noemt
    (rapporten-zoeken): de SEC-index (`sec`) of een headless modelbeurt met alleen de
    zoektool van de provider (`source` is dan de provider).

    Geen lokale tool, database of leverancier; de bron haalt zelf geen document op. Een
    verwacht falen (CLI-fout, ontbrekende login, time-out, een schema-ongeldig antwoord, een
    lokale tool, een onleesbare index) wordt een uitkomst met reden. Application roept `find`
    buiten een open transactie aan.
    """

    @property
    def source(self) -> str: ...

    def find(self, request: ReportSearchRequest) -> ReportFinding: ...


class WebSource(Protocol):
    """Haalt één URL veilig op; kent geen aandeel, document of database."""

    def fetch(self, url: str) -> WebPage:
        """Het antwoord; WebSourceRefusedError bij een geweigerde URL, geweigerd adres,
        niet-ondersteund mediatype of te groot antwoord, WebSourceUnavailableError als de
        bron niet bereikbaar is of een fout geeft."""
        ...


def provider_request(dataset: EodhdDataset, code: str, today: date) -> ProviderRequest:
    """Het begrensde request per dataset: koersen vijf jaar, dividenden vanaf 2016."""
    if dataset in ("eod", FX_DATASET):
        # Een wisselkoers heeft dezelfde vorm en hetzelfde venster als de koersen.
        start = years_back(today, _PRICE_YEARS)
        return ProviderRequest(
            dataset,
            code,
            "eod/{code}",
            None,
            {"from": start.isoformat(), "to": today.isoformat(), "fmt": "json"},
            start,
            today,
        )
    if dataset == "div":
        return ProviderRequest(
            dataset,
            code,
            "div/{code}",
            None,
            {"from": _DIVIDENDS_FROM.isoformat(), "fmt": "json"},
            _DIVIDENDS_FROM,
            None,
        )
    if dataset == "splits":
        return ProviderRequest(dataset, code, "splits/{code}", None, {"fmt": "json"}, None, None)
    return ProviderRequest(
        dataset, code, "v1.1/fundamentals/{code}", "v1.1", {"fmt": "json"}, None, None
    )


def primary_listing_request(
    request: ProviderRequest, response: ProviderResponse
) -> ProviderRequest | None:
    """Het fundamentals-request voor de hoofdnotering als de levering in
    `General.PrimaryTicker` een andere code noemt (bugfix dataset-voor-elk-aandeel): de
    fundamentals horen bij de onderneming, en een tweede notering heeft bij EODHD vaak maar een
    deel van de jaarcijfers. None bij een andere dataset, een mislukte of onleesbare levering,
    of dezelfde code."""
    if request.dataset != "fundamentals" or response.http_status != _HTTP_OK:
        return None
    try:
        code = json.loads(response.body or b"")["General"]["PrimaryTicker"]
    except ValueError, TypeError, KeyError:
        return None
    if not isinstance(code, str) or not code.strip() or code.strip() == request.code:
        return None
    return replace(request, code=code.strip())


# Bron: EODHD /api/exchanges-list/ (6 december 2026), codes met precies één OperatingMIC.
_EXCHANGE_MIC = {
    "AS": "XAMS",
    "AT": "ASEX",
    "AU": "XASX",
    "BA": "XBUE",
    "BC": "XCAS",
    "BK": "XBKK",
    "BR": "XBRU",
    "BUD": "XBUD",
    "CC": "CRYP",
    "CM": "XCOL",
    "CO": "XCSE",
    "DSE": "XDAR",
    "DU": "XDUS",
    "EGX": "NILX",
    "F": "XFRA",
    "FOREX": "CDSL",
    "GSE": "XGHA",
    "HA": "XHAN",
    "HE": "XHEL",
    "HM": "XHAM",
    "IR": "XDUB",
    "JK": "XIDX",
    "JSE": "XJSE",
    "KAR": "XKAR",
    "KLSE": "XKLS",
    "KO": "XKRX",
    "KQ": "XKRX",
    "LIM": "XLIM",
    "LS": "XLIS",
    "LSE": "XLON",
    "LU": "XLUX",
    "LUSE": "XLUS",
    "MC": "BMEX",
    "MSE": "XMSW",
    "MU": "XMUN",
    "MX": "XMEX",
    "NEO": "NEOE",
    "OL": "XOSL",
    "PA": "XPAR",
    "PR": "XPRA",
    "PSE": "XPHS",
    "RO": "XBSE",
    "RSE": "RSEX",
    "SA": "BVMF",
    "SEM": "XMAU",
    "SHE": "XSHE",
    "SHG": "XSHG",
    "SN": "XSGO",
    "ST": "XSTO",
    "STU": "XSTU",
    "SW": "XSWX",
    "TO": "XTSE",
    "TW": "XTAI",
    "TWO": "ROCO",
    "USE": "XUGA",
    "V": "XTSX",
    "VFEX": "VFEX",
    "VI": "XWBO",
    "VN": "XSTC",
    "WAR": "XWAR",
    "XBOT": "XBOT",
    "XETRA": "XETR",
    "XNAI": "XNAI",
    "XNSA": "XNSA",
    "XZIM": "XZIM",
    "ZSE": "XZAG",
}
# EODHD-beurscode naar beursnaam, voor de keuze van de notering; `US` zonder één beurs.
_EXCHANGE_NAME = {
    "AS": "Euronext Amsterdam",
    "BR": "Euronext Brussel",
    "PA": "Euronext Parijs",
    "LSE": "London Stock Exchange",
    "XETRA": "Xetra",
    "F": "Frankfurt",
    "STU": "Stuttgart",
    "US": "Verenigde Staten",
}
_COMMON_STOCK = "Common Stock"


def search_query(raw: str) -> str:
    """De getrimde zoekterm; InvalidSearchQueryError als die te kort of te lang is."""
    query = raw.strip()
    if not SEARCH_QUERY_MIN_LENGTH <= len(query) <= SEARCH_QUERY_MAX_LENGTH:
        raise InvalidSearchQueryError(
            f"Gebruik een zoekterm van {SEARCH_QUERY_MIN_LENGTH} tot en met "
            f"{SEARCH_QUERY_MAX_LENGTH} tekens."
        )
    return query


def search_exchanges() -> list[SearchExchange]:
    """De ondersteunde beursfilters, in volgorde van de keuzelijst."""
    return [SearchExchange(code, name) for code, name in _EXCHANGE_NAME.items()]


def search_instruments(
    provider: SearchPort | None, raw_query: str, exchange: str | None = None
) -> list[InstrumentMatch]:
    """Eén zoekrequest; gewone aandelen per ISIN, in volgorde van het antwoord.

    Elke leverancierscode staat één keer per ISIN; bij een dubbele treffer blijft de
    primaire, anders de eerste. Een ongeldige zoekterm doet geen request. Een fout of
    onleesbaar antwoord geeft SearchFailedError met een vaste melding. Slaat niets op.
    """
    if exchange is not None and exchange not in _EXCHANGE_NAME:
        raise InvalidSearchQueryError("Kies een geldige beurs.")
    if provider is None:
        raise SearchUnavailableError
    response = provider.search(search_query(raw_query), exchange)
    if response.body is None:
        raise SearchFailedError(response.error or "geen antwoord van de leverancier")
    if response.http_status != _HTTP_OK:
        raise SearchFailedError(f"de leverancier gaf HTTP {response.http_status}")
    try:
        items = json.loads(response.body)
    except ValueError:
        raise SearchFailedError("onleesbaar antwoord van de leverancier") from None
    if not isinstance(items, list):
        raise SearchFailedError("onleesbaar antwoord van de leverancier")
    groups: dict[str, tuple[str, dict[str, ListingProposal]]] = {}
    for item in items:
        found = _search_hit(item)
        if found is not None:
            isin, name, listing = found
            listings = groups.setdefault(isin, (name, {}))[1]
            known = listings.get(listing.provider_code)
            if known is None or (listing.primary and not known.primary):
                listings[listing.provider_code] = listing
    return [
        InstrumentMatch(
            isin,
            name,
            tuple(sorted(listings.values(), key=lambda listing: not listing.primary)),
        )
        for isin, (name, listings) in groups.items()
    ]


def lookup_listing_mic(provider: EodhdPort, code: str) -> str:
    """Vraagt de operating MIC op met één fundamentals-request en slaat niets op."""
    request = ProviderRequest(
        "fundamentals",
        code,
        "v1.1/fundamentals/{code}",
        "v1.1",
        {"filter": "General::OperatingMIC", "fmt": "json"},
        None,
        None,
    )
    response = provider.fetch(request)
    if response.http_status != _HTTP_OK or response.body is None:
        raise SearchFailedError("geen bruikbaar antwoord van de leverancier")
    try:
        mic = json.loads(response.body)
    except ValueError:
        raise SearchFailedError("onleesbaar antwoord van de leverancier") from None
    if not isinstance(mic, str) or not re.fullmatch(r"[A-Z0-9]{4}", mic):
        raise SearchFailedError("de leverancier gaf geen geldige MIC")
    return mic


def find_reporting_identity(
    source: ReportingSource, raw_name: str, raw_isin: str
) -> IdentitySearch:
    """Zoek de onderneming bij de rapportagebron; slaat niets op.

    Een ongeldige zoekterm of ISIN geeft InvalidSearchQueryError zonder request.
    Kandidaten met beide controles staan bovenaan (verder in de volgorde van de bron); is
    er precies één, dan is die voorgeselecteerd.
    """
    name = search_query(raw_name)
    isin = raw_isin.strip().upper()
    if not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{9}[0-9]", isin):
        raise InvalidSearchQueryError("Het effect heeft geen geldige ISIN.")
    found = source.find_identity(name, isin)
    candidates = sorted(found, key=lambda c: not (c.isin_linked and c.has_reports))
    both = [c for c in candidates if c.isin_linked and c.has_reports]
    notices: list[str] = []
    if not candidates:
        notices.append("Geen treffer bij het register; probeer een andere naam.")
    elif not any(c.isin_linked for c in candidates):
        notices.append(
            "Geen kandidaat is aan de ISIN van het effect gekoppeld; controleer de keuze."
        )
    elif not both:
        notices.append("Geen kandidaat met ISIN-koppeling heeft rapportages in het register.")
    elif len(both) > 1:
        notices.append("Meer dan één kandidaat heeft beide controles; kies zelf.")
    return IdentitySearch(
        tuple(candidates), both[0].identifier if len(both) == 1 else None, tuple(notices)
    )


def find_reports(
    source: ReportingSource,
    identifier: ReportingIdentifier,
    period_from: date,
    period_until: date,
) -> list[ReportReference]:
    """Rapportages met een periode-einde binnen het bereik, grenzen inclusief, op periode."""
    reports = source.find_reports(identifier, period_from, period_until)
    return sorted(
        (r for r in reports if period_from <= r.period_end <= period_until),
        key=lambda r: (r.period_end, r.registered_at, r.source_id),
    )


def _search_hit(item: object) -> tuple[str, str, ListingProposal] | None:
    """ISIN, naam en notering van een gewoon aandeel; None voor iets anders of onvolledigs."""
    if not isinstance(item, dict):
        return None
    text = {
        key: value.strip() if isinstance(value, str) else ""
        for key, value in item.items()
        if isinstance(key, str)
    }
    isin = text.get("ISIN", "").upper()
    symbol, exchange = text.get("Code", ""), text.get("Exchange", "")
    if text.get("Type") != _COMMON_STOCK or not (isin and symbol and exchange):
        return None
    raw_currency = text.get("Currency", "")
    currency, quote_unit = quote_subunit(raw_currency) or (_iso_currency(raw_currency), Decimal(1))
    listing = ListingProposal(
        symbol=symbol,
        exchange_code=exchange,
        mic=_EXCHANGE_MIC.get(exchange.upper()),
        currency=currency,
        quote_unit=quote_unit if currency else None,
        provider=PROVIDER,
        provider_code=f"{symbol}.{exchange}",
        primary=item.get("isPrimary") is True,
        exchange_name=_EXCHANGE_NAME.get(exchange.upper()),
        previous_close=_positive_number(item.get("previousClose")),
        previous_close_date=_iso_date(text.get("previousCloseDate", "")),
        close_currency=text.get("Currency") or None,
    )
    return isin, text.get("Name", ""), listing


def _positive_number(raw: object) -> Decimal | None:
    """Een JSON-getal groter dan nul; een tekst, boolean, NaN of oneindig niet."""
    if isinstance(raw, bool) or not isinstance(raw, int | float):
        return None
    value = Decimal(str(raw))
    return value if value.is_finite() and value > 0 else None


def _iso_date(raw: str) -> date | None:
    """Een datum als JJJJ-MM-DD; anders None."""
    try:
        return date.fromisoformat(raw) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw) else None
    except ValueError:
        return None


def _iso_currency(raw: str) -> str | None:
    """Alleen een ISO 4217-code van drie hoofdletters; `GBX` en `ZAc` niet."""
    if not re.fullmatch(r"[A-Z]{3}", raw):
        return None
    try:
        Currency(raw)
    except ValueError:
        return None
    return raw


class MarketSearch(Protocol):
    def read_json(self, schema: dict[str, object], text: str) -> HeadlessReading: ...


def search_market(source: MarketSearch, schema: dict[str, object], text: str) -> HeadlessReading:
    return source.read_json(schema, text)


def download(web: WebSource, url: str) -> WebPage:
    return web.fetch(url)


def search_reports(finder: ReportFinder, request: ReportSearchRequest) -> ReportFinding:
    return finder.find(request)


def fetch_report(source: ReportingSource, reference: ReportReference) -> ReportDelivery:
    return source.fetch_report(reference)


def fetch_dataset(provider: EodhdPort, request: ProviderRequest) -> ProviderResponse:
    return provider.fetch(request)


def fetch_sec(
    fetch: Callable[[ProviderRequest], ProviderResponse], cik: str
) -> tuple[ProviderRequest, ProviderResponse]:
    request = ProviderRequest(
        "sec", cik, SEC_COMPANYFACTS_URL.format(cik=cik), None, {}, None, None
    )
    return request, fetch(request)
