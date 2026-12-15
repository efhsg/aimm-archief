"""De begrippencatalogus: begrippen, hun perioden, bron en definitie.

Canonical-validatie §2 documenteert de bronbevindingen per begrip:

- Rente en schuld: één begrip heeft één waarde per periode. Daarom is `leaserente` de
  rentelast op leaseverplichtingen; de overige rente is `rentelasten_totaal` min
  `leaserente` en wordt niet opgeslagen. Opname en aflossing van schuld zijn twee bruto
  begrippen (`opname_schuld`, `aflossing_schuld`); de netto mutatie van kortlopende schuld
  valt erbuiten. Sinds versie 6, in plaats van `rentelasten_splitsing` en
  `opname_aflossing_schuld_bruto`.
- Gewogen gemiddeld aantal aandelen: om dezelfde reden twee begrippen, het gewone
  (`gewogen_gemiddeld_aantal_aandelen`) en het verwaterde
  (`gewogen_gemiddeld_aantal_aandelen_verwaterd`). Sinds versie 7.
- "Resultaat vóór belasting en belastinglast" is gesplitst in `resultaat_voor_belasting`
  en `belastinglast`, en "werkkapitaalposten" in `voorraden`, `handelsvorderingen` en
  `schulden_aan_leveranciers`: één begrip heeft één waarde per periode, en de
  leverancier levert die grootheden als aparte velden. Andere rijen met meerdere
  grootheden blijven één begrip. Sinds versie 4.
- Teken: een begrip is `niet-negatief` of `vrij`. Bij een uitgave of last zegt de
  definitie dat positief de uitgave of last is. Inkoop eigen aandelen is netto (inkoop
  min uitgifte, besluit Erwin 7 november); een jaar met netto uitgifte is negatief.
- Valuta: de catalogus kent geen vaste valuta. Een bedrag en een winst per aandeel tellen
  in de rekenvaluta van het dossier, een koers of dividend (`LISTING_PRICES`) in de valuta
  van haar notering ([besluit valuta](
  ../../../../project/aimm_canonical_validatie.md#besluit-valuta-erwin-4-december-2026)).
- Bron "E ✓" en "E + controle" zijn E; "E (…) → D" is E→D; "D (eventueel ECB)" is D.
- E→D (sinds versie 5): elk begrip met eenheid `bedrag` en bron E is E→D, de dertien
  begrippen van versie 4, waaronder `netto_omzet`, `belastinglast` en
  `operationele_kasstroom`: een cijferrun leest ze ook uit het document. Besluit D2
  (canonical-validatie §4, Erwin 11 december 2026) vervangt de bevestigingsplicht van
  besluit 8: de bronvolgorde ESEF > SEC > document > EODHD beslist, en een leveranciersbedrag
  zonder document telt met een melding. E+D blijft E+D; begrippen met een andere eenheid
  houden E.
- Leaseaflossingen: §2 noemt bron D, de catalogus E→D. Het leveranciersaggregaat is
  afgewezen (§3, jaarverslagaansluiting 7 november): EODHD levert geen passende post, dus
  een cijferrun zoekt de waarde in het document. Sinds versie 2.
- Tekstbegrippen (sinds versie 26, documentketen 4a): `guidance`, `kapitaalbeleid` (in plaats
  van `dividend_inkoopbeleid`) en `hoofdrisicos` hebben eenheid tekst, bron D en de peildatum.
  Hun waarde is een of meer letterlijke citaten met vindplaats, zonder velden of
  publicatiedatum; telt het document met de laatste verslagperiode (bronregel in
  `completeness`). `hoofdrisicos` komt alleen uit het jaarverslag.

- Kwartalen (sinds versie 8, besluit Erwin 15 november 2026): een begrip met kwartalen vraagt
  de vier kwartalen van de laatste 2 afgesloten boekjaren, niet 8 afgesloten kwartalen; een
  kwartaal van het lopende boekjaar is niet vereist. Een balanspost vraagt alleen het einde
  van 5 afgesloten boekjaren, dat ook het einde van Q4 is: een tussentijdse stand heeft geen
  jaarcijfer om tegen te rekenen. Een eis op de peildatum blijft staan.

- Documentwaarden (sinds versie 9, bronregel esef-leidend-5, spec documentcijfers): een
  documentjaar zonder ESEF- of EODHD-waarde telt, en documentkwartalen tellen via de jaarsom,
  ook een automatisch uit een kwartaalbericht of jaarverslag gelezen waarde. Dat vervangt
  voor tabellen de MVP-regel "geen automatische interpretatie van tabellen".

- Gemengde kwartalen (sinds versie 10, bronregel esef-leidend-6): per kwartaal de beste
  waarde (bevestigd, document of EODHD) telt via de jaarsom als minstens één uit een document
  komt, ook op een leidend EODHD-jaar.

- Leasedefinities (sinds versie 11, lease-definitie): één kasstroomregel met hoofdsom en rente
  samen, zoals Ahold "Repayment of lease liabilities", is `leasebetalingen`;
  `leaseaflossingen` alleen bij een apart getoonde hoofdsom.

- Geldigheid (sinds versie 16): bestaande begrippen gelden per onderneming. Marktbegrippen
  met bron D/H zijn optioneel en volgen hun publicatiedag; rente, ERP en indexrendement
  gelden per rekenvaluta (besluit valuta, punt 4). Er is geen maximale ouderdom en geen
  handmatige bronkeuze.

- Ondernemingsdefinities (sinds versie 15, catalogus-ondernemingsdefinitie): geen definitie
  noemt een onderneming; underlying resultaat en guidance volgen de definitie van de
  onderneming zelf.

- Bruto schuld (sinds versie 12, bruto-schuld-grote-jaarverslagen): `bruto_schuld_totaal` staat
  niet in §2. Het is het gepubliceerde totaal inclusief leases (EODHD
  `shortLongTermDebtTotal`, op de jaareinden alleen de jaarsectie), met bron E: een figure-run
  vraagt het niet, zodat een afgerond documentbedrag geen conflict geeft; de
  volledigheidscontrole leidt daaruit met `leaseverplichtingen` van dezelfde levering
  `bruto_schuld_zonder_leases` af, zoals §3 die waarde bepaalt. Op een boekjaareinde telt de
  ESEF-waarde als EODHD's delen er binnen 0,5% mee overeenkomen en het getelde EODHD-totaal
  meer afwijkt, anders blijft een afwijkend totaal met een melding tellen.
  Sinds versie 27 (bugfix dataset-voor-elk-aandeel) is de bron E→D: een cijferrun vraagt het
  jaarverslag alleen als geen gestructureerde waarde telt (`open_requirements`); een geteld
  totaal blijft ongemoeid, want een stand op een datum wordt niet nagelezen.

- Geen kwartalen (sinds versie 17, kalender-weg): boekjaren komen uit ESEF en aanvullend uit EODHD.
  Kwartalen worden ter plekke berekend. Resultatenrekening, kasstroom en vergelijkbare
  omzetgroei vragen alleen afgesloten boekjaren.

- Openingsdatum (sinds versie 18, spec 33, besluit Erwin 3 december 2026): kas, bruto schuld
  (totaal) en de drie werkkapitaalposten vragen naast de jaareinden de peildatum als gewenste,
  niet vereiste combinatie. Het snapshot vult die alleen met de nieuwste EODHD-kwartaalbalans na
  het laatste boekjaareinde, als alle vijf daar geldig zijn; dat telt als één bron zonder
  documentbevestiging, zoals de aandelenstand. Herziet versie 8 voor deze balansposten.

- Valuta als gegeven (sinds versie 19, spec 11, besluit valuta): een bedrag telt alleen in de
  rekenvaluta van het snapshot ("valuta X, rekenvaluta Y"); zonder rekenvaluta telt geen bedrag.

- Verplichting (spec 41, besluit Erwin 5 december 2026): de catalogus zegt welke perioden een
  begrip heeft (`periods`), niet welke verplicht zijn. Dat volgt uit de leesbehoefte van de
  rekenkern, die de samenstelling bij het opbouwen aan Evidence geeft.

- US GAAP (sinds versie 21, bugfix sec-documenten-en-afwezige-posten): onder US GAAP zit
  betaalde rente in CFO, dus is een regel "Interest paid" in een aanvullende toelichting niet
  `betaalde_rente_buiten_cfo`; de leasebetaling buiten CFO is de aflossing op financiële
  leases, die `leasebetalingen` én `leaseaflossingen` is, zodat de kasbrug geen leaserente
  afrekent. Die zinnen veranderen niets voor een IFRS-jaarverslag.

- Contractverplichtingen (sinds versie 25, bugfix werkkapitaal-contractverplichtingen): het
  kortlopende geconsolideerde totaal uit ESEF of de 10-K, met bron E: EODHD
  `currentDeferredRevenue` telt niet (bij Ahold leeg na 2023) en een document wordt er niet
  voor gezocht. Langlopende contractverplichtingen en contractactiva vallen erbuiten.

Verhoog `CATALOG_VERSION` bij een wijziging van begrip, `periods`, bron of definitie.
Een naamswijziging laat de versie gelijk. Documenten en modelvragen gebruiken de naam niet.
"""

