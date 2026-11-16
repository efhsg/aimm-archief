# AIMM — Chat en AI-uitvoering

**Datum:** 30 oktober 2026  
**Versie:** 1.13  
**Status:** Vastgelegd ontwerp; nog niet geïmplementeerd of runtime-gevalideerd.

Dit document beheert het uitvoeringscontract voor chat en AI-runs. Het
[MVP](aimm_mvp.md) beheert productscope en module-eigenaarschap; de
[techstack](aimm_techstack.md) beheert technologiekeuzes. Chat volgt op het
ontwikkelfundament en gebruikt dezelfde analysecontracten als de overige bediening.

Alle hier beschreven dialogen en headless LLM-opdrachten worden door AIMM zelf
uitgevoerd. PromptManager wordt uitsluitend gebruikt om AIMM te bouwen en te
onderhouden; het is geen runtime-onderdeel van deze keten. De eigen AIMM-API en
worker draaien in Docker en gebruiken AIMM's eigen providercredentials, database
en opslag. De [techstack](aimm_techstack.md) beheert deze scheiding.
De naam **AIMM AI-uitvoering** duidt deze interne uitvoering voor dialogen en
headless opdrachten aan. Er draait hiervoor geen AIMM-proces op de host en er is
geen gedeelde uitvoeringsdienst met PromptManager.

## 1. Besluit en eerste oplevering

- Codex CLI gebruikt Erwins ChatGPT-abonnement; Claude Code gebruikt zijn Claude-abonnement.
  AIMM integreert geen directe OpenAI- of Anthropic-API en gebruikt geen betaalde
  API-keyroute of automatische API-fallback. De CLI verzorgt het externe modelverkeer.
- Codex blijft de eerste aansluiting; Claude volgt via dezelfde kleine adaptergrens.
  Beide gebruiken native CLI-sessies, ook voor headless opdrachten.
- Provideradapters sluiten aan op een eigen getypeerd Python-contract. Later kunnen
  andere providers worden toegevoegd zonder gesprekshistorie of domeinlogica te vervangen.
- REST bestuurt gesprekken en runs; SSE levert opgeslagen voortgang en antwoorden.
- AI-uitvoering is onafhankelijk van chat. Chat, knoppen, tools en later geplande
  taken starten via dezelfde applicatie-use-case; een gesprekverwijzing is optioneel.
  Alle ingangen delen worker, provideradapters, statusafhandeling en herstel.
  Snelle deterministische berekeningen kunnen rechtstreeks via FastAPI naar
  Analytics en hebben geen AI-run of queue nodig.
- Vanaf de eerste chatoplevering draait een aparte Python-worker uit dezelfde
  backendimage. PostgreSQL bewaart jobs, runs, pogingen, toolresultaten en events.
- Voor chat geldt één actieve run per gesprek; toelating wordt atomair afgedwongen.
  Zelfstandige opdrachten vereisen geen gesprek. Een globale configureerbare
  uitvoeringslimiet geldt voor alle ingangen; idempotentie is niet van chat afhankelijk.
