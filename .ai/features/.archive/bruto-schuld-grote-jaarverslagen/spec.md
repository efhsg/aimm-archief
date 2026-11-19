# Bruto schuld zonder leases en onderliggend bedrijfsresultaat 2021

**Doel:** de twee vereiste begrippen die Ahold nog mist, worden bruikbaar:
`bruto_schuld_zonder_leases` op het einde van 2021–2025 en `underlying_bedrijfsresultaat` 2021.
Daarmee kan Erwin op `aimm-dev` een volledig snapshot maken (zijn eigen stap "Ahold tot een
snapshot").
**Aanleiding:** op `aimm-dev` (18 november 2026, na "Alle cijfers opnieuw lezen") tellen 480 van
804 waarden; Ahold heeft nog geen snapshot. Alleen deze V-combinaties ontbreken:
- `bruto_schuld_zonder_leases` 2021–2025: geen bron levert de waarde als één cel. De
  [canonieke validatie §3](../../../../project/aimm_canonical_validatie.md) geeft de afleiding:
  bruto schuld min totale leaseverplichtingen.
- `underlying_bedrijfsresultaat` 2021: het jaarverslag 2021 is te groot voor één figure-run en
  zijn eerste pagina heeft geen tekstlaag. Het Q4 2021-bericht (34 pagina's, circa 96.000 tekens)
  noemt de waarde, 3.331 mln EUR, en de geregistreerde naam op pagina 1.
**Sluit:** geen acceptatie-ID; voorwaarde voor "Ahold tot een snapshot".
**Status:** opgesteld op 18 november 2026 en goedgekeurd door Erwin. Op 19 november 2026
herzien na looprun 170 en 171: beide liepen vast op het lezen van tabellen uit PDF-tekst. Erwin
koos EODHD als bron voor de bruto schuld en een materialiteitsgrens in plaats van exacte
documentbedragen. Toestemming voor de ene betaalde EODHD-request en de modelbeurten van Claude
in de live-proef blijft gelden. Op 19 november 2026, na looprun 172, koos Erwin bron E voor
`bruto_schuld_totaal` (keuze 4): het Q4 2025-bericht noemt 18.404 mln, EODHD 18.403 mln, en dat
conflict blokkeerde de afleiding voor 2025. Een tolerantie tussen bronnen valt buiten deze
opdracht. De live-proef wacht op Erwins toestemming voor een extra betaalde EODHD-request.
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes (goedgekeurd)

1. **Bruto schuld en leases komen uit één bron: EODHD.** `bruto_schuld_totaal` komt uit
   `Balance_Sheet.shortLongTermDebtTotal`, `leaseverplichtingen` al uit
   `capitalLeaseObligations`. Beide horen bij dezelfde levering en balansdatum. Het mengen van
   een herzien documentbedrag met een oorspronkelijk leasebedrag is uitgesloten.
2. **Materialiteit boven exactheid.** De waarden dienen een fundamentele analyse. Begrip,
   jaareinde en herkomst moeten juist zijn. Een afwijking tot 0,5% van de gepubliceerde
   afleiding, door afronding of een latere herziening, is niet materieel. Bij Ahold wijkt de
   afgeleide waarde in 2022 +28 mln (0,49%) en in 2023 +20 mln (0,34%) af. De oorzaak is
   onbevestigd; waarschijnlijk een versieverschil tussen EODHD en de latere publicaties.
3. **2021 uit het Q4 2021-bericht** via de bestaande documentroute, zonder wijziging aan de
   figure-run of de naamcontrole.
4. **`bruto_schuld_totaal` heeft bron E.** Een figure-run vraagt het begrip niet en verwerkt er
   geen voorstel voor; ook "Rapporten zoeken" zoekt er niet naar. Een afgerond documentbedrag
   kan zo geen conflict met de EODHD-jaarwaarde maken. Een handmatige waarneming of een keuze
   blijft mogelijk en telt zoals nu.

## Vertrekpunt

Begin op `main`. De afleiding en de catalogusregel op branch
`delivery/run-170-bruto-schuld-grote-jaarverslagen` (`completeness.py`, `catalog.py`) mogen als
naslag dienen. Neem lezen in delen, OCR, omslagnamen, labelvervolgregels en
kolomkopherkenning niet over.

## Resultaat

- **Catalogus** (`catalog.py`), `CATALOG_VERSION` + 1:
  - nieuw `bruto_schuld_totaal`: "Bruto financiële schuld inclusief leaseverplichtingen, zoals de
    onderneming die als totaal publiceert (bijvoorbeeld 'Gross debt'); geen nettoschuld."
    Balanspost op jaareinde, EUR, niet-negatief, bron E, verplichting O;
  - `bruto_schuld_zonder_leases` blijft V en blijft ongemapt. De definitie krijgt erbij: "Een
    totaal inclusief leases is `bruto_schuld_totaal`."
- **Normalisatie** (`normalization.py`): `bruto_schuld_totaal` uit `Balance_Sheet` /
  `shortLongTermDebtTotal`, factor 1, met dezelfde periodekoppeling als de andere balansposten.
  `NORMALIZATION_VERSION` + 1, zodat een bestaande levering, zoals die van Ahold op `aimm-dev`,
  de nieuwe waarde oplevert zonder nieuwe leveranciersrequest.
- **Afleiding** in de volledigheidscontrole (`completeness.py`, puur). Alleen als
  `bruto_schuld_zonder_leases` voor een jaareinde status `ontbrekend` heeft (geen waarneming, geen
  keuze) en `bruto_schuld_totaal` en `leaseverplichtingen` voor dat jaareinde allebei tellen, in
  EUR, uit dezelfde EODHD-levering. Telt een van beide uit een document of keuze, of uit een
  andere levering, dan volgt geen afleiding maar een melding met reden. Anders is de waarde het verschil, met status `afgeleid` en een melding met beide bronwaarden
  en de formule. Elke andere status van het begrip zelf blijft zoals nu. Een negatief verschil
  telt niet en geeft een melding met reden.
- **Snapshot.** Een nieuw snapshot bewaart de afgeleide waarde met het verschil als bedrag (niet
  nul, zoals nu bij de afgeleide nulkwartalen in `_confirmed_value`) en met beide getelde
  bronwaarden als bronnen.
- **Live-proef.** `scripts/verify-documentcijfers-live.sh` krijgt een stap na de bestaande
  controles. Die legt eerst de boekjaren 2021–2025 vast en voegt dan het Q4 2021-bericht toe,
  `https://www.aholddelhaize.com/media/qkrfrcpb/ahold-delhaize-q4-2021-summary-report.pdf`
  (brontype `kwartaalbericht`), wacht op de figure-run en controleert Meetbare acceptatie 6.

## Meetbare acceptatie

1. Een `fundamentals`-levering met `shortLongTermDebtTotal` "18403000000.00" op balansdatum
   2025-12-31 geeft een waarneming `bruto_schuld_totaal` van 18.403 mln EUR voor het jaareinde
   2025. De EODHD-levering van 2 november 2026 gaf voor 2021–2025 17.089, 17.667, 17.786, 20.315
   en 18.403 mln. Een figure-run vraagt `bruto_schuld_totaal` niet, ook niet als het voor een
   jaareinde niet telt; een document met 18.404 mln voor 2025 laat de afleiding van 6.429 mln
   dus ongemoeid.
2. Met `leaseverplichtingen` 11.974 en `bruto_schuld_totaal` 18.403 voor 2025 is
   `bruto_schuld_zonder_leases` 2025 `afgeleid`, met waarde 6.429 mln, en bruikbaar. Een nieuw
   snapshot bewaart 6.429 mln met herkomst `afgeleid` en beide bronwaarden.
3. Telt `leaseverplichtingen` niet voor een jaareinde, dan blijft `bruto_schuld_zonder_leases`
   `ontbrekend`. Heeft het begrip zelf een waarneming of keuze, dan telt de afleiding niet.
   Komen de leases uit een document of keuze, of uit een andere levering dan het totaal, dan
   volgt geen afgeleide waarde maar een melding met reden.
4. De afleiding combineert alleen waarden van hetzelfde jaareinde. Een totaal van 2023 en
   leases van 2022 geven geen afgeleide waarde voor een van beide jaren.
5. Een negatief verschil telt niet en geeft een melding met reden.
6. Live bij Ahold, met de provider Claude:
   - `underlying_bedrijfsresultaat` 2021 is bruikbaar, met een documentwaarde van 3.331 mln EUR
     uit de eigen geslaagde figure-run van het Q4 2021-bericht;
   - `bruto_schuld_zonder_leases` is `afgeleid` en bruikbaar voor alle vijf jaareinden. Elke
     waarde is het verschil van de getelde EODHD-waarden en ligt binnen 0,5% van de
     gepubliceerde afleiding: 2021 5.827, 2022 5.675, 2023 5.940, 2024 8.062 en 2025 6.430 mln
     EUR. De afwijking is `abs(afgeleid − gepubliceerd) / gepubliceerd`, zonder afronden
     vooraf; boven 0,5% faalt de proef.

## Beoordeelbare acceptatie

- Bevestiging en een geopend snapshot tonen bij een afgeleide bruto schuld het werkelijke bedrag,
  beide bronwaarden en de formule. Afgeleide nulkwartalen houden hun huidige uitleg.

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
   acceptatie 6. Het verslag noemt de duur en de vijf afgeleide waarden met hun afwijking van
   de gepubliceerde afleiding.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- Grote documenten in delen lezen (meer dan 300.000 tekens). Dit wordt een aparte feature, met
  het werk van run 170 als naslag.
- Tabelstructuur, kolomkoppen en labels over meerdere regels herkennen in PDF-tekst.
- Validatie van de twee EODHD-velden bij andere ondernemingen; de acceptatie onderbouwt alleen
  Ahold. Bij een andere onderneming beoordeelt Erwin de afgeleide waarde in Bevestiging.
- Verbetering van de naamcontrole voor omslagen zonder de geregistreerde naam in de tekst van
  de eerste pagina.
- Bruto schuld zonder leases uit de afzonderlijke componenten (Notes 22, 23 en 26).
- Een volledig snapshot in de live-proef: dat vraagt het hele dossier en is de eigen stap van
  Erwin op `aimm-dev`.
- De V\*-begrippen eenmalige posten, capex naar onderhoud en groei, kredietfaciliteiten en
  segmentcijfers.
