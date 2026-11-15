# ESEF: gewogen gemiddeld aantal aandelen uit de EPS-toelichting

**Doel:** het gewogen gemiddeld aantal aandelen, gewoon en verwaterd, komt automatisch uit de
ESEF-import wanneer de EPS-toelichting het eenduidig bewijst, zonder handwerk en zonder taal- of
ondernemingsspecifieke regel. Bewijst ze het niet, dan blijft het begrip ontbrekend; een
onterechte waarde is erger dan een ontbrekende. **Aanleiding:** bij "Ahold tot een snapshot" is dit een van de twee
ontbrekende verplichte begrippen (V). ESEF tagt het aantal niet los, maar de EPS-toelichting
staat voor elke onderneming onder hetzelfde standaardelement,
`ifrs-full:DisclosureOfEarningsPerShareExplanatory`, als tekstblok met de HTML-tabel. Een
rekencontrole tegen getagde feiten wijst het juiste getal aan, ongeacht taal of rijlabel: in de
kolom waar de getagde nettowinst staat, moet nettowinst gedeeld door het aantal de getagde winst
per aandeel geven. Dit is stap 3a van de
generieke aanvulling; stap 1 was [esef-getagde-begrippen](../.archive/esef-getagde-begrippen/spec.md).
**Sluit:** geen acceptatie-ID.
**Status:** goedgekeurd door Erwin op 15 november 2026, met de aanbevelingen bij de keuzes. Na de
specreview (R01–R06) zijn keuze 3 herzien en keuze 4 toegevoegd, en die zijn dezelfde dag
goedgekeurd. Na herstelronde 1 (R1-F1 tot en met R1-F3) in run 153 heeft Erwin drie correcties
goedgekeurd: een bereik voor een andere teller (alleen binnen een bandbreedte rond de
nettowinst), geen jaartalfilter (jaartallen zijn gewone cellen), en geen aandelenwaarneming bij
een niet afgesloten tabelstructuur.
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes (goedgekeurd)

1. **Alleen het gewogen aantal aandelen, met een deterministische rekencontrole.** Het underlying
   bedrijfsresultaat, de eenmalige posten en de segmentcijfers staan ook in toelichtingen, maar
   hebben geen getagd feit om tegen te rekenen; daarvoor is herkenning van rijen nodig, en dat
   vraagt een LLM (fase 5). Alternatief: die begrippen meenemen. Aanbeveling: alleen het
   gewogen aantal.
2. **`gewogen_gemiddeld_aantal_aandelen` wordt het gewone aantal; `…_verwaterd` komt erbij.** De
   catalogus vraagt nu "gewoon en verwaterd" in één begrip, terwijl een begrip één waarde per
   periode heeft. Beide worden V. De sleutel blijft, want op 15 november staat er op `aimm-dev`
   (één onderneming) geen waarneming of keuze onder; voorwaarde: tot de release legt niemand
   onder deze sleutel handmatig iets vast. Alternatief: alleen het gewone aantal en het
   verwaterde laten vallen. Aanbeveling: twee begrippen, sleutel behouden.
3. **Kandidaten alleen uit de kolom van de getagde nettowinst, met een bewezen teller; daarna de
   IFRS 33-ordening.** Herzien na R01 en R03. Een getal uit een vergelijkende kolom hoort bij een
   ander boekjaar; de kolom van de nettowinst bindt het boekjaar. Een passend getal bewijst nog
   niet dat de nettowinst de teller is: bij een aangepaste verwaterde teller (bijvoorbeeld door
   converteerbare leningen) kan die teller zelf als aantal passen. Daarom geldt een waarde alleen
   als geen ander paar cellen uit die kolom bij dezelfde EPS past. Bij kleine verwatering passen
   bij beide EPS dezelfde twee waarden; volgens IFRS 33 is het verwaterde aantal nooit kleiner dan
   het gewone, dus de kleinste is het gewone. Alternatief: zonder kolombinding en tellerbewijs;
   dan kan een verkeerd aantal automatisch tellen. Aanbeveling: kolombinding en tellerbewijs.
4. **Het EPS-blok wordt deel van de ruwe ESEF-levering.** De adapter laat tekstblokken nu weg
   (`adapters/esef.py`), en de [techstack](../../../project/aimm_techstack.md) legt vast dat de
   ruwe levering geen tekstblokken bevat. Zonder het blok kan de normalisatie niets afleiden en is
   de afleiding niet reproduceerbaar. Uitzondering: alleen
   `ifrs-full:DisclosureOfEarningsPerShareExplanatory`, ongewijzigd. Bij Ahold is dat 175 kB, vooral
   ingebedde afbeeldingen. Alternatief: het blok vóór opslag inkorten tot de tabellen; dan is de
   levering niet meer ruw. Aanbeveling: alleen het EPS-blok, ongewijzigd.

