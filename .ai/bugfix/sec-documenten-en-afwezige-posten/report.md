# SEC-documenten en afwezige posten

**Status:** open
**Doel:** documenten komen uit een geordende keten van bronnen, met terugval per periode; een Amerikaans aandeel
krijgt zo zijn 10-K en 10-Q's uit de SEC. Een post die het jaarverslag aantoonbaar niet heeft, telt als 0, en rente en
leases tellen onder US GAAP niet dubbel. Zonder dat blijven belastingtarief, werkkapitaal en kasbrug leeg, of krijgt
de kasbrug een fout van meer dan een miljard. Dat geldt voor elk aandeel, zonder regel per bedrijf.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes). Bestaande mechanismen: de poort `ReportFinder`
met `report_periods`, `run_report_search` met `REPORT_SEARCH_MAX_CANDIDATES` en `skipped_urls`,
`add_document_from_url` met `WebSource`, de User-Agent met `AIMM_CONTACT`, de opgeslagen EODHD-fundamentalslevering,
cijfers lezen (`FigureReader`, `figure_prompt.py`, `merge_readings`, de regel "meer dan één waarde"), de ESEF-regel
voor rente buiten CFO (`normalization.py`) en `CATALOG_VERSION`. De keten is een geordende lijst adapters achter
dezelfde poort, geen klasse per schakel. Geen SEC-XBRL. Reviews 1 en 2 (aparte agent, vorm 293) verwerkt.
**Vastgelegd:** 8 december 2026, uit Fiserv, Inc. op aimm-dev (besluiten Erwin: "Rapport voor 1 en 2"; "Stoppen en
aanpassen" voor de keten, run 351 gestopt; "Zo laten": één volgorde voor alle aandelen).

## Symptoom

Bij Fiserv (US3377381088, FISV.US) gaven twee zoekruns samen 24 kandidaten, alle op `investors.fiserv.com`, alle
"HTTP 403" (Akamai "Access Denied"). Zonder document staan zes verplichte combinaties van boekjaar 2025 open:
resultaat vóór belasting, betaalde rente buiten CFO, leasebetalingen, kortlopende beleggingen, minderheidsbelangen en
voorraden. EODHD levert ze niet (`normalization.py`).

## Oorzaak

1. Er is één bron, de zoekvraag aan het model, zonder terugval: een geweigerde kandidaat laat zijn periode open. Het
   model koos twee keer de eigen site, die automatische clients weert. De SEC staat ophalen met contactadres toe.
2. Een post die een onderneming niet heeft (Fiserv: voorraden, kortlopende beleggingen, rente buiten CFO) kan geen
   documentwaarde krijgen: de lezer kan alleen een getoond getal voorstellen.
3. De catalogus beschrijft rente en leases buiten CFO naar IFRS. Onder US GAAP zitten betaalde rente (Fiserv 2025:
   1.408 mln) en operationele leasebetalingen in CFO; een lezer die ze als "buiten CFO" neemt, telt ze dubbel.

## Gewenst gedrag

1. **Bronnenketen.** `AIMM_REPORT_SOURCES` noemt de bronnen in volgorde, standaard `sec,model`; een bron die er niet
   in staat, is uit. Een onbekende of dubbele naam of een lege lijst is een ongeldige configuratie bij het starten,
   zoals bij `AIMM_CONTACT`. `model` is de huidige zoekvraag met de provider van `AIMM_AI_PROVIDER`; die blijft de
   provider van de zoekrun. Een zoekrun geeft de open perioden aan de eerste bron en haalt haar kandidaten op zoals
   nu. Elke periode zonder toegevoegd of al aanwezig document gaat naar de volgende bron, met alle overgeslagen
   adressen uitgesloten. De kandidaten van een volgende bron komen achter die van de vorige; niets wordt vervangen.
   `REPORT_SEARCH_MAX_CANDIDATES` geldt per bron. Elke kandidaat legt zijn bron vast (`sec` of de provider). Faalt een
   bron, dan gaat de zoekrun door met de volgende; falen ze allemaal, dan is de zoekrun `mislukt` met hun redenen.
2. **Bron `sec`.** Application geeft de `General.CIK` uit de opgeslagen EODHD-levering mee in de vraag. Een adapter
   (`evidence/adapters/sec.py`) leest daarmee zelf, buiten een transactie en met de User-Agent van `WebSource`,
   `https://data.sec.gov/submissions/CIK<10 cijfers>.json`. Per gevraagd boekjaar en vierde kwartaal de 10-K uit
   `filings.recent` met `reportDate` binnen 7 dagen van het einde, per ander kwartaal zo de 10-Q, geen `/A`; URL
   `https://www.sec.gov/Archives/edgar/data/<CIK>/<accessionNumber zonder streepjes>/<primaryDocument>`, brontype
   jaarverslag of kwartaalbericht. Zonder CIK, of met alleen 20-F en 6-K (zoals ASML), geeft `sec` geen kandidaten.
3. **Afwezigheid is een antwoord van de lezer.** De catalogus markeert begrippen die een onderneming kan missen:
   voorraden, kortlopende beleggingen, minderheidsbelangen en betaalde rente buiten CFO. Voor zo'n begrip mag de lezer
   melden dat het jaarverslag de post niet heeft, met als positie het overzicht waar ze zou staan (balans of
   kasstroomoverzicht). AIMM behandelt de melding als voorstel 0, dus de regel "meer dan één waarde" wijst een melding
   naast een waarde af. Ze telt alleen als dezelfde lezing op dezelfde positie (bij HTML: dezelfde tabel) een
   geaccepteerde waarde van een ander begrip uit dat overzicht heeft, zoals liquide middelen of de operationele
   kasstroom; niet uit een lezing met een mislukt deel en niet uit een kwartaalbericht.
4. **Catalogus naar beide standaarden.** `betaalde_rente_buiten_cfo`: onder US GAAP zit betaalde rente in CFO, dus
   is ze buiten CFO afwezig, zoals de ESEF-regel nu 0 geeft bij rente die alleen operationeel staat. `leasebetalingen`
   en `leaseaflossingen`: onder US GAAP is de betaling buiten CFO de aflossing op financiële leases; die is beide
   waarden. Operationele leasebetalingen en leaserente zitten in CFO, dus rekent `leaserente_in_leasebetalingen` geen
   rente af. `CATALOG_VERSION` gaat omhoog.
5. **Wat Erwin ziet.** Bij Fiserv toont **Documenten** na **Documenten ophalen** de 10-K's en 10-Q's; de lezer toont
   "Bron: www.sec.gov". **Bevestiging** heeft voor 2025 geen open verplichte regel meer ([design](design.md)).

## Acceptatie

- Pure tests, per regel één normaal en één faalgeval:
  - keten: een periode die `sec` niet of met HTTP 403 levert, gaat naar `model`; met `AIMM_REPORT_SOURCES=model`
    wordt `sec` niet gevraagd; `sec,sec` is ongeldig;
  - `sec`: een ingekorte index van Fiserv geeft de 10-K voor 2025 en 2025-Q4 en de 10-Q voor 2026-Q3; een index met
    alleen 20-F en 6-K geeft niets; een `10-K/A` telt niet;
  - afwezigheid: een melding voor voorraden op de positie van een geaccepteerde liquide middelen geeft 0; dezelfde
    melding op een andere positie, of voor `netto_omzet`, telt niet.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-sec-documenten-live.sh --acceptatie` stopt met een reden zonder `AIMM_CONTACT`. Het maakt Fiserv
  (US3377381088, FISV.US), importeert de EODHD-fundamentals, start **Documenten ophalen** met de standaardketen en
  leest alleen de 10-K 2025 (`fi-20251231.htm`, accession 0000798354-26-000009). Het toetst: elke kandidaat heeft bron
  `sec` en de zoekrun deed geen modelbeurt; 10-K 2025 en 10-Q's 2026-Q1 t/m Q3 van `www.sec.gov` toegevoegd. Voor
  2025, uit dat document, tolerantie 0,5% (vindplaats ook als XBRL-feit in dezelfde filing): resultaat vóór belasting
  4.264.000.000 USD
  (`IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments`),
  leasebetalingen en leaseaflossingen 345.000.000 (`FinanceLeasePrincipalPayments`), minderheidsbelangen 17.000.000
  (`MinorityInterest`); betaalde rente buiten CFO, voorraden en kortlopende beleggingen 0 uit het document. Erwin
  opent in de acceptatieomgeving **Fiserv → Documenten** en ziet de 10-K en 10-Q's met "Bron: www.sec.gov", en
  **Fiserv → Bevestiging** zonder open verplichte regel voor 2025.

## Beschermde invarianten

- ASML (20-F) en elk aandeel zonder CIK krijgen hun documenten zoals nu van het model. Een IFRS-jaarverslag houdt de
  huidige rente- en leaseregels. Bestaande waarnemingen, keuzes, zoekruns en snapshots veranderen niet.

## Buiten deze opdracht

- SEC-XBRL als gestructureerde bron (opdracht 13); Fiserv laat zien dat EODHD hier tekortschiet, invoer voor die
  beslissing. 20-F en 40-F als jaarverslag uit `sec`; andere bronnen in de keten (zoals een Europees register); de
  keten in een beheerscherm. Oudere filings buiten `filings.recent`; boekjaren van 52 of 53 weken buiten 7 dagen.
- De eerste analyse met een grote inline-XBRL-10-K: die kan zoals bij ASML op de vraaglengte stuiten
  ([documentketen](../../../project/evaluaties/documentketen.md)).
