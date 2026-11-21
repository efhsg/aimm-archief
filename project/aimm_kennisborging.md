# AIMM — Kennisborging fundamentele analyse

**Datum:** 30 oktober 2026  
**Versie:** 1.0  
**Status:** Aanpak vastgesteld; methodeset en inhoudelijke validatie nog uit te voeren.

## Doel en eigenaarschap

Onderbouw de vragen ‘Is dit een goed aandeel?’ en ‘Betalen we een goede prijs?’
met vakkennis, controleerbare berekeningen en herleidbare oordelen. De LLM helpt
kennis toepassen; een overtuigende tekst of overeenstemming tussen modellen is
geen zelfstandig bewijs van inhoudelijke juistheid.

Dit document beheert de selectie, onderbouwing en validatie van analysekennis.
Het [MVP](aimm_mvp.md) blijft eigenaar van het financiële contract en de productscope;
de [codestandaard](../.claude/rules/coding-standards.md) van de rekenimplementatie.
Het [plan van aanpak](aimm_plan_van_aanpak.md) beheert faseacceptatie en de
[todo-lijst](aimm_todo.md) is de enige afvinkbare voortgangslijst.

## Kennisbronnen

| Bron | Gebruik |
|---|---|
| CFA Institute | Jaarrekeninganalyse, bedrijfskwaliteit, concurrentie, financiële gezondheid en interpretatie en beperkingen van ratio's. |
| Aswath Damodaran / NYU | Waarderingsmethoden, kasstromen, groei, risico en uitgewerkte oefeningen als onafhankelijke rekenreferentie. |
| Jaarverslagen en toelichtingen | Bedrijfsspecifiek bewijs voor segmenten, schulden, aandelenbeloning, accountingkeuzes en risico's; managementuitspraken blijven herkenbaar als zodanig. |
| Toepasselijke verslaggevingsstandaarden | Betekenis en vergelijkbaarheid van gerapporteerde cijfers; raadpleeg de toepasselijke IFRS- of US-GAAP-regels bij een concreet vraagstuk. |
| Eigen skills en praktijkdossiers | Onderzoekswerkwijze en praktische toepassing. Damodaran is de leidende vakbron voor financiële methodes; de skills zijn uitvoering (MVP §4, besluit 21 november 2026). |

Everything Money kan inspiratie voor onderzoeksvorm en dashboards leveren. Een
screeningsregel, leveranciersveld of skillinstructie is niet vanzelf een gevalideerde
financiële definitie. Leg bij afwijkende definities de gekozen variant en reden vast.

Geraadpleegde startbronnen op 30 oktober 2026:

