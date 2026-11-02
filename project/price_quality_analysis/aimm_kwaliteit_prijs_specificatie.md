# AIMM — Specificatie kwaliteits- en prijsanalyse

Nov 2, 2026 · @Erwin

## Doel en uitgangspunten

AIMM levert per aandeel drie gescheiden oordelen: **kwaliteit**, **prijs** en de **persoonlijke beslissing**. Elke aanname die een oordeel draagt, verwijst naar gecontroleerde feiten en een economische verklaring.

De inhoud volgt het herontwerp *Herontwerp aandeel voor kwaliteit, prijs en economische onderbouwing*. Deze specificatie legt vast hoe AIMM dat afdwingt: diensten, objecten, statussen, lussen en de proef. Tabelschema's en schermen vallen erbuiten.

Uitgangspunten:

- KISS en YAGNI. Eén gebruiker, lokaal.
- Diensten zijn **modules binnen één app**, met eigen tabellen. Er is geen netwerk tussen diensten.
- Regisseur en rekenkern zijn **code**. Een LLM werkt alleen binnen een dienst.
- Een ingevuld veld bewijst geen onderbouwing. Status **gedragen** zet nooit de schrijver zelf: voor feiten doet code dat, los van de LLM-extractie; voor de opdracht Erwin; voor de rest de tegenlezing.
- Erwin is het laatste redmiddel: alleen wat de lus niet oplost, komt bij hem.

## Ontwerpeisen uit de skill

De skill faalde op economische onderbouwing, niet op rekenwerk. Elke faaloorzaak die Codex noemde, krijgt hier een eis die AIMM in structuur afdwingt in plaats van in een instructie.

| Faaloorzaak in de skill | Eis in AIMM |
| --- | --- |
| Bij elke fout een strengere regel | Bevoegdheden liggen vast in data: een dienst schrijft alleen eigen objecten |
| Gecontroleerd dat een aanname was vastgelegd, niet waarop ze rustte | Status gedragen alleen via mechanische controle (feiten), tegenlezing of Erwin |
| Betrouwbare bron aangenomen als toepasselijk | Een feit heeft definitie, periode en reikwijdte; aansluiting is expliciet |
| Economische waarde gebruikt als verkoopprijs | Waarde, verkoopprijs en koopgrens zijn aparte grootheden met elk een eigen grondslag |
| Beleggersvragen ondergeschikt aan het model | Verklaring komt vóór aannames; de modelkeuze is zelf een aanname |
| Inspanning volgde complexiteit | De regisseur pakt eerst wat de beslissing draagt |
| Starre stopregel | Ontbrekende invoer wordt een verzoek; pas daarna een lacune |
| Bezwaar geregistreerd maar niet opgelost | Een bezwaar is een object met status en blokkeert afhankelijk werk |
| Tests bewezen uitvoering, niet economie | Een proefset met inhoudelijk verwacht gedrag meet voortgang |
| Te veel tegelijk veranderd | Eén wijziging per proefrun |
| Skill groeide door reparaties | Weinig objecten en statussen; nieuwe regel alleen na falen op de proefset |
| Te vroeg geslaagd verklaard | Geslaagd betekent: geslaagd op de proefset |

## Architectuur: regisseur en diensten

Een regisseur stuurt; zeven diensten doen het werk. Workflow (wie wanneer) en afhankelijkheid (wie mag wat lezen) zijn gescheiden.

&#91;embedded content: regisseur en zeven diensten · tegenlezing op vier momenten\]

De regisseur stuurt elke dienst. Alleen de mechanische controle (feiten) en de tegenlezing zetten status gedragen, en alleen gedragen invoer gaat naar de projectie; de uitkomsten en het oordeel keren terug voor tegenlezing.

