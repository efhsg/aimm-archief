# Kwartalen: voorstel in de kalender en tellen via de jaarsom

**Doel:** kwartaalcijfers van afgesloten boekjaren tellen zonder handwerk, en de eis vraagt
alleen kwartalen die een bron kan bewijzen. **Aanleiding:** bij "Ahold tot een snapshot" heeft
de boekjaarkalender op `aimm-dev` geen enkele kwartaalperiode (kalendertekort: 0 van 8), dus telt
geen enkel begrip per kwartaal. Kwartalen met de hand vastleggen en daarna elke EODHD-kwartaalwaarde
kiezen (één bron) kost ongeveer 100 keuzes. De EODHD-kwartaalstromen van Ahold tellen op tot het
ESEF-jaarcijfer (netto-omzet 2025: 23.276 + 23.092 + 22.494 + 23.490 = 92.352), en dat bewijst
ze. Kwartalen van het lopende boekjaar en tussentijdse balansstanden zijn niet te bewijzen; Erwin
besloot op 15 november 2026 die niet meer te eisen.
**Sluit:** geen acceptatie-ID.
**Status:** opgesteld op 15 november 2026, na de specreview (KWA-01 tot en met KWA-07) bijgewerkt
en op 16 november door Erwin goedgekeurd, met de aanbevelingen bij de keuzes; daarmee ook
toestemming voor de ene betaalde EODHD-request van de acceptatietest. Na R1-F1 tot en met
R4-F1 in run 156 gecorrigeerd: de jaarsom geldt alleen als elk kwartaal alleen een
EODHD-waarde heeft. Zonder die eis vond elke review een volgende combinatie met een keuze of
documentwaarde. Een marge die niet te berekenen is, geeft geen uitzondering meer (R2-F2).
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes (goedgekeurd)

1. **De kalender stelt kwartalen voor uit het bevestigde boekjaar.** Begint het boekjaar op de
   eerste en eindigt het op de laatste dag van een maand, dan zijn het kwartalen van drie
   maanden. Anders (een boekjaar van 52 of 53 weken) zijn Q1–Q3 elk 13 weken vanaf het begin en
   is Q4 de rest (13 of 14 weken). Bij Ahold klopt dat met de werkelijke einddatums die EODHD
   tot medio 2023 in `filing_date` gaf (Q1 2022 eindigde op 2022-04-03, 13 weken na
   2022-01-03). Erwin bevestigt de voorstellen, zoals nu de boekjaren. Alternatief: kwartalen
   met de hand invoeren. Aanbeveling: het voorstel.
2. **Tussentijdse balansstanden (einde Q1–Q3) zijn geen eis meer.** Alleen de stand op het
   boekjaareinde blijft verplicht; die is ook het einde van Q4. Een tussentijdse stand heeft geen
   jaarcijfer om tegen te rekenen. Alternatief: blijven eisen; dan blijven ongeveer 54 keuzes per
   dossier. Aanbeveling: niet meer eisen; opdracht 5 kan dit herzien als een methode het vraagt.
3. **De jaarsom geldt met een afrondingsmarge.** De vier kwartalen tellen op tot het getelde
   jaarcijfer binnen de som van de halve afrondingseenheden van de vijf getallen, zoals de
   bestaande controle omzet − kostprijs − brutomarge (1,5 mln voor drie termen). Dat geldt ook
   voor de bestaande kwartaalcontrole R3, die nu geen marge kent. Een verschil precies gelijk aan
   de marge sluit aan. Alternatief: exact; dan faalt
   Ahold-omzet 2024 (89.357 tegenover 89.356). Aanbeveling: de marge.
4. **De acceptatietest gebruikt één betaalde EODHD-request** (`verify-f2.9-live.sh`), zoals bij
   de bronregel. Alternatief: alleen fixtures; dan toetst niets de echte kwartaalsleutels.
   Aanbeveling: de ene request.
5. **Erwin aanvaardt het restrisico van de jaarsom (KWA-01).** Een sluitende jaarsom bewijst het
   totaal, niet elk kwartaal: twee tegengestelde fouten of twee verwisselde kwartalen binnen
   hetzelfde boekjaar blijven onopgemerkt. De spec beperkt dat risico: het jaaranker moet een
   ESEF- of documentwaarde zijn, of een keuze voor zo'n waarde, en vier kwartalen met twee gelijke
   waarden in hetzelfde boekjaar tellen niet automatisch. De melding zegt dat de jaarsom het
   totaal bewijst. Alternatief: onafhankelijk bewijs per kwartaal (een kwartaalbericht); dat is
   documentwerk en blijft dan ongeveer 100 keuzes. Aanbeveling: het restrisico aanvaarden met
   deze beperkingen.