## Resultaat

- `CATALOG_VERSION` is 7. `gewogen_gemiddeld_aantal_aandelen` heet "Gewogen gemiddeld aantal
  gewone aandelen" en `gewogen_gemiddeld_aantal_aandelen_verwaterd` staat er direct na: eenheid
  aantal, per boekjaar, bron D, verplichting V. De rij in
  [canonieke validatie §2](../../../project/aimm_canonical_validatie.md) en de docstring van
  `catalog.py` volgen.
- De ESEF-adapter bewaart het tekstblok `ifrs-full:DisclosureOfEarningsPerShareExplanatory`
  ongewijzigd in de ruwe levering; andere tekstblokken blijven erbuiten (keuze 4). De techstack
  (alinea over het ESEF-register) noemt die uitzondering.
- De ESEF-normalisatie leidt per boekjaar Y van een filing beide aantallen af uit dat blok:
  - NI is het niet-dimensionale `ProfitLossAttributableToOwnersOfParent` over Y, EPS het
    niet-dimensionale `BasicEarningsLossPerShare` (gewoon) of `DilutedEarningsLossPerShare`
    (verwaterd) over Y, uit dezelfde filing. Ontbreekt een van beide, heeft een ervan geen
    `decimals`, heeft de filing er twee verschillende waarden voor, is NI nul of hebben NI en EPS
    een verschillend teken, dan geen waarneming.
  - Het blok is XHTML. Sluit een `table`, `tr`, `td` of `th` niet af, dan levert het blok geen
    waarneming.
  - Een cel leest als getal zonder teken, haakjes of voetnootteken, in beide schrijfwijzen (punt
    of komma als decimaalteken). Elke cel telt mee, ook een kolomkop of jaartal; er is geen
    filter op jaartallen. Een
    NI-cel is een cel waarvan een lezing, met schaal 1, 10³ of 10⁶, gelijk is aan |NI| binnen de
    afronding van de cel. De kolom telt met `colspan` mee; de kolom van een NI-cel in haar tabel
    is een NI-kolom van Y.
  - Kandidaat-aantallen n zijn de overige cellen in een NI-kolom, met schaal 1, 10³ of 10⁶, en
    n > 0. Een paar (m, n) uit dezelfde kolom past bij EPS als
    | m/n − |EPS| | ≤ 0,5·10^(−d) + (m/n)·(r_m + r_n). Hier is m in de schaal van de NI-cel,
    d de `decimals` van EPS en r de relatieve afronding (niet-negatief) van een getal zoals
    het in de cel staat; voor de NI-cel geldt r_NI volgens de `decimals` van NI.
  - Een andere teller m (niet de NI-cel) telt alleen mee als ½ × |NI| ≤ m ≤ 2 × |NI|. Een
    jaartal is een gewone cel, ook als het een mogelijk aantal is.
  - Is in het blok een table, tr, td of th niet afgesloten, dan geen waarneming van deze twee
    begrippen; de getagde feiten van de filing worden gewoon gepubliceerd.
  - Passen bij een EPS alleen paren met m = de NI-cel, en levert dat precies één waarde n, dan
    wordt n een waarneming. Leveren die paren bij gewone en verwaterde EPS precies dezelfde twee
    waarden, dan is de kleinste het gewone en de grootste het verwaterde aantal. Past een paar
    met een andere teller m, of blijft het anders onbeslist, dan geen waarneming (keuze 3).
    Een andere teller telt alleen als |NI|/2 ≤ m ≤ 2·|NI|: een aangepaste verwaterde teller
    wijkt slechts een klein deel van de nettowinst af, en een klein getal heeft door zijn
    relatieve afronding een te ruime marge om als teller te bewijzen.
- De bronverwijzing van zo'n waarneming noemt het blok, de celtekst, de schaal en de controle,
  bijvoorbeeld `… cel "901" × 10^6; 2264000000 / 901000000 = 2,513 ≈ BasicEarningsLossPerShare 2,51`.
- `REPORT_NORMALIZATION_VERSION` is 3. Een bestaande rapportage krijgt de waarden via een import
  met `force`: de ruwe levering bevat dan het blok en is dus een nieuwe levering (de inhoudshash
  verandert).
