"""Publieke Analytics-contracten volgens bijlage A, versie 3.0."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal, Protocol

type Scenariorol = Literal["negatief", "bescheiden tegenvaller", "basis", "positief"]
type Cashbeleid = Literal["vasthouden", "inkoop", "dividend boven de buffer"]
type Uitkeringsbasis = Literal["beleid", "capaciteit"]
type Eenheid = Literal[
    "bedrag", "bedrag per aandeel", "aandelen", "fractie", "jaren", "toetsmomenten"
]
type Status = Literal[
    "bruikbaar",
    "conditioneel",
    "niet financierbaar",
    "geblokkeerd",
    "onbeschikbaar",
    "niet van toepassing",
]


@dataclass(frozen=True, slots=True, kw_only=True)
class Methode:
    kasstroombasis: Literal["fcfe"]
    eindfase: Literal["perpetuiteit"]
    uitkeringsbasis: Uitkeringsbasis
    leases: Literal["financiering", "operationeel"] | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class Stand:
    """Bedragen en aandelen staan op dezelfde schaal. Prijzen zijn per gewoon aandeel."""

    omzet: Decimal
    cash: Decimal | None
    bruto_schuld: Decimal
    aandelen: Decimal | None
    werkkapitaal: Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class Datum:
    """Kalenderdatum zonder `datetime`, zodat de rekenkern geen klok kan importeren."""

    jaar: int
    maand: int
    dag: int


@dataclass(frozen=True, slots=True, kw_only=True)
class Bronwaarde:
    waarde: Decimal
    bron: str
    peildatum: Datum


@dataclass(frozen=True, slots=True, kw_only=True)
class Markt:
    rf: Bronwaarde
    beta: Bronwaarde
    erp: Bronwaarde
    indexrendement: Bronwaarde
    indexbeperking: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class Cashbeloning:
    """Cash-equivalente SBC."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Verwateringspad:
    fractie_openingsaandelen: Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class Beloningsbudget:
    afwikkelingswaarde: Decimal
    referentieprijs: Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class Aandelentransactie:
    bedrag: Decimal
    prijs: Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class Jaarinvoer:
    omzetgroei: Decimal
    ebitmarge: Decimal
    afschrijvingsratio: Decimal
    sbc_ratio: Decimal
    schuldrentevoet: Decimal
    cashrentevoet: Decimal
    belastingtarief: Decimal
    werkkapitaalratio: Decimal
    overige_nietkas: Decimal
    cashcorrectie: Decimal
    capexratio: Decimal
    leaseaflossingsratio: Decimal
    nieuwe_schuld: Decimal
    aflossing: Decimal
    sbc: Cashbeloning | Verwateringspad | Beloningsbudget
    emissie: Aandelentransactie | None
    vrijwillige_inkoop: Aandelentransactie | None
    compensatie_inkoopprijs: Decimal | None
    dividendvloer: Decimal
    payout: Decimal
    cashbeleid: Cashbeleid


@dataclass(frozen=True, slots=True, kw_only=True)
class Terminaal:
    groei: Decimal
    rendement_nieuw_eigen_vermogen: Decimal
    cashbeloningsratio: Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class Verkoopbedrag:
    naam: str
    bedrag_per_aandeel: Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class EconomischeVerkoop:
    naam: str


@dataclass(frozen=True, slots=True, kw_only=True)
class EvEbitdaVerkoop:
    naam: str
    ev_ebitda: Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class FcfeVerkoop:
    naam: str
    p_fcfe: Literal["zonder herwaardering"]


type Multipleverkoop = EvEbitdaVerkoop | FcfeVerkoop
type Verkoopaanname = Verkoopbedrag | EconomischeVerkoop | EvEbitdaVerkoop | FcfeVerkoop


