# ESEF: afschrijvingen, minderheidsbelangen en netto inkoop

**Doel:** drie vereiste begrippen komen uit de ESEF-filing zelf, zodat de tool ze vindt en de
gebruiker niets hoeft uit te zoeken. De regels gelden voor elke onderneming met een ESEF-filing;
ontbreekt de bron, dan levert de filing geen waarde.
**Aanleiding:** bij Ahold op `aimm-dev` (16 november 2026) ontbreken of tellen alleen via EODHD:
afschrijvingen (jaar alleen EODHD, 8 kwartalen `één bron`), inkoop eigen aandelen (idem, 8) en
minderheidsbelangen (5 boekjaareinden). De volledige filing 2025 (filings.xbrl.org, rapport
23719) bevat de gegevens:
- een volledige balans zonder minderheidsbelangen: `EquityAndLiabilities` 49.089 =
  `EquityAttributableToOwnersOfParent` 14.195 + `NoncurrentLiabilities` 18.100 +
  `CurrentLiabilities` 16.794 (2024: 51.842 = 15.454 + 18.992 + 17.396);
- een volledig getagde financieringskasstroom met inkoop 1.008 (gelijk aan EODHD) en geen
  uitgifte van aandelen.
**Sluit:** geen acceptatie-ID.
**Status:** opgesteld op 16 november 2026 en dezelfde dag door Erwin goedgekeurd, met de
aanbevelingen bij de keuzes; daarmee ook toestemming voor de ene betaalde EODHD-request van de
acceptatietest. Na de specreview (R01–R06) dezelfde dag aangepast: de schuld is uit deze opdracht
gehaald (te smalle definitie), de afschrijvingen komen uit het gepubliceerde totaal, en de keuzes
volgen de bronregel `esef-leidend-2`. Na R1–R5 in run 163 is de afleiding uit het tekstblok geschrapt (te broos;
besluit Erwin 16 november).
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes (goedgekeurd)

1. **Netto inkoop = bruto inkoop min getagde uitgifte; een niet-getagde uitgifte is nul.** ESEF
   verplicht het taggen van elk getal in de primaire overzichten, dus een uitgifteregel in de
   kasstroom is getagd als ze bestaat. Onder `esef-leidend-2` leidt de ESEF-waarde; een
   afwijkende EODHD-waarde wordt alleen gemeld. Restrisico: een uitgifte die de onderneming onder
   "overige" boekt (Ahold: 8 mln overige financieringsstromen). Alternatief: ongemapt laten; dan
   blijven 8 kwartalen en het jaaranker afhankelijk van EODHD. Aanbeveling: mappen, met dit
   restrisico.
2. **Afschrijvingen komen alleen uit getagde standaardconcepten.** Veel ondernemingen taggen
   `DepreciationAndAmortisationExpense` rechtstreeks. Een tabel in een tekstblok lezen bleek in
   run 163 te broos (vijf reviewrondes, steeds een andere tabelvorm); toelichtingen horen bij de
   algemene documentroute met tabelherkenning. Ahold tagt alleen een concept inclusief bijzondere
   waardeverminderingen en blijft dus via EODHD tellen.
3. **De acceptatietest gebruikt één betaalde EODHD-request** (`verify-f2.9-live.sh`), zoals bij de
   vorige ESEF-specs. Aanbeveling: de ene request.

## Resultaat

- `afschrijvingen_amortisatie` per boekjaar, in deze volgorde:
  - de getagde `ifrs-full:DepreciationAndAmortisationExpense`;
  - anders de som van `ifrs-full:DepreciationExpense` en `ifrs-full:AmortisationExpense`, als
    beide getagd zijn;
  Anders geen waarde. Er is geen afleiding uit tekstblokken.
- `minderheidsbelangen` per boekjaareinde = de getagde `ifrs-full:NoncontrollingInterests`; is
  die niet getagd, dan `EquityAndLiabilities` − `NoncurrentLiabilities` − `CurrentLiabilities`
  − `EquityAttributableToOwnersOfParent`, als alle vier getagd zijn. Anders geen waarde.
- `inkoop_eigen_aandelen` per boekjaar = `PaymentsToAcquireOrRedeemEntitysShares` min de getagde
  uitgifte van aandelen (`ProceedsFromIssuingShares`, `ProceedsFromSaleOrIssueOfTreasuryShares`),
  nul als die niet getagd is (keuze 1). Zonder getagde inkoop geen waarde.
- De toelichting boven de mapping noemt deze begrippen niet meer als ongemapt;
  `REPORT_NORMALIZATION_VERSION` wordt verhoogd.
- `scripts/verify-f2.9-live.sh` toont voor Ahold de regels van Meetbare acceptatie 5.

## Meetbare acceptatie

1. Een filing met alleen `DepreciationExpense` en `AmortisationExpense` levert hun som; de filing
   van Ahold (alleen het concept inclusief bijzondere waardeverminderingen) levert geen
   `afschrijvingen_amortisatie`.
2. Een filing met een getagde `DepreciationAndAmortisationExpense` levert die waarde, ook als
   daarnaast `DepreciationExpense` en `AmortisationExpense` getagd zijn.
3. De filing van Ahold levert `minderheidsbelangen` 0 op 2025-12-28 en op 2024-12-29.
4. De filing van Ahold levert `inkoop_eigen_aandelen` 1008000000 voor 2025; met een getagde
   uitgifte van 8000000 levert ze 1000000000.
5. Live bij Ahold: `inkoop_eigen_aandelen` 2025-Q1 tot en met 2025-Q4 zijn `leidend` en
   bruikbaar (via de jaarsom), en `minderheidsbelangen` 2025 is bruikbaar.

## Beoordeelbare acceptatie

- Bij elke afgeleide waarde noemt de bronvermelding de tags waaruit ze volgt.

## Beschermde invarianten

- Een ESEF-waarde voor deze drie begrippen bestaat alleen als haar eigen voorwaarde uit Resultaat
  geldt; uitgangen: de afgeleide waarde, of geen waarde.
- Een snapshot verandert nooit.
- Geen migratie en geen nieuwe dependency.

## Acceptatietest eigenaar

1. Draai `sh scripts/verify-f2.9-live.sh` op de branchcode; `EODHD_API_KEY` komt uit de bestaande
   omgeving. Verwacht: exit 0 en de regels van Meetbare acceptatie 5.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- Afschrijvingen uit toelichtingen of documenten (documentroute met tabelherkenning).
- Bruto schuld zonder leases: leningen, bankoverdrafts en overige kortlopende financiering
  (canonieke validatie §3); een eigen opdracht.
- Kwartaalberichten als publieke bron (kwartalen van operationele kasstroom, resultaat vóór
  belasting, leasebetalingen en capex 2025).
- Underlying bedrijfsresultaat, eenmalige posten en segmentcijfers.