from dataclasses import dataclass
from datetime import date
from typing import Literal

from aimm.evidence.contracts import (
    Concept,
    ExpectedSource,
    PeriodRequirement,
    Sign,
)

CATALOG_VERSION = 27

_CURRENT = PeriodRequirement("actueel: op de peildatum", reference_date=True)
_PER_FISCAL_YEAR = PeriodRequirement("per boekjaar: 5 afgesloten boekjaren", fiscal_years=5)
_YEAR_ENDS = PeriodRequirement("jaarultimo: einde van 5 afgesloten boekjaren", year_ends=5)
_DAILY_FIVE_YEARS = PeriodRequirement("dagelijks over 5 jaar tot de peildatum", series_years=5)


def _amount(  # noqa: PLR0913 — elk veld beschrijft het catalogusbegrip
    key: str,
    name: str,
    definition: str,
    periods: PeriodRequirement,
    source: ExpectedSource,
    *,
    sign: Sign = "vrij",
) -> Concept:
    """Een bedrag in volle eenheden, in de rekenvaluta van het dossier."""
    return Concept(key, name, definition, "bedrag", periods, source, sign=sign)


_NN: Sign = "niet-negatief"


_P = _PER_FISCAL_YEAR  # resultatenrekening en kasstroom
_B = _YEAR_ENDS  # balans
# Een balanspost van de opening: ook op de peildatum, gewenst (spec 33).
_B_OPENING = PeriodRequirement(
    "jaarultimo: einde van 5 afgesloten boekjaren, en de openingsdatum op de peildatum",
    year_ends=5,
    reference_date=True,
)

