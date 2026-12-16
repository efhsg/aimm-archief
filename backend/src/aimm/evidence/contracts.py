"""Publieke Evidence-contracten: import, ruwe levering en feiten, zonder opslagdetails."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import BinaryIO, Literal, get_args
from uuid import UUID

from aimm.ai.contracts import FIGURE_REASON_MAX_LENGTH as FIGURE_REASON_MAX_LENGTH  # noqa: PLC0414
from aimm.ai.contracts import AiUsage as AiUsage  # noqa: PLC0414
from aimm.ai.contracts import FigureProvider as FigureProvider  # noqa: PLC0414
from aimm.ai.contracts import HeadlessReading as HeadlessReading  # noqa: PLC0414

Dataset = Literal["eod", "div", "splits", "fundamentals"]
DATASETS: tuple[Dataset, ...] = ("eod", "div", "splits", "fundamentals")
# Dataset van een gedeponeerde rapportage (rapportagebron); los van `Dataset`, dat het
# HTTP-leespad van EODHD beschrijft.
ReportDataset = Literal["esef"]
# Wat Evidence van EODHD bewaart: de datasets van een notering en de dagelijkse wisselkoers
# van noteringsvaluta naar rekenvaluta (besluit valuta, punt 3). De wisselkoers hangt aan de
# slotkoersnotering, maar is geen dataset die het HTTP-leespad van EODHD per notering toont.
EodhdDataset = Dataset | Literal["wisselkoers"]
CompanyDataset = Dataset | Literal["sec"]
StoredDataset = EodhdDataset | Literal["sec"]
FX_DATASET: Literal["wisselkoers"] = "wisselkoers"
SEC_COMPANYFACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"

# published: nieuwe of opnieuw geldige levering is de actuele dataset; unchanged: gelijke
# inhoud als de actuele levering, alleen de controle is geregistreerd; failed: de actuele
# dataset blijft wat hij was.
ImportOutcome = Literal["published", "unchanged", "failed"]
Freshness = Literal["current", "stale", "missing"]
CapitalActionKind = Literal["dividend", "split"]

PROVIDER = "eodhd"

# Actualiteitsregel per dataset: zo lang na de laatste geslaagde import (ook een controle
# zonder wijziging) geldt de lokale dataset als actueel. Een gewone leesactie importeert
# nooit; een import zonder --force slaat een actuele dataset over.
MAX_AGE: Mapping[StoredDataset, timedelta] = {
    "eod": timedelta(days=1),  # slotkoersen: één handelsdag
    "wisselkoers": timedelta(days=1),  # wisselkoersen: Marktgegevens haalt telkens op
    "div": timedelta(days=7),  # dividenden worden weken vooraf aangekondigd
    "splits": timedelta(days=30),  # splitsingen zijn zeldzaam
    # Jaar- en kwartaalcijfers: één dag, zodat een snapshot een nieuw kwartaal meeneemt
    # (bugfix snapshot-op-actuele-bedrijfsdata).
    "fundamentals": timedelta(days=1),
    "sec": timedelta(days=1),  # dezelfde actualiteitsweergave als fundamentals
}

# Verhoog bij een inhoudelijke wijziging van de normalisatie: bestaande ruwe leveringen
# kunnen dan opnieuw genormaliseerd worden zonder nieuwe leveranciersrequest.
# Versie 6 (spec 50): valuta uit de eigen EODHD-rij per financieel bedrag.
# Versie 8: afzonderlijke leases bij een schuldtotaal dat alleen de leningen bevat.
NORMALIZATION_VERSION = 8
# Versie 2 (bugfix werkkapitaal-contractverplichtingen): kortlopende contractverplichtingen.
# Versie 3 (bugfix eodhd-sec-schuld-en-rentebaten): rentebaten en bruto schuld met leases.
# Versie 4 (bugfix peildatum-uitkeringsrendement-en-index): betaald dividend uit de 10-K.
# Versie 5 (bugfix kwartaal-uit-sec-10q): 10-Q-feiten, handelsvorderingen en kas.
SEC_NORMALIZATION_VERSION = 5
# Hetzelfde voor de normalisatie van een rapportage (de mappingtabel per taxonomie).
# Versie 8 (spec 41): betaalde rente buiten CFO uit ESEF.
# Versie 9 (bugfix valuta-als-woord-en-omzet-zonder-accijns): netto-omzet zonder accijns.
# Versie 10 (spec 55): totale capex en nettowinst uit ESEF.
# Versie 11 (bugfix werkkapitaal-contractverplichtingen): kortlopende contractverplichtingen.
# Versie 12: bruto inkoop naast de netto kasstroom.
REPORT_NORMALIZATION_VERSION = 12
# De melding van het snapshot als ESEF of de 10-K contractverplichtingen tagt zonder
# kortlopend totaal (bugfix werkkapitaal-contractverplichtingen).
CONTRACT_NOTICE = "contractverplichtingen getagd, maar niet als kortlopend totaal"
# Actualiteitsregel per rapportage; `--force` haalt opnieuw op.
REPORT_MAX_AGE = timedelta(days=30)


# Importparameter met de code van de gekozen notering bij fundamentals van de hoofdnotering.
PRIMARY_LISTING_OF = "listing_code"


@dataclass(frozen=True, slots=True)
class ImportTarget:
    """De notering waarvoor geïmporteerd wordt, met haar leverancierscode, valuta en
    koerseenheid (0,01 bij een notering in pence). Bij een wisselkoers is `code` het
    valutapaar (`EURUSD.FOREX`) en `currency` de rekenvaluta."""

    listing_id: UUID
    code: str
    currency: str
    quote_unit: Decimal = Decimal(1)


@dataclass(frozen=True, slots=True)
class ProviderRequest:
    """Eén leveranciersrequest, zonder sleutel: de adapter voegt die pas bij verzenden toe."""

    dataset: StoredDataset
    code: str
    endpoint: str
    endpoint_version: str | None
    parameters: Mapping[str, str]
    period_from: date | None
    period_to: date | None


@dataclass(frozen=True, slots=True)
class ProviderResponse:
    """Antwoord van de leverancier; `body` is None als er geen antwoord kwam.

    De adapter verwijdert de sleutel uit de inhoud en uit `error`.
    """

    fetched_at: datetime
    http_status: int | None
    body: bytes | None
    request_count: int
    error: str | None = None


@dataclass(frozen=True, slots=True)
class ImportRecord:
    id: UUID
    provider: str
    listing_id: UUID
    provider_code: str
    dataset: StoredDataset
    endpoint: str
    endpoint_version: str | None
    parameters: Mapping[str, str]
    period_from: date | None
    period_to: date | None
    fetched_at: datetime
    http_status: int | None
    request_count: int
    outcome: ImportOutcome
    error: str | None
    delivery_id: UUID | None
    content_hash: str | None
    fact_count: int
    normalization_version: int | None


@dataclass(frozen=True, slots=True)
class DeliveryRevision:
    delivery_id: UUID
    normalization_version: int
    fetched_at: datetime
    recorded_at: datetime


@dataclass(frozen=True, slots=True)
class ImportPoging:
    listing_id: UUID
    dataset: StoredDataset | ReportDataset
    rapport: str | None
    provider: str
    fetched_at: datetime
    recorded_at: datetime
    period_to: date | None
    outcome: ImportOutcome
    error: str | None
    rapport_geregistreerd: datetime | None = None
    in_selectie: bool = True
    boekjaareinde: date | None = None
    # De hoofdnotering waarvan deze fundamentalsimport kwam (`PRIMARY_LISTING_OF`), anders None.
    hoofdnotering: str | None = None


@dataclass(frozen=True, slots=True)
class DatasetStatus:
    """Actualiteit van één dataset van één notering.

    `last_success` is de import waarvan de levering de actuele dataset is; `last_failure`
    staat er alleen als die later kwam.
    """

    listing_id: UUID
    dataset: CompanyDataset
    freshness: Freshness
    current_until: datetime | None
    last_success: ImportRecord | None
    last_failure: ImportRecord | None
    stored_from: date | None = None
    stored_until: date | None = None


@dataclass(frozen=True, slots=True)
class PriceObservation:
    """Koers zoals verhandeld (`close`) en door de leverancier aangepast; valuta van de notering."""

    trade_date: date
    open: Decimal | None
    high: Decimal | None
    low: Decimal | None
    close: Decimal | None
    adjusted_close: Decimal | None
    volume: Decimal | None
    currency: str


@dataclass(frozen=True, slots=True)
class CapitalAction:
    """Dividend (onaangepast bedrag) of splitsing (teller/noemer); `ex_date` is de EODHD-`date`."""

    kind: CapitalActionKind
    ex_date: date
    declaration_date: date | None = None
    record_date: date | None = None
    payment_date: date | None = None
    dividend_period: str | None = None
    amount: Decimal | None = None
    currency: str | None = None
    numerator: Decimal | None = None
    denominator: Decimal | None = None


# Periodesoort van een leveranciersrij: `yearly`/`annual` is een boekjaar, `quarterly` een
# kwartaal. De sleutel is een kalenderlabel, geen einddatum van de periode.
FinancialPeriodKind = Literal["boekjaar", "kwartaal"]


@dataclass(frozen=True, slots=True)
class FinancialObservation:
    """Eén leverancierswaarde voor een begrip uit de catalogus, per leveranciersperiode.

    `provider_key` is de datum waaronder de leverancier de rij levert (canonical-validatie
    §3: een kalenderlabel); pas een expliciete periodekoppeling maakt er een verslagperiode
    van. `currency` is None alleen bij de eenheid `aantal`. `source_path` wijst de waarde aan
    in de ruwe levering.

    Uit een gedeponeerde rapportage: `provider_key` is de inclusieve einddatum,
    `period_start` de inclusieve begindatum van een stroom (None bij een stand) en
    `report_id` het bron-ID van de rapportage. Bij EODHD staat `period_start` alleen bij
    bewezen kwartaalstromen.
    """

    concept: str
    period_kind: FinancialPeriodKind
    provider_key: date
    value: Decimal
    unit: Literal["bedrag", "aantal", "fractie", "verhouding", "tekst"]
    currency: str | None
    source_path: str
    period_start: date | None = None
    report_id: str | None = None
    gross_buyback: Decimal | None = None
    # SEC-jaarfeiten worden bij selectie uit de gedateerde filings bepaald.
    lease_outside_cfo: bool | None = None
    filed_on: date | None = None


@dataclass(frozen=True, slots=True)
class NormalizedFacts:
    prices: tuple[PriceObservation, ...] = ()
    capital_actions: tuple[CapitalAction, ...] = ()
    financials: tuple[FinancialObservation, ...] = ()

    @property
    def count(self) -> int:
        return len(self.prices) + len(self.capital_actions) + len(self.financials)


# Een SEC-stroom telt als boekjaar bij 350 tot en met 380 dagen.
SEC_YEAR_DAYS = range(350, 381)


@dataclass(frozen=True, slots=True)
class SecFact:
    """Eén dimensieloos us-gaap-feit uit een oorspronkelijke 10-K of 10-Q."""

    tag: str
    unit: str
    start: date | None
    end: date
    value: Decimal | None

    @property
    def annual(self) -> bool:
        return self.start is None or (self.end - self.start).days + 1 in SEC_YEAR_DAYS


# Per oorspronkelijk bericht (indieningsdag, accession) haar feiten.
type SecFilings = dict[tuple[date, str], list[SecFact]]
# Een ESEF-schuldwaarde met de feiten waarop zij rust.
type EsefDebt = tuple[Decimal, tuple["SnapshotSource", ...]]


@dataclass(frozen=True, slots=True)
class DeliveryExtract:
    """Wat leesroutes en analyse uit één levering nodig hebben, opgeslagen door de
    normalisatie bij de levering en de normalisatieversie van haar dataset (bugfix
    trage-leesrequests). Een leespad leest dit, nooit de ruwe levering.

    Fundamentals: bedrijfscontext en CIK uit `General`, de reden buiten modelvorm, de valuta
    per boekjaar, de schulddelen per jaarbalans, de kwartaalbalansdata en per kwartaal de
    vroegste `filing_date`. ESEF: de rekenvaluta per periode-einde, de
    brutomargecontroles, de schulddelen en de balansdata met getagde
    contractverplichtingen. SEC: de 10-K-feiten per filing met hun datum.
    """

    country: str | None = None
    sector: str | None = None
    industry: str | None = None
    cik: str | None = None
    model_scope_reason: str | None = None
    year_currencies: Mapping[date, str | None] = field(default_factory=dict)
    debt_parts: Mapping[date, tuple[Decimal | None, ...]] = field(default_factory=dict)
    quarter_balance_keys: tuple[date, ...] = ()
    quarter_filing_dates: Mapping[date, date] = field(default_factory=dict)
    calculation_currencies: Mapping[date, str | None] = field(default_factory=dict)
    checks: tuple[FilingCheck, ...] = ()
    esef_debt: Mapping[date, Mapping[str, EsefDebt]] = field(default_factory=dict)
    contract_signals: frozenset[date] = frozenset()
    sec_filings: SecFilings = field(default_factory=dict)
    sec_quarters: SecFilings = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class DatasetContent:
    """De actuele dataset: status, en de feiten van de actuele levering."""

    status: DatasetStatus
    facts: NormalizedFacts


@dataclass(frozen=True, slots=True)
class ClosingPrice:
    """Slotkoers op één handelsdag."""

    trade_date: date
    close: Decimal


@dataclass(frozen=True, slots=True)
class CloseRange:
    """Laagste en hoogste slotkoers in een venster, uit de levering en bronrevisie van een
    vastgelegde koers; bij gelijke uitersten de recentste handelsdag. `listing_id` is de
    notering van de levering (None als Evidence haar niet kent)."""

    delivery_id: UUID
    listing_id: UUID | None
    low: ClosingPrice
    high: ClosingPrice


class CloseRangeSplitError(ValueError):
    """Het koersvenster bevat een splitsing waardoor de uitersten niet vergelijkbaar zijn."""


@dataclass(frozen=True, slots=True)
class LastClose:
    """De laatste koers met een slotkoers, in de valuta van de notering."""

    trade_date: date
    close: Decimal
    currency: str


@dataclass(frozen=True, slots=True)
class PriceSummary:
    """De koersen in `closes` beslaan standaard vijf jaar tot en met `last`, oplopend."""

    status: DatasetStatus
    last: LastClose | None
    closes: tuple[ClosingPrice, ...]


@dataclass(frozen=True, slots=True)
class SplitDelivery:
    """De splitsingen uit de laatste geslaagde splitsingsimport van een notering; ze zijn
    bewezen tot en met `known_until`, de lokale datum waarop die levering is opgehaald."""

    known_until: date
    actions: tuple[CapitalAction, ...]


@dataclass(frozen=True, slots=True)
class DividendYear:
    """Som van de dividenden per aandeel in één kalenderjaar van de ex-datum en één valuta.

    `amount` is None als een dividend van dat jaar en die valuta geen bedrag heeft; dan is de
    som onbekend. De valuta komt uit de normalisatie, die bij een dividend zonder geleverde
    valuta die van de notering invult.
    """

    year: int
    currency: str | None
    amount: Decimal | None


@dataclass(frozen=True, slots=True)
class LatestDividend:
    ex_date: date
    amount: Decimal | None
    currency: str | None


@dataclass(frozen=True, slots=True)
class DividendSummary:
    """Dividenden voor het overzicht: de laatste vijf volledige kalenderjaren, oplopend."""

    status: DatasetStatus
    years: tuple[DividendYear, ...]
    latest: LatestDividend | None


@dataclass(frozen=True, slots=True)
class MarketSummary:
    """Koers en dividend van één notering, alleen uit lokale gegevens."""

    prices: PriceSummary
    dividends: DividendSummary


@dataclass(frozen=True, slots=True)
class ImportResult:
    """`record` is None als de dataset actueel was en er geen request is gedaan."""

    record: ImportRecord | None
    status: DatasetStatus


class InvalidDeliveryError(ValueError):
    """De levering past niet bij de verwachte vorm; de melding noemt de plek."""

    # Het aantal requests van een rapportagedownload, als de bron het meldt.
    request_count: int | None = None


class ImportBusyError(Exception):
    """Er loopt al een import; er loopt er hoogstens één tegelijk."""


class MissingProviderIdentifierError(ValueError):
    """Het effect heeft geen (eenduidige) geldige leveranciersidentifier."""


# --- Begrippencatalogus en volledigheidscontrole (F2.7) ---------------------------------
# De catalogus zelf staat in `catalog.py`, de controle in `completeness.py`; beide zijn
# rekenkern zonder opslag of netwerk. Bron: canonical-validatie §2 en §5.

# Verwachte bron: E = leverancier (EODHD), D = document, H = handmatig. "E→D": de
# leverancier levert een waarde en een cijferrun leest het document; volgens de bronvolgorde
# (besluit D2) gaat het document voor en telt een leveranciersbedrag zonder document met een
# melding. Bij E wordt het document niet gelezen.
# "E+D": de leverancier levert een deel, het document de rest; "D/H": document of handmatig.
ExpectedSource = Literal["E", "D", "H", "E→D", "E+D", "D/H"]
# V = verplicht, O = optioneel. Catalogusversies tot en met 12 bewaarden ook V*.
Obligation = Literal["V", "O"]
SnapshotObligation = Literal["V", "V*", "O"]
Unit = Literal[
    "bedrag",
    "bedrag_per_aandeel",
    "aantal",
    "verhouding",
    "fractie",
    "wisselkoers",
    "weken",
    "tekst",
    "volgens_maatstaf",
]
# Teken: bij `niet-negatief` is een negatieve waarde ongeldig; bij een uitgave of last noemt
# de definitie dat positief de uitgave of last is.
Sign = Literal["niet-negatief", "vrij"]
ObservationSource = Literal["leverancier", "document", "handmatig", "sec"]
PeriodKind = Literal["boekjaar", "kwartaal", "reeks"]
CompletenessStatus = Literal["beschikbaar", "ontbrekend", "conflicterend", "ongeldig"]
CompletenessOutcome = Literal["volledig", "onvolledig"]


@dataclass(frozen=True, slots=True)
class PeriodRequirement:
    """Welke combinaties van periode of datum een begrip nodig heeft.

    Aantallen tellen terug vanaf de peildatum over afgesloten boekjaren uit ESEF en EODHD. Een reeks
    (koersen, dividenden) is één combinatie die het bereik tot de peildatum moet dekken:
    vanaf `series_from`, of `series_years` jaar terug.
    """

    description: str
    fiscal_years: int = 0
    year_ends: int = 0
    reference_date: bool = False
    series_from: date | None = None
    series_years: int = 0


@dataclass(frozen=True, slots=True)
class Concept:
    """Eén begrip uit de catalogus. Een bedrag telt in de rekenvaluta van het dossier; de
    catalogus kent geen vaste valuta (besluit valuta)."""

    key: str
    name: str
    definition: str
    unit: Unit
    periods: PeriodRequirement
    expected_source: ExpectedSource
    sign: Sign = "vrij"
    validity: Literal["onderneming", "valuta"] = "onderneming"


@dataclass(frozen=True, slots=True)
class ReportingPeriod:
    """Verslagperiode uit de boekjaarkalender, of een reeks (`kind` "reeks")."""

    kind: PeriodKind
    label: str
    start: date
    end: date

    @property
    def weeks(self) -> int:
        return ((self.end - self.start).days + 1) // 7


# Eén combinatie van begrip en periode (stroom) of datum (stand).
type CombinationKey = tuple[str, ReportingPeriod | date]


@dataclass(frozen=True, slots=True)
class Observation:
    """Eén waarneming voor een begrip: over een periode óf op een datum.

    `document_confirmed` zegt dat een waarde tegen het document is bevestigd;
    een waarneming uit een document is dat vanzelf. `quarterly` zegt dat de waarde uit een
    kwartaalrij komt, ook als het een stand op een boekjaareinde is. `esef` zegt dat een
    ESEF-waarde de waarde draagt: een ESEF-nul is geen leveranciersnul. Een SEC-nul heeft een
    vindplaats in de 10-K en valt buiten de validatie van onbevestigde EODHD-nullen.
    `derived` zegt dat de waarde is afgeleid (zoals de bruto schuld zonder leases): geen
    leveranciersnul.
    Bij een reeks (koersen, dividenden) staat de waarneming voor de hele reeks; `value`
    verwijst dan naar die reeks.
    """

    concept: str
    value: Decimal | str
    unit: Unit
    currency: str | None
    source: ObservationSource
    chosen: bool
    period: ReportingPeriod | None = None
    on_date: date | None = None
    document_confirmed: bool = False
    quarterly: bool = False
    esef: bool = False
    derived: bool = False

    def __post_init__(self) -> None:
        if (self.period is None) == (self.on_date is None):
            raise ValueError(f"{self.concept}: een waarneming heeft een periode óf een datum")


GapCause = Literal["splitsing", "ttm", "contract"]


@dataclass(frozen=True, slots=True)
class Ruling:
    """Een combinatie zonder opgenomen waarde met een specifieke status en reden."""

    concept: str
    target: ReportingPeriod | date
    status: Literal["conflicterend", "ongeldig", "ontbrekend"]
    reason: str
    cause: GapCause | None = None


@dataclass(frozen=True, slots=True)
class CompletenessInput:
    """Wat de controle nodig heeft: gewone waarden, geen opslag."""

    company_id: UUID
    reference_date: date
    calendar: tuple[ReportingPeriod, ...]
    observations: tuple[Observation, ...]
    rulings: tuple[Ruling, ...] = ()
    # De rekenvaluta van het snapshot (besluit valuta); None: onbekend, dan telt geen bedrag.
    currency: str | None = None


@dataclass(frozen=True, slots=True)
class CombinationResult:
    """Status van één begrip in één periode of op één datum.

    `value` staat er alleen bij de status beschikbaar; anders is hij None, nooit een nul,
    benadering of waarde van een andere periode. `reasons` licht een afwijking toe. Zonder
    periode en datum staat de combinatie voor perioden die de kalender nog mist (ontbrekend).
    """

    concept: str
    obligation: SnapshotObligation
    status: CompletenessStatus
    period: ReportingPeriod | None
    on_date: date | None
    value: Decimal | str | None
    reasons: tuple[str, ...] = ()
    cause: GapCause | None = None

    def describe(self) -> str:
        if self.period is not None:
            where = f"{self.period.kind} {self.period.label}"
        elif self.on_date is not None:
            where = f"op {self.on_date}"
        else:  # de kalender mist perioden; de reden noemt welke
            where = "kalender"
        text = f"{self.concept} ({self.obligation}) {where}: {self.status}"
        return f"{text} — {'; '.join(self.reasons)}" if self.reasons else text


@dataclass(frozen=True, slots=True)
class ConceptSummary:
    """Samenvatting per begrip en verplichting."""

    concept: str
    obligation: SnapshotObligation
    required: int
    available: int


@dataclass(frozen=True, slots=True)
class ObligationSummary:
    """Aantal vereiste en beschikbare combinaties per verplichting."""

    obligation: SnapshotObligation
    required: int
    available: int


@dataclass(frozen=True, slots=True)
class CompletenessResult:
    """Uitkomst van de controle: onvolledig zodra één V-combinatie niet beschikbaar is."""

    company_id: UUID
    reference_date: date
    catalog_version: int
    outcome: CompletenessOutcome
    combinations: tuple[CombinationResult, ...]
    concepts: tuple[ConceptSummary, ...]
    latest_quarter: date | None = None

    @property
    def obligations(self) -> tuple[ObligationSummary, ...]:
        obligations: tuple[SnapshotObligation, ...] = (
            ("V", "V*", "O") if self.catalog_version < 13 else ("V", "O")
        )
        return tuple(
            ObligationSummary(
                obligation,
                sum(c.required for c in self.concepts if c.obligation == obligation),
                sum(c.available for c in self.concepts if c.obligation == obligation),
            )
            for obligation in obligations
        )

    @property
    def deviations(self) -> tuple[CombinationResult, ...]:
        return tuple(c for c in self.combinations if c.status != "beschikbaar")


@dataclass(frozen=True, slots=True)
class PeriodLink:
    """Expliciete koppeling van een leveranciersperiode aan een verslagperiode.

    Komt uit de boekjaarkalender, nooit uit de datum zelf: Ahold-Q1 eindigt rond 20 april,
    de leverancierssleutel is 31 maart.
    """

    period_kind: FinancialPeriodKind
    provider_key: date
    period: ReportingPeriod


# --- Documenten per aandeel (F2.4) ------------------------------------------------------
# Het oorspronkelijke bestand staat ongewijzigd in de documentopslag van Evidence; de
# metadata in PostgreSQL. Geen verwijderen; alleen brontype en omschrijving zijn te wijzigen.

DocumentMediaType = Literal["application/pdf", "text/html", "text/plain"]
DOCUMENT_MEDIA_TYPES: tuple[DocumentMediaType, ...] = get_args(DocumentMediaType)
DOCUMENT_MAX_BYTES = 50 * 1024 * 1024
DOCUMENT_FILENAME_MAX_LENGTH = 255

# Brontype (F2.8, canonical-validatie §6): precies één per document; de lijst wijzigt
# alleen met een besluit. Bij `overig` hoort een korte omschrijving, bij de rest geen.
DocumentSourceType = Literal[
    "jaarverslag",
    "kwartaalbericht",
    "transcript",
    "presentatie",
    "toezichthouder",
    "statistiek",
    "overig",
]
DOCUMENT_SOURCE_TYPES: tuple[DocumentSourceType, ...] = get_args(DocumentSourceType)
DOCUMENT_SOURCE_DESCRIPTION_MAX_LENGTH = 200


# Tekstextractie (F2.8): de tekst is afgeleid van het ongewijzigde bestand en altijd
# opnieuw te maken. `bezig` loopt nog (of het proces viel weg); `geen_tekst` is een
# leesbaar bestand zonder enige tekst, zoals een scan; `mislukt` heeft een korte reden.
ExtractionStatus = Literal["bezig", "gereed", "geen_tekst", "mislukt"]
EXTRACTION_REASON_MAX_LENGTH = 200


@dataclass(frozen=True, slots=True)
class DocumentExtraction:
    """De laatste extractie van een document, zonder tekst.

    `run_id`, `status`, `reason`, `started_at` en `finished_at` horen bij de laatste poging:
    alleen die run legt zijn uitkomst vast. Uitlezer, versie, `item_count` (de fysieke
    pagina's van een PDF of de passages van een tekstbestand), `empty_count` (daarvan die
    zonder tekst) en de passages zijn van de laatste geslaagde ronde `text_run_id`; een
    lopende of mislukte poging laat ze staan. `has_text`: die ronde vond tekst.
    """

    document_id: UUID
    run_id: UUID
    status: ExtractionStatus
    extractor: str | None
    extractor_version: str | None
    item_count: int | None
    empty_count: int | None
    reason: str | None
    started_at: datetime
    finished_at: datetime | None
    text_run_id: UUID | None = None
    has_text: bool = False


@dataclass(frozen=True, slots=True)
class DocumentPassage:
    """Tekst van één fysieke PDF-pagina of tekstpassage; `position` begint bij 1."""

    document_id: UUID
    position: int
    text: str


# Een bewaarde tekst met haar document en bewaarde positie (documentketen 2b).
type Quote = tuple[UUID, int, str]


@dataclass(frozen=True, slots=True)
class SnapshotPassage:
    """De passage bij de selectie, met uitleesrevisie en citaten in snapshotvolgorde."""

    passage: DocumentPassage
    revision: UUID
    quotes: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Citation:
    """Een geciteerde pagina of passage, onveranderlijk vastgelegd: de tekst en vindplaats
    (`location`, bijvoorbeeld "pagina 3") uit één extractierevisie (`extraction_run`)."""

    id: UUID
    document_id: UUID
    position: int
    extraction_run: UUID
    location: str
    text: str
    cited_at: datetime


@dataclass(frozen=True, slots=True)
class ExtractedText:
    """Uitkomst van een extractor: de tekst per pagina of passage, of de reden van falen."""

    extractor: str
    extractor_version: str | None
    items: tuple[str, ...]
    reason: str | None = None


class TextExtractionError(Exception):
    """De extractor kon het bestand niet lezen; de melding is een korte eigen tekst, zonder
    pad of documenttekst."""


# Cijfers uit documenten (documentcijfers): één headless beurt van een taalmodel herkent
# tabelregels; Evidence controleert elke voorgestelde waarde tegen de paginatekst. Een run
# hoort bij één document; alleen de laatst gestarte run schrijft. `bezig` loopt nog (of het
# proces viel weg), `mislukt` heeft een korte reden en schrijft geen waarnemingen.
FigureRunStatus = Literal["bezig", "gereed", "mislukt"]
# De soorten AI-beurt van AIMM; elk legt haar verbruik vast (`AiTurn`).
AiTurnKind = Literal[
    "cijfers lezen", "rapporten zoeken", "eerste analyse", "aanbeveling", "marktgegevens"
]


@dataclass(frozen=True, slots=True)
class AiTurn:
    """Eén vastgelegde AI-beurt: tijdstip, soort, aandeel en verbruik; nooit vraag of antwoord."""

    at: datetime
    kind: AiTurnKind
    security_id: UUID
    usage: AiUsage


FIGURE_SOURCE_TYPES: tuple[DocumentSourceType, ...] = ("jaarverslag", "kwartaalbericht")
FIGURE_TEXT_MAX_CHARS = 300_000
# De schaal van een getoond getal: 1, duizend, miljoen of miljard.
FIGURE_SCALES = (1, 1_000, 1_000_000, 1_000_000_000)


@dataclass(frozen=True, slots=True)
class FigureRejection:
    """Een afgewezen voorstel van het model, met de korte reden; begrip, periode en positie
    zoals het model ze noemde."""

    concept: str
    period: str
    position: int | None
    reason: str


@dataclass(frozen=True, slots=True)
class FigureRun:
    """Een figure-run van een document. `accepted` en `rejected` tellen de voorstellen;
    `rejections` geeft per afgewezen voorstel de reden. `items` zijn de soorten uitvoer die
    de CLI meldde (bijvoorbeeld `agent_message`), zonder inhoud: een toolaanroep zou er als
    eigen soort in staan; bij Claude altijd leeg. Leeg tijdens `bezig`. `provider` staat vast
    vanaf de start; `model` alleen na een uitgevoerde beurt.
    `redelivered_observation_ids` bevat de bestaande waarnemingen die deze run identiek
    leverde. Hun oorspronkelijke run en vindplaats blijven bewaard."""

    id: UUID
    document_id: UUID
    status: FigureRunStatus
    started_at: datetime
    provider: FigureProvider
    finished_at: datetime | None = None
    reason: str | None = None
    cli_version: str | None = None
    model: str | None = None
    accepted: int | None = None
    rejected: int | None = None
    rejections: tuple[FigureRejection, ...] = ()
    items: tuple[str, ...] = ()
    redelivered_observation_ids: tuple[UUID, ...] = ()
    # De uitleesronde waarvan de run de tekst las (documentketen 2b); None van vóór 2b.
    text_run_id: UUID | None = None


@dataclass(frozen=True, slots=True)
class FigureQuestion:
    """Eén gevraagde combinatie: het begrip met catalogusomschrijving en teken, en de
    periode met label, begin (None bij een stand) en einde. `margin_days` (alleen bij een
    openingspost per kwartaaleinde) laat een balanskolom toe die zoveel dagen van het einde
    ligt; 0 eist het einde zelf."""

    concept: str
    definition: str
    sign: str
    period: str
    start: date | None
    end: date
    margin_days: int = 0


@dataclass(frozen=True, slots=True)
class SourceCheckTarget:
    """Broncontrole-opdracht: de combinaties (begrip, kalenderlabel) waaruit het snapshot één
    post opbouwt, en de actieve, uitgelezen jaarverslagen en kwartaalberichten voor die
    perioden zonder waarneming van die combinaties. Leeg als de post niet te vragen is."""

    questions: tuple[tuple[str, str], ...]
    documents: tuple[UUID, ...]


@dataclass(frozen=True, slots=True)
class FigureRequest:
    """De vraag aan het model: de open vereiste combinaties en de tekst per pagina of
    passage, genummerd zoals in het document (`pages[0]` is positie `first`). `passages` bij
    een tekst- of HTML-document; `company` is de onderneming waar de tekst over hoort te gaan.
    Een deel van een groot document (`figure_parts`) heeft alleen zijn eigen pagina's."""

    run_id: UUID
    questions: tuple[FigureQuestion, ...]
    pages: tuple[str, ...]
    passages: bool = False
    company: str = ""
    first: int = 1
    # De combinaties van de broncontrole-opdracht (begrip, kalenderlabel) die deze vraag stelt;
    # zonder waarde wordt elk een afwijzing met reden.
    extra: tuple[tuple[str, str], ...] = ()
    # De tekstbegrippen (begrip, definitie) waarvoor de lezer letterlijke citaten levert
    # (documentketen 4a); geen periode: het document zelf is de vindplaats.
    texts: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True, slots=True)
