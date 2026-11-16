# Nulkwartalen: een ontbrekend kwartaal is nul als de jaarsom al sluit

**Doel:** een kwartaal zonder waarde telt automatisch als nul wanneer de andere kwartalen van
het boekjaar al optellen tot het getelde jaarcijfer en het begrip niet negatief kan zijn.
**Aanleiding:** bij de telling van Ahold op `aimm-dev` (16 november 2026) zijn 8 vereiste
combinaties van `betaald_dividend` niet bruikbaar. Ahold betaalt alleen in Q2 en Q3 dividend;
EODHD geeft voor Q1 en Q4 geen waarde in plaats van nul. Daardoor geldt de jaarsom van
`esef-leidend-3` niet, en blijven ook Q2 en Q3 `één bron`, terwijl ze exact sluiten op het
ESEF-jaar: 573 + 464 = 1.037 mln (2024) en 611 + 459 = 1.070 mln (2025).
**Sluit:** geen acceptatie-ID.
**Status:** opgesteld op 16 november 2026 en dezelfde dag door Erwin goedgekeurd, met de
aanbevelingen bij de keuzes; daarmee ook toestemming voor de ene betaalde EODHD-request van de
acceptatietest. Na de specreview (NK-01 deels, NK-02 afgewezen) is het grensgeval van de marge
toegevoegd.
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes (goedgekeurd)

1. **Alleen voor begrippen met teken `niet-negatief`.** Dan kunnen twee ontbrekende kwartalen
   geen tegengestelde waarden verbergen: sluit de som van de aanwezige kwartalen, dan is elk
   ontbrekend kwartaal hoogstens de marge, en dus nul binnen de afronding. Bij een vrij teken
   zou "som nul" ook +x en −x kunnen zijn. Alternatief: ook vrije begrippen als precies één
   kwartaal ontbreekt; dat raakt in Ahold geen enkel geval. Aanbeveling: alleen
   `niet-negatief`.
2. **Een afgeleide nul krijgt in het snapshot een eigen herkomst `afgeleid`.** De bronnen zijn
   het jaaranker en de aanwezige EODHD-kwartalen, zodat zichtbaar blijft waaruit de nul volgt.
   Alternatief: herkomst `bevestigd` met dezelfde bronnen; dan lijkt de nul een gemelde waarde.
   Aanbeveling: `afgeleid`. Snapshots staan als JSON opgeslagen, dus geen migratie.
3. **De acceptatietest gebruikt één betaalde EODHD-request** (`verify-f2.9-live.sh`), zoals bij
   de kwartaalspec. Alternatief: alleen tests met vaste invoer; dan toetst niets de echte
   dividendsleutels van EODHD. Aanbeveling: de ene request.

## Resultaat