@dataclass(frozen=True, slots=True, kw_only=True)
class EvPosten:
    kortlopende_beleggingen: Decimal
    minderheidsbelangen: Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class Horizonbrug:
    aandelen: Decimal | None
    bruto_schuld: Decimal
    cash: Decimal | None
    ebit: Decimal
    afschrijvingen: Decimal
    nettowinst: Decimal | None
    fcfe: Decimal | None
    overtollige_cash: Decimal | None
    ev_posten: EvPosten | None
    operationele_leases: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class Scenario:
    rol: Scenariorol
    gewicht: Decimal
    jaren: tuple[Jaarinvoer, ...]
    bufferpad: tuple[Decimal, ...]  # opening, gevolgd door elk jaarultimo
    terminaal: Terminaal
    verkoopaanname: Verkoopaanname


@dataclass(frozen=True, slots=True, kw_only=True)
class GroeiInterval:
    ondergrens: Decimal
    bovengrens: Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class Voorbehoud:
    """Een beslissende lacune met een leesbare vindplaats; `bron` is leeg als die ontbreekt."""

    tekst: str
    bron: str = ""


@dataclass(frozen=True, slots=True, kw_only=True)
class Invoer:
    p0: Decimal
    peildatum: Datum
    h: int
    n: int
    opening: Stand
    scenarios: tuple[Scenario, ...]
    markt: Markt | None
    q: Decimal
    zoekinterval: GroeiInterval
    marges: tuple[Decimal, ...]
    beslissende_lacunes: tuple[Voorbehoud, ...] = ()
    methode: Methode
    stresspad: Scenariorol
    core_fcfe_referentie: Decimal | None
    verliesbudget: Decimal | None = None
    concentratiegrens: Decimal | None = None
    ev_posten: EvPosten | None = None
    k_e_zoekinterval: GroeiInterval | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class Jaarbrug:
    begin: Stand
    eind: Stand
    ebit: Decimal
    schuldrentevoet: Decimal
    belastingtarief: Decimal
    schuldrente: Decimal
    cashrente: Decimal | None
    ebt: Decimal | None
    belasting: Decimal | None
    nettowinst: Decimal | None
    afschrijvingen: Decimal
    sbc_kosten: Decimal
    sbc_addback: Decimal
    sbc_aandelen: Decimal | None
    delta_werkkapitaal: Decimal
    overige_nietkas: Decimal
    cashcorrectie: Decimal
    cfo: Decimal | None
    capex: Decimal
    leaseaflossing: Decimal
    cash_fcf: Decimal | None
    cash_fcfe: Decimal | None
    nieuwe_schuld: Decimal
    aflossing: Decimal
    emissieopbrengst: Decimal
    externe_aandelen: Decimal
    inkoopcash: Decimal | None
    ingekochte_aandelen: Decimal | None
    gewoon_dividend: Decimal | None
    cash_voor_sweep: Decimal | None
    extra_dividend: Decimal | None
    dividend: Decimal | None
    dividend_per_aandeel: Decimal | None
    cashbeleid: Cashbeleid
    buffer: Decimal

    @property
    def dividendbedrag_per_aandeel(self) -> Decimal:
        """Alleen voor paden met een bekende aandelenstand."""
        if self.dividend_per_aandeel is None:
            raise ValueError("Dividend per aandeel ontbreekt")
        return self.dividend_per_aandeel


@dataclass(frozen=True, slots=True, kw_only=True)
class Liquiditeit:
    jaar: int
    cash: Decimal
    buffer: Decimal
    ruimte: Decimal
    soort: Literal["toereikend", "buffertekort", "financieringstekort"]
    tekort: Decimal


