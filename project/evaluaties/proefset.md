# Proefset — aandelen die samen de uitdagingen van de analyse dekken

Opgesteld op 13 december 2026 door Claude Code (Claude Opus 5.5), op verzoek van Erwin ("zorg voor een set aandelen in
zowel Europa en de VS, waarvan we verwachten dat we minimaal 95% van de uitdagingen voor onze analyses tegenkomen").
Bronnen: de codepaden van halen, normaliseren en analyseren (`evidence/normalization.py`, `evidence/completeness.py`,
`evidence/api.py`, `evidence/actualiteit.py`, `analytics/leesbehoefte.py`, `application/_run_input.py`), de vijf
snapshots op aimm-dev van 12 december en de [eerste](breedteproef-europa.md) en [tweede breedteproef](breedteproef-2.md).

**Uitkomst:** zeventien aandelen, negen in Europa en acht in de VS. Samen raken ze elke tak in de code die een waarde
kiest, omrekent, aanvult of weigert, minstens één keer. Het percentage van 95% is een oordeel, geen meting: de set dekt
alle eigenschappen die in de code een eigen pad hebben en alle eigenschappen die in de proeven tot nu toe een blokkade
gaven.

## Uitdagingen

Een uitdaging is een eigenschap van een aandeel die in de code een eigen pad neemt, of die in een proef een blokkade
gaf.

| # | Uitdaging | Waarom het telt (codepad of eerdere blokkade) |
|---|---|---|
| U1 | Bron: SEC (US GAAP), ESEF (IFRS), geen van beide | aparte mappings `_SEC_MAPPINGS`, `IFRS_ESEF`; zonder register alleen EODHD en document |
| U2 | Rekenvaluta ≠ noteringsvaluta | omrekening `koers_in_rekenvaluta`; zonder wisselkoers weigert de analyse |
| U3 | Notering in subeenheid (GBX) | `_SUBUNITS` |
| U4 | Valuta buiten EUR en USD (DKK, CHF) | marktgegevens in DKK blokkeerden Novo Nordisk (proef 2) |
| U5 | Boekjaar niet op 31 december, 52/53 weken | boekjaarlabel, ±7 dagen, `quarters()` met 13 weken |
| U6 | Halfjaarrapportage | geen halfjaarmodel; EODHD-TTM vraagt 4 kwartalen; aandelenstand (proef 1) |
| U7 | Korte historie (< 5 boekjaren) | gat "3, nodig 5" (Novo Nordisk op aimm-dev) |
| U8 | Tweede notering of aandelenklasse | Novo Nordisk ingericht op 0QIU.IL: EODHD zonder schuld en afschrijvingen |
| U9 | Recente aandelensplitsing | splitsregel van `aandelen_uitstaand` |
| U10 | Verlies of negatieve EBITDA | `opening.omzet ≤ 0` weigert; multiples en basislijn bij negatieve marges |
| U11 | Negatief eigen vermogen | EV-brug en rendement op eigen vermogen |
| U12 | Minderheidsbelangen, beëindigde activiteiten | ESEF-verschilberekening; EV/EBITDA-exit weigert zonder minderheidsbelangen |
| U13 | Omzet inclusief accijns | extensieaftrek (proef 1, Diageo) |
| U14 | Buiten de modelvorm (bank, verzekeraar) | `GicGroup`; geen verplichte begrippen |
| U15 | Sector waar het model misleidt (vastgoed) | niet herkend: geen code voor REIT's |
| U16 | Dunne dekking (small cap) | weinig EODHD-velden, kleine documentenset |
| U17 | Documenten in een andere taal dan Engels | cijfers lezen en zoeken (proef 1: Italiaans, Frans) |
| U18 | Zeer grote filings | Codex-invoer te groot bij Apple (proef 2) |

## De set

Naam, EODHD-code en uitdagingen staan als data in [scripts/proefset.tsv](../../scripts/proefset.tsv);
de ketenproef `sh scripts/verify-proefset-live.sh` en haar verslag lezen die lijst. Wijzig een aandeel
daar en in deze tabel samen.

| Aandeel | Code | Regio | Dekt | Status |
|---|---|---|---|---|
| Ahold Delhaize | AD.AS | EU | U1 ESEF, U5 (52/53 weken), U12 | op aimm-dev |
| ASML | ASML.AS | EU | U1 ESEF, netto kas | op aimm-dev |
| Novo Nordisk | NOVO-B.CO | EU | U4 DKK, U7, U8 (klasse B, ook 0QIU.IL) | op aimm-dev, verkeerde notering |
| NN Group | NN.AS | EU | U14 verzekeraar, U6 | op aimm-dev, buiten modelvorm |
| Diageo | DGE.LSE | EU | U2 (USD in GBX), U3, U5 (30 juni), U6, U13 | breedteproef |
| Air Liquide | AI.PA | EU | U6, U17 (Frans), ESEF achter | breedteproef |
| Nestlé | NESN.SW | EU | U1 zonder ESEF, U4 CHF, U6 | nieuw |
| Siemens | SIE.XETRA | EU | U5 (30 september), U12, U17 (Duits) | nieuw |
| Kendrion | KENDR.AS | EU | U16 small cap | nieuw |
| Apple | AAPL.US | VS | U1 SEC, U5 (september), U18 | op aimm-dev |
| Alphabet | GOOGL.US | VS | U8 (klasse A en C), U18 | op aimm-dev |
| Lululemon | LULU.US | VS | U5 (januari, 52/53 weken), geen dividend | op aimm-dev |
| Nvidia | NVDA.US | VS | U9 (split 10:1 in 2024), U5 (januari) | nieuw |
| Rivian | RIVN.US | VS | U10, U7 (beursgang 2021) | nieuw |
| Starbucks | SBUX.US | VS | U11, veel leases | nieuw |
| JPMorgan Chase | JPM.US | VS | U14 bank | nieuw |
| Realty Income | O.US | VS | U15 REIT | nieuw |

Wat elke uitdaging dekt: U1–U18 hebben elk minstens één aandeel; U2, U5, U6, U7 en U8 hebben er twee of meer, omdat
ze in de proeven het vaakst blokkeerden.

## Bewust niet in de set

- **Meer aandelen per eigenschap:** een tweede aandeel met dezelfde eigenschap volgt hetzelfde codepad.
- **Andere sectoren binnen de modelvorm** (industrie, consumptie, technologie): de rekenkern behandelt ze gelijk.
- **Azië, opkomende markten, ADR's als hoofdnotering:** buiten het doel EU en VS.
- **Fondsen en holdings** (Exor, Berkshire Hathaway): Berkshire valt als verzekeraar al onder U14; een holding met
  een eigen waardering is een nieuw analysetype, geen datavraag.

## Aannames en risico's

- De codes en eigenschappen van de nieuwe aandelen komen uit algemene kennis en zijn niet in EODHD nagekeken; de
  eerste proefronde toont het vanzelf.
- Een eigenschap zonder eigen codepad die toch het oordeel vertekent, valt buiten deze dekking. U15 (vastgoed) staat
  erin om precies dat te toetsen.
- De set verandert niet mee met de code. Een nieuw codepad (bijvoorbeeld een halfjaarmodel) vraagt een nieuwe
  regel in de tabel Uitdagingen.
