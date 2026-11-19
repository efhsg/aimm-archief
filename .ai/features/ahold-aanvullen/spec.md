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

## Resultaat

Elk begrip hieronder krijgt zijn ontbrekende combinaties uit de genoemde bron. Een bundelbegrip
wordt gesplitst in één begrip per grootheid, zoals bij het gewogen aantal aandelen
(`CATALOG_VERSION` + 1). Een bestaande waarneming of keuze gaat voor.

| Begrip (ontbreekt) | Bron |
|---|---|
| `identiteit`, `leverancierscode` (peildatum) | Securities, via de use-case |
| `boekjaarkalender` (13) | Vastgelegde boekjaarkalender: aantal weken |
| `rapportagevaluta_standaard` (5) | ESEF: valuta van de omzet, en IFRS |
| `slotkoers`, `aangepaste_slotkoers` (reeks en peildatum) | Opgeslagen EODHD-koersen |
| `dividend_per_aandeel`, `splitsingen_kapitaalhandelingen` (reeks) | Opgeslagen EODHD-dividenden en -splitsingen |
| `aandelen_uitstaand` (peildatum) | Laatste EODHD-kwartaalstand |
| `wpa_ifrs` (13) | ESEF `BasicEarningsLossPerShare` en `DilutedEarningsLossPerShare`; kwartalen uit de kwartaalberichten |
| `wpa_verwaterd_underlying` (13) | EODHD `Earnings` (`epsActual`), bevestigd tegen de kwartaalberichten |
| `goodwill_mva_gebruiksrechten` (5) | ESEF `IntangibleAssetsAndGoodwill`, `PropertyPlantAndEquipment`, `RightofuseAssets` |
| `pensioenverplichtingen` (2021, 2023) | ESEF `NoncurrentRecognisedLiabilitiesDefinedBenefitPlan` |
| `eigen_aandelen_andere_klassen` (5) | Jaarverslag |
| `consensusramingen` (peildatum) | EODHD `Earnings.Trend`, gelabeld als consensus, met datum |
| `underlying_bedrijfsresultaat` 2021, `vrije_kasstroom_ahold` 2021–2022, `eenmalige_posten` (11) | Kwartaalberichten Q4 2021–2023 en de kwartalen van 2024–2025 |
| `segmentcijfers`, `vergelijkbare_omzetgroei` (13 en 8) | Kwartaalberichten en jaarverslagen |
| `resultaat_beeindigde_activiteiten` (8 kwartalen) | Kwartaalberichten |
| `wisselkoers_eur_usd` (13) | Kwartaalberichten en jaarverslagen, zoals in het verslag gebruikt |
| `kredietfaciliteiten`, `dividend_inkoopbeleid`, `guidance` | Jaarverslag en kwartaalberichten |
| `capex_onderhoud_groei`, `leaseaflossingen` | Geen: Ahold publiceert de splitsing en de hoofdsom niet |
| `adr_verhouding` | Geen: AIMM volgt de notering op Euronext, geen ADR |

- Documenten komen via de bestaande route: "Rapporten zoeken" en de figure-run. Een jaarverslag
  boven 300.000 tekens wordt in delen gelezen.
- Een reeks dekt het bereik dat bij haar import is opgevraagd. Op de peildatum telt de laatste
  slotkoers van ten hoogste 7 dagen eerder en de laatste kwartaalstand van ten hoogste 120 dagen
  eerder; het snapshot bewaart de werkelijke datum.

## Meetbare acceptatie

1. Live bij Ahold, na het inrichten zoals Erwin dat doet (import, boekjaarkalender 2020–2025,
   "Rapporten zoeken", cijfers lezen): een snapshot op de laatste handelsdag heeft elke
   combinatie `beschikbaar`, behalve `capex_onderhoud_groei`, `leaseaflossingen` en
   `adr_verhouding`. Die zijn `ontbrekend` met hun reden.
2. Uitkomst V: `volledig`.
3. Per begrip ligt ten minste één jaarwaarde binnen 0,5% van de Ahold-publicatie, met de pagina in
   het verslag; `wpa_verwaterd_underlying` 2024 is 2,55 EUR.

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
