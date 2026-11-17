# Jaarsom over gemengde kwartalen (esef-leidend-6)

**Doel:** kwartalen tellen automatisch als de beste waarde per kwartaal samen op het jaar sluit,
ook als die waarden uit verschillende bronnen komen. Een document dat een afwijkende
EODHD-waarde tegenspreekt, beslist dan zonder keuze van de gebruiker.
**Aanleiding:** na "Rapporten zoeken" staan bij Ahold op `aimm-dev` (17 november 2026) negen
kwartalen open die de bronnen samen wel bewijzen:
- capex 2025: Q1 609 (alleen EODHD), Q2 618 (document; EODHD 0), Q3 578 (bevestigd), Q4 759
  (document; EODHD 0). Som 2.564 = het ESEF-jaar;
- afschrijvingen 2025: document 929, 889, 885 (bevestigd) en 882; som 3.585 tegen het
  EODHD-jaar 3.586. De EODHD-kwartalen tellen op tot 3.638;
- afschrijvingen 2024: 860 (bevestigd), 878 (document), 856 (alleen EODHD) en 883 (document);
  som 3.477 tegen het EODHD-jaar 3.478.
`esef-leidend-5` mist dit: daar moet elk kwartaal een documentwaarde hebben (of geen waarde) en
moet het jaar uit ESEF of een document komen.
**Sluit:** geen acceptatie-ID.
**Status:** opgesteld op 17 november 2026 en dezelfde dag door Erwin goedgekeurd, met de
aanbeveling bij de keuze; daarmee ook toestemming voor de ene betaalde EODHD-request van de
live-proef. Bouwen na de nazorg van rapporten zoeken (zelfde live-script).
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes (goedgekeurd)

1. **Een leidend EODHD-jaar mag het anker zijn, mits minstens één kwartaal uit een document komt.**
   Zonder document zou EODHD zichzelf bevestigen; `esef-leidend-3` en `-4` sluiten dat terecht
   uit. Met een document is de jaarsom een controle door een tweede bron. Alternatief: alleen een
   ESEF- of documentjaar als anker; dan blijven de zes kwartalen van afschrijvingen open.
   Aanbeveling: het EODHD-jaar toestaan met deze voorwaarde.

## Resultaat

- **Bronregel `esef-leidend-6`** in `with_annual_sum` (`completeness.py`), na `esef-leidend-5`.
  Voor een kwartaalstroom in een boekjaar dat vóór de peildatum eindigt, zonder actuele of
  bewaarde keuze voor een van de vier kwartalen:
  - per kwartaal de beste waarde: `bevestigd`; anders één documentwaarde (meer documentwaarden
    tellen als één als ze gelijk zijn); anders één bruikbare EODHD-waarde. Een kwartaal zonder
    zo'n waarde laat de regel niet gelden;
  - minstens één van de vier beste waarden komt uit een document;
  - het jaaranker is de jaarwaarde die in een nieuw snapshot telt: ESEF, document of een
    `leidend` EODHD-jaar;
  - de som van de vier ligt binnen de marge: de afronding van het jaar plus die van elke
    kwartaalwaarde (`source_rounding`), zoals bij `esef-leidend-5`.
  Geldt dit, dan zijn alle vier kwartalen bruikbaar: een `bevestigd` kwartaal blijft
  `bevestigd`, de andere worden `leidend` met de beste waarde vooraan. Een afwijkende
  EODHD-waarde is dan informatief, zoals onder `esef-leidend-2`. In alle andere gevallen blijft
  alles zoals het was, ook een conflict dat een keuze vraagt.
- De melding noemt de som, het jaar, het verschil, de marge en per kwartaal de bron.
- `SOURCE_RULE` wordt `esef-leidend-6`; `CATALOG_VERSION` gaat naar 10. Het MVP (minimale
  datadekking) noemt de regel.
- `scripts/verify-rapporten-zoeken-live.sh` controleert na de figure-runs ook dat
  `capex_totaal` 2025-Q1 tot en met -Q4 en `afschrijvingen_amortisatie` 2025-Q1 tot en met -Q4
  bruikbaar zijn.

## Meetbare acceptatie

1. Capex zoals bij Ahold 2025 (Q1 alleen EODHD 609, Q2 document 618 tegen EODHD 0, Q3 bevestigd
   578, Q4 document 759 tegen EODHD 0, ESEF-jaar 2.564): alle vier bruikbaar; Q2 en Q4 `leidend`
   met de documentwaarde.
2. Afschrijvingen zoals bij Ahold 2025 (documentkwartalen 929, 889, 885, 882 tegen EODHD 937,
   933, 885, 883; EODHD-jaar 3.586 leidend): alle vier bruikbaar met de documentwaarde.
3. Vier kwartalen met alleen EODHD-waarden en een leidend EODHD-jaar: deze regel geldt niet.
4. Een som net buiten de marge: alles blijft zoals het was. Een actuele keuze voor één kwartaal:
   de regel geldt niet voor dat boekjaar en de keuze blijft staan.
5. Live bij Ahold, in `verify-rapporten-zoeken-live.sh`: capex en afschrijvingen 2025-Q1 tot en
   met -Q4 zijn bruikbaar.

## Beoordeelbare acceptatie

- De melding bij een kwartaal laat zien dat de jaarsom het totaal bewijst, met de bron per
  kwartaal.

## Beschermde invarianten

- Een kwartaal telt via `esef-leidend-6` alleen als minstens één kwartaal van dat boekjaar uit een
  document komt en de som binnen de marge op het getelde jaar sluit; uitgangen: alle vier
  bruikbaar, of alles ongewijzigd.
- Een keuze van de gebruiker gaat altijd voor.
- Een snapshot verandert nooit.

## Acceptatietest eigenaar

1. De agent draait `DOCKER_HOST=unix:///run/pma-docker/docker.sock sh scripts/verify-rapporten-zoeken-live.sh`
   op de branchcode, met `EODHD_API_KEY` en `CLAUDE_CODE_OAUTH_TOKEN` uit de `.env` van de
   worktree, in de achtergrond zonder tijdslimiet. Verwacht: exit 0 en de regels van Meetbare
   acceptatie 5.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- `leasebetalingen` als som van leaseaflossing en leaserente.
- Halfjaarperioden en kwartalen uit jaar-tot-datumcijfers.
