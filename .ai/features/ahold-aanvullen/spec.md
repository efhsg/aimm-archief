# Alle ontbrekende Ahold-waarden aanvullen uit beschikbare bronnen

**Doel:** elke waarde die in een Ahold-snapshot ontbreekt, wordt aangevuld uit een bron die haar
publiceert. Wat geen bron publiceert, blijft ontbrekend met die reden.
**Vereiste kwaliteit:** begrip, periode en herkomst exact; tussen bronnen mag een waarde 0,5%
afwijken. Per begrip de eenvoudigste bron die dat haalt; gestructureerde data gaat vóór
documenten ([workflow](../../../.claude/rules/workflow.md#ontwikkelcyclus)).
**Aanleiding:** een alleen-lezen proef op `aimm-dev` (19 november 2026, `26ee2b3`, catalogusversie
12, peildatum 2026-11-19) gaf V 244 van 270, V\* 2 van 70 en O 99 van 160.
**Sluit:** geen acceptatie-ID; voorwaarde voor "Ahold tot een snapshot".
**Status:** opgesteld op 19 november 2026; op 19 november door Erwin afgebakend: alle ontbrekende
waarden, uit alle beschikbare bronnen.
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Ontbrekende gegevens en bronnen

Jaren zijn de boekjaren 2021–2025, jaareinden hun einddata, kwartalen 2024-Q1 tot en met 2025-Q4.
"In AIMM" betekent: de bron staat al op `aimm-dev` (gecontroleerd op 19 november); anders haalt
de import of "Rapporten zoeken" haar op.

| Begrip | Ontbreekt | Bron | In AIMM |
|---|---|---|---|
| **V** `identiteit`, `leverancierscode` | peildatum | Vastgelegd effect en notering (Securities); EODHD-identifier `AD.AS` | ja |
| **V** `boekjaarkalender` | 5 jaren, 8 kwartalen | Vastgelegde boekjaarkalender: aantal weken | ja |
| **V** `rapportagevaluta_standaard` | 5 jaren | ESEF: valuta van `ifrs-full:Revenue`; standaard IFRS | ja |
| **V** `slotkoers`; **O** `aangepaste_slotkoers` | reeks 5 jaar, peildatum | EODHD `eod`: `close` en `adjusted_close`, 2021-11-17 t/m 2026-11-17 | ja |
| **V** `dividend_per_aandeel` | reeks vanaf 2016 | EODHD `div`: 40 dividenden, import vanaf 2016-01-01 | ja |
| **V** `splitsingen_kapitaalhandelingen` | reeks vanaf 2014 | EODHD `splits`: 30 splitsingen, laatste 2016 | ja |
| **V** `aandelen_uitstaand` | peildatum | EODHD `outstandingShares.quarterly`: 2026-09-30, 881 mln | ja |
| **V** `underlying_bedrijfsresultaat` | 2021 | Q4 2021-bericht: 3.331 mln EUR | nee |
| **O** `wpa_verwaterd_underlying` | 5 jaren, 8 kwartalen | EODHD `Earnings.Annual` en `.History`, `epsActual` (2024: 2,55; 2025: 2,67 = som van de kwartalen) | ja |
| **O** `wpa_ifrs` | 5 jaren, 8 kwartalen | ESEF `BasicEarningsLossPerShare` en `DilutedEarningsLossPerShare` (jaren); kwartaalberichten (kwartalen) | ja |
| **O** `goodwill_mva_gebruiksrechten` | 5 jaareinden | ESEF `IntangibleAssetsAndGoodwill` (Ahold tagt goodwill niet apart), `PropertyPlantAndEquipment`, `RightofuseAssets` | ja |
| **O** `pensioenverplichtingen` | einde 2021 en 2023 | ESEF `NoncurrentRecognisedLiabilitiesDefinedBenefitPlan` | ja |
| **O** `consensusramingen` | peildatum | EODHD `Earnings.Trend`: winst per aandeel en omzet, huidig en volgend boekjaar, aantal analisten | ja |
| **O** `resultaat_beeindigde_activiteiten` | 8 kwartalen | Kwartaalberichten 2024–2025 | ja |
| **O** `vergelijkbare_omzetgroei` | 8 kwartalen | Kwartaalberichten 2024–2025, per segment | ja |
| **V\*** `eenmalige_posten` | 2021–2023, 8 kwartalen | Q4-berichten 2021–2023; kwartaalberichten 2024–2025 | deels: Q4 2021 en 2022 nee |
| **O** `vrije_kasstroom_ahold` | 2021, 2022 | Q4-berichten 2021 en 2022 | nee |
| **V\*** `segmentcijfers` | 5 jaren, 8 kwartalen | Q4-berichten 2021–2025; kwartaalberichten 2024–2025 | deels: Q4 2021 en 2022 nee |
| **V\*** `wisselkoers_eur_usd` | 5 jaren, 8 kwartalen | Gemiddelde en ultimokoers zoals in het kwartaalbericht of jaarverslag | deels |
| **V\*** `kredietfaciliteiten` | 5 jaareinden | Jaarverslagen 2021–2025, toelichting financiering | deels: 2022, 2023 en 2025 nee |
| **O** `eigen_aandelen_andere_klassen` | 5 jaareinden | Jaarverslagen 2021–2025, toelichting eigen vermogen | deels: idem |
| **O** `dividend_inkoopbeleid` | peildatum | Jaarverslag 2025 of laatste kwartaalbericht | deels |
| **O** `guidance` | peildatum | Kwartaalberichten Q2 en Q3 2026 (laatste en vorige versie) | nee |
| **V\*** `capex_onderhoud_groei` | 5 jaren, 8 kwartalen | Geen: Ahold publiceert de splitsing niet | — |
| **V\*** `leaseaflossingen` | 5 jaren, 8 kwartalen | Geen: Ahold toont de hoofdsom niet apart | — |
| **O** `adr_verhouding` | peildatum | Geen: AIMM volgt de notering op Euronext, geen ADR | — |

## Resultaat

- Elk begrip hierboven krijgt zijn ontbrekende waarden uit de genoemde bron. Een bundelbegrip
  (`wpa_ifrs`, `goodwill_mva_gebruiksrechten`, `segmentcijfers`, `wisselkoers_eur_usd`) wordt
  gesplitst in één begrip per grootheid, zoals bij het gewogen aantal aandelen
  (`CATALOG_VERSION` + 1). Een bestaande waarneming of keuze gaat voor.
- Documenten komen via "Rapporten zoeken" en de figure-run. Een jaarverslag boven 300.000 tekens
  wordt in delen gelezen.
- Een reeks dekt het bereik dat bij haar import is opgevraagd. Op de peildatum telt de laatste
  slotkoers van ten hoogste 7 dagen eerder en de laatste kwartaalstand van ten hoogste 120 dagen
  eerder; het snapshot bewaart de werkelijke datum.

## Meetbare acceptatie

1. Live bij Ahold, na het inrichten zoals Erwin dat doet (import, boekjaarkalender 2020–2025,
   "Rapporten zoeken", cijfers lezen): een snapshot op de laatste handelsdag heeft elke
   combinatie `beschikbaar`, behalve de drie begrippen met bron "Geen". Die zijn `ontbrekend`
   met hun reden.
2. Uitkomst V: `volledig`.
3. Per begrip ligt ten minste één jaarwaarde binnen 0,5% van de Ahold-publicatie, met de pagina in
   het verslag; `underlying_bedrijfsresultaat` 2021 is 3.331 mln EUR en
   `wpa_verwaterd_underlying` 2024 2,55 EUR.

## Beoordeelbare acceptatie

- Geen.

## Beschermde invarianten

- Een snapshot verandert nooit.
- Geen snapshot- of leespad doet een webrequest; alleen import en "Rapporten zoeken" halen op.
- Evidence leest geen tabellen van Securities.

## Acceptatietest eigenaar

1. De agent draait een live-proef op de branchcode die Ahold inricht zoals in Meetbare
   acceptatie 1, met `EODHD_API_KEY` en `CLAUDE_CODE_OAUTH_TOKEN` uit de `.env` van de worktree.
   Verwacht: exit 0 en Meetbare acceptatie 1–3. Het verslag noemt per begrip de bron en de
   afwijking van de publicatie.
