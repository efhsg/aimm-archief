# Underlying bedrijfsresultaat uit de ESEF-segmenttoelichting

**Doel:** `underlying_bedrijfsresultaat` (V, per boekjaar) komt automatisch uit de
segmenttoelichting van de gedeponeerde ESEF-filing, zonder handmatige stap en zonder PDF.
Bij Ahold vult dat de laatste ontbrekende V-combinatie: boekjaar 2021.
**Vereiste kwaliteit:** begrip, periode en herkomst exact. De waarde is het totaal van de regel
"underlying operating income" in de toelichting van een gedeponeerde filing; de vindplaats noemt
filing, tekstblok en positie.
**Aanleiding:** alleen-lezen telling op `aimm-dev` (19 november 2026, `a31d46f`): Nodig 126 van
127; alleen underlying 2021 ontbreekt. ESEF tagt underlying niet als los feit, maar de filing over
boekjaar 2022 (`aholddelhaize-2023-01-01-en.json`) bevat in
`ifrs-full:DisclosureOfEntitysReportableSegmentsExplanatory` de regel "Underlying operating income
(loss)" met totaal 3.331 mln EUR voor 2021 en 3.728 voor 2022. Gestructureerde bron vóór
documenten ([workflow](../../../.claude/rules/workflow.md#ontwikkelcyclus)).
**Sluit:** geen acceptatie-ID; voorwaarde voor "Ahold tot een snapshot".
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Resultaat

1. **Tekstblok bewaren.** De ESEF-adapter bewaart naast het EPS-tekstblok ook
   `DisclosureOfEntitysReportableSegmentsExplanatory`, ongewijzigd, per filing.
2. **Automatisch als dossierdocument.** Na een ESEF-import staat per filing met dat tekstblok één
   HTML-document in het dossier, brontype `jaarverslag`, met als herkomst de filing-URL en het
   concept. Dat gebeurt ook als de filing ongewijzigd is (uit de bewaarde levering), en nooit
   dubbel (zelfde SHA-256 is hetzelfde document).
3. **Lezen via de bestaande route.** Extractie (`html_passages`) en de figure-run na extractie
   lopen zoals bij elk document, met dezelfde getalcontrole en bronregels
   (`esef-leidend-5`: een documentwaarde zonder andere bron telt). Geen nieuwe parser van de
   tabel: de lezer herkent regel en kolom, Evidence controleert het getal.
4. Een vergelijkend cijfer (2021 in de filing over 2022) telt voor zijn eigen boekjaar; bij twee
   filings met dezelfde periode geldt de bestaande regel voor herpresentatie (laatste filing).

## Meetbare acceptatie

1. Een fixture-filing met het segmenttekstblok geeft na import één document; een tweede import
   van dezelfde filing geeft geen tweede.
2. Een filing zonder dat tekstblok geeft geen document en geen fout.
3. Live bij Ahold vanaf een lege stack: EODHD en ESEF importeren, boekjaarkalender 2020–2025, géén
   handmatig toegevoegd document. Daarna heeft Bevestiging `underlying_bedrijfsresultaat` 2021
   = 3.331 mln EUR, bruikbaar, met de ESEF-filing over boekjaar 2022 als herkomst, en 2022 =
   3.728 mln EUR.

## Beoordeelbare acceptatie

- In Documenten is het segmentdocument herkenbaar als ESEF-toelichting met boekjaar
  ([ui.md](../../../.claude/rules/ui.md)).

## Beschermde invarianten

- Een snapshot verandert nooit; bestaande keuzes en waarnemingen blijven gelden.
- Geen snapshot- of leespad doet een webrequest; het document komt uit de bewaarde levering.
- Andere ESEF-tekstblokken blijven ongebruikt.

## Acceptatietest eigenaar

1. De agent draait de live-proef van Meetbare acceptatie 3 op de branchcode, met
   `EODHD_API_KEY` en `CLAUDE_CODE_OAUTH_TOKEN` uit de `.env` van de worktree. Verwacht: exit 0;
   het verslag noemt waarde, filing en positie van underlying 2021 en 2022.
