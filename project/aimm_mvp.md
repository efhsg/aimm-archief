# AIMM MVP

**Versie:** 1.24

**Datum:** 7 december 2026

**Status:** MVP-afbakening; opgeleverd en op 25 november 2026 door Erwin geaccepteerd ([doorloop fase 6](evaluaties/fase-6-doorloop.md)), met één beperking: F3.1 zonder menselijke beoordeling  
**Uitgangspunt:** de AIMM-definitie, de vastgelegde techstack en de ontwerpbespreking over `$aandeel`, `$waarde`, modulegrenzen en geheugen.

De [statustabel van bijlage A](#statustabel) bepaalt welke financiële regels gelden
en wanneer ze worden gebouwd.
De [besluitgeschiedenis](aimm_changelog.md) bevat de eerdere documentwijzigingen;
de [todo-lijst](aimm_todo.md) beheert de uitvoeringsvoortgang. Versie 1.23 kort de MVP in
tot de centrale vraag voor één aandeel ([besluit 22 november](evaluaties/mvp-versnellen.md));
de geschrapte functionaliteit staat geparkeerd in [Na de MVP](aimm_na_mvp.md).

Dit document beheert MVP-scope en module-eigenaarschap; coderegels staan in de
[codestandaard](../.claude/rules/coding-standards.md), open technische voorstellen
en fundamentacceptatie in het [implementatieplan](aimm_implementation_plan.md).

## 1. Doel

De MVP helpt één belegger een gekozen Europees of Amerikaans aandeel te onderzoeken (besluit Erwin, 7 december 2026), onderbouwde scenario’s door te rekenen, een beslissing vast te leggen en de analyse later te herbeoordelen. Vanaf de eerste analyse ontstaat een blijvend dossier van feiten, aannames, verwachtingen, berekeningen en beslissingen.

De centrale vraag is:

> Is dit aandeel bij deze koers aantrekkelijk, welke aannames dragen dat oordeel en wat verandert er als die aannames tegenvallen?

De eerste complete gebruikscyclus is: **aandeel kiezen → feiten controleren → aannames onderbouwen → scenario’s doorrekenen → oordeel en beslissing vastleggen → met nieuwe informatie herbeoordelen.**

We bouwen de modules uit §3 en één dunne applicatielaag; Conversations volgt met de chat na de MVP ([Na de MVP](aimm_na_mvp.md)). De grotere modulekaart uit de AIMM-definitie blijft het mogelijke groeipad; zij is geen verplichte implementatielijst voor deze MVP.

## 2. Wat de gebruiker kan

| Functie | MVP-resultaat |
|---|---|
| Aandeel selecteren | Juiste onderneming, notering, valuta en aandelenklasse, met expliciete conversie indien nodig |
| Financieel dossier openen | Historie, recente cijfers, bronnen, perioden en ontbrekende of conflicterende gegevens |
| Waardeanalyse uitvoeren | Vier onderbouwde scenario’s met jaarlijkse kas- en aandelenbrug, financieringsstatus, rendement en koopgrens |
| Volledige analyse uitvoeren | Bedrijfsanalyse, maximaal drie dragende aannames, tegenbewijs, these en aanbeveling |
| Aannames wijzigen | Een nieuwe variant met zichtbaar effect op kasstromen, waarde, rendement en financiële ruimte |
| Beslissing vastleggen | Eigen keuze en reden, gekoppeld aan de analyse waarop zij berustte |
| Herbeoordelen | Nieuwe versie naast de oude, met verklaring van gewijzigde feiten, aannames, koers of rekenmethode |

Een sobere webinterface heeft drie hoofdaanzichten: **dossier**, **analyse en scenario’s**, en **historie en vergelijking**. Aannames zijn bewerkbaar; een wijziging wordt nooit ongemerkt onderdeel van een reeds vastgelegde analyse.

De MVP heeft één eigenaar met volledige applicatierechten na verificatie van één
langlevende API-sleutel. Er zijn geen rollen of afzonderlijke gebruikersdossiers.
De browser krijgt via het ontgrendelscherm een beschermde cookie; een API-client
kan de sleutel als Bearer-token sturen. PostgreSQL-credentials blijven bij de
backend. De [uitvoering en toetsing](aimm_implementation_plan.md) beschrijven
deze toegang. De MVP gebruikt expliciete analyseopdrachten en handmatig gestarte
herbeoordelingen. Automatische aanbevelingsstromen en handelsuitvoering zijn geen
oplevervoorwaarden. Forecastevaluatie, rapport en export, en chat via het
[chatontwerp](aimm_chat_architecture.md) zijn geparkeerd in [Na de MVP](aimm_na_mvp.md).

## 3. Modules en eigenaarschap

| Module | Eigen verantwoordelijkheid en gegevens | Publieke functies, indicatief |
|---|---|---|
| **Securities** | Onderneming, verhandelbaar effect, notering, identifiers, valuta, aandelenklasse en relevante wijzigingen | Effect identificeren; effectdetails en relaties leveren |
| **Evidence** | Brondocumenten, ruwe aanleveringen, genormaliseerde waarnemingen, bronversies, perioden, beschikbaarheid en gegevensconflicten | Gegevens verwerven; financieel snapshot leveren; bronnen en revisies opvragen |
| **Analytics** | Rekencontracten, deterministische financiële functies en reproduceerbare rekenruns met invoer, uitvoer en modelversie | Historische diagnose; scenario’s projecteren; liquiditeit toetsen; waarderen; rendementen en drempelprijzen berekenen |
| **Equity Intelligence** | Analyseversies, aannames, these, forecasts, risico’s, katalysatoren, aanbevelingen, gebruikersbeslissingen en evaluaties | Analyse vastleggen; revisie maken; dossierinhoud en evaluaties leveren |
| **Application** | Orchestratie, HTTP/CLI-toegang, jobs, technische AI-uitvoeringsadministratie en presentatie; bezit geen zelfstandig financieel of beleggingsgeheugen | `$waarde` en `$aandeel` uitvoeren; AI-opdracht met of zonder gesprek starten; voortgang leveren; dossier samenstellen; rapport genereren |
| **Conversations** (na de MVP) | Gesprekken, berichten en hun contextverwijzingen; geen eigendom van financiële bronnen, analyses of algemene uitvoeringsadministratie | Gesprek en berichten beheren; gesprekshistorie leveren |

Evidence bevat aanvankelijk de leveranciersadapters en documentinvoer. Data Acquisition wordt pas zelfstandig als de omvang en verantwoordelijkheid dat rechtvaardigen. De namen Market data, Fundamentals en Knowledge uit het stackdocument vallen voor deze MVP onder Evidence. Research valt onder Equity Intelligence.

Branchekennis, strategie en analyseprofielen zijn versieerbare onderzoeksinstructies en analyse-instellingen binnen Equity Intelligence. Persoonlijke voorkeuren worden bij iedere analyse als expliciet beslisprofiel vastgelegd, afzonderlijk van het analyseprofiel van de onderneming. Daarvoor zijn nog geen afzonderlijke Industry-, Strategy- of Investor-modules nodig.

### Lokale bedrijfsdata als analysebron

EODHD is de eerste importleverancier. De adapter valt onder Evidence en vult een
blijvende lokale bedrijfsdataset. **Dossierweergave, financiële analyses en AI-
analysetools lezen opgeslagen gegevens; ze roepen de leverancier niet rechtstreeks of via een
verborgen fallback aan.** Dit geldt ook voor in analyses gebruikte koerswaarnemingen:
actualiseren is een afzonderlijke handeling, met een opgeslagen peildatum.
De pure rekenkern ontvangt een expliciet snapshot via Application.
Een analyse leest alleen het snapshot; verzamelen is een eigen
Evidence-handeling vóór het snapshot. Elke informatiebehoefte is een begrip in de catalogus,
met geldigheid (onderneming of valuta) en verwachte bron. Een nieuwe behoefte wordt een
nieuw begrip, nooit een zoekbeurt in de analyse.

De gebruiker kan gericht bedrijfsdata laden of actualiseren. Begin met de benodigde
bedrijfsidentiteit en gerapporteerde financiële historie; voeg een dataset of bron alleen
toe wanneer een berekening uit de methodeset hem nodig heeft (besluit evaluatie fase 2). Koppel leveranciersidentifiers aan de juiste
onderneming/effect/notering; een ticker alleen is geen universele bedrijfsidentiteit.
De concrete EODHD-dekking, endpoints en toegang worden bij aansluiting geverifieerd.

Bewaar ruwe leveringen, genormaliseerde feiten en hun herkomst lokaal. Een analyse
verwijst naar een vast lokaal snapshot en de gebruikte bronrevisies. Leveranciers-
correcties maken nieuwe revisies; eerdere analyses veranderen niet. Opslag is een
blijvend onderdeel van het dossier, geen wegwerp-cache die bij een tijdslimiet
wordt gewist. De back-upretentie verwijdert geen actieve bedrijfsdata of bronhistorie.

Ontbrekende data geeft een expliciete onvolledige invoer. Oude data blijft leesbaar
met zichtbare peildatum en actualiteitsstatus; een verouderde koers wordt niet als
actueel gepresenteerd. De gebruiker kan actualiseren of bewust met een historische
peildatum werken. Een mislukte import laat het laatste geldige snapshot beschikbaar
met de foutstatus; er is geen stilzwijgende nulwaarde of externe leesactie.

Herhaalde analyses op dezelfde opgeslagen invoer veroorzaken **nul leveranciersaanroepen**.
Ook dashboardverversing en chatvragen halen niet ongemerkt dezelfde dataset opnieuw
op. Doel is minder leveranciersrequests en quotumverbruik; de feitelijke geldbesparing
hangt af van het gebruikte abonnement. Nieuwe data vereist toegang tot de leverancier;
rekenen met reeds opgeslagen data niet. AI-antwoorden blijven wel de gekozen
externe modelprovider nodig hebben.

### Minimale datadekking en handmatige aanvullingen

Bij de canonical-validatie in fase 2 wordt een compacte gegevenslijst voor het
Ahold-dossier vastgelegd: begrip, vereiste perioden/historie, eenheid/valuta,
verwachte bron en verplicht/optioneel. Hergebruik deze lijst in de volledigheids-
controle; houd geen tweede veldcatalogus bij. Fase 3 bevestigt de lijst in opdracht 10
op basis van de eerste Ahold-doorrekening en de [statustabel van bijlage A](#statustabel).
Per snapshot is zichtbaar welke vereiste invoer beschikbaar, ontbrekend of conflicterend
is. Onbekend blijft onbekend; alleen ontbrekende invoer die een concrete berekening
nodig heeft blokkeert die berekening.

**Besluit 14 december 2026.** De analyseagent verantwoordt elk gevraagd ontbrekend
gegeven. Kan hij een waarde onderbouwen, dan noemt hij de waarde, legt hij uit hoe
hij die afleidt en verwijst hij naar de gebruikte gegevens in het snapshot. De waarde
blijft herkenbaar als aanname. Anders laat hij de waarde open en legt hij concreet uit
welk bewijs ontbreekt of waarom de beschikbare gegevens niet bruikbaar zijn.
De analyse toont wat dit betekent voor de berekening en het oordeel.

De gebruiker kan een financieel gegeven aanvullen of corrigeren met waarde,
eenheid, valuta waar van toepassing, verslagperiode, bron en reden. Evidence
bewaart dit als een afzonderlijke handmatige waarneming. Een correctie verwijst
naar de betwiste bronwaarneming; de leverancierswaarde blijft ongewijzigd bestaan.
Geldige ESEF-jaarwaarden tellen automatisch in nieuwe snapshots; een verschil met EODHD
is daarbij informatief. Bij een herpresentatie telt de filing over de laatste
verslagperiode. Een EODHD-jaarwaarde zonder ESEF- of documentwaarde telt ook automatisch. EODHD-kwartalen
van een afgesloten boekjaar tellen automatisch als ze binnen de afrondingsmarge optellen tot
een getelde jaarwaarde van ESEF of een document; die jaarsom bewijst het totaal, niet elk
kwartaal. Bij een begrip dat niet negatief kan zijn, telt een kwartaal zonder waarde als nul
(`afgeleid`) wanneer de aanwezige EODHD-kwartalen al binnen die marge optellen tot het
jaar. Andere EODHD-kwartaalwaarden tellen niet (bronregel `esef-leidend-4`). Een documentjaar
zonder ESEF- of EODHD-waarde telt automatisch, ook een handmatige documentwaarde.
Documentkwartalen tellen via dezelfde jaarsom; sluiten ze binnen de marge op het ESEF- of
documentjaar, dan tellen ze ook boven afwijkende EODHD-kwartalen, en is het EODHD-verschil
informatief. De marge van een automatisch gelezen documentwaarde is de helft van het laatste
getoonde cijfer maal de schaal; een handmatige documentwaarde heeft geen marge (bronregel
`esef-leidend-5`). Kwartalen met waarden uit verschillende bronnen tellen ook via de jaarsom:
per kwartaal de beste waarde (bevestigd, anders document, anders EODHD), mits minstens één
uit een document komt; dan mag ook een leidend EODHD-jaar het anker zijn en is een afwijkende
EODHD-waarde informatief (bronregel `esef-leidend-6`). De gebruiker kiest expliciet bij een inhoudelijk conflict of
correctie. Een documentwaarde binnen 0,5% bevestigt de ESEF-, SEC- of EODHD-waarde, die blijft
tellen (bronregel `esef-leidend-7`); een grotere afwijking blijft een conflict totdat die is afgehandeld.
Een mislukte inhoudelijke controle blokkeert alleen afhankelijke berekeningen; een geldige
documentwaarde gelijk aan eenduidig ESEF, of een expliciete documentcorrectie, houdt die
combinatie bruikbaar. Een bestaande keuze
blijft boven automatische selectie gelden. De bronregels staan in de
[canonical-validatie, besluiten 8 en 9](aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur)
(aanscherping na de strategische intake van 11 november 2026; implementatie volgt).
Ongeldige perioden, eenheden of waarden worden vóór opslag afgewezen volgens het
getypeerde gegevenscontract. Deze functie is geen spreadsheet- of formulierplatform.

Een nieuwe import overschrijft geen handmatige waarneming of selectie. Een afwijking
met een expliciete keuze en inhoudelijk tegenbewijs worden als conflict zichtbaar;
een EODHD-verschil tegenover automatisch gebruikte ESEF blijft informatief.
Opnieuw kiezen maakt een nieuw snapshot.
Intrekken van een keuze verwijdert geen historie. Alleen het definitief verwijderen van
het document onder een waarneming neemt de ingetrokken keuzes op die waarneming mee; een
niet-ingetrokken keuze houdt dat verwijderen tegen. Eerdere analyses behouden hun
opgeslagen selectie; een aanvulling verandert nooit stilzwijgend een oude uitkomst.

### Documentinhoud en kwalitatief onderzoek

Het dossier ondersteunt vanaf fase 2 teksthoudende PDF's en aangeleverde tekst.
Bewaar het oorspronkelijke bestand of de aangeleverde tekst met een bronrevisie;
maak pagina-/passageverwijzingen voor zoeken en latere AI-invoer. Ontbrekende of
mislukte tekstextractie krijgt een zichtbare status. Een scan zonder tekst wordt
niet als gelezen gepresenteerd. OCR is geen MVP-vereiste; gecontroleerde handmatige invoer
blijft beschikbaar.

Tabellen in een jaarverslag of kwartaalbericht leest de tool zelf (spec documentcijfers,
eerste deel van F5.3). Na een geslaagde tekstextractie vraagt één headless beurt van een
taalmodel naar de vereiste combinaties die nog niet bruikbaar zijn. Evidence accepteert een
voorgestelde waarde alleen als regellabel en getoond getal samen op één regel van de genoemde
pagina staan, met kolomkop, valuta en zo nodig het schaalwoord, en het getal een toegestane
notatie heeft. Een geaccepteerde waarde wordt een documentwaarneming met de pagina als
vindplaats en haar bewijs; ze telt volgens `esef-leidend-5`. "Cijfers opnieuw lezen" start een
nieuwe run, die alleen waarden vervangt waarvoor ze een andere waarde levert.

"Rapporten zoeken" (spec rapporten-zoeken, eerste deel van F5.7) is zo'n expliciete
onderzoeksactie. Eén klik per aandeel laat een headless beurt met alleen de zoektool van de
provider de kwartaalberichten en jaarverslagen noemen voor de perioden met een open vereiste
combinatie. AIMM haalt elke kandidaat zelf op via `WebSource` en voegt hem toe zoals een
document vanaf een URL; tekstextractie en cijfers lezen volgen vanzelf. Een figure-run leest
alleen een document waarvan de eerste pagina de naam van de onderneming noemt.

Een document mag de eigenaar echt verwijderen zolang niets blijvends het gebruikt: geen
niet-ingetrokken keuze op een waarneming ervan, geen snapshot met zo'n waarneming als bron
en geen citaat in een analyse. Dan verdwijnen in één transactie het document met tekst,
herkomst, intrekking en cijferruns en alle waarnemingen erop (ook ingetrokken) met hun
ingetrokken keuzes; het blok noemt vooraf de aantallen. Bestaat zo'n tegenhouder, dan wordt
het document ingetrokken en niet gewist, en noemt het blok wat eerst weg moet. De bouwstap
die een nieuwe blijvende verwijzing naar een document invoert, bouwt die blokkade mee.
Een verwijzing vanuit een bewerkbare onderzoeksnotitie is hierop de uitzondering:
die beschermt het document niet tegen verwijderen. De notitie behoudt de verwijzing
en toont "bron niet meer beschikbaar". Verwijzingen vanuit blijvende vastleggingen
blijven het document beschermen, ook als een notitie ernaar verwijst. Zie
[onderzoeksnotities en analysegebruik](#onderzoeksnotities-en-analysegebruik).

Fase 5 gebruikt geselecteerde bronpassages voor kwalitatief onderzoek: onder meer
jaarverslagen, managementtoelichting, concurrentie en recente ontwikkelingen.
Gericht webonderzoek is een expliciete onderzoeksactie, uitsluitend wanneer de
gekozen CLI-route daarvoor aantoonbaar ondersteuning biedt. Anders kan de gebruiker
bronmateriaal aanleveren; presenteer dan geen niet-uitgevoerd webonderzoek als actueel.
Geen algemene crawler, nieuwsplatform of automatische onderzoeksstroom.

Bewaar gebruikte passages lokaal met bron-ID/revisie, titel, URL indien van
toepassing, ophaal-/aanlevertijd en bekende publicatiedatum. Onbekende publicatiedata
blijven onbekend. Een URL of zoekresultaatsnippet alleen bewijst niet dat de onderliggende
publicatie is gelezen. Een analyse verwijst naar de daadwerkelijk gebruikte passages;
bij PDF's tevens naar pagina's. Onderscheid bronuitspraken van eigen gevolgtrekkingen.
Deze onderzoeksroute vervangt de expliciete leveranciersimport niet en mag geen verborgen
leveranciersaanroepen in het financiële leespad introduceren.

### Modulegrenzen

Iedere module bezit zijn eigen opslag en biedt een beperkte publieke API met getypeerde gegevenscontracten. Andere modules gebruiken geen interne ORM-modellen, SQL-tabellen of bestanden van die module. Afhankelijkheden blijven acyclisch.

Application vraagt snapshots op, stelt onderzoekscontext samen, laat scenario’s berekenen en koppelt de resultaten aan een analyse. Analytics verwerkt expliciete invoer en kent geen LLM of leveranciers-API. De pure rekenkern kent ook geen database; opslag van rekenruns gebeurt via de adapter van Analytics.

Er komt geen algemene Memory-module of omvangrijke `shared`-module. Gedeelde basistypen blijven beperkt tot bijvoorbeeld identifiers, valuta, bedragen en tijdstippen.

## 4. De skills worden twee workflows

**`$waarde`** onderzoekt en berekent de samenhang tussen bedrijfsprognose, financiering, economische eindwaarde en persoonlijke instapgrens. De uitkomst is een voorwaardelijke waarderingsanalyse, geen automatisch koopadvies.

**`$aandeel`** voegt bedrijfskwaliteit, concurrentie, voorlopende indicatoren, tegenbewijs en de volledige beleggingsafweging toe. De workflow gebruikt dezelfde financiële functies en scenario-inputs als `$waarde`.

Application voert de workflows uit. Equity Intelligence bewaart hun inhoudelijke analyses. Analytics levert alle berekeningen. Presentation is aanvankelijk onderdeel van Application en gebruikt bestaande rapporttemplates.

`$aandeel` roept niet de volledige `$waarde`-workflow als geneste skill aan. Beide gebruiken dezelfde publieke functies. Een waardeanalyse kan binnen hetzelfde dossier worden uitgebreid tot een volledige aandeelanalyse, met behoud van bron- en rekenversies.

### Combineerbare analyseprofielen

Beide workflows gebruiken één financiële rekenkern met vier configureerbare analyseprofielen. De economische basis blijft toekomstige kasstromen, benodigde investeringen, risico en aankoopprijs. De profielen bepalen welke gegevens, onderzoeksvragen, aannames en stresstests extra aandacht krijgen.

| Profiel | Onderzoek en benodigde onderbouwing | Kenmerkende stresstest |
|---|---|---|
| **Volwassen** | Houdbaarheid van omzet, marges en kasstromen; onderhoudsinvesteringen, schuld en ruimte voor dividend en aandeleninkoop | Structurele winstdaling, hogere onderhoudsinvesteringen en minder uitkeringsruimte |
| **Groei** | Klantbehoud en marktaandeel waar relevant, schaalbaarheid, herinvesteringen, toekomstige marges, financiering en verwatering; expliciet pad naar volwassen groei | Tragere groei, later margeherstel en extra kapitaalbehoefte, gezamenlijk doorgerekend |
| **Cyclisch** | Positie in de cyclus, capaciteit, prijzen, volumes, investeringsdruk en genormaliseerde winstgevendheid | Een langere neergang en lagere prijzen of benutting, inclusief liquiditeit tijdens het dal |
| **Herstel** | Oorzaken van zwakte, concrete herstelmaatregelen, toetsbare mijlpalen, kosten, tijd en financieringsruimte | Vertraagd of uitblijvend herstel, extra kosten en benodigde financiering |

Profielen zijn combineerbaar: een onderneming kan bijvoorbeeld zowel groeiend als cyclisch zijn. De keuze wordt per analyse gemotiveerd en is aanpasbaar. Het etiket ‘waardeaandeel’ volgt niet automatisch uit een lage multiple; een groeibedrijf kan eveneens ondergewaardeerd zijn. Waardering tegenover de koers blijft een uitkomst van de analyse.

Groei, marges en herinvesteringen worden gezamenlijk onderbouwd. Toets of het rendement op extra investeringen boven de bijbehorende kapitaalkosten ligt; omzetgroei alleen is geen bewijs van waardecreatie. Bij volwassen en cyclische bedrijven wordt getoetst of de gebruikte winst en kasstroom duurzaam of genormaliseerd zijn. Een lage multiple op piekwinst is geen zelfstandig koopsignaal.

Een groeipad of herstel kan een langere bedrijfsprognose N vereisen om een onderbouwde eindfase te bereiken. De aandeelhoudershorizon H blijft afzonderlijk. De profielen gebruiken dezelfde vier scenario's, kas- en aandelenbrug, liquiditeitstoets en rapportindeling. Een profiel wijzigt de persoonlijke rendementseis niet automatisch; afwijkingen en modelkapitaalkosten worden afzonderlijk gemotiveerd.

Voor de MVP volstaan vier vaste, combineerbare configuraties binnen Equity Intelligence. Application past de geselecteerde onderzoeksvragen en controles toe; Analytics ontvangt expliciete financiële invoer en voert de gemeenschappelijke berekeningen uit. Er komt geen afzonderlijke profielmodule of generieke regelengine. Bij een combinatie worden overlappende controles samengevoegd en conflicterende aannames expliciet opgelost. Ontbrekende profielgegevens blijven zichtbaar.

### Eén financieel contract

De [kennisborging](aimm_kennisborging.md) beschrijft hoe vakbronnen, korte
methodebeschrijvingen, onafhankelijke rekenreferenties en een inhoudelijke
beoordeling dit contract onderbouwen. Begin met de benodigde methodeset voor
Ahold; een skillinstructie is op zichzelf geen bewijs van financiële juistheid.

**Vakbron, besluit Erwin, 21 november 2026.** Financiële methodes in AIMM rusten op
Aswath Damodaran (NYU Stern): zijn boeken, collegestof en rekenbladen. De skill is
uitvoering en praktijk, geen vakbron. Elke geldige regel in bijlage A noemt een vindplaats
bij Damodaran, of heet "alleen skill". Wijkt de skill af, dan volgt AIMM Damodaran, tenzij
een andere benoemde vakbron de afwijking draagt. Zijn rekenbladen dienen als onafhankelijke
rekenreferentie; ze komen niet in Git. Methodes zijn vervangbaar: een nieuwe methode is een
nieuwe functie naast de bestaande, op dezelfde jaarbrug.

**Methodebesluit.** De [statustabel van bijlage A](#statustabel) legt de geldige
rekenregels, de skillbron en de bouwmomenten vast. De applicatie vereist geen
blijvende runtime-toegang tot de skill.

Latere skillwijzigingen worden gecontroleerd verwerkt: onderscheid financiële
berekeningen/beslisbeleid, onderzoeksinstructies en presentatie; pas alleen de
betrokken onderdelen aan en verifieer hun gevolgen. Geen automatische wijziging
van actieve runs, gebruikersnormen of historische analyses. Iedere analyse bewaart
de skillbronversie met commit of inhoudshash en de toegepaste AIMM-methode-, reken-,
instructie- en presentatieversies. Een herberekening wordt een nieuwe analyseversie.
Een gewijzigde PDF-indeling verandert niet op zichzelf de financiële methode.

De volgende afspraken vatten de productscope samen. Voor de toepasbaarheid van
de rekenregels en voor de rekengevallen geldt de [statustabel](#statustabel).

| Onderwerp | MVP-afspraak |
|---|---|
| Horizon | Onderscheid aandeelhoudershorizon **H** en expliciete bedrijfsprognose **N**; N is minimaal H en volgt de economische ontwikkeling. Standaard H is vijf jaar, tenzij expliciet anders gekozen. |
| Waardebegrippen | Bewaar economische waarde vandaag **V0**, modelverkoopwaarde **P[H]**, persoonlijke modelprijs en uiteindelijke koopgrens afzonderlijk. De persoonlijke modelprijs van de huidige `$waarde`-hulp mag niet als V0 worden hernoemd. |
| Rendementseis | Het beslisprofiel levert q (10%) en de houdgrens (5%) nominaal per jaar vóór persoonlijke belasting en kosten, in de rekenvaluta. Modelkapitaalkosten zijn afzonderlijke aannames. |
| Tegenwind | Scenario’s hebben vier vaste rollen: negatief, bescheiden tegenvaller, basis en positief. De aanvaardbare uitkomst per scenario wordt vóór berekening onderbouwd vastgelegd. Geen automatisch universele verliesgrens. |
| Tijdpaden | Sla volledige jaarreeksen op. Ankerwaarden zijn toegestaan als de omzetting naar tussenjaren expliciet en reproduceerbaar is. Toets waar materieel vertraagd herstel. |
| Kasstromen | Verbind operationele prestaties, capex, afschrijvingen, belasting, werkkapitaal, schuld, SBC, uitkeringen en aandelen. Geen dubbeltelling van cash, schuld of inkoop. |
| Liquiditeit | Onderscheid financieringstekort, tekort tegenover de benodigde buffer en ontbrekende tussentijdse toets. Een ongedekte variant draagt geen bruikbare koopgrens; maatregelen worden eerst doorgerekend. |
| Eindfase | Gebruik een expliciete, passende eindwaarderingsmethode. Splits de operationele en financiële waardebijdrage; benoem herwaarderingsafhankelijkheid. |
| Advies | Analytics berekent drempels en toetsuitkomsten. Equity Intelligence motiveert de plausibiliteit en het aandeeloordeel. De gebruikersbeslissing blijft afzonderlijk. |

Voor H vóór N ondersteunt de hoofdroute een expliciete vervolgwaarde. Een berekening
buiten de ondersteunde modelvorm krijgt een duidelijke beperking.

De eerste modelvorm ondersteunt gewone niet-financiële ondernemingen met expliciete bedrijfs-, schuld-, cash- en aandelenpaden. Banken, verzekeraars, complexe holdings, liquidaties en volledige optie- of converteerbare-instrumentmodellen vallen buiten de eerste oplevering. Relevante niet-ondersteunde claims mogen niet stilzwijgend verdwijnen.

De [statustabel van bijlage A](#statustabel) bepaalt welke definities, formules en
voorbeelden uit het financieel reken- en besliscontract van toepassing zijn.

## 5. Het geheugen vanaf dag één

| Informatie | Eigenaar |
|---|---|
| Feiten, brondocumenten, gerealiseerde bedrijfsresultaten | Evidence |
| Externe analistenramingen en managementverwachtingen | Evidence, met type, bron en moment; herkenbaar als verwachting |
| Rekeninvoer, modelversie, uitkomsten en gevoeligheden | Analytics |
| Analyses, aannames, theses, forecasts, risico’s en katalysatoren | Equity Intelligence |
| Bewerkbare onderzoeksnotities per aandeel | Equity Intelligence; alleen actuele inhoud, geen versiegeschiedenis |
| AI-beoordelingen en eventueel aangeleverde vergelijkingen | Equity Intelligence, met model- en contextverwijzingen |
| Gesprekshistorie | Conversations, met verwijzingen naar bron-, reken- en analyseversies en relevante runs |
| Technische AI-uitvoering | Application: runs, pogingen, tooluitvoering, contextsnapshots en events; optionele gesprekverwijzing |
| Aanbevelingen en afzonderlijke gebruikersbeslissingen | Equity Intelligence |
| Evaluaties en voorlopige observaties over eigen beleggingsgedrag | Equity Intelligence, gekoppeld aan de betreffende forecasts en beslissingen |

Een analyseversie verwijst minimaal naar het effect, de peildatum, gebruikte evidenceversies, aannames, beslisprofiel, geselecteerde analyseprofielen met configuratieversie en motivatie, rekenrun, workflowversie, AI-uitkomst en eventuele vorige analyseversie. Bewaar ook de toegepaste profielcontroles en hun uitkomsten. Leg bij een herziening vast wat veranderde en waarom, inclusief een gewijzigde profielkeuze. Dossier en tijdlijn zijn samengestelde weergaven via publieke modulecontracten.

Een toetsbare forecast heeft een maatstaf, definitie, eenheid, doelperiode, verwachte waarde of bandbreedte en een evaluatiecriterium. Een waarschijnlijkheid is optioneel en hoort bij een afgebakende gebeurtenis; onderzoekszekerheid is niet automatisch een kanspercentage.

### Onderzoeksnotities en analysegebruik

Besluit van 12 november 2026: onderzoeksnotities in fase 2 zijn bewerkbaar en
definitief verwijderbaar. De primaire werkwijze is een notitie per onderzoeksvraag,
met verwijzingen naar pagina's of passages van documenten van hetzelfde effect.
Een revisienummer beschermt tegen ongemerkt overschrijven; het bewaart geen eerdere
inhoud. Deze notities bereiden analyse voor en vormen op zichzelf geen blijvende
geschiedenis van redeneringen en beslissingen.

Zodra een latere analyse een notitie gebruikt, bewaart AIMM de daadwerkelijk gebruikte
notitietekst en bronpassages onveranderlijk bij de analyseversie, met hun herkomst
(notitie-ID/revisie en bron-ID/revisie/positie). Equity Intelligence bezit de
vastgelegde notitietekst; Evidence bezit de blijvend beschikbare bronpassages.
Alleen verwijzen naar de actuele notitie of alleen de analyseconclusie bewaren
volstaat niet. Wijzigen of verwijderen van de oorspronkelijke notitie verandert
de vastgelegde onderbouwing niet. De bouwstap die notities als analyse-invoer gebruikt,
bouwt dit behoud mee; F2.2 bouwt deze analysefunctie niet.

Vóór analysegebruik kunnen kladtekst en aangehaalde bronnen verloren gaan.
Een verdwenen bron blijft zichtbaar als ontbrekend en geldt niet als gelezen bewijs.

### Historie en beschikbaarheid

Bronwaarnemingen bewaren verslagperiode, publicatiemoment, aantoonbaar beschikbaarheidsmoment en ophaalmoment voor zover bekend. Onderscheid wat publiek bekend kon zijn van wat AIMM daadwerkelijk had opgehaald en gebruikt. Een onbekend publicatiemoment wordt niet ingevuld met het einde van het boekjaar.

Correcties en restatements worden nieuwe versies met verwijzing naar de vorige. Bestaande analyses blijven verwijzen naar hun oorspronkelijke invoer. Bewaar conflicterende bronnen en de reden voor de gekozen normalisatie. Ontbrekend is niet nul.

Bewaar oorspronkelijke AI-antwoorden, gebruikte contextreferenties, prompt-/workflowversie en modelidentificatie. Een nieuwe modelaanroep is geen reconstructie van een oud antwoord. Een retrospectieve analyse met een modern model is evenmin bewijs van een destijds uitgevoerde beoordeling.

### Lichte CQRS en revisies

Scheid commands voor wijzigingen van queries voor dossiers en vergelijkingen, binnen dezelfde applicatie en database. Gebruik onveranderlijke, vastgelegde revisies en betekenisvolle events zoals `AnalysisPublished`, `ThesisRevised` en `DecisionRecorded`.

De revisies en modulegegevens zijn de gezaghebbende opslag; de events ondersteunen tijdlijn en audit. Alle toestand hoeft niet uit een eventstream te worden gereconstrueerd. Sla een databasewijziging en haar bijbehorende event in dezelfde transactie op. Afzonderlijke eventsystemen, projectiedatabases en volledige event sourcing zijn geen MVP-vereiste.

## 6. Technische uitvoering

| Onderdeel | MVP-keuze |
|---|---|
| Architectuur | Modulaire monoliet, één repository, publieke modulecontracten en ports/adapters |
| Backend | Python en FastAPI; getypeerde, deterministische rekenfuncties blijven onafhankelijk van het HTTP-framework |
| Frontend | TypeScript en Next.js App Router |
| Operationele opslag | PostgreSQL voor modulegegevens, canonieke waarnemingen, metadata, analyseversies, rekenruns en jobs |
| Database-integratie | SQLAlchemy volgens Data Mapper; opslagmodellen blijven intern volgens de codestandaard |
| Databasemigraties | Alembic met één geordende migratiegeschiedenis, gecontroleerde wijzigingen en expliciete uitvoering |
| Bronbestanden en bijlagen | Eigen Docker-volume; metadata en relatieve referenties in PostgreSQL. Bedrijfsdata en historie blijven in PostgreSQL. Geen object-store in versie 1. |
| Gegevensaanvoer | Eén leveranciersadapter (EODHD) binnen Evidence, aangevuld met bronrapportages en gecontroleerde bestands-/handmatige invoer |
| AI | Codex CLI en Claude Code via abonnementen, Codex eerst; native sessies en kleine adapters in Docker. AIMM beheert runs en dossierinformatie; de CLI beheert de agentlus en modelcontext |
| Achtergrondwerk | Python-worker met PostgreSQL-jobs bij de eerste echte langdurige taak, uiterlijk bij chat; geen worker in het ontwikkelfundament. Cron volgt pas bij periodieke taken. |
| Zoeken | Tiptap-JSON in JSONB; afgeleide leesbare zoektekst en tsvector met GIN, gecombineerd met relationele filters en expliciete NL/EN-taalconfiguratie volgens de techstack. Semantisch zoeken valt buiten de MVP. |

PostgreSQL is vanaf de MVP de operationele database, in lijn met het oorspronkelijke stackdocument. De tijdelijke keuze voor MySQL vervalt. Relationele opslag en JSONB passen bij het groeiende geheugen van feiten, analyses en modeluitvoer. We kiezen PostgreSQL direct om een latere databasemigratie te vermijden. pgvector is geen MVP-afhankelijkheid.

Modelleer belangrijke financiële velden, identifiers en datums expliciet. Gebruik JSONB voor onder meer scenario-inputs, modeluitvoer en aanvullende metadata; bepaal indexen vanuit concrete zoekvragen.

Per dataset is één opslag gezaghebbend. Exports of queryweergaven zijn herkenbaar afgeleid; dezelfde gegevens hebben niet twee onafhankelijke waarheden. Brondocumenten en ruwe payloads krijgen een versie of inhoudshash en worden vanuit Evidence gerefereerd.

EODHD is een leverancier, geen domeinmodel. Leveranciersvelden worden aan de rand vertaald naar eigen contracten. Dekking, toegang, definities en tijdigheid worden met echte voorbeeldgegevens getoetst. Een onvolledige leverancier mag het gecontroleerd aanvullen van een dossier niet blokkeren.

Jobs hebben een zichtbare status, begrensde retries en veilige hervatting na een onderbreking. Claim taken atomair in een korte PostgreSQL-transactie, bijvoorbeeld met `SELECT ... FOR UPDATE SKIP LOCKED`; voer het langdurige werk buiten die transactie uit. Dubbele uitvoering veroorzaakt geen dubbele publicatie of stilzwijgende overschrijving. Geheimen blijven in de runtimeconfiguratie en komen niet in analysebestanden of logs.

FastAPI, SQLAlchemy/Data Mapper en Alembic zijn vastgesteld. De nog open voorstellen voor
ontwikkeltooling en uitvoering staan in het implementatieplan; leg
concrete ondersteunde versies vast vóór de eerste build. Hosting valt buiten het
ontwikkelfundament. Bij online gebruik hoort toegang voor de eigenaar bij de
eerste deployment.

## 7. Bouwvolgorde

Het [plan van aanpak](aimm_plan_van_aanpak.md) beheert de fasevolgorde en verifieerbare
opleveringen. Het vervangt de eerdere stappenindeling in dit hoofdstuk. Dit MVP
blijft eigenaar van productscope en financieel contract; het implementatieplan
werkt de technische inrichting van het fundament uit.

Dossieropbouw komt vóór financiële analyse. Gebruik Ahold als eerste praktijkdossier
voor de gecontroleerde berekening; Micron, voor de bredere toetsing van cycliciteit
en investeringsdruk, volgt na de MVP. Deze dossiers zijn gebruikscases; bekende boekhoudkundige
complexiteit moet expliciet worden behandeld. Kleine fictieve gevallen leveren
onafhankelijk controleerbare rekenuitkomsten. Alibaba blijft een latere uitbreiding
voor segmenten, ADS-conversie en complexere financiering.

Registratie en bronversies beginnen bij de introductie van de betreffende gegevens;
analyseversies bij de eerste berekeningen. De laatste fase voegt de volledige
vergelijkings- en evaluatiebediening toe. De [todo-lijst](aimm_todo.md) beheert de
voortgang zonder een tweede takenlijst in dit document.

## 8. Oplevercriteria

De onderstaande eigenschappen beschrijven de MVP-brede acceptatie. Voor financiële
criteria geldt de [statustabel van bijlage A](#statustabel). Het plan van aanpak
verdeelt de realisatie over fasen. De toepasselijke eigenschappen moeten aantoonbaar werken.

1. **Identiteit en bron:** ieder beslissend cijfer is gekoppeld aan de juiste onderneming, periode, valuta, eenheid en bronversie; materiële ontbrekende gegevens zijn zichtbaar.
2. **Reproduceerbaarheid:** dezelfde vastgelegde invoer en rekenversie leveren binnen vastgelegde numerieke tolerantie dezelfde uitkomst.
3. **Financiële aansluiting:** kas-, schuld- en aandelenbruggen sluiten. Uitkeringen, SBC, inkoop, eindcash en claims worden eenmaal verwerkt.
4. **Horizon:** alleen H veranderen wijzigt bij hetzelfde economische pad en dezelfde waarderingsaannames niet V0; P[H] en horizonrendement worden wel opnieuw berekend.
5. **Prijsgevoeligheid:** alleen de aankoopkoers veranderen wijzigt het rendement en de toetsuitkomst, niet stilzwijgend de bedrijfsprognose of het inkoopbeleid.
6. **Financierbaarheid:** ongedekte cashtekorten en vereiste buffertekorten werken door in de bruikbaarheid van koopgrenzen. Alleen jaarlijkse toetsing wordt niet als bewezen tussentijdse liquiditeit gepresenteerd.
7. **Besluitvorming:** normen staan vooraf vast. Een geslaagde rekenidentiteit of voldoende basisrendement levert niet automatisch KOPEN op. Klein of gefaseerd kopen herstelt geen gefaalde verplichte voorwaarde.
8. **Herleidbaarheid:** een gewijzigde aanname levert een afzonderlijke variant op; de gebruiker kan het effect op waarde, rendement en liquiditeit bekijken.
9. **Geheugen:** een nieuwe analyse overschrijft de vorige niet. Aanbeveling, eigen beslissing en latere uitkomst zijn afzonderlijk herkenbaar.
10. **Evaluatie:** geparkeerd in [Na de MVP](aimm_na_mvp.md#oplevercriteria-uit-mvp-8).
11. **Rapportage:** scherm en CLI gebruiken dezelfde run en definities. Economische waarde, persoonlijke koopgrens en conditionele verkoopwaarde worden niet verwisseld.
12. **Architectuur en herstel:** modulegrenzen zijn met importcontroles bewaakt. Een back-up van de database kan worden hersteld; bronbestanden en sessies gaan pas in de back-up mee zodra AIMM ze opslaat ([back-upbeleid](aimm_techstack.md#back-up--vastgesteld)).
13. **Analyseprofielen:** geparkeerd in [Na de MVP](aimm_na_mvp.md#oplevercriteria-uit-mvp-8).
14. **Chat:** geparkeerd in [Na de MVP](aimm_na_mvp.md#oplevercriteria-uit-mvp-8).

Rekentests toetsen identiteiten en randgevallen. Praktijkdossiers toetsen of brongegevens, modelkeuzes en beperkingen inhoudelijk aansluiten. Een geautomatiseerde test bewijst niet dat een toekomstaanname juist is.

## 9. Bewust buiten de MVP

Geparkeerd op 22 november 2026, met de oorspronkelijke eisen: efficiënte actualisatie,
Micron en SEC-XBRL, AI-dialogen, forecastevaluatie, rapport en export, analyseprofielen en
het opschonen van de code; zie [Na de MVP](aimm_na_mvp.md).

Automatische opportunity discovery, brede screening, volledige portefeuilleadministratie, brokerkoppelingen, orderuitvoering, technische handelssystemen, zelfstandige macro- en sectorplatforms, een multi-model AI-consensusengine en automatisch aanpassen van strategieën komen later.

De MVP kan externe verwachtingen en individuele AI-beoordelingen bewaren, maar claimt daarmee nog geen AI-consensus. Persoonlijke patronen blijven voorlopige observaties; er wordt nog geen bewezen voorspellende waarde of zelflerend rendementssysteem geclaimd.

Redis, Celery, Kafka/RabbitMQ, aparte zoek- of vectordatabases, agent- en workflowplatforms, Kubernetes en microservices zijn niet nodig voor deze oplevering. Volledige event sourcing wordt alleen later heroverwogen bij een concrete behoefte.

## 10. Besluit en basisdocumenten

**We bouwen een bruikbare analysecirkel met een blijvend geheugen: Securities, Evidence, Analytics, Equity Intelligence en Conversations, verbonden door een dunne Application-laag.** `$waarde` en `$aandeel` zijn de eerste workflows; chat gebruikt eerst Codex CLI via het ChatGPT-abonnement, daarna ook Claude Code via het Claude-abonnement, en dezelfde publieke analysecontracten. De MVP gebruikt Python, TypeScript/Next.js en PostgreSQL. Python verwerkt de gegevens; PostgreSQL bewaart lokale bedrijfsdata en historie, een eigen Docker-volume bewaart bronbestanden en bijlagen. Financiële methoden en rekenruns zijn versieerbaar; historie wordt vanaf de eerste gebruikscyclus bewaard.

Deze MVP-afbakening concretiseert de grotere AIMM-visie. Bij verschillen in module-indeling, ontwikkelvolgorde of databasekeuze geldt voor de eerste oplevering dit document. De definitie blijft de productrichting; het stackdocument blijft de technische basis. De databasekeuze is weer in lijn met dat document: PostgreSQL.

Gebruikte basis:

- `aimm_definition.md` / `aimm_definition(1).md` — inhoudelijk identieke aangeleverde productdefinitie.
- `aimm_techstack.md` — techstack en architectuuronderbouwing, 30 september 2026.
- `$aandeel` versie 2.5.21 en `$waarde` versie 3.0 — uitgangspunten voor onderzoek en rekenfuncties; verschillen worden via het gezamenlijke contract opgelost.
- Ontwerpbespreking van 20 oktober 2026 — KISS-modulekeuze, eigenaarschap van geheugen, lichte CQRS, onveranderlijke revisies en PostgreSQL als operationele database vanaf de MVP.

Deze vastlegging definieert de te bouwen MVP; zij betekent niet dat de software of de koppelingen al zijn gerealiseerd.

---

## Bijlage A — Financieel reken- en besliscontract

**Contractversie 2.0 · 21 november 2026**

**Bronset.** Skill `aandeel` 3.57.2 (`/opt/dev/aim/naslag/aandeel-3.57.2-export.zip`,
SHA-256 `ccf7b8161904d0399d4f3e0eff58b5c8399f9fbd91d7cea4524821eb5ba23f44`),
het [herontwerp](price_quality_analysis/herontwerp_kwaliteit_prijs.md),
de [specificatie](price_quality_analysis/aimm_kwaliteit_prijs_specificatie.md) en
het [rekenprotocol](price_quality_analysis/skill/rekenprotocol.md).
Aswath Damodaran is de leidende vakbron volgens het [besluit van Erwin van 21 november 2026](#eén-financieel-contract).

### Statustabel

De tabel bepaalt de geldigheid van A.1–A.14. De nummers in de kolom Bouwmoment
verwijzen naar de opdrachten. **Nieuw** vraagt AIMM-logica. Een genoemde
hulpfunctie dekt uitsluitend de aangegeven deelberekening. In de kolom Vakbron
verwijzen hoofdstukken naar Damodarans [*Investment Valuation*, 3e editie][iv].

| Onderdeel | Status en regel | Bron | Bouwmoment | Uitvoering | Vakbron |
|---|---|---|---|---|---|
| A.1 Bronbasis en keuzes | **Gewijzigd · bronbasis en norm.** Contract 2.0 gebruikt bovenstaande bronset en q uit het beslisprofiel (voor Erwin 10% nominaal per jaar vóór persoonlijke belastingen en kosten, in de rekenvaluta). H en N blijven afzonderlijk, met vier vaste scenariorollen en V0 los van de persoonlijke modelprijs. | [MVP §4](#eén-financieel-contract), [protocol §1][rp1] | 6 | **nieuw** | **alleen skill** |
| A.2 Notatie, tijdas en invoer | **Geldig · modelbasis en validatie.** A.2 legt eenheden, aandelenbasis, tijdstippen, herkomst, volledige jaarpaden en geldige invoer vast voor de jaarbrug en waardering. | [protocol §1][rp1] | 6 | **nieuw** | **alleen skill** |
| A.3 Aannames en scenario's | **Geldig · vier samenhangende jaarpaden.** Negatief, Bescheiden tegenvaller, Basis en Positief leveren expliciete jaarwaarden. <br> **Geldig · onderbouwing.** De zichtbare onderbouwing concentreert zich op maximaal drie kernaannames. Bij multipleverkoop zijn de verkoopmultiple en kₑ kernaannames. Bij P/FCFE-verkoop neemt de core-FCFE-referentie de plaats van de verkoopmultiple in. kₑ bepaalt V0, de economische kruistoets en de omslag-kₑ. K(q) volgt uit q en de gekozen verkoop. | Jaarpaden: [protocol §1][rp1]. Onderbouwing: A.3, [herontwerp §5][ho5]. | Jaarpaden 6. Onderbouwing 8. | Jaarpaden **nieuw**. | Beide **alleen skill**. |
| A.4 Jaarbrug | **Geldig · winst, kas, schuld, aandelen en dividend.** De jaarbrug van A.4 sluit op expliciete jaarstromen met rente over openingssaldi en verwerking van uitkeringen en transacties op jaarultimo. | A.4, [protocol §1][rp1], [hergebruiktabel][reuse] | 6 | **nieuw**. Hulpfuncties `financial_builders.py:operating_cash` voor kas vóór schuldmutaties zonder overige correcties en `financial_builders.py:capital_step` voor een aangeleverde uitkering en één emissiestroom. | H10 en H14 voor de FCFE-brug vanuit winst, herinvestering en nettoschuld. Jaarultimo-, uitkerings- en aandelenregels **alleen skill**. |
| A.5 Capex, herinvestering, SBC en cashbeleid | **Geldig · jaarinvoer, SBC en cashbeleid.** Het gekozen capex- en D&A-pad, één expliciete SBC-afwikkeling en vasthouden, inkoop of dividend boven de buffer bepalen de fysieke cash- en aandelenstromen in A.4. <br> **Geldig · operationele herinvestering.** Nettoherinvestering = capex − D&A + ΔWC, met g = (nettoherinvestering / NOPAT) × ROIIC als diagnose bij een passende stabiele operationele basis. | Jaarinvoer, SBC en cashbeleid: A.5, [protocol §1][rp1] en [§2.1][rp21]. Herinvestering: [protocol §2][rp2]. | Jaarinvoer, SBC en cashbeleid 6. Operationele herinvesteringsdiagnose later. | Jaarinvoer, SBC en cashbeleid **nieuw**, als deel van de A.4-brug. | Jaarinvoer, SBC en cashbeleid **alleen skill**. Herinvestering H11 en H12. |
| A.6 Liquiditeit | **Geldig · jaarstanden.** Toets beschikbare cash en een expliciet bufferpad op opening en jaarultimo: cash < 0 geeft financieringstekort, anders geeft cash onder de buffer een buffertekort, beide met het tekortbedrag. Zonder tussentijdse metingen blijft tussentijdse liquiditeit **niet vastgesteld**. <br> **Geldig · kostenproxy, subperioden en convenanten.** Een onderbouwde kostenproxy kan de buffer bepalen en een aparte toets met aangesloten kasstromen en contractuele definities kan tussentijdse of contractuele beperkingen aantonen. | Jaarstanden: A.6, [protocol §4][rp4], [protocol §4.2][rp42]. Kostenproxy, subperioden en convenanten: A.6, [protocol §4][rp4]. | Jaarstanden 6. Kostenproxy, subperioden en convenanten later. | Jaarstanden **nieuw**: de classificatie levert soort en bedrag, waar de exporthelper uitsluitend een booleaanse uitkomst levert. | Beide **alleen skill**. |
| A.7 Eindfase en waarderingsmethoden | **Geldig · FCFE per blijvend aandeel.** Hoofdroute voor V0 en P[H] via de economische eindfase op N en A.8. Normaliseer winst na rente en cash-equivalente SBC, gebruik b_E = g/R_E, FCFE[N+1] = NI_norm[N] × (1+g) × (1−b_E) en voeg op N uitsluitend overtollige cash toe. D[t] op uitkeerbaarheid heet capaciteitswaardering, naast feitelijk dividendbeleid. <br> **Gewijzigd · verkoopaanname.** P[H] uit FCFE is economische waarde. Voor gebruik als verwachte verkoopprijs in het rendement is een benoemde verkoopaanname vereist. <br> **Gewijzigd · kruistoets en eigen historie.** Verkoop centraal op H tegen EV/EBITDA bij P0 op het laatste afgesloten boekjaar. Gebruik voor het stresspad de laagste bruikbare waarneming van de eigen historische band. De verkoopmultiple is marktafhankelijk. De economische P[H] is een kruistoets. Gebruik EV inclusief leaseschuld bij EBITDA vóór leasekosten en EV zonder leaseschuld bij EBITDA na leasekosten. Historische EV/EBITDA bij EBITDA ≤ 0 krijgt geen multiple en vermeldt de reden. Alleen bruikbare waarnemingen vormen de band. Is EV/EBITDA onbruikbaar door EBITDA ≤ 0, beperkte vergelijkbaarheid of een ontbrekende band, kies dan in alle scenario’s, inclusief het stresspad, P/FCFE op H uit A.9. Impliciete eindfasemultiples op N blijven diagnostisch. <br> **FCFF vervallen bij een stabiele schuldpositie.** <br> **Geldig · FCFF bij wezenlijk veranderende schuldpositie.** Gebruik dan een consistente WACC, eindfase en brug naar eigen vermogen volgens A.7–A.8. <br> **Geldig · peers als extra vergelijkingsbasis.** Tot opdracht 10 volstaat de eigen historie. | FCFE: A.7–A.8, [protocol §2][rp2] en [besluit 21 november](#eén-financieel-contract). Verkoopaanname: [herontwerp §6][ho6]. Kruistoets en eigen historie: [herontwerp §6][ho6], [protocol §2][rp2], A.7 en besluit Erwin 21 november 2026. Beide FCFF-regels en peers: besluit Erwin 21 november 2026. | FCFE 6. Verkoopaanname 6. Kruistoets en eigen historie 8. FCFF vervallen bij een stabiele schuldpositie, FCFF bij veranderende schuldpositie later. Peers opdracht 10 (later). | FCFE-eindfase **nieuw**: terminale winstnormalisatie, herinvestering en cashbrug vereisen AIMM-logica. Verkoopaanname **nieuw**: leg de benoemde verkoopaanname vast die de verwachte verkoopprijs op H bepaalt. Die prijs is invoer voor het rendement en de persoonlijke modelprijs uit A.8. P[H] is de economische waarde uit FCFE en geldt alleen als verkoopprijs als de aanname haar daarvoor aanwijst. A.8 berekent de persoonlijke modelprijs door de dividenden en de gekozen verkoopprijs te disconteren tegen q. | FCFE H12 en H14. Multiples en leasebasis H15 en H18. Verkoopaanname en eigen historische band **alleen skill**. FCFF H15. Peers H17–18. |
| A.8 Waarde, horizon en kapitaalkosten | **Geldig · V0 en P[H].** Disconteer per blijvend aandeel de uitkeringen na H en P[N] naar H, en de uitkeringen tot en met H plus P[H] naar nul, op hetzelfde economische k_e-pad: één k_e, die van de run, in elk scenario en ook in de eindwaarde (A.7). Gebruik de bufferbasis en tel cash één keer. <br> **Geldig · persoonlijke modelprijs.** Disconteer D[t] tot en met H en de benoemde verkoopprijs op H tegen q. <br> **Gewijzigd · kapitaalkosten en alternatief.** k_e = Rf + bèta × ERP, met passende Rf voor valuta en nominale/reële basis. Gebruik centraal de ongeleverde sectorbèta zonder kascorrectie en herlever met bruto D/E op marktwaarde inclusief leases en het wettelijke belastingtarief van het land van vestiging: β = β_ongeleverd × (1 + (1 − tarief) × D/E). De eigen regressie is een kruistoets. Neem voor de kₑ-band het minimum en maximum van de vier combinaties van sectorbèta met en zonder kascorrectie en netto en bruto D/E. Rf en impliciete ERP (geldigheid valuta), ongeleverde sectorbèta en belastingtarief (geldigheid onderneming) zijn catalogusbegrippen, door een agent of de analist vastgelegd met bron en datum. Gebruik het impliciete indexrendement uit een bestaand snapshot als het opgeslagen is. Leid het anders af als Rf + impliciete ERP uit hetzelfde snapshot, met beide bronnen en de laatste van hun peildata. Vergelijk index en aandeel met een indexrendement van uiterlijk de peildatum van P0 en met dezelfde maat: het impliciete langetermijnrendement van A.9. Bij uitsluitend horizon-IRR voor het aandeel heet de vergelijking **beperkt vergelijkbaar**. <br> **Geldig · uitsplitsing eindwaardegewicht.** Gebruik dezelfde datum en waarderingsbasis en toon financiële middelen en claims afzonderlijk bij materieel belang. | V0, P[H] en eindwaardegewicht: A.8 en [protocol §2][rp2]. Modelprijs: A.8, [protocol §4.2][rp42]. Kapitaalkosten en alternatief: [protocol §1.1][rp11] en A.9. FCFF-variant volgt de FCFF-geldigheid uit de rij hierboven. | V0, P[H], modelprijs, kapitaalkosten en vergelijkingsmaat 6. Eindwaardegewicht later. | V0 en P[H] **nieuw**, met `model_result.py:phase_pv` als hulpfunctie voor contante waarde per ontvangst bij een gegeven fasepad. Modelprijs `model_result.py:required_return_price`. Kapitaalkosten en indexvergelijking **nieuw**. | V0, P[H] en eindwaardegewicht H12 en H14. Modelprijs **alleen skill**. Kapitaalkosten en impliciet indexrendement H7–8. Label bij beperkte vergelijkbaarheid **alleen skill**. |
| A.9 Rendement en kruistoetsen | **Geldig · horizon-IRR.** Los de IRR op waarbij P0 gelijk is aan de PV van conventionele ontvangsten en de gekozen verkoop op H. <br> **Geldig · impliciet langetermijnrendement.** Los r > g op zodat P0 gelijk is aan de PV van het volledig uitkeerbare pad tot N plus de perpetuïteit tegen r. <br> **Geldig · benodigde verkoop en marge.** Bij vast dividendpad geeft (P0 − PV_q(dividend)) × (1+q)^H de benodigde verkoop bij q of 0%. Tegen positieve V0 is de veiligheidsmarge 1−P0/V0, het opwaarts potentieel V0/P0−1 en de prijs bij marge m gelijk aan V0 × (1−m). <br> **Vervallen · P/FCFE op N zonder herwaardering.** De toepassing op N is vervangen door de vergelijking op H. <br> **Gewijzigd · P/FCFE op H zonder herwaardering.** Leg M_huidig op de peildatum vast uit de voor overtollige cash gecorrigeerde beurswaarde en de benoemde core-FCFE-referentie. Pas die multiple toe op de benoemde, vergelijkbare kasstroombasis van jaar H, voeg eenmaal passende overtollige cash op H toe en deel door S[H]. De economische waardering via N blijft afzonderlijk. Bij een core-FCFE-referentie of FCFE op H ≤ 0, of een negatieve verkoopprijs, krijgt de verkoop een status met reden. Elke nieuwe run toont de omslagmultiple per scenario met multipleverkoop, de gewogen omslagmultiple en de omslag-kₑ met status en reden. | IRR en impliciet LT-rendement: A.9 en [protocol §1.1][rp11], [§4][rp4]. Verkoop en marge: A.9, [protocol §1][rp1] en [§3][rp3]. Beide P/FCFE-regels: A.9, [herontwerp §6][ho6], besluit Erwin 21 november 2026. | Beide rendementen, benodigde verkoop en marge 6. Toepassing op N vervallen, kruistoets op H 8. | Horizon-IRR `model_result.py:return_at`. LT-rendement **nieuw** voor de afgebakende AIMM-reeks. Benodigde verkoop **nieuw**. Veiligheidsmarge `reverse_dcf.py:margin_of_safety`; opwaarts potentieel en margeprijs **nieuw**. | Horizon-IRR, verkoopdrempel en margerekenregels **alleen skill**. Impliciet langetermijnrendement H7 en H14 voor inversie van de DCF. Keuze van H voor de P/FCFE-kruistoets **alleen skill**. |
| A.10 Koopgrens, poorten en stress | **Vervallen · minimumregel.** A.10 gebruikt één gewogen prijsregel voor de koop- en houdnorm. <br> **Geldig · gewogen prijsgrens en rendement.** Voor r ∈ {q, houdgrens} geldt K(r) = Σ w_s × K_s(r), met K_s(r) = Σ D_s[t]/(1+r)^t + verkoop_s[H]/(1+r)^H, op daadwerkelijke tijdstippen. Toon K_s(q). Gebruik vier niet-negatieve analistgewichten in vaste scenariorollen, deel door hun som en geef bij nulsom een fout. Bereken gewogen IRR uit de op tijdstip gewogen ontvangsten en verkoop. <br> **Geldig · aparte poorten.** Ongedekte financiering en buffertekort blokkeren de grenzen, zone en q-toets. Beslissende lacunes zijn toelichting; grenzen, zone en afgeleide maten rekenen door (besluit Erwin, 2 december 2026). <br> **Geldig · modelzone.** Toets ongeronde gewogen IRR met de A.13-tolerantie. Vanaf q KOPEN, vanaf houdgrens HOUDEN, anders VERKOPEN. Statusvoorrang en koopadviestoelating volgen A.10. <br> **Geldig · stressverlies.** Voor het expliciet gekozen pad, ook bij gewicht nul, is L = 1 − (Σ D_stress[t] + verkoop_stress[H])/P0 zonder herbelegging. <br> **Geldig · positielimiet.** Gebruik min(verliesbudget/L, concentratiegrens) bij L > 0, anders de concentratiegrens. | Minimumregel: [MVP §4](#eén-financieel-contract), [herontwerp §6][ho6] en [specificatie, Niet overnemen in het rapport][reuse]. Gewogen uitkomsten, poorten, stress en positielimiet: [protocol §4.2][rp42]. | Gewogen uitkomsten en poorten 6. Stressverlies en positielimiet 8. Houdgrens en modelzone R1. | Gewichten en gewogen koopgrens **nieuw** met `model_result.py:required_return_price` voor K_s. De exportnormalisatie ondersteunt alleen gehele gewichten en `derive` vereist ander beleid. Gewogen IRR `weighted_results.py:aggregate_cashflows` en `model_result.py:return_at`. Modelzone `model_result.py:meets_return`. Poorten **nieuw**. | Alle geldige groepen **alleen skill**. |
| A.11 Omgekeerde toets en gevoeligheden | **Geldig · omgekeerde omzetgroeitoets.** Varieer omzetgroei in de volledige brug met passende investeringen tot V0 = P0 en toon interval, vaste invoer en terugrekening, of meld dat binnen het interval geen oplossing is gevonden. <br> **Geldig · gevoeligheden.** Draai bij gewijzigde invoer opnieuw het hele pad, inclusief liquiditeit, waarde en rendement. Toets R_E = kₑ in elke analyse als variant totdat deze gevoeligheden beschikbaar zijn. Toon bij elke nieuwe run de gewogen omslag-kₑ voor economische verkoop, ook met kₑ in de eindfase. Gebruik een gemotiveerd zoekinterval en sla ongeldige eindfasen bij kₑ ≤ g over. | Omgekeerde toets: A.11, [protocol §3][rp3]. Gevoeligheden: A.11, [protocol §2][rp2] en [§3][rp3]. | Omgekeerde toets 6. Gevoeligheden later. | Omzetgroeitoets **nieuw**. `reverse_dcf.py:reverse_growth` zoekt groei van een ankerkasstroom. | Omgekeerde toets [Damodaran, *Valuation Examples*, Con Ed][reverse] (geraadpleegd 21 november 2026) voor waarde gelijkstellen aan prijs bij een groeitoets; de keuze voor omzetgroei in de AIMM-brug **alleen skill**. Gevoeligheden **alleen skill**. |
| A.12 Rekengevallen | **Geldig · 1.** Jaarbrug: omzet 1.050, EBIT 157,5, EBT 154,9, belasting 38,725, NI 116,175, D&A 31,5, SBC 21, ΔWC 5, CFO 163,675, cash-FCF 111,175, cash-FCFE 101,175, schuld 90, aandelen 100,5, dividend 50,5875 of 0,503358209 per aandeel, cash 160,5875 en bufferruimte 110,5875. <br> **Geldig · 2.** Terminale FCFE 85, TV 1.214,285714286, P[N] €12,642857143 met eindcash boven buffer eenmaal toegevoegd. <br> **Geldig · 2, eindfasemultiples.** P/FCFE 14,571428571 en K/W 12,142857143 op genormaliseerde jaar-N-cijfers. <br> **Geldig · 3.** TV[3] €37,50, V0 €33,148009016 en P[2] €35,909090909, met dezelfde V0 bij andere H op hetzelfde pad. <br> **Geldig · 3, eindwaardegewicht.** De contante operationele eindwaarde is 84,9955% van V0. De afzonderlijke financiële eindwaarde is nul. <br> **Vervallen · 4 oud.** €58 berust op de vervallen minimumregel. <br> **Gewijzigd · 4 vervanging.** H = 1, vier gewichten 1/1/1/2, geen dividend, verkopen €55/€88/€110/€187, q = 10%, financiering akkoord. K_s = €50/€80/€100/€170, gewogen verkoop = (55+88+110+2×187)/5 = €125,40 en K = 125,40/1,10 = **€114**; ongewogen is K €100. <br> **Gewijzigd · 5.** Jaarcash 25 bij buffer 30 geeft buffertekort 5. Jaarcash −5 geeft financieringstekort 5. Alleen een eindstand 20 laat tussentijdse liquiditeit **niet vastgesteld**. De kwartaaltoets volgt later. <br> **Geldig · onafhankelijke FCFE-referentie.** [Werkbladgeval hieronder](#damodaran-fcfe-rekengeval) met V0 40,97163120567375 per aandeel. | 1–3 (jaarbrug en waardering) en oorspronkelijke 5: A.12. Eindfasemultiples (2): A.7 en A.12 voorbeeld 2. Eindwaardegewicht (3): A.8 en A.12 voorbeeld 3. Vervanging 4 en jaarbereik 5: besluit opdracht 5, [protocol §4.2][rp42] en A.6. FCFE-referentie: [`fcfest.xls`][fcfest]. | 1–3 (jaarbrug en waardering), 4 vervanging, 5 jaarstanden en FCFE-referentie 6. Eindfasemultiples (2) later. Eindwaardegewicht (3) 8. Kwartaaltoets (5) later. | **nieuw**: rekengevallen voor de functies uit de bijbehorende rijen. | 1, 4 en 5 **alleen skill**. 2–3 (waardering) H12 en H14. Eindfasemultiples (2) H14 voor de FCFE-basis en H18 voor K/W. Eindwaardegewicht (3) H12 en H14. FCFE-referentie [`fcfest.xls`][fcfest] (21 november 2026). |
| A.13 Uitvoer en aansluiting | **Geldig · rekencontroles.** Toets jaarbrug, eindfase, horizonidentiteit, rendement/PV, norm- en prijsinvariantie en de afzonderlijke blokkades uit A.6 en A.10. Leg waarde, verschil, eenheid en rekentolerantie vast. <br> **Geldig · opslag van runs en varianten.** Bewaar invoer, bronnen, jaarpaden, modelversie en controle-uitkomsten voor herhaling. <br> **Geldig · uitgebreidere controles en presentatie.** Sluit subperioden en, bij twee waarderingsroutes, financiering en claims aan. Laat tabellen, grafieken en PDF dezelfde run gebruiken. <br> **Geldig · opgeslagen normtoetsen.** Bewaar gewogen K(q), K(houdgrens), modelzone, q-toets en de in A.13 beschreven rapportwaarden met status en reden. | Rekencontroles en opslag: A.13, [protocol §4.1][rp41] en [§4.3][rp43]. Uitbreidingen: A.13 en [specificatie][reuse]. Vervallen: [herontwerp §6][ho6] en [specificatie][reuse]. | Rekencontroles 6. Opslag later (opdracht 7). Presentatie 8, subperioden en aansluiting van FCFF later. | **nieuw** voor de controles. `financial_builders.py:amounts_close` is een hulpfunctie voor dezelfde relatieve tolerantie bij absolute tolerantie 1e−9. | Alle geldige groepen **alleen skill**. |
| A.14 Bouwgrenzen | **Gewijzigd · eerste rekenkern.** De bouwvolgorde volgt A.2–A.13: aparte H/N, economische V0, persoonlijke modelprijs, financieringsstatus en gewogen koopgrens. <br> **Geldig · persoonlijke normen.** Rekenversie 4 gebruikt q en de optionele houdgrens voor de gewogen prijsregel en modelzone. Verliesbudget en concentratiegrens bepalen de positielimiet. <br> **Open · volledige contract- en convenanttoets.** De automatische toets van afzonderlijke kredietvoorwaarden is ongespecificeerd. Beslissende ontbrekende contractinformatie staat bij K als toelichting volgens A.10. | Eerste rekenkern: A.14 en [MVP §4](#eén-financieel-contract). Vervallen: [protocol §4.2][rp42]. Open: A.6 en A.14. | Eerste rekenkern 6. | **nieuw** voor samenstelling uit de vermelde uitvoeringen. | Eerste rekenkern **alleen skill** als AIMM-afbakening. |

#### Damodaran FCFE-rekengeval

[Damodarans `fcfest.xls`][fcfest], blad `NewFCFEStableGrowth`, gedownload op
21 november 2026. SHA-256
`04816a434a29cc9bdcf70a3f9787f999361fae95fe051fb6db0866b479a446b8`.

De werkbladinvoer per aandeel is winst 5,45 (D21), capex 2 (D23),
afschrijvingen 1,7469204927211646 (D24) en ΔWC 0,6 (D25), met
29,97% schuldfinanciering (D26 en D31). De actieve instellingen zijn geen
gelijkstelling van capex en afschrijvingen (G27), herinvestering uit
fundamentals (G29), duurzaam R_E = 12% (G30), CAPM (F33) met bèta 1,1 (D36),
Rf 7% (D37), ERP 5,5% (D38) en groei 6% (D40). De actieve route berekent
herinvestering als 6% / 12% = 50% van de winst en komt uit op FCFE 2,725 (F56)
en k_e 13,05% (D58).

Gebruik voor AIMM dezelfde uitkeerbare FCFE per blijvend aandeel, met vaste
aandelenbasis en zonder afzonderlijke overtollige cash of extra schuldcorrectie.
Met H = N = 1 is NI_norm[1] per aandeel 5,45 × 1,06 = 5,777. Dan is
D[1] = 5,777 × (1 − 0,5) = 2,8885, FCFE[2] = 2,8885 × 1,06 = 3,06181
en P[1] = 3,06181 / (0,1305 − 0,06).
De onafhankelijke verwachte **V0 is 40,97163120567375 per aandeel** (F61).
De werkbladwaarden horen bij dit rekengeval.

[iv]: https://pages.stern.nyu.edu/~adamodar/New_Home_Page/Inv3ed.htm
[reverse]: https://pages.stern.nyu.edu/~adamodar/pdfiles/dcfveg.pdf
[fcfest]: https://pages.stern.nyu.edu/~adamodar/pc/fcfest.xls
[ho5]: price_quality_analysis/herontwerp_kwaliteit_prijs.md#5-eén-onderbouwing-per-economische-keuze
[ho6]: price_quality_analysis/herontwerp_kwaliteit_prijs.md#6-van-kwaliteit-naar-prijs
[reuse]: price_quality_analysis/aimm_kwaliteit_prijs_specificatie.md#bijlage-hergebruik-uit-de-skill
[rp1]: price_quality_analysis/skill/rekenprotocol.md#1-eén-modelbasis
[rp11]: price_quality_analysis/skill/rekenprotocol.md#11-ke-bepalen
[rp2]: price_quality_analysis/skill/rekenprotocol.md#2-waarde-en-eindfase
[rp21]: price_quality_analysis/skill/rekenprotocol.md#21-capex-investeringscyclus-en-horizon
[rp3]: price_quality_analysis/skill/rekenprotocol.md#3-reverse-dcf
[rp4]: price_quality_analysis/skill/rekenprotocol.md#4-aandeelhoudersrendement-en-aansluiting
[rp41]: price_quality_analysis/skill/rekenprotocol.md#41-aansluitcontroles
[rp42]: price_quality_analysis/skill/rekenprotocol.md#42-reproduceerbare-koopgrens
[rp43]: price_quality_analysis/skill/rekenprotocol.md#43-minimale-rekenbijlage

### A.1. Bronbasis en expliciete MVP-keuzes

De bronbasis bestaat uit `$aandeel` 2.5.21, het bijbehorende `references/rekenprotocol.md` en `references/presentatie.md`, plus `$waarde` 3.0 met `references/rekencontract.md`, `scripts/analyze.py` en `scripts/economics.py`. De jaarbrug en terminale berekening zijn ook tegen de beschikbare Python-implementatie gelezen. Een skillinstructie, een rekencontract en de mogelijkheden van een hulpscript zijn niet automatisch identiek.

| Onderwerp | Bestaande methode en keuze voor AIMM |
|---|---|
| Horizon | `$aandeel` onderscheidt H en N. De v3-hulp van `$waarde` gebruikt één veld `years` voor prognose en verkoop, standaard tien jaar in de skill. AIMM gebruikt afzonderlijke H en N; H standaard vijf jaar, N economisch onderbouwd en minimaal H. |
| Persoonlijke eis | `$aandeel` hanteert standaard 10%; `$waarde` vraagt expliciete persoonlijke invoer zonder universele standaard. AIMM leest de eis uit het beslisprofiel: voor Erwin 10% nominaal per jaar vóór persoonlijke kosten en belasting, in de rekenvaluta. |
| Waarde vandaag | De v3-uitvoer `model_price` is een persoonlijke modelprijs. AIMM berekent en bewaart economische V0 afzonderlijk; alleen het veld hernoemen is onjuist. |
| Scenario's | De rollen zijn vast: negatief/adverse, bescheiden tegenvaller/mild, basis/base en positief/optimistic. Een naam bewijst niet dat de aannames werkelijk die ernst hebben. |
| Koopcriteria | De v3-hulp verlangt bij een koopgrens numerieke basis-, milde en nominale verliescriteria. AIMM verlangt expliciete basis- en milde rendementscriteria plus een onderbouwde ernstige stresstoets. Een numerieke verliesgrens wordt alleen toegepast als zij daadwerkelijk is gekozen; zij wordt nooit stilzwijgend ingevuld. De bestaande hulp moet voor deze mogelijkheid worden aangepast. |
| Modelbereik | De v3-terminale hoofdroute veronderstelt positieve duurzame winst, groei vanaf nul en vaste aandelen na N met cash-equivalente beloning. Structurele afbouw, voortdurende terminale verwatering of complexe claims vereisen een andere expliciete modelvorm; geen automatische terugval op legacy v2. |

De financiële logica is gemeenschappelijk. De analyseprofielen uit hoofdstuk 4 bepalen extra onderzoek en controles, niet andere rekenregels of automatisch soepelere koopnormen. Een afwijking van de persoonlijke standaard wordt vooraf gemotiveerd en naast de standaard doorgerekend. Gewone cycliciteit, sector, valuta of een korte horizon zijn op zichzelf geen reden voor een andere persoonlijke norm.

### A.2. Notatie, gegevens en tijdas

| Symbool | Betekenis |
|---|---|
| t; H; N | Modelperiode; verkoopmoment van de belegger; einde van de expliciete bedrijfsprognose |
| P0; V0; P[H] | Aankoopkoers; economische waarde vandaag per aandeel; modelverkoopwaarde per aandeel op H, na de afzonderlijk getelde uitkering op H |
| R; EBIT; NI | Omzet; operationele winst na afschrijvingen en SBC; nettowinst voor gewone aandeelhouders op de gekozen consolidatiebasis |
| C; B; S; WC | Beschikbare cash; bruto schuld; uitstaande gewone aandelen; niet-financieel operationeel werkkapitaal |
| D[t] | Ontvangst voor één blijvend aandeel in periode t; dividend of expliciet gelabelde economische uitkeerbaarheid |
| k_e; WACC; q | Economische eigenvermogenskosten; gewogen bedrijfskapitaalkosten; persoonlijke rendementsnorm |
| g; ROIIC; R_E | Duurzame groei; rendement op nieuw operationeel kapitaal; rendement op nieuw eigen vermogen |
| L; pi | Expliciete maximale verliesfractie; inflatieaanname |

Bedragen en aandelen gebruiken dezelfde schaal: miljoenen valuta gedeeld door miljoenen aandelen geeft valuta per aandeel. Percentages worden intern fracties. Iedere input heeft een definitie, eenheid, periode, bronversie, publicatie-/beschikbaarheidsmoment en status: gerapporteerd, managementverwachting, consensus of eigen schatting. Ontbrekend is geen nul. Normalisaties, schattingen en conflicterende bronnen blijven herkenbaar.

Gebruik actuele aandelenstanden voor eigendomsclaims; historische gewogen aandelen dienen bijvoorbeeld voor historische EPS. Leg aandelenklasse, split en ADS/ADR-conversie vast. Als één ADS a gewone aandelen vertegenwoordigt, is de equivalente ADS-telling S/a; prijs en dividend per ADS worden op dezelfde basis omgerekend. Een valutaomrekening vereist de gekozen wisselkoers en datum. Een EUR-rendement vraagt omrekening van iedere ontvangst op haar eigen modelmoment.

De eenvoudige jaarbrug gebruikt jaarultimo voor transacties en uitkeringen en openingssaldi voor rente. Leg een eventuele resterende deeljaarperiode expliciet vast. Bij materiële afwijkingen worden werkelijke tijdsfracties en betaalmomenten gebruikt. Een kwartaal maal vier is een actuele referentie, geen automatische jaarprognose. Jaarpaden zijn volledig opgeslagen; gebruik van ankerjaren vereist een exacte tussenjaarregel.

Valideer vóór berekening: eindige getallen; positieve omzet, aandelen en transactieprijzen waar vereist; positieve gehele H en N met N ≥ H; vier unieke scenariorollen; exact N jaarwaarden na uitklappen. Omzetgroei blijft boven −100%; belastingtarief en payout liggen tussen 0 en 1. Cash, schuld, capex, D&A, SBC en buffer zijn bij invoer niet-negatief; werkkapitaal en verklaarde correcties mogen getekend zijn. Een negatieve gemodelleerde cashstand is een financieringsuitkomst, geen input die naar nul mag worden gecorrigeerd. Meer specifieke beperkingen volgen uit de gekozen modelvorm.

### A.3. Centrale aannames en scenario-opbouw

Kies maximaal drie aannames waarvan een verdedigbare verandering het oordeel wezenlijk kan veranderen. Deze beperking geldt voor de zichtbare kernonderbouwing; alle gebruikte inputs blijven opgeslagen. Toon per kernaanname:

| Verplicht onderdeel | Vastlegging |
|---|---|
| Waargenomen anker | Waarde, definitie, bron, periode en huidige voorlopende indicator |
| Economische verbinding | Hoe vraag, prijs, kosten, investeringen of financiering de kasstroom beïnvloeden |
| Verdedigbaar bereik | Historie, relevante peers, contracten, capaciteit of kostenstructuur die de bandbreedte dragen |
| Centrale keuze | Niveau én timing; waarom niet hoger of lager; concrete modelvelden en jaarwaarden |
| Tegenbewijs | Feiten of alternatieve verklaringen die de centrale keuze verzwakken |
| Omslagvoorwaarde | Observeerbaar signaal, grens of gebeurtenis, volgend toetsmoment en gevolg voor het scenario |

Vergelijk jaar 1 met recente prestaties op gelijke grondslag. Verklaar een verbetering meteen in jaar 1 met groei, seizoen, gerealiseerde maatregelen of aantoonbare timing. Bij beslissende verliezen of capexdruk komt er een variant waarin die druk langer aanhoudt. Leg duur, herstelpad en eindfase vast; ‘op huidig niveau’ zonder jaarreeks is onvoldoende.

Scenario's volgen de keten vraag/prijs → omzet → marge → belasting → herinvestering → financiering → kasstroom per aandeel. Benoem ernst, duur en herstel. De bescheiden tegenvaller is economisch minder gunstig dan basis en hoeft niet elk huidig probleem al in jaar 1 op te lossen. Een zware structurele achteruitgang mag niet als lichte tegenwind worden gelabeld. Geen willekeurige combinatie van losse uitersten en geen verzonnen kansen.

Onderbouw margeherstel vanuit brutomarge en bedrijfskosten, netto van benodigde marketing, R&D en overige kosten. Een achteraf uit een gewenste marge berekende kostenpost is geen bewijs. Een voorspeld hoog kapitaalrendement is evenmin onafhankelijk bewijs voor de groei die dat rendement veronderstelt.

### A.4. Jaarlijkse winst-, kas-, schuld- en aandelenbrug

Onderstaande jaarbrug volgt de eenvoudige v3-modelvorm. Uitbreidingen voor belastingen, leases, overnames of transactietiming krijgen een benoemde contractversie. EBITDA en adjusted EBITA worden eerst gereconcilieerd naar EBIT na D&A en SBC.

```text
R[t]              = R[t-1] × (1 + omzetgroei[t])
EBIT[t]           = R[t] × EBIT-marge[t]
D&A[t]            = R[t] × afschrijvingsratio[t]
SBC_kosten[t]     = R[t] × SBC-ratio[t]
Schuldrente[t]    = B[t-1] × schuldrentevoet[t]
Cashrente[t]      = C[t-1] × cashrentevoet[t]
EBT[t]            = EBIT[t] − Schuldrente[t] + Cashrente[t]
Belasting[t]      = max(EBT[t], 0) × belastingtarief[t]
NI[t]             = EBT[t] − Belasting[t]
WC[t]             = R[t] × werkkapitaalratio[t]
ΔWC[t]            = WC[t] − WC[t-1]
CFO[t]            = NI[t] + D&A[t] + SBC_addback[t]
                    + overige_nietkas[t] − ΔWC[t] + cashcorrectie[t]
Capex[t]          = R[t] × capexratio[t]
Leaseaflossing[t] = R[t] × leaseaflossingsratio[t]  # 0 bij operationele leases
Cash_FCF[t]       = CFO[t] − Capex[t] − Leaseaflossing[t]
Cash_FCFE[t]      = Cash_FCF[t] + Nieuwe_schuld[t] − Aflossing[t]
B[t]              = B[t-1] + Nieuwe_schuld[t] − Aflossing[t]
S[t]              = S[t-1] + SBC_aandelen[t] + Externe_aandelen[t]
                    − Ingekochte_aandelen[t]
Gewoon_dividend[t]= max(dividendvloer[t] × S[t],
                       payout[t] × max(Cash_FCFE[t], 0))
C_voor_sweep[t]   = C[t-1] + Cash_FCFE[t] + Emissieopbrengst[t]
                    − Inkoopcash[t] − Gewoon_dividend[t]
Extra_dividend[t] = max(C_voor_sweep[t] − Buffer[t], 0)  # alleen bij sweep
C[t]              = C_voor_sweep[t] − Extra_dividend[t]
D[t]              = (Gewoon_dividend[t] + Extra_dividend[t]) / S[t]
```

Bij andere cashbeleidsvormen is Extra_dividend nul. Een payout of dividendvloer is een beleidsaanname, geen garantie dat cash beschikbaar is. De eenvoudige belastingregel geeft geen automatische belastingontvangst bij verlies en modelleert geen verliescompensatie; materiële belastingverschillen vragen een onderbouwd belastingpad. Overige niet-kasposten en cashcorrecties mogen geen verborgen financiering bevatten. Aflossing overschrijdt in deze modelvorm de openingsschuld niet; intrajaarfinanciering vereist een passende uitbreiding.

Nieuwe leases houden de leaseschuld gelijk. Leaseaflossingsratio is niet-negatief en verplicht, behalve bij operationele leases; dan negeert de kern een opgegeven waarde en rekent hij met nul. Rente loopt één keer via de nettowinst.

De cashbrug gebruikt fysieke kasstromen. Economische kostenproxies staan apart. Schuldmutaties zitten al in Cash_FCFE; aandelenemissies komen afzonderlijk in de cashbrug. Inkoop verlaagt zowel cash als aandelen en is geen extra dividend voor de blijvende aandeelhouder. Uitgiften, inkoopprijzen en dividendmomenten moeten bij een andere timingconventie samen worden aangepast.

### A.5. Capex, herinvestering, SBC en cashbeleid

**Capex en afschrijvingen.** Onderscheid onderhoud, vervanging van wegvallende capaciteit en groei, met uitgaven, ingebruikname, opstart, levensduur en resterende verplichtingen. De ratio-invoer in A.4 is een opslagvorm; materiële D&A moet inhoudelijk aansluiten op bestaande activa en investeringsjaargangen. Afschrijving is geen automatisch juiste onderhoudscapex. Groei-capex terugtellen met behoud van de bijbehorende groei is onjuist.

Bij vaste EBITDA verlaagt hogere D&A de EBIT; het directe cashverschil loopt vooral via realiseerbare belastingeffecten. Bij vaste EBIT impliceert hogere D&A juist meer EBITDA en cash. Leg daarom bij een gevoeligheid vast welke grootheid gelijk blijft. Een kostenoverschrijding zonder extra opbrengst en een groeiproject met extra opbrengst zijn verschillende varianten. Uitstel verandert uitgaven én timing van baten.

**Operationele herinvestering.** Op een consistente operationele basis:

```text
NOPAT             = EBIT − operationele cashbelasting
Nettoherinvestering= Capex − D&A + ΔWC
Herinvesteringsgraad = Nettoherinvestering / NOPAT
Stabiele relatie  = g = Herinvesteringsgraad × ROIIC
```

De laatste relatie is alleen bruikbaar onder passende stabiele aannames. Groei gedeeld door de herinvesteringsgraad is een diagnose, geen gemeten ROIIC. Efficiëntieherstel, onbenutte capaciteit, timing en als kosten geboekte immateriële investeringen kunnen die interpretatie onbruikbaar maken. Geen ratio tonen bij een ongeschikte noemer. Groei creëert waarde als het rendement op de extra investering de bijbehorende kapitaalkosten overtreft.

**SBC.** Boekhoudkundige SBC zit al in EBIT. Kies één expliciete afwikkeling:

| Regel | Kas- en aandelengevolg |
|---|---|
| Cash-equivalente betaling | SBC_addback = 0; geen SBC-uitgifte. Een hypothetische vervanging blijft als zodanig gelabeld. |
| Expliciete uitgifte | SBC_addback = geboekte SBC; SBC-aandelen volgen een onderbouwd vestings-/uitgiftepad, in de eenvoudige hulp openingsaandelen × verwateringspercentage. |
| Afwikkelingsbudget | SBC_addback = geboekte SBC; SBC-aandelen = af te wikkelen beloningswaarde / exogene referentieprijs. Het budget is niet automatisch gelijk aan de geboekte kosten. |

Bij compensatie-inkoop: extra inkoopcash = SBC-aandelen × inkoopprijs; het ingekochte aantal verdwijnt weer uit S. Vrijwillige inkoop komt daar bovenop. Externe aandelen = emissieopbrengst / emissieprijs. Gebruik passende positieve prijzen en een positieve resterende aandelenstand. Geen circulaire uitgifteprijs gebaseerd op de eigen berekende eindkoers. Bestaande rechten en toekomstige beloningen worden gescheiden. Een eenvoudige budgetregel vervangt geen volledig cohort- of optiemodel.

**Cashbeleid.** Leg doel, duur, opbrengst en eindbestemming vast: vasthouden, geplande inkoop, of dividenduitkering boven de buffer. Bij een materiële cashopbouw vergelijk je vasthouden en uitkeren bij gelijke bedrijfsinvesteringen en geplande inkoop. Rente, belasting, cash en dividend worden opnieuw berekend. De v3-sweep keert overtollige begincash pas op het eerste jaarultimo uit, niet op t=0. Een gewijzigde uitkeringsvariant vereist een eigen intrajaarliquiditeitstoets.

Cash is geen tweede waardepost als rente, uitkeringen en resterende hoofdsom al volledig in dezelfde waardering zitten. Een persoonlijke rendementseis boven de cashrente bewijst op zichzelf geen economische waardevernietiging; economische waardering moet het risico van cash afzonderlijk behandelen of de gehanteerde benadering expliciet onderbouwen.

### A.6. Liquiditeit, convenanten en blokkerende uitkomsten

Gebruik werkelijk beschikbare cash; restricted cash is niet automatisch bruikbaar. Onderbouw de buffer vanuit bedrijfskosten, seizoenswerkkapitaal, betaalmomenten, contracten en financieringsverval. Twee ondersteunde bufferregels:

```text
Expliciet: Buffer[t] = onderbouwd bufferpad[t]
Proxy:     Cashkosten[t] = max(0, R[t] − EBIT[t] − D&A[t] − SBC_addback[t])
           Buffer[t] = max(absolute_ondergrens[t], maanden/12 × Cashkosten[t])
Ruimte[t] = C[t] − Buffer[t]
```

De kostenproxy is geen volledige liquiditeitsbegroting en dekt niet automatisch belasting, schuldverval of seizoenspieken. Het aantal maanden is geen universele standaard. Rapporteer openingscash en openingsruimte, minimumcash, minimumruimte, toetsmoment, benodigde buffer en oorzaak. Het minimum geldt uitsluitend voor de daadwerkelijk getoetste momenten.

Bij krappe ruimte, grote vervaldagen, seizoenspatronen of herstel wordt ten minste de relevante eerste 12–24 maanden per kwartaal of maand uitgewerkt, zo nodig langer. Per subperiode:

```text
Eindcash = Begincash + CFO − Capex + Nieuwe_schuld − Aflossing
           + Emissieopbrengst − Inkoopcash − Dividend
```

De som van elke stroom sluit per jaar aan op A.4; de laatste subperiodebuffer sluit aan op de jaarbuffer. Geen uniforme kwartaalverdeling zonder onderbouwing. Een korte cashdip binnen een kwartaal kan een fijnere toets vereisen. De v3-subperiodetoets wijzigt niet automatisch de op openingssaldi berekende jaarrente; een materieel rente-effect vraagt herberekening van de jaarbrug.

| Uitkomst | Betekenis en gevolg |
|---|---|
| Cash < 0 | Ongedekt financieringstekort. Geen bruikbare waardering of koopgrens van die ongedekte variant. Een technisch diagnostisch getal krijgt expliciet de status niet financierbaar. |
| Cash ≥ 0, ruimte < 0 | Buffertekort. Een modelwaarde kan conditioneel worden getoond; de koopgrens blijft geblokkeerd totdat maatregelen zijn doorgerekend. |
| Jaarstanden voldoen, tussentijdse toets ontbreekt | Label: ‘jaarlijks uitvoerbaar; tussentijdse liquiditeit niet vastgesteld’. Als de ontbrekende toets beslissend is, blokkeert zij de bruikbare koopgrens. Een ruime jaarbalans is geen bewijs van intrajaarzekerheid. |
| Getoetste momenten voldoen | Financierbaar binnen de vastgelegde scope en aannames, onder voorbehoud van contractuele voorwaarden. |
| Materieel convenant faalt of cruciale kredietvoorwaarden ontbreken | Geen bewezen beschikbare financiering. Blokkade totdat de gevolgen en een uitvoerbare variant zijn uitgewerkt. |

Toon per relevant convenant de contractdefinitie, grens, berekende uitkomst, ruimte en datum. Gebruik bijvoorbeeld de contractuele EBITDA, geen vrij gekozen proxy. Een ongebruikte faciliteit telt niet als cash; een trekking wordt pas Nieuwe_schuld wanneer beschikbaarheid, looptijd en voorwaarden onder stress zijn onderbouwd. Voorkom dubbeltelling van getrokken cash en dezelfde kredietruimte.

Scheid contractuele aflossing van vrijwillige schuldafbouw. Herfinanciering, waiver, emissie, dividendverlaging of investeringsuitstel zijn expliciete varianten met kosten, rente, aandelen, operationele gevolgen en eindwaarde. Laat negatieve cash niet doorlopen als gratis krediet. Controleer ook materiële verplichtingen na H. Een lagere aankoopkoers en een kleinere positie repareren geen bedrijfsfinancieringstekort.

### A.7. Economische eindfase op N

**FCFE-hoofdroute uit `$waarde` v3.** Normaliseer de laatstejaarswinst op een houdbare toestand, inclusief cash-equivalente beloning en eindschuld:

```text
SBC_cash_norm[N] = R[N] × terminale_cashbeloningsratio
EBIT_norm[N]    = EBIT[N] + geboekte_SBC[N] − SBC_cash_norm[N]
EBT_norm[N]     = EBIT_norm[N] − B[N] × laatste_schuldrentevoet
NI_norm[N]      = EBT_norm[N] − max(EBT_norm[N], 0) × laatste_belastingtarief
b_E             = g / R_E
NI[N+1]         = NI_norm[N] × (1 + g)
FCFE_norm[N+1]  = NI[N+1] × (1 − b_E)
TV_equity[N]    = FCFE_norm[N+1] / (k_e − g)
```

Cashrente blijft buiten NI_norm. k_e is in elk scenario de k_e van de run (Rf + bèta × ERP, A.8), geen aanname per scenario: het scenariorisico staat in kasstromen en gewichten, een hogere voet per scenario telt het dubbel (Koller e.a., *Valuation*, H. 35; Damodaran, *Strategic Risk Taking*, H. 6; rekenversie 24). Voor deze modelvorm zijn NI_norm positief, g ≥ 0, k_e > g en R_E > g vereist. Na N zijn aandelen vast en beloningen cash-equivalent. R_E is rendement op nieuw eigen vermogen, niet historisch gemiddeld ROE of operationele ROIIC. Onderbouw groei, risico, beloning, financiering en duur van competitief voordeel. Toets R_E = k_e in elke analyse als variant totdat de gevoeligheden van A.11 beschikbaar zijn.

De herinvesteringsfractie omvat de benodigde eigenvermogensfinanciering van operationele groei én extra operationele cash, gegeven het duurzame schuldbeleid. Tel bufferinvesteringen niet nogmaals buiten dat budget. De code berekent geen volledige financieringsprojectie na N: de terminale balans en schuldstructuur moeten inhoudelijk houdbaar zijn. Leg de brug van laatstejaars fysieke kasstroom naar genormaliseerde terminale FCFE vast; grote sprongen in marge, capex, SBC of schuldbeleid vragen uitleg of een langere N.

```text
Overtollige_cash[N] = max(C[N] − Buffer[N], 0)
P[N] = (TV_equity[N] + Overtollige_cash[N]) / S[N]
```

Dit is reeds een eigenvermogenswaarde: schuld niet opnieuw aftrekken. Niet-operationele activa en overige claims worden alleen met expliciete uitbreiding toegevoegd als zij nog nergens verwerkt zijn. Operationele buffer blijft in het bedrijf. De verkoopwaarde is ex-dividend en telt overtollige cash eenmaal.

**FCFF-alternatief uit `$aandeel`.** Voor een consistent ondernemingsmodel:

```text
FCFF = EBIT − operationele cashbelasting + D&A − Capex − ΔWC
FCFF[N+1] = NOPAT[N+1] × (1 − g/ROIIC)  # uitsluitend in passende stabiele fase
TV_enterprise[N] = FCFF[N+1] / (WACC_terminal − g)
```

Maak economische SBC consistent met de gekozen kasstroom-/aandelenbasis. Trek bij de brug naar gewone aandelen bruto schuld en overige niet-verwerkte claims af, en voeg afzonderlijk gewaardeerde overtollige cash en niet-operationele activa toe. Minderheidsbelangen worden afgetrokken als de bedrijfswaarde de betreffende dochter volledig omvat. Kies voor leases een consistente financierings- of operationele behandeling; geen volledige leasekosten én dezelfde leaseschuld nogmaals aftrekken. Neem toekomstige vervanging van gebruiksrechten mee.

**Multiples als kruistoets.** Op genormaliseerde jaar-N-cijfers volgt uit de FCFE-perpetuïteit:

```text
P/FCFE_N = (1 + g) / (k_e − g)
P/E_N    = (1 + g) × (1 − g/R_E) / (k_e − g)
```

Hoger R_E kan bij gelijkblijvende NI, groei en risico meer FCFE verklaren, maar geeft geen extra hogere P/FCFE boven op die hogere cashflow. Bij een multiple op N+1 ontbreekt de factor (1+g). Een beursmultiple is marktafhankelijk; verklaar maatstaf, periode, cash en schuld. Geen willekeurig gemiddelde van waarderingsroutes.

### A.8. V0, verkoopwaarde op H en persoonlijke modelprijs

V0 gebruikt economische discontering, de persoonlijke modelprijs gebruikt q. Bij jaarlijkse, mogelijk veranderende economische rente k[t] is de disconteringsfactor van a naar b: `DF(a,b) = product(1+k[j]), j=a+1..b`. WACC hoort bij FCFF en k_e bij FCFE. Bij een constante rente is dit `(1+k)^(b-a)`.

Voor het operationele FCFF-model:

```text
EV[0] = som(FCFF[t]/DF_WACC(0,t), t=1..N)
        + TV_enterprise[N]/DF_WACC(0,N)
V0    = (EV[0] + apart_gewaardeerde_activa[0] − relevante_claims[0]) / S[0]
EV[H] = som(FCFF[t]/DF_WACC(H,t), t=H+1..N)
        + TV_enterprise[N]/DF_WACC(H,N)
P[H]  = (EV[H] + apart_gewaardeerde_activa[H] − relevante_claims[H]) / S[H]
```

Cash, rente, schuldbeleid en balansclaims moeten op beide momenten aansluiten. Gebruik de resterende verplichtingen op H, niet automatisch de openingsschuld. Bij H=N is de som na H leeg. Een FCFF-waarde en een aandeelhoudersrendement moeten via hetzelfde financierings- en uitkeringsbeleid worden verbonden.

Als de hoofdroute rechtstreeks de ontvangsten per blijvend aandeel onder expliciet kapitaalbeleid waardeert, volgt op dezelfde economische disconteringsbasis:

```text
P[H] = som(D[t]/DF_e(H,t), t=H+1..N) + P[N]/DF_e(H,N)
V0   = som(D[t]/DF_e(0,t), t=1..H) + P[H]/DF_e(0,H)
M(q) = som(D[t]/(1+q)^t, t=1..H) + verkoop[H]/(1+q)^H
```

Hier zitten toekomstige verwatering, inkoop en eindcash al in D en P[N]; voeg C[H] niet nogmaals toe. De formule met één k_e voor alle ontvangsten veronderstelt een passende uniforme risicoaanname. Bij materiële cashopbouw worden bedrijfswaarde en financiële middelen afzonderlijk gewaardeerd of wordt een expliciete passende disconteringsbenadering toegepast. De v3-persoonlijke modelprijs M is zonder die economische analyse geen V0.

Een berekening op economische uitkeerbaarheid wordt als capaciteitswaardering gelabeld. Zij is niet automatisch het rendement van feitelijk dividendbeleid. Materiële beleidsverschillen worden gereconcilieerd. Een gewijzigd H herverdeelt op een vast pad uitkeringen en restwaarde; het verandert V0 niet. Een andere realisatiekorting, eindmultiple of beleidsaanname is een afzonderlijke variant.

Toon bij het eindwaardegewicht dezelfde datum en basis in teller en noemer. Splits de contante operationele eindwaarde en de contante bijdrage van financiële middelen/claims. Bij V0 ≤ 0 geen percentage; meer dan 100% kan bij negatieve vroege kasstromen ontstaan en vraagt uitleg. Een hoog gewicht is een gevoeligheid, geen zelfstandig bewijs van een fout.

### A.9. Rendement, herwaardering en veiligheidsmarge

Voor conventionele ontvangsten van een blijvende aandeelhouder:

```text
0 = −P0 + som(D[t]/(1+IRR)^t, t=1..H) + verkoop[H]/(1+IRR)^H
```

De IRR is jaarlijks en omvat de uitkeringen. Bij afwijkende datums worden de werkelijke jaarfracties gebruikt. IRR veronderstelt geen herbelegging tegen de IRR; eindvermogen met herbelegging vraagt een aparte aanname. Latere stortingen en meerdere tekenwisselingen kunnen meerdere of geen bruikbare IRR's opleveren; gebruik dan een passende NPV-/kasstroomtoets. Toon scenario-IRR niet als kansgewogen verwacht rendement.

De benodigde verkoopprijs voor een jaarnorm q, bij vast dividendpad, is:

```text
P_vereist[H,q] = (P0 − som(D[t]/(1+q)^t, t=1..H)) × (1+q)^H
```

Toon bij materiële herwaarderingsafhankelijkheid de benodigde verkoopprijs/multiple bij q en bij 0%, op dezelfde vergelijkbare winst- of kasstroombasis. Vergelijk met een verdedigbare alternatieve marktwaardering en, waar bruikbaar, zonder multiple-expansie. Geen gegarandeerde koersconvergentie op H.

De v3-kruistoets zonder multiple-expansie gebruikt `M_huidig = (P0 × S[0] − overtollige_begincash) / referentie_core_FCFE`. De referentiekasstroom is na rente en economische SBC, zonder cashrente, op een benoemde historische, genormaliseerde of forward periode. Bereken de multiple één keer uit de basisopeningsbuffer. De verkoopprijs is `(M_huidig × FCFE[H] + overtollige_cash[H]) / S[H]`. Voor een prijsgevoeligheid blijft deze bij de peilkoers vastgelegde vergelijkingsmultiple gelijk; haar opnieuw uit iedere onderzochte instapprijs afleiden zou de verkoopaanname ongemerkt mee veranderen.

Keer de gebruikte verkoopbrug om voor de omslagmultiple per scenario. Los voor de gewogen omslagmultiple één waarde op voor de scenario’s met dezelfde maat, waarbij het stresspad en eventuele andere verkoopaannames hun gekozen verkoop behouden.

Voor een volledig uitkeerbare reeks met passende stabiele per-aandeelgroei kan daarnaast het impliciete langetermijnrendement r worden opgelost:

```text
P0 = som(D[t]/(1+r)^t, t=1..N)
     + CF_per_aandeel[N+1] / ((r−g) × (1+r)^N), met r > g
```

Hier waardeert r ook de eindfase; dit verschilt van horizon-IRR met een vooraf bij k_e bepaalde verkoopwaarde. Kasstromen, cash en claims worden eenmaal verwerkt. Bij ongeschikt cashbeleid of ongeschikte perpetuïteit is deze kruistoets niet zonder uitbreiding bruikbaar. Toon beide maten naast elkaar wanneer herwaardering het oordeel draagt; vervang H niet stilzwijgend door de gunstigste maatstaf.

```text
Veiligheidsmarge      = 1 − P0/V0
Opwaarts_potentieel   = V0/P0 − 1
Prijs_bij_marge_m     = V0 × (1 − m)
```

De veiligheidsmarge vereist positieve bruikbare V0. Een negatieve marge is overbetaling tegenover die modelwaarde. De referenties 5%, 10%, 15% en 20% zijn kortingen op V0, geen rendementen of automatische extra koopvoorwaarden. Een korting op een onbruikbare modelwaarde maakt haar niet bruikbaar.

### A.10. Persoonlijke koopgrens en beslislogica

Los vóór de berekening q, houdgrens, verliesbudget en concentratiegrens op. Het
persoonlijke profiel begint op 10%, 5%, 4% en 10%. Een weggelaten norm erft de actuele
profielwaarde. Een expliciete houdgrens ligt tussen 0 en q, inclusief de grenzen.
`null` schakelt de houdgrens uit. De stressrol blijft expliciete modelinvoer.

Voor beide normen gelden dezelfde ontvangsten en gewichten:

```text
r      ∈ {q, houdgrens}
K_s(r) = Σ[t=1..H] D_s[t]/(1+r)^t + verkoop_s[H]/(1+r)^H
K(r)   = Σ[s] w_s × K_s(r)
```

Normaliseer de vier niet-negatieve gewichten door hun positieve som. Bereken de gewogen
horizon-IRR uitsluitend uit de per tijdstip gewogen dividenden en de gewogen verkoop.
De grensafstand bij een bruikbare grens is K(r)/P0 − 1. Bij wijziging van alleen de
aankoopprijs blijven beleid, toekomstige inkoop- en uitgifteprijzen, aandelen en kasstromen gelijk.

**Geldigheidsvoorwaarden gaan vóór de prijs.** Ongedekte financiering, buffertekorten en
een onbruikbare hoofdroute worden volgens de A.10-poorten behandeld. Beslissende lacunes
blokkeren niet: koopgrens, modelzone en afgeleide maten rekenen door, met de lacunes als
zichtbare toelichting in Analyse en rapport (besluit Erwin, 2 december 2026).
Een blokkade geeft K(houdgrens), modelzone en q-toets de status ‘geblokkeerd’ met dezelfde
reden. Bij uitgeschakelde houdgrens krijgen K(houdgrens) en modelzone ‘niet van toepassing’.
Met een actieve houdgrens geeft conditionele of ontbrekende IRR een zone met status
‘conditioneel’ of ‘onbekend’. In deze gevallen bevat de zone geen handelingslabel.

Bij bruikbare IRR krijgt de modelzone **KOPEN** zodra de ongeronde gewogen IRR q haalt,
**HOUDEN** zodra ze de houdgrens haalt, anders **VERKOPEN**. Gebruik `meets_return` met de
A.13-tolerantie. Analyse en koopadviestoelating lezen de opgeslagen q-toets. Ook bij
uitgeschakelde houdgrens blijft die toets gelden. Oudere runs gebruiken bij een bruikbare
koopgrens de exacte vergelijking K(q) ≥ P0 en behouden hun opgeslagen blokkades.

Voor het gekozen stresspad blijft het ongedisconteerde eindverlies
`L = 1 − (Σ D_stress[t] + verkoop_stress[H])/P0`, ook bij scenariogewicht nul.
De positielimiet is `min(verliesbudget/L, concentratiegrens)` bij L > 0, anders de
concentratiegrens. De persoonlijke toets staat naast kₑ, economische V0 en de gekozen verkoop.

Bij een expliciete constante inflatie `pi` gelden de volgende aanvullende maatstaven:

```text
Reële_IRR       = (1+IRR)/(1+pi) − 1
Reële_ontvangst = Σ D[t]/(1+pi)^t + verkoop[H]/(1+pi)^H
Reëel_verlies   = max(0, 1 − Reële_ontvangst/P0)
```

Een inflatiepad defleert cumulatief tot het tijdstip van elke ontvangst.
Eindverlies meet de ontvangsten op het gekozen pad en laat tussentijdse koersdalingen buiten beschouwing.

De modelzone volgt de kasstromen en de normen. Het analistenadvies onderbouwt de plausibiliteit
en uitvoerbaarheid. De gebruikersbeslissing wordt afzonderlijk vastgelegd.

### A.11. Omgekeerde toets en gevoeligheden

Los in hetzelfde hoofdmodel één bepalende onbekende op, bijvoorbeeld groei of marge, zodat V0 gelijk is aan P0. Geef zoekinterval, vaste inputs, oplossing en terugrekening. Geen oplossing binnen het interval wordt als zodanig gerapporteerd. De uitkomst is een conditionele koersvereiste, geen uniek waarneembare marktverwachting.

Een variant vermeldt exact de gewijzigde velden, jaarwaarden, timing en eindfase; overige inputs blijven gelijk. Naast afzonderlijke gevoeligheden komt er een samenhangende, minder gunstige combinatie van de belangrijkste aannames. Waar materieel worden onderzocht: vertraagd herstel, langer hoge capex/verliezen, lagere uitgifteprijs, hogere kapitaalkosten met aangepaste eindwaarde, minder gunstige terminale groei/herinvestering, afwijkend cashbeleid en lagere realiseerbare verkoopwaarde.

Elke operationele of beleidswijziging doorloopt opnieuw de volledige brug, liquiditeitstoets, eindwaarde, rendementen en koopgrens. Een gewijzigde groei krijgt passende investeringen; een zuivere kostenvariant mag opbrengsten gelijk houden als dat expliciet het experiment is. Grafieken gebruiken dezelfde opgeslagen run als de tabellen.

### A.12. Doorgerekende voorbeelden

De voorbeelden hieronder staan los van elkaar en toetsen elk één onderdeel. Zij vormen geen bedrijfsdossier of koopadvies. Bedragen in voorbeeld 1 en 2 zijn in miljoenen euro; aandelen in miljoenen; prijzen en ontvangsten per aandeel in euro.

**Voorbeeld 1 — Eén jaar winst, cash en aandelen.** Openingsomzet 1.000, cash 120, schuld 100, aandelen 100, WC 100. Omzetgroei 5%; EBIT-marge 15% na D&A/SBC; belasting 25%; D&A 3%, SBC 2%, capex 5% en WC 10% van omzet. Schuld- en cashrente 5% en 2%. Aflossing 10; nieuwe schuld en externe emissie nul. SBC-uitgifte 1% van openingsaandelen, vrijwillige inkoop 10 tegen €20, payout 50%, dividendvloer nul, buffer 50, beleid vasthouden. Overige correcties nul; jaarultimo-transacties.

| Stap | Berekening | Uitkomst |
|---|---|---:|
| Omzet | 1.000 × 1,05 | 1.050 |
| EBIT | 1.050 × 15% | 157,5 |
| EBT | 157,5 − 100 × 5% + 120 × 2% | 154,9 |
| Belasting / NI | 154,9 × 25%; 154,9 − 38,725 | 38,725 / 116,175 |
| D&A / SBC / ΔWC | 1.050 × 3%; 1.050 × 2%; 105 − 100 | 31,5 / 21 / 5 |
| CFO | 116,175 + 31,5 + 21 − 5 | 163,675 |
| Cash-FCF / Cash-FCFE | 163,675 − 52,5; 111,175 − 10 | 111,175 / 101,175 |
| Eindschuld | 100 − 10 | 90 |
| Eindaandelen | 100 + 1 − 10/20 | 100,5 |
| Dividend / dividend per aandeel | 101,175 × 50%; 50,5875 / 100,5 | 50,5875 / 0,503358209 |
| Eindcash | 120 + 101,175 − 10 − 50,5875 | 160,5875 |
| Ruimte op jaarultimo | 160,5875 − 50 | 110,5875 |

De SBC-addback is fysieke cashlogica; de beloningslast werkt via de uitgifte door in het eigendom. De inkoop is geen extra ontvangst per aandeel. Jaarultimo-ruimte bewijst niet dat ieder kwartaal voldoende cash had.

**Voorbeeld 2 — Terminale eigenvermogenswaarde.** NI_norm[N] = 100 na rente en houdbare beloning, zonder cashrente; g = 2%, R_E = 12%, k_e van de run = 9%, eindaandelen 100, eindcash 80 en buffer 30. De duurzame financiering en cash-equivalente beloning zijn voor dit fictieve voorbeeld verondersteld onderbouwd.

```text
b_E = 0,02 / 0,12 = 1/6
NI[N+1] = 100 × 1,02 = 102
FCFE[N+1] = 102 × (1−1/6) = 85
TV_equity[N] = 85 / (0,09−0,02) = 1.214,285714286
P[N] = (1.214,285714286 + 80−30) / 100 = €12,642857143
P/FCFE_N = 1,02 / 0,07 = 14,571428571
P/E_N = 1,02 × (5/6) / 0,07 = 12,142857143
```

Schuld is al via rente en financieringsbasis verwerkt en wordt niet nogmaals afgetrokken. De eindcash van 80 wordt niet volledig toegevoegd: 30 blijft buffer.

**Voorbeeld 3 — H vóór N.** Een volledig uitgekeerde, vaste per-aandeelreeks heeft D[1..3] = [2; 2; 2], N = 3 en vanaf jaar 4 duurzame kasstroom 3 met daarna 2% groei. Ke is constant 10%; er zijn geen afzonderlijke cash- of schuldclaims. De sprong naar 3 is uitsluitend fictieve invoer voor deze rekentoets.

```text
TV[3] = 3/(0,10−0,02) = €37,50
V0 = 2/1,10 + 2/1,10² + (2+37,50)/1,10³ = €33,148009016
Bij H=2: P[2] = (2+37,50)/1,10 = €35,909090909
Controle: 2/1,10 + (2+35,909090909)/1,10² = €33,148009016
```

H verandert de verdeling tussen dividend en verkoop, niet V0. Hier bestaat 84,9955% van V0 uit de contante operationele eindwaarde; afzonderlijke financiële eindwaarde is nul.

**Voorbeeld 4 — Bindende koopgrens.** H = 3; onderstaande ontvangsten en verkoopwaarden zijn vaste fictieve invoer. Veronderstel uitsluitend voor dit voorbeeld dat alle benodigde financiële controles geslaagd zijn. Normen: basis minimaal 10%, bescheiden tegenvaller minimaal 0%, negatief maximaal 40% nominaal totaalverlies. De laatste twee normen zijn voorbeeldkeuzes, geen defaults.

| Scenario | Dividend jaar 1 / 2 / 3 | Verkoop op H | Deelgrens |
|---|---|---:|---:|
| Basis | 2 / 2 / 2 | 75 | 2/1,1 + 2/1,1² + 77/1,1³ = €61,322314050 |
| Bescheiden tegenvaller | 1 / 1 / 1 | 55 | 1 + 1 + 1 + 55 = €58 |
| Negatief | 0 / 0 / 1 | 35 | (1+35)/(1−0,40) = €60 |

K = min(61,322314050; 58; 60) = **€58**; de bescheiden tegenvaller bindt.

| Toetsprijs | Basis-IRR | Milde IRR | Negatieve IRR | Nominaal verlies negatief | Uitkomst |
|---|---:|---:|---:|---:|---|
| €60 | 10,8262% | −1,1431% | −15,6567% | 40,0000% | Milde norm faalt |
| €58 | 12,1240% | 0,0000% | −14,6982% | 37,9310% | Numerieke criteria slagen |

Een buffertekort in een van deze verplichte scenario's zou K alsnog blokkeren. Dit voorbeeld illustreert waarom voldoende basisrendement bij €60 niet volstaat.

**Voorbeeld 5 — Liquiditeitsclassificatie.** Cash 25 en vereiste buffer 30 betekent ruimte −5: buffertekort, geen directe negatieve bankstand. Cash −5 betekent een ongedekt financieringstekort van 5. Als dat tekort in het tweede kwartaal ontstaat en het jaar eindigt met cash 20, blijft de financiering zonder expliciete maatregel ongedekt; positieve eindcash wist het kwartaaltekort niet uit.

### A.13. Op te slaan uitvoer en aansluitcontroles

Bewaar per run invoersnapshot, bronverwijzingen, profiel- en beslisnormversie, model-/codeversie, tijdas, eenheden, alle uitgeklapte defaults en volledige jaarpaden. Per scenario minimaal: winst/CFO/capex/FCFE, cash/schuld/aandelen, dividend, buffer en eventuele subperioden, terminale normalisatie, V0, P[H], M(q), IRR, deelgrenzen en bindende of blokkerende voorwaarden. Bewaar van varianten de exacte wijzigingen en ouderrun. Getoonde afrondingen vervangen nooit de ongeronde rekendata.

Elke controle registreert verwachte en berekende uitkomst, verschil, eenheid en tolerantie. Voor rekenidentiteiten kan gelden `abs(A−B) ≤ max(atol, 1e−8 × max(abs(A),abs(B)))`, met atol passend bij schaal en numerieke precisie. Dit is geen toegestane financiële tekortmarge. De v3-hulp zet uitsluitend zeer kleine floating-pointruis op nul; economische tekorten blijven tekorten.

| Controle | Te verifiëren eigenschap |
|---|---|
| Jaarbrug | Cash, schuld en aandelen sluiten; geen dubbele rente, cash, schuld, SBC of inkoop |
| Subperioden | Iedere stroom sluit aan op het jaar; minimumruimte en oorzaak blijven zichtbaar |
| Terminal | N/N+1, herinvestering, beloning, schuld, buffer en aandelen sluiten aan; k > g |
| Waarde en horizon | PV van uitkeringen tot H plus vervolgwaarde sluit op dezelfde economische basis; uitsluitend H wijzigen laat V0 gelijk |
| Rendement en koopgrens | Terugrekening met IRR en elke bindende norm reproduceert de aankoopprijs |
| Normscheiding | Alleen q wijzigen verandert economische V0/P[H] niet; kapitaalkostenwijziging herberekent de passende eindfase |
| Prijsinvariantie | Alleen P0 wijzigen verandert bedrijfsprognose, financiering en toekomstige inkoop-/uitgifteprijzen niet |
| Dubbele route | Bij FCFF én FCFE worden financiering, belasting, claims en beleid eerst gelijkgetrokken; verschillen worden verklaard, geen geforceerde gelijkheid |
| Blokkades | Negatieve cash en bufferbreuk kunnen niet toch een geldige groene koopzone opleveren. Beslissende lacunes blijven toelichting en vereisen geen blokkade |
| Presentatie | Tabellen, drie `$aandeel`-grafieken en PDF lezen dezelfde run; waarde-, rendements- en kortingbegrippen blijven apart |

Voor rekenversie 4 staan de volgende projecties op de run. Aantallen, statussen,
grondslagen, perioden en bronverwijzingen sluiten exact aan. Voor getallen geldt
`atol = 1e−9` en `rtol = 1e−8`, behalve de exacte v3-vergelijking van K(q) met P0.

| Regel | Status en skillfunctie | Toepassingsgrens |
|---|---|---|
| Gewogen horizonrendement en prijsgrenzen | **Geldig · alleen skill** · `weighted_results.aggregate_cashflows`, `model_result.return_at` en `required_return_price` | Alleen ontvangsten tot H en verkoop op H, met gewichten en poorten uit A.10. |
| Modelzone en q-toets | **Geldig · alleen skill** · `model_result.meets_return` en `belief_results.return_zone` | Ongeronde IRR, A.10-statusvoorrang. Hetzelfde geldt voor getoonde gevoeligheden en toetsen met opgeslagen oudernormen op variantkasstromen. |
| Grensafstanden | **Geldig · alleen skill** · `cover_layout._zones` | K(r)/P0 − 1 bij bruikbare K(r) en positieve P0. |
| Bruto uitkeringsrendement | **Geldig · alleen skill** · `cover_evidence.validate`, `cover_layout._price` | Dividend per aandeel/P0 plus bruto jaarinkoop/beurswaarde. Positieve delers, niet-negatieve uitkeringen, passende valuta en per component periode, bron en grondslag. Totaal erft status en reden van een onbruikbare component. |
| Historische maatstaven | **Geldig · alleen skill** · `price_quality_data.chart`, `company_data.prepare_growth` | Boekjaren uit het runsnapshot. EBIT-marge bij positieve omzet, EBITDA en cash-FCF bij aanwezige bijbehorende posten. Multiples en bandbreedte volgen A.7. |
| Waarde en normverkoop | **Geldig · alleen skill** · `confidence_view.prepare_page_view`, `model_result.required_return_price` en `model_display.nominal_outcome` | Gewogen V0 uit de economische paden, vereiste verkoop met vaste dividenden en terminale verkoop op H. Totaalrendement op P0 zonder herbelegging. |
| Waarderingscurve | **Geldig · alleen skill** · `belief_results.derive_curve` | Schaalfactor 0,05 tot en met 10. De factor schaalt per scenario de operationele verkoopwaarde per aandeel op H (de gekozen verkoopwaarde minus de netto brug). De netto brug voor kas en claims, de dividenden en de scenariogewichten blijven vast. Vergelijk ongeronde getallen met de A.13-toleranties hierboven en laat aantallen en statussen exact aansluiten. |
| Rente, CAPM en historische alternatieven | **Geldig · alleen skill** · `decision_evidence.alternatives`, `historical_distribution`, `audit_alternatives_data.prepare` | Bronnen, valuta en peildatum uiterlijk op de analysepeildatum. Vóór kosten en belasting. Vaste risicovrije rente in beleggersvaluta voor H. Brede index met aaneengesloten jaarlijkse totaalrendementen, H-jaarsvensters en p10/p90 vanaf 30 vensters. Bij valutaverschil dient de reeks uitsluitend als context. |
| Modelverlieskans | **Geldig · alleen skill** · `audit_common.stock_distribution` | Som van genormaliseerde gewichten bij scenario-IRR < 0. Historische verliesfrequentie is het aandeel H-jaarsvensters met rendement < 0. |

Rekenversie 5 vervangt drie regels uit de tabel hierboven. De andere regels gelden ongewijzigd.
V4-runs behouden hun opgeslagen uitkomsten.

| Regel | Status en reden | Toepassingsgrens en tolerantie |
|---|---|---|
| Netto uitkeringsrendement | **Geldig · afwijking van skill** · `cover_evidence.validate` telt bruto inkoop zonder uitgifte en overschat zo wat de aandeelhouder ontvangt. | Dividend per aandeel/P0 plus (bruto inkoop − uitgifte)/beurswaarde. Inkoop is het bruto transactiebedrag. Uitgifte: emissie tegen geld als geplaatste aandelen × uitgifteprijs, aandelenbeloning als aan personeel geleverde aandelen × beurskoers op de leveringsdatum, kasbeloning nul. Elke transactie telt eenmaal, ook een nul vraagt een bron. Dividend, inkoop en uitgifte hebben dezelfde jaarperiode en grondslag, met een bron uiterlijk op de koersdatum van P0. Beurswaarde heeft een bron en geldt op die koersdatum. Elke getroffen uitkomst krijgt een status en reden; bruikbare deeluitkomsten blijven bewaard. Getallen `atol = 1e−9`, `rtol = 1e−8`; statussen, perioden en grondslagen exact. |
| Percentielband historische alternatieven | **Geldig · afwijking van skill** · `historical_distribution` telt rollende vensters, die bij H > 1 overlappen en zo een band suggereren die de reeks niet draagt. | Bewaar het aantal niet-overlappende vensters ⌊jaren/H⌋. Vanaf 30 daarvan p10 en p90 over alle rollende H-jaarsvensters met de bestaande interpolatie; daaronder beide leeg met het aantal in de beperking. Min, max, gemiddelde en verliesfrequentie blijven op de rollende reeks. Getallen `atol = 1e−9`, `rtol = 1e−8`; aantallen exact. |
| Gewicht verliesscenario’s en gewogen IRR | **Geldig · afwijking van skill** · `audit_common.stock_distribution` noemt de som van scenariogewichten een verlieskans en het gewogen rendement een gemiddelde. | `gewicht_verliesscenarios` vervangt `modelverlieskans` en `modelverdeling.gewogen_irr` vervangt `modelverdeling.mean`. Alleen de naam wijzigt; de waarde is exact gelijk aan v4. |

Rekenversie 6 voegt vier rapportvelden toe ([rapport-voorpagina](../.ai/features/.archive/rapport-voorpagina/spec.md#resultaat));
de regels hierboven gelden ongewijzigd en v5-runs tonen bij deze velden ‘niet in deze versie’.
Per boekjaar: underlying marge, omzetgroei tegen het direct voorafgaande boekjaar en
nettoschuld/EBITDA op balansdatum; per run: kasrendement J1 (FCFE van Basis in jaar 1 op
P0 × openingsaandelen). Ontbrekende invoer, geen voorgaand jaar, EBITDA ≤ 0 of een
niet-positieve noemer geeft status ‘niet van toepassing’ met reden.

Rekenversie 10 laat beslissende lacunes als redenen staan zonder prijsgrenzen, modelzone
of afgeleide maten te blokkeren. De blokkadecontrole voor lacunes vervalt; de controles voor
financierings- en buffertekorten blijven gelijk. Runs tot en met v9 behouden hun opgeslagen
uitkomsten en worden niet stilzwijgend met v10 herrekend.

De `$aandeel`-rapportage behoudt de vaste scenariovergelijking, waarderingsopbouw, prijs/rendement- en prijs/veiligheidsmargegrafieken en koopzonetoets. Beslissende beperkingen staan ook in het hoofdrapport. De volledige rekenreeks mag naar een uitvoerbijlage, maar een financieringsblokkade of dragende aanname mag daar niet worden verstopt.

**Rekenkundige aansluiting bewijst alleen consistentie.** Een sluitende horizonidentiteit, een ingevulde rationale of een geslaagde test bewijst geen plausibel herstel, beschikbare financiering of realiseerbare eindmultiple. Economische onderbouwing en numerieke controles krijgen afzonderlijke beoordelingen.

Bij vastlegging van deze bijlage zijn de veertien jaarbruguitkomsten uit voorbeeld 1, de terminale uitkomst uit voorbeeld 2 en de zes IRR's en koopgrens uit voorbeeld 4 gecontroleerd tegen de beschikbare `$waarde` v3-functies. De horizonidentiteit uit voorbeeld 3 is afzonderlijk met decimale hoge precisie nagerekend. Dit valideert de voorbeelden, niet de nog te bouwen AIMM-implementatie.

### A.14. Nog te bouwen ten opzichte van de bestaande hulpscripts

De bijlage specificeert het doelcontract; zij claimt geen voltooide implementatie. De eerste bouwstap omvat in ieder geval:

1. Afzonderlijke H en N, met vervolgwaarde op H en expliciete per-aandeelontwikkeling.
2. Economische V0 naast persoonlijke M(q), met herkenbare behandeling van financiële middelen en risicovoeten.
3. Het AIMM-beslisprofiel met q, houdgrens, verliesbudget en concentratiegrens. De gewogen prijsregel, modelzone, q-toets en ernstige stresstoets volgen A.10.
4. Uniforme geldigheidsstatussen voor waardering, liquiditeitsscope, convenanten en koopgrens, inclusief openingsstand en toetsmomenten.
5. Opslag van kernaannames, volledige reeksen, profielkeuzes, varianten en controle-uitkomsten achter de modulecontracten.

De bestaande jaarbrug en terminale FCFE-functies zijn herbruikbare startpunten. De v3-hulp heeft reeds subperiodetoetsing, maar toetst kredietcontracten en convenanten niet automatisch. De eenvoudige `$aandeel`-horizonhulp veronderstelt vaste aandelen en constante discontering; complexe aandelenpaden vragen passende implementatie. Geen ontbrekende functie wordt vervangen door een gelijknamig veld met een andere betekenis.
