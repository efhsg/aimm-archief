# Gedeponeerde rapportages — één rapportagebron, ESEF als eerste implementatie

**Status:** ontwerpkeuzes door Erwin akkoord bevonden (8 november 2026: register
`filings.xbrl.org`, LEI zoeken op de dossierpagina, numerieke feiten als ruwe levering,
vergelijkende cijfers als eigen waarnemingen, ESEF onbevestigd tot F2.9, één generieke
rapportagebron met implementaties per regio); wacht op specreview, nog niet vrijgegeven
voor de lus.
**Plan:** [plan van aanpak §5, F2.6/F2.7](../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import).
**Aanleiding:** [besluit 9](../../../project/aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur)
(ESEF primaire bron voor jaarcijfers) en de ESEF-proef van 8 november
(`artifacts/esef-proef/verslag.md`, buiten Git): EODHD week voor 2024 vier keer af van het
jaarverslag, ESEF geen keer. F2.9 bevestigt een waarde met twee onafhankelijke bronnen en
heeft deze tweede bron nodig.
**Bronnen:** [canonical-validatie](../../../project/aimm_canonical_validatie.md) §4 (besluiten
8 en 9); [MVP → Lokale bedrijfsdata](../../../project/aimm_mvp.md#lokale-bedrijfsdata-als-analysebron);
[techstack → Leveranciersimport](../../../project/aimm_techstack.md#leveranciersimport-en-lokale-opslag);
[F2.7-normalisatie](../.archive/f2-7-normalisatie/spec.md) (opslag en koppeling van financiële
waarnemingen); [codestandaard](../../../.claude/rules/coding-standards.md);
[testing](../../../.claude/rules/testing.md).
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager);
de voortgang staat alleen in de todo.

## Resultaat

Evidence krijgt één **rapportagebron**: een bronneutraal contract voor het vinden, ophalen
en normaliseren van gedeponeerde rapportages van een onderneming. ESEF (Europa) is de eerste
implementatie; SEC-XBRL (VS) volgt later als tweede, zonder het contract te wijzigen.
Van elke rapportage blijven de numerieke feiten als ruwe levering bewaard; de getagde
jaarcijfers worden financiële waarnemingen met dezelfde vorm als die van EODHD, met de echte
begin- en einddatum van de periode en een vindplaats per waarde.

### 0. Het contract van de rapportagebron

Een poort in Evidence, naast die van EODHD, met per regio een adapter:

| Operatie | Invoer | Uitvoer |
|---|---|---|
| Identiteit zoeken | naam, ISIN van het effect | kandidaten: identifier (schema en code), juridische naam, land, status, en de controles "ISIN-koppeling" en "rapportages aanwezig" |
| Rapportages vinden | identifier, periodebereik | één of meer rapportageverwijzingen (bron-ID, periode-einde, originele vindplaats) |
| Rapportage ophalen | rapportageverwijzing | ruwe levering |

- Eén levering kan feiten van meer rapportages bevatten (de vorm van de SEC); daarom draagt
  elk feit zijn eigen vindplaats (filing-ID of accessienummer).
- Normaliseren gebeurt in de rekenkern met een **mappingtabel per taxonomie** naar dezelfde
  catalogusbegrippen. Deze opdracht levert de tabel voor IFRS-ESEF; US GAAP volgt met de SEC.
- Per regio verschillen bewust: het identiteitsschema (LEI tegenover CIK), het register
  en eventuele afleidingen zoals losse kwartalen uit cumulatieve perioden. Die horen in de
  adapter of de mapping van die regio, niet in het contract.
- Opslag, koppeling, bevestiging en de volledigheidscontrole kennen alleen de uitvoer van
  het contract, niet de regio.

### 1. Identiteit

De eigenaar typt geen identifier, maar zoekt op naam op de dossierpagina en bevestigt een
kandidaat; zo krijgt de notering een leveranciersidentifier van de rapportagebron. Voor ESEF
is dat `esef` met de LEI als code.

- **Zoeken.** De dossierpagina van een aandeel heeft de actie "Rapportage-identiteit
  zoeken" met een zoekveld, voorgevuld met de ondernemingsnaam. Scherm en route zijn
  bronneutraal. Voor ESEF zoekt het systeem bij GLEIF (`api.gleif.org`, geen sleutel) op naam
  en toont per kandidaat LEI, juridische naam, land en status.
- **Markeren.** Per kandidaat toont het twee controles: "ISIN-koppeling" (GLEIF koppelt de
  LEI aan de ISIN van het effect) en "ESEF-filings" (`filings.xbrl.org` heeft filings onder
  de LEI). Kandidaten met beide staan bovenaan; is er precies één, dan is die voorgeselecteerd.
  Voorbeeld: "Ahold Delhaize" geeft bij GLEIF 8 treffers; alleen Koninklijke Ahold
  Delhaize N.V. (`724500C9GNBV20UYRX36`) heeft beide.
- **Bevestigen.** Pas na bevestiging slaat het systeem de identifier op, via de bestaande
  Securities-operatie met de bestaande controle op dubbele codes. Zoeken slaat niets op.
- **Afwijkingen.** Geen treffer: melding. Geen kandidaat met ISIN-koppeling: geen
  voorselectie en een waarschuwing. Meer dan één kandidaat met beide controles: geen
  voorselectie. Status anders dan ACTIVE/ISSUED: waarschuwing bij die kandidaat. Een
  bestaande `esef`-identifier: de actie toont die en vervangt niets.
- **Netwerk.** Zoeken volgt het patroon van zoeken bij het aanmaken (F2.1): de route roept
  GLEIF en het register aan buiten een transactie, slaat niets op, en een onbereikbare
  dienst geeft `503` met een melding. Geen enkel leespad gebruikt dit zoeken.
- De import kiest de notering met precies één geldige `esef`-identifier, zoals bij EODHD.

### 2. Ophalen

- Bron: het register `filings.xbrl.org` van XBRL International. Eén request naar de lijst
  van filings voor de LEI, daarna één request per gekozen filing naar het xBRL-JSON-bestand.
  Geen sleutel nodig.
- De import neemt de filings met een boekjaareinde binnen de laatste vijf afgesloten
  boekjaren vóór de importdatum, de nieuwste filing per boekjaar.
- Elke filing is een eigen ruwe levering (payload, hash, ophaaltijd). De payload is de
  xBRL-JSON zonder tekstblokken: `documentInfo` en alle feiten met een eenheid, ook de
  dimensionale. Bij Ahold 2025 zijn dat 453 van de 586 feiten, circa 110 kB in plaats van
  16 MB. Zo kan elke numerieke mapping, ook voor segmenten, opnieuw zonder download. De hash
  van de volledige download staat in de importmetadata naast die van de payload. De importmetadata
  bevat het filing-ID en de `package_url` van het originele rapportpakket uit het register,
  zodat een waarde tegen het officiële pakket is na te kijken; het pakket zelf wordt niet
  gedownload. Wisselen naar ESAP van ESMA, zodra dat werkt, vraagt alleen een andere adapter. Een gelijke inhoud maakt geen nieuwe levering of waarnemingen.
- Een filing met een andere LEI dan gevraagd, of met fouten volgens het register
  (`error_count` groter dan 0), wordt een mislukte import met reden; de vorige
  waarnemingen blijven.
- Actualiteitsregel: 30 dagen, zoals `fundamentals`; `--force` haalt opnieuw op.
- Leesacties roepen het register nooit aan (MVP); alleen het importpad doet dat.

### 3. Normalisatie

De bestaande ingang krijgt een dataset `esef`: `normalize("esef", payload, valuta)` levert
`NormalizedFacts.financials`, net als `fundamentals`. De mapping hieronder is de tabel voor
de taxonomie IFRS-ESEF; een volgende taxonomie krijgt een eigen tabel naar dezelfde begrippen. `FinancialObservation` krijgt de
begindatum van de periode erbij (leeg bij EODHD en bij een stand). Alleen
niet-dimensionale numerieke feiten (geen as of lid buiten concept, entiteit, periode en
eenheid) tellen. Mapping naar de catalogus:

| Begrip | ESEF-concept | Soort |
|---|---|---|
| `netto_omzet` | `ifrs-full:Revenue` | stroom |
| `brutomarge` | `ifrs-full:GrossProfit` | stroom |
| `bedrijfsresultaat_ifrs` | `ifrs-full:ProfitLossFromOperatingActivities` | stroom |
| `aandelengebaseerde_beloning` | `ifrs-full:AdjustmentsForSharebasedPayments` | stroom |
| `rentelasten_totaal` | som van `ifrs-full:InterestExpense` en `ifrs-full:InterestExpenseOnLeaseLiabilities` | stroom |
| `rentebaten` | `ifrs-full:RevenueFromInterest` | stroom |
| `resultaat_voor_belasting` | `ifrs-full:ProfitLossBeforeTax` | stroom |
| `belastinglast` | `ifrs-full:IncomeTaxExpenseContinuingOperations` | stroom |
| `nettowinst_gewone_aandeelhouders` | `ifrs-full:ProfitLossAttributableToOwnersOfParent` | stroom |
| `operationele_kasstroom` | `ifrs-full:CashFlowsFromUsedInOperatingActivities` | stroom |
| `capex_totaal` | `ifrs-full:PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities` | stroom |
| `leasebetalingen` | `ifrs-full:PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities` | stroom |
| `betaald_dividend` | `ifrs-full:DividendsPaidClassifiedAsFinancingActivities` | stroom |
| `inkoop_eigen_aandelen` | `ifrs-full:PaymentsToAcquireOrRedeemEntitysShares` | stroom |
| `liquide_middelen` | `ifrs-full:CashAndCashEquivalentsIfDifferentFromStatementOfFinancialPosition` | stand |
| `kortlopende_beleggingen` | `ifrs-full:OtherCurrentFinancialAssets` | stand |
| `voorraden` | `ifrs-full:Inventories` | stand |
| `handelsvorderingen` | `ifrs-full:TradeAndOtherCurrentReceivables` | stand |
| `schulden_aan_leveranciers` | `ifrs-full:TradeAndOtherCurrentPayables` | stand |
| `eigen_vermogen` | `ifrs-full:EquityAttributableToOwnersOfParent` | stand |

Regels:

- De tabel geldt voor Ahold; een concept dat een onderneming ruimer of anders gebruikt,
  is een mappingbesluit per begrip (besluit 9). Bij Ahold dekt de capex-tag ook
  immateriële activa; dat staat als toelichting bij de mapping in de code.
- `liquide_middelen` neemt alleen de kas zonder geblokkeerde kas. Ontbreekt dat concept
  omdat de onderneming geen verschil rapporteert, dan geldt `ifrs-full:CashAndCashEquivalents`.
- Een som (`rentelasten_totaal`) telt alleen als alle onderdelen er zijn; anders geen
  waarneming.
- Uitgaven en lasten krijgen het teken van de catalogus (positief is uitgave of last).
  Een ESEF-waarde met het tegengestelde teken wordt omgerekend; de omrekening per concept
  staat in de mapping. Een negatieve waarde bij een `niet-negatief` begrip blijft staan;
  de controle keurt haar af (R2).
- Periode: een xBRL-JSON-duur `begin/einde` heeft een exclusief einde. De waarneming krijgt
  begin en einde inclusief (Ahold 2025: 30 december 2024 tot en met 28 december 2025) en
  als leverancierssleutel de einddatum. Een stand op `einde` (exclusief) krijgt de
  voorafgaande dag.
- Eenheid en valuta komen uit het feit (`iso4217:EUR`); geen standaard.
- Elke filing levert waarnemingen voor alle perioden die erin staan, ook de vergelijkende
  cijfers van het vorige jaar (besluit Erwin, 8 november). Dezelfde periode uit twee filings
  geeft twee waarnemingen, zodat een geherpresenteerd cijfer zichtbaar wordt in plaats van
  stil overschreven; kiezen hoort bij F2.9.
- Bronpad per waarde: filing-ID, concept en periode, zodat een waarde in de iXBRL-viewer
  terug te vinden is.
- Bewust niet gemapt, met reden uit de proef: `afschrijvingen_amortisatie` (alleen
  inclusief impairments getagd), `mutatie_werkkapitaal` (alleen onderdelen),
  `leaseverplichtingen` (zit in overige financiële verplichtingen) en `aandelen_uitstaand`
  (niet getagd).
- Twee feiten met hetzelfde concept en dezelfde periode en verschillende waarden maken de
  levering ongeldig, met concept en periode in de reden.

### 4. Opslag en lezen

- ESEF-waarnemingen gebruiken de opslag van de F2.7-normalisatie, met de begindatum van
  de periode erbij; de levering zegt dat de bron ESEF is. Bestaande EODHD-waarnemingen blijven ongewijzigd.
- Het leespad levert per notering de ESEF-waarnemingen van alle actuele filings, zonder
  netwerk. Bestaande HTTP-antwoorden blijven gelijk; nieuw zijn alleen de bronneutrale route
  voor identiteit zoeken en bevestigen, de gegenereerde API-typen en de actie op de
  dossierpagina.

### 5. Documentatie

- De [techstack](../../../project/aimm_techstack.md#leveranciersimport-en-lokale-opslag) noemt
  ESEF als tweede bron, met register en actualiteitsregel. Ze legt vast dat de ruwe
  ESEF-levering de numerieke feiten zonder tekstblokken is (circa 110 kB per filing), met de
  hash van de volledige download en de `package_url` van het origineel; toelichtingen komen
  uit de documentpassages (F2.8).
- De README beschrijft het zoeken van de rapportage-identiteit en het importcommando.
- [ARCHITECTURE.md](../../../ARCHITECTURE.md) noemt de rapportagebron als grens in Evidence,
  met ESEF als implementatie.
- De codestandaard (`.claude/rules/coding-standards.md` → Leespad voor bedrijfsdata) noemt
  naast zoeken bij het aanmaken (F2.1) het zoeken van de rapportage-identiteit als tweede uitzondering op
  "alleen het importpad roept een externe bron aan", met dezelfde grenzen.

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0 (`LAAG 1 GESLAAGD`);
   `docker compose run --build --rm test` eindigt met exit 0; de controles uit
   `sh scripts/verify-select.sh` eindigen met exit 0.
2. **Identiteit** (nep-GLEIF en nepregister, met requestteller):
   - Een zoekopdracht met acht kandidaten, waarvan één met ISIN-koppeling en filings, zet
     die bovenaan en selecteert hem voor; zoeken slaat niets op.
   - Geen treffer, geen kandidaat met ISIN-koppeling, twee kandidaten met beide controles en
     een status LAPSED geven de melding of waarschuwing uit paragraaf 1, zonder voorselectie
     waar dat staat.
   - Bevestigen slaat de `esef`-identifier op; een al gekoppelde LEI wordt geweigerd met
     `409`; een onbereikbare dienst geeft `503`.
   - De dossierpagina toont de actie, de kandidaten met hun markeringen en de bevestiging;
     een bestaande `esef`-identifier blijft staan. Controle: statische controles en de
     korte browsercontrole uit `testing.md`.
3. **Normalisatie** (synthetische xBRL-JSON, geen echte filing in Git): elk concept uit de
   tabel geeft één waarneming met begrip, inclusieve periode, sleutel, valuta en bronpad;
   een feit met een dimensie en een niet-gemapt concept geven geen waarneming; de
   periode `2024-12-30T00:00:00/2025-12-29T00:00:00` wordt 30 december 2024 tot en met
   28 december 2025; `rentelasten_totaal` ontbreekt als een onderdeel ontbreekt;
   `liquide_middelen` valt terug op `CashAndCashEquivalents` alleen als het andere concept
   ontbreekt; twee verschillende waarden voor hetzelfde concept en dezelfde periode geven
   een ongeldige levering met de reden.
4. **Import** (integratie, nepregister): een import met twee filings bewaart twee ruwe
   leveringen en hun waarnemingen; een herhaling met gelijke inhoud maakt niets nieuws;
   een filing met een andere LEI of met `error_count` > 0 geeft een mislukte import en
   laat de vorige waarnemingen staan; lezen met geblokkeerd netwerk geeft dezelfde
   waarnemingen en nul requests.
   - **Contract** (tweede nepimplementatie van de rapportagebron, met de vorm van de SEC):
     één levering met feiten uit twee rapportages en een eigen taxonomietabel geeft
     waarnemingen met per waarde de juiste vindplaats, via dezelfde opslag en hetzelfde
     leespad, zonder wijziging aan opslag of koppeling.
5. **Echte filing** (eigenaartest hieronder): de normalisatie van de opgeslagen Ahold-filing
   over 2025 geeft de waarden van de ESEF-proef.

## Beoordeelbare acceptatie

- De mapping in de code komt overeen met de tabel en besluit 9; elke niet-gemapte post en
  de capex-toelichting staan bij de mapping.
- De ESEF-adapter volgt het patroon van de EODHD-adapter: alleen het importpad roept het
  register aan; normalisatie en controle blijven rekenkern zonder infrastructuur; de
  adapter doet geen commit.
- Tests toetsen onderscheidend gedrag (mapping, periode, filter, foutgevallen), geen
  implementatiedetails.

## Beschermde invarianten

- Onbekend blijft onbekend: geen nul, standaardvaluta of afgeleide waarde voor een
  ontbrekend concept.
- EODHD-import, -normalisatie en -waarnemingen wijzigen niet in gedrag.
- Schema `evidence` blijft alleen toevoegen; de migratie is uitsluitend vooruit.
- Geen echte filing in Git; fixtures zijn synthetisch.
- Geen bevestiging, keuze of snapshot: ESEF-waarnemingen tellen nog niet als bevestigd (F2.9).
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd.

## Acceptatietest eigenaar

Stap 1 en 2 zijn uitvoerbaar door een agent, zonder aimm-dev en zonder netwerk naar het
register. Stap 3 is de echte inrichting van Ahold op aimm-dev en is aan Erwin.

1. Normaliseer de opgeslagen echte filing met de gemergde code, in de PromptManager-runner
   (`pma_yii` ziet `/opt/dev/aim` als `/projects/aim`):

   ```bash
   docker exec -w /projects/aim/aimm/backend pma_yii sh -c 'uv run --locked python -c "import sys; from aimm.evidence.normalization import normalize; f = normalize(\"esef\", open(sys.argv[1]).read(), \"EUR\").financials; [print(o.provider_key, o.concept, o.value / 1000000) for o in sorted(f, key=lambda o: (o.provider_key, o.concept))]" /projects/aim/aimm/artifacts/esef-proef/download/aholddelhaize-2025-12-28-en.json'
   ```

   Verwacht voor `2025-12-28`: 20 begrippen, onder meer `netto_omzet` 92352,
   `resultaat_voor_belasting` 2895, `leasebetalingen` 1944, `liquide_middelen` 3547 en
   `inkoop_eigen_aandelen` 1008.
2. Lees in dezelfde uitvoer `2024-12-29`. Verwacht: `netto_omzet` 89356,
   `handelsvorderingen` 2721, `kortlopende_beleggingen` 323 en `liquide_middelen` 6157
   (de waarden uit het jaarverslag, waar EODHD afwijkt).

3. Erwin opent op aimm-dev de dossierpagina van Ahold, kiest "Rapportage-identiteit zoeken" met
   "Ahold Delhaize" en bevestigt de voorgeselecteerde kandidaat. Verwacht: 8 kandidaten;
   alleen Koninklijke Ahold Delhaize N.V. (`724500C9GNBV20UYRX36`) heeft beide
   markeringen en is voorgeselecteerd; na bevestigen toont het dossier de `esef`-identifier.

Akkoord als het commando van stap 1 exit 0 geeft, alle genoemde waarden gelijk zijn en
stap 3 de verwachte kandidaat en identifier toont.

## Buiten deze opdracht

- Bevestiging met twee bronnen, keuze en snapshots — F2.9.
- Koppeling van ESEF-waarnemingen aan de volledigheidscontrole — met F2.9, dat de bron en
  bevestiging per waarneming bepaalt.
- De boekjaarkalender uit ESEF opslaan als kalender — F2.9; de waarnemingen bewaren wel
  begin en einde.
- De SEC-implementatie van de rapportagebron (US GAAP-tabel, CIK, kwartaalafleiding) — bij het eerste Amerikaanse dossier (Micron).
- Dimensionale feiten (segmenten) en tekstblokken uit toelichtingen.
- Kwartaalcijfers: die vallen niet onder ESEF.
