# AIMM — Plan van aanpak

**Datum:** 30 oktober 2026  
**Versie:** 1.4  
**Status:** Vastgelegde fasering; uitvoering en acceptatie nog te realiseren.

## 1. Doel en gebruik

Bouw AIMM in zes bruikbare opleveringen: van zelfstandig Docker-fundament naar
een aandelendossier met controleerbare analyses, gegevensaanvoer, AI en herbeoordeling.
Iedere fase heeft een zichtbaar resultaat en toetsbare acceptatiecriteria.

Dit document beheert de **fasevolgorde en faseacceptatie**. Het
[MVP](aimm_mvp.md) beheert de productscope en financiële methode; het
[implementatieplan](aimm_implementation_plan.md) beheert de technische inrichting
en gedetailleerde fundamentcontroles. De [techstack](aimm_techstack.md),
[codestandaard](../.claude/rules/coding-standards.md) en het
[chatontwerp](aimm_chat_architecture.md) blijven leidend binnen hun onderwerp.
Wijzig eisen bij hun eigenaar; dit plan introduceert geen tweede financieel contract.

De [todo-lijst](aimm_todo.md) is de enige afvinkbare voortgangslijst. De fasebeschrijvingen
hieronder zijn geen claim dat iets is gebouwd. Nieuwe hoofdkeuzes worden besproken;
binnen de overeengekomen scope werkt de uitvoerder zelfstandig.

## 2. Werkwijze en verificatie door een LLM

PromptManager ondersteunt bouwen en onderhouden. AIMM draait zelfstandig.
Projecttools en applicatiecode draaien in containers. Een LLM draait in de
PromptManager-runner zelf de snelle controles en, via de rootless agent-Engine, ook
Docker-builds, containerstarts en de zwaardere controles; het beoordeelt de vastgelegde
uitvoer. Erwin richt die Engine eenmalig in op de host. Ontbrekende toegang wordt niet
omzeild.

Per fase:

1. Lees de fase, de relevante bronhoofdstukken en de betrokken code. Bepaal welke
   bestaande controles bruikbaar blijven en welke nieuwe controles nodig zijn.
2. Implementeer de kleinste volledige gebruiksketen. Voeg infrastructuur pas toe
   wanneer deze fase die nodig heeft; maak geen lege toekomstige modules.
3. Voer de acceptatiedoorloop uit met expliciete testinvoer en verwachte uitkomsten.
   Combineer controles; geen aparte suite of rapportage per criterium.
4. Leg bewijs vast in één compact implementatieverslag met een sectie per fase.
   Werk de taakstatus bij in de todo-lijst en verwijs naar dat bewijs.

### Bewijs en beoordelingsregel

Een LLM kan het verslag aan de hand van onderstaande structuur beoordelen of de
gedocumenteerde controles opnieuw laten uitvoeren. Er is geen tweede model of
automatische beoordelingsdienst verplicht.

| Vastleggen | Vereiste inhoud |
|---|---|
| Getoetste versie | Commit plus relevante lokale wijzigingen, of inhoudshashes als een commit ontbreekt; gebruikte container-/toolversies |
| Context | Fase en criterium-ID, geïsoleerde omgeving, fixture of bron-/datasetrevisie |
| Uitvoering | Exact commando of reproduceerbare browserstappen, uitvoerder, tijdstip en exitstatus waar van toepassing |
| Verwacht en waargenomen | Concrete waarden, statuscodes, identifiers of toestand vóór en na; geen uitsluitend subjectief oordeel |
| Bewijs | Relevante logs, testresultaten, API-antwoorden, runreferenties en waar nuttig screenshot; geen geheimen |
| Conclusie | Per criterium: **voldaan**, **niet voldaan** of **niet geverifieerd**, met reden |

Een fase is **gereed** als alle verplichte criteria aantoonbaar zijn voldaan.
Een ontbrekende uitvoering blijft **niet geverifieerd**, ook wanneer de code aannemelijk
correct lijkt. Een `exit 0`, screenshot of uitspraak van een agent bewijst alleen
wat daarmee daadwerkelijk is gecontroleerd. Code en tests zonder uitvoering zijn
geen runtimebewijs. Bewijs van Erwin is bruikbaar wanneer dezelfde versie, context
en uitkomsten zijn vastgelegd. Ontbrekend of verouderd bewijs vraagt alleen een
gerichte aanvullende controle, geen volledige herhaling zonder reden.