class FigureCell:
    """Een getoonde cel: pagina, regellabel, kolomkop, getoonde tekst en schaal."""

    position: int
    label: str
    column: str
    shown: str
    scale: int


@dataclass(frozen=True, slots=True)
class FigureProposal:
    """Een waarde zoals het model haar noemt; nog ongecontroleerd. `shown` is de getoonde
    tekst van het getal, `scale` 1, 1000, 1000000 of 1000000000 en `currency` een ISO-code
    (None bij een aantal). Toont het document de waarde alleen in delen, dan is ze de som van
    de eerste cel (de velden hierboven) en de cellen in `added`."""

    concept: str
    period: str
    position: int
    label: str
    column: str
    shown: str
    scale: int
    currency: str | None
    added: tuple[FigureCell, ...] = ()

    @property
    def cells(self) -> tuple[FigureCell, ...]:
        """Alle cellen van het voorstel, de eerste voorop."""
        first = FigureCell(self.position, self.label, self.column, self.shown, self.scale)
        return (first, *self.added)


@dataclass(frozen=True, slots=True)
class FigureQuote:
    """Een letterlijk citaat voor een tekstbegrip zoals het model het noemt, met de pagina of
    passage waar het staat; nog ongecontroleerd (documentketen 4a)."""

    concept: str
    position: int
    text: str


