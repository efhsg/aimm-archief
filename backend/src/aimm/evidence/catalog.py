"""De begrippencatalogus: de enige veldcatalogus (MVP), uit canonical-validatie §2.

Elke rij van de tabellen in §2 is hier precies één begrip, in dezelfde volgorde. Bewuste
afwijkingen, met reden:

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
- Valuta: het Ahold-dossier rapporteert en noteert in EUR (§3), dus een geldbegrip vraagt
  EUR. Segmentcijfers vragen hier EUR; de segmentvaluta volgt met de documentinvoer.
- Bron "E ✓" en "E + controle" zijn E; "E (…) → D" is E→D; "D (eventueel ECB)" is D.
- Besluit 8 (canonical-validatie §4): een leveranciersbedrag telt pas na bevestiging tegen
  het document. Daarom is elk begrip met eenheid `bedrag` en bron E sinds versie 5 E→D:
  de dertien begrippen van versie 4, waaronder `netto_omzet`, `belastinglast` en
  `operationele_kasstroom`. E+D blijft E+D; begrippen met een andere eenheid houden E.
- Leaseaflossingen: §2 noemt bron D, de catalogus E→D. Het leveranciersaggregaat is
  afgewezen (§3, jaarverslagaansluiting 7 november): EODHD levert geen passende post,
  dus een leveranciers- of handmatige waarde telt alleen na documentbevestiging; bij D
  zou zo'n gekozen waarde zonder bevestiging wel tellen. Sinds versie 2.
- Guidance is O; §2 maakt het V* zodra een aanname erop steunt, dat bepaalt fase 3.
  §2 vraagt de laatste en vorige versie; de controle vraagt één waarneming op de
  peildatum, omdat de invoer van F2.7 geen publicatiedatum kent om versies per
  publicatie (§4, besluit 7) te onderscheiden. Als O-begrip raakt dit de uitkomst niet.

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

- Bruto schuld (sinds versie 12, bruto-schuld-grote-jaarverslagen): `bruto_schuld_totaal` staat
  niet in §2. Het is het gepubliceerde totaal inclusief leases (EODHD
  `shortLongTermDebtTotal`, alleen de jaarsectie), met bron E: een figure-run vraagt het niet,
  zodat een afgerond documentbedrag geen conflict geeft; de volledigheidscontrole leidt daaruit met
  `leaseverplichtingen` van dezelfde levering `bruto_schuld_zonder_leases` af, zoals §3 die
  waarde bepaalt.

Verhoog `CATALOG_VERSION` bij elke inhoudelijke wijziging van de catalogus.
"""

from datetime import date

from aimm.evidence.contracts import (
    Concept,
    ExpectedSource,
    Obligation,
    PeriodRequirement,
    Sign,
)

CATALOG_VERSION = 12

_CURRENT = PeriodRequirement("actueel: op de peildatum", reference_date=True)
_PER_FISCAL_YEAR = PeriodRequirement("per boekjaar: 5 afgesloten boekjaren", fiscal_years=5)
_YEARS_AND_QUARTERS = PeriodRequirement(
    "5 afgesloten boekjaren en de kwartalen van de laatste 2 afgesloten boekjaren",
    fiscal_years=5,
    quarter_years=2,
)
_YEAR_ENDS = PeriodRequirement("jaarultimo: einde van 5 afgesloten boekjaren", year_ends=5)
_DAILY_FIVE_YEARS = PeriodRequirement("dagelijks over 5 jaar tot de peildatum", series_years=5)


def _eur(  # noqa: PLR0913 — de catalogusvelden blijven expliciet
    key: str,
    definition: str,
    periods: PeriodRequirement,
    source: ExpectedSource,
    obligation: Obligation,
    *,
    sign: Sign = "vrij",
) -> Concept:
    """Een bedrag in EUR (volle eenheden), zonder berekening; V* staat er voluit."""
    return Concept(key, definition, "bedrag", "EUR", periods, source, obligation, sign=sign)


_NN: Sign = "niet-negatief"


_P = _YEARS_AND_QUARTERS  # resultatenrekening en kasstroom
_B = _YEAR_ENDS  # balans

