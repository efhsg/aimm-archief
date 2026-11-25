# AIMM — Plan van aanpak

**Datum:** 22 november 2026  
**Versie:** 1.5  
**Status:** Uitgevoerd; fase 1–3 en 6 door Erwin geaccepteerd, fase 6 op 25 november 2026
([doorloop fase 6](evaluaties/fase-6-doorloop.md)). Fase 4 en 5 staan in [Na de MVP](aimm_na_mvp.md).

## 1. Doel en gebruik

Bouw het MVP in vier bruikbare opleveringen: fase 1–3 en fase 6, van zelfstandig
Docker-fundament naar een aandelendossier met controleerbare analyses, een beslissing en
herbeoordeling. Iedere fase heeft een zichtbaar resultaat en toetsbare acceptatiecriteria.
Fase 4 en 5 zijn op 22 november 2026 geparkeerd ([besluit](evaluaties/mvp-versnellen.md),
[Na de MVP](aimm_na_mvp.md)); hun nummers blijven, zodat verwijzingen kloppen.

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
| 4. Efficiënte actualisatie | Geparkeerd na de MVP | — |
| 5. AI-dialogen en opdrachten | Geparkeerd na de MVP | — |
| 6. Beslissen en herbeoordelen | Analysescherm, beslissing vastleggen en herbeoordelen | Fase 3 en opgeslagen bron-/analyseversies |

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
| F2.5 | Maak een databaseback-up automatisch en via het beheermenu, herstel er een via het menu in een wegwerpinstantie en controleer rotatie en bestemming | Gegevens na herstel gelijk aan de gekozen back-up, met een back-up van de stand vooraf. Rotatie en bestemming volgen [Techstack → Back-up](aimm_techstack.md#back-up--vastgesteld). |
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

## 7. Fase 4 — geparkeerd

Efficiënte actualisatie en uitbreiding staat met F4.1–F4.6 in
[Na de MVP](aimm_na_mvp.md#fase-4-uit-het-plan-van-aanpak).

## 8. Fase 5 — geparkeerd

AI-dialogen en headless opdrachten staan met F5.1–F5.7 in
[Na de MVP](aimm_na_mvp.md#fase-5-uit-het-plan-van-aanpak).

## 9. Fase 6 — Beslissen en herbeoordelen

**Doel:** de centrale vraag voor één aandeel in de app beantwoorden: een analyse en haar
varianten bekijken, een beslissing vastleggen en later herbeoordelen.

**Scope:** een analysescherm dat runs en varianten van de bestaande rekenkern toont en
vergelijkt; een beslissing met reden gekoppeld aan een run; een herbeoordeling als nieuwe run
naast de oude. Gebruik Ahold en kleine fictieve gevallen. Dashboard, export, forecastevaluatie
(F6.3) en Micron staan in [Na de MVP](aimm_na_mvp.md#uit-fase-6-van-het-plan-van-aanpak).
Geen portefeuille-/brokerplatform of orderuitvoering.

| ID | Verificatie | Verwachte uitkomst |
|---|---|---|
| F6.1 | Maak een variant met één gewijzigde aanname en vergelijk scherm en CLI | Beide tonen dezelfde run en definities; alleen de bedoelde invoer verandert; oorspronkelijke analyses blijven behouden |
| F6.2 | Leg een aanbeveling en een afwijkende eigen beslissing vast; herbeoordeel met een nieuwe run en vergelijk de twee | Aanbeveling en beslissing zijn afzonderlijk herkenbaar; gewijzigde feiten, aannames en gevolgen zijn terug te volgen |
| F6.4 | Doorloop de MVP-criteria met Ahold en gerichte fictieve gevallen | Relevante rekencontroles slagen; ongedekte beperkingen, waaronder de menselijke beoordeling van F3.1, blijven zichtbaar |
| F6.5 | Herstel een back-up van de database en heropen dossiers, analyses en besluiten | Relaties en versies blijven intact; het scherm toont dezelfde herstelde resultaten |

**Bewijs:** runreferenties, een vergelijking van scherm en CLI, en het herstelresultaat.

## 10. Opleveren en verdergaan

Een faseafsluiting vermeldt het bruikbare resultaat, de beoordeling per criterium,
resterende beperkingen en de volgende afhankelijke stap. De beoordelaar gebruikt
het bewijs uit de getoetste versie; hij verklaart geen fase gereed op basis van alleen
deze specificatie. Hergebruik passend bewijs bij vervolgfasen en herhaal alleen wat
door wijzigingen onzeker is geworden.

Productiedeployment en het nice-to-have-containerbeheer vanuit PromptManager blijven
afzonderlijke trajecten. Deze fasering geeft geen opdracht om ze alvast te bouwen.
