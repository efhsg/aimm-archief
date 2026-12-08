# SEC-feiten voor wat EODHD mist

**Doel** — Elk Amerikaans aandeel dat een 10-K indient, komt zonder handwerk door Bevestiging tot de analysestap.
Voor deze versie geldt één uitzondering: een verplichte leasebetaling blijft open als EODHD geen waarde levert,
de 10-K financiële leases toont en zowel de gerapporteerde jaaraflossing als de afleiding uit de vorige 10-K ontbreekt.
De verplichte jaarposten die EODHD niet levert, komen uit de getagde 10-K-feiten van de SEC (publiek, gestructureerd);
een post die de onderneming niet heeft, is een bewezen 0 omdat twee bronnen haar niet kennen, geen aanname. Bij Fiserv
bleven zes verplichte posten van 2025 open; uit tekst is afwezigheid niet eenduidig te toetsen (run 352). Besluit
Erwin, 8 december 2026: "Ieder aandeel moet geautomatiseerd tot de analysestap komen."

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en de
[codestandaard](../../../../.claude/rules/coding-standards.md). Bestaande mechanismen: de opgeslagen EODHD-levering
met `General.CIK`, levering en normalisatie zoals bij de EODHD-import, `TaxonomyMapping`, de bronregel zonder
register in `completeness.py` (een jaarwaarde zonder andere bron telt, esef-leidend-2 en -5), de
`WebSource`-User-Agent met `AIMM_CONTACT`. SEC vult aan en is geen register: boekjaren, rekenvaluta en de bronregel
met ESEF veranderen niet. Alleen wat de rekenkern verplicht leest (`analytics/leesbehoefte.py`). Review 1 (aparte
agent) verwerkt: geen presentatie lezen, geen `fy`-labels, geen volledig register.

## Resultaat

1. **Import.** Na de EODHD-fundamentals haalt AIMM voor een effect met `General.CIK` één keer
   `https://data.sec.gov/api/xbrl/companyfacts/CIK<10 cijfers>.json` op, buiten een transactie, en slaat het op als
   levering met dataset `sec`. De dossierknop doet dit als stap na de EODHD-datasets. Zonder CIK, of zonder 10-K-feiten
   (een 20-F-filer zoals ASML), slaat de stap over met een reden. Migratie: `sec` als dataset en als bronsoort.
2. **Welke feiten.** Per EODHD-boekjaar telt de nieuwste 10-K (`form` 10-K, geen `/A`) met dimensieloze
   `us-gaap`-feiten waarvan `end` binnen 7 dagen van het boekjaareinde ligt (stroom: een jaarduur van 350 tot 380
   dagen). SEC levert een begrip alleen voor een boekjaar waarin EODHD het niet levert; zo ontstaat geen conflict met
   EODHD. De leaseafleiding in Resultaat 3 gebruikt het feit op de balansdatum van het direct voorafgaande boekjaar.
3. **Mapping**, per begrip de tags in volgorde, de eerste met een feit telt: `resultaat_voor_belasting`
   (`IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments`,
   `IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest`),
   `minderheidsbelangen` (`MinorityInterest`), `leasebetalingen` en `leaseaflossingen`
   (`FinanceLeasePrincipalPayments`), `voorraden` (`InventoryNet`), `kortlopende_beleggingen`
   (`ShortTermInvestments`, `MarketableSecuritiesCurrent`). Als de 10-K een `FinanceLease`-feit heeft maar geen bruikbaar
   `FinanceLeasePrincipalPayments`-jaarfeit, gebruikt AIMM voor beide leasebegrippen het dimensieloze `us-gaap`-feit
   `FinanceLeaseLiabilityPaymentsDueNextTwelveMonths` uit de 10-K van het direct voorafgaande boekjaar in dezelfde
   companyfacts-levering, voor zover EODHD het begrip niet levert. Het bedrag telt als afgeleide SEC-jaarwaarde voor het
   doelboekjaar. De vindplaats vermeldt de vorige 10-K, de tag en dat het om de toen geplande betalingen gaat. Ontbreekt
   ook dit bruikbare feit, dan blijft de post open.
