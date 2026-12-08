# SEC-documenten en afwezige posten

**Status:** open
**Doel:** documenten komen uit een geordende keten van bronnen, met terugval per periode; een Amerikaans aandeel
krijgt zo zijn 10-K en 10-Q's uit de SEC, en rente en leases tellen onder US GAAP niet dubbel. Zonder documenten
blijven belastingtarief en kasbrug leeg; met dubbele rente krijgt de kasbrug een fout van meer dan een miljard. Dat
geldt voor elk aandeel, zonder regel per bedrijf.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes). Bestaande mechanismen: de poort `ReportFinder`
met `report_periods`, `run_report_search` met `REPORT_SEARCH_MAX_CANDIDATES` en `skipped_urls`,
`add_document_from_url` met `WebSource`, de User-Agent met `AIMM_CONTACT`, de opgeslagen EODHD-fundamentalslevering
en `CATALOG_VERSION`. De keten is een geordende lijst adapters achter dezelfde poort, geen klasse per schakel. Geen
SEC-XBRL. Reviews 1 en 2 (aparte agent, vorm 293) verwerkt; vereenvoudigd na run 352.
**Vastgelegd:** 8 december 2026, uit Fiserv, Inc. op aimm-dev (besluiten Erwin: "Rapport voor 1 en 2"; "Stoppen en
aanpassen" voor de keten; "Zo laten": één volgorde voor alle aandelen; "Na triage ingrijpen": run 352 draaide drie
herstelrondes rond op de afwezigheidsregel, die vervalt).
**Startpunt:** begin vanaf `delivery/run-352-sec-documenten-en-afwezige-posten` (checkpoint `94a5ace8`) en neem
keten, bron `sec`, configuratie, statusregel en live-proef over. Verwijder de afwezigheidsregel met haar tests: de
melding in `figure_prompt.py` en `_figure_values` (`evidence/api.py`), de tabelnummering in `html_text.py` en de
markering in `catalog.py`. Pas de live-proef aan op de acceptatie hieronder.

## Symptoom

Bij Fiserv (US3377381088, FISV.US) gaven twee zoekruns samen 24 kandidaten, alle op `investors.fiserv.com`, alle
"HTTP 403" (Akamai "Access Denied"). Zonder document staan zes verplichte combinaties van boekjaar 2025 open:
resultaat vóór belasting, betaalde rente buiten CFO, leasebetalingen, kortlopende beleggingen, minderheidsbelangen en
voorraden. EODHD levert ze niet (`normalization.py`).

## Oorzaak

1. Er is één bron, de zoekvraag aan het model, zonder terugval: een geweigerde kandidaat laat zijn periode open. Het
   model koos twee keer de eigen site, die automatische clients weert. De SEC staat ophalen met contactadres toe.
