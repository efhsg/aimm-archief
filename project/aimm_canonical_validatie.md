# AIMM — Canonical-validatie en minimale Ahold-gegevenslijst

**Datum:** 2 november 2026; brononderzoek aangevuld op 7 november 2026

**Status:** Beoordeeld: PASS met voorwaarden (2 november 2026). Analyse voor de twee
fase-2-punten in de [todo](aimm_todo.md) over de canonical-validatie en de minimale
Ahold-gegevenslijst; de besluiten en de open voorwaarde staan aan het eind van
[deel 4](#4-voorgestelde-eigen-getypeerde-structuur). Dit document is de onderbouwing
en het voorstel, geen code. Het
[MVP](aimm_mvp.md#minimale-datadekking-en-handmatige-aanvullingen) blijft eigenaar
van het contract. De [techstack](aimm_techstack.md#leveranciersimport-en-lokale-opslag)
blijft eigenaar van import en opslag. Fase 3 bevestigt de lijst tegen de dan
geharmoniseerde methode.

**Aanvulling 7 november:** de vier jaarverslaggroepen zijn onderzocht voor 2025 en
2024. De inhoudelijke mappingbesluiten en bronlacunes staan in
[de jaarverslagaansluiting hieronder](#jaarverslagaansluiting-7-november-2026).
Besluit Erwin, 7 november: betalingen op leaseverplichtingen inclusief rente zijn
verplicht; afzonderlijke leasehoofdsom is V*. Het PDF-bronpakket is op 7 november
voltooid en gecontroleerd. Erwin heeft de aansluiting op 7 november geaccepteerd
voor 2025/2024. De hoofdsom (V*) blijft open. Dit is geen volledige F2.7-acceptatie.

**Uitvoering deel 1 (historie, 2 november 2026):** op 2 november 2026 zijn met de sleutel uit `.env` 7 begrensde
EODHD-requests gedaan: 5 data-aanvragen en 2 gebruikscontroles. Volgens de
gebruiksteller kostte dat **14 API-calls** (van 66 naar 80). De ruwe antwoorden staan
in `artifacts/eodhd-validatie/raw/`, niet in Git; de token is daar uit verwijderd.
Ter controle van de mapping is één Ahold-bron gelezen: het persbericht over Q4 2025
van 11 februari 2026 (kopie in `artifacts/eodhd-validatie/ahold/`). De PDF-rapporten
van Ahold kon `web-fetch` niet lezen. Geraadpleegde EODHD-documentatie staat in
`artifacts/eodhd-validatie/docs/`.

De gevraagde skillreferenties (`eodhd.md`, `rekenprotocol.md`,
`financiele-gevallen.md` van `aandeel` 3.57.2) staan niet in deze runner:
`~/.codex/skills/` is leeg en een zoektocht over het bestandssysteem vond ze niet.
Ze zijn dus niet gebruikt.

## 1. EODHD-dekking voor Ahold Delhaize

### Aanvragen

| # | Aanvraag | HTTP | Kosten | Uitkomst |
|---|---|---|---|---|
| 0 | `GET /api/user` (voor en na) | 200 | 0 calls | Betaald maandabonnement, 100.000 calls per dag; fundamentals zitten erin |
| 1 | `GET /api/exchange-symbol-list/AS` | 200 | 1 call | 531 symbolen; Ahold: `AD`, EUR, `NL0011794037`, "Common Stock" |
| 2 | `GET /api/v1.1/fundamentals/AD.AS` | 200 | 10 calls | 596 kB, 12 secties |
| 3 | `GET /api/eod/AD.AS?from=2021-01-01&to=2026-11-02` | 200 | 1 call | 1.495 handelsdagen |
| 4 | `GET /api/div/AD.AS?from=2016-01-01` | 200 | 1 call | 20 dividenden |
| 5 | `GET /api/splits/AD.AS` | 200 | 1 call | 15 kapitaalhandelingen, 1990–2016 |

Alle data-aanvragen met `fmt=json`. De minuutlimiet in de headers was 1.200 requests.
`aim_old` gebruikte EODHD alleen voor dividenden en splitsingen, met fixtures van
een Amerikaans aandeel; voor Ahold bruikbaar is daar alleen de vorm.

### Wat EODHD voor Ahold levert (waargenomen)

| Onderdeel | Velden en perioden | Valuta, eenheden en types |
|---|---|---|
| `General` | `Code` `AD`, `Exchange` `AS`, `PrimaryTicker` `AD.AS`, `ISIN`, `LEI`, `OpenFigi`, `FiscalYearEnd` `"December"`, `UpdatedAt` `2026-11-01`. `Listings` is leeg: Brussel ontbreekt | `CurrencyCode` EUR |
| `Financials` (resultatenrekening, balans, kasstroom) | `yearly`: 28 jaren, 1998–2025. `quarterly`: resultatenrekening 90 kwartalen (2004 tot en met Q2 2026), balans en kasstroom 98 (vanaf medio 2000). Sleutel en `date` zijn **kalenderdatums** (`2025-12-31`, `2026-06-30`), niet de werkelijke einddatums van Ahold. Ongeveer een derde van de velden is `null` | `currency_symbol` EUR. Bedragen als string in volle euro's, meestal met `.00`. Uitzondering: `capitalExpenditures` zonder decimalen (`"2564000000"`, `"0"`) |
| `filing_date` | Geen indieningsdatum. Tot en met Q2 2023 staat er meestal de werkelijke einddatum van de periode (boekjaar 2020 → `2021-01-03`, 2015 → `2016-01-03`). Vanaf Q3 2023 is het gelijk aan de kalendersleutel; 24–32 kwartalen hebben `null` | Datum |
| `outstandingShares` | 18 jaren en 66 kwartalen. Labels `"2026"` en `"2026-Q2"`, `dateFormatted` op kalenderultimo. "2026" is de stand van het laatste kwartaal, geen afgesloten boekjaar | Afgerond op hele miljoenen (`"881.0000"`, 881000000) |
| `SharesStats` | `SharesOutstanding` 873.011.999, zonder datum | Geheel getal |
| `Earnings` | `History`: 111 kwartalen met `reportDate` (publicatiedatum), `epsActual`, `epsEstimate`. De volgende publicatie staat er al in (Q3 2026, `reportDate` 2026-11-04, `epsActual` leeg). `Annual` bevat ook `2026-09-30` met 1,26: een lopend jaar onder "Annual". `Trend` bevat ramingen | `currency` is `null`; EPS is **verwaterd underlying** (zie §3) |
| `Highlights`, `Valuation`, `SplitsDividends` | Momentopnamen zonder periode per veld. `LastSplitFactor` `"16:17"` (andere notatie dan het splitsingsendpoint) | Mix van gehele getallen en floats; `PercentInstitutions` komt als `58.784000000000006` binnen |
| EOD | `date`, `open`, `high`, `low`, `close`, `adjusted_close`, `volume`; geen dubbele of nuldagen. Laatste rij: 2 november 2026 | Geen valutaveld. `close` is zoals verhandeld (4 januari 2021: 23,79), `adjusted_close` gecorrigeerd voor dividend (19,2959). Volume als geheel getal |
| Dividenden | Sinds 2016: 11 slot-, 8 interim- en 1 speciaal dividend, alle in EUR. Ex- en betaaldatum altijd gevuld; `recordDate` altijd `null`. `declarationDate` onbetrouwbaar: het interim-dividend van augustus 2025 draagt de datum van de slotdividendaankondiging (12 februari 2025) | `value` en `unadjustedValue` verschillen alleen bij het slotdividend van april 2016 en het speciale dividend van 18 juli 2016, de dag van de samenvoeging 16/17. Daar is `value` hóger, omdat een samenvoeging de herrekening omkeert |
| Splitsingen | 15 records, waaronder `"12.000000/13.000000"` (28 maart 2014) en `"16.000000/17.000000"` (18 juli 2016): samenvoegingen, waarschijnlijk bij kapitaalterugbetaling of fusie; ook breuken als `9997/3332` | Verhouding als string |

## 2. Minimale Ahold-gegevenslijst

**Perioden (voorstel):** jaarcijfers over de laatste **vijf afgesloten boekjaren**.
Kwartaalcijfers over de **kwartalen van de laatste twee afgesloten boekjaren**; een kwartaal
van het lopende boekjaar is niet vereist. Balansposten per **jaarultimo** (het einde van de
vijf afgesloten boekjaren, ook het einde van Q4); een tussentijdse stand heeft geen
jaarcijfer om tegen te rekenen (besluit Erwin, 15 november 2026; catalogusversie 8).
Koersen dagelijks over vijf jaar, plus de slotkoers op de peildatum.
Dividenden vanaf 2016 (het jaar van de fusie). Grondslag: Bijlage A vraagt historie
voor een verdedigbaar bereik (A.3), een vergelijking van jaar 1 met recente
prestaties (A.3) en bij krappe liquiditeit 12–24 maanden per kwartaal (A.6). Fase 3
bevestigt deze diepte.

**Bron:** E = EODHD, D = document (jaarverslag, kwartaalbericht, presentatie),
H = handmatig met bron en reden. "E→D" betekent: EODHD levert een waarde en een cijferrun
leest het document; het document gaat voor (besluit D2, deel 4). De bruikbaarheid volgt de
bronregels in §5. Voor bedragen geldt altijd E→D, ook waar hieronder E staat. "E ✓" betekent: voor
boekjaar 2025 aangesloten op het persbericht van Ahold.

De [begrippencatalogus](../backend/src/aimm/evidence/catalog.py) bepaalt per begrip en
periode welke gegevens nodig zijn voor de fundamentele analyse. De tabellen hieronder
leggen de bronbevindingen vast.

### Identiteit en kalender

| Begrip | Periode/historie | Eenheid/valuta | Bron |
|---|---|---|---|
| Onderneming, effect, notering (naam, ISIN, beurs, ticker, noteringsvaluta) | Actueel | Tekst; ISO 4217 | E (`General`, symbollijst) + controle |
| Leverancierscode per notering (`AD.AS`) | Actueel, met geldigheid | Tekst | E |
| Rapportagevaluta en verslaggevingsstandaard (EUR, IFRS-EU verwacht) | Per boekjaar | ISO 4217; tekst | D |
| Boekjaren: begin- en einddatum, aantal weken (52/53) | Per boekjaar in de lijst | Datums; weken | ESEF-filings bepalen de periodes. EODHD vult aan met jaarsleutels met balanstotaal en jaarresultaat, elk met rijvaluta. Zonder ESEF-boekjaar tellen de nieuwste vijf, met ESEF alle sleutels meer dan 7 dagen na het nieuwste ESEF-jaareinde. Kwartalen worden ter plekke berekend |

### Resultatenrekening (5 boekjaren)

| Begrip | Eenheid/valuta | Bron |
|---|---|---|
| Netto-omzet (R) | EUR | E ✓ (`totalRevenue`: 92.352 mln, persbericht € 92,4 mld; Q4 23.490 tegenover € 23,5 mld). Kwartalen vóór 2022 zie §3 |
| Brutomarge | EUR | E (`grossProfit`) |
| Bedrijfsresultaat volgens IFRS (EBIT) | EUR | E ✓ (`operatingIncome` 3.542 mln = persbericht; `ebit` 3.718 mln is iets anders) |
| Underlying bedrijfsresultaat (Ahold-definitie) | EUR | D (EODHD heeft geen veld) |
| Afschrijvingen en amortisatie, inclusief gebruiksrechten (D&A) | EUR | E→D; `depreciationAndAmortization` inhoudelijk bruikbaar voor 2025/2024, met zichtbaar afrondingsverschil in 2024; gepubliceerd totaal Note 8 leidend. Andere D&A-velden zijn niet consistent tussen jaren. Zie jaarverslagaansluiting §3 |
| Aandelengebaseerde beloning (SBC) | EUR | E→D (`stockBasedCompensation`: 70 mln in 2025) |
| Rentelasten, totaal | EUR | E (`interestExpense`) |
| Leaserente: rentelast op leaseverplichtingen (IFRS 16); de overige rente is het totaal min de leaserente en wordt niet opgeslagen | EUR | D (ESEF `InterestExpenseOnLeaseLiabilities`) |
| Rentebaten | EUR | E (`interestIncome`) |
| Resultaat vóór belasting en belastinglast | EUR | Resultaat vóór belasting: D. `incomeBeforeTax` telt het aandeel in joint ventures en deelnemingen mee (2.913/2.245 mln tegenover gerapporteerd 2.895/2.222 mln in 2025/2024; verschil 18/23 mln, jaarverslag 2025 p. 211). Belastinglast: E (`incomeTaxExpense`, gelijk aan `taxProvision`). Specreview F2.7-normalisatie, 7 november 2026 |
| Nettowinst toe te rekenen aan gewone aandeelhouders (NI) | EUR | E→D (`netIncome`; `netIncomeApplicableToCommonShares` is leeg en `minorityInterest` staat structureel op `"0.00"`) |
| Resultaat uit beëindigde activiteiten | EUR | E (`discontinuedOperations`) |
| Eenmalige posten: bijzondere waardeverminderingen, herstructurering, boekwinsten, transactiekosten, pensioeneffecten | EUR, met definitie | D |
| Winst per aandeel, verwaterd underlying | EUR per aandeel | E ✓ (`Earnings`: 2,67 jaar, 0,73 Q4 = persbericht) |
| Winst per aandeel, gewoon en verwaterd volgens IFRS | EUR per aandeel | D (IFRS verwaterd 2025: € 2,50; EODHD levert dit niet apart) |

### Kasstroom (5 boekjaren)

| Begrip | Eenheid/valuta | Bron |
|---|---|---|
| Operationele kasstroom (CFO) | EUR | E (`totalCashFromOperatingActivities`) |
| Capex totaal (materieel en immaterieel) | EUR | E→D; `capitalExpenditures` sluit voor 2025/2024 aan op bruto kas-capex inclusief immaterieel, exclusief M&A en niet-contante leases. Zie §3; kwartalen onbevestigd |
| Capex gesplitst naar onderhoud/vervanging en groei | EUR, met definitie | D/H (EODHD levert dit niet) |
| Betalingen op leaseverplichtingen, inclusief rente (IFRS 16) | EUR | D; Aholds financieringskasstroompost `Repayment of lease liabilities` (Note 28) sluit voor 2025/2024 aan. Niet het ruimere totaal van alle leasekasuitgaven (Note 33) en niet `otherCashflowsFromFinancingActivities`; zie §3 |
| Aflossing van leaseverplichtingen, alleen hoofdsom (IFRS 16) | EUR | D nodig; 2025/2024 onopgelost. Ahold splitst leasebetalingen niet in rente en hoofdsom; zie §3 |
| Mutatie werkkapitaal | EUR | E (`changeInWorkingCapital`) |
| Betaald dividend | EUR | E→D (`dividendsPaid`: positief teken; jaarwaarde plausibel, kwartalen onbetrouwbaar) |
| Inkoop eigen aandelen | EUR | E→D (`salePurchaseOfStock`: saldo, negatief teken) |
| Opname van schuld, bruto (ontvangen kas uit leningen) | EUR | D (ESEF `ProceedsFromBorrowingsClassifiedAsFinancingActivities`; `netBorrowings` is alleen netto). De netto mutatie van kortlopende schuld valt erbuiten |
| Aflossing van schuld, bruto (betaalde kas voor leningen) | EUR | D (ESEF `RepaymentsOfBorrowingsClassifiedAsFinancingActivities`; `netBorrowings` is alleen netto). De netto mutatie van kortlopende schuld valt erbuiten |
| Vrije kasstroom volgens Ahold-definitie | EUR, met definitie | D (persbericht € 2,6 mld; EODHD `freeCashFlow` is onbruikbaar, zie §3) |

### Balans (jaarultimo)

| Begrip | Eenheid/valuta | Bron |
|---|---|---|
| Liquide middelen (C), exclusief geblokkeerde kas zoals in het kasstroomoverzicht (besluit Erwin, 7 november 2026) | EUR | E→D (`cash`; `cashAndEquivalents` is leeg). `cash` volgt in 2025 deze definitie (3.547 mln), in 2024 de balansdefinitie inclusief 12 mln geblokkeerde kas (6.169 tegenover 6.157 mln; jaarverslag 2025, Note 28) |
| Kortlopende beleggingen; niet vrij beschikbare kas | EUR | E (`shortTermInvestments`) + D |
| Bruto financiële schuld zonder leases (B) | EUR | E→D; documentafleiding bruto schuld minus totale leases heeft voorkeur. `shortTermDebt` bevat kortlopende leases; `longTermDebt` sluit leases uit. Zie §3 voor 2025/2024 en afronding |
| Leaseverplichtingen | EUR | E→D; `capitalLeaseObligations` sluit voor 2025/2024 aan op Notes 23/26/33 |
| Minderheidsbelangen | EUR | D (`noncontrollingInterestInConsolidatedEntity` is leeg) |
| Werkkapitaalposten: voorraden, vorderingen, schulden aan leveranciers | EUR | E (`inventory`, `netReceivables`, `accountsPayable`) |
| Eigen vermogen | EUR | E (`totalStockholderEquity`) |
| Goodwill, materiële vaste activa, gebruiksrechten | EUR | E + D (gebruiksrechten) |
| Pensioenverplichtingen | EUR | D |
| Kredietfaciliteiten, vervalschema, convenanten | EUR; datums; contractdefinitie | D |

### Aandelen, koers en dividend

| Begrip | Periode/historie | Eenheid/valuta | Bron |
|---|---|---|---|
| Uitstaande gewone aandelen exclusief eigen aandelen (S), op balansdatum en actueel | Jaarultimo; peildatum | Aantal | E→D (`outstandingShares` afgerond op miljoenen; `SharesStats` exact maar zonder datum; basis onbekend) → D voor exacte standen |
| Gewogen gemiddeld aantal gewone aandelen | 5 jaar | Aantal | D (ESEF: EPS-toelichting, met rekencontrole tegen de getagde NI en gewone EPS) |
| Gewogen gemiddeld aantal aandelen, verwaterd | 5 jaar | Aantal | D (ESEF: EPS-toelichting, met rekencontrole tegen de getagde NI en verwaterde EPS) |
| Eigen aandelen; andere aandelenklassen | Jaarultimo | Aantal | D |
| Splitsingen, aandelensamenvoegingen en kapitaalterugbetalingen | Vanaf 2014 | Verhouding; EUR per aandeel | E (`splits`, verhouding) + D (betekenis, zoals de samenvoegingen van 2014 en 2016) |
| Slotkoers zoals verhandeld (P0) en peildatum | Dagelijks, 5 jaar; peildatum | EUR per aandeel (valuta uit de notering) | E (`close`) |
| Aangepaste slotkoers | Dagelijks, 5 jaar | EUR per aandeel | E (`adjusted_close`) |
| Dividend per aandeel: ex-datum, betaaldatum, onaangepast bedrag, valuta, interim of slot | Vanaf 2016 | EUR per aandeel | E (`div`: ex- en betaaldatum, `unadjustedValue`, EUR, `period` Final/Interim/Special). Aankondigingsdatum: D; registratiedatum ontbreekt |
| Dividend- en inkoopbeleid (uitkeringsgrondslag, bandbreedte) | Laatste versie, met datum | Fractie; EUR | D |
| ADR-verhouding | Alleen bij gebruik van een ADR | Verhouding | D |

### Onderbouwing van aannames (EODHD levert dit niet)

| Begrip | Periode/historie | Eenheid/valuta | Bron |
|---|---|---|---|
| Segmentcijfers: omzet, underlying bedrijfsresultaat, capex en winkelaantal per segment (verwacht: Verenigde Staten en Europa) | 5 jaar, kwartalen van 2 boekjaren | Segmentvaluta en EUR; aantal | D |
| Vergelijkbare omzetgroei per segment | Kwartalen van 2 boekjaren | Fractie | D |
| Wisselkoers EUR/USD, gemiddeld en ultimo, zoals gebruikt in het verslag | Per periode | Koers met datum en bron | D (eventueel ECB) |
| Guidance: maatstaf, Ahold-definitie, doelperiode, waarde of bandbreedte, publicatiedatum, bron (voorbeeld 2026: underlying operationele marge rond 4%, vrije kasstroom minstens € 2,3 mld, bruto kas-capex rond € 2,7 mld, boekjaar van 53 weken) | Laatste en vorige versie | Volgens maatstaf | D |
| Consensusramingen | Actueel, met datum | Volgens maatstaf | E (`Earnings::Trend`), gelabeld als consensus |

## 3. Bevindingen per toetspunt

Herkomst: [obs] = waargenomen in de EODHD-levering van 2 november 2026; [pers] =
persbericht van Ahold over Q4 2025; [doc] = EODHD-documentatie; [old] = code van
`aim_old`. Getallen in miljoenen euro tenzij anders vermeld.

### Veldbetekenis en mapping

- **Aangesloten op het persbericht** [obs, pers]: `totalRevenue` (92.352; Q4 23.490), `operatingIncome` = IFRS-bedrijfsresultaat (3.542). `ebit` (3.718) is een ander begrip en niet het IFRS-bedrijfsresultaat. `Earnings` geeft **verwaterde underlying EPS** (jaar 2,67, Q4 0,73), niet de IFRS-EPS (2,50). Een EPS uit `Earnings` is dus het begrip "underlying EPS", geen gerapporteerd IFRS-feit.
- **Onbruikbaar** [obs, pers]: `freeCashFlow` is in 2025 gelijk aan de operationele kasstroom (6.989); Ahold rapporteert € 2,6 mld. `propertyPlantAndEquipmentGross` is gelijk aan `...Net` (21.117). `Highlights.EBITDA` (5.388) wijkt af van `ebitda` (7.304) zonder periode of definitie. Deze velden worden niet als feit opgeslagen. AIMM leidt zelf af uit gerapporteerde feiten.
- **Historische open mapping, 2 november 2026** [obs]: D&A (3.586 tegenover 3.733), schuld met of zonder leases (`shortLongTermDebtTotal` 18.403 is groter dan de som van korte en lange schuld, 7.877; `netDebt` 14.856 = 18.403 − kas 3.547), capex (wel of niet immaterieel), leaseaflossingen (geen aparte post). Dit was de onderzoeksaanleiding, geen goedgekeurde definitie. De aanvulling hieronder corrigeert met name de veronderstelling dat korte plus lange schuld leases uitsluit.
- Ahold stuurt op underlying cijfers en een eigen vrije-kasstroomdefinitie [pers]. Gerapporteerd en underlying zijn verschillende begrippen, niet twee bronnen voor hetzelfde begrip.
- Tekenconventies verschillen per veld [obs]: `capitalExpenditures` en `dividendsPaid` zijn positief, `salePurchaseOfStock` en `netBorrowings` negatief. De tekenconventie hoort per begrip in de catalogus en de normalisatie zet alles om naar die conventie.
- Bruikbaar uit `aim_old`: een bronlocatie per waarde (JSON-pad plus fragment, `SourceLocator`) en "lege splitsingenlijst = geen splitsingen" [old]. Vervangen: "lege dividendenlijst = niet gevonden" [old]; een lege dividendenlijst bij een geldig verzoek betekent geen dividend (besluit Erwin, 12 december 2026, [bugfix](../.ai/bugfix/.archive/lege-dividendlijst/report.md)).
- Niet overnemen: `aim_old` gebruikte het dividendveld `value` als historisch dividend [old]. Voor wat een aandeel ontving is `unadjustedValue` het feit [doc]; bij Ahold wijkt `value` in 2016 af [obs]. Ook niet overnemen: de vaste set kolommen per jaar (één bron per rij) [old], waardoor een waarde geen eigen herkomst of revisie krijgt.

### Jaarverslagaansluiting 7 november 2026

**Status:** inhoudelijk onderzocht, met open bron- en acceptatievoorwaarden. De
oorspronkelijke EODHD-levering van 2 november is daadwerkelijk gelezen en ongewijzigd
gekopieerd; geen nieuwe leverancieraanroep, import of kosten. Het
[uitvoeringsverslag](../.ai/features/.archive/f2-7-jaarverslagaansluiting/implementation/report.md)
beschrijft de controles en beperkingen. De
[numerieke aansluiting](../artifacts/f2-7-jaarverslagaansluiting/reconciliation.md)
en [gestructureerde bewijsregels](../artifacts/f2-7-jaarverslagaansluiting/reconciliation.json)
staan buiten Git. Die bevatten de leverancierswaarden, volledige JSON-paden,
documentposten, fysieke/gedrukte pagina's, componenten en verschillen. Hieronder
staan uitsluitend mappingbesluiten en uit openbare jaarverslagen afgeleide bedragen.

**Bronnen en bereik.** Officiële hoofdstukken uit Annual Report 2025 (gepubliceerd
25 februari 2026) en Annual Report 2024 (26 februari 2025): Financial statements
en Performance review. Zie het [bronregister](../artifacts/f2-7-jaarverslagaansluiting/source-register.md).
Identiteit bevestigd: Koninklijke Ahold Delhaize N.V., AD.AS, NL0011794037; geen ADR.
Gerapporteerde geconsolideerde IFRS-EU-cijfers in miljoenen EUR. Boekjaar 2025 loopt
van 30 december 2024 tot en met 28 december 2025; 2024 van 1 januari tot en met
29 december 2024, beide 52 weken. Balansdatums zijn de genoemde einddatums.
De leverancierssleutels op 31 december zijn labels en worden expliciet gekoppeld
aan deze perioden. Publicatiedatum, kalenderlabel en ophaalmoment zijn geen balansdatum.

**Bronpakket.** Het onderzoek begon met web-extracties, omdat downloaden toen
mislukte. Op 7 november 2026 zijn de vier officiële hoofdstuk-PDF's alsnog lokaal
bewaard met SHA-256; zie het [bronregister](../artifacts/f2-7-jaarverslagaansluiting/source-register.md#pdf-originelen-7-november-2026-aanvulling).
Alle 101 gebruikte locaties staan met hetzelfde bedrag op de opgegeven fysieke en
gedrukte pagina. De complexe tabellen zijn ook visueel gecontroleerd. Daarbij is
één paginaverwijzing in Note 33 gecorrigeerd; geen bedrag of besluit wijzigde.
De server meldt voor de PDF's een wijzigingsdatum van 5 maart 2026, na publicatie;
de vastgelegde hash is daarom de bronrevisie. De onderstaande besluiten geven nog
geen algemene `document_confirmed`-vrijgave.

| Groep | Besluit voor 2025 en 2024 | Gevolg |
|---|---|---|
| D&A | `depreciationAndAmortization` **direct bruikbaar** voor 2025/2024: 2025 exact; 2024 met zichtbaar afrondingsverschil van 1 mln. Gepubliceerd Note 8-totaal blijft leidend | Exclusief bijzondere waardeverminderingen, inclusief gebruiksrechten en vastgoedbeleggingen. Geen algemene mapping van kasstroom-`depreciation` of `reconciledDepreciation`; geen automatische vrijgave zonder compleet bronpakket |
| Schuld met/zonder leases | **Bruikbaar na expliciete afleiding**: gepubliceerde bruto schuld minus totale leaseverplichtingen. `capitalLeaseObligations` sluit rechtstreeks aan; korte en lange schuld hebben verschillende lease-inhoud | Leases niet dubbel aftrekken. Schuld betreft boekwaarde van leningen, bankoverdrafts en kortlopende financiering; geen nettoschuld |
| Capex | `capitalExpenditures` **direct bruikbaar** als positieve bruto kas-capex voor deze twee jaren | Inclusief materiële en immateriële activa; exclusief overnames en niet-contante lease-toevoegingen; desinvesteringen niet salderen |
| Leasebetalingen | Betalingen inclusief rente: **documentbron**, de kasstroompost uit Note 28 voor beide jaren. Afzonderlijke hoofdsom: **onopgelost** in beide jaren | Na het besluit van 7 november is de gecombineerde post het verplichte begrip; hoofdsom is V*. Afzonderlijke betaalde leaserente ontbreekt in het gelezen bewijs |

**D&A.** Note 8 rapporteert 3.586 (2025) en 3.477 (2024). Notes 11–14 geven
respectievelijk afschrijvingen PPE 1.656/1.618, gebruiksrechten 1.378/1.311,
vastgoedbeleggingen 39/40 en amortisatie 513/509. Gebruiksrechten in
vastgoedbeleggingen zitten al in de laatste activacategorie en worden niet dubbel
geteld. De sommen zijn 3.586 en 3.478. Het verschil van 1 in 2024 past bij
afzonderlijk afgeronde componenten; het gepubliceerde totaal 3.477 blijft leidend.
Met netto impairments 147/229 wordt de kasstroomcorrectie 3.733/3.706.
De leveranciersvelden voor die correctie wisselen tussen de twee jaren van
inhoud; hun naam bewijst de definitie niet. De verklaring dat de leverancier zelf
de activanotatotalen optelt is slechts een mogelijke verklaring, geen bewezen
leveranciersmethodiek. De oorspronkelijke 2024-publicatie bevat dezelfde
D&A-, impairment- en kasstroomtotalen als de vergelijkende cijfers in 2025.

**Besluithistorie, 7 november 2026 — triage Claude-review op `6f5c8a2`.** Het
eerdere oordeel voor `depreciationAndAmortization` in 2024 was “documentbron nodig”.
Dat is aangescherpt naar “direct bruikbaar, afrondingsverschil zichtbaar”: de
onderzochte componenten ondersteunen dezelfde D&A-definitie als in 2025, en het
verschil van 1 ligt binnen de onderbouwde envelop van 2,5. Zoals bij schuld vormt
afronding geen zelfstandige reden om het leveranciersveld af te wijzen. De
leveranciersformule is daarmee niet bewezen; bronselectie houdt het gepubliceerde
totaal aan en overschrijft de leverancierswaarneming niet. De afwijzing van de
andere twee D&A-velden en alle bron- en acceptatievoorwaarden blijven staan.

**Schuld.** Langlopende leningen bedragen 4.577/5.175. Kortlopende leningen,
bankoverdrafts en overige kortlopende financiering bedragen samen
926 + 590 + 336 = 1.852 respectievelijk 630 + 1.962 + 295 = 2.887.
Kortlopende leases zijn 1.448/1.444; langlopende leases 10.526/10.809.
Totale leases zijn dus 11.974/12.253. Het gepubliceerde bruto-schuldtotaal
18.404/20.315 minus totale leases geeft **6.430/8.062** zonder leases.
De som van de afzonderlijk afgeronde niet-leasecomponenten geeft 6.429/8.062;
dit verschil blijft zichtbaar, zonder correctiepost. Alle componenten komen uit
Notes 22, 23 en 26; de totalen uit Note 33 en Performance review, Debt.
De gepubliceerde bruto schuld sluit derivaten, voorzieningen en overige financiële
verplichtingen buiten deze financieringsdefinitie uit. Cashpool-overdrafts blijven
bruto opgenomen; er wordt geen kas gesaldeerd. Netto schuld en een kasstand met een
andere restricted-cash-grondslag zijn geen vervanging voor deze aansluiting.

**Capex.** De documentbrug is 4.161 − 1.630 + 33 = **2.564** (2025) en
3.673 − 1.375 + 1 = **2.299** (2024): reguliere activatoevoegingen minus
gebruiksrechtenaanpassingen plus wijzigingen in te betalen investeringen en andere
niet-contante correcties. De immateriële toevoegingen 544/531 zijn in de basis
opgenomen; de brug bewijst dus meer dan alleen PPE. De kasstroompost is negatief,
de gekozen capexconventie positief. Desinvesteringen 82/250 leveren afzonderlijke
netto kas-capex 2.482/2.049; M&A-kasuitgaven 1.197/26 blijven apart. De
gedetailleerde activatoevoegingen, lease-aanpassingen en kasbrug staan in het dossier.
Er is geen afzonderlijke bewezen splitsing van de kasuitgaven tussen materieel en
immaterieel; voor het gevraagde totaal is die splitsing niet nodig.

**Leasehoofdsom.** De kasstroompost bedraagt 1.944/1.743, maar Note 28 verklaart
expliciet dat hierin zowel rente als hoofdsom zit. De schuldmutatietabel vermeldt
1.939/1.742 aan leasebetalingen en 465/422 aan renteaangroei. Renteaangroei is niet
zonder nader bewijs gelijk aan betaalde rente. Bovendien vermeldt 2025 een
netto kasuitgave van 4 voor initiële directe kosten en incentives; het resterende
verschil van 1 past binnen de afrondingsenvelop. Voor het verschil van 1 in 2024
is geen afzonderlijke verklaring bewezen; niet als incentive of correctie invullen.
Nieuwe leaseverplichtingen en wijzigingen zijn niet-contante mutaties, geen
aflossingen. Ook totale leasekasuitgaven uit Note 33 omvatten andere leasecategorieën.
Het leveranciersaggregaat `otherCashflowsFromFinancingActivities` bevat daarnaast
overige betaalde rente en andere financieringskasstromen. Geen van deze bedragen
krijgt de mapping leasehoofdsom. Nodig blijft een bron die de betaalde leaserente
of rechtstreeks de betaalde hoofdsom afzonderlijk bewijst; anders blijft de waarde
onbekend. Dit is geen oordeel over de beleggingskwaliteit van Ahold.

**Afbakening leasebetalingen, triage 7 november 2026.** De gecombineerde kasstroompost
1.944/1.743 betreft betalingen op leaseverplichtingen inclusief rente. Note 28
plaatst betaalde rente op leningen afzonderlijk in financieringskasstromen; de
post `Interest paid` (261/230) bevat dus niet nogmaals deze leaserente. Deze twee
kasstroomposten afzonderlijk aftrekken van de gerapporteerde operationele kasstroom
geeft op dit punt geen dubbeltelling. Dat bewijst geen algemeen vrije-kasstroommodel.
De ruimere `Total cash outflow for leases` uit Note 33 (2.001/1.808) omvat ook
kortlopende, laagwaardige en variabele leases die al in operationele kasstromen
zitten. Dat ruimere totaal daarnaast aftrekken zou die uitgaven dubbel tellen.

**Besluit Erwin, 7 november 2026.** Betalingen op leaseverplichtingen inclusief rente
zijn verplicht (V): de kasstroompost uit Note 28, 1.944/1.743. Afzonderlijke
leasehoofdsom blijft verplicht voor berekeningen die de splitsing nodig hebben (V*);
een ontbrekende hoofdsom blokkeert alleen die berekeningen. Het ruimere totaal van
alle leasekasuitgaven uit Note 33 wordt hiervoor niet gebruikt, om dubbeltelling met
de operationele kasstroom te voorkomen. Tot dit besluit was afzonderlijke hoofdsom V.

**Precisie en revisies.** Alle bewerkingen gebruiken `Decimal`, rechtstreeks uit
strings. Documentbedragen worden met 1.000.000 vermenigvuldigd; dat verhoogt de
weergaveprecisie niet. Note 2 meldt afronding op miljoenen. Voor de som van n
afgeronde posten tegenover één afzonderlijk afgerond totaal is de controle-envelop
(n + 1) × 0,5 miljoen. Dit is een conservatieve afrondingscontrole, geen bewijs van
de leveranciersformule of toestemming om definities te vermengen. Gelijke direct
overgenomen posten worden op het gepubliceerde bedrag vergeleken. Er is in de
onderzochte 2024-posten geen numerieke herwerking aangetroffen tussen de twee
verslagen. De 2024-herpresentatie van vergelijkende omzet betreft 2023 en verklaart
de hier gevonden D&A-verschillen niet. Niet onderzochte posten worden niet mee bevestigd.

**Gevolg voor de volgende bouwopdracht.** Leg de scope en tekenconventie per begrip
vast, scheid afschrijving van impairment en leasehoofdsom van gecombineerde
leasebetalingen, en gebruik de echte kalender. Bewaar documentafleidingen en
afrondingsverschillen als herleidbare waarnemingen. Neem geen impliciete leveranciers-
of jaargenerieke mapping op. Volg het leasebesluit: een verplicht begrip voor
betalingen op leaseverplichtingen inclusief rente, en `leaseaflossingen` als
V*-hoofdsom. Dat vraagt een nieuwe catalogusversie. Cataloguscode, normalisatie en
snapshots zijn hier niet gewijzigd. Andere jaren, kwartalen en ondernemingen blijven onbevestigd;
`E→D` en de eis `document_confirmed` blijven gelden. De open bronvoorwaarden en
de twee voorbereide eigenaarcontroles staan in het uitvoeringsverslag.

### Datatypes en precisie

- Bedragen in de overzichten komen als string [obs]. Meestal met `.00`, maar `capitalExpenditures` zonder decimalen. Parse direct naar een decimaal type, nooit via float; accepteer beide notaties.
- `Highlights`, koersen en EPS zijn JSON-getallen. De leverancier stuurt daarin al float-ruis (`58.784000000000006`) [obs]. Decimaal parsen bewaart de ruwe tekst, maar maakt de waarde niet exacter. Zulke velden zijn hooguit informatief.
- `aim_old` gebruikte PHP-floats en `DECIMAL(20,2)` [old]. Bedragen in volle euro's passen daarin. Koersen hebben 2–4 decimalen (`adjusted_close` 19,2959), dividenden tot 5 (1,21411), splitsingen 6 [obs]. Besloten: één decimale kolom zonder vaste schaal (besluit 4).
- Aandelenaantallen in `outstandingShares` zijn afgerond op hele miljoenen [obs]. Voor exacte standen is het document de bron; `SharesStats` is exact maar heeft geen datum.
- Hercontrole voor AD.AS op 19 november 2026: de EODHD-kwartaalstanden van 893 mln
  (2025-12-31) en 881 mln (2026-09-30) wijken meer dan 0,5% af van respectievelijk
  886.877.259 en 865.173.863 in de Ahold-berichten voor
  [Q4 2025](https://media.aholddelhaize.com/media/bdsnpbxm/ahold-delhaize-q4-2025-summary-report.pdf)
  en [Q3 2026](https://media.aholddelhaize.com/media/voehurnq/ahold-delhaize-q3-2026-interim-report.pdf).
  Ook `Balance_Sheet.quarterly.commonStockSharesOutstanding` bij EODHD geeft 893 mln
  en 881 mln. Op besluit van Erwin vult de EODHD-kwartaalstand de peildatum toch aan, zonder
  marge en gedateerd op de kwartaaldatum die EODHD noemt
  ([ahold-aanvullen, resultaat 2](../.ai/features/.archive/ahold-aanvullen/spec.md)).
- Datums zijn `YYYY-MM-DD` zonder tijdzone. Een datum blijft een datum.

### Eenheden en valuta

- Bedragen in volle euro's [obs]. Bijlage A rekent in miljoenen gedeeld door miljoenen aandelen. Voorstel: opslaan in volle eenheden met expliciete eenheid en valuta; schaal pas om aan de rekengrens, aan beide kanten gelijk.
- Alles van Ahold is EUR [obs]: `currency_symbol`, `CurrencyCode`, symbollijst en alle 20 dividenden. Koersen hebben geen valutaveld en `Earnings` heeft `currency: null` [obs]. Elke waarneming legt haar valuta vast; financiële bedragen van EODHD gebruiken de valuta van hun rij. Een rij zonder valuta levert geen bedrag. `aim_old` viel stil terug op `USD` [old]; niet overnemen.
- De pence/pond-valkuil van de LSE [doc] laat zien waarom een valutacontrole per waarneming nodig is.
- Percentages worden intern fracties (A.2). `PercentInstitutions` (58,78) is een percentage, `DividendYield` (0,0381) een fractie [obs]: de eenheid wordt per veld vastgelegd, niet per leverancier.

#### Besluit valuta (Erwin, 4 december 2026)

Valuta is een gegeven van elke waarde, geen vaste instelling. Aanleiding: Shell rapporteert in USD en
noteert in Amsterdam in EUR; met vast EUR telde geen enkele verplichte waarde. Uitvoering:
[spec 11](../.ai/features/.archive/11-valuta-als-gegeven/spec.md).

| Valuta | Hoort bij | Bron | Geldt voor |
|---|---|---|---|
| Rapportagevaluta | onderneming, per boekjaar | ESEF-filing of, voor een EODHD-boekjaar, de eigen EODHD-rij | wat een jaarcijfer is |
| Rekenvaluta | dossier, vastgelegd in het snapshot | valuta van balanstotaal en jaarresultaat van het nieuwste boekjaar tot en met de peildatum, uit ESEF (geconsolideerd en zonder dimensies) of uit de twee EODHD-jaarrijen die het boekjaar bepalen. EODHD bepaalt een boekjaar zonder ESEF of meer dan 7 dagen na het nieuwste ESEF-jaareinde. Ongelijke valuta of ontbrekend bewijs geeft onbekend | ondernemingsbedragen, marktbegrippen, analyse en rapport |
| Noteringsvaluta | notering, met koerseenheid (pence) | de notering | koersen |

1. Elke waarde draagt haar valuta (zie boven); er is geen standaardvaluta.
2. Een ondernemingsbedrag in een andere valuta dan de rekenvaluta telt niet; is de rekenvaluta onbekend, dan telt
   geen bedrag. Bevestiging meldt het en de combinatie valt terug op een bron in de rekenvaluta, of meldt wat ontbreekt.
   Bij een rekenvaluta uit EODHD houdt een aanwezige ESEF-waarde voorrang boven EODHD.
3. Alleen koersen worden omgerekend; een dividend alleen voor het rendement op P0, met exact de wisselkoers van P0.
   Een koers wordt koers × koerseenheid × wisselkoers van haar handelsdag (EODHD
   `{noteringsvaluta}{rekenvaluta}.FOREX`, uit het snapshot). Een dividend in een subeenheid (`GBX`, `GBp`,
   `ZAc`) wordt bij normalisatie hoofdvaluta × 0,01; verder houdt het zijn valuta.
   Jaarcijfers worden niet omgerekend.
4. Rente, ERP en indexrendement gelden per rekenvaluta en worden gedeeld door ondernemingen met dezelfde rekenvaluta.
5. De analyse rekent alleen in de rekenvaluta; de herkomst noemt oorspronkelijke koers, valuta en wisselkoers.

Zo vallen ook meerdere noteringen (elk een eigen wisselkoers) en segment- of documentcijfers in een andere valuta
(melding, telt niet) onder dezelfde regels. Een onderneming die van rapportagevaluta wisselt, laat de oude jaren als
gat zien; omrekenen met jaargemiddelde koersen is een later catalogusbegrip, alleen als dat gat een analyse blokkeert.

### Boekjaren en verslagperioden

- **Belangrijkste risico, bevestigd.** Ahold werkt met boekjaren van 52/53 weken. 2026 is een jaar van 53 weken [pers]. De oude `filing_date`-waarden tonen de echte einddatums: boekjaar 2020 eindigde op 3 januari 2021, 2015 op 3 januari 2016, 2019 op 29 december 2019 [obs].
- ESEF geeft de werkelijke periodes. Bij afwijkende filings over hetzelfde jaar telt de nieuwste en noemt de bron de afwijking. EODHD geeft kalenderdatums (`2025-12-31`, `2026-06-30`). Een jaarsleutel van EODHD komt in aanmerking als `totalAssets` en `netIncome` er beide een waarde en rijvaluta hebben. Zonder ESEF-boekjaar tellen de nieuwste vijf van die sleutels, met dezelfde grens (`_REPORT_YEARS`) als bij ESEF-filings. De grens geldt na het afleiden van de periodes en labels. Met ESEF tellen alle sleutels die meer dan 7 dagen na het nieuwste ESEF-jaareinde liggen. Het EODHD-boekjaar begint direct na het vorige boekjaar. Zonder vorig jaareinde begint het de dag na dezelfde datum een jaar eerder. Bij een dubbel label krijgt het EODHD-boekjaar het vorige label plus één. De bron noemt EODHD en de jaarsleutel. Voor een bestaand ESEF-boekjaar koppelt EODHD een eenduidige sleutel binnen 7 dagen aan de periode voor de bevestiging.
- `aim_old` leidde boekjaar en kwartaal af uit kalenderjaar en -maand [old]. Voor Ahold wordt boekjaar 2020 dan 2021. Niet overnemen.
- **Kwartalen zijn niet overal betrouwbaar** [obs]. De vier kwartalen tellen exact op tot het jaar voor omzet 2022–2025 (2021: 1 mln verschil). Maar: 2019 telt op tot 68.152 tegenover 66.260 voor het jaar. In 2019 verschuift `filing_date` een kwartaal ten opzichte van de sleutel (`2019-06-30` → `2019-09-29`). Q2 en Q3 2020 hebben precies dezelfde omzet (17.826), net als Q4 2024 en Q1 2025 (23.276). Bij capex 2025 staan twee kwartalen op `"0"`, terwijl het jaar 2.564 is. Betaald dividend 2023 telt per kwartaal op tot 1.618, tegenover 1.044 voor het jaar.
- Gevolg: sinds kalender-weg (1 december 2026) vraagt de catalogus geen kwartalen en koppelen EODHD-kwartaalwaarden niet. Jaarsom en kwartaalcontrole R3 zijn vervallen. Of Q4 gerapporteerd of afgeleid is (jaar min negen maanden), is uit de levering niet vast te stellen.
- `outstandingShares` en `Earnings::Annual` gebruiken kalenderlabels en bevatten het lopende jaar (`"2026"`, `2026-09-30`) alsof het een afgesloten periode is [obs]. Niet als boekjaarwaarde gebruiken.
- Voorstel: een eigen verslagperiode per onderneming met boekjaarlabel, soort, begin, einde en aantal weken. TTM en "kwartaal maal vier" zijn afgeleide waarden (A.2).

### Ontbrekende waarden

- Leeg komt binnen als `null`, maar ook als `"0.00"` of `"0"` [obs]. Sinds 2021: `minorityInterest` 23 keer `"0.00"`, capex twee kwartalen `"0"`, dividend en investeringen enkele keren `"0.00"`. Een nul van EODHD telt voor een verplicht begrip daarom pas na bevestiging met een document of een aansluitcontrole. Anders is de status "ongeldig", niet "beschikbaar".
- `recordDate` is bij Ahold altijd leeg; `declarationDate` is gevuld maar onjuist [obs]. Een gevuld veld is dus geen bewijs van juistheid.
- `aim_old` sloeg onleesbare datums en waarden zonder melding over [old]. Voor AIMM: ontbrekend is geen nul (MVP). Een onleesbare waarde is een validatiefout met bronlocatie.
- Een lege dividendlijst kan een verkeerde `from`-datum betekenen [doc]. Valideer de parameters vóór de aanvraag.

### Herkomst en revisies

- EODHD levert geen as-reported-versies; `UpdatedAt` geldt voor het hele record (`2026-11-01`) [obs]. De verschillen in 2019–2020 passen bij latere herwerkingen of fouten, maar dat is uit de levering niet te onderscheiden. AIMM herkent revisies zelf: payloadhash als eerste filter, daarna per begrip en periode de genormaliseerde waarde vergelijken met de vorige revisie (techstack).
- `filing_date` is geen publicatiemoment [obs]. `Earnings::History.reportDate` lijkt dat wel te zijn: Q4 2025 → 11 februari 2026, de datum van het persbericht [obs, pers]. Opslaan als leveranciersclaim over het publicatiemoment; niets aanvullen met ophaaltijd of periode-einde (MVP). Een `reportDate` in de toekomst (4 november 2026) is een aangekondigde datum, geen publicatie.
- `aim_old` had `version` en een veranderlijke vlag `is_current` per jaarrij [old]. Revisies zijn bruikbaar; de actueel-vlag niet: de keuze hoort in het snapshot.
- Bruikbaar uit `aim_old`: herkomsteisen per verzamelmethode (`CollectionMethod`) en het vastleggen van een valutaomrekening met koers, datum en bron (`FxConversion`) [old].

## 4. Voorgestelde eigen getypeerde structuur

Tekst, geen code. Alle namen zijn voorlopig. Eigenaar is Evidence. Het
Securities-model mag na deze validatie worden vervangen
([implementatieplan](aimm_implementation_plan.md#eerste-gebruikscontract)).

1. **Onderneming, effect, notering.** De drie lagen van Securities blijven. Erbij
   komen: ISIN en aandelenklasse op het effect; beurs (bij voorkeur als MIC), ticker,
   noteringsvaluta en koerseenheid op de notering. Een effect kan meerdere noteringen
   hebben (Amsterdam, Brussel). De huidige unieke koppeling tussen notering en effect
   vervalt dus. Een ADR is een eigen effect met een verhouding naar het gewone aandeel.
2. **Leveranciersidentifier.** Leverancier, code (`AD.AS`), gekoppelde notering en
   geldigheidsperiode. Een ticker alleen is geen identiteit (MVP).
3. **Import.** Leverancier, dataset, endpointversie (`v1.1`), parameters zonder
   geheimen, periodebereik, ophaaltijd, HTTP-status, aantal requests en calls,
   uitkomst en foutstatus.
4. **Ruwe levering.** De payload in JSONB met inhoudshash en een verwijzing naar de
   import. Een gelijke hash maakt geen nieuwe feiten; dan wordt alleen de controle
   geregistreerd (techstack).
5. **Verslagperiode.** Onderneming, boekjaarlabel, soort (jaar, kwartaal, halfjaar,
   cumulatief), begin, einde, aantal weken en de bron. Een standmoment (balansultimo,
   peildatum) is een datum, geen periode. Sinds kalender-weg (1 december 2026) slaat
   Evidence geen kalender op. De actuele ESEF-filings bepalen de periodes, aangevuld met
   EODHD-jaareinden volgens §Boekjaren en verslagperioden. Kwartalen worden alleen ter plekke berekend.
6. **Begrip.** Eén catalogus, gevuld uit de lijst in deel 2: sleutel, definitie,
   soort (stroom over een periode, stand op een datum, per aandeel, aantal,
   verhouding), eenheidstype, toegestaan teken en tekenconventie, verwachte bron,
   verplichting en periode-eis. Deze catalogus is de enige veldcatalogus (MVP).
7. **Waarneming.** Begrip, onderwerp (onderneming of notering), verslagperiode óf
   datum, decimale waarde, eenheid, valuta, grondslag (gerapporteerd, underlying,
   door de leverancier afgeleid, managementverwachting, consensus, eigen schatting),
   consolidatiekring (groep of segment), bron (import + JSON-pad, document + pagina of
   passage, of handmatig + reden), publicatiemoment, beschikbaarheidsmoment,
   ophaalmoment (elk afzonderlijk leeg toegestaan), bronrevisie, normalisatieversie,
   vorige revisie, en bij een correctie de betwiste waarneming. Een eventuele
   valutaomrekening heeft oorspronkelijke waarde, koers, koersdatum en bron. Sinds F2.9
   slaat Evidence handmatige waarnemingen met documentvindplaats op
   (`evidence.manual_observations`): per onderneming begrip, periode uit de kalender,
   waarde, eenheid (`bedrag` of `aantal`), valuta, document en pagina of passage, reden,
   vastlegmoment en bij een correctie de betwiste waarde met haar vindplaats; intrekken
   legt reden en moment vast en wist niets.
8. **Koerswaarneming.** Notering, handelsdag, slotkoers zoals verhandeld,
   aangepaste slotkoers en volume, valuta van de notering, import. Apart van
   Waarneming vanwege volume en vorm.
9. **Kapitaalhandeling.** Dividend (ex-, registratie-, betaal- en
   aankondigingsdatum, onaangepast bedrag, valuta, soort) en splitsing (teller en
   noemer als decimalen, datum), elk met import.
10. **Snapshot.** Onderneming, peildatum, de getelde waarde per begrip en periode, de
    uitkomst van de volledigheidscontrole en het moment van publicatie. Vast na publicatie.
    Een snapshot (`evidence.snapshots`) bewaart de opgenomen waarden zelf met herkomst
    (`bevestigd` met de bronwaarden die de waarde dragen, of `afgeleid`) en is alleen
    toevoegen. Sinds besluit D2 kiest niemand: een nieuw snapshot neemt per combinatie de
    waarde volgens de bronvolgorde op. Keuzes (`evidence.choices`) zijn met migratie 0050
    verwijderd; een snapshot van daarvoor houdt zijn waarde met herkomst `keuze`, keuze-ID
    en reden. `document_confirmed`
    is alleen waar als een actieve documentwaarde de waarde draagt. Het snapshot bewaart
    de bronregel en de uitkomst van de rekencontrole per filing en jaarperiode
    (`Revenue − CostOfSales = GrossProfit`, met bronpaden, verschil, tolerantie en reden)
    als extra sleutel in de volledigheids-JSON; de vingerafdruk telt die en de
    volledigheidsuitkomst mee. Oude snapshots worden niet herberekend of gemigreerd.

**Besluiten**

1. Underlying en gerapporteerd worden aparte begrippen.
2. Een segment wordt een consolidatiekring op de Waarneming.
3. Kwartalen worden opgeslagen zoals gerapporteerd; het losse kwartaal wordt afgeleid.
4. Eén decimale kolom zonder vaste schaal (`NUMERIC`).
5. De catalogus staat in code: [`backend/src/aimm/evidence/catalog.py`](../backend/src/aimm/evidence/catalog.py).
6. De variabele heet `EODHD_API_KEY`.
7. Guidance wordt per publicatie een nieuwe Waarneming.
8. **Bevestiging per EODHD-waarde** (besluit Erwin, 8 november 2026; afgebakend op
   11 november na de strategische intake; *vervangen door besluit D2*). Een EODHD-bedrag
   telt pas als voor dat begrip en die periode een aansluiting is vastgelegd:
   document, pagina of passage, en waarde. Bron E voor bedragen vervalt; zo'n begrip
   wordt E→D. Een aansluiting van één jaar ("E ✓") bewijst geen andere perioden.
   Aanleiding: drie gevallen waarin een leveranciersveld per begrip werd vertrouwd en
   afweek van het jaarverslag: `incomeBeforeTax` (definitie, 2025/2024), `cash`
   (definitie wisselt, 2024) en `totalRevenue` 2024 (89.357 tegenover 89.356 mln; de
   leveranciersbrutomarge 23.805 volgt uit 89.356). F2.9 bouwt de bevestiging met
   vindplaats; de catalogus volgt dan. Tot die tijd kiest niets een waarneming, dus
   telt geen onbevestigde leverancierswaarde mee. Voor ESEF geldt de uitzondering
   van besluit 9; deze aanscherping is nog te implementeren.
9. **ESEF als primaire bron voor jaarcijfers** (besluit Erwin, 8 november 2026;
   aangescherpt na de strategische intake van 11 november 2026). Voor
   jaarcijfers uit de primaire overzichten is het gedeponeerde ESEF-jaarverslag
   (inline XBRL, IFRS-taxonomie) de primaire bron; voor een Amerikaans effect de
   XBRL-gegevens van de SEC. EODHD blijft de bron voor koersen, dividenden en
   splitsingen, en dient met bevestiging (besluit 8) voor kwartalen en voor historie
   zonder ESEF (vóór boekjaar 2021). Wat ESEF niet tagt (toelichtingen, underlying,
   segmenten), komt uit de documentpassages (F2.8).

   **Bronregel voor nieuwe snapshots, nog te implementeren:** een geldige ESEF-jaarwaarde
   telt zonder handmatige waarneming of keuze. ESEF krijgt voorrang boven EODHD; hun
   onderlinge verschil is informatief. Een onverklaard verschil met een actieve
   documentwaarde blijft een conflict. Zonder afhandeling blokkeert dat alleen de
   betreffende combinatie, niet het maken van het hele snapshot. Een bestaande keuze
   blijft gelden boven automatische selectie; de waarde, reden en herkomst veranderen niet.

   Inhoudelijke controles toetsen de opgeslagen brongegevens. Een mislukte controle
   blokkeert alleen betrokken combinaties en daarvan afhankelijke berekeningen. Een
   actieve, geldige documentwaarde gelijk aan eenduidig ESEF, of een expliciet gekozen
   documentcorrectie, maakt die combinatie bruikbaar, ook als de controle op ESEF faalt;
   de bevinding blijft bewaard. Ontbrekende
   controles bewijzen op zichzelf geen fout. Een bronconflict wordt niet door een
   informatief EODHD-verschil opgeheven. Gelijke bronwaarden behouden de status
   `bevestigd`; bruikbaar ESEF zonder gelijke tweede bron krijgt `leidend`.
   De beperkte uitwerking staat in de [spec ESEF leidend](../.ai/features/.archive/esef-leidend/spec.md).
   Bestaande snapshots worden niet herberekend.

   **Bronregel `esef-leidend-2`** (besluit Erwin, 15 november 2026): `leidend` betekent
   één bronsoort die automatisch telt, zonder keuze. Bij een herpresentatie binnen ESEF
   telt de filing over de laatste verslagperiode (het periode-einde van de rapportage); een
   melding noemt elke filing met haar waarde en welke telt. Per periode-einde telt de
   laatst geregistreerde filing (de selectie van `reports()`). Een afwijkende actieve
   documentwaarde blijft een conflict. Een controleblokkade geldt alleen als de controle van
   de getelde filing faalt. Een EODHD-jaarwaarde zonder ESEF- en
   documentwaarde is `leidend` en telt automatisch, bij een boekjaar (stroom) of op een
   boekjaareinde (stand); een EODHD-kwartaalwaarde blijft `één bron`. Een bestaand
   snapshot behoudt zijn eigen bronregel. Documentextractie en kalenderautomatisering
   zijn hiermee niet opgedragen; de bronregel voor automatische documentextractie blijft open.

   *Vervallen sinds kalender-weg (1 december 2026): de catalogus vraagt geen kwartalen, dus
   gelden de jaarsom en de afgeleide nul hieronder niet meer. Bestaande snapshots behouden
   hun bronregel.*

   **Bronregel `esef-leidend-3`** (besluit Erwin, 15 november 2026; spec "Kwartalen:
   voorstel in de kalender en tellen via de jaarsom"): een kwartaalstroom met
   alleen een EODHD-waarde in een afgesloten boekjaar is `leidend` en telt in een nieuw
   snapshot (de jaarsom), als (1) het boekjaar een jaarwaarde heeft die in een nieuw
   snapshot telt, gedragen door een ESEF- of documentwaarde of een keuze voor zo'n waarde;
   (2) elk van de vier kwartalen alleen een bruikbare EODHD-waarde heeft (geen actuele of
   bewaarde keuze, geen tweede bron, geen conflict; anders blijven alle vier zoals ze waren),
   zonder twee gelijke onder die vier; en (3) hun som binnen de **marge** ligt van die
   jaarwaarde. De marge is de som van de halve afrondingseenheden van de vijf getallen: een
   ESEF-waarde 0,5·10^(−decimals), zonder `decimals` nul; een EODHD-waarde 0,5·10⁶; een
   document- of handmatige waarde nul. Een verschil gelijk aan de marge sluit aan. Is de
   marge niet te berekenen (bijvoorbeeld `decimals` −1000001), dan geldt de jaarsom niet en
   geeft R3 een conflict met reden. De melding noemt som,
   jaarwaarde, verschil en marge, en zegt dat de jaarsom het totaal bewijst, niet elk
   kwartaal: twee tegengestelde fouten of verwisselde kwartalen binnen een boekjaar blijven
   onopgemerkt (restrisico, door Erwin aanvaard). In alle andere gevallen blijft een
   kwartaal met één bron `één bron`. De kwartaalcontrole R3 (deel 5) gebruikt dezelfde marge.
   De kwartalen zelf stelt de kalender voor uit het bevestigde boekjaar: begint dat op de
   eerste en eindigt het op de laatste dag van een maand, dan kwartalen van drie maanden;
   anders Q1–Q3 elk 13 weken en Q4 de rest. Een kwartaal komt pas in de kalender na
   bevestiging. Een bestaand snapshot behoudt zijn bronregel.

   **Bronregel `esef-leidend-4`** (besluit Erwin, 16 november 2026; spec "Nulkwartalen"):
   breidt de jaarsom uit voor een begrip met teken `niet-negatief`. Heeft in een afgesloten
   boekjaar met een jaaranker als onder (1) elk kwartaal óf alleen een bruikbare
   EODHD-waarde, óf helemaal geen waarde (geen keuze, geen tweede bron, geen conflict), en
   heeft minstens één kwartaal geen waarde, dan geldt: ligt de som van de aanwezige
   EODHD-waarden binnen de marge van het jaaranker (dezelfde marge, met alleen de aanwezige
   kwartalen; zonder aanwezige kwartalen is de som nul), dan zijn de aanwezige kwartalen
   `leidend` en is elk kwartaal zonder waarde **`afgeleid`** met waarde nul. Twee gelijke
   aanwezige kwartalen blokkeren dan niet. Omdat het begrip niet negatief kan zijn, is een
   ontbrekend kwartaal hoogstens de marge, dus nul binnen de afronding; bij een vrij teken
   kan "som nul" ook +x en −x zijn, en daar geldt de afleiding niet. Een nieuw snapshot neemt
   een afgeleide nul op met herkomst `afgeleid` en als bronnen het jaaranker en de aanwezige
   EODHD-kwartalen; R3 telt haar als nul. De melding noemt jaaranker, som, verschil en marge,
   en dat de ontbrekende kwartalen daaruit nul volgen. In alle andere gevallen geldt
   `esef-leidend-3`; een actuele keuze gaat altijd voor. Een bestaand snapshot behoudt zijn
   bronregel.

   **Besluit D2: bronvolgorde zonder keuzes** (besluit Erwin, 11 december 2026; spec
   [bronvolgorde zonder keuzes](../.ai/features/.archive/04-bronvolgorde-zonder-keuzes/spec.md);
   bronregel `bronvolgorde-d2`). Per begrip en periode telt de eerste geldige waarde in de
   vaste volgorde **ESEF > SEC > document > EODHD**; geldig is zoals de
   volledigheidscontrole toetst (eenheid, valuta, teken, leveranciersnul). Een correctie
   (handmatige waarneming die een waarde betwist) neemt de plaats in van de ESEF-, SEC- of
   EODHD-waarde die zij betwist. Binnen één bron telt de filing of het document over de
   laatste verslagperiode; de verslagperiode van een document is het laatste periode-einde
   van zijn actieve cijfers. Een documentwaarde en een gestructureerde waarde over een
   periode die hooguit 0,5% afwijken, bevestigen elkaar (`esef-leidend-7`). Elk ander
   verschil met een andere bronwaarde, één bron bij een
   kwartaal, een EODHD-bedrag zonder document en een mislukte filingtoets worden een
   melding met bronnen en waarden; niets blokkeert en niets wacht op een keuze. Een
   tekstbegrip telt het laatste document met een geldig citaat; een nieuwer bericht zonder
   vooruitblik verandert dat niet. Dit vervangt besluit 8, de keuze en de controleblokkade
   van besluit 9 en `esef-leidend-2`; bestaande snapshots blijven ongewijzigd. Goed genoeg:
   een definitieverschil tussen bronnen verandert het kwaliteits- of prijsoordeel niet.

   **Historische grondslag:** vóór deze aanscherping telde ESEF pas bij twee gelijke
   bronsoorten en was ieder bronverschil een conflict. De betekenis van een tag blijft
   per begrip een mappingbesluit:
   Ahold zet capex inclusief immateriële activa onder een tag voor materiële vaste activa.
   Grondslag: de [ESEF-proef van 8 november](../artifacts/esef-proef/verslag.md). Ahold
   heeft vijf foutvrije ESEF-filings op `filings.xbrl.org` (boekjaar 2021–2025), met de
   echte einddatums van de boekjaren. De filing over 2025 tagt 20 van 24 vergeleken
   begrippen. Alle 2025-waarden zijn gelijk aan EODHD. Voor 2024 wijkt EODHD vier keer af
   en ESEF geen keer van het jaarverslag: netto-omzet (89.357 tegenover 89.356),
   liquide middelen (6.169 tegenover 6.157), kortlopende beleggingen (40 tegenover 323)
   en handelsvorderingen (2.946 tegenover 2.721 mln). ESEF levert ook wat EODHD mist:
   resultaat vóór belasting, leasebetalingen en leaserente apart. Niet getagd zijn D&A
   zonder impairments, mutatie werkkapitaal, leaseverplichtingen en uitstaande aandelen.

**Open voorwaarde**

De [jaarverslagaansluiting](#jaarverslagaansluiting-7-november-2026) is op
7 november 2026 onderzocht voor uitsluitend 2025/2024. **De voorwaarde is vervuld
voor 2025/2024:** het PDF-bronpakket met hashes en de visuele controle zijn afgerond,
en Erwin heeft op 7 november beide eigenaarcontroles akkoord bevonden. Alle vier groepen hebben een inhoudelijk onderbouwde bronroute, zonder
algemene vrijgave. Voor leases is dat de gecombineerde betaling inclusief rente,
volgens het besluit van 7 november. Afzonderlijke hoofdsom is V* en blijft
onopgelost; zij blokkeert deze voorwaarde niet. Zie de
[specificatie](../.ai/features/.archive/f2-7-jaarverslagaansluiting/spec.md) en het
[uitvoeringsverslag](../.ai/features/.archive/f2-7-jaarverslagaansluiting/implementation/report.md).
De vijfjaars- en achtkwartaaldekking en volledige F2.7-acceptatie blijven open.

## 5. Volledigheidscontrole (F2.7)

De controle leest de begrippen uit de ene catalogus (deel 4, punt 6). Er is geen
eigen lijst. Per snapshot:

1. Vouw elk begrip uit tot de vereiste combinaties van begrip en periode of datum,
   met de periode-eis uit de catalogus en de boekjaren uit ESEF en EODHD.
   Voorbeeld: omzet over vijf boekjaren is vijf jaarperioden.
2. Geef elke combinatie één status: **beschikbaar** (precies één geldige opgenomen
   waarneming met de juiste eenheid en valuta), **ontbrekend** (geen waarneming),
   **conflicterend** (meerdere opgenomen waarnemingen), **ongeldig** (waarneming aanwezig maar eenheid, valuta of
   periode klopt niet). Onbekend blijft onbekend: geen nul en geen benadering.
3. Vat samen per begrip en per verplichting. Een snapshot is volledig zodra alle
   verplichte combinaties beschikbaar zijn. De controle toont ook
   de dekking van aanvullende combinaties.
4. Bewaar de uitkomst bij het snapshot, met de catalogusversie. Sinds F2.9 staat die in
   `evidence.snapshots` (kolom `completeness`, met `catalog_version` en `outcome`); de
   opgenomen waarden gaan als gekozen waarnemingen de controle in. EODHD vult boekjaren
   aan zonder ESEF of meer dan 7 dagen na het nieuwste ESEF-jaareinde, volgens
   [Boekjaren en verslagperioden](#boekjaren-en-verslagperioden). Een vereist boekjaar
   waarvoor beide bronnen ontbreken, blijft een tekort.
5. Sinds besluit D2 (deel 4) neemt het snapshot per combinatie de waarde volgens de
   bronvolgorde op; een verschil of mislukte rekencontrole is een melding, geen status. Een
   gerapporteerde ESEF-nul is geen leveranciersnul; een EODHD-nul zonder andere bron blijft
   **ongeldig**. Jaarsom, afgeleide nul en R3
   (`esef-leidend-3` tot en met `-6`) zijn sinds kalender-weg vervallen: er zijn geen
   vereiste kwartalen meer. Het snapshot mag onvolledig blijven; een blokkade houdt nooit het hele
   snapshot tegen.

Toets voor F2.7 ([plan van aanpak](aimm_plan_van_aanpak.md)): een volledig
Ahold-testsnapshot geeft alleen "beschikbaar" voor V. Een bewust onvolledig snapshot
mist bijvoorbeeld de capex van één boekjaar en heeft een conflicterende
aandelenstand (leverancier tegenover handmatig). De controle vindt precies die lacune
en dat conflict en vult niets in. De testsnapshots zijn synthetisch of fixture, geen
echte leveranciersdata in Git.

## 6. Eis voor F2.4/F2.8: brontype en spreker

Niet bouwen in deze stap; vastleggen als eis voor de documentopslag en de
tekstontsluiting. Stand: het brontype is gebouwd in F2.8 brontype
([verslag](../.ai/features/.archive/f2-8-brontype/implementation/report.md)); de spreker nog
niet, want er bestaan nog geen passages.

- Elk document krijgt precies één **brontype** uit een vaste lijst: `jaarverslag`,
  `kwartaalbericht`, `transcript`, `presentatie`, `toezichthouder`, `statistiek`,
  `overig`. Het type is verplicht bij opslag. De lijst wordt alleen met een besluit
  uitgebreid; `overig` vraagt een korte omschrijving.
- Bij `transcript` krijgt elke passage een **spreker**: naam, functie en organisatie
  zoals in het transcript, met "onbekend" als het transcript dat niet geeft. Een
  vraag van een analist en een antwoord van het management blijven zo te
  onderscheiden (MVP: bronuitspraak tegenover eigen gevolgtrekking;
  managementuitspraken herkenbaar als zodanig).
- Brontype en spreker horen bij de bronrevisie en de passage. Ze bepalen de
  grondslag van een waarneming die eruit wordt afgeleid: guidance uit een
  presentatie of transcript is een managementverwachting en geen gerapporteerd feit.