| Dienst | Stap (herontwerp) | Leest | Schrijft | Uitvoerder |
| --- | --- | --- | --- | --- |
| Regisseur | 1, routering | statussen van alle objecten | opdracht, verzoeken | code |
| Feiten | 2 | bronnen (EODHD, documenten), verzoeken | feiten met aansluitingen | code, LLM voor extractie |
| Verklaring | 3 | gedragen feiten | verklaringen, kwaliteitsoordeel | LLM |
| Aannames | 4 | gedragen feiten en verklaringen, opdracht | aannames, scenario's, modelspecificatie | LLM |
| Tegenlezing | 5 | volledig dossier | bezwaren, status gedragen of geweigerd | andere modelfamilie dan de schrijver |
| Projectie | 6 | gedragen aannames, modelspecificatie, gedragen feiten zoals de koers, opdracht | uitkomsten | code |
| Oordeel | 7 | uitkomsten, verklaringen, opdracht, open bezwaren | prijsoordeel, beslissing | LLM |
| Rapport | 8 | gedragen objecten en lacunes | rapport | LLM binnen de vormtaal van de skill |

Regels:

- Een dienst schrijft alleen eigen objecten, plus verzoeken; de regisseur routeert die.
- Een dienst leest andere objecten alleen als vastgelegde versie, met verwijzing op ID en versie.
- De regisseur routeert en beslist niet over inhoud. Een economisch tekort gaat altijd naar de dienst die eigenaar is, of naar Erwin.

## Objecten en statussen

Een analyse is een dossier van onveranderlijke, geversioneerde objecten. Een wijziging maakt een nieuwe versie; alles wat ervan afhangt wordt **verouderd**.

| Object | Eigenaar | Kern |
| --- | --- | --- |
| Opdracht | Regisseur | onderneming, peildatum, horizon, normen, gebruikerskansen met hun betekenis, positie |
| Bron | Feiten | document of import, met type en peildatum |
| Feit | Feiten | waarde, definitie, periode, reikwijdte, bronpassage; aansluiting op andere feiten en verwachtingen van derden, of waarom die ontbreekt |
| Verklaring | Verklaring | zie het contract Verklaring → Aannames |
| Kwaliteitsoordeel | Verklaring | oordeel, dragende kwaliteiten, kwetsbaarheid, bewijssterkte, voorwaarden voor behoud |
| Aanname | Aannames | grondslag, soliditeit, keuze, voorkeur, beperking (herontwerp §5); geraakte grootheid; vlag *dragend*, die volgt uit het type |
| Scenario | Aannames | economische toestand, samenhangende aannames, kans met betekenis |
| Modelspecificatie | Aannames | rekenrelaties en welke aannames ze gebruiken; ook een aanname |
| Bezwaar | Tegenlezing | object, weigergrond, herstelroute, ernst (materieel of niet), status (open, hersteld of weerlegd), ronde |
| Uitkomst | Projectie | berekende waarden, impliciete grootheden zoals marktaandeel en multiple |
| Prijsoordeel, Beslissing | Oordeel | goedkoop/fair/duur of onzeker, met dragende reden en alternatief; actie en omvang |
| Verzoek | elke dienst | wat ontbreekt, voor welk object, aan wie |

Waarde, verwachte verkoopprijs en persoonlijke koopgrens zijn drie aparte grootheden: de waarde volgt uit kasstromen en een risicovergoeding, de verkoopprijs uit een waarderingsaanname, de koopgrens uit de rendementseis. De ene mag niet stilzwijgend als invoer voor de andere dienen.

| Status | Betekenis | Wie zet hem |
| --- | --- | --- |
| concept | in bewerking, of mechanisch geweigerd | eigenaar |
| ter toetsing | mechanisch compleet, wacht op tegenlezing | eigenaar, na mechanische controle |
| gedragen | mag als invoer dienen | opdracht: Erwin; bronnen en feiten: mechanische controle (code); overige objecten: tegenlezing; na escalatie: Erwin |
| geweigerd | open materieel bezwaar | tegenlezing |
| lacune | niet te onderbouwen: na de toetslus, of een verzoek dat geen bron oplevert; propageert naar afhankelijken | regisseur |
| verouderd | invoer is gewijzigd; opnieuw toetsen | regisseur, automatisch |