CATALOG: tuple[Concept, ...] = (
    # Identiteit en kalender
    Concept(
        "identiteit",
        "Onderneming, effect en notering: naam, ISIN, beurs, ticker en noteringsvaluta",
        "tekst",
        None,
        _CURRENT,
        "E",
        "V",
    ),
    Concept(
        "leverancierscode",
        "Leverancierscode per notering (AD.AS), met geldigheid",
        "tekst",
        None,
        _CURRENT,
        "E",
        "V",
    ),
    Concept(
        "rapportagevaluta_standaard",
        "Rapportagevaluta en verslaggevingsstandaard (EUR, IFRS-EU verwacht)",
        "tekst",
        None,
        _PER_FISCAL_YEAR,
        "D",
        "V",
    ),
    Concept(
        "boekjaarkalender",
        "Boekjaarkalender: begin- en einddatum en aantal weken (52/53) per boekjaar en kwartaal",
        "weken",
        None,
        _YEARS_AND_QUARTERS,
        "D",
        "V",
    ),
    # Resultatenrekening
    _eur("netto_omzet", "Netto-omzet (R)", _P, "E→D", "V", sign=_NN),
    _eur("brutomarge", "Brutomarge", _P, "E→D", "O"),
    _eur("bedrijfsresultaat_ifrs", "Bedrijfsresultaat volgens IFRS (EBIT)", _P, "E→D", "V"),
    _eur(
        "underlying_bedrijfsresultaat",
        "Underlying bedrijfsresultaat (Ahold-definitie)",
        _P,
        "D",
        "V",
    ),
    _eur(
        "afschrijvingen_amortisatie",
        "Afschrijvingen en amortisatie, inclusief gebruiksrechten (D&A), positief is last",
        _P,
        "E→D",
        "V",
        sign=_NN,
    ),
    _eur(
        "aandelengebaseerde_beloning",
        "Aandelengebaseerde beloning (SBC), positief is last",
        _P,
        "E→D",
        "V",
        sign=_NN,
    ),
    _eur("rentelasten_totaal", "Rentelasten, totaal, positief is last", _P, "E→D", "V", sign=_NN),
    _eur(
        "leaserente",
        "Leaserente: rentelast op leaseverplichtingen (IFRS 16), deel van de rentelasten; "
        "geen betaalde rente, positief is last",
        _P,
        "D",
        "O",
        sign=_NN,
    ),
    _eur("rentebaten", "Rentebaten", _P, "E→D", "O", sign=_NN),
    _eur(
        "resultaat_voor_belasting",
        "Resultaat vóór belasting zoals gerapporteerd; bij Ahold exclusief het aandeel in "
        "het resultaat van joint ventures en deelnemingen",
        _P,
        "D",
        "V",
    ),
    _eur("belastinglast", "Belastinglast, positief is last", _P, "E→D", "V"),
    _eur(
        "nettowinst_gewone_aandeelhouders",
        "Nettowinst toe te rekenen aan gewone aandeelhouders (NI)",
        _P,
        "E→D",
        "V",
    ),
    _eur(
        "resultaat_beeindigde_activiteiten", "Resultaat uit beëindigde activiteiten", _P, "E→D", "O"
    ),
    Concept(
        "eenmalige_posten",
        "Eenmalige posten: bijzondere waardeverminderingen, herstructurering, boekwinsten, "
        "transactiekosten en pensioeneffecten, met definitie",
        "bedrag",
        "EUR",
        _P,
        "D",
        "V*",
        "normalisatie van het resultaat",
    ),
    Concept(
        "wpa_verwaterd_underlying",
        "Winst per aandeel, verwaterd underlying",
        "bedrag_per_aandeel",
        "EUR",
        _P,
        "E",
        "O",
    ),
    Concept(
        "wpa_ifrs",
        "Winst per aandeel, gewoon en verwaterd volgens IFRS",
        "bedrag_per_aandeel",
        "EUR",
        _P,
        "D",
        "O",
    ),
    # Kasstroom
    _eur("operationele_kasstroom", "Operationele kasstroom (CFO)", _P, "E→D", "V"),
    _eur(
        "capex_totaal",
        "Capex totaal (materieel en immaterieel), positief is uitgave",
        _P,
        "E→D",
        "V",
        sign=_NN,
    ),
    Concept(
        "capex_onderhoud_groei",
        "Capex gesplitst naar onderhoud/vervanging en groei, met definitie",
        "bedrag",
        "EUR",
        _P,
        "D/H",
        "V*",
        "A.5 onderhouds- en groeicapex",
    ),
    _eur(
        "leasebetalingen",
        "Alle betalingen op leaseverplichtingen in de kasstroom (IFRS 16), hoofdsom en rente "
        "samen, positief is uitgave. Toont de onderneming één regel zoals 'Repayment of lease "
        "liabilities' of 'Payments of lease liabilities', dan is dat deze waarde, ook als rente "
        "erin zit.",
        _P,
        "D",
        "V",
        sign=_NN,
    ),
    Concept(
        "leaseaflossingen",
        "Alleen de hoofdsom van leasebetalingen, positief is uitgave. Alleen als de onderneming "
        "hoofdsom en rente als aparte regels of in een toelichting apart toont; een regel die "
        "beide bevat, is `leasebetalingen`.",
        "bedrag",
        "EUR",
        _P,
        "E→D",
        "V*",
        "Berekeningen met afzonderlijke leasehoofdsom",
        sign=_NN,
    ),
    _eur("mutatie_werkkapitaal", "Mutatie werkkapitaal", _P, "E→D", "V"),
    _eur("betaald_dividend", "Betaald dividend, positief is uitgave", _P, "E→D", "V", sign=_NN),
    _eur(
        "inkoop_eigen_aandelen",
        "Netto inkoop eigen aandelen (inkoop min uitgifte), positief is uitgaand",
        _P,
        "E→D",
        "V",
    ),
    _eur(
        "opname_schuld",
        "Opname van schuld: bruto kasstroom uit nieuwe leningen, zonder de netto mutatie van "
        "kortlopende schuld; positief is ontvangen kas",
        _P,
        "D",
        "O",
        sign=_NN,
    ),
    _eur(
        "aflossing_schuld",
        "Aflossing van schuld: bruto kasstroom voor afgeloste leningen, zonder de netto "
        "mutatie van kortlopende schuld; positief is betaalde kas",
        _P,
        "D",
        "O",
        sign=_NN,
    ),
    _eur(
        "vrije_kasstroom_ahold",
        "Vrije kasstroom volgens Ahold-definitie (controle tegen eigen berekening)",
        _P,
        "D",
        "O",
    ),
    # Balans
    _eur(
        "liquide_middelen",
        "Liquide middelen exclusief geblokkeerde kas, zoals in het kasstroomoverzicht (C)",
        _B,
        "E→D",
        "V",
        sign=_NN,
    ),
    _eur(
        "kortlopende_beleggingen",
        "Kortlopende beleggingen; niet vrij beschikbare kas",
        _B,
        "E+D",
        "O",
        sign=_NN,
    ),
    _eur(
        "bruto_schuld_zonder_leases",
        "Bruto financiële schuld zonder leases (B). Een totaal inclusief leases is "
        "`bruto_schuld_totaal`.",
        _B,
        "E→D",
        "V",
        sign=_NN,
    ),
    _eur("leaseverplichtingen", "Leaseverplichtingen", _B, "E→D", "V", sign=_NN),
    _eur(
        "bruto_schuld_totaal",
        "Bruto financiële schuld inclusief leaseverplichtingen, zoals de onderneming die als "
        "totaal publiceert (bijvoorbeeld 'Gross debt'); geen nettoschuld.",
        _B,
        "E",
        "O",
        sign=_NN,
    ),
    _eur("minderheidsbelangen", "Minderheidsbelangen", _B, "D", "V"),
    _eur("voorraden", "Voorraden", _B, "E→D", "V", sign=_NN),
    _eur("handelsvorderingen", "Handelsvorderingen", _B, "E→D", "V", sign=_NN),
    _eur("schulden_aan_leveranciers", "Schulden aan leveranciers", _B, "E→D", "V", sign=_NN),
    _eur("eigen_vermogen", "Eigen vermogen", _B, "E→D", "O"),
    _eur(
        "goodwill_mva_gebruiksrechten",
        "Goodwill, materiële vaste activa, gebruiksrechten",
        _B,
        "E+D",
        "O",
    ),
    _eur("pensioenverplichtingen", "Pensioenverplichtingen", _B, "D", "O"),
    Concept(
        "kredietfaciliteiten",
        "Kredietfaciliteiten, vervalschema en convenanten, met contractdefinitie",
        "bedrag",
        "EUR",
        _B,
        "D",
        "V*",
        "A.6 liquiditeitstoets bij krappe ruimte",
    ),
    # Aandelen, koers en dividend
    Concept(
        "aandelen_uitstaand",
        "Uitstaande gewone aandelen exclusief eigen aandelen (S), op balansdatum en actueel",
        "aantal",
        None,
        PeriodRequirement(
            "jaarultimo: einde van 5 afgesloten boekjaren, en de peildatum",
            year_ends=5,
            reference_date=True,
        ),
        "E→D",
        "V",
        sign=_NN,
    ),
    Concept(
        "gewogen_gemiddeld_aantal_aandelen",
        "Gewogen gemiddeld aantal gewone aandelen",
        "aantal",
        None,
        _PER_FISCAL_YEAR,
        "D",
        "V",
    ),
    Concept(
        "gewogen_gemiddeld_aantal_aandelen_verwaterd",
        "Gewogen gemiddeld aantal aandelen, verwaterd",
        "aantal",
        None,
        _PER_FISCAL_YEAR,
        "D",
        "V",
    ),
    Concept(
        "eigen_aandelen_andere_klassen",
        "Eigen aandelen; andere aandelenklassen",
        "aantal",
        None,
        PeriodRequirement("jaarultimo: einde van 5 boekjaren", year_ends=5),
        "D",
        "O",
    ),
    Concept(
        "splitsingen_kapitaalhandelingen",
        "Splitsingen, aandelensamenvoegingen en kapitaalterugbetalingen",
        "verhouding",
        None,
        PeriodRequirement("reeks vanaf 2014", series_from=date(2014, 1, 1)),
        "E+D",
        "V",
    ),
    Concept(
        "slotkoers",
        "Slotkoers zoals verhandeld (P0), in de valuta van de notering",
        "bedrag_per_aandeel",
        "EUR",
        PeriodRequirement(
            "dagelijks over 5 jaar en de slotkoers op de peildatum",
            reference_date=True,
            series_years=5,
        ),
        "E",
        "V",
    ),
    Concept(
        "aangepaste_slotkoers",
        "Aangepaste slotkoers",
        "bedrag_per_aandeel",
        "EUR",
        _DAILY_FIVE_YEARS,
        "E",
        "O",
    ),
    Concept(
        "dividend_per_aandeel",
        "Dividend per aandeel: ex-datum, betaaldatum, onaangepast bedrag, valuta, interim of "
        "slot; aankondigingsdatum uit het document",
        "bedrag_per_aandeel",
        "EUR",
        PeriodRequirement("reeks vanaf 2016", series_from=date(2016, 1, 1)),
        "E+D",
        "V",
    ),
    Concept(
        "dividend_inkoopbeleid",
        "Dividend- en inkoopbeleid (uitkeringsgrondslag, bandbreedte), laatste versie met datum",
        "fractie",
        None,
        _CURRENT,
        "D",
        "O",
    ),
    Concept(
        "adr_verhouding",
        "ADR-verhouding, alleen bij gebruik van een ADR",
        "verhouding",
        None,
        _CURRENT,
        "D",
        "O",
    ),
    # Onderbouwing van aannames
    Concept(
        "segmentcijfers",
        "Segmentcijfers: omzet, underlying bedrijfsresultaat, capex en winkelaantal per segment",
        "bedrag",
        "EUR",
        _P,
        "D",
        "V*",
        "kernaanname over omzet en marge",
    ),
    Concept(
        "vergelijkbare_omzetgroei",
        "Vergelijkbare omzetgroei per segment",
        "fractie",
        None,
        PeriodRequirement("de kwartalen van de laatste 2 afgesloten boekjaren", quarter_years=2),
        "D",
        "O",
    ),
    Concept(
        "wisselkoers_eur_usd",
        "Wisselkoers EUR/USD, gemiddeld en ultimo, zoals gebruikt in het verslag",
        "wisselkoers",
        None,
        _P,
        "D",
        "V*",
        "segmentvertaling naar EUR",
    ),
    Concept(
        "guidance",
        "Guidance: maatstaf, Ahold-definitie, doelperiode, waarde of bandbreedte, "
        "publicatiedatum en bron; laatste en vorige versie",
        "volgens_maatstaf",
        None,
        _CURRENT,
        "D",
        "O",
    ),
    Concept(
        "consensusramingen",
        "Consensusramingen, gelabeld als consensus, met datum",
        "volgens_maatstaf",
        None,
        _CURRENT,
        "E",
        "O",
    ),
)
