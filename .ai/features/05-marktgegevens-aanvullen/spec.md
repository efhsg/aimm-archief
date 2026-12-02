# Marktgegevens aanvullen

**Doel** — **Eerste analyse opstellen** mislukt niet meer op ontbrekende marktinvoer zolang er openbare bronnen zijn.
Nu weigert de analyse dan na drie AI-beurten met ‘risicovrije_rente ontbreekt’, omdat niemand de vijf
marktbegrippen vastlegt ([catalogus](../.archive/01-catalogus-met-geldigheid/spec.md#resultaat): marktgegevens zoeken
viel buiten de opdracht). Een ontbrekend gegeven wordt analistinvoer met reden en bron, door een agent geschreven
([werkwijze](../../../.claude/rules/workflow.md#samenwerking)).

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes). Hergebruik de opdracht van de
[eerste analyse](../.archive/02-eerste-analyse-opstellen/spec.md), de headless JSON-beurt met alleen de zoektool
van de provider (zoals Rapporten zoeken, `AIMM_AI_PROVIDER`), en de bestaande use-cases voor document vanaf URL,
extractie, waarneming en snapshot. Geen tweede opslag of route, geen aandeelspecifieke code. Application coördineert
start, transacties en status; Evidence levert catalogus, selectie en opslag via publieke contracten; Analytics leest
alleen het snapshot ([architectuur](../../../.claude/rules/architecture.md)). Het aanvullen gebeurt vóór de analysebeurt.

## Resultaat

1. **Toetsen.** P is de peildatum van het startsnapshot; de notering is de eenduidige slotkoersnotering op P. Evidence
   noemt welke marktbegrippen geen geldige lokale waarneming op P hebben, met dezelfde selectie als een snapshot.
   Gedeelde valutawaarden en waarden uit een eerdere poging tellen dus mee. Ontbreekt er geen, dan verloopt de eerste
   analyse zoals nu. Zonder eenduidige notering op P meldt de opdracht dat vóór elke zoekbeurt.
2. **Zoeken.** Eén AI-beurt met alleen de zoektool krijgt per ontbrekend begrip de catalogusomschrijving, de definitie
   uit [MVP A.8–A.9](../../../project/aimm_mvp.md#statustabel), eenheid, de valuta van de notering of het land van
   vestiging, en P als uiterste publicatiedag. De zoekbeurt kiest voor de onderneming de toepasselijke waarden, met
   de ongeleverde sectorbèta zonder kascorrectie en het op P geldende hoogste algemene wettelijke
   vennootschapsbelastingtarief van het vestigingsland. Zij levert per begrip waarde, publicatiedag, bron-URL
   (PDF, HTML of tekst), het letterlijke brongetal, de vindplaats (rij en kolom of citaat), een eventuele omzetting
   en een reden met de gekozen index, bronsector en maatstaf of tariefschijf en jaarkolom waar van toepassing.
3. **Bewijzen en vastleggen.** AIMM haalt elke bron-URL zelf op via de bestaande route (brontype statistiek), wacht op
   de extractie en zoekt zonder tweede AI-beurt de eerste passage die het brongetal op de opgegeven vindplaats
   bevat. AIMM controleert dat dit brongetal, na de opgegeven omzetting waar nodig, gelijk is aan de vast te leggen
   waarde. Daarna legt AIMM de waarneming met de passagepositie, de notering op P en de reden van de zoekbeurt vast.
   Een begrip zonder opgehaalde bron, zonder brongetal op de opgegeven vindplaats, met een waarde die niet
   overeenkomt met het brongetal en de eventuele omzetting, of met publicatiedag na P wordt niet vastgelegd.
   Weigeringen gaan per begrip terug naar de beurt, hooguit twee keer; een volgende beurt vraagt alleen de
   begrippen die dan nog ontbreken. Een bron- of extractiefout heet zo in de reden.
4. **Nieuw snapshot.** Is er iets vastgelegd, dan maakt AIMM via de gewone route een snapshot op P. Dat is de gewone
   herselectie op P, dus ook bedrijfswaarden komen uit de actuele keuzes en bronnen. De opdracht gaat verder met dat
   snapshot; Analyse toont het als snapshot van de run.
5. **Melden.** Ontbreekt daarna nog een marktbegrip, dan wordt de opdracht ‘mislukt’ vóór de analysebeurt, met de
   reden ‘Marktgegevens ontbreken: ’ en de catalogusnamen, plus de laatste weigering per begrip. Tijdens het
   aanvullen toont Analyse ‘bezig’ met ‘Marktgegevens aanvullen’, volgens [ui.md](../../../.claude/rules/ui.md).

## Buiten deze opdracht

Een aparte knop of CLI-commando voor aanvullen, actualiseren van bestaande marktwaarden, maximale ouderdom,
peers, en aanvullen van andere catalogusbegrippen dan de vijf marktbegrippen.

## Meetbare acceptatie

- **Eenheidstests (testprovider).** Normaal: lokale waarden voor de drie valutabegrippen op P, zonder belastingtarief
  en sectorbèta; de zoekbeurt krijgt alleen die twee, er komen twee documenten met URL en twee waarnemingen, een
  nieuw snapshot, en de analysebeurt krijgt dat snapshot. Faalgeval: de beurt noemt een getal dat niet in de
  opgehaalde bron staat; geen waarneming, ‘mislukt’ met de begripsnaam in de reden en geen analysebeurt.
- `sh scripts/check.sh` slaagt. Frontendtypen uit OpenAPI.
- **Ahold-ketenstap `marktaanvulling`** (map `05-marktgegevens-aanvullen`, alleen na de basis, zonder
  `marktbegrippen`). De stap geeft de acceptatie-API de AI-login terug met EODHD afgesloten, zoals `eersteanalyse`,
  en toetst bij aanvang nul marktwaarnemingen. Start `POST …/eerste-analyse` en wacht op ‘gereed’. Toets vijf
  marktwaarnemingen, elk met een opgehaald document met `https`-URL, een passage die de opgeslagen waarde voor het
  marktbegrip volgens resultaten 2 en 3 staaft en publicatiedag ≤ P; dat het snapshot van de run alle vijf heeft; en dat
  `wettelijk_belastingtarief` 0,258 is (tarief 2026 boven € 200.000,
  [Ministerie van Financiën, tabel 26](https://open.overheid.nl/documenten/c3d48c04-1009-4ffe-a54b-cebf13427ab5/file#page=22);
  tolerantie 0). Log de vijf waarden met URL in `artifacts/acceptatie/`.

## Beoordeelbare acceptatie

Per marktwaarde zijn bron, passage en reden vanuit het snapshot te openen en kloppen ze met de bronpagina.

## Beschermde invarianten

- Geen open transactie tijdens een AI-beurt of ophalen; geen webrequest bij lezen of in de analysebeurt.
- Een aandeel zonder ontbrekend marktbegrip op P krijgt geen zoekbeurt en geen nieuw snapshot.
- Bestaande snapshots, runs, `aimm analyse run`, de marktinvoer uit het snapshot en `scripts/marktbegrippen-proef.py`
  blijven gelijk.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `marktaanvulling` met zijn afhankelijkheden.
Erwin opent in de acceptatieomgeving Analyse van Ahold, leest de run en opent bij **Snapshots** het snapshot van de
run met de vijf marktwaarden, hun bron, passage en reden.