## Resultaat

- `CATALOG_VERSION` is 8. Begrippen die nu "5 afgesloten boekjaren en 8 afgesloten kwartalen"
  vragen, vragen 5 afgesloten boekjaren en de kwartalen van de laatste 2 afgesloten boekjaren.
  Begrippen die nu "jaar- en kwartaalultimo" vragen, vragen alleen het einde van 5 afgesloten
  boekjaren (keuze 2); een eis op de peildatum blijft staan, zoals bij `aandelen_uitstaand`. Een kwartaal van het lopende boekjaar is niet vereist; een waarde ervan
  blijft zichtbaar. De periodekoppen en -kolommen in
  [canonieke validatie §2](../../../../project/aimm_canonical_validatie.md) en de docstring van
  `catalog.py` volgen.
- Kalender: voor elk bevestigd boekjaar toont het scherm Kalender
  (`frontend/src/components/fiscal-calendar.tsx`) de voorgestelde kwartalen volgens keuze 1 die
  nog niet in de kalender staan, met label `<boekjaarlabel>-Q1` tot en met `-Q4`. Een voorstel
  dat overlapt met een bestaand kwartaal, verschijnt niet. Na een onderbroken of gedeeltelijke
  bevestiging blijven de ontbrekende kwartalen dus bevestigbaar. Bevestigen werkt per periode,
  zoals bij de boekjaarvoorstellen; de bron noemt het voorstel en de regel. De EODHD-sleutel
  blijft leeg, zodat de bestaande afgeleide koppeling (sleutel binnen 7 dagen van het
  periode-einde) geldt.
- Kwartaalbevestiging gaat via de beveiligde kalenderroute, met dezelfde toegang (sleutel,
  cookie en Origin) en dezelfde afwijzingen als bij een boekjaar: een verouderd voorstel of een
  overlap geeft 409, een ongeldige periode 422, en in beide gevallen wordt niets opgeslagen.
- Bronregel `esef-leidend-3` (`SOURCE_RULE`): een kwartaalstroom met alleen een EODHD-waarde
  in een afgesloten boekjaar is `leidend` en telt in een nieuw snapshot, als
  - het boekjaar een jaarwaarde heeft die in een nieuw snapshot telt volgens de bestaande regels
    (inclusief nul, teken en controleblokkades), met een ESEF- of documentwaarde of een keuze voor zo'n waarde (keuze 5),
    en
  - elk van de vier kwartalen van dat boekjaar alleen een bruikbare EODHD-waarde heeft: geen
    actuele of bewaarde keuze, geen tweede bron en geen conflict. Heeft één kwartaal meer, dan
    blijven alle vier zoals ze waren. Onder die vier zijn geen twee waarden gelijk, en
  - de som van die vier EODHD-waarden binnen de marge van keuze 3 ligt van die jaarwaarde.
  De melding noemt de som, de jaarwaarde en het verschil, en zegt dat de jaarsom het totaal
  bewijst.
- De marge is de som van de halve afrondingseenheden van de vijf getallen: voor een ESEF-waarde
  0,5·10^(−decimals), voor een ESEF-waarde zonder `decimals` nul, voor een EODHD-waarde 0,5·10⁶,
  en voor een document- of handmatige waarde nul (geen bekende precisie, dus exact). Is een
  marge niet te berekenen (bijvoorbeeld `decimals` −1000001), dan geldt de jaarsom niet en
  geeft R3 een conflict met reden, zoals `gross_profit_checks`; nooit een uitzondering. In alle
  andere gevallen blijft een kwartaal met één bron `één bron`. Een bestaand snapshot houdt zijn
  bronregel.
- De kwartaalcontrole R3 (`_quarter_conflicts`) gebruikt dezelfde marge.
- De eigenaar van de bronregel beschrijft `esef-leidend-3`: besluit 9 in de canonieke validatie
  en de alinea over automatisch tellen in [MVP](../../../../project/aimm_mvp.md).
- `scripts/verify-f2.9-live.sh` bevestigt de kwartaalvoorstellen en verwacht de uitkomsten van
  Meetbare acceptatie 3 en 4.

## Meetbare acceptatie