@dataclass(frozen=True, slots=True)
class FigureReading:
    """De uitkomst van één modelbeurt: de voorstellen, of de reden van falen (`reason`).
    `items` zijn de soorten uitvoer van de CLI, zonder inhoud. `cli_version` zodra de adapter
    die bepaalde; `model` alleen als de beurt is uitgevoerd. `other_company`: het model zegt
    dat de tekst over een andere onderneming gaat. `rejections` zijn de afwijzingen die het
    samenvoegen van de delen al gaf (`merge_readings`). `quotes` zijn de citaten voor de
    tekstbegrippen."""

    cli_version: str | None
    model: str | None
    proposals: tuple[FigureProposal, ...] = ()
    items: tuple[str, ...] = ()
    reason: str | None = None
    other_company: bool = False
    rejections: tuple[FigureRejection, ...] = ()
    quotes: tuple[FigureQuote, ...] = ()
    usage: AiUsage | None = None


# Rapporten zoeken (rapporten-zoeken): één headless beurt met alleen de zoektool van de
# provider levert kandidaat-URL's; AIMM haalt ze zelf op via `WebSource`. Alleen de laatst
# gestarte zoekrun van een effect schrijft. `gereed` betekent dat elke kandidaat een uitkomst
# heeft; extractie en figure-runs hebben hun eigen status. Direct na de beurt staan alle
# kandidaten vast met `wacht`; bij `gereed` of `mislukt` staat er geen meer op `wacht`.
ReportSearchStatus = Literal["bezig", "gereed", "mislukt"]
ReportKind = Literal["kwartaalbericht", "jaarverslag"]
ReportCandidateOutcome = Literal[
    "wacht", "toegevoegd", "al aanwezig", "overgeslagen", "grens bereikt"
]
# Hooguit zoveel perioden per zoekactie en zoveel verwerkte kandidaten per zoekrun.
REPORT_SEARCH_MAX_PERIODS = 12
REPORT_SEARCH_MAX_CANDIDATES = 12
REPORT_SEARCH_REASON_MAX_LENGTH = 200


