# ESEF: gewogen gemiddeld aantal aandelen uit de EPS-toelichting

**Doel:** het gewogen gemiddeld aantal aandelen, gewoon en verwaterd, komt voor elke
ESEF-onderneming automatisch uit de import, zonder handwerk en zonder taal- of
ondernemingsspecifieke regel. **Aanleiding:** bij "Ahold tot een snapshot" is dit een van de twee
ontbrekende verplichte begrippen (V). ESEF tagt het aantal niet los, maar de EPS-toelichting
staat voor elke onderneming onder hetzelfde standaardelement,
`ifrs-full:DisclosureOfEarningsPerShareExplanatory`, als tekstblok met de HTML-tabel. Een
rekencontrole tegen getagde feiten wijst het juiste getal aan, ongeacht taal of rijlabel: de
nettowinst gedeeld door het aantal moet de getagde winst per aandeel geven. Dit is stap 3a van de
generieke aanvulling; stap 1 was [esef-getagde-begrippen](../.archive/esef-getagde-begrippen/spec.md).
**Sluit:** geen acceptatie-ID.
**Status:** opgesteld en dezelfde dag door Erwin goedgekeurd, met de aanbevelingen bij de keuzes
(keuze 3 na bespreking aangescherpt met de IFRS 33-ordening).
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
3. **Eén passende waarde, of twee geordend volgens IFRS 33; anders geen waarde.** Bij kleine
   verwatering (onder ongeveer 0,2–0,4%) zijn gewone en verwaterde EPS na afronding gelijk en
   passen beide aantallen bij beide. Het verwaterde aantal is volgens IFRS 33 nooit kleiner dan
   het gewone, want verwaterende aandelen tellen alleen mee als ze de EPS verlagen. Passen bij
   beide EPS precies dezelfde twee waarden, dan is de kleinste het gewone en de grootste het
   verwaterde aantal. Alternatief: alleen precies één passende waarde; dan blijft bij kleine
   verwatering alles ontbrekend. Aanbeveling: de IFRS 33-ordening; een onterechte waarde blijft
   uitgesloten.

## Resultaat

- `CATALOG_VERSION` is 7. `gewogen_gemiddeld_aantal_aandelen` heet "Gewogen gemiddeld aantal
  gewone aandelen" en `gewogen_gemiddeld_aantal_aandelen_verwaterd` staat er direct na: eenheid
  aantal, per boekjaar, bron D, verplichting V. De rij in
  [canonieke validatie §2](../../../project/aimm_canonical_validatie.md) en de docstring van
  `catalog.py` volgen.
- De ESEF-normalisatie leidt per boekjaar Y van een filing beide aantallen af uit het tekstblok
  `ifrs-full:DisclosureOfEarningsPerShareExplanatory` van die filing:
  - Kandidaten zijn alle getallen in tabelcellen van het blok, in beide schrijfwijzen (punt of
    komma als decimaalteken), elk met schaal 1, 10³ en 10⁶.
  - Een kandidaat n past bij Y als |NI/n − EPS| ≤ 0,5·10^(−d) + (NI/n)·(r_NI + r_n). NI is
    `ProfitLossAttributableToOwnersOfParent` over Y, EPS is `BasicEarningsLossPerShare`
    (gewoon) of `DilutedEarningsLossPerShare` (verwaterd) over Y, d het aantal decimalen van
    EPS, r_NI de relatieve afronding van NI volgens zijn `decimals` en r_n de relatieve afronding
    van het getal zoals het in de cel staat.
  - Past voor een EPS precies één kandidaat-waarde, dan wordt die een waarneming. Passen bij
    gewone en verwaterde EPS precies dezelfde twee waarden, dan wordt de kleinste het gewone en
    de grootste het verwaterde aantal. In alle andere gevallen geen waarneming (keuze 3).
- De bronverwijzing van zo'n waarneming noemt het blok, de celtekst, de schaal en de controle,
  bijvoorbeeld `… cel "901" × 10^6; 2264000000 / 901000000 = 2,513 ≈ BasicEarningsLossPerShare 2,51`.
- `REPORT_NORMALIZATION_VERSION` is 3. Een bestaande rapportage krijgt de waarden via een import
  die haar opnieuw ophaalt (bestaand gedrag, zoals in stap 1).
- Schermtekst: "Gewogen gemiddeld aantal aandelen (verwaterd)" voor het nieuwe begrip
  (`frontend/src/components/dossier-overview.tsx`).
- `scripts/verify-esef-live.sh` verwacht normalisatieversie 3, 25 begrippen voor 2025-12-28 en de
  twee waarden uit Meetbare acceptatie 1.

## Meetbare acceptatie

1. Normalisatie van het ESEF-bestand van Ahold met boekjaareinde 2025-12-28 geeft
   `gewogen_gemiddeld_aantal_aandelen` 901000000 en `…_verwaterd` 905000000 voor dat boekjaar, en
   930000000 en 933000000 voor boekjaar 2024 (einde 2024-12-29).
2. Een blok met Nederlandse schrijfwijze (`901,0` als aantal in miljoenen en `2.264` in een
   andere cel) geeft dezelfde waarde 901000000 als de Engelse schrijfwijze.
3. Zijn gewone en verwaterde EPS beide 2,51 en staan 901 en 903 (miljoen) in het blok, dan is het
   gewone aantal 901000000 en het verwaterde 903000000. Passen twee waarden bij slechts één
   van beide EPS, drie of meer waarden, of geen, dan ontstaat voor dat begrip en boekjaar geen
   waarneming. Ontbreekt NI of EPS, dan ook niet.
4. Een ontbrekend blok, een blok zonder tabel of met misvormde HTML geeft geen waarneming voor
   deze twee begrippen; de getagde waarnemingen van dezelfde filing worden gewoon gepubliceerd en
   de import geeft geen HTTP 500.
5. In de bevestiging van Ahold over 2025 is de status van beide begrippen `leidend`, en een nieuw
   snapshot neemt ze op met catalogusversie 7.

## Beoordeelbare acceptatie

- De bronverwijzing laat zonder uitleg zien uit welke cel het aantal komt en welke rekensom het
  bevestigt.

## Beschermde invarianten

- Een aantal uit een tekstblok wordt alleen een waarneming als het de rekencontrole doorstaat en
  eenduidig is volgens keuze 3; uitgangen zijn één waarneming of geen, en een verwaterd aantal is
  nooit kleiner dan het gewone van dezelfde filing en hetzelfde boekjaar.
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
- Filings vóór boekjaar 2022: daar is het blok niet verplicht; zonder blok geen waarde.
- Kwartalen: ESEF bevat alleen jaarverslagen.
- Automatisch hernormaliseren van bestaande rapportages zonder nieuwe import.
