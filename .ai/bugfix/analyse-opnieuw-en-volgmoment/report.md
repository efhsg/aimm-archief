# Analyse opnieuw opstellen en volgmoment na de opening

**Status:** open
**Methode met bron:** Geen rekenwerk. Het volgmoment is het eerste periodebericht na de cijfers waarop de analyse
rust (point-in-time). Het bestaande mechanisme met publicatietermijnen blijft staan.
**Doel:** Erwin bepaalt zelf wanneer de agent een nieuwe analyse opstelt, ook als er al analyses zijn. Het volgmoment
noemt het eerste bericht dat de analyse nog niet kent.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes) (geen knellende poorten),
[codestandaard](../../../.claude/rules/coding-standards.md), [testing.md](../../../.claude/rules/testing.md) en
[ui.md](../../../.claude/rules/ui.md). Hergebruik `start_met_peildatum`, `NoAnalysis` en `_volgmoment`. Geen nieuw
begrip, geen nieuwe bron. Ontwerp: [design.md](design.md).
**Vastgelegd:** 12 december 2026, [controle Lululemon ronde 4, M1](../../../artifacts/controle/LULU-2026-12-12/verslag-ronde4.md)
(lokaal) en Erwins melding van dezelfde dag.

## Symptoom

- **Analysepoort.** Na de deploy van run 509 wilde Erwin voor Lululemon een verse analyse op het nieuwe snapshot.
  "Eerste analyse opstellen" bestaat alleen zolang het aandeel geen analyse heeft. Hij moest alle analyses en
  snapshots verwijderen om de agent opnieuw te laten opstellen.
- **Volgmoment.** Analyse nr. 1 van Lululemon (`08e9bf6b`, snapshot `9ab3907d`) opent op 1 november 2026 uit het
  10-Q over Q3, maar het volgmoment noemt "2026-Q3-bericht · uiterlijk 31 dec 2026": het bericht waarop de analyse al
  rust. Bij Ahold (opening 30 september, koersdatum 8 december) klopt het wel: "2026-Q4-bericht".

## Oorzaak

- `start_met_peildatum` (`application/eerste_analyse.py:156-157`) weigert zonder vertrekpunt met "Dit aandeel heeft
  al een analyse"; de afronding (`:524-526`) weigert hetzelfde. De UI toont de knop alleen in `NoAnalysis`
  (`frontend/src/components/security-analyses.tsx:2101-2109`). De andere routes houden de aannames van een oudere
  analyse vast: "Nieuwe analyse" kopieert ze, "Aannames laten herzien" wijzigt alleen bij een nieuw feit.
- `_volgmoment` (`application/rapport_schema.py:1560`) kiest de vroegste periode waarvan de publicatietermijn
  (kwartaal +60, boekjaar +120 dagen) na de koersdatum ligt. Het kijkt niet naar de openingsdatum van de run. Q3 van
  Lululemon eindigt op 1 november; de termijn loopt tot 31 december, na de koersdatum van 11 december.

## Gewenst gedrag

1. **Analyse opnieuw opstellen.** Met analyses aanwezig kan Erwin de agent een nieuwe analyse laten opstellen op het
   nieuwste snapshot, zonder vertrekpunt, zoals de eerste. Eerdere analyses en snapshots blijven staan; niets wordt
   verwijderd of overschreven. Geeft dezelfde invoer een bestaande analyse, dan opent die met de bestaande melding
   "Geen nieuwe analyse: nr. … heeft dezelfde invoer en rekenversie". De twee weigeringen vervallen.
2. **Volgmoment na de opening.** `_volgmoment` slaat elke periode over die eindigt op of vóór de openingsdatum van
   de run (`openingsdatum.datum`; zonder kwartaalopening het boekjaareinde). Verder blijft de keuze gelijk.
3. **Wat Erwin daarna ziet:**
   - in het tabblad Analyse naast "Nieuwe analyse" en "Aannames laten herzien" de knop "Analyse opnieuw opstellen"
     (zie [design.md](design.md));
   - bij Lululemon nr. 1 als volgmoment "2026-Q4-bericht · uiterlijk 1 apr 2027" (Q4 eindigt 31 januari 2027).

## Acceptatie

- Tests, door bestaande tests in `test_eerste_analyse.py` en de tests van het rapportschema aan te passen of aan te
  vullen, per regel één normaal en één faalgeval:
  - **Regel 1:** een start zonder vertrekpunt bij een aandeel met een analyse maakt een opdracht op het nieuwste
    snapshot en een nieuwe run. Zonder snapshot blijft "Maak eerst een snapshot".
  - **Regel 2:** een run met opening 1 november 2026 en koersdatum 11 december 2026 (kalender Lululemon) geeft
    "2026-Q4-bericht · uiterlijk 1 apr 2027". Een run met opening op het boekjaareinde 1 februari 2026 en dezelfde
    koersdatum geeft het eerste bericht na 1 februari waarvan de termijn nog loopt, zoals nu.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- **Eigenaar, na de deploy op aimm-dev:** Lululemon → Analyse toont "Analyse opnieuw opstellen". Het rapport en de
  analyse van nr. 1 tonen het Q4-volgmoment. Geen live-proef: beide regels zijn deterministisch en de acceptatie-
  omgeving heeft geen agentlogin.

## Beschermde invarianten

- Bestaande analyses, snapshots en aanbevelingen veranderen niet.
- "Nieuwe analyse" en "Aannames laten herzien" werken als nu.
- Een start terwijl een opdracht loopt, gedraagt zich als nu.
- Een run met opening op een boekjaareinde krijgt hetzelfde volgmoment als nu.

## Buiten deze opdracht

- **Een verschenen bericht dat de opening niet draagt** (bijvoorbeeld een kwartaal met onbruikbare balans): het
  volgmoment kan dat bericht noemen. Eerst een geval dat een oordeel verandert.
- **Rapportageritme per bedrijf (halfjaar):** AIMM rekent elk bedrijf per kwartaal. Eerst NN Group als proefgeval.
- **Het rapport-PDF dat weigert bij lange staaflabels** (controle ronde 4, M2): een aparte bugfix.