@dataclass(frozen=True, slots=True)
class ReportPeriod:
    """Eén gevraagde kalenderperiode of afgeleide periode: een boekjaar of kwartaal."""

    kind: FinancialPeriodKind
    label: str
    start: date
    end: date


@dataclass(frozen=True, slots=True)
class DocumentActualiteit:
    """Lokale actualiteit op de peildatum; ontbrekende labels of nieuwste gedekte periode."""

    status: Literal["onbekend", "actueel", "verouderd"]
    reason: str | None = None
    period: ReportPeriod | None = None
    document_id: UUID | None = None
    missing: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ReportSearchRequest:
    """De onderneming en gevraagde perioden, met desgewenst al geprobeerde URL's en de
    SEC-CIK uit de opgeslagen EODHD-levering (`General.CIK`)."""

    company_name: str
    isin: str | None
    periods: tuple[ReportPeriod, ...]
    excluded_urls: tuple[str, ...] = ()
    cik: str | None = None


@dataclass(frozen=True, slots=True)
class ReportCandidate:
    """Een kandidaat zoals een bron hem noemt; nog ongecontroleerd. `source` zet de
    zoekrun: de bron die hem noemde."""

    url: str
    title: str
    source_type: ReportKind
    period: str
    source: str | None = None


@dataclass(frozen=True, slots=True)
class ReportFinding:
    """De uitkomst van één zoekbeurt: de kandidaten, of de reden van falen (`reason`).
    `cli_version` zodra de adapter die bepaalde; `model` alleen als de beurt is uitgevoerd."""

    cli_version: str | None
    model: str | None
    candidates: tuple[ReportCandidate, ...] = ()
    reason: str | None = None
    usage: AiUsage | None = None


@dataclass(frozen=True, slots=True)
class ReportCandidateResult:
    """De uitkomst van één kandidaat: `reason` bij overgeslagen of grens bereikt,
    `document_id` bij toegevoegd of al aanwezig; `source` de bron die hem noemde (`sec` of
    de provider), leeg bij een zoekrun van vóór de bronnenketen."""

    url: str
    period: str
    outcome: ReportCandidateOutcome
    reason: str | None = None
    document_id: UUID | None = None
    source: str | None = None


@dataclass(frozen=True, slots=True)
class ReportSearch:
    """Een zoekrun van een effect. `periods` zijn de gevraagde perioden; `candidates` de
    uitkomsten tot nu toe, in volgorde. `provider` staat vast vanaf de start; CLI-versie en
    model na de beurt."""

    id: UUID
    security_id: UUID
    status: ReportSearchStatus
    started_at: datetime
    provider: FigureProvider
    periods: tuple[ReportPeriod, ...] = ()
    finished_at: datetime | None = None
    reason: str | None = None
    cli_version: str | None = None
    model: str | None = None
    candidates: tuple[ReportCandidateResult, ...] = ()


@dataclass(frozen=True, slots=True)
class OpenPeriod:
    """Een gevraagde periode zonder actief document, met de laatste kandidaat voor haar
    label over alle zoekruns, als die er is."""

    period: ReportPeriod
    candidate: ReportCandidateResult | None


