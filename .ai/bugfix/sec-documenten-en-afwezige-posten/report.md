# SEC-documenten en afwezige posten

**Status:** open
**Doel:** een Amerikaans aandeel krijgt zijn 10-K en 10-Q's als documenten, een post die het jaarverslag aantoonbaar
niet heeft telt als 0, en rente en leases tellen onder US GAAP niet dubbel. Zonder dat blijven belastingtarief,
werkkapitaal en kasbrug leeg, of krijgt de kasbrug een fout van meer dan een miljard. Dat geldt voor elk aandeel,
zonder regel per bedrijf.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes). Bestaande mechanismen: de poort `ReportFinder`
met `report_periods` en de zoekrun (`evidence.report_searches`), `add_document_from_url` met `WebSource`, de
User-Agent met `AIMM_CONTACT`, de opgeslagen EODHD-fundamentalslevering, cijfers lezen (`FigureReader`,
`figure_prompt.py`, `merge_readings`), de afgeleide waarde (status `afgeleid`, `_confirmed_value`) en
`CATALOG_VERSION`. Geen SEC-XBRL. Review 1 (aparte agent, vorm 293) verwerkt.
**Vastgelegd:** 8 december 2026, uit Fiserv, Inc. op aimm-dev (besluit Erwin: "Rapport voor 1 en 2").

## Symptoom

Bij Fiserv (US3377381088, FISV.US) gaven twee zoekruns samen 24 kandidaten, alle op `investors.fiserv.com`, alle
"HTTP 403" (Akamai "Access Denied"). Zonder document staan zes verplichte combinaties van boekjaar 2025 open:
resultaat vóór belasting, betaalde rente buiten CFO, leasebetalingen, kortlopende beleggingen, minderheidsbelangen en
voorraden. EODHD levert ze niet (`normalization.py`).

## Oorzaak

1. De zoekvraag laat het model kiezen; het koos twee keer de eigen site, die automatische clients weert. De SEC staat
   ophalen met contactadres toe (ASML: vijf documenten van `www.sec.gov`).
2. Een post die een onderneming niet heeft (Fiserv: voorraden, kortlopende beleggingen) kan geen documentwaarde
   krijgen: de lezer kan alleen een getoond getal voorstellen. De regel blijft dus altijd open.
3. De catalogus beschrijft rente en leases buiten CFO naar IFRS. Onder US GAAP zitten betaalde rente (Fiserv 2025:
   1.408 mln) en operationele leasebetalingen in CFO; een lezer die ze als "buiten CFO" neemt, telt ze dubbel.

## Gewenst gedrag

1. **SEC-route, vastgelegd bij de start.** Een nieuwe adapter van `ReportFinder` (`evidence/adapters/sec.py`) leest
   bij het starten van een zoekrun, buiten een transactie en met de User-Agent van `WebSource`,
   `https://data.sec.gov/submissions/CIK<10 cijfers>.json` voor de `General.CIK` uit de opgeslagen EODHD-levering.
   Staat in `filings.recent` een 10-K of 10-Q, dan start de zoekrun met bron `sec` (migratie: `sec` naast `codex` en
   `claude`) en noemt AIMM de kandidaten zelf: per boekjaar en vierde kwartaal de 10-K met `reportDate` binnen 7 dagen
   van het einde, per ander kwartaal zo de 10-Q, geen `/A`; URL
   `https://www.sec.gov/Archives/edgar/data/<CIK>/<accessionNumber zonder streepjes>/<primaryDocument>`, brontype
   jaarverslag of kwartaalbericht, beschrijving "SEC 10-K" of "SEC 10-Q". Ophalen gaat zoals nu via
   `add_document_from_url`. Een periode zonder filing blijft open. Zonder CIK, zonder 10-K en 10-Q (een 20-F-filer
   zoals ASML) of bij een fout van de index start de zoekrun zoals nu met het model.
