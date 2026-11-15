# Bronregel: herpresentatie en EODHD alleen tellen automatisch

**Doel:** een snapshot van een echt aandeel vraagt geen handwerk voor gegevens die een
gestructureerde bron eenduidig levert. **Aanleiding:** bij "Ahold tot een snapshot" vroeg
`aimm-dev` 35 handmatige keuzes. Er waren 5 herpresentaties binnen ESEF: een cijfer uit het eigen
jaarverslag en een aangepast vergelijkend cijfer in het jaarverslag erna (omzet en brutomarge
2023, drie balansposten op 2023-01-01). Daarnaast stonden 30 jaarwaarden alleen in EODHD (5
begrippen × 6 boekjaren). Bronregel `esef-leidend-1` maakt van het eerste een conflict en laat
het tweede pas na een keuze tellen (`backend/src/aimm/evidence/completeness.py`, `_confirmation`
en `snapshot_values`). Erwin besloot op 15 november 2026 dat beide automatisch tellen.
**Sluit:** geen acceptatie-ID.
**Status:** opgesteld en dezelfde dag door Erwin goedgekeurd, met de aanbevelingen bij de
keuzes; daarmee ook toestemming voor de ene betaalde EODHD-request van de live-proef. Na R3-F1
in run 151 gecorrigeerd: twee filings met hetzelfde periode-einde komen niet voor, want
`reports()` houdt er één over.
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes (goedgekeurd)

1. **Bij een herpresentatie telt de filing over de laatste verslagperiode.** Verschillen ESEF-
   waarden voor dezelfde combinatie alleen tussen filings, dan telt de waarde van de filing met
   het laatste periode-einde (`ReportReference.period_end`). Die waarde is vergelijkbaar met de
   latere jaren, omdat de onderneming haar zelf heeft aangepast. Een melding noemt beide filings
   en hun waarden. Alternatief: het conflict houden; dan blijft elke herpresentatie handwerk.
   Aanbeveling: de laatste filing.
2. **EODHD alleen telt automatisch, maar alleen voor jaarwaarden.** Een EODHD-waarde zonder
   ESEF- en documentwaarde telt bij een boekjaar (stroom) of op het einde van een boekjaar (stand).
   Kwartalen niet: de [canonieke validatie](../../../../project/aimm_canonical_validatie.md#boekjaren-en-verslagperioden)
   vond daar verschoven en dubbele waarden. Alternatief: ook kwartalen. Aanbeveling: alleen
   jaarwaarden.
3. **De status blijft `leidend`, met bronneutrale tekst.** "Leidend" betekent voortaan: één
   bronsoort, telt automatisch zonder keuze. Teksten die nu "ESEF telt automatisch" zeggen,
   noemen de bron uit de waarde. Zo blijven API-enum en schermlogica gelijk. Alternatief: een
   nieuwe status voor EODHD alleen; dat raakt API, OpenAPI-typen en elk scherm met statussen.
   Aanbeveling: `leidend` houden.

## Resultaat

- De bronregel heet `esef-leidend-2` (`SOURCE_RULE`). Een nieuw snapshot slaat die versie op.
  Een bestaand snapshot verandert niet en toont zijn eigen versie, ook in het scherm Snapshots.
- Herpresentatie (keuze 1): zonder afwijkende documentwaarde is de status `leidend`, of
  `bevestigd` als een andere bronsoort dezelfde waarde geeft als de getelde filing. De melding
  noemt elke filing met haar waarde en welke telt. Een controleblokkade geldt alleen als de
  controle van de getelde filing faalt.
- Blijft een conflict: een documentwaarde die afwijkt van de getelde waarde. Per periode-einde
  telt de bestaande selectie van `reports()`: de laatst geregistreerde filing.
- EODHD alleen (keuze 2): bij een boekjaar is de status `leidend` en telt de waarde in een nieuw
  snapshot, met herkomst EODHD. Bij een kwartaal blijft het `één bron`.
- Teksten in CLI (`aimm bevestiging`) en scherm Bevestiging noemen bij `leidend` de bron uit de
  waarde (keuze 3).
- De eigenaar van de bronregel beschrijft `esef-leidend-2`: besluit 9 in
  [canonieke validatie](../../../../project/aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur)
  en de alinea over automatisch tellen in [MVP](../../../../project/aimm_mvp.md#minimale-datadekking-en-handmatige-aanvullingen).
- `scripts/verify-f2.9-live.sh` verwacht de uitkomsten van `esef-leidend-2`.

## Meetbare acceptatie

1. Boekjaar 2023 met ESEF-omzet 88649000000 uit een filing met periode-einde 2023-12-31 en
   88734000000 uit een filing met periode-einde 2024-12-29, zonder andere bron: status `leidend`,
   88734000000 telt in een nieuw snapshot, en de melding noemt beide filings. Met een
   EODHD-waarde van 88734000000 erbij is de status `bevestigd`.
2. Dezelfde herpresentatie met een actieve documentwaarde die afwijkt van 88734000000 geeft
   `conflict`.
3. Faalt de omzetcontrole alleen bij de oudere filing, dan telt de waarde; faalt ze bij de
   getelde filing, dan is de combinatie geblokkeerd.
4. Een EODHD-stroom bij een boekjaar en een EODHD-stand op een boekjaareinde, zonder ESEF en
   document: status `leidend`, en beide tellen in een nieuw snapshot met herkomst EODHD. Een
   EODHD-stroom bij een kwartaal blijft `één bron` en telt niet zonder keuze.
5. Een nieuw snapshot slaat bronregel `esef-leidend-2` op; een snapshot dat vóór de wijziging is
   gemaakt, houdt zijn inhoud en zijn bronregel `esef-leidend-1`.

## Beoordeelbare acceptatie

- Een melding over een herpresentatie maakt zonder uitleg duidelijk welke filing telt en waarom.

## Beschermde invarianten

- Een snapshot verandert nooit; alleen een nieuw snapshot volgt de nieuwe regel.
- Een actuele keuze gaat altijd voor op automatisch tellen.
- Een waarde telt alleen automatisch als geen actieve documentwaarde ervan afwijkt.
- Geen migratie en geen nieuwe dependency.

## Acceptatietest eigenaar

1. Draai `sh scripts/verify-f2.9-live.sh` op de branchcode; `EODHD_API_KEY` komt uit de bestaande
   omgeving. Verwacht: exit 0. In het detail van een snapshot dat de proef maakt, staat een regel
   die begint met `Bronregel esef-leidend-2;` en een regel die begint met
   `WAARDE afschrijvingen_amortisatie 2024` en `bronnen=eodhd` bevat.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- Automatisch tellen van kwartaalwaarden uit EODHD (keuze 2).
- Begrippen die alleen in het jaarverslag staan; die volgen na opdracht 5.
- Bestaande snapshots herberekenen.