@dataclass(frozen=True, slots=True)
class Maat:
    waarde: Decimal | None
    status: Status
    redenen: tuple[str, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class Controle:
    naam: str
    verwacht: Decimal | None
    berekend: Decimal | None
    verschil: Decimal | None
    eenheid: Eenheid
    tolerantie: Decimal | None
    status: Literal["geslaagd", "afwijking", "n.v.t."]
    reden: str | None


@dataclass(frozen=True, slots=True, kw_only=True)
class Waardering:
    ebit_norm: Decimal
    ebt_norm: Decimal
    ni_norm: Decimal
    cashbeloning_norm: Decimal
    schuldrente_norm: Decimal
    overtollige_cash: Decimal | None
    herinvesteringsfractie: Decimal | None
    fcfe_n_plus_1: Decimal | None
    tv: Maat
    p_n: Maat
    v0: Maat
    p_h: Maat


@dataclass(frozen=True, slots=True, kw_only=True)
class Indexvergelijking:
    indexrendement: Bronwaarde | None
    status: Literal["vergelijkbaar", "beperkt vergelijkbaar", "niet vergelijkbaar"]
    verschil: Decimal | None
    redenen: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Margeprijs:
    marge: Decimal
    prijs: Maat


@dataclass(frozen=True, slots=True, kw_only=True)
class Horizonrendement:
    modelprijs: Maat
    irr: Maat
    irr_label: str | None


@dataclass(frozen=True, slots=True, kw_only=True)
class Scenariouitvoer:
    rol: Scenariorol
    gewicht: Decimal
    methode: Methode
    jaren: tuple[Jaarbrug, ...]
    liquiditeit: tuple[Liquiditeit, ...]
    liquiditeitslabel: str
    waardering: Waardering
    verkoopaanname: Verkoopaanname
    gekozen_verkoop: Maat
    horizonbrug: Horizonbrug
    omslagmultiple: Maat
    eindmultiple: Maat
    horizonrendement: Horizonrendement
    koopgrens: Maat
    langetermijnrendement: Maat
    indexvergelijking: Indexvergelijking
    benodigde_verkoop_q: Maat
    benodigde_verkoop_nul: Maat
    veiligheidsmarge: Maat
    opwaarts_potentieel: Maat
    margeprijzen: tuple[Margeprijs, ...]
    controles: tuple[Controle, ...]


class ScenarioVoorWeging(Protocol):
    """Scenariovelden die de weging en de rastercel lezen."""

    @property
    def rol(self) -> Scenariorol: ...
    @property
    def gewicht(self) -> Decimal: ...
    @property
    def jaren(self) -> tuple[Jaarbrug, ...]: ...
    @property
    def gekozen_verkoop(self) -> Maat: ...
    @property
    def koopgrens(self) -> Maat: ...


@dataclass(frozen=True, slots=True, kw_only=True)
class GewogenUitvoer:
    dividenden: tuple[Decimal, ...]
    verkoop: Maat
    koopgrens: Maat
    irr: Maat
    irr_label: str | None
    controles: tuple[Controle, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class OmgekeerdeToets:
    interval: GroeiInterval
    vaste_invoer: Invoer
    aantal_oplossingen: int
    omzetgroei: Maat
    terugrekening: Controle | None


@dataclass(frozen=True, slots=True, kw_only=True)
class Stresstoets:
    rol: Scenariorol
    verlies_p0: Maat
    verlies_koopgrens: Maat
    positielimiet: Decimal | None
    concentratiegrens_bindt: bool | None


@dataclass(frozen=True, slots=True, kw_only=True)
class FcfeToets:
    referentie: Decimal | None
    overtollige_cash_p0: Decimal
    overtollige_cash_h: Decimal | None
    fcfe_h: Decimal | None
    multiple: Decimal | None
    verkoopprijs: Maat
    irr: Maat
    economische_prijs: Maat


@dataclass(frozen=True, slots=True)
class Multiples:
    kw: Maat
    ev_ebitda: Maat


@dataclass(frozen=True, slots=True, kw_only=True)
class Uitvoer:
    methode: Methode
    waarderingslabel: str
    calculation_version: int
    contractversie: str
    eigenvermogenskosten: Decimal | None
    scenarios: tuple[Scenariouitvoer, ...]
    gewogen: GewogenUitvoer
    omgekeerde_toets: OmgekeerdeToets
    stress: Stresstoets
    p_fcfe_toets: FcfeToets
    gewogen_omslagmultiple: Maat
    omslag_k_e: Maat
