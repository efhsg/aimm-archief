# ESEF: afschrijvingen, schuld, minderheidsbelangen en netto inkoop

**Doel:** vier vereiste begrippen komen uit de ESEF-filing zelf, met een controle in de filing
of tegen EODHD, zodat de tool ze vindt en de gebruiker niets hoeft uit te zoeken.
**Aanleiding:** bij Ahold op `aimm-dev` (16 november 2026) ontbreken of tellen alleen via EODHD:
afschrijvingen (jaar alleen EODHD, 8 kwartalen `één bron`), inkoop eigen aandelen (idem, 8),
bruto schuld zonder leases (5 boekjaareinden) en minderheidsbelangen (5). De volledige filing
2025 (filings.xbrl.org, rapport 23719) bevat de gegevens:
- toelichtingen als tekstblok met tabellen: afschrijvingen 2025 = 1.656 (materiële vaste
  activa) + 513 (immateriële activa) + 1.378 (gebruiksrechten) + 39 (vastgoedbeleggingen) =
  3.586 mln, gelijk aan EODHD; 2024 = 1.618 + 509 + 1.311 + 40 = 3.478, gelijk aan EODHD;
- de leningentabel ("Total loans": 926 kortlopend, 4.577 langlopend, 5.503 totaal), waarvan het
  langlopende deel gelijk is aan de getagde `LongtermBorrowings` 4.577;
- een volledige balans zonder minderheidsbelangen: `EquityAndLiabilities` 49.089 =
  `EquityAttributableToOwnersOfParent` 14.195 + `NoncurrentLiabilities` 18.100 +
  `CurrentLiabilities` 16.794;
- een volledig getagde financieringskasstroom met inkoop 1.008 (gelijk aan EODHD) en geen
  uitgifte van aandelen.
**Sluit:** geen acceptatie-ID.
**Status:** opgesteld op 16 november 2026 en dezelfde dag door Erwin goedgekeurd, met de
aanbevelingen bij de keuzes; daarmee ook toestemming voor de ene betaalde EODHD-request van de
acceptatietest.
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes (goedgekeurd)

1. **Netto inkoop = bruto inkoop min getagde uitgifte; een niet-getagde uitgifte is nul.** ESEF
   verplicht het taggen van elk getal in de primaire overzichten, dus een uitgifteregel in de
   kasstroom is getagd als ze bestaat. De bestaande bevestiging vergelijkt de uitkomst met EODHD.
   Restrisico: een uitgifte die de onderneming onder "overige" boekt (Ahold: 8 mln overige
   financieringsstromen). Alternatief: ongemapt laten; dan blijven 8 kwartalen en het jaaranker
   afhankelijk van EODHD. Aanbeveling: mappen, met dit restrisico.
2. **Afschrijvingen uit de toelichtingen tellen als ESEF-waarde, zonder eigen rekencontrole.**
   De bestaande bevestiging vergelijkt ze met EODHD: gelijk is `bevestigd`, verschillend is een
   conflict met reden. Alternatief: een eigen controle met de bijzondere waardeverminderingen
   tegen de getagde 3.733; die sluit bij Ahold niet exact (3.731), omdat niet elke
   waardevermindering een eigen tabelregel heeft. Aanbeveling: de bestaande bevestiging.
3. **De acceptatietest gebruikt één betaalde EODHD-request** (`verify-f2.9-live.sh`), zoals bij de
   vorige ESEF-specs. Aanbeveling: de ene request.

## Resultaat

- De ESEF-adapter bewaart naast het EPS-tekstblok ook
  `ifrs-full:DisclosureOfPropertyPlantAndEquipmentExplanatory`,
  `ifrs-full:DisclosureOfIntangibleAssetsAndGoodwillExplanatory`,
  `ifrs-full:DisclosureOfLeasesExplanatory`,
  `ifrs-full:DisclosureOfInvestmentPropertyExplanatory` en
  `ifrs-full:DisclosureOfBorrowingsExplanatory`; de uitzondering in de
  [techstack](../../../project/aimm_techstack.md) noemt ze.
- `afschrijvingen_amortisatie` per boekjaar = de som van de totaalkolom van de rijen
  "Depreciation" (materiële vaste activa, gebruiksrechten, vastgoedbeleggingen) en
  "Amortization" (immateriële activa) voor dat boekjaar. De kolom en het jaar volgen uit de
  tabel, met dezelfde tabelregels (HTML-tabelmodel, colspan, rowspan) als bij het gewogen aantal
  aandelen. Ontbreekt een van de vier rijen of is het jaar niet eenduidig, dan geen waarde.
- `bruto_schuld_zonder_leases` per boekjaareinde = de totaalkolom van de rij "Total loans" in de
  leningentoelichting, alleen als de langlopende kolom van die rij gelijk is aan de getagde
  `ifrs-full:LongtermBorrowings` op dat einde. Anders geen waarde.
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

1. De filing 2025 van Ahold (rapport 23719) levert `afschrijvingen_amortisatie` 3586000000 voor
   2025 en 3478000000 voor 2024.
2. Dezelfde filing levert `bruto_schuld_zonder_leases` 5503000000 op 2025-12-28 en 5805000000 op
   2024-12-29; met een `LongtermBorrowings` die afwijkt van de langlopende kolom levert ze niets.
3. Dezelfde filing levert `minderheidsbelangen` 0 op 2025-12-28 en op 2024-12-29.
4. Dezelfde filing levert `inkoop_eigen_aandelen` 1008000000 voor 2025; met een getagde uitgifte
   van 8000000 levert ze 1000000000.
5. Live bij Ahold: `afschrijvingen_amortisatie` en `inkoop_eigen_aandelen` 2025-Q1 tot en met
   2025-Q4 zijn `leidend` en bruikbaar (via de jaarsom), en `bruto_schuld_zonder_leases` en
   `minderheidsbelangen` 2025 zijn bruikbaar.

## Beoordeelbare acceptatie

- Bij elke afgeleide waarde noemt de bronvermelding het tekstblok of de tags waaruit ze volgt.

## Beschermde invarianten

- Een ESEF-waarde voor deze vier begrippen bestaat alleen als haar eigen voorwaarde uit Resultaat
  geldt; uitgangen: de afgeleide waarde, of geen waarde.
- Een snapshot verandert nooit.
- Geen migratie en geen nieuwe dependency.

## Acceptatietest eigenaar

1. Draai `sh scripts/verify-f2.9-live.sh` op de branchcode; `EODHD_API_KEY` komt uit de bestaande
   omgeving. Verwacht: exit 0 en de regels van Meetbare acceptatie 5.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- Kwartaalberichten als publieke bron (kwartalen van operationele kasstroom, resultaat vóór
  belasting, leasebetalingen en capex 2025).
- Underlying bedrijfsresultaat, eenmalige posten en segmentcijfers.