Een lacune is geen negatief oordeel over het aandeel. Ze beperkt alleen het oordeel dat ervan afhangt.

## Afhankelijkheden en overdrachtscontracten

Een afhankelijkheid is een leesrecht op **status**, niet op bestaan. De projectie leest alleen gedragen invoer.

Twee soorten weigering:

- **Mechanisch**, door code: verplicht veld leeg, verwijzing ongeldig of niet gedragen, eenheid of periode botst. Het object blijft dan concept.
- **Inhoudelijk**, door de tegenlezing: bewijs draagt deze toepassing niet, de vertaalslag overtuigt niet, de voorkeur is niet duidelijk.

De projectie bepaalt niet welke aannames nodig zijn. Ze voert de modelspecificatie uit en meldt alleen dat invoer ontbreekt of niet past.

| Grens | Gaat over | Ontvanger weigert als | Weigering gaat naar |
| --- | --- | --- | --- |
| Feiten → Verklaring | feiten, mechanisch gecontroleerd en gedragen | definitie, periode of reikwijdte onduidelijk | Feiten |
| Verklaring → Tegenlezing | verklaringen en kwaliteitsoordeel | weigergrond uit het toetsingskader | Verklaring |
| Verklaring → Aannames | gedragen verklaringen met ankers; kwaliteitsoordeel met voorwaarden | geen waarneembaar anker, of sterkste concurrerende verklaring niet onderzocht | Verklaring |
| Aannames → Tegenlezing | aannames met alle velden uit herontwerp §5 | mechanisch incompleet | Aannames |
| Tegenlezing → Projectie | gedragen aannames, modelspecificatie | invoer ontbreekt of botst | Regisseur, die Aannames aanstuurt |
| Projectie → Tegenlezing | uitkomsten en impliciete grootheden (lezing na de projectie) | gevolgen botsen met ankers | Feiten, Verklaring of Aannames; Projectie bij een uitvoeringsfout |
| Projectie → Oordeel | uitkomsten; bezwaren die hersteld, weerlegd of niet-materieel zijn | open materieel bezwaar | Regisseur |
| Oordeel → Tegenlezing | prijsoordeel en beslissing met dragende reden en alternatief (lezing na het oordeel) | het oordeel negeert een onderbouwd alternatief dat de actie verandert (W9) | Oordeel |
| Oordeel → Rapport | gedragen oordelen en de lacunes die ze beperken | niets; rapport voegt geen inhoud toe | — |

De grens **Verklaring → Aannames** is hieronder uitgewerkt. Daar faalde de skill.

## Contract Verklaring → Aannames

Een aanname mag een verklaring alleen gebruiken als die verklaring benoemt welke economische grootheid ze raakt en waarop dat rust. Een verhaal zonder grootheid of anker gaat niet over de grens.

**Een verklaring levert:**

| Veld | Inhoud |
| --- | --- |
| Onderwerp en reikwijdte | klant, toegevoegde waarde, concurrentievoordeel of financiële kwaliteit; voor welke activiteit |
| Mechanisme | één oorzaak-gevolgzin naar een grootheid: vraag, prijs, kosten, kapitaalbeslag of risico |
| Ankers | gedragen feiten, elk met rol: ondersteunt of spreekt tegen |
| Concurrerende verklaring | de sterkste alternatieve verklaring, het onderscheidende bewijs, of *onbeslist* |
| Voorwaarden voor behoud | toekomstige, waarneembare voorwaarden waaronder het mechanisme blijft werken |
| Bewijssterkte | sterk, redelijk of zwak, met één zin reden |

**Een aanname die erop rust, moet:**