CATALOG: tuple[Concept, ...] = (
    # Resultatenrekening
    _amount(
        "netto_omzet",
        "Netto-omzet",
        "Netto-omzet (R), zonder accijns die de onderneming afdraagt",
        _P,
        "E→D",
        sign=_NN,
    ),
    _amount("brutomarge", "Brutomarge", "Brutomarge", _P, "E→D"),
    _amount(
        "bedrijfsresultaat_ifrs",
        "Bedrijfsresultaat (IFRS)",
        "Bedrijfsresultaat volgens IFRS (EBIT)",
        _P,
        "E→D",
    ),
    _amount(
        "underlying_bedrijfsresultaat",
        "Underlying bedrijfsresultaat",
        "Underlying bedrijfsresultaat volgens de definitie van de onderneming",
        _P,
        "D",
    ),
    _amount(
        "afschrijvingen_amortisatie",
        "Afschrijvingen en amortisatie",
        "Afschrijvingen en amortisatie, inclusief gebruiksrechten (D&A), positief is last",
        _P,
        "E→D",
        sign=_NN,
    ),
    _amount(
        "aandelengebaseerde_beloning",
        "Aandelengebaseerde beloning",
        "Aandelengebaseerde beloning (SBC), positief is last",
        _P,
        "E→D",
        sign=_NN,
    ),
    _amount(
        "rentelasten_totaal",
        "Rentelasten",
        "Rentelasten, totaal, positief is last",
        _P,
        "E→D",
        sign=_NN,
    ),
    _amount(
        "leaserente",
        "Leaserente",
        "Leaserente: rentelast op leaseverplichtingen (IFRS 16), deel van de rentelasten; "
        "geen betaalde rente, positief is last",
        _P,
        "D",
        sign=_NN,
    ),
    _amount("rentebaten", "Rentebaten", "Rentebaten", _P, "E→D", sign=_NN),
    _amount(
        "resultaat_voor_belasting",
        "Resultaat voor belasting",
        "Resultaat vóór belasting zoals de onderneming het rapporteert, ook als het aandeel "
        "in het resultaat van joint ventures en deelnemingen daarbuiten valt",
        _P,
        "D",
    ),
    _amount("belastinglast", "Belastinglast", "Belastinglast, positief is last", _P, "E→D"),
    _amount(
        "nettowinst_gewone_aandeelhouders",
        "Nettowinst gewone aandeelhouders",
        "Nettowinst toe te rekenen aan gewone aandeelhouders (NI)",
        _P,
        "E→D",
    ),
    _amount(
        "resultaat_beeindigde_activiteiten",
        "Resultaat beëindigde activiteiten",
        "Resultaat uit beëindigde activiteiten",
        _P,
        "E→D",
    ),
    Concept(
        "eenmalige_posten",
        "Eenmalige posten",
        "Eenmalige posten: bijzondere waardeverminderingen, herstructurering, boekwinsten, "
        "transactiekosten en pensioeneffecten, met definitie",
        "bedrag",
        _P,
        "D",
    ),
    Concept(
        "wpa_verwaterd_underlying",
        "Winst per aandeel, verwaterd underlying",
        "Winst per aandeel, verwaterd underlying",
        "bedrag_per_aandeel",
        _P,
        "E",
    ),
    Concept(
        "wpa_ifrs",
        "Winst per aandeel (IFRS)",
        "Winst per aandeel, gewoon en verwaterd volgens IFRS",
        "bedrag_per_aandeel",
        _P,
        "D",
    ),
    # Kasstroom
    _amount(
        "betaalde_rente_buiten_cfo",
        "Betaalde rente buiten CFO",
        "Betaalde rente buiten CFO, exclusief leasebetalingen; 0 bij bewezen afwezigheid. "
        "Onder US GAAP zit betaalde rente in de operationele kasstroom (CFO); een regel "
        "'Interest paid' in een aanvullende toelichting bij het kasstroomoverzicht is dus niet "
        "deze waarde.",
        _PER_FISCAL_YEAR,
        "E→D",
        sign=_NN,
    ),
    _amount(
        "operationele_kasstroom",
        "Operationele kasstroom",
        "Operationele kasstroom (CFO)",
        _P,
        "E→D",
    ),
    _amount(
        "capex_totaal",
        "Capex",
        "Bruto kascapex totaal (materieel en immaterieel), exclusief niet-contante "
        "leaseactivering; positief is uitgave",
        _P,
        "E→D",
        sign=_NN,
    ),
    _amount(
        "leasebetalingen",
        "Leasebetalingen",
        "Alle betalingen op leaseverplichtingen in de kasstroom (IFRS 16), hoofdsom en rente "
        "samen, positief is uitgave. Toont de onderneming één regel zoals 'Repayment of lease "
        "liabilities' of 'Payments of lease liabilities', dan is dat deze waarde, ook als rente "
        "erin zit. Onder US GAAP zijn operationele leasebetalingen en leaserente deel van CFO; "
        "dan is deze waarde alleen de aflossing op financiële leases in de financieringskasstroom "
        "(zoals 'Principal payments on finance leases').",
        _P,
        "D",
        sign=_NN,
    ),
    Concept(
        "leaseaflossingen",
        "Leaseaflossingen",
        "Alleen de hoofdsom van leasebetalingen, positief is uitgave. Alleen als de onderneming "
        "hoofdsom en rente als aparte regels of in een toelichting apart toont; een regel die "
        "beide bevat, is `leasebetalingen`. Onder US GAAP is de aflossing op financiële leases "
        "in de financieringskasstroom (zoals 'Principal payments on finance leases') deze "
        "waarde.",
        "bedrag",
        _P,
        "E→D",
        sign=_NN,
    ),
    _amount("mutatie_werkkapitaal", "Mutatie werkkapitaal", "Mutatie werkkapitaal", _P, "E→D"),
    _amount(
        "betaald_dividend",
        "Betaald dividend",
        "Betaald dividend, positief is uitgave",
        _P,
        "E→D",
        sign=_NN,
    ),
    _amount(
        "inkoop_eigen_aandelen",
        "Inkoop eigen aandelen",
        "Netto inkoop eigen aandelen (inkoop min uitgifte), positief is uitgaand",
        _P,
        "E→D",
    ),
    _amount(
        "opname_schuld",
        "Opname van schuld",
        "Opname van schuld: bruto kasstroom uit nieuwe leningen, zonder de netto mutatie van "
        "kortlopende schuld; positief is ontvangen kas",
        _P,
        "D",
        sign=_NN,
    ),
    _amount(
        "aflossing_schuld",
        "Aflossing van schuld",
        "Aflossing van schuld: bruto kasstroom voor afgeloste leningen, zonder de netto "
        "mutatie van kortlopende schuld; positief is betaalde kas",
        _P,
        "D",
        sign=_NN,
    ),
    _amount(
        "vrije_kasstroom_onderneming",
        "Vrije kasstroom onderneming",
        "Gepubliceerde vrije kasstroom; definitie verplicht in de vindplaats",
        _P,
        "D",
    ),
    # Balans
    _amount(
        "liquide_middelen",
        "Liquide middelen",
        "Liquide middelen exclusief geblokkeerde kas, zoals in het kasstroomoverzicht (C)",
        _B_OPENING,
        "E→D",
        sign=_NN,
    ),
    _amount(
        "kortlopende_beleggingen",
        "Kortlopende beleggingen",
        "Kortlopende beleggingen; niet vrij beschikbare kas",
        _B,
        "E+D",
        sign=_NN,
    ),
    _amount(
        "bruto_schuld_zonder_leases",
        "Bruto schuld zonder leases",
        "Bruto financiële schuld zonder leases (B). Een totaal inclusief leases is "
        "`bruto_schuld_totaal`.",
        _B,
        "E→D",
        sign=_NN,
    ),
    _amount(
        "leaseverplichtingen", "Leaseverplichtingen", "Leaseverplichtingen", _B, "E→D", sign=_NN
    ),
    _amount(
        "bruto_schuld_totaal",
        "Bruto schuld inclusief leases",
        "Bruto financiële schuld inclusief leaseverplichtingen, zoals de onderneming die als "
        "totaal publiceert (bijvoorbeeld 'Gross debt'); geen nettoschuld.",
        _B_OPENING,
        "E→D",
        sign=_NN,
    ),
    _amount("minderheidsbelangen", "Minderheidsbelangen", "Minderheidsbelangen", _B, "D"),
    _amount("voorraden", "Voorraden", "Voorraden", _B_OPENING, "E→D", sign=_NN),
    _amount(
        "handelsvorderingen",
        "Handelsvorderingen",
        "Handelsvorderingen",
        _B_OPENING,
        "E→D",
        sign=_NN,
    ),
    _amount(
        "schulden_aan_leveranciers",
        "Schulden aan leveranciers",
        "Schulden aan leveranciers",
        _B_OPENING,
        "E→D",
        sign=_NN,
    ),
    _amount(
        "contractverplichtingen",
        "Contractverplichtingen",
        "Kortlopende contractverplichtingen (vooruitontvangen bedragen van klanten), het "
        "geconsolideerde totaal",
        _B,
        "E",
        sign=_NN,
    ),
    _amount("eigen_vermogen", "Eigen vermogen", "Eigen vermogen", _B, "E→D"),
    _amount(
        "goodwill_mva_gebruiksrechten",
        "Goodwill, materiële vaste activa en gebruiksrechten",
        "Goodwill, materiële vaste activa, gebruiksrechten",
        _B,
        "E+D",
    ),
    _amount("pensioenverplichtingen", "Pensioenverplichtingen", "Pensioenverplichtingen", _B, "D"),
    Concept(
        "kredietfaciliteiten",
        "Kredietfaciliteiten",
        "Kredietfaciliteiten, vervalschema en convenanten, met contractdefinitie",
        "bedrag",
        _B,
        "D",
    ),
    # Aandelen, koers en dividend
    Concept(
        "aandelen_uitstaand",
        "Uitstaande aandelen",
        "Uitstaande gewone aandelen exclusief eigen aandelen (S), op balansdatum en actueel",
        "aantal",
        PeriodRequirement(
            "jaarultimo: einde van 5 afgesloten boekjaren, en de peildatum",
            year_ends=5,
            reference_date=True,
        ),
        "E→D",
        sign=_NN,
    ),
    Concept(
        "gewogen_gemiddeld_aantal_aandelen",
        "Gewogen gemiddeld aantal aandelen",
        "Gewogen gemiddeld aantal gewone aandelen",
        "aantal",
        _PER_FISCAL_YEAR,
        "D",
    ),
    Concept(
        "gewogen_gemiddeld_aantal_aandelen_verwaterd",
        "Gewogen gemiddeld aantal aandelen (verwaterd)",
        "Gewogen gemiddeld aantal aandelen, verwaterd",
        "aantal",
        _PER_FISCAL_YEAR,
        "D",
    ),
    Concept(
        "eigen_aandelen_andere_klassen",
        "Eigen aandelen en andere klassen",
        "Eigen aandelen; andere aandelenklassen",
        "aantal",
        PeriodRequirement("jaarultimo: einde van 5 boekjaren", year_ends=5),
        "D",
    ),
    Concept(
        "splitsingen_kapitaalhandelingen",
        "Splitsingen en kapitaalhandelingen",
        "Splitsingen, aandelensamenvoegingen en kapitaalterugbetalingen",
        "verhouding",
        PeriodRequirement("reeks vanaf 2014", series_from=date(2014, 1, 1)),
        "E+D",
    ),
    Concept(
        "slotkoers",
        "Slotkoers",
        "Slotkoers zoals verhandeld (P0), in de valuta en koerseenheid van de notering",
        "bedrag_per_aandeel",
        PeriodRequirement(
            "dagelijks over 5 jaar en de slotkoers op de peildatum",
            reference_date=True,
            series_years=5,
        ),
        "E",
        sign=_NN,
    ),
    Concept(
        "aangepaste_slotkoers",
        "Aangepaste slotkoers",
        "Aangepaste slotkoers",
        "bedrag_per_aandeel",
        _DAILY_FIVE_YEARS,
        "E",
    ),
    Concept(
        "dividend_per_aandeel",
        "Dividend per aandeel",
        "Dividend per aandeel: ex-datum, betaaldatum, onaangepast bedrag, valuta, interim of "
        "slot; aankondigingsdatum uit het document",
        "bedrag_per_aandeel",
        PeriodRequirement("reeks vanaf 2016", series_from=date(2016, 1, 1)),
        "E+D",
    ),
    Concept(
        "kapitaalbeleid",
        "Kapitaalbeleid",
        "Het kapitaalbeleid van de onderneming: uitkeringsbeleid, lopend inkoopprogramma en norm "
        "voor kas of schuld, als letterlijk citaat",
        "tekst",
        _CURRENT,
        "D",
    ),
    Concept(
        "adr_verhouding",
        "ADR-verhouding",
        "ADR-verhouding, alleen bij gebruik van een ADR",
        "verhouding",
        _CURRENT,
        "D",
    ),
    # Onderbouwing van aannames
    Concept(
        "segmentcijfers",
        "Segmentcijfers",
        "Segmentcijfers: omzet, underlying bedrijfsresultaat, capex en winkelaantal per segment",
        "bedrag",
        _P,
        "D",
    ),
    Concept(
        "vergelijkbare_omzetgroei",
        "Vergelijkbare omzetgroei",
        "Vergelijkbare omzetgroei per segment",
        "fractie",
        _PER_FISCAL_YEAR,
        "D",
    ),
    Concept(
        "wisselkoers_eur_usd",
        "Wisselkoers EUR/USD",
        "Wisselkoers EUR/USD, gemiddeld en ultimo, zoals gebruikt in het verslag",
        "wisselkoers",
        _P,
        "D",
    ),
    Concept(
        "guidance",
        "Guidance",
        "De laatste vooruitblik van de onderneming, met doelen voor de middellange termijn, als "
        "letterlijk citaat",
        "tekst",
        _CURRENT,
        "D",
    ),
    Concept(
        "hoofdrisicos",
        "Hoofdrisico's",
        "De eigen samenvatting van de hoofdrisico's door de onderneming (EU: principal risks; "
        "VS: de samenvatting van Item 1A; zonder samenvatting de koppen van de risicofactoren, "
        "zoals een overzicht van de risk factors), alleen uit het jaarverslag, als letterlijk "
        "citaat",
        "tekst",
        _CURRENT,
        "D",
    ),
    Concept(
        "consensusramingen",
        "Consensusramingen",
        "Consensusramingen, gelabeld als consensus, met datum",
        "volgens_maatstaf",
        _CURRENT,
        "E",
    ),
)