- [CFA — Introduction to Financial Statement Analysis](https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/introduction-financial-statement-analysis)
- [CFA — Financial Analysis Techniques](https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/financial-analysis-techniques)
- [CFA — Industry and Competitive Analysis](https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/industry-and-competitive-analysis)
- [Damodaran — Valuation Class](https://pages.stern.nyu.edu/adamodar/New_Home_Page/equity.html)
- [Damodaran — Valuation Spreadsheets](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/eqspread.htm)
- [IFRS — Standards Navigator](https://www.ifrs.org/issued-standards/list-of-standards/?language=en)

Deze bronnen vormen een startselectie, geen claim dat al hun inhoud is gevalideerd
of in AIMM mag worden gekopieerd. Bewaar eigen methodebeschrijvingen met precieze
bronverwijzingen; neem bronmateriaal alleen over voor zover toegestaan.

## Kleine, versieerbare methodeset

Begin met de methoden die nodig zijn voor het eerste Ahold-dossier. Schrijf korte
Markdown-beschrijvingen in de repository; maak pas een methodebestand wanneer het
daadwerkelijk wordt uitgewerkt. Er komt geen aparte kennisdatabase, vectorzoekdienst,
generieke regelengine of modeltraining voor deze borging.

Iedere methodebeschrijving bevat:

- Stabiel methode-ID, versie en de onderzoeksvraag.
- Financiële definities, benodigde invoer, eenheden, perioden en berekening waar van toepassing.
- Toepassingsgebied, sectorbeperkingen, aannames en behandeling van ontbrekende gegevens.
- Vakbron met vindplaats, versie of raadpleegdatum en motivatie van eigen keuzes.
- Een klein controlevoorbeeld met onafhankelijk bepaalde uitkomst en tolerantie,
  of bij kwalitatief onderzoek een voorbeeld van voldoende en onvoldoende onderbouwing.
- Validatiestatus, beoordelaar, bevindingen en eventuele nog open beperkingen.

Bijvoorbeeld: ‘vrije kasstroom’ vereist een expliciete definitie, correcties en
aansluiting op de waarderingsmethode. Een formule voor ondernemingskasstromen mag
niet stilzwijgend worden gebruikt als kasstroom voor aandeelhouders. Onderzoek
alleen de varianten die het actuele dossier nodig heeft.

## Toepassen en controleren

**Berekeningen:** implementeer deterministische, getypeerde Python volgens de
codestandaard. De LLM helpt gegevens selecteren en aannames onderbouwen;
de rekenkern berekent. Een handmatig gecontroleerd voorbeeld of passende externe
referentieberekening levert het verwachte resultaat. Een door dezelfde implementatie
gegenereerde verwachting is geen onafhankelijke controle. Houd de testset klein.

**Oordelen:** verbind materiële conclusies aan bewaarde dossierpassages en
rekenuitkomsten. Onderscheid feit, managementverwachting, eigen aanname en
gevolgtrekking. Leg relevant tegenbewijs, alternatieve verklaringen en omstandigheden
die de conclusie zouden ontkrachten vast. Als tegenbewijs niet is onderzocht of
gevonden, vermeld dat; verzin geen kunstmatige tegenargumenten. Een bestaande
bron-ID bewijst niet dat de passage de conclusie ondersteunt.

**Versies:** gebruik de bestaande methode-, invoer-, reken- en instructieversies
uit het MVP. De geselecteerde methodebeschrijvingen moeten vanuit de analyseversie
terug te vinden zijn en bij oplevering zelfstandig beschikbaar zijn in AIMM.
Geen runtime-afhankelijkheid van PromptManager, de skillomgeving of externe
leswebsites. Een methodewijziging maakt een nieuwe versie; oude analyses blijven intact.

## Inhoudelijke validatie en leren

Laat de eerste methodeset en het Ahold-dossier eenmalig inhoudelijk beoordelen door
iemand met aantoonbare ervaring in jaarrekeninganalyse en waardering. Erwin regelt
de beoordelaar; dit is geen opdracht voor agents om iemand te benaderen. Bewaar
concrete bevindingen en hun afhandeling. Een LLM kan dit bewijs controleren, maar
vervangt deze inhoudelijke beoordeling niet. Zonder die beoordeling blijft dit deel
niet geverifieerd; voorbereidende bouw hoeft daarop niet te wachten.

Gebruik vervolgens de bestaande forecastevaluatie: vergelijk vastgelegde verwachtingen
over bijvoorbeeld omzet, marges, kasstromen en aandelenaantal met latere waarnemingen.
Onderscheid waar onderbouwbaar een verkeerde aanname, bronprobleem, methodebeperking
en rekenfout; laat onbekende oorzaken open. Koersrendement alleen bewijst geen goede
of slechte analyse. Verander methoden niet automatisch op basis van één uitkomst.

## Inpassing in de fasering

| Fase | Toepassing en bewijs |
|---|---|
| 2 — Dossier en import | Gebruik expliciete financiële begrippen bij canonical-validatie en de minimale Ahold-gegevenslijst; leg onduidelijke mappings vast. |
| 3 — Financiële analyse | Werk de benodigde methodeset uit, harmoniseer het financiële contract en leg onafhankelijke rekenreferenties en de inhoudelijke beoordeling vast. |
| 5 — AI-onderzoek | Toets kwalitatieve conclusies op broninhoud, aannames, onzekerheden en relevant tegenbewijs. |
| 6 — Leren | Vergelijk forecasts met waarnemingen en onderbouw afwijkingen zonder oude verwachtingen te overschrijven. |

Breid de methodeset alleen uit wanneer een volgende analyse dat vraagt. Dit besluit
voegt geen nieuwe infrastructuur of afzonderlijke ontwikkelfase toe.
