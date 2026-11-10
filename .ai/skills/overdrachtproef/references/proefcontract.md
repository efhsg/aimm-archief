# Proefcontract

## A en B

Gebruik voor A de bestaande samengestelde herstelopdracht, inclusief serverfeiten en relevante vorige-stapcontext. Bevries gemeenschappelijke proefgrenzen voor beide bouwers. Beschrijf beperkingen van een reconstructie op Loop-materiaal. Claim geen volledige historische replay.

Laat het overdrachtsmodel zonder tools één bewerking maken van uitsluitend de vooraf aangewezen uitleg en noodzakelijke broncontext. Behoud feiten, onzekerheden, beperkingen en open beslissingen. Voeg geen feiten, intrekkingen of verplichte oplossingen toe. Bewaar de eerste ruwe kandidaat ongewijzigd met hash. Controleer inhoud en koppeling per bevinding tegen de bron vóór beide herstelpogingen.

Stel B mechanisch samen uit A. Vervang uitsluitend de aangewezen passages en vermeld bij de bewerkte uitleg expliciet dat het een modelbewerking is. Behoud bevinding-ID, ernst, locatie, open en blokkerende status en specbinding exact. Behoud alle overige invoer. Vergelijk de bytes buiten de vastgelegde vervangingsgrens en controleer de werkelijk aan te leveren context op dubbele oorspronkelijke uitleg, ook in historie, toolcontext en bestanden. Zelfstandig terugvinden van feiten in de gelijk aangeboden broncode mag. Bij een ongeldige kandidaat of teruglekken stopt de proef. Bewaar het negatieve of beperkte overdrachtsbewijs. Pas de kandidaat niet handmatig aan.

## Pogingen en bewaring

Registreer de vooraf gekozen volgorde. Voer de bouwvarianten na elkaar uit, elk vanuit de gecontroleerde basis in een eigen werkruimte en nieuwe sessie. Bevries de wijzigingsset na iedere herstelpoging. Start de onafhankelijke beoordelingen pas op bevroren resultaten. Behoud de basis-, invoer- en resultaathashes, werkelijk gebruikte context, toolbewijs, status en meetgegevens. Een onverklaarde wijziging van basis, invoer of bevroren resultaat maakt de vergelijking ongeldig.

| AI-poging per geval | Maximum |
|---|---:|
| Modelbewerking | 1 |
| Herstel A en B | 1 per variant |
| Onafhankelijke beoordeling A en B | 1 per variant |
| Totaal | 5 |

Gebruik maximaal twee gevallen en tien AI-pogingen. Een mislukte, ongeldige of onzeker begonnen poging telt mee en stopt de proef. Bewaar de laatst bevestigde status en markeer volgende onderdelen als niet gestart. Gebruik resterend budget nooit voor retries. Softwarecontroles vallen buiten dit AI-budget en volgen de eigen actuele testregels en toestemmingen. In PromptManager AI Chat gelden de geïnjecteerde selectie- en uitvoeringsroute en de vereiste serverbevestiging. Ontbrekende noodzakelijke validatie blijft open.

## Onafhankelijke beoordeling

Houd de vooraf vastgelegde sleutel buiten de kandidaat- en bouwinvoer. Leg in de sleutel beslissende informatie, geldige en verworpen bevindingen, onzekerheden en garanties per geval vast. Informatie is beslissend wanneer weglating of verdraaiing scope, uitvoerbaarheid, risico of een open keuze verandert.

Geef iedere reviewer in een afzonderlijke nieuwe sessie dezelfde reviewinstructie, de oorspronkelijke spec en bronbevindingen, de sleutel, de eigen bevroren diff en toepasselijk controlebewijs. Gebruik neutrale labels. Scherm variantmapping, modelnamen, kosten, duur en het andere oordeel af. Bewaar originelen, beperk wijzigingen in beoordelingskopieën tot identificerende labels en registreer doorbroken blindering. Laat het inhoudelijke oordeel vastleggen vóór onthulling van de mapping en het middelengebruik. De beoordelaar wijzigt geen herstelresultaten.

Beoordeel per bevinding geldigheid, oplossing of brongebonden weerlegging, bewijs en noodzakelijke correcties. Controleer nieuwe regressies, scopewijzigingen en verzwakte garanties of tests. De **absolute kwaliteitsgrens** geldt gelijk voor A en B. Vereis behoud van alle beslissende informatie, geen ongefundeerde feitelijke toevoegingen, oplossing van alle geldige blokkerende bevindingen en geen relevante regressies of onterechte wijzigingen. Toepasselijke controles en onafhankelijk oordeel moeten samen voldoende bewijs leveren.

Tel noodzakelijke niet-beslissende correcties eenmaal per onderliggend gebrek. Registreer bron, passage of codewijziging en gewenste correctie. Stijlvoorkeuren tellen niet. Een ontbrekende blokkerende reparatie telt als kwaliteitsverlies. Voer resterende correcties niet alsnog uit.

## Meten en beslissen

Gebruik voor beide gevallen één vooraf bevestigde primaire maat. Kies uit minder noodzakelijke correcties, kortere totale duur of lagere totale kosten. Behoud de keuze na inzage van resultaten. Andere maten zijn beschrijvend.

Totale duur omvat overdracht, herstel, toepasselijke controles en onafhankelijke beoordeling. A heeft geen modeloverdracht. Tel de modelbewerking mee bij B in tijd en kosten. Registreer wachttijd en handmatige begeleiding apart en tel overlap niet dubbel. Vereis voor kosten herleidbaar gebruik en toepasselijke tarieven op dezelfde grondslag. Noteer onbekende waarden als **onbekend**, nooit als nul. Ontbrekende kosten blokkeren een kostenclaim. Ontbreekt bewijs voor de primaire maat, profielgelijkheid, onafhankelijkheid of noodzakelijke kwaliteitscontrole, dan is de uitkomst **Onbeslist**.

Pas de beslisregels uit spec §8 toe. Laat onvolledigheid en materiële protocolafwijkingen voorgaan.

| Uitkomst | Voorwaarden |
|---|---|
| Kandidaat voor vervolgonderzoek | Beide gevallen zijn volledig vergelijkbaar; A en B halen in elk geval de kwaliteitsgrens; B vraagt nergens meer correcties en verbetert de vooraf gekozen primaire maat in beide gevallen. |
| Bestaande overdracht behouden | Een volledig vergelijkbaar geval toont kwaliteitsverlies bij B terwijl A voldoet, meer correcties bij B, of bij voldoende kwaliteit geen verbetering op de volledig gemeten primaire maat. |
| Onbeslist | Onvolledige of onvergelijkbare uitvoering, materiële protocolafwijking, onvoldoende bewijs, beide varianten onvoldoende, of A onvoldoende zonder aangetoond nadeel bij B. |

Open het tweede geval uitsluitend na een volledig vergelijkbaar eerste geval waarin A en B de kwaliteitsgrens halen, B niet meer correcties vraagt en de primaire maat strikt verbetert. Kies de recentste geschikte overgang uit een andere Loop-run binnen dezelfde selectiegrens, met een expliciete beperking, tegenstrijdigheid of open beslissing. Vereis ook daar een volledig checkpoint en dekking door de expliciete uitvoeringsopdracht. Zonder tweede bevestigend geval blijft een positief eerste signaal **Onbeslist** als einduitkomst.

Rapporteer per geval. Gebruik geen gemiddelde om een beslissende fout te verbergen. Twee gevallen kunnen vervolgonderzoek rechtvaardigen. Pas resultaten nooit automatisch toe en trek geen conclusie over algemene betrouwbaarheid.