Financiële verwachte uitkomsten worden onafhankelijk van de te testen functie
vastgesteld. Voor echte LLM-uitvoer toetsen we contextgebruik, toolresultaten en
sessiegedrag, niet identieke bewoordingen. Een testprovider bewijst de eigen
uitvoeringslogica; hij bewijst geen werkende abonnementslogin.

## 3. Faseoverzicht

| Fase | Bruikbare oplevering | Voorwaarde |
|---|---|---|
| 1. Fundament | Fictief aandeel bekijken en wijzigen in een zelfstandige Docker-stack | Vastgelegde technische keuzes |
| 2. Aandelendossier en eerste data-import | Echte aandelen, lokale bedrijfsdata van de leverancier, notities, documenten en zoeken | Fase 1 geaccepteerd |
| 3. Financiële analyse | Reproduceerbare berekening met gecontroleerde invoer | Fase 2; actueel financieel contract vastgelegd vóór financiële code |
| 4. Efficiënte actualisatie | De bestaande import gericht uitbreiden en actualiseren | Fase 3 specificeert aanvullende databehoeften |
| 5. AI-dialogen en opdrachten | Codex en daarna Claude gebruiken dossier en analysetools | Fase 4; CLI-proef vóór volledige AI-integratie |
| 6. Beslissingsondersteuning | Scenario's, dashboards, analysevergelijking en evaluatie | Fase 5 en opgeslagen bron-/analyseversies |

De volgorde is het uitgangspunt. Alleen noodzakelijke technische voorbereiding
mag eerder plaatsvinden; een afhankelijkheid wordt niet stilzwijgend als gereed
beschouwd. Productiedeployment en automatisch containerbeheer vanuit PromptManager
zijn geen voorwaarde voor deze fasen.

## 4. Fase 1 — Werkend fundament

**Doel:** aantonen dat AIMM zelfstandig kan worden gebouwd en gebruikt, en dat
de coding-agents hun eigen wijzigingen kunnen controleren.