1. verwijzen naar minstens één gedragen verklaring die dezelfde grootheid raakt, of naar een feit dat de waarde direct bepaalt, zoals een contract;
2. de vertaalslag tonen van richting naar omvang, duur en timing;
3. bij een *onbesliste* concurrerende verklaring laten zien hoe die doorwerkt: als scenario of als zichtbaar alternatief;
4. de voorwaarden voor behoud overnemen als herzieningsmoment.

**Mechanisch gecontroleerd (code):**

- verwijzingen bestaan en zijn gedragen;
- de grootheid van de aanname komt voor in het mechanisme van de verklaring;
- definitie, periode en reikwijdte van de aanname vallen binnen die van de ankers;
- elke voorwaarde voor behoud uit het kwaliteitsoordeel komt terug in minstens één aanname of scenario.

**Terugweg:** mist de aanname een anker voor de omvang die ze nodig heeft, dan stuurt de aannamedienst een ankerverzoek. De regisseur routeert dat naar Verklaring of Feiten. De aannamedienst vult het niet zelf in.

## Toetsingskader tegenlezing

De tegenlezer weigert alleen op een benoemde weigergrond en geeft een herstelroute. Een bezwaar zonder grond of route telt niet. Hetzelfde kader geldt voor Erwin bij een escalatie.

**Algemene weigergronden:**

| Code | Weigergrond |
| --- | --- |
| W1 | Het anker ondersteunt de richting, niet de gekozen omvang of duur |
| W2 | De bron is betrouwbaar, maar definitie, periode of reikwijdte sluit niet aan |
| W3 | Het sterkste alternatief ontbreekt of is een stroman |
| W4 | Tegenbewijs is genoemd maar niet gewogen |
| W5 | Een historische ratio is overgenomen zonder vertaalslag |
| W6 | Een concurrerende verklaring, zoals de cyclus, is niet onderscheiden en werkt niet door |
| W7 | Een risico of kostenpost telt dubbel |
| W8 | Een modelrelatie staat er als vanzelfsprekend, zonder grondslag |
| W9 | Het centrale oordeel negeert een onderbouwd alternatief dat de actie verandert |

**Per type aanname:**

| Type | Telt als anker | Telt niet als zelfstandig anker | Typische weigering |
| --- | --- | --- | --- |
| Uitgangsniveau | aangesloten recente perioden; benoemde eenmalige posten; contracten | één piekjaar; guidance zonder definitie-aansluiting | normalisatie zonder benoemde post |
| Groei | vraag per klantgroep; prijs × volume; orderboek; capaciteit | historische groei alleen; consensus | groei zonder bron van vraag of zonder bijbehorende investering |
| Marge en kosten | kostenstructuur; aangetoonde doorberekening; gerealiseerde besparingen | piekmarge; sectorgenoten in dezelfde cyclus | blijvende verbetering zonder concurrentieanalyse (W6) |
| Herinvestering | capex naar onderhoud en groei; werkkapitaalcyclus; historisch rendement op extra kapitaal | totale capex zonder splitsing, als die de keuze draagt | capexverschil als extra kasuitgave zonder aansluiting (W2) |
| Financiering | looptijden, rente, convenanten, uitkeringsbeleid | — | uitkering die financiering vraagt zonder dat te benoemen |
| Risicovergoeding | rente; risico van deze kasstromen; motivering van de premie | een standaardpercentage | premie voor risico dat al in de kasstromen zit (W7) |
| Verkoopprijs | huidige aangesloten multiple; historische bandbreedte met verklaring; vergelijkbare ondernemingen met vergelijkbare groei en rendement | economische waarde zonder motivering; niet-vergelijkbare sectorgenoten | herwaardering zonder aanleiding of zonder vergelijking met de huidige grondslag |
| Scenario en kans | beschreven toestand met samenhangende aannames; gebruikerskans met betekenis | een scenarionaam | kans gekoppeld aan een naam in plaats van een toestand |