2. **Afwezigheid is een antwoord van de lezer.** De catalogus markeert begrippen die een onderneming kan missen:
   voorraden, kortlopende beleggingen en minderheidsbelangen. Voor een gevraagd gemarkeerd begrip mag de lezer melden
   dat het jaarverslag die post niet heeft, met als positie de pagina van de balans van die periode. AIMM legt dat
   vast als documentwaarneming 0 met die vindplaats. Een melding telt niet uit een lezing waarvan een deel mislukte,
   niet voor een ongemarkeerd begrip en niet uit een kwartaalbericht.
3. **US GAAP: rente in CFO.** Is het jaarverslag van een boekjaar een "SEC 10-K", dan is `betaalde_rente_buiten_cfo`
   voor dat boekjaar `afgeleid` 0 (US GAAP: betaalde rente is operationele kasstroom), en vraagt cijfers lezen dat
   begrip bij een 10-K niet.
4. **Leases naar beide standaarden.** De catalogus zegt bij `leasebetalingen` en `leaseaflossingen`: onder US GAAP
   is de betaling buiten CFO de aflossing op financiële leases; die is beide waarden. Operationele leasebetalingen en
   leaserente zitten in CFO. Zo rekent `leaserente_in_leasebetalingen` geen rente af. `CATALOG_VERSION` gaat omhoog.
5. **Wat Erwin ziet.** Bij Fiserv toont **Documenten** na **Documenten ophalen** de 10-K's en 10-Q's van `sec.gov`,
   met "SEC EDGAR" als bron van de zoekrun. **Bevestiging** heeft voor 2025 geen open verplichte regel meer
   ([design](design.md)).

## Acceptatie

- Pure tests, per regel één normaal en één faalgeval:
  - SEC-route: een ingekorte index van Fiserv geeft de 10-K voor 2025 en 2025-Q4 en de 10-Q voor 2026-Q3; een index
    met alleen 20-F en 6-K geeft de modelroute; een `10-K/A` telt niet;
  - afwezigheid: een melding voor voorraden geeft waarneming 0; dezelfde melding uit een lezing met een mislukt deel,
    of voor `netto_omzet`, telt niet;
  - rente: een boekjaar met een "SEC 10-K" geeft `afgeleid` 0; een boekjaar met een ander jaarverslag niet.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-sec-documenten-live.sh --acceptatie` maakt Fiserv (US3377381088, FISV.US), importeert de
  EODHD-fundamentals, start **Documenten ophalen** en leest alleen de 10-K 2025 (`fi-20251231.htm`, accession
  0000798354-26-000009). Het toetst: zoekrun met bron `sec`; 10-K 2025 en 10-Q's 2026-Q1 t/m Q3 van `www.sec.gov`
  toegevoegd. Voor 2025, uit dat document, tolerantie 0,5% (vindplaats ook als XBRL-feit in dezelfde filing):
  resultaat vóór belasting 4.264.000.000 USD
  (`IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments`),
  leasebetalingen en leaseaflossingen 345.000.000 (`FinanceLeasePrincipalPayments`), minderheidsbelangen 17.000.000
  (`MinorityInterest`); betaalde rente buiten CFO `afgeleid` 0; voorraden en kortlopende beleggingen 0 uit het
  document. Erwin opent in de acceptatieomgeving **Fiserv → Documenten** en ziet de SEC-documenten, en
  **Fiserv → Bevestiging** zonder open verplichte regel voor 2025.

## Beschermde invarianten

- ASML (20-F) en elk aandeel zonder CIK houden de modelroute. Een IFRS-jaarverslag houdt de huidige rente- en
  leaseregels. Bestaande waarnemingen, keuzes en snapshots veranderen niet.

## Buiten deze opdracht

- SEC-XBRL als gestructureerde bron (opdracht 13); Fiserv laat zien dat EODHD hier tekortschiet, invoer voor die
  beslissing. Oudere filings buiten `filings.recent`; boekjaren van 52 of 53 weken buiten 7 dagen.
- De eerste analyse met een grote inline-XBRL-10-K: die kan zoals bij ASML op de vraaglengte stuiten
  ([documentketen](../../../project/evaluaties/documentketen.md)).