type MarketAge = tuple[int, Literal["dagen", "maanden"]]


@dataclass(frozen=True, slots=True, kw_only=True)
class MarketConcept(Concept):
    max_age: MarketAge
    euro_max_age: MarketAge | None = None


MARKET_CONCEPTS = (
    MarketConcept(
        "risicovrije_rente",
        "Risicovrije rente",
        "Risicovrije rente",
        "fractie",
        PeriodRequirement("publicatiedag", reference_date=True),
        "D/H",
        validity="valuta",
        max_age=(45, "dagen"),
        euro_max_age=(9, "maanden"),
    ),
    MarketConcept(
        "erp",
        "Aandelenrisicopremie",
        "Equity risk premium (ERP)",
        "fractie",
        PeriodRequirement("publicatiedag", reference_date=True),
        "D/H",
        validity="valuta",
        max_age=(13, "maanden"),
        euro_max_age=(9, "maanden"),
    ),
    MarketConcept(
        "wettelijk_belastingtarief",
        "Wettelijk belastingtarief",
        "Wettelijk belastingtarief",
        "fractie",
        PeriodRequirement("publicatiedag", reference_date=True),
        "D/H",
        max_age=(13, "maanden"),
    ),
    MarketConcept(
        "ongeleverde_sectorbeta",
        "Ongeleverde sectorbèta zonder kascorrectie",
        "Ongeleverde sectorbèta zonder kascorrectie; noem de bronsector in de reden",
        "verhouding",
        PeriodRequirement("publicatiedag", reference_date=True),
        "D/H",
        max_age=(13, "maanden"),
    ),
)
CATALOG += MARKET_CONCEPTS
MARKET_KEYS = frozenset(c.key for c in MARKET_CONCEPTS)
# Tekstbegrippen die alleen uit het jaarverslag komen (documentketen 4a).
ANNUAL_REPORT_ONLY = frozenset({"hoofdrisicos"})
# Bedragen per aandeel in de valuta en koerseenheid van de notering; elk ander bedrag telt in
# de rekenvaluta.
LISTING_PRICES = frozenset({"slotkoers", "aangepaste_slotkoers", "dividend_per_aandeel"})