@dataclass(frozen=True, slots=True)
class DocumentOrigin:
    """Herkomst van een document vanaf een URL: per gevraagde URL één, onveranderlijk.

    `title` is de `title` van een HTML-pagina; `published_on` komt alleen uit één geldige
    `article:published_time` en is anders onbekend.
    """

    requested_url: str
    final_url: str
    fetched_at: datetime
    title: str | None
    published_on: date | None


@dataclass(frozen=True, slots=True)
class Document:
    """Een document van één aandeel; `sha256` is de bronrevisie van de inhoud.

    `extraction` is None als het document nog nooit is uitgelezen. `withdrawn_at` staat er
    alleen bij een ingetrokken document: verwijderen met een verwijzende waarneming (F2.9)
    trekt het in en wist niets. `charset` staat er alleen bij HTML waarvan de response of
    upload er een noemde; `origins` is de herkomst per URL, oudste eerst (leeg bij een
    upload). `figures` is de laatst gestarte figure-run (documentcijfers), als die er is.
    """

    id: UUID
    security_id: UUID
    filename: str
    media_type: DocumentMediaType
    size_bytes: int
    sha256: str
    added_at: datetime
    source_type: DocumentSourceType
    source_description: str | None
    extraction: DocumentExtraction | None = None
    withdrawn_at: datetime | None = None
    charset: str | None = None
    origins: tuple[DocumentOrigin, ...] = ()
    figures: FigureRun | None = None
    validity_currency: str | None = None


@dataclass(frozen=True, slots=True)
class DocumentUpload:
    """Een aangeleverd bestand; type, brontype en omschrijving zijn nog ongecontroleerd."""

    filename: str
    media_type: str
    content: bytes
    source_type: str
    source_description: str | None = None
    source_url: str | None = None


@dataclass(frozen=True, slots=True)
class PreparedDocument:
    """Een gecontroleerd bestand met zijn veilige naam en inhoudshash, nog niet opgeslagen."""

    filename: str
    media_type: DocumentMediaType
    sha256: str
    content: bytes
    source_type: DocumentSourceType
    source_description: str | None
    charset: str | None = None


@dataclass(frozen=True, slots=True)
class DocumentAdded:
    """`created` is False als hetzelfde bestand al bij dit aandeel hoorde."""

    document: Document
    created: bool


@dataclass(frozen=True, slots=True)
class DocumentDownload:
    """Het document en zijn oorspronkelijke bytes; de aanroeper sluit `content`."""

    document: Document
    content: BinaryIO


class InvalidDocumentError(ValueError):
    """Het bestand is leeg, te groot of geen PDF, HTML of UTF-8-tekst, of het brontype of de
    omschrijving is ongeldig; de melding zegt welke."""


class DocumentNotFoundError(Exception):
    """Geen document met dit ID bij dit aandeel."""


class DocumentFileUnavailableError(Exception):
    """Het bestand van een bekend document ontbreekt of ligt buiten de documentmap."""


class PassageNotFoundError(Exception):
    """Geen pagina of passage met dit nummer bij dit document."""


class InvalidCitationError(ValueError):
    """Het document kan nu niet geciteerd worden; de melding zegt waarom. Er is niets
    vastgelegd."""


# --- Zoeken in uitgelezen tekst (F2.8 zoeken) -------------------------------------------
# De tekengrens per passage staat in migratie 0016 (eerste 100.000 tekens doorzoekbaar).
PASSAGE_TERM_MAX_LENGTH = 200
PASSAGE_HIT_LIMIT = 50


@dataclass(frozen=True, slots=True)
class FragmentPart:
    """Een stuk tekst uit het fragment rond een treffer; `hit` als het een treffer is."""

    text: str
    hit: bool


@dataclass(frozen=True, slots=True)
class PassageHit:
    """Een passage die de zoekterm bevat, met het document (bronrevisie `sha256`) en een
    fragment rond de treffer. `position` is de fysieke PDF-pagina of de passage vanaf 1."""

    document_id: UUID
    filename: str
    media_type: DocumentMediaType
    sha256: str
    added_at: datetime
    withdrawn_at: datetime | None
    position: int
    fragment: tuple[FragmentPart, ...]


@dataclass(frozen=True, slots=True)
class PassageSearch:
    """Hoogstens `PASSAGE_HIT_LIMIT` treffers, best passend eerst; `truncated` als er meer
    waren."""

    hits: tuple[PassageHit, ...]
    truncated: bool


class InvalidPassageTermError(ValueError):
    """De zoekterm is leeg, te lang of bevat een NUL-teken; de melding zegt welke."""


# --- Webbron (document-url) -------------------------------------------------------------
# Eén URL veilig ophalen; de poort kent geen aandeel, document of database.
WEB_URL_MAX_LENGTH = 2048


@dataclass(frozen=True, slots=True)
class WebPage:
    """Het antwoord op één URL: `final_url` na omleidingen, `charset` alleen als de
    response er een noemde."""

    requested_url: str
    final_url: str
    media_type: DocumentMediaType
    charset: str | None
    content: bytes
    fetched_at: datetime


class WebSourceRefusedError(ValueError):
    """De URL, het adres of het antwoord is niet toegestaan (schema, inloggegevens, lengte,
    geweigerd adres, mediatype of grootte); de melding zegt welke, zonder pagina-inhoud."""


class WebSourceUnavailableError(Exception):
    """De bron is niet bereikbaar of gaf een fout (bijvoorbeeld `HTTP 404`); de melding
    is de korte reden, zonder pagina-inhoud."""


# Zoeken bij de leverancier (F2.1): een voorstel voor het aanmaakformulier, niets opgeslagen.
SEARCH_QUERY_MIN_LENGTH = 2
SEARCH_QUERY_MAX_LENGTH = 100


@dataclass(frozen=True, slots=True)
class ListingProposal:
    """Een notering zoals voorgesteld; None waar de leverancier geen betrouwbaar gegeven levert.

    `mic` en `exchange_name` alleen voor een bekende beurscode, `currency` alleen voor een
    ISO 4217-code, en `quote_unit` alleen als de valuta bekend is. De laatste slotkoers staat
    in `close_currency` zoals geleverd (ook `GBX`); alleen ter vergelijking bij het kiezen.
    """

    symbol: str
    exchange_code: str
    mic: str | None
    currency: str | None
    quote_unit: Decimal | None
    provider: str
    provider_code: str
    primary: bool
    exchange_name: str | None
    previous_close: Decimal | None
    previous_close_date: date | None
    close_currency: str | None


@dataclass(frozen=True, slots=True)
class InstrumentMatch:
    """Eén gewoon aandeel (één ISIN) met zijn noteringen, de primaire eerst."""

    isin: str
    name: str
    listings: tuple[ListingProposal, ...]


@dataclass(frozen=True, slots=True)
class SearchExchange:
    code: str
    name: str


class InvalidSearchQueryError(ValueError):
    """De zoekterm of beurscode is ongeldig; er is geen request gedaan."""


class SearchUnavailableError(Exception):
    """Zoeken bij de leverancier is niet ingesteld (geen sleutel)."""


class SearchFailedError(Exception):
    """De leverancier gaf geen bruikbaar antwoord; de melding bevat nooit de sleutel of URL."""


# Rapportage-identiteit: de onderneming bij het register van gedeponeerde rapportages. Het
# schema van de identifier (LEI, later CIK) en het register horen bij de adapter per regio.
@dataclass(frozen=True, slots=True)
class ReportingIdentifier:
    """De leveranciersidentifier van de rapportagebron, zoals die op een notering komt."""

    provider: str
    code: str


@dataclass(frozen=True, slots=True)
class IdentityCandidate:
    """Eén onderneming uit het register, met de twee controles van de rapportagebron.

    `active` zegt of de registratie volgens de bron geldig en actief is; `status` is de
    leesbare status van de bron.
    """

    identifier: ReportingIdentifier
    legal_name: str
    country: str
    status: str
    active: bool
    isin_linked: bool
    has_reports: bool


@dataclass(frozen=True, slots=True)
class IdentitySearch:
    """Kandidaten met beide controles eerst; `preselected` alleen als er precies één is."""

    candidates: tuple[IdentityCandidate, ...]
    preselected: ReportingIdentifier | None
    notices: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ReportReference:
    """Een gedeponeerde rapportage: bron-ID, periode-einde, registratie en vindplaats.

    `location` is het originele rapportpakket; `data_location` de gegevens die "rapportage
    ophalen" downloadt (None als het register ze niet heeft). `error_count` is het aantal
    fouten volgens het register, None als het register dat niet noemt.
    """

    source_id: str
    period_end: date
    registered_at: datetime
    location: str
    data_location: str | None = None
    error_count: int | None = None


class ReportingSourceUnavailableError(Exception):
    """Het register gaf geen bruikbaar antwoord; nooit een leeg resultaat of een markering."""

    # Het aantal requests van een rapportagedownload, als de bron het meldt.
    request_count: int | None = None


@dataclass(frozen=True, slots=True)
class ReportDelivery:
    """Ruwe levering van "rapportage ophalen".

    `payload` is wat bewaard wordt (JSON-tekst), `download_hash` de SHA-256 van de
    volledige download. Eén levering kan feiten van meer rapportages bevatten; een
    feit zonder eigen rapportage hoort bij `reference`.
    """

    reference: ReportReference
    dataset: ReportDataset
    payload: str
    download_hash: str
    fetched_at: datetime
    request_count: int


@dataclass(frozen=True, slots=True)
class ReportImport:
    """De import van één rapportage, met de vindplaats van het origineel.

    `period_from` en `period_to` zijn de oudste en nieuwste periode-einden van de selectie
    van deze import: het leespad toont alleen rapportages binnen het bereik van de laatste.
    `content_hash` hoort bij de bewaarde payload, `download_hash` bij de volledige download.
    """

    id: UUID
    provider: str
    dataset: ReportDataset
    listing_id: UUID
    provider_code: str
    report: ReportReference
    period_from: date
    period_to: date
    fetched_at: datetime
    request_count: int
    outcome: ImportOutcome
    error: str | None
    delivery_id: UUID | None
    content_hash: str | None
    download_hash: str | None
    fact_count: int
    normalization_version: int | None