**Scope:** in twee delen. 1a: repository, agentleesroute, container-tooling,
Compose, PostgreSQL, Alembic en een read-only pagina. 1b: single-user toegang,
hernoemen, gegenereerde API-typen, één browsersmoketest en lichte CI. De functionele
doorsnede is het [eerste gebruikscontract](aimm_implementation_plan.md#eerste-gebruikscontract).
Geen back-up, HTTPS-ingang, financiële berekening, worker of AI-integratie;
back-up en herstel volgen vóór de eerste echte import in fase 2.

| ID | Verificatie | Verwachte uitkomst |
|---|---|---|
| F1.1 | Bouw en start vanuit een schone instantie volgens de README, zonder toegang tot PromptManager | Images bouwen; migratie en healthchecks slagen; AIMM gebruikt uitsluitend eigen configuratie en opslag |
| F1.2 | Ontgrendel, lees en hernoem het fictieve aandeel; probeer ongeldige toegang en een ongeldige naam | Geldige wijziging zichtbaar en opgeslagen; ongeldige toegang levert geen gegevens; ongeldige naam wijzigt niets |
| F1.3 | Lees onafhankelijk opnieuw, seed opnieuw en vervang containers | Hetzelfde effect-ID en de gewijzigde naam blijven behouden; geen dubbele seedrecords |
| F1.4 | Laat Claude en Codex in de PromptManager-runner de snelle controles draaien, ook na een bewust ingevoerde verboden import en typefout | Beide agents volgen dezelfde leesroute en commando's; de controles falen op de fouten en slagen na herstel |
| F1.5 | Voer de fundamentcontroles uit hoofdstuk 9 van het implementatieplan uit, zoveel mogelijk in dezelfde doorloop | Controles en lichte CI slagen; agentleesroute, grenzen en zelfstandige bediening zijn geverifieerd |

**Bewijs:** één compacte doorloop met build-/migratielogs, API- of browserresultaten,
agentcontroles en CI-run. De concrete technische criteria blijven in het
implementatieplan; bovenstaande rijen groeperen die zonder ze te vervangen.

## 5. Fase 2 — Aandelendossier en eerste data-import

**Doel:** per echt aandeel een blijvend dossier opbouwen, inclusief lokaal opgeslagen
bedrijfsdata voor analyses zonder afhankelijkheid van leveranciersbeschikbaarheid.

**Scope:** echte effecten invoeren/selecteren, rijke Tiptap-notities, documenten
toevoegen en terugvinden. Evidence beheert brongegevens. Richt vóór de eerste echte
import de databaseback-up in volgens het [back-upbeleid](aimm_techstack.md#back-up--vastgesteld).
Bouw ook de eerste leveranciersadapter (EODHD) binnen Evidence:
expliciete import van de benodigde bedrijfsidentiteit en financiële historie naar
lokale opslag volgens het [MVP-contract](aimm_mvp.md#lokale-bedrijfsdata-als-analysebron)
en de [opslaguitwerking](aimm_techstack.md#leveranciersimport-en-lokale-opslag).
De canonical-validatie levert tevens de minimale gegevenslijst voor Ahold en de
volledigheidscontrole. Voeg beperkte handmatige aanvullingen/correcties en extractie
van teksthoudende PDF's en aangeleverde tekst toe volgens het MVP. Geen stilzwijgende
overschrijving van leveranciersgegevens.
Begin met één begrensde import, zonder planningsplatform. Een worker volgt zodra
looptijd of gebruik een achtergrondtaak nodig maakt; dit hoeft niet op fase 4 te wachten.
Geen generieke document-AI, OCR-pijplijn of automatische analyse.

| ID | Verificatie | Verwachte uitkomst |
|---|---|---|
| F2.1 | Maak twee verschillende echte aandelen aan en voeg per aandeel een notitie en document toe | Stabiele, verschillende identiteiten; ieder dossier toont uitsluitend de juiste koppelingen |
| F2.2 | Sla een Tiptap-document met opmaak en ondersteunde verwijzing op, heropen en wijzig het | Inhoud en ondersteunde structuur blijven behouden volgens het editorcontract; revisies/verwijzingen blijven consistent |
| F2.3 | Zoek een unieke testterm, wijzig die term en herbouw de zoekrepresentatie | De juiste notitie wordt gevonden; verwijderde tekst verdwijnt uit actuele zoekresultaten; herbouw levert dezelfde actuele treffers |
| F2.4 | Vraag een ontbrekend document en een referentie buiten de toegestane opslag op | Verklaarbare fout; geen willekeurige bestanden of gegevens uit een ander dossier teruggegeven |
| F2.5 | Maak een databaseback-up automatisch en via het beheermenu, herstel er een via het menu in een wegwerpinstantie en controleer rotatie en bestemming | Gegevens na herstel gelijk aan de gekozen back-up; vooraf is een back-up van de huidige stand gemaakt; na elke back-up maximaal 30 eigen bestanden, de oudste eerst weg en andere bestanden onaangeroerd; alleen main schrijft naar zijn back-upmap (`AIMM_BACKUP_DIR`) |
| F2.6 | Importeer een kleine vaste leveranciersfixture en een beperkte echte levering; blokkeer daarna leverancierstoegang en lees de dataset opnieuw, ook na herstel | Ruwe payload, genormaliseerde feiten en herkomst zijn lokaal aanwezig en consistent; leesacties veroorzaken nul leveranciersrequests; echte import toont werkende aansluiting |
| F2.7 | Vergelijk de minimale gegevenslijst met een volledig en een bewust onvolledig Ahold-testsnapshot | Verplichte velden, perioden en eenheden zijn expliciet; de volledigheidscontrole vindt de vooraf aangebrachte lacune en toont conflicten zonder nulwaarden te verzinnen |
| F2.8 | Extraheer een tekst-PDF en aangeleverde tekst, zoek een bekende passage en probeer een scan zonder tekst | De tekst is terug te vinden onder de juiste bronrevisie en fysieke PDF-pagina of passage-ID; niet-leesbare inhoud krijgt geen successtatus |
| F2.9 | Voeg een ontbrekend gegeven toe en corrigeer een leverancierswaarde; kies de correctie, importeer opnieuw en probeer ongeldige invoer | Leverancierswaarde blijft behouden; nieuwe selectie heeft eigen snapshot; herimport overschrijft de handmatige keuze niet; ongeldige invoer wordt geweigerd |

**Bewijs:** kleine vaste dossierfixture met bekende tekstpassages, zoektreffers,
documenthashes, aanvulling/correctie en één herstelcontrole. De leveranciersaansluiting toont
bronpayloads, bekende genormaliseerde waarden en requesttellingen. Zonder echte
leverancierstoegang blijft het live deel van F2.6 niet geverifieerd. Een fixture
bewijst geen werkende koppeling. Bronextractie gebruikt ten minste een tekst-PDF,
aangeleverde tekst en een bestand zonder bruikbare tekst.

## 6. Fase 3 — Eerste financiële analyse

**Doel:** één aandeel met gecontroleerde invoer reproduceerbaar doorrekenen zonder LLM.

**Scope:** vóór financiële implementatie de dan actuele `$aandeel`-methode controleren
en het oudere MVP-contract harmoniseren. Leg de bronversie en het zelfstandige
AIMM-rekencontract vast. Bouw de benodigde Analytics-functies, invoervalidatie,
scenario-invoer en opslag van bron-, invoer- en resultaatversies. Ahold is het
eerste praktijkdossier; kleine fictieve gevallen leveren exact controleerbare uitkomsten.
Een eenvoudige resultaatweergave volstaat; uitgebreide dashboards volgen later.

Werk de kleine methodeset en inhoudelijke validatie uit volgens
[kennisborging](aimm_kennisborging.md). Deze beoordeling betreft financiële
juistheid; de overige fasecontroles blijven door een LLM op bewijs verifieerbaar.

| ID | Verificatie | Verwachte uitkomst |
|---|---|---|
| F3.1 | Vergelijk de vastgelegde methode en acceptatiegevallen met de gecontroleerde actuele skillbron en vakbronnen; controleer de inhoudelijke beoordeling van methodeset en Ahold-dossier volgens kennisborging | Geen gebruik van vervallen regels; definities, aannames, toepassingsgrenzen en toleranties zijn expliciet; beoordeling en afhandeling van materiële bevindingen zijn vastgelegd, ontbrekende beoordeling blijft niet geverifieerd |
| F3.2 | Bereken kleine gevallen met onafhankelijk vastgestelde uitkomsten, waaronder een relevante financiële grenssituatie | Uitkomsten en aansluitingen voldoen aan het geharmoniseerde contract binnen de vooraf gekozen tolerantie |
| F3.3 | Herhaal een opgeslagen run en wijzig daarna één aanname in een nieuwe variant | Gelijke invoer/rekenversie geeft gelijke uitkomst; oorspronkelijke run blijft onveranderd; de variant heeft herleidbare gewijzigde invoer |
| F3.4 | Voer het gecontroleerde Ahold-dossier door de volledige keten; lever ook onvolledige of tegenstrijdige invoer aan | Geldige run is herleidbaar tot bronrevisies; ontbrekende gegevens worden zichtbaar gemaakt en nooit stilzwijgend nul of een koopadvies |
| F3.5 | Blokkeer leverancierstoegang en voer meerdere analyses en scenario's op dezelfde opgeslagen dataset uit; probeer ook ontbrekende en verouderde invoer | Berekeningen blijven werken met dezelfde bronrevisies en nul leveranciersaanroepen; ontbrekende data leidt niet tot een verborgen download; ouderdom/peildatum is zichtbaar |
| F3.6 | Bevestig de gegevenslijst tegen de geharmoniseerde methode en bereken dezelfde case vóór en na een handmatige correctie | Nieuwe analyse gebruikt aantoonbaar de geselecteerde waarneming; oude analyse en bronselectie blijven ongewijzigd; een ontbrekend vereist gegeven blokkeert alleen de afhankelijke berekening |

**Bewijs:** versie van het methodecontract, invoerfixtures, onafhankelijke rekenreferenties,
verwachte waarden/toleranties en opgeslagen runresultaten. De LLM beoordeelt de
aansluitingen en herkomst; een plausibel klinkend beleggingsadvies is geen rekenbewijs.

## 7. Fase 4 — Efficiënte actualisatie en uitbreiding

**Doel:** dossiers gecontroleerd actualiseren zonder eerdere bron- of analyseversies te verliezen.

**Scope:** de bestaande EODHD-import uitbreiden met benodigde datasets en efficiënte
herhaalbare actualisatie. Voeg de PostgreSQL-worker toe bij de eerste werkelijke
achtergrondtaak, voor zover nog niet aanwezig. Begin met door de gebruiker gestarte actualisatie; planningen alleen bij een concrete behoefte.
Maak geen algemeen ETL-platform of meerdere leveranciersadapters vooraf.

| ID | Verificatie | Verwachte uitkomst |
|---|---|---|
| F4.1 | Normaliseer een vaste leveranciersfixture met bekende perioden, eenheden en valuta | Gegevens vullen het contract uit fase 3 correct; bron en beschikbaarheidsmoment zijn vastgelegd |
| F4.2 | Importeer dezelfde levering tweemaal en daarna een gewijzigde levering | Geen dubbele feiten bij herhaling; nieuwe revisie bij wijziging; bestaande analyses behouden hun oorspronkelijke bronversie |
| F4.3 | Onderbreek een import en simuleer een leverancierfout of limiet | Geen half-gepubliceerde dataset; zichtbare taakstatus; herstel veroorzaakt geen dubbele vastlegging |
| F4.4 | Actualiseer een beperkte echte dataset en analyseer daarna met geblokkeerde leverancierstoegang | Gerichte actualisatie slaagt; geselecteerde waarden sluiten aan op de bewaarde bronrespons; analyse gebruikt uitsluitend de opgeslagen revisie |
| F4.5 | Herhaal een laadopdracht binnen de ingestelde actualiteitsregel; forceer daarna actualisatie en lever een correctie van een oudere periode aan | Herhaling doet nul onnodige requests; expliciete refresh doet alleen de benodigde requests; correctie wordt een nieuwe revisie en wijzigt geen historische analyse |
| F4.6 | Actualiseer een bron waarvoor een handmatige correctie is geselecteerd en lever afwijkende nieuwe leveranciersdata aan | Correctie en oude bron blijven bestaan; conflict is zichtbaar; een andere selectie vraagt een nieuw snapshot en wijzigt geen eerdere analyse |

**Bewijs:** vaste fixtures voor normale controles, import-/jobreferenties en één
gerichte live controle. Voeg requesttellingen en gekozen actualiteitsregels toe.
Geen account of toegang betekent dat F4.4 niet geverifieerd
is; fixtures alleen bewijzen geen werkende externe koppeling. Geheimen blijven buiten logs.

## 8. Fase 5 — AI-dialogen en headless opdrachten

**Doel:** met het dossier analyseren en doorvragen via CLI-abonnementen, met blijvende sessies.

**Scope:** eerst de CLI-proef, daarna de minimale uitvoering uit het chatontwerp.
Codex komt eerst; Claude volgt als afzonderlijk controleerbare stap binnen deze fase.
Chat en headless opdrachten gebruiken dezelfde interne AIMM-uitvoering en bestaande
lees-/rekentools. Voeg passagegebonden brongebruik en expliciet kwalitatief onderzoek
toe volgens het MVP en chatontwerp. Gericht webonderzoek alleen bij aantoonbare
CLI-ondersteuning; aangeleverde bronnen blijven de basisroute. Geen directe model-API,
automatisch providerwisselen, crawler of eigen agentframework.

| ID | Verificatie | Verwachte uitkomst |
|---|---|---|
| F5.1 | Voer de CLI-proef uit vóór de volledige integratie, per aangesloten provider | Abonnementslogin, twee beurten, hervatting na containervervanging, annulering en beperkte rechten zijn aangetoond |
| F5.2 | Voer een dialoog met tegenvraag en vervolgantwoord; herlaad de browser en hervat | Sessiebinding en relevante context blijven correct; reconnect veroorzaakt geen extra modelaanroep of dubbele antwoorddelen |
| F5.3 | Laat chat en een headless opdracht dezelfde dossier-/rekentool gebruiken | Beide volgen hetzelfde uitvoeringscontract; toolresultaat verwijst naar de juiste lokale bron/run en veroorzaakt nul leveranciersrequests; headless maakt geen kunstmatig gesprek |
| F5.4 | Controleer dubbele starts, workeruitval, annulering, ontbrekende sessie en login-/quotumfouten | De bedoelde statussen uit het chatontwerp; geen dubbele effecten of API-fallback; een oude worker kan niet alsnog publiceren |
| F5.5 | Voer de overige chatacceptatie uit; neem de sessieopslag op in de back-up en herstel een back-up | Beide providers voldoen aan hun contract; gesprekken en benodigde sessies blijven na herstel hervatbaar; AIMM heeft geen PromptManager-toegang nodig |
| F5.6 | Beantwoord een vraag uit een geselecteerde PDF-passage en aangeleverde tekst; controleer ook een foutieve bronreferentie en een kwalitatieve conclusie met relevant tegenbewijs volgens kennisborging | Onderbouwing komt overeen met de passage; citaat opent de juiste revisie/pagina; onbekende verwijzing wordt niet als geverifieerd getoond; feiten, aannames, gevolgtrekkingen en onzekerheden zijn onderscheiden en relevant tegenbewijs is verwerkt |
| F5.7 | Onderzoek een recente ontwikkeling via geselecteerde bronnen; controleer de CLI-capaciteit en voer gericht webonderzoek uit als die ondersteund is | Gebruikte passages, herkomst en tijden zijn lokaal vastgelegd; bij webondersteuning bewijst een echte beperkte run dit; anders is de actie niet beschikbaar en slaagt de aangeleverde-bronnenroute zonder claim van live onderzoek |

**Bewijs:** echte beperkte abonnementsruns voor de providerintegratie en een testprovider
voor deterministische fout-/herstelcontroles. Leg geredigeerde sessie-/runreferenties,
CLI-versies, events en toolresultaten vast. Voor F5.6 wordt ook de inhoudelijke relatie tussen claim en passage beoordeeld;
alleen een geldige bron-ID volstaat niet. Bij F5.7 is een gecontroleerde ontbrekende
CLI-capaciteit met werkende bronaanlevering een geldige beperkte uitvoering; een
niet-onderzochte capaciteit blijft niet geverifieerd. Een werkende Codex-stap mag als deelresultaat
worden opgeleverd; fase 5 is pas geheel gereed als ook de afgesproken Claude-stap is geverifieerd.

## 9. Fase 6 — Beslissingsondersteuning en leren

**Doel:** kwaliteit en prijs beoordelen met scenario's, eerdere analyses vergelijken
en beleggingsverwachtingen toetsen aan latere informatie.

**Scope:** interactieve scenario's en dashboards boven op dezelfde rekenkern;
de analyseworkflows en profielen uit het geharmoniseerde MVP, rapportage en export,
gebruikersbeslissingen, revisievergelijking en forecastevaluatie. Gebruik Ahold en
Micron om verschillende bedrijfspatronen te toetsen; breid alleen uit bij een
aangetoonde beperking. Geen portefeuille-/brokerplatform of orderuitvoering.

| ID | Verificatie | Verwachte uitkomst |
|---|---|---|
| F6.1 | Wijzig een scenario en vergelijk dashboard, detailweergave en export | Alle tonen dezelfde run en definities; alleen de bedoelde invoer verandert; oorspronkelijke analyses blijven behouden |
| F6.2 | Leg een AI-aanbeveling en een afwijkende eigen beslissing vast; vergelijk twee analyserevisies | Aanbeveling en beslissing zijn afzonderlijk herkenbaar; gewijzigde feiten, aannames en gevolgen zijn terug te volgen |
| F6.3 | Koppel een eerdere forecast aan een latere waarneming uit een vaste testset; leg een onderbouwde verklaring of onbekende oorzaak vast volgens kennisborging | Afwijking wordt correct getoond; aannames, bronproblemen, methodebeperkingen en rekenfouten worden waar onderbouwbaar onderscheiden; geen actuele kennis wordt als oorspronkelijke aanname opgeslagen |
| F6.4 | Doorloop de geharmoniseerde MVP-criteria met Ahold, Micron en gerichte fictieve gevallen | Relevante profiel-/rekencontroles slagen; verschillen in bedrijfstype vereisen geen tweede rekenengine; ongedekte beperkingen blijven zichtbaar |
| F6.5 | Herstel een back-up (database, en bronbestanden en sessies voor zover AIMM die dan opslaat) en heropen dossiers, analyses, besluiten en gesprekken | Relaties en versies blijven intact; dashboards en exports gebruiken dezelfde herstelde resultaten |

**Bewijs:** kleine vaste vergelijkingsset met verwachte verschillen, runreferenties,
exports en herstelresultaten. Wacht niet op toekomstige beursjaren: een expliciet
historische of fictieve tijdreeks verifieert de evaluatiefunctie. Zij bewijst geen
toekomstig beleggingsrendement of voorspellend vermogen van het model.

## 10. Opleveren en verdergaan

Een faseafsluiting vermeldt het bruikbare resultaat, de beoordeling per criterium,
resterende beperkingen en de volgende afhankelijke stap. De beoordelaar gebruikt
het bewijs uit de getoetste versie; hij verklaart geen fase gereed op basis van alleen
deze specificatie. Hergebruik passend bewijs bij vervolgfasen en herhaal alleen wat
door wijzigingen onzeker is geworden.

Productiedeployment en het nice-to-have-containerbeheer vanuit PromptManager blijven
afzonderlijke trajecten. Deze fasering geeft geen opdracht om ze alvast te bouwen.