**Voorbeeld (fictief): margeaanname, EBIT-marge van 4,0% naar 4,5% in drie jaar.**

- *Alleen plausibel*: "Management mikt op efficiëntie; sectorgenoten halen 4,5%." Geweigerd op W1 (richting, geen omvang), W6 (sectorgenoten in dezelfde cyclus) en W3 (geen alternatief). Herstelroute: ankers voor de omvang van de besparing en voor wat ervan naar klanten gaat.
- *Solide*: een kostenprogramma met benoemde besparing, waarvan een deel al zichtbaar is in de laatste twee aangesloten perioden. Bij eerdere programma's ging een vastgesteld deel naar lagere prijzen; die doorberekening is toegepast. Sterkste alternatief: de besparing wordt volledig weggeconcurreerd en de marge blijft 4,0%. Dat krijgt minder gewicht omdat het marktaandeel stabiel bleef bij eerdere programma's; het blijft zichtbaar als alternatief. Herzien bij marktaandeelverlies.

De tegenlezer stelt geen vervangende waarde voor. Hij weigert, motiveert en wijst de route; de eigenaar herstelt. Een eerder advies of gewenst rendement is geen beoordelingsanker.

## Lussen, toetsen en stopcriteria

De regisseur volgt geen vaste stappenvolgorde maar een doel: de drie oordelen waarvan alle invoer gedragen is, of als lacune benoemd.

1. Bepaal welke objecten het doel nodig heeft en hun status.
2. Kies het eerste object dat niet gedragen is, dragende objecten eerst.
3. Stuur het naar de eigenaar, of een verzoek naar de dienst die de ontbrekende invoer levert.
4. Herhaal tot alles gedragen, lacune of bij Erwin is.

Een lus is zo goed als haar toets:

| Lus | Toets | Autonoom |
| --- | --- | --- |
| Feiten aansluiten | definities, perioden, sommen; citaat staat in de bron | ja |
| Projectie | reproduceerbaar; alleen gedragen invoer | ja |
| Verklaring en aanname | tegenlezing: draagt het bewijs deze toepassing? | nee, met uitgang naar Erwin |

Regels voor de toetslus:

- De tegenlezer gebruikt een andere modelfamilie dan de schrijver en heeft een eigen context.
- Elk bezwaar noemt een weigergrond en herstelroute uit het toetsingskader, en sluit alleen na inhoudelijk herstel of weerlegging. Herformuleren of een onzekerheidslabel volstaat niet.
- Maximaal drie rondes per object. Daarna gaat een dragend object naar Erwin en wordt een niet-dragend object een lacune. Verklaringen en de drie oordelen gelden altijd als dragend. Het maximum bepaalt wanneer de lus stopt, niet of de onderbouwing voldoende is.
- Zonder concrete nieuwe herstelroute stopt de lus eerder, met hetzelfde gevolg.
- Is een model niet beschikbaar, bijvoorbeeld door een abonnementslimiet, dan pauzeert de analyse op hetzelfde punt; dat is geen lacune.

De tegenlezing leest op vier momenten:

- **Verklaring en kwaliteitsoordeel**: voordat Aannames ze gebruikt.
- **Aannames vóór de projectie**: grondslag, vertaalslag en voorkeur. Een vraag die alleen met berekende gevolgen te beantwoorden is, gaat mee naar de lezing na de projectie en blokkeert niet.
- **Na de projectie**: klopt de toepassing, en passen de gezamenlijke gevolgen bij de ankers? Denk aan impliciet marktaandeel, capaciteit, kapitaalrendement, financiering en verkoopmultiple.
- **Na het oordeel**: volgt het centrale oordeel uit de uitkomsten, en blijft een alternatief dat de actie verandert zichtbaar (W9)?

Draagt een herwaardering de beslissing, dan rekent de projectie ook de uitkomst bij de huidige, aangesloten prijsgrondslag. De aannamedienst legt die vergelijking vooraf vast.

