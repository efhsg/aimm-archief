# Bruto schuld zonder leases en cijfers uit grote jaarverslagen

**Doel:** Ahold krijgt een volledig snapshot. De twee vereiste begrippen die nog ontbreken, worden
bruikbaar: `bruto_schuld_zonder_leases` op het einde van 2021–2025 en
`underlying_bedrijfsresultaat` 2021.
**Aanleiding:** op `aimm-dev` (18 november 2026, na "Alle cijfers opnieuw lezen") tellen 480 van
804 waarden; Ahold heeft nog geen snapshot. Alleen deze V-combinaties ontbreken:
- `bruto_schuld_zonder_leases` 2021–2025: geen bron levert de waarde. EODHD is bewust niet gemapt
  (`normalization.py`) en ESEF tagt het kortlopende deel niet apart. De kwartaalberichten tonen
  wel het totaal, bijvoorbeeld het Q4 2025-bericht op p. 29: "Gross debt 18,404 … 20,315". Maar
  zonder leases staat nergens als één cel, dus de documentroute kan de waarde niet accepteren.
  De [canonieke validatie §3](../../../project/aimm_canonical_validatie.md) geeft de afleiding:
  bruto schuld min totale leases, 18.404 − 11.974 = **6.430** (2025) en 20.315 − 12.253 =
  **8.062** (2024).
