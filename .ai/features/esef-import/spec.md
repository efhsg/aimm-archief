# Gedeponeerde rapportages — importeren via de rapportagebron, ESEF als eerste implementatie

**Status:** ontwerpkeuzes door Erwin akkoord bevonden (8 november 2026: register
`filings.xbrl.org`, numerieke feiten als ruwe levering, vergelijkende cijfers als eigen
waarnemingen, ESEF onbevestigd tot F2.9, één generieke rapportagebron met implementaties per
regio); het zoeken van de identiteit is afgesplitst naar de spec
[rapportage-identiteit](../.archive/rapportage-identiteit/spec.md), die eerst komt. Specreview 1
verwerkt (ESEF-01 t/m ESEF-08, besluit Erwin bij ESEF-05: generiek normaliseren); nog niet
vrijgegeven voor de lus.
**Plan:** [plan van aanpak §5, F2.6/F2.7](../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import).
**Aanleiding:** [besluit 9](../../../project/aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur)
(ESEF primaire bron voor jaarcijfers) en de ESEF-proef van 8 november
(`artifacts/esef-proef/verslag.md`, buiten Git): EODHD week voor 2024 vier keer af van het
jaarverslag, ESEF geen keer. F2.9 bevestigt een waarde met twee onafhankelijke bronnen en
heeft deze tweede bron nodig.
**Voorwaarde:** de [rapportage-identiteit](../.archive/rapportage-identiteit/spec.md) is gebouwd: de
poort rapportagebron met "identiteit zoeken" en "rapportages vinden" bestaat, en een notering
kan een `esef`-identifier met de LEI hebben.
**Bronnen:** [canonical-validatie](../../../project/aimm_canonical_validatie.md) §4 (besluiten
8 en 9); [MVP → Lokale bedrijfsdata](../../../project/aimm_mvp.md#lokale-bedrijfsdata-als-analysebron);
[techstack → Leveranciersimport](../../../project/aimm_techstack.md#leveranciersimport-en-lokale-opslag);
[F2.7-normalisatie](../.archive/f2-7-normalisatie/spec.md) (opslag en koppeling van financiële
waarnemingen); [codestandaard](../../../.claude/rules/coding-standards.md);
[testing](../../../.claude/rules/testing.md).
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager);
de voortgang staat alleen in de todo.

## Resultaat

De rapportagebron krijgt de operatie **rapportage ophalen**, en Evidence kan de gedeponeerde
rapportages van een notering expliciet importeren. Van elke rapportage blijven de numerieke
feiten als ruwe levering bewaard; de getagde jaarcijfers worden financiële waarnemingen met
dezelfde vorm als die van EODHD, met de echte begin- en einddatum van de periode en een
vindplaats per waarde. ESEF is de eerste implementatie; SEC-XBRL volgt later als tweede,
zonder het contract te wijzigen.

### 1. Het contract, aangevuld

| Operatie | Invoer | Uitvoer |
|---|---|---|
| Rapportage ophalen | rapportageverwijzing | ruwe levering |

- **Rapportgrens.** Elke waarneming hoort bij één rapportage (bron-ID: filing-ID of
  SEC-accessienummer) en draagt haar vindplaats. Eén levering kan feiten van meer
  rapportages bevatten (de vorm van de SEC). Hetzelfde begrip over dezelfde periode uit twee
  rapportages geeft twee afzonderlijk herleidbare waarnemingen, ook binnen één levering;
  opslaan en teruglezen behouden dat onderscheid.
- Normaliseren gebeurt in de rekenkern met een **mappingtabel per taxonomie** naar dezelfde
  catalogusbegrippen. Deze opdracht levert de tabel voor IFRS-ESEF.
- Afleidingen die alleen in één regio voorkomen, zoals losse kwartalen uit cumulatieve
  perioden bij de SEC, horen in de adapter of mapping van die regio.
- Opslag, koppeling, bevestiging en de volledigheidscontrole kennen alleen de uitvoer van
  het contract, niet de regio.

### 2. Importeren

- **Commando:** `aimm import esef <effect-id> [--force] [--filing <filing-ID>]`, naast het
  bestaande `aimm import eodhd`. De import kiest de notering met precies één geldige
  `esef`-identifier, zoals bij EODHD. `--filing` beperkt de import tot één filing uit de
  selectie (voor een gerichte herhaling of aansluitproef).
- **Selectie:** elke import vraagt eerst "rapportages vinden" (één request), ook als de
  bekende filings nog actueel zijn; zo wordt een nieuwe filing ontdekt. Geselecteerd zijn de
  filings met een boekjaareinde binnen de laatste vijf afgesloten boekjaren vóór de
  importdatum; per boekjaar de filing met het laatste registratiemoment in het register.
  Daarna per geselecteerde filing die niet actueel is (of met `--force`) "rapportage
  ophalen": één request naar het xBRL-JSON-bestand van `filings.xbrl.org`, geen sleutel.
  Een onbereikbaar register of een mislukte download is een fout, geen lege geslaagde import.
- **Ruwe levering per filing:** payload, hash en ophaaltijd. De payload is de xBRL-JSON zonder
  tekstblokken: `documentInfo` en alle feiten met een eenheid, ook de dimensionale. Bij
  Ahold 2025 zijn dat 453 van de 586 feiten, circa 110 kB in plaats van 16 MB. Zo kan elke
  numerieke mapping, ook voor segmenten, opnieuw zonder download. De importmetadata bevat de
  hash van de volledige download, het filing-ID en de `package_url` van het originele
  rapportpakket, zodat een waarde tegen het officiële pakket is na te kijken; het pakket zelf
  wordt niet gedownload. Wisselen naar ESAP van ESMA, zodra dat werkt, vraagt alleen een
  andere adapter.
- **Actualiteit per filing.** Elke filing is een eigen dataset-eenheid: de import registreert
  per filing-ID een importregel, en de actuele levering van een filing is de laatste
  geslaagde import van dat filing-ID. Een gelijke inhoud maakt geen nieuwe levering of
  waarnemingen.
- **Actuele selectie en historie.** Het leespad toont per boekjaar de nieuwste geslaagd
  geïmporteerde filing binnen het bereik van de laatste import. Een oudere filing voor
  hetzelfde boekjaar (een vervangen versie) en een filing die buiten het bereik valt, blijven
  bewaard als historie, maar staan niet in het actuele leespad. Mislukt de nieuwere filing,
  dan blijft de vorige filing voor dat boekjaar actueel.
- **Per filing atomair.** Elke filing publiceert in een eigen transactie: levering,
  waarnemingen en importregel slagen samen of niet. Een fout bij de ene filing laat de
  andere filings en de vorige levering van die filing staan. De CLI meldt per filing de
  uitkomst en eindigt met een niet-nul exitstatus zodra een filing faalt.
- **Weigeren:** een filing met een andere LEI dan de identifier, of met fouten volgens het
  register (`error_count` groter dan 0), is een mislukte import met reden.
- **Actualiteitsregel:** 30 dagen per filing, zoals `fundamentals`; `--force` haalt opnieuw op.
- **Registratie:** de import legt de leverancier `esef` en de dataset `esef` vast. De
  migratie breidt de controles op leverancier en dataset in schema `evidence` uit; bestaande
  rijen veranderen niet.
- Leesacties roepen het register nooit aan (MVP). Buiten het importpad doet alleen het
  zoeken van de rapportage-identiteit dat, volgens de uitzondering in de codestandaard
  (Leespad voor bedrijfsdata) die de [rapportage-identiteit](../.archive/rapportage-identiteit/spec.md)
  vastlegt.

### 3. Normalisatie

De bestaande ingang krijgt de dataset `esef`: `normalize("esef", payload, valuta)` levert
`NormalizedFacts.financials`, net als `fundamentals`. `FinancialObservation` krijgt de
begindatum van de periode erbij (leeg bij EODHD en bij een stand). Alleen
niet-dimensionale numerieke feiten (geen as of lid buiten concept, entiteit, periode en
eenheid) tellen. Tabel voor de taxonomie IFRS-ESEF:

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
| `liquide_middelen` | `ifrs-full:CashAndCashEquivalentsIfDifferentFromStatementOfFinancialPosition` | stand |
| `kortlopende_beleggingen` | `ifrs-full:OtherCurrentFinancialAssets` | stand |
| `voorraden` | `ifrs-full:Inventories` | stand |
| `handelsvorderingen` | `ifrs-full:TradeAndOtherCurrentReceivables` | stand |
| `schulden_aan_leveranciers` | `ifrs-full:TradeAndOtherCurrentPayables` | stand |
| `eigen_vermogen` | `ifrs-full:EquityAttributableToOwnersOfParent` | stand |

Regels:

- **Toepassing** (besluit Erwin, ESEF-05). De tabel geldt voor elke onderneming met een
  ESEF-identifier. Gebruikt een onderneming een concept ruimer of anders, dan is dat een
  mappingbesluit per begrip (besluit 9); tot dat besluit vangt F2.9 het op, omdat ESEF pas
  telt als een tweede bron hetzelfde zegt. Bij Ahold dekt de capex-tag ook immateriële
  activa; dat staat als toelichting bij de mapping in de code.
- **Namespaces.** Een concept wordt herkend op zijn namespace (via
  `documentInfo.namespaces`), niet op het voorvoegsel. Een gelijknamig concept uit een andere
  namespace (bijvoorbeeld een uitbreiding van de onderneming) krijgt geen IFRS-mapping.
- **Jaarperioden.** Een stroom wordt alleen genormaliseerd voor een duur van 52 of 53 weken
  of een kalenderjaar (364 tot en met 371 dagen inclusief); andere duren, zoals een halfjaar,
  blijven alleen in de ruwe levering. Twee jaarduren voor hetzelfde concept met dezelfde
  einddatum en een ander begin maken de levering ongeldig. Een stand heeft geen begindatum.
  Een periode met een einde vóór het begin is een ongeldige levering met de vindplaats.
- `liquide_middelen` neemt alleen de kas zonder geblokkeerde kas. Ontbreekt dat concept
  omdat de onderneming geen verschil rapporteert, dan geldt `ifrs-full:CashAndCashEquivalents`.
- Een som (`rentelasten_totaal`) telt alleen als alle onderdelen er zijn; anders geen
  waarneming.
- Teken: de concepten in deze tabel rapporteren uitgaven en lasten positief, net als de
  catalogus; er is geen omrekening. Een onverwacht negatieve waarde bij een `niet-negatief`
  begrip blijft staan; de controle keurt haar af (R2).
- Periode: een xBRL-JSON-duur `begin/einde` heeft een exclusief einde. De waarneming krijgt
  begin en einde inclusief (Ahold 2025: 30 december 2024 tot en met 28 december 2025) en
  als leverancierssleutel de einddatum. Een stand op `einde` (exclusief) krijgt de
  voorafgaande dag.
- Eenheid en valuta komen uit het feit (`iso4217:EUR`), nooit uit de meegegeven valuta. Een
  geldbedrag zonder geldige ISO 4217-eenheid maakt de levering ongeldig.
- Een nil-feit (`null`) geeft geen waarneming. Een niet-numerieke waarde bij een numeriek
  concept maakt de levering ongeldig, met de vindplaats.
- Elke filing levert waarnemingen voor alle perioden die erin staan, ook de vergelijkende
  cijfers van het vorige jaar (besluit Erwin, 8 november). Dezelfde periode uit twee filings
  geeft twee waarnemingen, zodat een geherpresenteerd cijfer zichtbaar wordt in plaats van
  stil overschreven; kiezen hoort bij F2.9.
- Bronpad per waarde: filing-ID, concept en periode, zodat een waarde in de iXBRL-viewer
  terug te vinden is.
- Bewust niet gemapt, met reden uit de proef: `afschrijvingen_amortisatie` (alleen
  inclusief impairments getagd), `mutatie_werkkapitaal` (alleen onderdelen),
  `leaseverplichtingen` (zit in overige financiële verplichtingen), `aandelen_uitstaand`
  (niet getagd) en `inkoop_eigen_aandelen`: de catalogus vraagt netto inkoop (inkoop min
  uitgifte), en `ifrs-full:PaymentsToAcquireOrRedeemEntitysShares` is alleen de bruto
  betaling. Ahold tagt geen uitgiftepost; een ontbrekende uitgifte is geen bewezen nul.
- **Duplicaten binnen een rapportage.** Gelijke feiten met hetzelfde concept, dezelfde
  periode en dezelfde waarde geven één waarneming (de filing van Ahold herhaalt de omzet
  drie keer). Verschillende waarden voor hetzelfde concept en dezelfde periode binnen één
  rapportage maken de levering ongeldig, met concept en periode in de reden. Tussen
  rapportages is een verschil een herpresentatie, geen fout (paragraaf 1).

### 4. Opslag en lezen

- ESEF-waarnemingen gebruiken de opslag van de F2.7-normalisatie, met de begindatum van de
  periode erbij; de levering zegt dat de bron ESEF is. Bestaande EODHD-waarnemingen blijven
  ongewijzigd.
- Het leespad levert per notering de waarnemingen van de actuele selectie (paragraaf 2), per
  rapportage onderscheiden, zonder netwerk. HTTP-antwoorden, OpenAPI en frontend blijven ongewijzigd.

### 5. Documentatie

- De [techstack](../../../project/aimm_techstack.md#leveranciersimport-en-lokale-opslag) noemt
  ESEF als tweede bron, met register, actualiteit per filing en actualiteitsregel. Ze legt
  vast dat de ruwe ESEF-levering de numerieke feiten zonder tekstblokken is (circa 110 kB
  per filing), met de hash van de volledige download en de `package_url` van het origineel;
  toelichtingen komen uit de documentpassages (F2.8).
- De README beschrijft het importcommando.

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0 (`LAAG 1 GESLAAGD`);
   `docker compose run --build --rm test` eindigt met exit 0; de controles uit
   `sh scripts/verify-select.sh` eindigen met exit 0.
2. **Normalisatie** (synthetische xBRL-JSON, geen echte filing in Git): elk concept uit de
   tabel geeft één waarneming met begrip, inclusieve periode, sleutel, valuta en bronpad;
   een feit met een dimensie en een niet-gemapt concept geven geen waarneming; de periode
   `2024-12-30T00:00:00/2025-12-29T00:00:00` wordt 30 december 2024 tot en met
   28 december 2025; `rentelasten_totaal` ontbreekt als een onderdeel ontbreekt;
   `liquide_middelen` valt terug op `CashAndCashEquivalents` alleen als het andere concept
   ontbreekt; twee verschillende waarden voor hetzelfde concept en dezelfde periode geven
   een ongeldige levering met de reden. Daarnaast:
   - dezelfde omzet drie keer geeft één waarneming; een nil-feit geeft geen waarneming;
     tekst als geldwaarde en een geldbedrag zonder ISO 4217-eenheid geven een ongeldige
     levering met de vindplaats; de meegegeven valuta wordt nooit gebruikt;
   - een ander voorvoegsel voor de IFRS-namespace geeft dezelfde waarneming; een gelijknamig
     concept uit een andere namespace geeft er geen;
   - van één omzetconcept met een jaarduur en een halfjaarduur met dezelfde einddatum
     normaliseert alleen de jaarduur; een boekjaar van 53 weken telt als jaar; twee
     jaarduren met dezelfde einddatum en een ander begin, en een omgekeerde periode, geven
     een ongeldige levering;
   - `inkoop_eigen_aandelen` krijgt geen waarneming, ook niet als
     `PaymentsToAcquireOrRedeemEntitysShares` aanwezig is.
3. **Import** (integratie, nepregister):
   - Een import met twee filings bewaart twee ruwe leveringen; het leespad levert de
     waarnemingen van **beide** filings.
   - Een herhaling met gelijke inhoud maakt niets nieuws; `--force` haalt de geselecteerde
     filings opnieuw op; een nieuwe filing in het register wordt ontdekt, ook als de bekende
     filings nog actueel zijn.
   - **Vervanging:** importeer filing A voor boekjaar 2024, daarna een nieuwere B voor 2024:
     het leespad toont B, A blijft als historie bewaard. Mislukt B, dan blijft A actueel.
     Schuift het bereik op, dan verdwijnt het oudste boekjaar uit het leespad, niet uit de
     opslag.
   - Een filing met een andere LEI of met `error_count` > 0 geeft een mislukte import van die
     filing; de actuele levering van die filing en van de andere filing blijft staan.
   - **Gedeeltelijk succes:** bij twee filings faalt de opslag van de tweede na het toevoegen
     van haar waarnemingen en vóór de importregistratie. Daarna bestaan van die filing geen
     nieuwe waarnemingen, haar vorige levering blijft actueel, de eerste filing is wel
     bijgewerkt, en de CLI meldt beide uitkomsten met een niet-nul exitstatus. Een herhaling
     na herstel maakt geen dubbelen.
   - Een onbereikbaar register en een mislukte download geven een fout, geen geslaagde lege
     import.
   - Lezen met geblokkeerd netwerk geeft dezelfde waarnemingen en nul requests.
   - De EODHD-import en het leespad van EODHD geven na de migratie hetzelfde als ervoor.
4. **Contract** (tweede nepimplementatie van de rapportagebron, met de vorm van de SEC): één
   levering met feiten uit rapportage A (omzet 100) en rapportage B (omzet 110) over dezelfde
   periode, met een eigen taxonomietabel, geeft na opslaan en teruglezen twee afzonderlijk
   herleidbare waarnemingen, via dezelfde opslag en hetzelfde leespad. Twee strijdige feiten
   binnen A blijven ongeldig; gelijke herhalingen binnen A geven één waarneming.
5. **Echte filing:** zie de eigenaartest.

## Beoordeelbare acceptatie

- De mapping in de code komt overeen met de tabel en besluit 9; elke niet-gemapte post en de
  capex-toelichting staan bij de mapping.
- De ESEF-adapter volgt het patroon van de EODHD-adapter: het ophalen gebeurt alleen in het
  importpad, binnen de netwerkgrens van de codestandaard; normalisatie en controle blijven rekenkern zonder infrastructuur; de adapter
  doet geen commit.
- Tests toetsen onderscheidend gedrag (mapping, periode, filter, actualiteit per filing,
  foutgevallen), geen implementatiedetails.

## Beschermde invarianten

- Onbekend blijft onbekend: geen nul, standaardvaluta of afgeleide waarde voor een
  ontbrekend concept.
- EODHD-import, -normalisatie en -waarnemingen wijzigen niet in gedrag.
- Schema `evidence` blijft alleen toevoegen; de migratie is uitsluitend vooruit.
- Geen echte filing in Git; fixtures zijn synthetisch.
- Geen bevestiging, keuze of snapshot: ESEF-waarnemingen tellen nog niet als bevestigd (F2.9).
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd, op de
  [uitzondering](#uitzondering-op-de-beschermde-paden) voor de aansluitproef na.

## Acceptatietest eigenaar

Uitvoerbaar door een agent, zonder aimm-dev, vóór de merge, met de code van de
deliverybranch. Eén stap; die vraagt toegang tot het openbare register `filings.xbrl.org`
(geen sleutel). De fictieve acceptatieseed is hiervoor niet nodig. Er komt geen echte filing
in Git en geen bestand buiten de werkboom wordt gebruikt.

1. Draai in de werkboom van de deliverybranch de aansluitproef met het echte register:

   ```bash
   sh scripts/verify-esef-live.sh
   ```

   Het script maakt een wegwerpproject met de branchcode en een effect met de
   `esef`-identifier `724500C9GNBV20UYRX36`. Het draait `aimm import esef <effect-id>
   --filing 23719` (de filing van Ahold over 2025) tegen het echte register. Daarna leest het
   de opgeslagen waarnemingen terug met geblokkeerd netwerk: elke netwerkaanroep vanuit
   Python faalt en wordt geteld.

   Verwacht: exit 0 en `VERIFICATIE GESLAAGD`. In het log staan de bronversie, het
   filing-ID, de hash van de volledige download, normalisatieversie 1 en `REQUESTS 0`. Voor
   `2025-12-28` staan er 19 begrippen, onder meer `netto_omzet` 92352,
   `resultaat_voor_belasting` 2895, `leasebetalingen` 1944 en `liquide_middelen` 3547; er is
   geen `inkoop_eigen_aandelen`. Voor `2024-12-29` (vergelijkende cijfers in dezelfde filing):
   `netto_omzet` 89356, `handelsvorderingen` 2721, `kortlopende_beleggingen` 323 en
   `liquide_middelen` 6157 (de waarden uit het jaarverslag, waar EODHD afwijkt). Bedragen in
   miljoenen.

Akkoord als de stap exit 0 geeft en alle genoemde waarden gelijk zijn. Is het register
onbereikbaar, dan is de proef niet uitgevoerd en blijft de acceptatie open.

Eigenaarsbesluit (9 november 2026): deze stap vervangt de eerdere stappen 1 en 2, die een
echte download buiten Git normaliseerden met de gemergde code.

## Uitzondering op de beschermde paden

De eigenaartest vraagt een nieuw verify-script; `scripts/verify-*` is beschermd in `.ai/loop.json`.
Erwin staat voor deze opdracht (8 november 2026) precies twee wijzigingen toe:
`scripts/verify-esef-live.sh` (nieuw, gebouwd op `verify-lib.sh`) en één uitzonderingsregel in
`scripts/verify-select.sh`, zodat het script net als `verify-f2.6-live.sh` alleen op verzoek
draait. [testing.md](../../../.claude/rules/testing.md) krijgt dezelfde uitzondering. Alle andere
beschermde paden blijven ongewijzigd.

## Buiten deze opdracht

- Het zoeken en bevestigen van de identiteit — de spec
  [rapportage-identiteit](../.archive/rapportage-identiteit/spec.md).
- Bevestiging met twee bronnen, keuze en snapshots — F2.9.
- Koppeling van ESEF-waarnemingen aan de volledigheidscontrole — met F2.9, dat de bron en
  bevestiging per waarneming bepaalt.
- De boekjaarkalender uit ESEF opslaan als kalender — F2.9; de waarnemingen bewaren wel
  begin en einde.
- De SEC-implementatie (US GAAP-tabel, kwartaalafleiding) — bij het eerste Amerikaanse
  dossier (Micron).
- Dimensionale feiten (segmenten) en tekstblokken uit toelichtingen.
- Kwartaalcijfers: die vallen niet onder ESEF.