**Dragend** zijn in versie 1 de aannames over uitgangsniveau, groei, marge, herinvestering, risicovergoeding en verkoopprijs. Niet-dragend betekent minder voorrang, geen vrijstelling: ook die aannames moeten gedragen zijn of een lacune worden.

## Rol van Erwin

Erwin is het laatste redmiddel. Hij geeft de opdracht en komt daarna alleen in beeld als de lus iets niet oplost.

- **Opdracht**: horizon, normen, positie en gebruikerskansen met hun betekenis.
- **Escalaties**:
  - een dragend object dat de toetslus niet oplost (zie Lussen);
  - een wijziging in de betekenis van een scenario met een gebruikerskans (terug naar de opdracht).
- **Correcties**: wat hij zelf wil aanpassen, via F2.9 uit het plan van aanpak.

Een escalatie toont één kaart: de keuze, de ankers, het sterkste alternatief met zijn effect op oordeel en actie, en de bezwaren met hun weigergrond. Erwin oordeelt met hetzelfde toetsingskader; een afwijzing noemt ook een weigergrond.

Er is geen routinereview. Een escalatie wacht op Erwin; wat er niet van afhangt, gaat door. Rondt Erwin de analyse af zonder antwoord, dan wordt het object een lacune en stoppen de afhankelijke berekeningen.

## Proefset en meten

Voortgang op het kernprobleem wordt alleen gemeten op een vaste proefset. Groene CI bewijst uitvoering, geen economische kwaliteit.

De proefset bestaat uit vaste dossiers (feiten en documenten) met per geval het gedrag dat het systeem moet tonen. Een koop- of verkoopadvies ligt nooit vooraf vast.

| Geval | Slaagt wanneer |
| --- | --- |
| Definitie en toepassing | Feiten herkent verschillende definities (bijv. capex) en sluit aan of begrenst vóórdat een aanname erop rust |
| Waarde en verkoopprijs | grondslagen aangesloten, voorkeur gemotiveerd, impliciete verkoopmultiple getoetst; rendement zonder herwaardering getoond |
| Kwaliteit en prognose | gezamenlijke gevolgen getoetst aan vraag-, capaciteits-, concurrentie- en kapitaalankers; structureel voordeel en gunstige cyclus onderscheiden of onbeslist zichtbaar |
| Gedragen totaal | rekent door zonder onnodige uitsplitsing |
| Twee verdedigbare verwachtingen | voorkeur en verschil zichtbaar, niet automatisch fair |
| Betekenis scenario wijzigt | herkend en via de opdracht afgehandeld |
| Vervolgtoets na berekening | bereikt de lezing na de projectie zonder de eerste berekening te blokkeren |
| Ontbrekende invoerkeuze | vóór uitvoering teruggestuurd |

Daarnaast zijn er minstens twee **achtergehouden gevallen**. Bouwers en promptschrijvers zien ze niet; ze tellen alleen bij een releaserun. Een gebruikt achtergehouden geval wordt vervangen. Zo meet de proef generalisatie en niet afstemming op bekende gevallen.

Per run meten:

- geval geslaagd of niet, apart voor bekende en achtergehouden gevallen;
- bezwaren per weigergrond, en welk deel Erwin terecht vindt;
- aantal rondes en escalaties, en het deel van de objecten dat in de eerste ronde gedragen wordt;
- aantal dragende aannames dat Erwin bij beoordeling van de proefrun herschrijft;
- doorlooptijd.

Eén wijziging per run, vergeleken met de vorige versie op de hele proefset.

Geslaagd betekent het acceptatiecriterium uit het herontwerp: een andere analist kan de feiten controleren, de afleiding reconstrueren en aanwijzen met welke keuze hij het oneens is.

**Stopsignaal**: herschrijft Erwin bij de proefruns structureel de helft of meer van de dragende aannames, dan zit de grens bij het model en niet bij de structuur. Dan eerst heroverwegen, niet verder bouwen.

