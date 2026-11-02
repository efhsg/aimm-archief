# AIMM — Canonical-validatie en minimale Ahold-gegevenslijst

**Datum:** 2 november 2026

**Status:** analyse voor de twee fase-2-punten in de [todo](aimm_todo.md) over de
canonical-validatie en de minimale Ahold-gegevenslijst. Nog niet beoordeeld; niets
afgevinkt. Dit document is de onderbouwing en het voorstel, geen code. Het
[MVP](aimm_mvp.md#minimale-datadekking-en-handmatige-aanvullingen) blijft eigenaar
van het contract. De [techstack](aimm_techstack.md#leveranciersimport-en-lokale-opslag)
blijft eigenaar van import en opslag. Fase 3 bevestigt de lijst tegen de dan
geharmoniseerde methode.

**Belangrijkste beperking:** er zijn **geen echte EODHD-aanvragen gedaan (0)**. De
opdracht noemde de plek van de sleutel niet (`<PAD>`). In deze runner stond geen
EODHD-variabele in de omgeving en geen EODHD-sleutel in `.env`. Deel 1 is daarom
niet met Ahold-data getoetst. Wat hieronder over EODHD staat, komt uit de openbare
EODHD-documentatie (opgehaald op 2 november 2026; kopie in
`artifacts/eodhd-validatie/docs/`, niet in Git) en uit de code van `aim_old`. Alles wat
alleen met een echte Ahold-levering vast te stellen is, staat als **te verifiëren**.

De gevraagde skillreferenties (`eodhd.md`, `rekenprotocol.md`,
`financiele-gevallen.md` van `aandeel` 3.57.2) staan niet in deze runner:
`~/.codex/skills/` is leeg en een zoektocht over het bestandssysteem vond ze niet.
Ze zijn dus niet gebruikt.

## 1. EODHD-dekking voor Ahold Delhaize

### Uitgevoerd

| Onderdeel | Uitkomst |
|---|---|
| Echte API-aanvragen | **0**; sleutel niet beschikbaar |
| Ruwe antwoorden in `artifacts/eodhd-validatie/` | Geen. Alleen documentatiepagina's in `docs/` (fundamentals, EOD, dividenden/splitsingen, limieten) |
| `aim_old` | Gebruikte EODHD alleen voor dividenden en splitsingen. De fixtures zijn van een Amerikaans aandeel (USD, splitsingen 2/1, 7/1, 4/1), niet van Ahold |

### Geplande begrensde aanvragen (uit te voeren zodra de sleutel er is)

| # | Aanvraag | Kosten volgens documentatie | Doel |
|---|---|---|---|
| 0 | `GET /api/user` | 0 calls | Plan en resterend dagbudget; toont of fundamentals in het abonnement zitten |
| 1 | `GET /api/exchange-symbol-list/AS?fmt=json` | 1 call | Code, ISIN en valuta van Ahold op Euronext Amsterdam vaststellen zonder te gokken (een onbekende ticker kost ook calls) |
| 2 | `GET /api/v1.1/fundamentals/AD.AS?fmt=json` | 10 calls; `filter` verlaagt de kosten niet | Velden, perioden, valuta, eenheden, `date`/`filing_date`, diepte van de historie |
| 3 | `GET /api/eod/AD.AS?from=<5 jaar terug>&fmt=json` | 1 call | Koersvelden, aangepast tegenover onaangepast |
| 4 | `GET /api/div/AD.AS?from=2016-01-01&fmt=json` | 1 call | Dividendvelden, valuta, interim/slot |
| 5 | `GET /api/splits/AD.AS?fmt=json` | 1 call | Splitsingen en kapitaalhandelingen |

Totaal 6 requests, ongeveer 14 calls. `fmt=json` moet expliciet mee: bij dividenden
en splitsingen is CSV de standaard en die mist zes velden. `AD.AS` is een aanname;
aanvraag 1 bevestigt de code.

### Wat de documentatie belooft (te verifiëren voor Ahold)

| Endpoint | Velden en perioden | Valuta en eenheden |
|---|---|---|
| Fundamentals, `General` | `Code`, `Exchange`, `CurrencyCode`, `ISIN`, `LEI`, `PrimaryTicker`, `FiscalYearEnd` (alleen de maand), `Listings`, `UpdatedAt` (één datum voor het hele record) | Valuta van de notering |
| Fundamentals, `Financials` (`Income_Statement`, `Balance_Sheet`, `Cash_Flow`) | `yearly` en `quarterly`, als object met de periode-einddatum als sleutel. Elke periode heeft `date` en `filing_date`. Niet-Amerikaanse symbolen vanaf ongeveer 2000; kleinere ondernemingen 6 jaar en 20 kwartalen; velden kunnen leeg zijn | `currency_symbol` per overzicht. Bedragen als **string met twee decimalen in volle eenheden** (voorbeeld: `"416161000000.00"`), niet in miljoenen |
| Fundamentals, `outstandingShares` | `annual`/`quarterly` met `date` (periodelabel, bijvoorbeeld `"2026"`), `dateFormatted`, `sharesMln` (string, 4 decimalen) en `shares` (geheel getal) | Aantal; de basis (ultimo, gewogen, met of zonder eigen aandelen) staat er niet bij. In het voorbeeld van de documentatie heeft een onderneming met een boekjaar tot september `dateFormatted` 31 december: het label volgt het kalenderjaar |
| Fundamentals, `Earnings` | `History` met `reportDate`, `date`, `currency`, `epsActual`, `epsEstimate`; `Trend` met analistenramingen; `Annual` | EPS per aandeel; de basis (gewoon of verwaterd, IFRS of underlying) wordt niet genoemd |
| Fundamentals, `Highlights`/`Valuation`/`SharesStats` | Momentopnamen (TTM, marktwaarde, ratio's) zonder periode per veld | JSON-getallen (floats), geen strings |
| EOD | `date`, `open`, `high`, `low`, `close`, `adjusted_close`, `volume` per handelsdag | Geen valutaveld. OHLC zijn ongecorrigeerd; `adjusted_close` is gecorrigeerd voor splitsingen én dividenden; volume alleen voor splitsingen |
| Dividenden | `date` (ex-datum), `declarationDate`, `recordDate`, `paymentDate`, `period`, `value`, `unadjustedValue`, `currency` | `value` is herrekend naar de huidige aandelen; `unadjustedValue` is wat één aandeel destijds ontving. De drie extra datums en `period` zijn buiten Noord-Amerika vaak leeg. De dividendvaluta kan afwijken van de noteringsvaluta |
| Splitsingen | `date`, `split` als string `"teller/noemer"` met decimalen (ook bij stockdividend of reorganisatie, zoals `"104.000000/100.000000"`) | Verhouding |

Bekende valkuilen uit de documentatie: een onleesbare `from`-datum geeft HTTP 200 met
een lege lijst, dus een fout in de client ziet eruit als "geen dividend". Een
mislukte opzoeking kost toch calls. Een uitgeput dagbudget geeft HTTP 402; de
minuutlimiet geeft HTTP 429 met `Retry-After`.

## 2. Minimale Ahold-gegevenslijst

**Perioden (voorstel):** jaarcijfers over de laatste **vijf afgesloten boekjaren**.
Kwartaalcijfers over de laatste **acht kwartalen**. Balansposten per jaar- en
kwartaalultimo. Koersen dagelijks over vijf jaar, plus de slotkoers op de peildatum.
Dividenden vanaf 2016 (het jaar van de fusie). Grondslag: Bijlage A vraagt historie
voor een verdedigbaar bereik (A.3), een vergelijking van jaar 1 met recente
prestaties (A.3) en bij krappe liquiditeit 12–24 maanden per kwartaal (A.6). Fase 3
bevestigt deze diepte.

**Bron:** E = EODHD, D = document (jaarverslag, kwartaalbericht, presentatie),
H = handmatig met bron en reden. "E→D" betekent: EODHD levert waarschijnlijk iets,
maar de mapping of definitie moet tegen het document worden gecontroleerd voordat
de waarde verplicht kan meetellen.

**V/O:** V = verplicht voor de eerste financiële analyse; O = optioneel. "V*" is
alleen verplicht voor de berekening die het nodig heeft (MVP: alleen ontbrekende
invoer die een concrete berekening nodig heeft, blokkeert die berekening).

### Identiteit en kalender

| Begrip | Periode/historie | Eenheid/valuta | Bron | V/O |
|---|---|---|---|---|
| Onderneming, effect, notering (naam, ISIN, beurs, ticker, noteringsvaluta) | Actueel | Tekst; ISO 4217 | E (`General`, symbollijst) + controle | V |
| Leverancierscode per notering (`AD.AS`) | Actueel, met geldigheid | Tekst | E | V |
| Rapportagevaluta en verslaggevingsstandaard (EUR, IFRS-EU verwacht) | Per boekjaar | ISO 4217; tekst | D | V |
| Boekjaarkalender: begin- en einddatum, aantal weken (52/53), kwartaalgrenzen | Per boekjaar en kwartaal in de lijst | Datums; weken | D (EODHD geeft alleen de maand) | V |

### Resultatenrekening (5 boekjaren, 8 kwartalen)

| Begrip | Eenheid/valuta | Bron | V/O |
|---|---|---|---|
| Netto-omzet (R) | EUR | E (`totalRevenue`) | V |
| Brutomarge | EUR | E (`grossProfit`) | O |
| Bedrijfsresultaat volgens IFRS (EBIT) | EUR | E→D (`operatingIncome` of `ebit`: welke van de twee aansluit, nog te bepalen) | V |
| Underlying bedrijfsresultaat (Ahold-definitie) | EUR | D | V |
| Afschrijvingen en amortisatie, inclusief gebruiksrechten (D&A) | EUR | E→D (`depreciationAndAmortization`, `reconciledDepreciation` of kasstroom `depreciation`) | V |
| Aandelengebaseerde beloning (SBC) | EUR | E→D (`stockBasedCompensation`; bij Europese ondernemingen vaak leeg) | V |
| Rentelasten, gesplitst naar leaserente en overige rente | EUR | E (`interestExpense`, totaal) + D (splitsing) | V (totaal), O (splitsing) |
| Rentebaten | EUR | E (`interestIncome`) | O |
| Resultaat vóór belasting en belastinglast | EUR | E (`incomeBeforeTax`, `taxProvision`/`incomeTaxExpense`) | V |
| Nettowinst toe te rekenen aan gewone aandeelhouders (NI) | EUR | E→D (`netIncomeApplicableToCommonShares`, `netIncome`, `minorityInterest`) | V |
| Resultaat uit beëindigde activiteiten | EUR | E (`discontinuedOperations`) | O |
| Eenmalige posten: bijzondere waardeverminderingen, herstructurering, boekwinsten, transactiekosten, pensioeneffecten | EUR, met definitie | D | V* (normalisatie) |
| Winst per aandeel, gewoon en verwaterd, IFRS en underlying | EUR per aandeel | E (`Earnings`, basis onbekend) → D | O |

### Kasstroom (5 boekjaren, 8 kwartalen)

| Begrip | Eenheid/valuta | Bron | V/O |
|---|---|---|---|
| Operationele kasstroom (CFO) | EUR | E (`totalCashFromOperatingActivities`) | V |
| Capex totaal (materieel en immaterieel) | EUR | E→D (`capitalExpenditures`; teken en reikwijdte nog te bepalen) | V |
| Capex gesplitst naar onderhoud/vervanging en groei | EUR, met definitie | D/H (EODHD levert dit niet) | V* (A.5) |
| Aflossing van leaseverplichtingen (IFRS 16) | EUR | D (EODHD levert geen aparte post) | V |
| Mutatie werkkapitaal | EUR | E (`changeInWorkingCapital`) | V |
| Betaald dividend | EUR | E (`dividendsPaid`) | V |
| Inkoop eigen aandelen | EUR | E→D (`salePurchaseOfStock` is saldo) | V |
| Opname en aflossing van schuld, bruto | EUR | E (`netBorrowings` alleen netto) → D | O |
| Vrije kasstroom volgens Ahold-definitie | EUR, met definitie | D | O (controle tegen eigen berekening) |

### Balans (jaar- en kwartaalultimo)

| Begrip | Eenheid/valuta | Bron | V/O |
|---|---|---|---|
| Liquide middelen (C) | EUR | E (`cashAndEquivalents`/`cash`) | V |
| Kortlopende beleggingen; niet vrij beschikbare kas | EUR | E (`shortTermInvestments`) + D | O |
| Bruto financiële schuld zonder leases (B) | EUR | E→D (`shortTermDebt`, `longTermDebt`, `shortLongTermDebtTotal`) | V |
| Leaseverplichtingen | EUR | E→D (`capitalLeaseObligations`; dekking onzeker) | V |
| Minderheidsbelangen | EUR | E (`noncontrollingInterestInConsolidatedEntity`) | V |
| Werkkapitaalposten: voorraden, vorderingen, schulden aan leveranciers | EUR | E (`inventory`, `netReceivables`, `accountsPayable`) | V |
| Eigen vermogen | EUR | E (`totalStockholderEquity`) | O |
| Goodwill, materiële vaste activa, gebruiksrechten | EUR | E + D (gebruiksrechten) | O |
| Pensioenverplichtingen | EUR | D | O |
| Kredietfaciliteiten, vervalschema, convenanten | EUR; datums; contractdefinitie | D | V* (A.6, bij krappe ruimte) |

### Aandelen, koers en dividend

| Begrip | Periode/historie | Eenheid/valuta | Bron | V/O |
|---|---|---|---|---|
| Uitstaande gewone aandelen exclusief eigen aandelen (S), op balansdatum en actueel | Jaar- en kwartaalultimo; peildatum | Aantal | E→D (`outstandingShares`, `SharesStats`; basis onbekend) | V |
| Gewogen gemiddeld aantal aandelen, gewoon en verwaterd | 5 jaar | Aantal | D | V |
| Eigen aandelen; andere aandelenklassen | Jaarultimo | Aantal | D | O |
| Splitsingen, aandelensamenvoegingen en kapitaalterugbetalingen | Vanaf 2016 | Verhouding; EUR per aandeel | E (`splits`) + D | V |
| Slotkoers zoals verhandeld (P0) en peildatum | Dagelijks, 5 jaar; peildatum | EUR per aandeel | E (`close`) | V |
| Aangepaste slotkoers | Dagelijks, 5 jaar | EUR per aandeel | E (`adjusted_close`) | O |
| Dividend per aandeel: ex-datum, betaaldatum, onaangepast bedrag, valuta, interim of slot | Vanaf 2016 | EUR per aandeel | E (`div`, `unadjustedValue`) → D (soort) | V |
| Dividend- en inkoopbeleid (uitkeringsgrondslag, bandbreedte) | Laatste versie, met datum | Fractie; EUR | D | O |
| ADR-verhouding | Alleen bij gebruik van een ADR | Verhouding | D | O |

### Onderbouwing van aannames (EODHD levert dit waarschijnlijk niet)

| Begrip | Periode/historie | Eenheid/valuta | Bron | V/O |
|---|---|---|---|---|
| Segmentcijfers: omzet, underlying bedrijfsresultaat, capex en winkelaantal per segment (verwacht: Verenigde Staten en Europa) | 5 jaar, 8 kwartalen | Segmentvaluta en EUR; aantal | D | V* (kernaanname over omzet en marge) |
| Vergelijkbare omzetgroei per segment | 8 kwartalen | Fractie | D | O |
| Wisselkoers EUR/USD, gemiddeld en ultimo, zoals gebruikt in het verslag | Per periode | Koers met datum en bron | D (eventueel ECB) | V* (segmentvertaling) |
| Guidance: maatstaf, Ahold-definitie, doelperiode, waarde of bandbreedte, publicatiedatum, bron | Laatste en vorige versie | Volgens maatstaf | D | O (V* als een aanname erop steunt) |
| Consensusramingen | Actueel, met datum | Volgens maatstaf | E (`Earnings::Trend`), gelabeld als consensus | O |

## 3. Bevindingen per toetspunt

Herkomst van elke bevinding: [doc] = EODHD-documentatie, [old] = code van `aim_old`,
[A] = aanname over Ahold die met jaarverslag en levering moet worden geverifieerd.
Niets hiervan is met een echte Ahold-levering getoetst.

### Veldbetekenis en mapping

- EODHD-namen zijn generiek en volgen geen IFRS-terminologie. Bij `operatingIncome` tegenover `ebit`, `totalDebt`/`netDebt` (met of zonder leases?), `capitalExpenditures` (alleen materieel of ook immaterieel?) en `freeCashFlow` (eigen EODHD-formule) is de definitie onbekend [doc]. Voorstel: map per begrip naar precies één EODHD-pad. De mapping krijgt een versie. Elk verplicht E→D-begrip wordt bij de eerste echte levering vergeleken met het jaarverslag van één boekjaar. Een begrip dat niet aansluit, krijgt bron D of H en geen benadering.
- Ahold stuurt op underlying cijfers en een eigen vrije-kasstroomdefinitie [A]. EODHD levert alleen IFRS-achtige totalen. Gerapporteerd en underlying zijn verschillende begrippen, niet twee bronnen voor hetzelfde begrip.
- `Highlights`, `Valuation` en `Technicals` zijn door de leverancier afgeleid en hebben geen periode per veld [doc]. Niet als feit opslaan. Wat nodig is, leidt AIMM zelf af uit opgeslagen feiten.
- Bruikbaar uit `aim_old`: een bronlocatie per waarde (JSON-pad plus fragment, `SourceLocator`) en het onderscheid tussen "lege splitsingenlijst = geen splitsingen" en "lege dividendenlijst = niet gevonden" [old].
- Niet overnemen: `aim_old` gebruikte het dividendveld `value` (herrekend naar de huidige aandelen) als historisch dividend [old]. Voor wat een aandeel ontving en voor de jaarbrug is `unadjustedValue` het feit; `value` hoort alleen naast aangepaste koersen [doc]. Ook niet overnemen: `aim_old` rekende met een vaste set kolommen per jaar (één bron per rij). Daardoor kan een waarde geen eigen herkomst of eigen revisie krijgen.

### Datatypes en precisie

- Bedragen in de overzichten komen als string met twee decimalen [doc]. Parse ze direct naar een decimaal type, nooit via float. `Highlights` en koersen komen als JSON-getal [doc]. Parse ook die met een decimale JSON-parser, zodat de ruwe tekst exact blijft.
- `aim_old` gebruikte PHP-floats in de DTO's en `DECIMAL(20,2)` in de database [old]. Bedragen in volle euro's passen in `DECIMAL(20,2)`. Per-aandeelwaarden en verhoudingen hebben meer decimalen nodig (`sharesMln` heeft er 4, splitsverhoudingen 6). Voorstel: een decimaal getal zonder schaalverlies in de ruwe vorm en een vaste, ruime precisie per soort waarde in de genormaliseerde vorm (open punt 4).
- Aantallen aandelen zijn gehele getallen. `sharesMln` en `shares` kunnen elkaar door afronding tegenspreken. Neem `shares` als feit en toets het verschil.
- Datums zijn `YYYY-MM-DD` zonder tijdzone. Een datum blijft een datum en wordt geen tijdstip.

### Eenheden en valuta

- De overzichten zijn in volle eenheden [doc]. Bijlage A rekent in miljoenen gedeeld door miljoenen aandelen. Voorstel: sla altijd op in volle eenheden met expliciete eenheid en valuta. Schaal pas om aan de rekengrens, op beide kanten gelijk.
- Valuta komt uit verschillende plekken: `currency_symbol` per overzicht, `CurrencyCode` voor de notering, `currency` per dividend. Koersen hebben geen valutaveld [doc]. Elke waarneming legt de eigen valuta vast. De koersvaluta komt uit de notering, niet uit een aanname. Een ontbrekende valuta maakt de waarde ongeldig. `aim_old` viel stil terug op `USD` [old]; niet overnemen.
- Voor Ahold verwachten we overal EUR [A]. Toch moeten de segmentcijfers van de Verenigde Staten met wisselkoers en datum worden vastgelegd als ze in USD worden gebruikt (A.2). De pence/pond-valkuil van de LSE [doc] laat zien waarom een valutacontrole per waarneming nodig is, ook al speelt die niet bij Ahold.
- Percentages worden intern fracties (A.2). EODHD-velden zoals `PercentInsiders` zijn procenten, `DividendYield` is al een fractie [doc]: de eenheid is per veld vast te leggen, niet per leverancier.

### Boekjaren en verslagperioden

- **Belangrijkste risico.** Ahold heeft naar verwachting een boekjaar van 52 of 53 weken, eindigend op de zondag die het dichtst bij 31 december ligt [A]. Volgens die regel eindigde boekjaar 2020 op 3 januari 2021 en loopt boekjaar 2026 van 29 december 2025 tot 3 januari 2027 (53 weken). De kwartaallengtes in weken moeten uit het verslag komen.
- `aim_old` leidde het boekjaar af uit het kalenderjaar van de einddatum en het kwartaal uit de kalendermaand (`PeriodValue::getFiscalYear`/`getFiscalQuarter`) [old]. Voor Ahold wordt boekjaar 2020 dan 2021, en een kwartaal dat op een zondag eind maart of begin april eindigt, kan in het verkeerde kwartaal vallen. Niet overnemen.
- EODHD gebruikt de periode-einddatum als sleutel en `outstandingShares` gebruikt kalenderlabels [doc]. Te verifiëren: geeft EODHD voor Ahold de werkelijke einddatum (bijvoorbeeld `2021-01-03`) of een genormaliseerde datum (`2020-12-31`)?
- Voorstel: een eigen verslagperiode per onderneming met boekjaarlabel, soort (jaar, kwartaal, halfjaar, cumulatief), begin, einde en aantal weken. De koppeling van een leveranciersdatum aan een verslagperiode is een expliciete, getoetste stap. Een datum die niet binnen een bekende periode valt, wordt geweigerd. TTM en "kwartaal maal vier" zijn afgeleide waarden, geen opgeslagen feiten (A.2).
- Te verifiëren: zijn de kwartalen van EODHD losse kwartalen of cumulatief? Is Q4 gerapporteerd of afgeleid (jaar min negen maanden)? Controle: de vier kwartalen tellen op tot het jaar, rekening houdend met 53 weken.

### Ontbrekende waarden

- EODHD zegt dat velden leeg kunnen zijn [doc]. Te verifiëren: komt leeg binnen als `null`, als ontbrekende sleutel of als `"0.00"`? Bij `"0.00"` is een echte nul niet te onderscheiden van een gat. Die velden mogen dan voor een verplicht begrip alleen tellen na bevestiging met een document.
- `aim_old` sloeg onleesbare datums en waarden zonder melding over en gaf bij een jaartotaal van 0 "niet gevonden" terug [old]. Voor AIMM: ontbrekend is geen nul (MVP). Een onleesbare waarde is een validatiefout met bronlocatie, geen stil gat.
- Een lege lijst bij dividenden kan ook een verkeerde `from`-datum betekenen [doc]. Valideer de parameters dus vóór de aanvraag.

### Herkomst en revisies

- EODHD levert geen as-reported-versies. Waarden worden ter plekke overschreven; `UpdatedAt` geldt voor het hele record en `filing_date` kan buiten de VS leeg zijn [doc]. AIMM moet revisies zelf herkennen: vergelijk per begrip en periode de genormaliseerde waarde met de vorige revisie, met de payloadhash als eerste filter (techstack).
- `filing_date` en `Earnings::History.reportDate` zijn leveranciersclaims over het publicatiemoment. Sla ze op als zodanig en vul niets aan met de ophaaltijd of het periode-einde (MVP, techstack).
- `aim_old` had `version` (maximaal 255) en een veranderlijke vlag `is_current` per jaarrij [old]. Het idee van revisies is bruikbaar. Een veranderlijke actueel-vlag past niet bij snapshots die naar vaste revisies verwijzen. Daar hoort de keuze in het snapshot, niet in de feitentabel.
- Herwerkingen bij Ahold (beëindigde activiteiten, standaardwijzigingen) [A] maken een eerdere periode later anders. Dat is een nieuwe bronrevisie met verwijzing naar de vorige, geen correctie die de oude waarde vervangt.
- Bruikbaar uit `aim_old`: herkomsteisen per verzamelmethode (`CollectionMethod`, met verplichte URL/locator bij API) en vastleggen van een valutaomrekening met koers, datum en bron (`FxConversion`) [old]. Zie de eigen vorm hieronder.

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
   cumulatief), begin, einde, aantal weken en de bron van de kalender. Een
   standmoment (balansultimo, peildatum) is een datum, geen periode.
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
   valutaomrekening heeft oorspronkelijke waarde, koers, koersdatum en bron.
8. **Koerswaarneming.** Notering, handelsdag, slotkoers zoals verhandeld,
   aangepaste slotkoers en volume, valuta van de notering, import. Apart van
   Waarneming vanwege volume en vorm.
9. **Kapitaalhandeling.** Dividend (ex-, registratie-, betaal- en
   aankondigingsdatum, onaangepast bedrag, valuta, soort) en splitsing (teller en
   noemer als decimalen, datum), elk met import.
10. **Snapshot.** Onderneming, peildatum, de gekozen waarneming per begrip en
    periode, de reden van de keuze bij een conflict, de uitkomst van de
    volledigheidscontrole en het moment van publicatie. Vast na publicatie; een
    nieuwe keuze geeft een nieuw snapshot (MVP).

**Open punten**

1. Underlying en gerapporteerd als aparte begrippen of als één begrip met een
   grondslag? Voorstel: aparte begrippen, omdat de definities verschillen.
2. Segmenten als consolidatiekring op Waarneming (voorstel) of als eigen begrippen.
3. Kwartaalwaarden opslaan als losse kwartalen of als cumulatief, zoals gerapporteerd.
   Voorstel: zoals gerapporteerd, met de soort in de verslagperiode; het losse
   kwartaal wordt een afgeleide waarde.
4. Precisie in de database: één ruime decimale kolom of een precisie per eenheidstype.
5. Plek van de catalogus zodra hij gebouwd is (code of seed), zodat deze lijst niet
   naast de code blijft bestaan als tweede catalogus. Daarna verwijst dit document
   naar de code.
6. Leverancierssleutel en abonnement: valt fundamentals in het EODHD-plan? Pas dan
   is deel 1 uitvoerbaar.
7. Hoe guidance wordt bijgewerkt: als nieuwe Waarneming met grondslag
   managementverwachting per publicatie, met de oude intact (voorstel).

## 5. Volledigheidscontrole (F2.7)

De controle leest de begrippen uit de ene catalogus (deel 4, punt 6). Er is geen
eigen lijst. Per snapshot:

1. Vouw elk begrip uit tot de vereiste combinaties van begrip en periode of datum,
   met de periode-eis uit de catalogus en de boekjaarkalender van de onderneming.
   Voorbeeld: omzet over vijf boekjaren is vijf jaarperioden.
2. Geef elke combinatie één status: **beschikbaar** (precies één geldige gekozen
   waarneming met de juiste eenheid en valuta), **ontbrekend** (geen waarneming),
   **conflicterend** (meerdere geldige waarnemingen met verschillende waarden en
   nog geen keuze), **ongeldig** (waarneming aanwezig maar eenheid, valuta of
   periode klopt niet). Onbekend blijft onbekend: geen nul en geen benadering.
3. Vat samen per begrip en per verplichting. Een ontbrekend V-begrip maakt het
   snapshot onvolledig. Een ontbrekend V*-begrip blokkeert alleen de berekeningen die
   het nodig hebben. Een ontbrekend O-begrip wordt alleen getoond.
4. Bewaar de uitkomst bij het snapshot, met de catalogusversie.

Toets voor F2.7 ([plan van aanpak](aimm_plan_van_aanpak.md)): een volledig
Ahold-testsnapshot geeft alleen "beschikbaar" voor V. Een bewust onvolledig snapshot
mist bijvoorbeeld de capex van één boekjaar en heeft een conflicterende
aandelenstand (leverancier tegenover handmatig). De controle vindt precies die lacune
en dat conflict en vult niets in. De testsnapshots zijn synthetisch of fixture, geen
echte leveranciersdata in Git.

## 6. Eis voor F2.4/F2.8: brontype en spreker

Niet bouwen in deze stap; vastleggen als eis voor de documentopslag en de
tekstontsluiting.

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