1. Boekjaar 2025 (2024-12-30 t/m 2025-12-28) krijgt de voorstellen 2025-Q1 2024-12-30 t/m
   2025-03-30, Q2 2025-03-31 t/m 06-29, Q3 06-30 t/m 09-28 en Q4 09-29 t/m 12-28. Boekjaar
   2019-12-30 t/m 2021-01-03 krijgt een Q4 van 98 dagen (2020-09-28 t/m 2021-01-03). Boekjaar
   2025-01-01 t/m 2025-12-31 krijgt de kalenderkwartalen.
2. Na bevestiging koppelt de EODHD-kwartaalsleutel 2025-03-31 aan 2025-Q1 en 2025-12-31 aan
   2025-Q4.
3. Netto-omzet 2025 met ESEF-jaarwaarde 92352000000 (decimals −6) en EODHD-kwartalen
   23276000000, 23092000000, 22494000000 en 23490000000: alle vier `leidend` en ze tellen in een
   nieuw snapshot. Netto-omzet 2024 met jaar 89356000000 en kwartalen die optellen tot
   89357000000: ook `leidend` (verschil 1 mln, marge 2,5 mln).
4. Operationele kasstroom 2025 met jaar 6989000000 en kwartalen die optellen tot 6985000000:
   de kwartalen blijven `één bron` (verschil 4 mln). Ontbreekt één kwartaal of heeft het
   boekjaar geen getelde waarde, dan ook.
5. Bij peildatum 2026-11-15, met bevestigde boekjaren 2024 en 2025 en hun kwartalen, noemt de
   bevestiging geen kalendertekort over kwartalen; het tekort aan boekjaren (2 van 5) blijft
   zichtbaar. 2026-Q1 is niet vereist. Voorraden vragen alleen de boekjaareinden;
   `aandelen_uitstaand` vraagt daarnaast nog de peildatum.
6. R3: kiest de eigenaar vier kwartalen die binnen de marge optellen tot het jaar, dan geen
   conflict; daarbuiten wel.
7. Een nieuw snapshot slaat bronregel `esef-leidend-3` en catalogusversie 8 op; een snapshot van
   vóór de wijziging houdt zijn bronregel, catalogusversie en inhoud.
8. Een jaaranker met alleen een EODHD-waarde, of vier kwartalen waarvan er twee gelijk zijn,
   laat de kwartalen `één bron`. Een jaaranker met een controleblokkade ook. Netto-omzet 2025
   uit MA3 met daarnaast een keuze of een documentwaarde voor 2025-Q1: Q2–Q4 blijven
   `één bron`.
9. Staat 2025-Q1 al in de kalender, dan toont het scherm alleen de voorstellen Q2–Q4 voor 2025.
   Een kwartaalvoorstel dat na het tonen verouderd is (een overlappend kwartaal is intussen
   vastgelegd), geeft 409 en slaat niets op.

## Beoordeelbare acceptatie

- Op het scherm Kalender is zonder uitleg duidelijk dat de kwartalen een voorstel zijn en volgens
  welke regel ze zijn afgeleid.

## Beschermde invarianten

- Een kwartaalwaarde met één bron telt alleen automatisch als elk van de vier kwartalen van een
  afgesloten boekjaar alleen een EODHD-waarde heeft en die vier binnen de marge optellen tot een
  jaarwaarde die telt en niet alleen uit EODHD komt; uitgangen zijn `leidend` of `één bron`.
- Bevestiging en snapshot eindigen bij elke opgeslagen waarde met een resultaat, nooit met een
  uitzondering.
- Een kwartaal komt alleen in de kalender na bevestiging door de eigenaar.
- Een snapshot verandert nooit; een actuele keuze gaat altijd voor op automatisch tellen.
- Geen migratie en geen nieuwe dependency.

## Acceptatietest eigenaar

1. Draai `sh scripts/verify-f2.9-live.sh` op de branchcode; `EODHD_API_KEY` komt uit de bestaande
   omgeving. Verwacht: exit 0, en in de uitvoer regels `REGEL` voor `netto_omzet` 2025-Q1 tot en
   met 2025-Q4 met status `leidend` en `bruikbaar`, en een regel `RESTEREND kalendertekorten`
   zonder tekort aan kwartalen.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- Kwartalen van het lopende boekjaar bewijzen of automatisch tellen.
- Tussentijdse balansstanden bewijzen.
- Kwartaalwaarden uit kwartaalberichten (documenten).
