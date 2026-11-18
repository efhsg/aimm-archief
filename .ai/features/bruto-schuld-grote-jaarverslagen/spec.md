# Bruto schuld zonder leases en cijfers uit grote jaarverslagen

**Doel:** de twee vereiste begrippen die Ahold nog mist, worden bruikbaar:
`bruto_schuld_zonder_leases` op het einde van 2021–2025 en `underlying_bedrijfsresultaat` 2021.
Daarmee kan Erwin op `aimm-dev` een volledig snapshot maken (zijn eigen stap "Ahold tot een
snapshot").
**Aanleiding:** op `aimm-dev` (18 november 2026, na "Alle cijfers opnieuw lezen") tellen 480 van
804 waarden; Ahold heeft nog geen snapshot. Alleen deze V-combinaties ontbreken:
- `bruto_schuld_zonder_leases` 2021–2025: geen bron levert de waarde. EODHD is bewust niet gemapt
  (`normalization.py`) en ESEF tagt het kortlopende deel niet apart. De kwartaalberichten tonen
  wel het totaal, bijvoorbeeld het Q4 2025-bericht op p. 29: "Gross debt 18,404 … 20,315". Maar
  zonder leases staat nergens als één cel, dus de documentroute kan de waarde niet accepteren.
  De [canonieke validatie §3](../../../project/aimm_canonical_validatie.md) geeft de afleiding:
  bruto schuld min totale leases, 18.404 − 11.974 = **6.430** (2025) en 20.315 − 12.253 =
  **8.062** (2024).
- `underlying_bedrijfsresultaat` 2021: Ahold publiceert deze waarde in het jaarverslag 2021 en in
  het Q4 2021-bericht. Vóór deze wijziging strandden de figure-runs van `annual-report-2021.pdf`
  (290 pagina's) en `annual-report-2024.pdf` (382 pagina's) op `FIGURE_TEXT_MAX_CHARS`
  (300.000 tekens). De eerste pagina van het jaarverslag 2021 levert bij tekstextractie geen
  tekst op. Het Q4 2021-bericht bevat de geregistreerde bedrijfsnaam in de tekst van pagina 1.
**Sluit:** geen acceptatie-ID; voorwaarde voor "Ahold tot een snapshot".
**Status:** opgesteld op 18 november 2026 en dezelfde dag door Erwin goedgekeurd, met de
aanbevelingen bij de keuzes; daarmee ook toestemming voor de ene betaalde EODHD-request en de
modelbeurten van Claude in de live-proef. Dezelfde dag aangescherpt na specreview 1 (B01–B08);
keuze 2 en 3 volgen de aanbeveling van die review. Herzien op 18 november 2026 na looprun 170,
die na 10 rondes stopte: de naamcontrole volgt `main`, het proefdocument voor 2021 is het
Q4 2021-bericht, alleen volledige regellabels en totale leases tellen, en de bedragen voor 2022
zijn gecorrigeerd. De bronbedragen zijn nagerekend tegen de publicaties.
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
2. **Een groot document wordt in delen gelezen, hooguit 8.** De figure-run splitst de tekst op
   paginagrenzen in delen van hooguit 300.000 tekens, met één modelbeurt per deel, binnen dezelfde
   run. Het enige plafond is het aantal delen: zijn er meer dan 8 nodig, dan eindigt de run zonder
   modelbeurt. Alternatief: alleen pagina's sturen die een zoekterm per begrip bevatten. Dat is
   goedkoper, maar het hangt af van labels die per onderneming verschillen. Aanbeveling: delen.
3. **Onvolledige tekst laat de run mislukken.** Een pagina of passage van meer dan 300.000 tekens
   wordt niet afgekapt; de run eindigt `mislukt` met die pagina als reden. Afkappen kan een
   eerder gelezen tabel overslaan, waarna de versieregel van
   [lease-definitie](../.archive/lease-definitie/spec.md) die waarneming intrekt. Aanbeveling: zo.

## Vertrekpunt

Het werk van branch `delivery/run-170-bruto-schuld-grote-jaarverslagen` (tot en met `80e87d8`)
is het vertrekpunt. Voeg die branch eerst samen in de runbranch en bouw daarop verder; bouw het
niet opnieuw. De laatste review van run 170 liet R10-F1 tot en met R10-F3 open; deze spec legt
de bedoelde uitkomst daarvan vast.

## Resultaat

- **Catalogus** (`catalog.py`), `CATALOG_VERSION` + 1:
  - nieuw `bruto_schuld_totaal`: "Bruto financiële schuld inclusief leaseverplichtingen, zoals de
    onderneming die als één totaal publiceert (bijvoorbeeld 'Gross debt'); geen nettoschuld."
    Balanspost op jaareinde, EUR, niet-negatief, bron D, verplichting O;
  - `bruto_schuld_zonder_leases` blijft V. De definitie krijgt erbij: "Een totaal inclusief
    leases, zoals 'Gross debt', is `bruto_schuld_totaal`.";
  - de definitie van `leaseverplichtingen` krijgt erbij: "Het totaal van kort- en langlopende
    leaseverplichtingen. Een regel met alleen het langlopende deel, zoals 'Lease liabilities' in
    de nettoschuldtabel van een kwartaalbericht, is dat niet."
- **Afleiding** in de volledigheidscontrole (`completeness.py`, puur). Alleen als
  `bruto_schuld_zonder_leases` voor een jaareinde status `ontbrekend` heeft (geen waarneming, geen
  keuze) en `bruto_schuld_totaal` en `leaseverplichtingen` voor dat jaareinde allebei tellen, in
  EUR. Dan is de waarde het verschil, met status `afgeleid` en een melding met beide bronwaarden
  en de formule. Elke andere status van het begrip zelf, ook een conflict, blijft zoals nu. Een
  negatief verschil telt niet en geeft een melding met reden. Het figure-verzoek vraagt
  `bruto_schuld_zonder_leases` niet op; dat begrip ontstaat alleen door deze afleiding.
- **Snapshot.** Een nieuw snapshot bewaart de afgeleide waarde met het verschil als bedrag
  (niet nul, zoals nu bij de afgeleide nulkwartalen in `_confirmed_value`) en met beide getelde
  bronwaarden als bronnen.
- **Figure-run in delen** (`evidence/api.py`, `figure_request` en het vastleggen):
  - de pagina's of passages worden in volgorde verdeeld over delen van hooguit
    `FIGURE_TEXT_MAX_CHARS`; een pagina wordt nooit gesplitst;
  - per deel één modelbeurt met dezelfde gevraagde combinaties, na elkaar en onder de bestaande
    proceslock. Elke vindplaats wordt teruggezet naar de oorspronkelijke pagina of passage van het
    document, vóór de validatie;
  - de naamcontrole (`names_company`) werkt exact zoals op `main`. De geregistreerde
    ondernemingsnaam zonder rechtsvorm aan het eind moet in de uitgelezen tekst van de eerste
    pagina of passage staan. De controle negeert verschillen in hoofdletters en normaliseert
    witruimte. Ze gebruikt geen OCR, verkorte omslagnamen of andere uitzonderingen;
  - pas als alle delen geslaagd zijn, legt de run de uitkomst vast, op dezelfde manier als nu één
    beurt dat doet. Faalt een deel, dan eindigt de run `mislukt` en verandert er geen waarneming;
  - elk voorstel wordt eerst gevalideerd zoals nu, met het volledige regellabel: een label met een
    toevoeging, zoals 'Gross debt excluding leases', telt niet voor 'Gross debt'. Daarna tellen gelijke geldige waarden voor
    hetzelfde begrip en dezelfde periode als één, met de eerste vindplaats. Verschillende geldige
    waarden worden alle afgewezen met de bestaande reden "meer dan één waarde voor dit begrip en
    deze periode";
  - de run legt het aantal delen vast; Documenten toont het bij de status.
- **Live-proef.** `scripts/verify-documentcijfers-live.sh` krijgt een stap na de bestaande
  controles. Die legt de boekjaren 2021–2023 vast en voegt twee documenten toe:
  - het Q4 2021-bericht,
    `https://www.aholddelhaize.com/media/qkrfrcpb/ahold-delhaize-q4-2021-summary-report.pdf`
    (brontype `kwartaalbericht`);
  - het Q4 2023-bericht, `https://media.aholddelhaize.com/media/tbpm0n3o/interim-report-q4-2023.pdf`
    (brontype `kwartaalbericht`).
  Daarna wacht de stap op beide figure-runs en controleert hij de regels van Meetbare acceptatie 7.

## Meetbare acceptatie

1. `bruto_schuld_totaal` 2025 uit een document is 18.404 mln en `leaseverplichtingen` 2025 telt
   met 11.974 mln. Dan is `bruto_schuld_zonder_leases` 2025 `afgeleid`, met waarde 6.430 mln, en
   bruikbaar. Een nieuw snapshot bewaart 6.430 mln met herkomst `afgeleid` en beide bronwaarden.
2. Telt `leaseverplichtingen` niet voor dat jaareinde, dan blijft `bruto_schuld_zonder_leases`
   `ontbrekend`. Heeft het begrip zelf een waarneming of keuze, dan telt de afleiding niet.
3. Een document met pagina's van 300.000, 300.000 en 100.000 tekens wordt gelezen in 3 delen, met
   3 modelbeurten en één run met status `gereed`. Een waarde van pagina 3 heeft pagina 3 als
   vindplaats.
4. Levert deel 1 een waarde en deel 3 dezelfde waarde voor dezelfde combinatie, dan telt één
   waarneming, met de vindplaats uit deel 1. Verschillen de waarden, dan worden beide afgewezen.
5. Een document dat 9 delen nodig heeft, of een pagina van meer dan 300.000 tekens, eindigt
   `mislukt` met een reden, zonder modelbeurt.
6. Onder een nieuwe catalogusversie levert deel 1 een waarde en faalt deel 2: de run is `mislukt`,
   en de actieve waarnemingen van het document zijn dezelfde als ervoor.
7. Live bij Ahold, met de provider Claude:
   - `underlying_bedrijfsresultaat` 2021 is bruikbaar, met een documentwaarde van 3.331 mln EUR
     uit een tabel in het Q4 2021-bericht en met de oorspronkelijke pagina als vindplaats;
   - `bruto_schuld_zonder_leases` is `afgeleid` en bruikbaar voor alle vijf jaareinden: 2021
     5.827 (17.089 − 11.262), 2022 5.675 (17.640 − 11.965), 2023 5.940 (17.766 − 11.826), 2024
     8.062 en 2025 6.430 mln EUR.
8. Een tabel met de regels 'Gross debt excluding leases 6.429' en 'Gross debt 17.640' levert voor
   `bruto_schuld_totaal` alleen 17.640 mln. Een regel 'Lease liabilities 10.637' met alleen het
   langlopende deel telt niet voor `leaseverplichtingen`.

## Beoordeelbare acceptatie

- Bevestiging toont bij een afgeleide bruto schuld beide bronwaarden en de formule.
- Documenten toont bij een figure-run in delen het aantal delen.

## Beschermde invarianten

- Evidence accepteert alleen een getal dat als hele cel op één regel met het regellabel staat; de
  afleiding gebruikt alleen getelde waarden.
- Een automatische waarneming wordt alleen ingetrokken door een geslaagde figure-run van hetzelfde
  document.
- Een handmatige waarneming of een keuze wordt nooit automatisch ingetrokken.
- Een snapshot verandert nooit.
- Geen lees-, extractie- of analysepad doet een webrequest.

## Acceptatietest eigenaar

1. De agent draait `DOCKER_HOST=unix:///run/pma-docker/docker.sock sh scripts/verify-documentcijfers-live.sh --provider claude`
   op de branchcode, met `EODHD_API_KEY` en `CLAUDE_CODE_OAUTH_TOKEN` uit de `.env` van de
   worktree, in de achtergrond zonder tijdslimiet. Verwacht: exit 0 en de regels van Meetbare
   acceptatie 7. Het verslag noemt de duur, het aantal delen per document en het aantal tekens.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- Verbetering van de naamcontrole voor omslagen zonder de geregistreerde naam in de tekst van
  de eerste pagina. Dit is een aparte feature. De bestaande controle weigert het Ahold-jaarverslag
  2021 vóór een modelbeurt. De live-proef levert daardoor geen bewijs voor het in delen lezen
  van dat jaarverslag.
- Bruto schuld zonder leases uit de afzonderlijke componenten (Notes 22, 23 en 26).
- Een volledig snapshot in de live-proef: dat vraagt het hele dossier en is de eigen stap van
  Erwin op `aimm-dev`.
- De V\*-begrippen eenmalige posten, capex naar onderhoud en groei, kredietfaciliteiten en
  segmentcijfers.
