# Mutatie werkkapitaal uit ESEF

**Doel:** de mutatie werkkapitaal komt uit ESEF, als verschil van twee standaardtags, zodat het
jaar een ESEF-anker heeft en de kwartalen via de jaarsom tellen. **Aanleiding:** bij Ahold op
`aimm-dev` (16 november 2026) telt `mutatie_werkkapitaal` alleen via EODHD (2025: 164 mln) en
blijven de 8 kwartalen van 2024–2025 `één bron`, omdat de jaarsom een ESEF- of documentanker
vraagt. De mapping laat het begrip bewust weg ("alleen de onderdelen zijn getagd",
`backend/src/aimm/evidence/normalization.py`), maar Ahold tagt ook
`ifrs-full:CashFlowsFromUsedInOperations` en
`ifrs-full:CashFlowsFromUsedInOperationsBeforeChangesInWorkingCapital`. Hun verschil is de
mutatie werkkapitaal: 2025 7.488 − 7.325 = 163 mln (EODHD 164), 2024 6.693 − 6.703 = −10 mln
(EODHD −10).
**Sluit:** geen acceptatie-ID.
**Status:** opgesteld op 16 november 2026 en dezelfde dag door Erwin goedgekeurd, met de
aanbevelingen bij de keuzes; daarmee ook toestemming voor de ene betaalde EODHD-request van de
acceptatietest.
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes (goedgekeurd)

1. **Inkoop eigen aandelen blijft ongemapt.** De catalogus vraagt netto inkoop (inkoop min
   uitgifte); ESEF geeft bij Ahold alleen de bruto betaling
   (`PaymentsToAcquireOrRedeemEntitysShares`, 2025: 1.008 mln) en geen uitgiftepost. Een
   ontbrekende uitgifte is geen bewezen nul. Alternatief: de bruto betaling mappen; dan telt bij
   een onderneming die aandelen uitgeeft zonder die te taggen een te hoge inkoop, zonder melding.
   Aanbeveling: ongemapt laten.
2. **Afschrijvingen blijven ongemapt.** ESEF tagt bij Ahold alleen afschrijvingen inclusief
   bijzondere waardeverminderingen (2025: 3.733 mln tegenover 3.586 mln bij EODHD). Dat is een
   ander begrip. Alternatief: de waarde uit de toelichting halen; dat vraagt tabelherkenning
   (fase 5). Aanbeveling: ongemapt laten.
3. **De acceptatietest gebruikt één betaalde EODHD-request** (`verify-f2.9-live.sh`), zoals bij
   de kwartaalspecs: alleen een echte run bewijst dat de jaarsom de kwartalen nu laat tellen.
   Aanbeveling: de ene request.

## Resultaat

- De mapping `IFRS_ESEF` kent een combinatie `verschil`: de waarde van het eerste concept min
  die van het tweede, alleen als beide concepten voor dezelfde periode en valuta getagd zijn.
  Ontbreekt een van beide, dan levert de mapping niets voor die periode.
- `mutatie_werkkapitaal` = `ifrs-full:CashFlowsFromUsedInOperations` −
  `ifrs-full:CashFlowsFromUsedInOperationsBeforeChangesInWorkingCapital`, als stroom. De
  afronding van het verschil is de som van de halve afrondingseenheden van beide concepten.
- De toelichting boven de mapping noemt `mutatie_werkkapitaal` niet meer als bewust ongemapt.
- `scripts/verify-f2.9-live.sh` toont voor Ahold de regels `REGEL mutatie_werkkapitaal` 2025-Q1
  tot en met 2025-Q4.
- `REPORT_NORMALIZATION_VERSION` wordt verhoogd; een bestaande levering wordt pas bij een
  nieuwe import opnieuw genormaliseerd, zoals nu.

## Meetbare acceptatie

1. Een ESEF-levering met `CashFlowsFromUsedInOperations` 7488000000 en
   `CashFlowsFromUsedInOperationsBeforeChangesInWorkingCapital` 7325000000 (beide decimals −6)
   voor 2025 levert `mutatie_werkkapitaal` 163000000 op; met 6693000000 en 6703000000 voor 2024
   −10000000.
2. Ontbreekt een van beide concepten voor een periode, dan levert de levering voor die periode
   geen `mutatie_werkkapitaal`.
3. Met EODHD-jaar 164000000 naast ESEF 163000000 is `mutatie_werkkapitaal` 2025 `leidend` met de
   ESEF-waarde en een informatieve EODHD-melding, en tellen de EODHD-kwartalen (−466, −29, −286
   en 945 mln, som 164) via de jaarsom (verschil 1 mln, binnen de marge).

## Beoordeelbare acceptatie

- De mapping laat zonder uitleg zien dat de waarde een verschil van twee tags is.

## Beschermde invarianten

- Een ESEF-waarde voor `mutatie_werkkapitaal` bestaat alleen als beide concepten voor die periode
  getagd zijn; uitgangen: het verschil, of geen waarde.
- Een snapshot verandert nooit.
- Geen migratie en geen nieuwe dependency.

## Acceptatietest eigenaar

1. Draai `sh scripts/verify-f2.9-live.sh` op de branchcode; `EODHD_API_KEY` komt uit de bestaande
   omgeving. Verwacht: exit 0, en regels `REGEL` voor `mutatie_werkkapitaal` 2025-Q1 tot en met
   2025-Q4 met status `leidend` en `bruikbaar`.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- Inkoop eigen aandelen en afschrijvingen uit ESEF (keuzes 1 en 2).