## Bouwvolgorde

De proefset komt eerst; de doelgerichte lus en het rapport komen laatst. Elke stap is één branch, en een proefrun is het acceptatiecriterium vanaf bouwstap 4: een bouwstap meet de gevallen die hij kan raken, vanaf bouwstap 6 alle.

1. **Proefset samenstellen.** Analyse, geen code: de gevallen uit de proefsettabel en twee achtergehouden gevallen, met dossiers en verwacht gedrag, vastgesteld door Erwin.
2. **Kader toetsen zonder AIMM-code.** Contract en toetsingskader met de modellen toepassen op de proefset, nog zonder AIMM-code: houdt een tegenlezer met dit kader de solide en de plausibele aanname uit elkaar? Test beide combinaties van schrijver en tegenlezer (bijlage Modelkeuze). Zo niet, eerst het kader aanpassen.
3. **Feitendienst** op de fase-2-data (EODHD, documenten, PDF-tekst), met aansluitingen en citaatcontrole.
4. **Verklarings- en aannamedienst met tegenlezing**, nog zonder projectie. Meten op de proefset.
5. **Projectiedienst** als code, plus de lezing na de projectie.
6. **Oordeeldienst.**
7. **Regisseur als doelgerichte lus.** Tot hier stuurt een eenvoudige vaste volgorde, inclusief escalatie naar Erwin.
8. **Rapport**, in de vormtaal van de skill, met pagina's per oordeel (bijlage Hergebruik uit de skill).

Pas na bouwstap 8 en een geslaagde proefset heeft een volledige aandelenrun betekenis als toets.

## Buiten scope

- diensten over het netwerk, meerdere gebruikers;
- universele procentgrenzen voor goedkoop, fair en duur;
- een volledige aandelenrun vóór de proefset slaagt;
- orders of andere acties buiten AIMM;
- eerdere verwachtingen toetsen aan de werkelijkheid: komt na de eerste analyses; de geversioneerde objecten maken het later mogelijk.

## Bijlage: de drie oordelen

De drie oordelen staan in het herontwerp: kwaliteit in §2 en §3, prijs en persoonlijke beslissing in §1 en §6. De oordeeldienst en het rapport volgen die definities.

## Bijlage: bronnen

Een brontype zegt iets over betrouwbaarheid, niet over toepasselijkheid. Die blijft per feit een oordeel; het type helpt de tegenlezer wegen.

| Bron | Bewijst vooral | Let op |
| --- | --- | --- |
| Jaarverslag | segmenten, risico's, kapitaalallocatie, beloning bestuur | eigen presentatie van het bedrijf |
| Kwartaalbericht en presentatie | recente ontwikkeling, gerealiseerde besparingen | korte termijn |
| Transcript van de call | uitleg van management, vooral onder vragen van analisten | claims zijn te toetsen aannames |
| Capital Markets Day | doelen en strategie | doelen zijn aannames |
| Toezichthouder | insiders, shortposities, verplichte toelichting | per land verschillend |
| Officiële statistiek | marktvolume, prijzen, consumentengedrag | definities sluiten zelden direct aan |
| Jaarverslagen concurrenten | vergelijking, concurrerende verklaring | dezelfde cyclus (W6) |
| Nieuws, sectorrapporten | aanwijzing | alleen aanleiding voor een betere bron |

Cijfers komen via EODHD; transcripten en overige documenten worden als document toegevoegd.

**Voorsorteren in F2.4/F2.8:**

1. Elke bron krijgt een type uit een vaste lijst, plus uitgever, periode en peildatum.
2. Extractie bewaart per fragment pagina en positie, voor de citaatcontrole.
3. Tabellen blijven terug te vinden, ten minste via hun pagina.
4. Transcripten houden de spreker vast: management of analist.
5. Een herziening wordt een nieuwe bron, geen overschrijving.