@dataclass(frozen=True, slots=True)
class ReportOutcome:
    """Uitkomst per rapportage van één import.

    `record` is None als de rapportage actueel was (geen request) of als het vastleggen
    mislukte; dan staat de reden in `error`.
    """

    report: ReportReference
    record: ReportImport | None
    error: str | None = None

    @property
    def failed(self) -> bool:
        return self.error is not None or (
            self.record is not None and self.record.outcome == "failed"
        )


@dataclass(frozen=True, slots=True)
class ReportsContent:
    """De actuele rapportages binnen het laatste importbereik, met hun waarnemingen."""

    imports: tuple[ReportImport, ...]
    financials: tuple[FinancialObservation, ...]


@dataclass(frozen=True, slots=True)
class ReportsStatus:
    """Lokale geldige selectie met de laatste poging per rapportage, afzonderlijk."""

    imports: tuple[ReportImport, ...]
    financials: tuple[FinancialObservation, ...]
    attempts: tuple[ReportImport, ...]
    current_until: dict[str, datetime]


# --- Boekjaren en bevestiging (F2.9) ----------------------------------------------------
# ESEF-filings bepalen de boekjaren. Jaarsleutels uit EODHD vullen aan na het laatste
# ESEF-boekjaar of als ESEF ontbreekt. Kwartalen worden ter plekke berekend.

FISCAL_YEAR_DAYS = range(364, 372)  # 52 of 53 weken, of een kalenderjaar


@dataclass(frozen=True, slots=True)
class FiscalPeriod:
    """Een boekjaar (of een kwartaal, alleen ter plekke berekend); begin en einde inclusief,
    `source` noemt de ESEF-filings of de EODHD-jaarsleutel."""

    kind: FinancialPeriodKind
    label: str
    start: date
    end: date
    source: str
    # De oorspronkelijke EODHD-jaarsleutel als de SEC de werkelijke balansdatum levert.
    eodhd_key: date | None = None

    @property
    def period(self) -> ReportingPeriod:
        return ReportingPeriod(self.kind, self.label, self.start, self.end)


# Onafhankelijke bronsoorten (besluit 9); twee ESEF-filings zijn één bronsoort, net als
# waarden uit verschillende documenten.
SourceKind = Literal["esef", "sec", "eodhd", "document"]
SOURCE_NAMES: Mapping[SourceKind, str] = {
    "esef": "ESEF",
    "sec": "SEC",
    "eodhd": "EODHD",
    "document": "document",
}
# De bronsoorten waarvan een handmatige waarneming een waarde kan betwisten.
DisputableSource = Literal["esef", "sec", "eodhd"]
# Besluit D2: elke status telt; de eerste geldige waarde in de bronvolgorde staat vooraan.
# `bevestigd`: een tweede bronsoort geeft dezelfde waarde; `leidend`: één bronsoort met een
# jaarwaarde; `één bron`: één bronsoort met een kwartaalwaarde, met melding; `conflict`: een
# andere bronwaarde wijkt af, met melding. `afgeleid` (bronregel esef-leidend-4): een
# kwartaal zonder waarde van een niet-negatief begrip is nul, omdat de aanwezige kwartalen
# binnen de marge al optellen tot de jaarwaarde; ook een afgeleide schuld. Een documentwaarde
# over een periode die hooguit 0,5% afwijkt van de ESEF-, SEC- of EODHD-waarde bevestigt haar
# (esef-leidend-7). Niet opgeslagen: de status wordt bij elk lezen afgeleid.
ConfirmationStatus = Literal["conflict", "bevestigd", "leidend", "één bron", "afgeleid"]
# De versie van de bronregel; staat bij elk nieuw snapshot in de volledigheids-JSON.
SOURCE_RULE = "bronvolgorde-d2"
# De ene rekenrelatie op opgeslagen ESEF-filings, en de begrippen die zij blokkeert.
CHECK_RELATION = "omzet_kostprijs_brutomarge"
CHECKED_CONCEPTS = ("netto_omzet", "brutomarge")
CheckOutcome = Literal["geslaagd", "mislukt", "fout", "niet uitvoerbaar"]


@dataclass(frozen=True, slots=True)
class FilingCheck:
    """De controle `Revenue - CostOfSales = GrossProfit` in één opgeslagen ESEF-filing over
    één jaarperiode (`start` en `end` inclusief) en valuta.

    `mislukt` en `fout` blokkeren de automatische opname van `CHECKED_CONCEPTS` in die
    periode; `niet uitvoerbaar` blokkeert niet. `paths` wijst de feiten aan, `difference`
    (omzet - kostprijs - brutomarge) en `tolerance` staan er alleen bij geslaagd of mislukt.
    """

    report_id: str
    start: date
    end: date
    currency: str
    outcome: CheckOutcome
    reason: str
    paths: tuple[str, ...] = ()
    difference: Decimal | None = None
    tolerance: Decimal | None = None

    @property
    def blocks(self) -> bool:
        return self.outcome in ("mislukt", "fout")

    def describe(self) -> str:
        return (
            f"controle {CHECK_RELATION} filing {self.report_id} {self.start} t/m {self.end}: "
            f"{self.outcome} — {self.reason}"
        )


@dataclass(frozen=True, slots=True)
class DisputedValue:
    """De waarde die een correctie betwist, met haar vindplaats: bronsoort, filing- of
    leverings-ID, bronpad en waarde. De bronwaarde zelf verandert niet."""

    source: DisputableSource
    origin: str
    source_path: str
    value: Decimal


@dataclass(frozen=True, slots=True)
class SourceValue:
    """Eén waarde van een bronsoort met haar vindplaats.

    `origin` is bij ESEF het filing-ID, bij EODHD en SEC het ID van de levering en bij
    een document het ID van de handmatige waarneming; het bronpad (bij een document bestandsnaam en
    pagina of passage) staat in `observation.source_path`. `disputed` alleen bij een
    documentwaarde die een correctie is.
    """

    source: SourceKind
    origin: str
    observation: FinancialObservation
    disputed: DisputedValue | None = None


@dataclass(frozen=True, slots=True)
class Confirmation:
    """De bronwaarden van één begrip over een periode (stroom) of op een datum (stand).

    Besluit D2: de waarde vooraan in `values` telt. `notice` noemt in gewone tekst elk verschil
    met de andere bronwaarden, een herpresentatie, één bron, een EODHD-bedrag zonder document
    en een mislukte filingtoets. `checks` zijn de controles van de geselecteerde filings over
    deze periode. `counted` zijn de filing-ID's waarvan de ESEF-waarde telt: bij een
    herpresentatie alleen die over de laatste verslagperiode.

    Bij `afgeleid` (esef-leidend-4) is `values` leeg: de waarde is nul, en `derived` zijn de
    bronwaarden waaruit die nul volgt: het jaaranker en de aanwezige EODHD-kwartalen. Bij een
    afgeleide bruto schuld zonder leases (bruto-schuld-grote-jaarverslagen) is `value` het
    verschil en zijn `derived` de getelde bronwaarden van `bruto_schuld_totaal` en
    `leaseverplichtingen`; `notice` noemt beide en de formule. Zonder geldige bronwaarde noemt
    `invalid` waarom en telt niets (besluit D2).
    """

    concept: str
    period: ReportingPeriod | None
    on_date: date | None
    status: ConfirmationStatus
    values: tuple[SourceValue, ...]
    notice: str | None = None
    checks: tuple[FilingCheck, ...] = ()
    counted: tuple[str, ...] = ()
    derived: tuple[SnapshotSource, ...] = ()
    value: Decimal | None = None
    # De valuta van een afgeleide waarde: de rekenvaluta waarin haar bronnen tellen.
    currency: str | None = None
    # Waarom niets telt: geen bronwaarde is geldig (per bronwaarde de reden); None telt.
    invalid: str | None = None


@dataclass(frozen=True, slots=True)
class ConfirmationResult:
    """Per begrip en periode één status; `uncoupled` zijn waarden zonder kalenderperiode.
    `notices` zijn meldingen bij een combinatie zonder bevestiging, zoals een afleiding die
    niet telt (bruto-schuld-grote-jaarverslagen)."""

    confirmations: tuple[Confirmation, ...]
    uncoupled: tuple[SourceValue, ...]
    notices: tuple[tuple[CombinationKey, str], ...] = ()


# --- Handmatige waarneming met documentvindplaats (F2.9) --------------------------------
# Aanvullen en corrigeren als afzonderlijke waarneming; de bronwaarde blijft bestaan. Elke
# waarneming heeft een vindplaats in een document van het effect (besluit 8).


@dataclass(frozen=True, slots=True)
class ObservationInput:
    """Een vast te leggen waarneming; nog ongecontroleerd.

    `period` is het label van een actuele kalenderperiode (`2025`, `2025-Q1`), `value` het
    volledige getal als tekst, `position` de fysieke PDF-pagina of tekstpassage vanaf 1.
    `corrects` noemt de bronsoort waarvan de waarde wordt betwist.
    """

    concept: str
    period: str
    value: str
    currency: str | None
    document_id: UUID
    position: int
    reason: str
    corrects: DisputableSource | None = None
    validity: Literal["onderneming", "valuta"] | None = None


@dataclass(frozen=True, slots=True)
class FigureEvidenceCell:
    """Eén cel van een som: pagina, tekstregel, kolomkop, getoonde tekst en schaal."""

    position: int
    line: str
    column: str
    shown: str
    scale: int


@dataclass(frozen=True, slots=True)
class FigureEvidence:
    """Het bewijs van een automatische documentwaarde (documentcijfers): de figure-run, de
    tekstregel waarop regellabel en getal staan, de kolomkop en de getoonde tekst zoals het
    model ze noemde, en de schaal; bij een som die van de eerste cel, en in `cells` alle
    cellen. Blijft staan als de tekst opnieuw wordt geëxtraheerd."""

    run_id: UUID
    line: str
    column: str
    shown: str
    scale: int
    cells: tuple[FigureEvidenceCell, ...] = ()