- Schermtekst: "Gewogen gemiddeld aantal aandelen (verwaterd)" voor het nieuwe begrip
  (`frontend/src/components/dossier-overview.tsx`).
- `scripts/verify-esef-live.sh` verwacht normalisatieversie 3, 25 begrippen voor 2025-12-28 en de
  twee waarden uit Meetbare acceptatie 1.

## Meetbare acceptatie

1. Normalisatie van het ESEF-bestand van Ahold met boekjaareinde 2025-12-28 geeft
   `gewogen_gemiddeld_aantal_aandelen` 901000000 en `…_verwaterd` 905000000 voor dat boekjaar, en
   930000000 en 933000000 voor boekjaar 2024 (einde 2024-12-29).
2. Een blok met Nederlandse schrijfwijze (`2.264` als nettowinst en `901,0` als aantal, in
   miljoenen) geeft dezelfde waarde 901000000 als de Engelse schrijfwijze.
3. Kleine verwatering: zijn gewone en verwaterde EPS beide 2,51 en staan in de kolom van NI 2.264
   de aantallen 901 en 903 (miljoen), dan is het gewone aantal 901000000 en het verwaterde
   903000000. Staat 903 alleen in de vergelijkende kolom en 901 tweemaal in de actuele kolom,
   dan zijn beide 901000000.
4. Aangepaste teller: NI 100, gewone EPS 1,00 en verwaterde EPS 0,95, met in de kolom 100 (NI),
   105 (verwaterde teller), 100 (gewone aantal) en 110 (verwaterde aantal), alles in miljoenen:
   gewoon 100000000, verwaterd geen waarneming.
5. Verlies: NI −100, EPS −1,00 en aantal 100 (miljoen) geven 100000000. NI 0, een nul of
   negatief aantal, ontbrekende `decimals`, of geen of meer passende waarden geven geen
   waarneming.
6. Een ontbrekend blok, een blok zonder tabel, of een blok waarin een `table`, `tr`, `td` of
   `th` niet wordt afgesloten (zoals een tabel die eindigt op `</table` zonder `>`), geeft geen waarneming voor
   deze twee begrippen; de getagde waarnemingen van dezelfde filing worden gewoon gepubliceerd en
   de import geeft geen HTTP 500.
7. Overgang: een filing die onder versie 2 is gepubliceerd zonder blok, levert na een import met
   `force` een levering met het blok en beide aantallen onder versie 3. Een tweede import met
   `force` geeft geen dubbele waarnemingen, en een snapshot van vóór de wijziging houdt
   catalogusversie 6 en zijn inhoud. Andere tekstblokken staan niet in de levering.
8. In de bevestiging van Ahold over 2025 is de status van beide begrippen `leidend`, en een nieuw
   snapshot neemt ze op met catalogusversie 7.

## Beoordeelbare acceptatie

- De bronverwijzing laat zonder uitleg zien uit welke cel het aantal komt en welke rekensom het
  bevestigt.

## Beschermde invarianten

- Een aantal uit een tekstblok wordt alleen een waarneming als het in de NI-kolom van zijn
  boekjaar staat en de rekencontrole eenduidig doorstaat volgens keuze 3; uitgangen zijn één
  waarneming of geen, en een verwaterd aantal is nooit kleiner dan het gewone van dezelfde
  filing en hetzelfde boekjaar.
- Een fout in het tekstblok raakt nooit de publicatie van getagde feiten van dezelfde filing.
- Een snapshot verandert nooit; alleen een nieuw snapshot volgt de nieuwe catalogus.
- Geen migratie en geen nieuwe dependency; HTML lezen gebeurt met `html.parser` uit de
  standaardbibliotheek.

## Acceptatietest eigenaar

1. Draai `sh scripts/verify-esef-live.sh` op de branchcode; de bron is gratis en vraagt geen
   sleutel. Verwacht: exit 0, met de regel `normalisatieversie 3`, en voor 2025-12-28 de waarden
   `gewogen_gemiddeld_aantal_aandelen 901` en `gewogen_gemiddeld_aantal_aandelen_verwaterd 905`.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- Underlying bedrijfsresultaat, eenmalige posten en segmentcijfers (keuze 1).
- Filings vóór boekjaar 2022: daar is het blok niet verplicht; zonder blok geen waarde. Boekjaar
  2021 kan wel uit de vergelijkende kolom van de filing over 2022 komen.
- Kwartalen: ESEF bevat alleen jaarverslagen.
- Automatisch hernormaliseren van bestaande rapportages zonder nieuwe import.