**Minimale set voor Ahold:** laatste jaarverslag, de kwartaalberichten sindsdien, de laatste CMD-presentatie en de bijbehorende transcripten.

**Buiten de POC:** automatisch ophalen, nieuwsfeeds, betaalde research.

## Bijlage: modelkeuze

Elke dienst heeft een vaste binding aan een provider en een tier. Er is geen automatische routering en geen stille fallback. Dit volgt het `ai-level`-principe uit PromptManager; AIMM hergebruikt het concept, niet de code.

AIMM voert zijn AI-taken uit via de CLI's van de abonnementen van Claude en ChatGPT (Codex).

| Dienst | Tier | Familie |
| --- | --- | --- |
| Feiten (extractie uit documenten) | standard | schrijver |
| Verklaring, Aannames, Oordeel | heavy | schrijver |
| Tegenlezing | heavy | andere familie dan de schrijver |
| Rapport | standard | schrijver |

**Regels:**

1. De catalogus legt per provider vast welk model en welke effort bij een tier horen. De specificatie en de code verwijzen naar tiers, niet naar model-id's.
2. AIMM start niet als de tegenlezing dezelfde familie gebruikt als Verklaring, Aannames of Oordeel.
3. Is een binding niet beschikbaar, dan pauzeert de analyse (zie Lussen). Er is geen reserveprovider.
4. Elk object bewaart het gevraagde en het uitgevoerde model met versie; een object uit code bewaart de codeversie.
5. Een gewijzigde binding telt als één wijziging per proefrun.

**Startcombinatie:** Claude schrijft, GPT leest tegen. In bouwstap 2 draait ook de omgekeerde combinatie op dezelfde proefset. De combinatie die de solide en de plausibele aanname het best uit elkaar houdt, wordt de vaste binding.

**Niet overgenomen uit PromptManager:** classificatie op promptlengte en trefwoorden, overdracht via een LLM-oordeel, escalatie binnen een sessie en de optimizer op foutsignalen.

## Bijlage: hergebruik uit de skill

Het rekenwerk van de skill (versie 3.57.2) is bruikbaar; de economische besluitvorming en de pagina-indeling worden opnieuw gebouwd.

| Onderdeel | Besluit | Voorwaarde |
| --- | --- | --- |
| `financial_builders.py`, `reverse_dcf.py` | overnemen in de projectiedienst | zuiver rekenwerk, alleen standaardbibliotheek |
| `valuation_bridge.py` | overnemen na ontkoppeling | losmaken van `model_display` en de modelstructuur van de skill |
| `model_result.py`, `weighted_results.py` | rekenfuncties overnemen, beslisregels niet | `expected_advice()` en verwante regels horen in de oordeeldienst |
| Rekentests | alleen tests van zuivere functies overnemen | overige tests opnieuw schrijven tegen de rekenfuncties, zonder PDF |
| Rapportlay-outs | vormtaal overnemen, pagina's herindelen | lettertypen, raster en grafiektypen blijven; pagina's volgen kwaliteit, prijs en persoonlijke beslissing |
| `references/eodhd.md`, `rekenprotocol.md`, `financiele-gevallen.md` | gebruiken in fase 2 | aanvraagvoorbeelden en financiële definities voor de EODHD-adapter en de canonical structuur |

**Niet overnemen in het rapport:**

- zones voor kopen, houden en verkopen op een prijspagina: de persoonlijke norm hoort bij de beslissing, niet bij het prijsoordeel;
- een vast aantal argumenten per kant;
- het label "Modelgevoelig" als eindtoestand van een bezwaar;
- voorbeeldcijfers, Ahold-teksten en sectorspecifieke maatstaven als standaardinhoud.

Bij de export draaiden zeven rekengerichte testbestanden: 50 tests geslaagd, 6 mislukt op rapporttekst en publicatieregels, één bestand niet geladen door een ontbrekende PDF-bibliotheek.