@dataclass(frozen=True, slots=True)
class ManualObservation:
    """Een vastgelegde waarneming met documentvindplaats van een onderneming.

    De periode staat vast zoals bij het vastleggen: label, soort, begin (alleen bij een
    stroom) en einde. Een latere kalendercorrectie verschuift haar niet. `document_security_id`
    is het effect van het document; een ander effect van de onderneming ziet de waarneming ook.
    `withdrawn_at` en `withdrawal_reason` staan er alleen bij een ingetrokken waarneming.
    `figure` staat er alleen bij een automatische waarde uit een figure-run (documentcijfers);
    zonder is ze handmatig vastgelegd.
    """

    id: UUID
    company_id: UUID
    concept: str
    period_kind: FinancialPeriodKind
    period_label: str
    period_start: date | None
    period_end: date
    value: Decimal
    unit: Literal["bedrag", "aantal", "fractie", "verhouding", "tekst"]
    currency: str | None
    document_id: UUID
    document_security_id: UUID
    filename: str
    media_type: DocumentMediaType
    position: int
    reason: str
    recorded_at: datetime
    disputed: DisputedValue | None = None
    withdrawn_at: datetime | None = None
    withdrawal_reason: str | None = None
    figure: FigureEvidence | None = None
    validity: Literal["onderneming", "valuta"] = "onderneming"
    # De tekst waarop de waarde rust (documentketen 2b): bij een automatische waarde haar
    # regel (van de laatste levering), bij een handmatige de tekst van haar citaat; None bij
    # een handmatige waarneming van vóór 2b of zonder tekst op die plek.
    citation_id: UUID | None = None
    quote: str | None = None
    # Vastgelegd vóór documentketen 2b: alleen dan houdt een waarneming zonder tekst bij een
    # PDF haar paginalink.
    before_2b: bool = False

    @property
    def location(self) -> str:
        """Bestandsnaam met `p. <n>` bij een PDF of `passage <n>` bij tekst."""
        where = "p." if self.media_type == "application/pdf" else "passage"
        return f"{self.filename} {where} {self.position}"


class InvalidObservationError(ValueError):
    """De waarneming of intrekking is ongeldig; de melding zegt waarom. Er is niets
    vastgelegd."""


# --- Snapshot (F2.9) ----------------------------------------------------------------------
# Een snapshot neemt per combinatie de waarde volgens besluit D2 op en is onveranderlijk.


# Het overzicht in het dossier: de bevestiging, plus `ontbrekend` voor een vereiste combinatie
# in de kalender zonder bronwaarde en voor een combinatie met alleen historie.
OverviewStatus = Literal["bevestigd", "conflict", "leidend", "één bron", "afgeleid", "ontbrekend"]


@dataclass(frozen=True, slots=True)
class OverviewValue:
    """Eén actieve bronwaarde; `observation` alleen bij een documentwaarde."""

    value: SourceValue
    observation: ManualObservation | None


@dataclass(frozen=True, slots=True)
class OverviewRow:
    """Eén combinatie van begrip en periode (stroom) of datum (stand).

    `calendar_label` is het label van de actuele kalenderperiode (bij een datum de periode
    die daar eindigt, het boekjaar vóór het kwartaal); None als de combinatie niet in de
    kalender staat; dan is vastleggen niet mogelijk. `withdrawn` zijn de ingetrokken
    waarnemingen. De eerste waarde in `values` telt (besluit D2).

    `notice` en `checks` komen uit de bevestiging. `usable`: een nieuw snapshot neemt hier een
    geldige waarde op. `attention` noemt waarom een benodigde waarde aandacht nodig heeft:
    zij ontbreekt of is ongeldig; None als dat niet zo is. `derived_value` is bij `afgeleid`
    de afgeleide waarde; None bij een afgeleide nul. `derived_currency` is haar valuta.
    """

    concept: str
    required: bool
    unit: Literal["bedrag", "aantal", "fractie", "verhouding", "tekst"]
    period: ReportingPeriod | None
    on_date: date | None
    calendar_label: str | None
    status: OverviewStatus
    reason: str | None
    values: tuple[OverviewValue, ...]
    withdrawn: tuple[ManualObservation, ...]
    notice: str | None = None
    checks: tuple[FilingCheck, ...] = ()
    usable: bool = False
    attention: str | None = None
    derived_value: Decimal | None = None
    derived_currency: str | None = None


@dataclass(frozen=True, slots=True)
class CalendarGap:
    """Een vereiste periode die de kalender nog mist, met de begrippen die haar nodig hebben."""

    reason: str
    concepts: tuple[str, ...]


RowWaitKind = Literal["ontbreekt", "afgewezen", "lezen", "geen_waarde", "niet_gezocht"]


@dataclass(frozen=True, slots=True)
class RowWait:
    """Waarop een open vereiste regel zonder documentwaarde wacht; alleen uitleg.

    `label` is het `calendar_label` van de regel. Bij een document: zijn ID, brontype en
    `document_label` (zijn nieuwste periode, zonder periode de bestandsnaam). `reason` bij
    `afgewezen` de reden van de afwijzing, `position` haar positie alleen als die binnen de
    pagina's of passages van een gereed extractie valt; `reason` bij `lezen` wat
    het lezen tegenhoudt, in de woorden van Documenten. `read_at` bij `geen_waarde` het einde
    van de gereed run; `candidate` bij `ontbreekt` de laatste kandidaat van de open periode.
    """

    kind: RowWaitKind
    label: str
    document_id: UUID | None = None
    source_type: DocumentSourceType | None = None
    document_label: str | None = None
    position: int | None = None
    reason: str | None = None
    read_at: datetime | None = None
    candidate: ReportCandidateResult | None = None


@dataclass(frozen=True, slots=True)
class MissingRequirement:
    concept: str
    period_label: str | None
    on_date: date | None


@dataclass(frozen=True, slots=True)
class MarketPreview:
    concept: str
    value: Decimal
    on_date: date
    source: str
    warning: str | None


@dataclass(frozen=True, slots=True)
class ConfirmationOverview:
    """`checks` zijn alle controles van de geselecteerde ESEF-filings;
    `model_scope_reason` zegt waarom het aandeel buiten de modelvorm valt;
    `primary_listing` is de code van de hoofdnotering als de actuele fundamentals daarvan
    komen in plaats van van de gekozen notering."""

    rows: tuple[OverviewRow, ...]
    gaps: tuple[CalendarGap, ...]
    checks: tuple[FilingCheck, ...] = ()
    model_scope_reason: str | None = None
    primary_listing: str | None = None
    readiness: dict[str, str] = field(default_factory=dict)
    stale: str | None = None
    latest_quarter: date | None = None
    quarter_source: str | None = None
    market: tuple[MarketPreview, ...] = ()
    missing_required: tuple[MissingRequirement, ...] = ()


MarketConversion = Literal[
    "geen", "procent_naar_fractie", "basispunten_naar_fractie", "continu_procent_naar_fractie"
]


@dataclass(frozen=True, slots=True)
class MarketProof:
    """Letterlijke broncontext en een herhaalbare omzetting naar de cataloguseenheid.

    Bij een HTML-tabel is context het rijlabel en column de exacte kolomkop.
    Anders is context een citaat dat begrip, brongetal en eventuele schijf samen draagt.
    Bij een dagrente is observation_date de dag die de bron voor het getal moet staven.
    """

    source_number: str
    context: str
    column: str | None
    conversion: MarketConversion
    observation_date: date | None = None


@dataclass(frozen=True, slots=True)
class SourceListings:
    """Per bronsoort de notering waarvan Evidence de actuele waarden leest; None als het
    effect voor die bron geen geldige identifier heeft. Welke notering bij een bron hoort,
    bepaalt de aanroeper. `currency` en `quote_unit` zijn valuta en koerseenheid van precies
    die slotkoersnotering (de noteringsvaluta); Evidence leidt de rekenvaluta af uit de bron
    van het nieuwste boekjaar (`Evidence.calculation_currency`)."""

    esef: UUID | None
    eodhd: UUID | None
    currency: str | None = None
    quote_unit: Decimal = Decimal(1)


@dataclass(frozen=True, slots=True)
class ConfirmationState:
    """De bevestiging zoals Evidence haar afleidt: de actuele kalender, de bevestiging en het
    overzicht voor het dossier. Niets is opgeslagen."""

    calendar: tuple[FiscalPeriod, ...]
    result: ConfirmationResult
    overview: ConfirmationOverview


SnapshotOrigin = Literal["bevestigd", "keuze", "afgeleid"]


@dataclass(frozen=True, slots=True)
class SnapshotSource:
    """Eén bronwaarde in een snapshot, met haar vindplaats zoals bij het vastleggen.
    `on_date` is de werkelijke bronpeildatum van lokale EODHD-marktdata; `available_on` de
    bewezen dag van openbaarmaking (ESEF-registratie of SEC-indiening), anders None."""

    source: SourceKind
    origin: str
    source_path: str
    value: Decimal
    on_date: date | None = None
    document_id: UUID | None = None
    position: int | None = None
    reason: str | None = None
    available_on: date | None = None
    # De tekst waarop een documentbron rust (documentketen 2b); None in een ouder snapshot.
    quote: str | None = None
    # De P0 wijst naar precies één genormaliseerde reeks en bijbehorende splitsingen.
    price_version: int | None = None
    split_revision: tuple[UUID, int] | None = None
    lease_outside_cfo: bool | None = None
    gross_buyback: Decimal | None = None


ValueUse = Literal["analyse", "groeivergelijking", "uitgesloten"]


