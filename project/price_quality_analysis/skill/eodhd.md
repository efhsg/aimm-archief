# EODHD — historische cijfers en koersen aanvoeren

Gebruik de voor ChatGPT web ingestelde EODHD MCP-verbinding als vaste aanvoer naar de bestaande modelinvoer. Deze referentie beheert ophalen en aansluiten; [Rekenprotocol](rekenprotocol.md) en [Financiële gevallen](financiele-gevallen.md) blijven eigenaar van financiële definities. Onderzoeksvragen en bewijsweging volgen SKILL.md §2; het enige bronregister volgt [Schema 8](rapport7.md#tekst-en-bronnen).

## Actuele verbinding en eerdere proef

Gebruik in ChatGPT Work op het web de verbonden plugin **EODHD**. Op 31 oktober 2026 werden `mcp__codex_apps__eodhd_resolve_ticker` en `mcp__codex_apps__eodhd_get_fundamentals_data` in de websessie aangeboden en zonder tokenoverride aangeroepen: `MSFT.US` werd herkend en `General` plus `Financials` bevatten jaar- en kwartaalrecords. Dit bevestigt die sessie, niet automatisch iedere toekomstige sessie. Zoek per run de actuele tools; een geconfigureerde plugin zonder aangeboden tools bewijst geen geslaagde gegevensaanvraag.

De historische proef gebruikte **EODHD test**. De betaalde proef van 31 oktober 2026 gebruikte de door EODHD gehoste MCP-server via Streamable HTTP. De gebruiker heeft de eigen sleutel in de verbindings-URL gezet: `https://mcp.eodhd.com/v1/mcp?apikey=<AFGESCHERMD>`. Dit is uitsluitend een geredigeerde beschrijving, geen uitvoerbare nieuwe configuratie. Laat de host na verbinding de beveiligd opgeslagen sleutel gebruiken; stuur geen `api_token`-override en gebruik geen demo. De EODHD-server voert achter de MCP-tools de financiële API-aanvragen uit. Er is voor deze proef geen afzonderlijke lokale API-client gebouwd.

Het archief benoemt de succesvolle route **EODHD test**: betaalde fundamentals en vijf dagkoersen voor MSFT.US en BESI.AS; accountmetadata meldde `subscriptionMode: paid`. De naam in dit archief bewijst niet dat die route nu nog als afzonderlijke verbinding bestaat.

Onderbouwing: [betaalde proef](https://chatgpt.com/library?file_id=libfile_7013e55b5f448191a64c5e8490fd096c&account_id=personal), bestanden `manifest.json`, `conclusie.txt`, `raw/resolve_besi_own.json`, `raw/keyless_connection_diagnostic_besi.json` en de vier financiële/koersantwoorden. Het manifest registreert de betaalde aanvragen op `2026-10-31T14:48:16.138Z`. De URL-inrichting is gereconstrueerd uit de eerdere verbindingssessie en de bevestiging van de gebruiker; het manifest bewaart terecht geen sleutel. Deze historie hoeft niet bij iedere run opnieuw te worden opgehaald.

### Aanvragen en parameters

Ontdek de huidige host-toolnamen voor `resolve_ticker`, `get_fundamentals_data`, `get_historical_stock_prices` en zo nodig `get_live_price_data`. Deze servernamen staan in de [EODHD MCP-documentatie](https://eodhd.com/financial-apis/mcp-server-for-financial-data-by-eodhd). Host-prefixen kunnen veranderen: zoek ook op de functienaam en beschrijving, niet alleen op de pluginnaam. Het historische manifest bevat geen volledige host-toolidentifier; verzin die niet en roep geen naam aan die de actuele toolinventaris niet aanbiedt.

De volgende argumenten zijn letterlijk uit het betaalde manifest overgenomen. Ze dienen als controleerbaar aanvraagvoorbeeld; kies bij een nieuwe analyse de eigen geverifieerde ticker en benodigde perioden en volg het actuele toolschema.

Fundamentals voor Microsoft (`get_fundamentals_data`):

```json
{"ticker":"MSFT.US","from_date":"2026-06-30","to_date":"2026-09-30","include_financials":true,"sections":["General","SharesStats","outstandingShares","Financials"]}
```

Voor BESI gebruikte dezelfde aanvraag `ticker: BESI.AS`, `from_date: 2025-12-31`, `to_date: 2026-09-30`. De datumfilter en `include_financials` ontslaan niet van controle welke jaarlijkse en kwartaalrecords werkelijk terugkomen.

Dagkoersen (gedocumenteerde servertool `get_historical_stock_prices`; de oorspronkelijke host-toolidentifier ontbreekt in het archief):

```json
{"ticker":"MSFT.US","start_date":"2026-10-26","end_date":"2026-10-30","period":"d","fmt":"json"}
```

Voor BESI wijzigde alleen `ticker` in `BESI.AS`. De identiteitsaanvraag gebruikte `resolve_ticker`; het precieze argumentobject is niet bewaard en moet uit het actuele toolschema komen. Doe geen gok op `query`, `symbol` of `ticker`.

### Vaste start bij iedere actuele run

1. Zoek de aangeboden tools van de voor deze websessie geactiveerde **EODHD MCP-verbinding**, inclusief de serverfuncties hierboven. Gebruik de beschikbare host-discovery wanneer die afzonderlijk nodig is. Kies de verbonden webplugin; als deze ontbreekt, controleer of de server via **Add custom MCP server** voor web is toegevoegd en in deze sessie geselecteerd.
2. Lees de benodigde toolschema's. Verifieer de identiteit via `resolve_ticker` wanneer deze nog onzeker is; anders kan de benodigde fundamentalsaanvraag met `General` meteen de eerste toegangstoets zijn. Een identiteitsresultaat alleen bewijst geen betaalde fundamentalsdekking. Geen losse betaalproef, MSFT/BESI-controle of volledige toolcatalogus per analyse.
3. Vraag benodigde fundamentals en koersen op met de opgeslagen sleutel, zonder credentialargument. Bundel onafhankelijke aanvragen na tickerverificatie. Gebruik tijdens handel een passende actuele quote volgens de hoofdskill; dagbars zijn daarvoor geen automatische vervanging.
4. Controleer de inhoud, niet alleen het transportresultaat: in de bewaarde mislukte aanvraag stond `isError: false`, maar bevatte `structuredContent.result` een JSON-string met `resolved: null` en `data.error: Missing API token…`. Lees ook zulke ingepakte foutmeldingen. Bewaar het originele antwoord; decodeer uitsluitend voor interpretatie.
5. Bewaar naast de geredigeerde ruwe antwoorden de werkelijk aangeroepen host-toolnaam, verbinding, argumenten en tijd. Alleen een geslaagde gegevensaanvraag bewijst actuele toegang. Controleer daarna financiële definities volgens de volgende secties.

### Diagnose wanneer de werkende route niet aangeboden wordt

Maak onderscheid tussen **geen aangeboden tool**, **wel een tool met authenticatiefout**, **abonnements-/dekkingbeperking** en **ontbrekende data**. Zoek één keer gericht op EODHD en de serverfuncties; gebruik aangeboden verbindingsbeheer voor de webcompatibele **EODHD MCP-verbinding**. Een geslaagde MCP-initialisatie bewijst nog geen geslaagde gegevensaanvraag.

Een `dependencies.tools`-declaratie levert geen geauthenticeerde webverbinding. Houd de sleutel uit de skill en uit toolargumenten; gebruik de verbindingsflow van ChatGPT web.

Is de bestaande verbinding niet via de aangeboden tools te bereiken, benoem precies die sessieblokkade en de reeds uitgevoerde controles. Claim geen defect aan EODHD of het abonnement zonder concrete fout. Bij ontbrekende webverbinding gebruikt de gebruiker de configuratieflow voor een custom MCP-server en voegt de token uitsluitend daar toe, nooit in de chat. Een skilltekst kan niet garanderen dat de host een verbinding in iedere sessie aanbiedt. Bij een expliciet verzoek om EODHD te gebruiken of de verbinding te herstellen: rond eerst die diagnose af en meld de resterende noodzakelijke verbindingsactie; presenteer uitwijkonderzoek niet als oplossing. Gebruik primaire rapportages voor de inhoudelijke controle en ontbrekende financiële posten. Een eventuele andere aanvoerroute moet expliciet als uitwijk worden benoemd en mag nooit als EODHD-ophaalactie worden geregistreerd. Maak geen tweede plugin op basis van alleen ontbrekende tools.

## Ophalen en bewaren

- Lees de beschikbare toolbeschrijving; veronderstel geen parameters, endpoints of bereik. Gebruik de eigen ingestelde verbinding, geen demo-override. Volg bij ontbrekende toegang de diagnose hierboven; een aanvoerprobleem is geen ontbrekende bedrijfspublicatie.
- Verifieer onderneming, ticker, beurs, aandelenklasse, zo nodig ISIN/ADR-verhouding. Haal `General`, `Financials`, relevante aandelengegevens en benodigde koersen op: de historie voor trend/cyclus, het laatste jaar en de beschikbare interimperioden. Controleer wat werkelijk terugkomt; vraag geen onnodige volledige datasets op.
- Bewaar gebruikte ruwe antwoorden in het bestaande dossier, met aanvraagparameters, werkelijke ophaaldatum en beschikbare API-/toolversie. Verwijder sleutels en autorisatieheaders, ook uit URL's en foutmeldingen. Behoud verder het oorspronkelijke antwoord. Gebruik dezelfde antwoorden bij berekening en rapport; bewaar herzieningen als nieuwe bronversie en behoud de oorspronkelijke invoer bij vaste-invoertests.
- Registreer EODHD als secundaire bron en rapportages als primaire bronnen. Verwijs vanuit het bestaande bronrecord naar de ruwe bestanden en noodzakelijke mapping; maak geen tweede bronregister of financiële dataset. Bewaar bij gebruikte waarden het volledige veldpad (`Financials`, overzicht, `yearly`/`quarterly`, recorddatum, veld), eenheid, valuta en periode. Beschrijf een gedeelde mapping eenmaal en noteer uitzonderingen.

## Veldselectie en betekenis

Veldnamen zijn zoekingangen, geen garantie voor dekking of betekenis. Zoek gedocumenteerde alternatieve velden voordat je iets ontbrekend noemt. Onderscheid aantoonbare fout, ontbrekend gegeven, andere definitie en toegangsprobleem; leg de afwijking en verwerking bij de bestaande bron/mapping vast.

| Gegeven | Startpunt en gerichte broncontrole |
|---|---|
| Omzet, operationele winst, nettowinst | `Income_Statement.totalRevenue`, `operatingIncome`, `netIncome`. Sluit aan op de rapportage; onderscheid concernwinst en winst gewone aandeelhouders. Vervang operationele winst niet ongemerkt door anders gedefinieerde `ebit`. |
| Operationele kasstroom | `Cash_Flow.totalCashFromOperatingActivities`. Controleer periode en gepubliceerd totaal; juiste totalen garanderen geen juiste periode/definitie van componenten. `Cash_Flow.netIncome` kan een ander startpunt zijn, bijvoorbeeld winst vóór belasting: gebruik aangesloten winst-en-verliesrekening voor nettowinst en het werkelijke startpunt voor kasreconstructie. |
| Balans en cash | Activa, verplichtingen, eigen vermogen, `cash` óf `cashAndEquivalents`, `shortTermInvestments`. Tel alternatieve cashvelden niet op; houd beleggingen, deposito's en geblokkeerde middelen herkenbaar en toets beschikbaarheid. |
| Cashinvesteringen | `Cash_Flow.capitalExpenditures`. Controleer software, immateriële activa en geactiveerde ontwikkeling; scheid overnames, verkoopopbrengsten en niet-contante toevoegingen. Smalle capex is geen volledige investeringsbasis. |
| Betaalde belasting en rente | Zoek cashvelden en toelichting; vul indien nodig aan uit primaire bron. Belastinglast en rentelast vervangen geen betaalde bedragen. Ontbrekend blijft onbekend. |
| Werkkapitaal | Voorraden, vorderingen, leveranciers en overige operationele posten. `netReceivables` kan ook overige/belastingvorderingen omvatten; onderzoek samenstelling en gebruik geen onverklaarde verzamelpost. |
| Schuld en leases | Schuldvelden, `totalDebt`, `capitalLeaseObligations`. Reconstrueer materiële claims uit schuld-/leasetoelichting, kort/lang en operationeel/financieel. Controleer wat totalDebt al omvat vóór een toevoeging. |
| Aandelen | `commonStockSharesOutstanding`, `SharesStats`, historie. De documentatie beschrijft het eerste als gewogen verwaterd aantal; behandel het nooit zonder controle als eindstand. Controleer gewone/verwaterde gemiddelden en werkelijk uitstaande aandelen op hun eigen datums, met splits en ADR-verhouding waar relevant. |
| Afschrijvingen, SBC, uitkeringen | Controleer scope van kasstroomvelden: afschrijvingen kunnen andere niet-kasposten bevatten; inkoop kan netto na uitgifte zijn. Vul materiële onderdelen aan uit toelichting. |
| Koers | Gebruik de niet-aangepaste actuele quote of laatste betrouwbare slotkoers als aankoopprijs; marktdatum/-tijd, valuta, sessie en vertraging volgens SKILL.md §1. Een dagkoers vervangt geen vereiste intradayquote. Aangepaste reeksen alleen bij bekende methode; tel reeds verwerkte dividenden niet opnieuw mee. |

## Normaliseren en aansluiten

- **Eenheden/valuta:** converteer numerieke tekst en schaal eenmaal. Scheid aandelen van geldbedragen. Gebruik verslagvaluta voor financials; handelsvaluta uit General kan afwijken. Leg omrekening apart vast. Behoud onderscheid tussen nul, null en afwezig; geen automatische nulvulling.
- **Perioden:** bewaar begin/einde van stromen en meetdatum van standen. Controleer per gebruikt veld kwartaal, cumulatief of jaar; `quarterly` garandeert dit niet. H1 = Q1 + Q2 alleen bij afzonderlijke kwartaalstromen. Verschillen van cumulatieven vereisen gelijke grondslag. Tel standen en gemiddelde aandelen niet op; TTM vereist aansluitende niet-overlappende perioden. Respecteer afwijkende boekjaren en 52/53 weken. De verdere brug naar rollende modeljaren blijft van het rekenprotocol.
- **Publicatiedatum:** verifieer `filing_date`; deze kan de periode-einddatum zijn. Gebruik bij historisch onderzoek alleen toen beschikbare informatie. Werkelijke latere raadpleging is geen bewijs van beschikbaarheid op peildatum; bewaar beide datums volgens Schema 8.
- **Tekens/aanpassingen:** hanteer één tekenconventie op basis van veldbetekenis, geen blinde absolute waarde of tekenwissel. Bewaar gerapporteerde waarden. Houd valuta-/periode-/definitieaansluiting apart van economische normalisatie (bijvoorbeeld eenmalige kosten of duurzame belasting); motiveer die laatste in de bestaande aannamevelden.
- **Eerste gebruik onderneming:** sluit het laatste gebruikte jaar, laatste relevante interimperiode en een beslissend historisch trend-/cyclustal aan op de primaire rapportage. Controleer hoofdcijfers uit bovenstaande tabel en materiële kas-, financierings- en waardebepalers. Q3 bevat alleen daadwerkelijk gepubliceerde gegevens; vul een ontbrekende volledige staat niet stilzwijgend in.
- **Vervolggebruik:** hergebruik gecontroleerde cijfers en mappings; controleer nieuwe perioden en heropen bij herziening, gewijzigde samenstelling, afwijking of beslissend nieuw gebruik. Een eerder juiste mapping certificeert geen nieuw record.
- **Aansluitcontroles:** toets op gelijke grondslag balanstotalen, periodeoverlap, deelperioden en beschikbare kas-/schuld-/aandelenbruggen met bestaande toleranties en bronafronding. Een sluitende balans bewijst geen juiste classificatie. Onderzoek verschillen eerst op periode, valuta, schaal, teken en definitie, daarna in primaire tabellen/voetnoten. Vervang aantoonbaar ongeschikte API-invoer door de aangesloten bronwaarde met reden en behoud van het ruwe antwoord; geen gemiddelde van conflicterende bronnen of vrije sluitpost.

## Overdracht naar het bedrijfsmodel

Bereken marges, groei, kas per aandeel, werkkapitaal, schuld en waarderingsratio's uit de aangesloten invoer volgens het rekenprotocol. EODHD-ratio's en `freeCashFlow` dienen hoogstens als vergelijking. CFO minus capex is niet automatisch model-FCFE. Controleer reeds verwerkte belasting, rente en leasebetalingen; volg de bestaande behandeling van leases, SBC, verwatering, inkoop en financiering zonder dubbeltelling. Kies voor banken, verzekeraars, vastgoed en holdings de passende modelbasis; dwing geen industriële kasdefinitie af.

Gebruik primaire rapportages en gericht aanvullend onderzoek voor segmenten, orders, klantconcentratie, guidance, concurrentie en tegenbewijs. Eventuele EODHD-consensus blijft externe raming: controleer datum, periode, valuta en gerapporteerde/aangepaste winst. De leverancier bepaalt geen groeiduur, scenariokansen, multiple of advies.

Een optioneel ontbrekend gegeven blijft onbekend; een benodigde schatting wordt een herkenbare aanname. Een onopgeloste beslissende lacune gebruikt de bestaande adviespoort met ontbrekende informatie en gevolg, geen nieuwe gegevensscore of publicatiepoort. Ophalen, raadplegen en inhoudelijk verifiëren blijven afzonderlijke handelingen volgens het bronregister. Geslaagde aansluitcontroles bewijzen geen economische juistheid.

## Grondslag en steekproefbeperking

Gebaseerd op de betaalde gegevensproef van 31 oktober 2026 en de instructie ‘EODHD gebruiken voor de aandeelanalyse’. Geen garantie voor alle ondernemingen, velden of perioden. De proef vond onder meer smalle capex zonder ontwikkelingsinvesteringen, verschillende perioden binnen één kwartaalrecord en aandelen-/leasevelden met afwijkende scope. Gebruik deze lessen als controleaanleiding, nooit als vaste correctieconstanten.

- [EODHD financials](https://eodhd.com/financial-apis/stock-etfs-fundamental-data-feeds)
- [Aandelenvelden](https://eodhd.com/financial-academy/financial-faq/fundamentals-glossary-common-stock)
- [Schuldvelden](https://eodhd.com/financial-academy/financial-faq/debt-fields-explained)
- [MCP-documentatie](https://eodhd.com/financial-apis/mcp-server-for-financial-data-by-eodhd)