- `underlying_bedrijfsresultaat` 2021: alleen het jaarverslag 2021 levert die waarde. De
  figure-run van `annual-report-2021.pdf` (290 pagina's) en ook die van `annual-report-2024.pdf`
  (382 pagina's) eindigen `mislukt`: "het document heeft meer dan 300.000 tekens"
  (`FIGURE_TEXT_MAX_CHARS`).
**Sluit:** geen acceptatie-ID; voorwaarde voor "Ahold tot een snapshot".
**Status:** opgesteld op 18 november 2026 en dezelfde dag door Erwin goedgekeurd, met de
aanbevelingen bij de keuzes; daarmee ook toestemming voor de ene betaalde EODHD-request en de
modelbeurten van Claude in de live-proef.
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes (goedgekeurd)

1. **Bruto schuld zonder leases wordt afgeleid, niet gelezen.** Een nieuw begrip
   `bruto_schuld_totaal` (O, bron D) neemt het gepubliceerde totaal als hele cel uit het document
   over. AIMM rekent zelf `bruto_schuld_zonder_leases` = `bruto_schuld_totaal` −
   `leaseverplichtingen`, met beide waarden geteld voor hetzelfde jaareinde. Zo blijft de regel
   "alleen een hele cel" intact en volgt de afleiding de canonieke validatie. Alternatief: de
   componenten leningen, bankoverdrafts en overige kortlopende financiering optellen. Dat zijn drie
   lezingen per jaar met afrondingsverschillen (6.429 tegen 6.430). Aanbeveling: de afleiding uit
   het totaal.
2. **Een groot document wordt in delen gelezen.** De figure-run splitst de tekst op paginagrenzen
   in delen van hooguit 300.000 tekens, met één modelbeurt per deel, binnen dezelfde run. Een
   document van meer dan 8 delen (2.400.000 tekens) krijgt de reden "het document heeft meer dan
   2.400.000 tekens". Alternatief: alleen pagina's sturen die een zoekterm per begrip bevatten. Dat
   is goedkoper, maar het hangt af van labels die per onderneming verschillen. Aanbeveling: delen.

## Resultaat

- **Catalogus** (`catalog.py`), `CATALOG_VERSION` + 1:
  - nieuw `bruto_schuld_totaal`: "Bruto financiële schuld inclusief leaseverplichtingen, zoals de
    onderneming die als één totaal publiceert (bijvoorbeeld 'Gross debt'); geen nettoschuld."
    Balanspost op jaareinde, EUR, niet-negatief, bron D, verplichting O;
  - `bruto_schuld_zonder_leases` blijft V en houdt zijn definitie.
- **Afleiding** in de volledigheidscontrole (`completeness.py`, puur). Heeft
  `bruto_schuld_zonder_leases` voor een jaareinde geen getelde waarde, maar tellen
  `bruto_schuld_totaal` en `leaseverplichtingen` voor dat jaareinde wel? Dan is de waarde het
  verschil, met status `afgeleid` en een melding met beide bronwaarden en de formule. Een getelde
  waarde van het begrip zelf (bron, keuze) gaat altijd voor. Een negatief verschil telt niet en
  geeft een melding met reden.
- **Snapshot.** Een afgeleide waarde komt in een nieuw snapshot zoals de afgeleide nulkwartalen
  ([spec nulkwartalen](../.archive/nulkwartalen/spec.md)).
- **Figure-run in delen** (`evidence/api.py`, `figure_request` en het vastleggen):
  - de pagina's of passages worden in volgorde verdeeld over delen van hooguit
    `FIGURE_TEXT_MAX_CHARS`; een pagina wordt nooit gesplitst. Een pagina die alleen al groter is,
    vormt een eigen deel en wordt afgekapt; dat staat bij de run;
  - per deel één modelbeurt met dezelfde gevraagde combinaties, na elkaar en onder de bestaande
    proceslock. De vindplaats blijft de oorspronkelijke pagina of passage;
  - de naamcontrole (`names_company`) blijft alleen op de eerste pagina van het document;
  - de uitkomsten van alle delen samen vormen één run. Gelijke waarden voor hetzelfde begrip en
    dezelfde periode tellen als één, met de eerste vindplaats. Verschillende waarden worden beide
    afgewezen met de bestaande reden "meer dan één waarde voor dit begrip en deze periode";
  - de run legt het aantal delen vast; Documenten toont het bij de status.
- **Live-proef.** `scripts/verify-documentcijfers-live.sh` krijgt een stap na de bestaande
  controles. Die legt boekjaar 2021 vast en voegt het jaarverslag 2021 toe vanaf
  `https://media.aholddelhaize.com/media/j3tncmcj/annual-report-2021.pdf` (brontype
  `jaarverslag`). Daarna wacht de stap op de figure-run en controleert hij de regels van Meetbare
  acceptatie 6.

## Meetbare acceptatie

1. `bruto_schuld_totaal` 2025 uit een document is 18.404 mln en `leaseverplichtingen` 2025 telt
   met 11.974 mln. Dan is `bruto_schuld_zonder_leases` 2025 `afgeleid`, met waarde 6.430 mln, en
   bruikbaar.
2. Telt `leaseverplichtingen` niet voor dat jaareinde, dan blijft `bruto_schuld_zonder_leases`
   `ontbrekend`. Heeft het begrip zelf een getelde waarde, dan telt die en niet de afleiding.
3. Een document van 700.000 tekens wordt gelezen in 3 delen van elk hooguit 300.000 tekens, met
   3 modelbeurten en één run met status `gereed`. Elke geaccepteerde waarde verwijst naar haar
   oorspronkelijke pagina.
4. Levert deel 1 een waarde en deel 3 dezelfde waarde voor dezelfde combinatie, dan telt één
   waarneming. Verschillen de waarden, dan worden beide afgewezen.
5. Een document van meer dan 2.400.000 tekens eindigt `mislukt` met een reden, zonder modelbeurt.
6. Live bij Ahold, met de provider Claude:
   - `underlying_bedrijfsresultaat` 2021 is bruikbaar, met een documentwaarde uit het jaarverslag
     2021;
   - `bruto_schuld_zonder_leases` 2025 en 2024 zijn `afgeleid` en bruikbaar, met 6.430 en
     8.062 mln.

## Beoordeelbare acceptatie

- Bevestiging toont bij een afgeleide bruto schuld beide bronwaarden en de formule.
- Documenten toont bij een figure-run in delen het aantal delen.

## Beschermde invarianten

- Evidence accepteert alleen een getal dat als hele cel op één regel met het regellabel staat; de
  afleiding gebruikt alleen getelde waarden.
- Een automatische waarneming wordt alleen ingetrokken door een figure-run van hetzelfde document.
- Een handmatige waarneming of een keuze wordt nooit automatisch ingetrokken.
- Een snapshot verandert nooit.
- Geen lees-, extractie- of analysepad doet een webrequest.

## Acceptatietest eigenaar

1. De agent draait `DOCKER_HOST=unix:///run/pma-docker/docker.sock sh scripts/verify-documentcijfers-live.sh --provider claude`
   op de branchcode, met `EODHD_API_KEY` en `CLAUDE_CODE_OAUTH_TOKEN` uit de `.env` van de
   worktree, in de achtergrond zonder tijdslimiet. Verwacht: exit 0 en de regels van Meetbare
   acceptatie 6. Het verslag noemt de duur, het aantal delen per jaarverslag en het aantal tekens.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- Bruto schuld zonder leases uit de afzonderlijke componenten (Notes 22, 23 en 26).
- Het jaarverslag 2022 toevoegen; het einde van 2021 komt ook uit het jaarverslag 2021.
- De V\*-begrippen eenmalige posten, capex naar onderhoud en groei, kredietfaciliteiten en
  segmentcijfers.