2. De catalogus beschrijft rente en leases buiten CFO naar IFRS. Onder US GAAP zitten betaalde rente (Fiserv 2025:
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
   jaarverslag of kwartaalbericht. Een filing met een lege kolom telt niet. Een index zonder `filings.recent` of met
   kolommen van ongelijke lengte is een fout van de bron. Zonder CIK, of met alleen 20-F en 6-K (zoals ASML), geeft
   `sec` geen kandidaten.
3. **Catalogus naar beide standaarden.** `betaalde_rente_buiten_cfo`: onder US GAAP zit betaalde rente in CFO; een
   regel "Interest paid" in een aanvullende toelichting bij het kasstroomoverzicht is dus niet deze waarde.
   `leasebetalingen` en `leaseaflossingen`: onder US GAAP is de betaling buiten CFO de aflossing op financiële leases;
   die is beide waarden. Operationele leasebetalingen en leaserente zitten in CFO, dus rekent
   `leaserente_in_leasebetalingen` geen rente af. `CATALOG_VERSION` gaat omhoog.
4. **Wat Erwin ziet.** Bij Fiserv toont **Documenten** na **Documenten ophalen** de 10-K's en 10-Q's; de lezer toont
   "Bron: www.sec.gov". In **Bevestiging** staan voor 2025 resultaat vóór belasting, leasebetalingen en
   minderheidsbelangen uit de 10-K ([design](design.md)). Voorraden, kortlopende beleggingen en rente buiten CFO, die
   Fiserv niet heeft, blijven open en worden analistinvoer door een agent.

## Acceptatie

- Pure tests, per regel één normaal en één faalgeval:
  - keten: een periode die `sec` niet of met HTTP 403 levert, gaat naar `model`; met `AIMM_REPORT_SOURCES=model`
    wordt `sec` niet gevraagd; `sec,sec` is ongeldig;
  - `sec`: een ingekorte index van Fiserv geeft de 10-K voor 2025 en 2025-Q4 en de 10-Q voor 2026-Q3; een index met
    alleen 20-F en 6-K geeft niets; een `10-K/A` telt niet; een index zonder `filings.recent` is een bronfout.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-sec-documenten-live.sh --acceptatie` stopt met een reden zonder `AIMM_CONTACT`. Het maakt Fiserv
  (US3377381088, FISV.US), importeert de EODHD-fundamentals, start **Documenten ophalen** met de standaardketen en
  leest alleen de 10-K 2025 (`fi-20251231.htm`, accession 0000798354-26-000009). Het toetst: elke kandidaat heeft bron
  `sec` en de zoekrun deed geen modelbeurt; 10-K 2025 en 10-Q's 2026-Q1 t/m Q3 van `www.sec.gov` toegevoegd. Voor
  2025, uit dat document, tolerantie 0,5% (vindplaats ook als XBRL-feit in dezelfde filing): resultaat vóór belasting
  4.264.000.000 USD
  (`IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments`),
  leasebetalingen 345.000.000 (`FinanceLeasePrincipalPayments`), minderheidsbelangen 17.000.000 (`MinorityInterest`);
  geen documentwaarde 1.408.000.000 voor betaalde rente buiten CFO. Erwin opent in de acceptatieomgeving
  **Fiserv → Documenten** en ziet de 10-K en 10-Q's met "Bron: www.sec.gov", en **Fiserv → Bevestiging** met die drie
  waarden voor 2025.

## Beschermde invarianten

- ASML (20-F) en elk aandeel zonder CIK krijgen hun documenten zoals nu van het model. Een IFRS-jaarverslag houdt de
  huidige rente- en leaseregels. Bestaande zoekruns en snapshots veranderen niet.

## Buiten deze opdracht

- Een afwezige post als 0 (voorraden, kortlopende beleggingen, rente buiten CFO): uit tekst niet eenduidig te toetsen
  (run 352); tot SEC-XBRL analistinvoer door een agent. SEC-XBRL zelf (opdracht 13); Fiserv laat zien dat EODHD hier
  tekortschiet. 20-F en 40-F uit `sec`; andere bronnen in de keten; de keten in een beheerscherm. Oudere filings
  buiten `filings.recent`; boekjaren van 52 of 53 weken buiten 7 dagen.
- De herlezing na de nieuwe catalogusversie volgt het bestaande gedrag: een gelijke waarde op een andere vindplaats
  vervangt de waarneming (documentketen, B3). De eerste analyse met een grote inline-XBRL-10-K kan zoals bij ASML op
  de vraaglengte stuiten ([documentketen](../../../../project/evaluaties/documentketen.md)).

## Reparatie

**Oorzaak in de code.** `run_report_search` vroeg één `ReportFinder` (de modelbeurt) en liet een periode met een
geweigerde kandidaat open. De catalogusdefinities van rente en leases buiten CFO beschreven alleen IFRS.

**Wijziging.**

- Overgenomen van `delivery/run-352-sec-documenten-en-afwezige-posten` (checkpoint `94a5ace8`): de keten
  (`AIMM_REPORT_SOURCES` via `load_report_sources`, `Runtime.report_finders`, `ReportFinder.source`, per bron
  `REPORT_SEARCH_MAX_CANDIDATES`, `skipped_in`, `source` per kandidaat, kandidaten achter die van de vorige bron,
  `finish_report_search(failed=…)`), bron `sec` (`evidence/adapters/sec.py`, CIK via `Evidence.sec_cik`), de
  statusregel in **Documenten**, OpenAPI-typen, `compose.yaml`, `.env.example` en de live-proef.
- Niet overgenomen, dus zoals op `main`: de afwezigheidsregel (`absent` in `figure_prompt.py`, `_absence_checked`,
  `_absences`, `_html_tables` en de ankers in `_figure_values`/`figure_request`, `html_tables` in `html_text.py`,
  `absent_from` en `ANCHORS` in de catalogus, `FigureProposal.absent`, `FigureQuestion.absent_from`) met haar tests,
  en de herleesregel van R1/R2 (`Concept.revised`, `kept`, `outdated_figures` als dict, de uitbreiding van
  `test_ma5_…`): de herlezing na de nieuwe catalogusversie volgt het bestaande gedrag.
- Catalogus: US GAAP-zinnen bij `betaalde_rente_buiten_cfo` (een regel "Interest paid" in een aanvullende toelichting
  bij het kasstroomoverzicht is niet deze waarde), `leasebetalingen` en `leaseaflossingen` (de aflossing op
  financiële leases is beide); `CATALOG_VERSION` 21.
- `sec_candidates`: een filing met een lege `accessionNumber` of `primaryDocument` telt niet, en kolommen van
  ongelijke lengte zijn een bronfout (`zip(strict=True)` geeft ValueError, die `SecReportFinder.find` tot reden maakt).
- Live-proef: toetst resultaat vóór belasting, leasebetalingen en minderheidsbelangen 2025 uit de 10-K en dat er geen
  documentwaarde 1.408.000.000 voor betaalde rente buiten CFO is; geen 0-verwachting voor voorraden, kortlopende
  beleggingen en rente buiten CFO, en geen eis op leaseaflossingen.

**Bewijs.** `backend/tests/test_sec_documenten.py`: keten (periode zonder SEC-kandidaat en een 10-K met HTTP 403 gaan
naar het model; `AIMM_REPORT_SOURCES=model` vraagt geen `sec`; `sec,sec` ongeldig) en `sec` (ingekorte Fiserv-index:
10-K voor 2025 en 2025-Q4, 10-Q voor 2026-Q3; 20-F/6-K en alleen een 10-K/A geven niets; geen `filings.recent` is een
bronfout; nieuw: ongelijke kolommen geven ValueError, een lege `primaryDocument` geeft niets). Zonder de wijziging
bestaan `SecReportFinder` en `load_report_sources` niet. Gedraaid in deze stap: `ruff format`, `ruff check`, `mypy`
en `lint-imports` in `backend` (geslaagd); `sh scripts/api-types.sh --check` (actueel); `tsc --noEmit` en `eslint`
op de gewijzigde frontendbestanden (exit 0); `sh -n` en een Python-compilatie van de API-hulp in het live-script. Geen
tests en geen live-proef gedraaid.

### Herstel R1

- **R1-F1** (een bestaande aanroeper van `run_report_search` blijft werken). Oorzaak: de keten maakte van de
  zoekerparameter een reeks (`finders`) met `source`, maar `scripts/verify-ahold-keten-live.sh` gaf nog één zoeker met
  `provider` door; de lus over `finders` gaf een `TypeError` en de zoekrun werd `mislukt`. Wijziging: alle vier
  aanroepen in dat script geven een tuple van één zoeker (`(VasteVoorgangers(),)`, `(finder,)`, `(VasteVinder(),)`,
  `(TweedeVinder(),)`), en de drie nepzoekers heten `source = "claude"`. Geen andere aanroeper buiten `http.py`
  (al `runtime.report_finders`) en `test_sec_documenten.py`. Bewijs: de Ahold-proef zelf; `sh -n` slaagt.
- **R1-F3** (de live-proef toont de 10-K en drie 10-Q's van `www.sec.gov` aan). Oorzaak: de proef keek alleen naar de
  uitkomst en de URL van de kandidaat. Wijziging: na de zoekrun leest de proef `GET /documents` en eist per periode
  2025 en 2026-Q1 t/m Q3 een actief document met brontype `jaarverslag` respectievelijk `kwartaalbericht` en als
  herkomst (`origins[].final_url`) alleen host `www.sec.gov`, en drie verschillende documenten voor de kwartalen. Elk
  document verschijnt als regel `DOCUMENT|<periode>|<brontype>|<bestand>|<hosts>` in het log. Bewijs: `sh -n` en een
  Python-compilatie van de API-hulp slagen.
- R1-F4 (niet blokkerend) is niet aangepakt.

Gedraaid in deze stap: `sh -n` op beide scripts en de compilatie van de API-hulp; geen tests, geen live-proef.

<!-- promptmanager-loop-run-trace run=353 -->
### Runspoor looprun #353

Dit runspoor vat het opgeslagen bewijs van looprun #353 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 353
- Keten: `Bugfixlus`
- Branch: `delivery/run-353-sec-documenten-en-afwezige-posten` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `9b413996041f`, spec `ec2d1d6ceabc`

#### Release

- Releasecommit: `e58302d00a56`
- Mergecommit: `84f82ee140e0`
- Gedeployde commit: `84f82ee140e0`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`
- Testdienst hergebruikt van item #6536 (basis `02e91dd60dff`): `docker compose run --build --rm test`, `sh scripts/verify-1b.sh`, `sh scripts/verify-test-databases.sh`, `sh scripts/verify-deploy.sh`, `sh scripts/verify-invoerbehoud.sh`
- Opdracht `sh scripts/check.sh 02e91dd60dff74d4b1aad91a417787aedd757011`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `9b413996041f`, spec `ec2d1d6ceabc`
- Eerdere controlerondes: 1

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `65ab22f0ce51`, spec `ec2d1d6ceabc`, bevindingen: 4
  - hoog: De bestaande Ahold-proef strandt op regel 806 vóór de eerste download van IFRS-rapporten, doordat zij één 'VasteVoorgangers()' doorgeeft aan 'run\_report\_search', waar de nieuwe iteratie over 'finders' op 'backend/src/aimm/application/use\_cases.py:1313' een 'TypeError' oplevert en de zoekrun als 'mi…
  - hoog: De Fiserv-proef moet alleen de 10-K 2025 uitlezen, maar de zoekroute stuurt elk nieuw document naar '\_extract\_in\_background' op 'backend/src/aimm/application/http.py:2105', waardoor ook de 10-Q’s na geslaagde tekstextractie een cijferlezing krijgen en de 10-K in de wachtrij achter de nieuwere kwart…
  - hoog: De live-proef kan succes melden zonder de drie gevraagde Fiserv-10-Q’s van 'www.sec.gov' aan te tonen, omdat hij voor 2026-Q1 tot en met Q3 alleen de uitkomst en URL-prefix van de kandidaten controleert en het brontype en de herkomst van de opgeslagen documenten nergens verifieert.
  - middel: Bij 'AIMM\_REPORT\_SOURCES=model,sec' verdwijnt de SEC-reden volledig als Codex een foutreden van 200 tekens geeft en de SEC-index 'filings.recent' mist, doordat de opslag de samengevoegde tekst op 200 tekens afkapt terwijl de mislukte zoekrun beide oorzaken moet tonen.
  - Tegelijk met de controles (item #6536): controles green in 191 s, review in 220 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `9b413996041f`, spec `ec2d1d6ceabc`, bevindingen: 1
  - middel: Bij 'AIMM\_REPORT\_SOURCES=model,sec' moet een mislukte zoekrun beide bronredenen tonen, maar de reparatie voegt ze samen in 'backend/src/aimm/application/use\_cases.py:1363' en de opslag kapt de tekst na 200 tekens af, waardoor bij een Codex-fout van 200 tekens de SEC-melding over ontbrekend 'filings…
  - Tegelijk met de controles (item #6543): controles green in 7 s, review in 63 s

#### Acceptatieproeven

- Versie `e58302d00a56`: AFKEUREN

#### Eigenaarsbesluiten

- 2026-12-08 02:50:02: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