- Bronregel `esef-leidend-4` (`SOURCE_RULE`) breidt de jaarsom van `esef-leidend-3` uit. Voor
  een begrip met kwartalen en teken `niet-negatief`, in een afgesloten boekjaar, geldt:
  - het boekjaar heeft een jaarwaarde die volgens `esef-leidend-3` als jaaranker telt (een
    ESEF- of documentwaarde, of een keuze voor zo'n waarde, zonder controleblokkade);
  - elk kwartaal heeft óf alleen een bruikbare EODHD-waarde, óf helemaal geen waarde: geen
    keuze, geen tweede bron en geen conflict. Minstens één kwartaal heeft geen waarde;
  - de som van de aanwezige EODHD-waarden ligt binnen de marge van het jaaranker. De marge is
    die van `esef-leidend-3`, met alleen de aanwezige kwartalen. Zonder aanwezige kwartalen is
    de som nul.
  Dan zijn de aanwezige kwartalen `leidend`, en is elk kwartaal zonder waarde `afgeleid` met
  waarde nul. Beide tellen in een nieuw snapshot. De melding noemt het jaaranker, de som van de
  aanwezige kwartalen, het verschil en de marge, en zegt dat de ontbrekende kwartalen daaruit
  nul volgen.
- In alle andere gevallen blijft het gedrag van `esef-leidend-3`. Een actuele keuze gaat altijd
  voor. Twee gelijke waarden onder de aanwezige kwartalen blokkeren niet: nul is de verwachte
  waarde voor de ontbrekende.
- Een nieuw snapshot neemt een afgeleide nul op met herkomst `afgeleid` (keuze 2) en als bronnen
  het jaaranker en de aanwezige EODHD-kwartalen. Een bestaand snapshot houdt zijn bronregel en
  inhoud.
- De kwartaalcontrole R3 telt een afgeleide nul mee als nul.
- Het scherm Bevestiging toont een afgeleide nul als zodanig, met de melding; `aimm bevestiging`
  ook.
- De eigenaar van de bronregel beschrijft `esef-leidend-4`: besluit 9 in de
  [canonieke validatie](../../../../project/aimm_canonical_validatie.md) en de alinea over
  automatisch tellen in [MVP](../../../../project/aimm_mvp.md).
- `scripts/verify-f2.9-live.sh` verwacht de uitkomst van Meetbare acceptatie 1 voor Ahold.

## Meetbare acceptatie

1. Betaald dividend 2025 met ESEF-jaar 1070000000 (decimals −6), EODHD Q2 611000000 en Q3
   459000000, en geen waarde voor Q1 en Q4: Q2 en Q3 zijn `leidend`, Q1 en Q4 zijn `afgeleid`
   met waarde 0, en alle vier tellen in een nieuw snapshot (marge 1,5 mln, verschil 0).
2. Hetzelfde met Q3 460500000: verschil 1,5 mln, gelijk aan de marge; dezelfde uitkomst als 1.
   Met Q3 462000000: verschil 3 mln, buiten de marge. Q2 en Q3 blijven `één bron`, Q1 en Q4
   blijven `ontbrekend`.
3. Een begrip met teken `vrij` (zoals `mutatie_werkkapitaal`) met een ontbrekend kwartaal: geen
   afgeleide nul.
4. Een kwartaal met een keuze of een documentwaarde, of een jaaranker met alleen een
   EODHD-waarde: geen afgeleide nul, en het gedrag van `esef-leidend-3`.
5. Een ESEF-jaar 0 zonder kwartaalwaarden: alle vier kwartalen `afgeleid` met waarde 0.
6. Een nieuw snapshot slaat bronregel `esef-leidend-4` op, en een afgeleide nul met herkomst
   `afgeleid` en haar bronnen. Een snapshot van vóór de wijziging houdt bronregel en inhoud.
7. Bij Ahold (live) zijn `betaald_dividend` 2024-Q1 tot en met 2025-Q4 alle acht bruikbaar.

## Beoordeelbare acceptatie

- Op het scherm Bevestiging is zonder uitleg duidelijk dat een afgeleide nul niet gemeld is,
  maar volgt uit het jaar en de andere kwartalen.

## Beschermde invarianten

- Een kwartaal zonder waarde telt alleen als nul wanneer het begrip niet negatief kan zijn en de
  aanwezige kwartalen van een afgesloten boekjaar binnen de marge optellen tot een jaaranker dat
  niet alleen uit EODHD komt. Uitgangen: `afgeleid` met waarde nul, of het gedrag van
  `esef-leidend-3`.
- Een snapshot verandert nooit; een actuele keuze gaat altijd voor op automatisch tellen.
- Bevestiging en snapshot eindigen bij elke opgeslagen waarde met een resultaat, nooit met een
  uitzondering.
- Geen migratie en geen nieuwe dependency.

## Acceptatietest eigenaar

1. Draai `sh scripts/verify-f2.9-live.sh` op de branchcode; `EODHD_API_KEY` komt uit de bestaande
   omgeving. Verwacht: exit 0, en in de uitvoer regels `REGEL` voor `betaald_dividend` 2025-Q1
   en 2025-Q4 met status `afgeleid` en `bruikbaar`, en voor 2025-Q2 en 2025-Q3 met status
   `leidend` en `bruikbaar`.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- Een expliciete nul van EODHD in een kwartaal (zoals capex 2025 Q2 en Q4) als halfjaarcijfer
  herkennen.
- Jaren met alleen een EODHD-waarde een anker geven via een ESEF-tag (afschrijvingen,
  mutatie werkkapitaal, inkoop eigen aandelen).
- Afgeleide nullen voor begrippen met een vrij teken.
