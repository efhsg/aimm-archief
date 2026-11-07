"""De begrippencatalogus: de enige veldcatalogus (MVP), uit canonical-validatie §2.

Elke rij van de tabellen in §2 is hier precies één begrip, in dezelfde volgorde. Bewuste
afwijkingen, met reden:

- Rentelasten: §2 noemt het totaal V en de splitsing naar leaserente O; dat zijn twee
  begrippen (`rentelasten_totaal`, `rentelasten_splitsing`), omdat één begrip één
  verplichting heeft.
- Een rij met meerdere grootheden (bijvoorbeeld "resultaat vóór belasting en
  belastinglast") blijft één begrip; de splitsing hoort bij de normalisatie van
  `fundamentals`, die buiten F2.7 valt.
- Valuta: het Ahold-dossier rapporteert en noteert in EUR (§3), dus een geldbegrip vraagt
  EUR. Segmentcijfers vragen hier EUR; de segmentvaluta volgt met de documentinvoer.
- Bron "E ✓" en "E + controle" zijn E; "E (…) → D" is E→D; "D (eventueel ECB)" is D.
- Leaseaflossingen: §2 noemt bron D, de catalogus E→D. Het leveranciersaggregaat is
  afgewezen (§3, jaarverslagaansluiting 7 november): EODHD levert geen passende post,
  dus een leveranciers- of handmatige waarde telt alleen na documentbevestiging; bij D
  zou zo'n gekozen waarde zonder bevestiging wel tellen. Sinds versie 2.
- Guidance is O; §2 maakt het V* zodra een aanname erop steunt, dat bepaalt fase 3.
  §2 vraagt de laatste en vorige versie; de controle vraagt één waarneming op de
  peildatum, omdat de invoer van F2.7 geen publicatiedatum kent om versies per
  publicatie (§4, besluit 7) te onderscheiden. Als O-begrip raakt dit de uitkomst niet.

Verhoog `CATALOG_VERSION` bij elke inhoudelijke wijziging van de catalogus.
"""

from datetime import date

from aimm.evidence.contracts import Concept, ExpectedSource, Obligation, PeriodRequirement

CATALOG_VERSION = 3

_CURRENT = PeriodRequirement("actueel: op de peildatum", reference_date=True)
_PER_FISCAL_YEAR = PeriodRequirement("per boekjaar: 5 afgesloten boekjaren", fiscal_years=5)
_YEARS_AND_QUARTERS = PeriodRequirement(
    "5 afgesloten boekjaren en 8 afgesloten kwartalen", fiscal_years=5, quarters=8
)
_YEAR_AND_QUARTER_ENDS = PeriodRequirement(
    "jaar- en kwartaalultimo: einde van 5 boekjaren en 8 kwartalen", year_ends=5, quarter_ends=8
)
_DAILY_FIVE_YEARS = PeriodRequirement("dagelijks over 5 jaar tot de peildatum", series_years=5)


def _eur(
    key: str,
    definition: str,
    periods: PeriodRequirement,
    source: ExpectedSource,
    obligation: Obligation,
) -> Concept:
    """Een bedrag in EUR (volle eenheden), zonder berekening; V* staat er voluit."""
    return Concept(key, definition, "bedrag", "EUR", periods, source, obligation)


_P = _YEARS_AND_QUARTERS  # resultatenrekening en kasstroom
_B = _YEAR_AND_QUARTER_ENDS  # balans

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
    _eur("netto_omzet", "Netto-omzet (R)", _P, "E", "V"),
    _eur("brutomarge", "Brutomarge", _P, "E", "O"),
    _eur("bedrijfsresultaat_ifrs", "Bedrijfsresultaat volgens IFRS (EBIT)", _P, "E", "V"),
    _eur(
        "underlying_bedrijfsresultaat",
        "Underlying bedrijfsresultaat (Ahold-definitie)",
        _P,
        "D",
        "V",
    ),
    _eur(
        "afschrijvingen_amortisatie",
        "Afschrijvingen en amortisatie, inclusief gebruiksrechten (D&A)",
        _P,
        "E→D",
        "V",
    ),
    _eur("aandelengebaseerde_beloning", "Aandelengebaseerde beloning (SBC)", _P, "E→D", "V"),
    _eur("rentelasten_totaal", "Rentelasten, totaal", _P, "E", "V"),
    _eur(
        "rentelasten_splitsing",
        "Rentelasten gesplitst naar leaserente en overige rente",
        _P,
        "D",
        "O",
    ),
    _eur("rentebaten", "Rentebaten", _P, "E", "O"),
    _eur(
        "resultaat_voor_belasting_en_belastinglast",
        "Resultaat vóór belasting en belastinglast",
        _P,
        "E",
        "V",
    ),
    _eur(
        "nettowinst_gewone_aandeelhouders",
        "Nettowinst toe te rekenen aan gewone aandeelhouders (NI)",
        _P,
        "E→D",
        "V",
    ),
    _eur(
        "resultaat_beeindigde_activiteiten", "Resultaat uit beëindigde activiteiten", _P, "E", "O"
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
    _eur("operationele_kasstroom", "Operationele kasstroom (CFO)", _P, "E", "V"),
    _eur("capex_totaal", "Capex totaal (materieel en immaterieel)", _P, "E→D", "V"),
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
        "Betalingen op leaseverplichtingen, inclusief rente (IFRS 16)",
        _P,
        "D",
        "V",
    ),
    Concept(
        "leaseaflossingen",
        "Aflossing van leaseverplichtingen, alleen hoofdsom (IFRS 16)",
        "bedrag",
        "EUR",
        _P,
        "E→D",
        "V*",
        "Berekeningen met afzonderlijke leasehoofdsom",
    ),
    _eur("mutatie_werkkapitaal", "Mutatie werkkapitaal", _P, "E", "V"),
    _eur("betaald_dividend", "Betaald dividend", _P, "E→D", "V"),
    _eur("inkoop_eigen_aandelen", "Inkoop eigen aandelen", _P, "E→D", "V"),
    _eur("opname_aflossing_schuld_bruto", "Opname en aflossing van schuld, bruto", _P, "E→D", "O"),
    _eur(
        "vrije_kasstroom_ahold",
        "Vrije kasstroom volgens Ahold-definitie (controle tegen eigen berekening)",
        _P,
        "D",
        "O",
    ),
    # Balans
    _eur("liquide_middelen", "Liquide middelen (C)", _B, "E", "V"),
    _eur(
        "kortlopende_beleggingen",
        "Kortlopende beleggingen; niet vrij beschikbare kas",
        _B,
        "E+D",
        "O",
    ),
    _eur("bruto_schuld_zonder_leases", "Bruto financiële schuld zonder leases (B)", _B, "E→D", "V"),
    _eur("leaseverplichtingen", "Leaseverplichtingen", _B, "E→D", "V"),
    _eur("minderheidsbelangen", "Minderheidsbelangen", _B, "D", "V"),
    _eur(
        "werkkapitaalposten",
        "Werkkapitaalposten: voorraden, vorderingen, schulden aan leveranciers",
        _B,
        "E",
        "V",
    ),
    _eur("eigen_vermogen", "Eigen vermogen", _B, "E", "O"),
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
            "jaar- en kwartaalultimo en de peildatum",
            year_ends=5,
            quarter_ends=8,
            reference_date=True,
        ),
        "E→D",
        "V",
    ),
    Concept(
        "gewogen_gemiddeld_aantal_aandelen",
        "Gewogen gemiddeld aantal aandelen, gewoon en verwaterd",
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
        PeriodRequirement("8 afgesloten kwartalen", quarters=8),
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