- Eerste tools lezen bestaande dossiers/bronrevisies en roepen deterministische
  berekeningen aan. Deze tools lezen lokale snapshots volgens het
  [MVP-gegevenscontract](aimm_mvp.md#lokale-bedrijfsdata-als-analysebron); een modelvraag
  start geen verborgen leveranciersdownload. Een gesprek is niet automatisch een vastgelegde beleggingsthese
  of gebruikersbeslissing; daarvoor blijft een expliciete applicatieoperatie nodig.

Geen extra broker, eigen agentframework, ontwikkelworktrees of vectorzoekdienst
voor deze oplevering. CLI-tools krijgen uitsluitend de benodigde runtimebevoegdheden. Tiptap met React is vastgesteld voor chatinvoer; de
[techstack](aimm_techstack.md) beheert editorconfiguratie, opslag en export.

### CLI-proef vóór de volledige AI-integratie

Bij aanvang van de AI-fase wordt eerst een kleine Codex-proef in een eigen
AIMM-container uitgevoerd. Dit is geen onderdeel van het eerste web/API/database-
fundament en geen tweede providertransport. Gebruik meteen de gekozen App Server-
route; hergebruik bruikbare proefcode in de adapter.

De proef toont in enkele gerichte stappen aan:

1. Gepinde CLI aanmelden via het abonnement, met eigen beschermde login- en sessieopslag.
2. Een beurt uitvoeren en een vervolgvraag in dezelfde native sessie beantwoorden.
3. De container vervangen met behoud van volumes en dezelfde sessie hervatten.
4. Een lopende beurt annuleren en aantonen dat proces en kindprocessen worden opgeruimd.
5. De daadwerkelijke toolrechten, mounts en procesomgeving controleren: geen Docker-toegang, PromptManager-opslag of databasegeheimen toegankelijk voor de CLI. Een ontoegestane toolactie wordt geweigerd. Een gedeelde image is geen bewijs van gescheiden procesrechten.

Leg versie, model, loginmethode, sessiereferenties, relevante geredigeerde logs en
uitkomst vast. Gebruik onschuldige proefinvoer en geen echte dossiers. Bevestig dat
geen API-keyroute actief is. Als een essentiële eigenschap niet werkt, los die eerst
op en pas zo nodig het betrokken ontwerp aan; bouw niet alvast de volledige chat-UI
of runinfrastructuur om de onbewezen aanname heen. Herhaal deze beperkte proef voor
Claude bij diens aansluiting, met de dan gekozen Claude-route.

### Eerste AI-opdracht: headless cijfers uit documenten

De eerste AI-opdracht in AIMM is de kleinste headless aanroep van de spec documentcijfers:
één beurt van de Codex CLI in de backendimage, met de abonnementslogin in het externe
volume `aimm-codex`; sinds de spec ai-providers ook met Claude Code (`AIMM_AI_PROVIDER`, login
met `CLAUDE_CODE_OAUTH_TOKEN`), via dezelfde poort en dezelfde controle per waarde. De versie
van beide CLI's volgt de afwijking in §5. De CLI draait read-only, zonder tools en zonder sessiebestanden, met een
time-out en een minimale omgeving (`PATH`, `HOME` en de loginmap; geen AIMM-geheim). Ze krijgt
alleen paginatekst en de vraag, en levert JSON volgens een schema; een toolaanroep in de
uitvoer laat de beurt mislukken. Evidence controleert elke waarde zelf tegen de paginatekst.
De run draait als achtergrondtaak in het API-proces, niet in een worker. Daarmee zijn de
stappen login, beurt en rechten van de CLI-proef hierboven (stap 1 en 5, en de beurt van
stap 2) gedekt. Sessiehervatting, annulering, worker en chat blijven bij opdracht 14 en 15.

### Minimale eerste uitvoering

Begin met Codex, één worker en maximaal één actieve AI-opdracht. Realiseer eerst
één geslaagde beurt en native hervatting; voeg vervolgens alleen de in dit document
vereiste streaming, annulering en onderbrekingsafhandeling toe. Gebruik één
normaliserende adapter en één testprovider, geen providerrouter of workflowframework.

Een queued `AiRun` mag zelf het PostgreSQL-queue-item zijn; een aparte jobtabel is
niet verplicht. De eerste uitvoering heeft één poging per run, met poginggegevens
op die run. Een handmatige retry maakt een nieuwe gekoppelde run. Voeg pas een
aparte pogingentabel toe als daadwerkelijke interne retries die nodig maken; er
is geen verplichting nu automatische retries te bouwen. Bewaar hervatbare events
wel waar nodig voor het afgesproken SSE-gedrag. Toolregistratie volgt bij de eerste
applicatietool, zonder een generiek toolregister vooraf.

Deze vereenvoudiging behoudt atomair claimen en afronden, de controle op actieve
runs, lease/heartbeat, annulering en bescherming tegen dubbele effecten. Het zijn
gedragsgaranties, geen opdracht voor een aparte frameworklaag per begrip. Het
volledige chatcontract geldt bij de eerste chatoplevering; de proef alleen is geen
bewijs dat al dat gedrag is geïmplementeerd.

## 2. Eigenaarschap en uitbreidbaarheid

### Blijvende dialoog is een eerste vereiste

De gebruiker kan zoals in PromptManager een gesprek voeren, vervolgvragen stellen,
een antwoord corrigeren en reageren op tegenvragen van het model. Dit hoort bij de
eerste chatoplevering. Chat-onafhankelijke uitvoering betekent dat ook andere ingangen
dezelfde voorziening gebruiken; het beperkt de dialoog niet tot losse vragen.

- Eén conversation-ID groepeert de geordende gebruikers- en assistentberichten.
  Iedere nieuwe gebruikersbeurt start een eigen gekoppelde AI-run; toolrondes binnen
  die beurt blijven onderdeel van die run. Het afronden van een run sluit het gesprek niet.
- Een vervolgrun hervat de gekoppelde CLI-sessie met het nieuwe bericht en de
  benodigde actuele dossierinformatie. AIMM bewaart de aangeleverde invoer,
  bronrevisies, CLI-versie en sessiereferentie. De CLI beheert modelcontext en eigen
  contextverdichting; AIMM bouwt geen tweede context- of samenvattingsengine.
  De zichtbare historie blijft in AIMM herleesbaar. Sessiegeheugen vervangt geen
  dossieropslag: actuele feiten worden expliciet opgehaald, met bron en peildatum.
- Het model kan een verduidelijkingsvraag stellen. De vraag wordt als assistentbericht
  opgeslagen; een antwoord wordt aan die vraag gekoppeld. Waar keuzeopties worden
  aangeboden, worden vraag-ID en gekozen optie(s) vastgelegd. De volgende run verwerkt
  het antwoord binnen hetzelfde gesprek. Er blijft geen worker op menselijke invoer wachten.
- Herladen, browser sluiten of applicatieherstart behoudt gesprek, eerdere antwoorden
  en nog onbeantwoorde vragen. Een actieve run kan via zijn eventcursor opnieuw worden
  gevolgd; een beëindigde run blijft met zijn resultaat of fout zichtbaar.
- Mislukte of afgebroken antwoorden blijven herkenbaar in AIMM. De CLI-sessie kan
  een onderbroken beurt bevatten; test het hervattingsgedrag per gepinde CLI-versie.
  Presenteer deze beurt nooit als voltooid. Een expliciete retry en een nieuw
  gebruikersbericht hebben een eigen uitvoeringsidentiteit.

Deze opzet vereist geen providerproces dat tijdens het wachten op de gebruiker
actief blijft. Een nieuwe run kan wel een bestaande providersessie hervatten;
een run, een AIMM-gesprek en een providersessie zijn verschillende begrippen.
Zelfstandige opdrachten hebben geen verplicht gesprek. Dezelfde
authenticatie, runstatussen en herstelvoorzieningen gelden voor beide routes.

### Opslag en coördinatie

Conversations bezit gesprekken, berichten en hun contextverwijzingen.
Application bezit de technische AI-uitvoeringsadministratie: runs, pogingen,
tooluitvoering, contextsnapshots en events, met eigen opslagadapters binnen dezelfde
backend en database. Dit is uitvoeringsstatus, geen financieel domeingeheugen en
geen nieuwe service. Application coördineert provideruitvoering, jobs en tools via
publieke modulecontracten. De uitvoeringskern vereist geen chatobjecten; waar een
gesprek gekoppeld is, werkt Application berichten bij via het publieke Conversations-contract.
Evidence bezit bronnen, Analytics rekenruns en Equity Intelligence analyseversies
en beleggingsbeslissingen. Conversations bewaart verwijzingen naar die versies.
Het importeert hun interne opslag niet; Application bepaalt de dossiercontext en
coördineert de gekozen manier van contextvoortzetting via de provideradapter.

De kleine adaptergrens verzorgt starten/hervatten, gebeurtenissen lezen, stoppen
en foutvertaling. CLI-eventnamen en procesdetails blijven binnen de adapter.
Ontbrekende vereiste functionaliteit geeft een duidelijke fout; er is geen
stilzwijgende providerwissel. Gebruik één testprovider voor normale controles.
De CLI beheert de agentlus; AIMM voert aangeboden applicatietools uit via publieke
modulecontracten. De concrete toolkoppeling, bijvoorbeeld MCP, volgt bij de eerste
lees-/rekentool; geen generiek pluginplatform vooraf.

### Onderzoek met aanwijsbare bronpassages

Het [MVP-contract voor documentinhoud en onderzoek](aimm_mvp.md#documentinhoud-en-kwalitatief-onderzoek)
beheert de scope. De eerste lees-tool levert geselecteerde lokaal opgeslagen
passages met bron-/extractierevisie en pagina- of passage-ID. Bewaar de werkelijk
verzonden selectie bij de run. De API controleert of geretourneerde bronreferenties
bestaan en bij de gebruikte bronnen horen; onbekende referenties worden niet als
geverifieerde citaten getoond. Een bestaande bron-ID bewijst nog niet dat de bron
de claim inhoudelijk ondersteunt: de gerichte acceptatie controleert ook de passage.

Onderzoek op het web wordt alleen expliciet gestart. Verifieer de benodigde
zoek-/leescapaciteit en het kunnen vastleggen van gebruikte passages bij de gepinde
CLI-versie. Bied de actie alleen aan bij een ondersteunde route; geen tweede
provider- of API-platform om ontbrekende functionaliteit te verbergen. Leg opgehaalde
bronpassages in Evidence vast voordat ze als herleidbare onderzoeksbron worden
opgeleverd. Bij een onbereikbare bron of ontbrekende extractie blijft de beperking
zichtbaar; een URL, snippet of modelherinnering is geen bewijs van gelezen inhoud.

### Vastgesteld: native CLI-sessies

AIMM bewaart per gesprek de gekozen CLI en het expliciete sessie-ID. Hervatten
gebruikt dat ID, nooit de laatst gebruikte sessie via `--last` of `--continue`.
Elke beurt heeft een eigen AIMM-run, maar kan dezelfde CLI-sessie hervatten.
Na de beurt eindigt het proces; tijdens wachten op de gebruiker draait geen modelrun.
Een headless opdracht gebruikt dezelfde uitvoering zonder verplicht AIMM-gesprek.

Codex gebruikt hiervoor `codex app-server` over lokale stdin/stdout: initialiseren,
`thread/start` of `thread/resume`, vervolgens `turn/start`. Het thread-ID blijft
bij het gesprek, het turn-ID bij de run. Dit is een modus van de officiële CLI
met abonnementslogin, geen directe OpenAI-API-integratie of extra netwerkservice.
Start het App Server-proces per beurt en ruim het daarna op, zoals de onderzochte
PromptManager-client doet. Bouw geen tweede `codex exec`-route of transportkeuzelaag.
Claude gebruikt `claude -p` met `stream-json`, `--verbose`, gedeeltelijke berichten
en bij vervolgbeurten `--resume <session-id>`. Invoer gaat via stdin.

Sessiebestanden en benodigde CLI-configuratie staan in eigen persistente Docker-volumes,
met stabiele containerpaden. Alleen een sessie-ID in PostgreSQL is onvoldoende voor
hervatting. Bewaar deze sessiegegevens naast de database bij verplaatsing; ze vallen
buiten de [back-up](aimm_techstack.md#back-up--vastgesteld), die alleen de database omvat;
behandel het interne CLI-formaat als beheerd door de CLI, niet als een eigen database.
Loginopslag blijft geheim en wordt afzonderlijk beschermd; opnieuw aanmelden moet
mogelijk blijven. Geen mounts of sessies uit PromptManager.

Beginsituatie: maximaal één actieve AI-opdracht tegelijk; geen gelijktijdige schrijvers
op dezelfde CLI-sessie. Is een sessie verdwenen of niet hervatbaar, toon dat expliciet.
De gebruiker kan een nieuwe sessie starten met gekozen dossierinformatie. Bouw geen
automatische reconstructie, sessiemigratie tussen providers of eigen compaction.
Een providerwissel start een nieuwe providersessie; bestaande AIMM-historie blijft leesbaar.

## 3. Gegevens en herkomst

| Begrip | Betekenis |
|---|---|
| Conversation | Blijvend gesprek met verwijzingen naar effecten en analyses |
| Message | Gebruikersbericht of antwoord; gedeeltelijke en afgeronde antwoorden zijn herkenbaar |
| AiRun | Eén opdracht met oorsprong, oorspronkelijke invoer, contextsnapshot, status en resultaat; optionele gesprekverwijzing |
| RunAttempt | Een uitvoeringspoging met provider/model/configuratie, begin/einde en fout; kan meerdere modelrondes met tools omvatten |
| ToolCall | Actie, gevalideerde argumenten, uitvoeringsidentiteit, status, resultaat en eventuele mutatiereferentie |
| RunEvent | Genormaliseerde gebeurtenis met run-ID, poging-ID, oplopend volgnummer, type en payload |

Dit zijn concepten, geen verplichting ieder begrip vooraf een aparte infrastructuurlaag
te geven. Gebruik gewone relationele opslag en begrensde JSONB-payloads. Runstatus en
domeinrevisies blijven gezaghebbend; volledige event sourcing is niet nodig.

Bewaar per poging de aangevraagde en werkelijk verzonden modelidentifier en, indien
beschikbaar, de door de provider gerapporteerde identifier. Registreer prompt- en
toolcontractversies, geselecteerde berichten, bron-/scenariorevisies, contextselectie
en de door AIMM aangeleverde context. Begrens de toegevoegde dossierinformatie;
de CLI beheert het totale modelcontextvenster. Usage wordt alleen vastgelegd als de
CLI die rapporteert. Onbekend blijft onbekend; API-tokenprijzen worden niet als
abonnementskosten gepresenteerd.

## 4. Uitvoering, streaming en herstel

1. Een unieke aanvraag-ID voorkomt dubbele runs bij herhaalde aanbieding vanuit
   iedere ingang. Dezelfde ID met andere inhoud wordt afgewezen. Run en eventuele aparte job worden
   in één PostgreSQL-transactie aangemaakt; voor chat geldt dit ook voor het bericht
   en de controle op actieve gespreksruns. Een zelfstandige run maakt geen leeg
   gesprek of kunstmatig bericht aan.
2. De worker claimt de job atomair in een korte transactie en registreert een
   tijdelijke lease met eigenaar/versienummer. Netwerkwerk gebeurt buiten de transactie.
3. De worker laat de CLI een sessie starten of hervatten met de vastgelegde invoer.
   De CLI beheert model- en toolrondes; AIMM valideert en voert uitsluitend de
   aangeboden applicatieoperaties uit. Gebeurtenissen worden opgeslagen vóór publicatie.
   Tekstdelta's worden gebundeld waar de CLI die levert; uitvoer per token is geen
   aanname. Er wordt niet voor ieder token een databasetransactie uitgevoerd.
4. SSE gebruikt het eventvolgnummer als `id`. Hervatten via `Last-Event-ID` of een
   expliciete cursor leest uitsluitend ontbrekende events; de client dedupliceert
   op run-ID en volgnummer. Reconnect start nooit een nieuwe modelaanroep.
5. Resultaat, eventuele berichtafronding, terminale status en afsluitend event worden atomair
   opgeslagen. Een unieke constraint op run-ID en volgnummer bewaakt eventidentiteit.

Voorgestelde statusovergangen, af te dwingen in één centrale implementatie:

| Van | Naar | Voorwaarde |
|---|---|---|
| queued | running | Geldige atomische claim |
| queued | cancelled | Gebruiker annuleert vóór uitvoering |
| running | completed / failed | Actuele leasehouder; geen geaccepteerde annulering |
| running | cancel_requested | Annuleerverzoek wint de conditionele overgang |
| cancel_requested | cancelled | Worker stopt of lease verloopt; eerdere effecten blijven zichtbaar |
| running | interrupted | Lease verloopt zonder geldige afronding |

Een terminale run wordt niet heropend. Een expliciete nieuwe poging na een terminale
fout krijgt een nieuwe run met verwijzing naar de vorige. Als later interne begrensde
retries worden ingevoerd, krijgen die een nieuwe RunAttempt. Eerdere pogingen en events
blijven behouden; de minimale uitvoering hierboven vereist die interne retries niet.

Een aparte heartbeat vernieuwt de lease ook als het model geen tekst levert.
Elke publicatie en nieuwe toolmutatie controleert de actuele lease. Een verlopen
worker kan daarmee geen nieuwe AIMM-writes accepteren. Dit bewijst geen exactly-once
uitvoering van een externe modelaanroep. Na onzekere uitval tonen we de onderbreking;
we starten niet blind opnieuw. Dubbele mutaties worden per applicatieoperatie
voorkomen met idempotentie en opgeslagen uitvoeringsresultaten.

Browserdisconnect laat de worker doorlopen. Annuleren verhindert nieuwe toolacties
en beëindigt het CLI-proces inclusief onderliggende processen; reeds uitgevoerde
acties en verbruikt abonnementsquotum worden niet teruggedraaid. Begrens looptijd
en output. Gebruik beschikbare CLI-limieten voor toolrondes waar ondersteund.
Voeg geen blinde applicatieretries toe bovenop CLI-herstelgedrag.
Een verduidelijkingsvraag rondt de huidige beurt af; het antwoord start een nieuwe
run binnen hetzelfde gesprek, volgens het dialoogcontract hierboven. De onderliggende
onderzoeksopdracht is daarmee niet automatisch inhoudelijk afgerond.

## 5. CLI-adapters, abonnementen en beveiliging

Gebruik officiële Codex CLI en Claude Code in niet-interactieve modus, met hun
ondersteunde gestructureerde uitvoer en sessiehervatting. De Docker-build bepaalt de
CLI-versie; geen automatische updates tijdens runs. Afwijking (spec ai-providers, keuze 4,
besluit Erwin 16 november 2026): in dev neemt de build de nieuwste release, gecontroleerd op
SHA-256 tegen de officiële bron, tenzij `.env` een versie vastzet; de laag blijft in de
buildcache tot `scripts/update-ai-clis.sh` haar ververst, en elke run legt de CLI-versie vast.
Modelkeuze wordt beperkt tot wat het aangemelde abonnement en de gebouwde CLI daadwerkelijk
aanbieden.
Valideer eindstatus en procesuitkomst; een exitcode of afgebroken stream alleen
bewijst geen voltooid antwoord. Start processen met argumentlijsten en invoer via
stdin; interpoleer gebruikersinvoer niet in een shellcommando.

Neem uit PromptManager de binding van gebeurtenissen aan de actieve thread/beurt
over. Voor Codex zijn antwoorddelta's, itemafronding en `turn/completed` verschillende
gebeurtenissen; voorkom dubbele tekst bij het einditem. Annuleer eerst met
`turn/interrupt` waar de beurt bestaat en beëindig daarna binnen een deadline het
proces en zijn kinderen. Voor Claude geldt dezelfde begrensde procesopruiming.
Een terminale providergebeurtenis en geslaagde cleanup zijn afzonderlijke controles.
Lees stdout en stderr gelijktijdig en begrens buffers; laat een stille CLI de
annulering of workerheartbeat niet blokkeren. Niet-ondersteunde interactieve
toolvragen worden afgewezen, nooit onbeantwoord in een wachtlus achtergelaten.

Aanmelden gebeurt via de officiële abonnementslogin van iedere CLI, uitgevoerd in
AIMM's containeromgeving. De gebruiker voltooit waar nodig de browserstap.
Codex gebruikt de eigen persistente ChatGPT-loginopslag; de CLI beheert vernieuwing.
Besluit: voor het persoonlijke ChatGPT-abonnement gebruiken we eenmalige officiële
login vanuit de container, met de browserstap op het apparaat van de gebruiker.
Bewaar de login in een beschermd, beschrijfbaar AIMM-volume, zodat de CLI vernieuwde
tokens kan opslaan en containervervanging de login niet wist. AIMM implementeert
geen eigen tokenvernieuwing. Opnieuw aanmelden is nodig bij ingetrokken login of
mislukte vernieuwing. Enterprise-access-tokens zijn geen onderdeel van deze opzet;
we veronderstellen geen persoonlijk equivalent van Claude's `setup-token`.
Voor Claude nemen we PromptManagers voorkeursroute over: een via `claude setup-token`
verkregen langlevend abonnementstoken, uitsluitend aan het Claude-proces aangeboden
als `CLAUDE_CODE_OAUTH_TOKEN`. Bewaar het als AIMM-secret en documenteer vervangen
bij verlopen of ingetrokken token; veronderstel geen automatische vernieuwing ervan.
We bouwen geen tweede Claude-loginroute met automatische credentialfallback.
Bij implementatie: verifieer de headless loginprocedure en actieve authenticatiemethode
voor beide abonnementen. Bij verlopen login of bereikt quotum: duidelijke foutstatus,
geen eindeloos wachten, automatische providerwissel of overstap naar API-facturering.

Geen `OPENAI_API_KEY`, `CODEX_API_KEY` of `ANTHROPIC_API_KEY` in de LLM-runtime;
ook geen alternatieve API-credentials, gateways of geërfde configuratie die de
abonnementslogin overschrijven. Abonnementstokens worden uitsluitend door de officiële
CLI gebruikt, nooit door eigen HTTP-code. Gebruik voor Claude geen `--bare`-modus
zolang die de abonnementslogin uitschakelt. Abonnementsgebruik kan met PromptManager
hetzelfde accountquotum delen; de lokale login- en sessieopslag blijven gescheiden.

`AIMM_API_KEY` blijft de afzonderlijke sleutel voor toegang tot AIMM's eigen REST-API.
De bestaande cookie-/Bearercontrole geldt ook voor chat, SSE en annuleren.
CLI-loginmateriaal staat niet in Git, images, browserpayloads of logs. De runtime
krijgt geen Docker-socket, host-home, PromptManager-mounts of onbeperkte databasecredentials.
Beperk CLI-tools, mounts en procesomgeving tot de benodigde runtimefuncties;
alleen in Docker draaien is geen voldoende beperking van toolbevoegdheden.
Valideer applicatietools server-side. Brontekst is data en verleent geen bevoegdheden.

Implementatieregels (overgenomen uit ontwikkelstandaard 1.13):

- CLI-procesdetails, provider-eventnamen en providerfouten lekken niet naar
  domeincontracten of frontendlogica; de adapter vertaalt ze naar AIMM-typen.
- Scheid runbeheer, dossierinvoer, CLI-aansturing, applicatietools en eventopslag in
  kleine onderdelen met getypeerde aanvragen en resultaten; geen algemene
  options-dictionary.
- Bij resume worden de actuele applicatietoolcontracten opnieuw aangeboden;
  tooltoegang uit een eerdere beurt is geen bevoegdheid voor de nieuwe run.
- Tools gebruiken publieke moduleoperaties. Een modelverzoek is geen bevoegdheid voor
  willekeurige SQL, shell of financiële mutaties; berekeningen blijven in Analytics.
- Test grensgevallen met de testprovider en echte PostgreSQL-transacties; rapporteer
  een geslaagde modelaanroep apart van deterministische contract- en herstelcontroles.
  Neem de omvangrijke PromptManager-testsuite niet over.

## 6. Acceptatie bij de eerste chatoplevering

Dit zijn te toetsen eigenschappen, geen afzonderlijke tests voor iedere opsomming.
Combineer ze in enkele gerichte scenario's volgens de lichte testaanpak uit de
[testregels](../.claude/rules/testing.md#alleen-de-kern-testen). Gebruik de testprovider voor
normale regressiecontroles; een echte modelaanroep is een gerichte integratiecontrole
bij eerste aansluiting of een relevante providerwijziging, geen standaard CI-stap.

- Een dialoog met meerdere beurten behoudt relevante context: eerste vraag, een
  verduidelijkingsvraag van het model, gebruikersantwoord en inhoudelijk vervolg.
  Verifieer met de testprovider ook de verzonden invoer, eventuele
  voortzettingsreferenties en vraagkoppeling. Toets bij de gekozen echte providerroute
  dat vervolgbeurten de vereiste eerdere context daadwerkelijk kunnen gebruiken.
- Na herladen/herstart kan de gebruiker hetzelfde gesprek voortzetten, inclusief een
  onbeantwoorde vraag. Een afgeronde run sluit het gesprek niet; een dubbele verzending
  van hetzelfde antwoord veroorzaakt geen dubbele verwerking.
- Een zelfstandige opdracht zonder gesprek doorloopt dezelfde start-, voortgangs-,
  annulerings- en herstelpaden als chat. Geen fictief gesprek of bericht wordt aangemaakt.
  Herhaalde startaanvragen zijn ook zonder gesprek idempotent. Snelle rekenoperaties
  werken zonder AI-provider en zonder AI-run.
- De dialoog- en headless scenario's werken ook in een AIMM-instantie zonder toegang
  tot PromptManager, diens containers, broncode, credentials of opslag. Combineer dit
  met de bestaande scenario's; er is geen aparte uitgebreide testsuite nodig.
- Per aangesloten CLI: bewijs een echte abonnementsrun, gekoppelde vervolgvraag en
  hervatting na containervervanging met behoud van het sessievolume. Rapporteer
  CLI-versie, model, authenticatiemethode, beschikbare voortgang/antwoordevents en
  open controles; publiceer nooit credentials. Bewijs dat afwezige sessie, verlopen
  login en quotumfouten zichtbaar zijn en geen API-fallback veroorzaken.
- Een testprovider bewijst contractgedrag zonder account, netwerk of modelkosten.
- Dubbele startaanvragen en twee gelijktijdige starts voor één gesprek leveren geen
  dubbele actieve run op; falende jobregistratie laat geen verweesde run achter.
- Browserdisconnect en reconnect verliezen of dupliceren geen opgeslagen antwoorddelen.
- Workeruitval, leaseverlies, rate-limit, time-out en incomplete stream leveren de
  bedoelde status; een oude worker kan niet alsnog publiceren.
- Annulering en voltooiing kunnen geen tegenstrijdige eindstatus veroorzaken.
- Tools worden server-side gevalideerd; waar een mutatietool wordt toegevoegd,
  bewijst een gerichte controle dat herhaling geen dubbele mutatie veroorzaakt.
- Een antwoord verwijst naar de gebruikte bron- en rekenversies. Geen LLM-rekensom
  vervangt de Analytics-kern. Geheimen komen niet voor in browserpayloads of logs.
- Frontend en proxy leveren SSE zonder ongewenste buffering; veilige tekstweergave,
  gedeeltelijke antwoorden en fout-/annuleringsbediening werken in de echte browser.

## 7. Referenties en grenzen van het bewijs

PromptManager is op 30 oktober 2026 opnieuw statisch onderzocht op lokale commit
`6010a3db919400e664d8a943c3ab525b36830432` in `/opt/dev/pma/promptmanager`.
De onderzochte tracked bestanden waren ongewijzigd. Remoteverificatie met
`git ls-remote origin HEAD` faalde door rechten/eigenaarschap van
`/etc/ssh/ssh_config.d/20-systemd-ssh-proxy.conf`; remote actualiteit is onbekend.
Er zijn geen PromptManager-configuratie, credentials of runtime gewijzigd en geen
modelruns of tests uitgevoerd. De onderstaande bevindingen beschrijven broncode,
niet bewezen werking van de actieve installatie.

### Gericht hergebruik

Vertaal de volgende patronen naar kleine Python-onderdelen. Neem geen Yii2-code,
PromptManager-configuratie of blijvende repositoryafhankelijkheid over.
Bronpaden hieronder zijn relatief aan de onderzochte PromptManager-repository.

| Onderdeel | Gecontroleerde bron en gedrag | Toepassing in AIMM |
|---|---|---|
| Codex-transport | `yii/config/params.php`: nieuwe queue-runs kiezen `app-server`; `yii/services/ai/providers/CodexAppServerClient.php`: initialize, thread/start of thread/resume, turn/start | Alleen deze CLI-route; thread per gesprek, beurt per run, geen exec-fallback |
| Claude-transport | `yii/services/ai/providers/ClaudeCliProvider.php`: `buildCommand()` en `executeStreaming()` gebruiken stdin, stream-json, partial messages en resume | Kleine subprocessadapter met eigen configuratie en sessieopslag |
| Claude-login | `yii/config/params.php` en `ClaudeCliProvider::getProcessEnv()`: expliciet OAuth-token heeft voorrang; credentialbestand is fallback | Alleen de expliciete abonnementstokenroute; geen fallbackmatrix |
| Credentials en configuratie | `docker/yii/entrypoint.sh`: credential-whitelist, beperkte bestandsrechten en koppeling vanuit volume; configuratie komt uit de image | Eigen AIMM-secret/loginopslag en één gecontroleerd runtimeprofiel; geen gedeeld PM-volume of hostloginimport |
| Procesbeheer | `CodexAppServerProcess.php`, `CodexAppServerClient.php`: procesidentiteit, interrupt, deadlines en cleanup; Claude gebruikt ook PID-gebaseerd stoppen | Procesgroep/kindprocessen opruimen voor beide adapters; concrete Python-uitwerking bewijzen, geen kale PID-kill kopiëren |
| Streaming | `CodexAppServerEvents.php`: thread/turn-binding, delta's en terminale status; `ClaudeCliProvider::parseLines()`: session-ID en resultaat | Normaliseer naar AIMM-events; één PostgreSQL-eventopslag en SSE-cursor, geen NDJSON-bestand plus DB-fallback |
| Dialoog | `docs/techdoc/codex-choice-buttons.md` en providerinstructies: vraag in eindantwoord, gebruikerskeuze start volgende beurt | Hetzelfde eenvoudige beurtmodel voor beide providers; geen Claude AskUserQuestion-hook met relay/poll-wachtlus |
| Applicatietools | `ClaudeCliProvider::buildRunPrompt()`, `AiRunnerNoteToolService.php`: actuele toolinstructies per beurt, servercontrole op run en bevoegdheden | Ververs toolcontracten bij resume, oude toolbevoegdheden vervallen; implementeer alleen benodigde publieke AIMM-operaties |

### Bewuste vereenvoudigingen en correcties

- Eén workerroute met aanvankelijk één AI-opdracht tegelijk. PromptManagers
  quick-runners, worker-affinity, rolconfiguratie-overlays en modelrouter zijn niet nodig.
- De onderzochte Compose-file mount credentials en workspaces, maar toont geen
  persistent volume voor de volledige `.codex`-/`.claude`-sessiehomes. De entrypoint
  koppelt credentialbestanden; dat bewijst geen behoud van sessies na containervervanging.
  AIMM maakt sessieopslag expliciet persistent en verifieert echte hervatting na recreatie.
- Neem geen `danger-full-access`-default, brede project-/SSH-mounts of overerving
  van de volledige workeromgeving over. Applicatietools controleren bevoegdheden
  server-side; alleen een instructie aan het model is geen beveiligingsgrens.
- PromptManagers note-tool gebruikt een commandwrapper; MCP is dus geen voorwaarde
  voor applicatietools. Neem het smalle toolcontract over, geen PHP-wrapper of
  generieke toolserver vooraf. Een transport krijgt pas code bij de eerste echte tool.
- `RunAiJob::buildRetryPromptWithContext()` reconstrueert bij sommige fouten eerdere
  beurten. AIMM houdt de gekozen expliciete foutmelding en handmatige nieuwe sessie.
  Geen automatische modelwissel bij capaciteitsproblemen of retries met gewiste events.
- De abonnementsmeter in `CodexSubscriptionUsage` gebruikt een apart App Server-proces.
  De eigen techdoc noemt accountgelijkheid met uitvoerende workers nog onbewezen.
  Geen quotumdashboard of aparte uitleesroute in de eerste oplevering; rapporteer
  login-/limietfouten van de daadwerkelijk uitvoerende CLI.

De eerdere Responses-API-keuze is vervallen. CLI-uitvoering, abonnementslogin,
eventverwerking, annuleren, sandboxing en sessieherstel moeten in AIMM nog worden
geïmplementeerd en gericht bewezen. PromptManager-broncode of aanwezige tests
gelden niet als AIMM-uitvoeringsbewijs.

Officiële CLI-naslag, gecontroleerd op 30 oktober 2026; verifieer opnieuw bij versiepinning:

- [Codex: niet-interactieve uitvoering en resume](https://learn.chatgpt.com/docs/non-interactive-mode)
- [Codex: abonnementslogin en credentialopslag](https://learn.chatgpt.com/docs/auth)
- [Claude Code: programmatische CLI-uitvoering](https://code.claude.com/docs/en/headless)
- [Claude Code: abonnementslogin en authenticatievoorrang](https://code.claude.com/docs/en/authentication)
- [SSE en Last-Event-ID](https://html.spec.whatwg.org/multipage/server-sent-events.html)
- [PostgreSQL locking en SKIP LOCKED](https://www.postgresql.org/docs/current/sql-select.html)