@dataclass(frozen=True, slots=True)
class SnapshotValue:
    """Eén opgenomen combinatie: de waarde zelf, met herkomst.

    Bij `bevestigd` staan alle bronwaarden in `sources`. Bij `afgeleid` staan daar de
    onderliggende feiten en geeft `formula` de berekening. `keuze` met keuze-ID
    en reden staat alleen in een snapshot van vóór besluit D2; dat blijft zo leesbaar.
    `document_confirmed` zegt of een documentwaarde de waarde draagt. `notice` is de melding
    uit de bevestiging (besluit D2): elk verschil met bronnen en waarden.
    """

    concept: str
    period: ReportingPeriod | None
    on_date: date | None
    value: Decimal
    unit: Literal["bedrag", "aantal", "bedrag_per_aandeel", "fractie", "verhouding", "tekst"]
    currency: str | None
    origin: SnapshotOrigin
    sources: tuple[SnapshotSource, ...]
    document_confirmed: bool
    choice_id: UUID | None = None
    choice_reason: str | None = None
    notice: str | None = None
    formula: str | None = None
    use: ValueUse = "analyse"
    exclusion: str | None = None


@dataclass(frozen=True, slots=True)
class SourceRule:
    """De bronregel waarmee een snapshot is gemaakt, met de controle-uitkomsten van de
    geselecteerde filings. Een snapshot van vóór esef-leidend-1 heeft er geen."""

    version: str
    checks: tuple[FilingCheck, ...]


@dataclass(frozen=True, slots=True)
class CalculationCurrency:
    """De rekenvaluta van een dossier (besluit valuta): de valuta van het geconsolideerde
    balanstotaal en jaarresultaat uit de bron van het nieuwste boekjaar op de peildatum.
    `currency` is None als die ongelijk zijn of het bewijs ontbreekt (onbekend); `year` is het
    label van dat boekjaar, None zonder boekjaar met een bepaling uit ESEF of EODHD."""

    currency: str | None
    year: str | None
    source: str = "ESEF"


@dataclass(frozen=True, slots=True)
class ExchangeRate:
    """Eén dagkoers van de wisselkoers: één eenheid noteringsvaluta in rekenvaluta, met de
    handelsdag (FX-datum) en de EODHD-levering."""

    on_date: date
    rate: Decimal


@dataclass(frozen=True, slots=True)
class PriceFactor:
    trade_date: date | None
    factor: Decimal | None
    reason: str | None = None
    source_path: str | None = None


@dataclass(frozen=True, slots=True)
class PriceFactors:
    """De dagkeuzes bij één notering en FX-levering, gedeeld door P0, jaarultimo en bereik."""

    close: PriceFactor | None
    days: dict[date, PriceFactor]


@dataclass(frozen=True, slots=True)
class SnapshotCurrency:
    """Valuta van een snapshot (spec 11): de rekenvaluta met jaar en bron, de valuta en
    koerseenheid van de slotkoersnotering, en bij een valutaverschil de dagelijkse
    wisselkoers (`{noteringsvaluta}{rekenvaluta}.FOREX`) uit één EODHD-levering. `rates` is
    leeg zonder valutaverschil of zonder geïmporteerde wisselkoers."""

    calculation: CalculationCurrency
    listing_currency: str | None
    quote_unit: Decimal
    pair: str | None = None
    delivery_id: UUID | None = None
    rates: tuple[ExchangeRate, ...] = ()
    factors: PriceFactors | None = None  # None alleen bij het oude formaat


@dataclass(frozen=True, slots=True)
class InputDefinition:
    unit: Unit
    sign: Sign
    definition: str
    market: bool = False


@dataclass(frozen=True, slots=True)
class OpeningPost:
    on_date: date | None
    source_date: date | None
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class OpeningFlow:
    # Sleutels in values: begrip + peildatum voor TTM, begrip + boekjaar voor terugval.
    ttm_on: date | None
    annual: ReportingPeriod | None
    reason: str | None


@dataclass(frozen=True, slots=True)
class OpeningChoice:
    end: date | None
    kind: Literal["kwartaal", "boekjaareinde"]
    reason: str | None
    posts: dict[str, OpeningPost]
    flows: dict[str, OpeningFlow]
    revenue_pair: tuple[date, date] | None = None
    revenue_pair_reason: str | None = None


@dataclass(frozen=True, slots=True)
class SelectionMeaning:
    # Bewaar de volgorde van de tekorten ook bij opslag in JSONB.
    readiness: tuple[tuple[str, str], ...]
    stale: str | None
    definitions: dict[str, InputDefinition]
    opening: OpeningChoice | None = None


@dataclass(frozen=True, slots=True)
class SelectedValues:
    """De waarden voor één peildatum met hun bronnen en volledigheidscontrole.
    `currency` ontbreekt bij een snapshot van vóór spec 11: dat rekent in de valuta van zijn
    slotkoers, met koerseenheid 1."""

    id: UUID
    company_id: UUID
    reference_date: date
    catalog_version: int
    recorded_at: datetime
    values: tuple[SnapshotValue, ...]
    completeness: CompletenessResult
    rule: SourceRule | None = None
    currency: SnapshotCurrency | None = None
    p0_shares_reason: str | None = None
    # Waarom het aandeel bij het maken buiten de modelvorm viel; None daarbinnen.
    model_scope_reason: str | None = None

    year_end_closes: tuple[tuple[date, SnapshotSource], ...] | None = None
    meaning: SelectionMeaning | None = field(default=None, kw_only=True)

    @property
    def analysis_values(self) -> tuple[SnapshotValue, ...]:
        return tuple(v for v in self.values if v.use == "analyse")


def snapshot_boekjaren(snapshot: SelectedValues) -> list[ReportingPeriod]:
    rijen: tuple[CombinationResult | SnapshotValue, ...] = (
        *snapshot.completeness.combinations,
        *snapshot.values,
    )
    return sorted(
        {
            item.period
            for item in rijen
            if item.period is not None
            and item.period.kind == "boekjaar"
            and item.period.end <= snapshot.reference_date
        },
        key=lambda periode: periode.end,
    )


@dataclass(frozen=True, slots=True)
class SnapshotDocument:
    filename: str
    origins: tuple[DocumentOrigin, ...] = ()


@dataclass(frozen=True, slots=True)
class AnalysisContext:
    security_id: UUID
    freshness: DocumentActualiteit
    documents: dict[UUID, SnapshotDocument]
    prices: tuple[PriceObservation, ...] = ()
    splits: tuple[CapitalAction, ...] | None = ()
    listing_id: UUID | None = None


@dataclass(frozen=True, slots=True)
class Selection(SelectedValues):
    """De lokale invoer waarmee de waarden zijn bepaald."""

    calendar: tuple[FiscalPeriod, ...] = ()
    delivery_ids: tuple[UUID, ...] = ()
    observation_ids: tuple[UUID, ...] = ()
    passages: Mapping[UUID, tuple[SnapshotPassage, ...]] | None = None
    analysis: AnalysisContext | None = None

    def freeze(self) -> Snapshot:
        """Bevries de uitkomst zonder een bron opnieuw te raadplegen."""
        return Snapshot(
            self.id,
            self.company_id,
            self.reference_date,
            self.catalog_version,
            self.recorded_at,
            self.values,
            self.completeness,
            self.rule,
            self.currency,
            self.p0_shares_reason,
            self.model_scope_reason,
            year_end_closes=self.year_end_closes,
            meaning=self.meaning,
            calendar=self.calendar,
            passages=self.passages,
            analysis=self.analysis,
        )


@dataclass(frozen=True, slots=True)
class Snapshot(SelectedValues):
    """Een vastgelegde selectie. None onderscheidt een oud veld van een lege uitkomst."""

    calendar: tuple[FiscalPeriod, ...] | None = None
    passages: Mapping[UUID, tuple[SnapshotPassage, ...]] | None = None
    analysis: AnalysisContext | None = None

    @property
    def outcome(self) -> CompletenessOutcome:
        return self.completeness.outcome


@dataclass(frozen=True, slots=True)
class SnapshotMade:
    """`created` is False als een snapshot met dezelfde inhoud al bestond."""

    snapshot: Snapshot
    created: bool


class InvalidSnapshotError(ValueError):
    """Het snapshot kan niet worden gemaakt of getoond; de melding zegt waarom."""


class SnapshotInUseError(Exception):
    """Op het te wissen snapshot kwam intussen een analyse; er is niets gewist."""


@dataclass(frozen=True, slots=True)
class DocumentBlocker:
    """Wat verwijderen van een document tegenhoudt: een snapshot met een bron op een
    waarneming van het document (met `peildatum`) of een notitie met een geciteerde
    bronverwijzing naar het document (documentketen 2b; `id` is de notitie). De frontend
    maakt er tekst van."""

    kind: Literal["snapshot", "notitie"]
    id: UUID
    peildatum: date | None = None


@dataclass(frozen=True, slots=True)
class DocumentUse:
    """Wat verwijderen van een document meeneemt en wat het tegenhoudt.

    `observations` telt alle waarnemingen op het document (ook ingetrokken). `blockers` zijn
    snapshots en notities (oudste eerst), `citations` de citaten naar het document;
    Application geeft die hun analysenummer.
    """

    observations: int
    blockers: tuple[DocumentBlocker, ...]
    citations: tuple[UUID, ...]


# Subeenheden van een valuta in een dividendlevering: bedrag maal 0,01 in de hoofdvaluta
# (besluit valuta, punt 3).
_SUBUNITS = {"GBX": "GBP", "GBp": "GBP", "ZAc": "ZAR"}
_SUBUNIT = Decimal("0.01")


def quote_subunit(raw: str) -> tuple[str, Decimal] | None:
    """De hoofdvaluta en factor van een bekende koerseenheid."""
    currency = _SUBUNITS.get(raw)
    return (currency, _SUBUNIT) if currency is not None else None


@dataclass(frozen=True, slots=True)
class PendingDelivery:
    """Herkomst voor verwerking. Alleen de uitkomst komt in de importhistorie."""

    target: ImportTarget
    record: ImportRecord | ReportImport


def fx_code(pair: str) -> str:
    """De EODHD-code van een wisselkoers: `EURUSD.FOREX` is één EUR in USD."""
    return f"{pair}.FOREX"


def years_back(today: date, years: int) -> date:
    try:
        return today.replace(year=today.year - years)
    except ValueError:  # 29 februari
        return today.replace(year=today.year - years, day=28)