4. **Bewezen 0, uit twee bronnen.** `betaalde_rente_buiten_cfo` is 0 voor elk boekjaar met een 10-K: onder US GAAP is
   betaalde rente operationeel, zoals de ESEF-regel "nul". `voorraden`, `kortlopende_beleggingen` en
   `minderheidsbelangen` zijn 0 als die 10-K geen enkel feit heeft met `Inventor`, met `ShortTermInvestments` of
   `Securities` en `Current`, of met `MinorityInterest` of `NoncontrollingInterest` in de tagnaam (balansdatum), en
   EODHD voor dat jaar ook geen waarde heeft. `leasebetalingen` is 0 als die 10-K geen feit met een tagnaam die met
   `FinanceLease` begint heeft. Heeft de 10-K wel zo'n feit, dan geldt voor ontbrekende leasebedragen Resultaat 3. Elke 0
   is een SEC-waarde met de 10-K als vindplaats.
5. **Bronregel.** Een SEC-jaarwaarde zonder andere bron telt (zoals esef-leidend-2 voor EODHD); gelijk aan een
   documentwaarde is ze bevestigd, anders conflict, zoals nu.
6. **Wat Erwin ziet.** Bij Fiserv, na de dossierknop: in **Bevestiging** geen open verplichte regel voor 2025; de zes
   posten staan in de kolom "SEC" ([design](design.md)). **Analyse** kan starten zonder melding over ontbrekende
   bedrijfsdata.

## Meetbare acceptatie

- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- Per regel één normaal en één faalgeval, met een ingekorte companyfacts:
  - feiten: een feit van de nieuwste 10-K telt; een `10-K/A` en een feit met `end` buiten 7 dagen niet;
  - aanvullen: een begrip dat EODHD voor dat jaar levert, krijgt geen SEC-waarde;
  - leaseafleiding: bij financiële leases zonder bruikbare jaaraflossing telt het bruikbare feit uit de vorige 10-K
    voor beide leasebegrippen, met die 10-K als vindplaats; zonder dat feit blijft de post open;
  - bewezen 0: zonder `Inventor`-feit en zonder EODHD-waarde voorraden 0; met `InventoryNet` geen 0; met een
    EODHD-waarde geen SEC-0; rente buiten CFO 0 bij een 10-K, niet zonder.

## Beoordeelbare acceptatie

Eén importstap en één mapping naast de EODHD-normalisatie; geen tweede bronregel. Elke tagfamilie van de 0-regel staat
bij haar begrip, met de reden.

## Beschermde invarianten

- ASML en Ahold, en elk effect zonder CIK of 10-K, houden hun waarden, boekjaren en rekenvaluta. Een begrip dat EODHD
  levert, verandert niet. Bestaande snapshots veranderen niet.

## Buiten deze opdracht

- SEC als volledig register (boekjaarlabels uit 10-K's, kwartalen, aandelen); 20-F- en 40-F-filers; extensietags als
  waarde; Zwitserland en het VK buiten ESEF.

## Acceptatietest eigenaar

`sh scripts/verify-sec-feiten-live.sh --acceptatie`
Het script stopt met een reden zonder `AIMM_CONTACT`. Het maakt Fiserv (US3377381088, FISV.US) en Microsoft
(US5949181045, MSFT.US), importeert per aandeel de EODHD-datasets en de SEC-feiten, zonder modelbeurt, en maakt een
snapshot op 2026-12-01. Vindplaats: companyfacts van de genoemde 10-K, tolerantie 0. Fiserv, boekjaar 2025
(10-K 0000798354-26-000009): `resultaat_voor_belasting` 4.264.000.000 USD, `minderheidsbelangen` 17.000.000,
`leasebetalingen` 345.000.000; `voorraden`, `kortlopende_beleggingen` en `betaalde_rente_buiten_cfo` 0 uit SEC; geen
open verplichte combinatie in het snapshot. Microsoft, boekjaar tot 2026-06-30 (10-K 0001193125-26-323660):
`resultaat_voor_belasting` 165.934.000.000, `leasebetalingen` 3.101.000.000, en geen SEC-0 voor `voorraden`. Erwin
opent in de acceptatieomgeving **Fiserv → Bevestiging** en ziet geen open verplichte regel voor 2025 en de kolom
"SEC".
