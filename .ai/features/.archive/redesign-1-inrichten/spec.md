# Redesign 1 — Inrichten: de weg naar het eerste snapshot

**Sluit:** geen acceptatie-ID; opdracht 1 uit de
[bouwvolgorde van het redesign](../../../../project/opdrachten/redesign-ui.md#bouwvolgorde).
Bevindingen B5, B6 en B11a uit de [UX-evaluatie](../../../../project/evaluaties/fase-2/ux-ui.md)
en F2 uit de [functionele evaluatie](../../../../project/evaluaties/fase-2/functionaliteit.md).
**Status:** opgesteld op 13 november 2026 en dezelfde dag door Erwin goedgekeurd; daarna
bijgewerkt na de specreview (SR-01 tot en met SR-06).
**Ontwerp:** canvas "AIMM schermen", artboards Dossier-inrichten-nieuw,
Telefoon-Dossier-inrichten-nieuw, Inrichtingsstroom-nieuw en Toestanden-nieuw (blok
"Bevestiging · nog geen boekjaarkalender"). UI-regels: [ui.md](../../../../.claude/rules/ui.md).
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Besluiten

Vastgesteld door Erwin op 13 november 2026. De uitwerking staat in Resultaat.

- Open vragen uit redesign-ui.md: 2 (label = jaar met de meeste dagen), 3 (één knop voor alle
  perioden), 4 (alle ESEF-jaren aangeboden, "klaar" bij de twee laatste) en 5 (ontbrekende
  EODHD-identifier: oorzaak zonder knop) volgen de aanbeveling.
- Het voorgestelde label komt uit Evidence, niet uit het scherm.
- Te doen blijft naast Inrichten staan.
- Een leeg label slaat een periode over.
- Na de review: zonder bruikbare ESEF-jaarperioden is stap 3 geblokkeerd met de oorzaak
  (SR-02).

## Resultaat

Een dossier zonder snapshot toont in het overzicht het blok **Inrichten** met vijf stappen.
Eén stap is de huidige; die springt met een knop naar het juiste onderdeel. Te doen noemt de
oorzaak van een blokkade één keer, en de ontbrekende boekjaarkalender is een punt. Nergens staat
nog "0 van 0". In Bevestiging staat de boekjaarkalender als één tabel met voorgevulde labels en
één knop.

Het dossier blijft de huidige lange pagina; de knoppen springen naar een anker. Tabbladen komen
in opdracht 3.

### 1. Voorgesteld boekjaarlabel (backend)

`PeriodProposal` krijgt `label: str`: het kalenderjaar met de meeste dagen in de periode, begin
en einde inclusief; bij gelijkspel het jaar van de einddatum. `propose_fiscal_years` vult het;
de HTTP-respons van de fiscale kalender en OpenAPI nemen het over. De bevestigingsroute
verandert niet: bevestigd wordt de waarde in het veld.

### 2. Blok Inrichten (overzicht)

Het blok staat in de overzichtskaart op de plek van Kerncijfers zolang de snapshotlijst geladen
en leeg is. Bestaat er een snapshot, dan verdwijnt het blok en staat Kerncijfers er zoals nu.
Is de snapshotlijst niet geladen, dan blijft de bestaande tekst "De snapshots zijn niet
geladen; zie Snapshots." staan.

De kop is "Inrichten" met rechts "stap *n* van 5". De stand volgt alleen uit gegevens die het
dossier al laadt; er komt geen extra request. Voor stap 3 tellen alleen perioden van soort
`boekjaar`, uit kalender en voorstellen samen, elk één keer.

| # | Titel | Klaar als | Tekst bij klaar | Tekst bij nu | Knop |
|---|---|---|---|---|---|
| 1 | Identiteit bevestigen | vandaag een geldige EODHD-identifier én een geldige ESEF-identifier | "EODHD *code* · rapportage-identiteit bevestigd" | "Zoek en bevestig de rapportage-identiteit. Zonder die identiteit is er geen ESEF-data." | Naar Gegevens |
| 2 | Bedrijfsdata importeren | elke dataset heeft een geslaagde import en er is een geldige ESEF-import | "Laatste import *datum en tijd*" | "Haal koersen, dividenden, fundamentals en ESEF-rapportages op." | Naar Bedrijfsdata |
| 3 | Boekjaarkalender bevestigen | er is minstens één boekjaar, en de twee nieuwste boekjaren (of het enige) staan in de kalender | "Boekjaren *oudste*–*nieuwste* bevestigd" | "Bevestig de boekjaren uit ESEF. De labels zijn voorgevuld." | Naar Bevestiging |
| 4 | Waarden bevestigen | geen combinatie heeft `attention` | "*x* van *y* waarden tellen" | "*n* waarden vragen een keuze of een waarneming." | Naar Bevestiging |
| 5 | Snapshot maken | er is een snapshot (het blok verdwijnt) | — | "Leg de bevestigde waarden vast. Daarna staan hier de kerncijfers." | Naar Snapshots |

- **Badges.** De huidige stap heeft badge "nu" (of "geblokkeerd"), een donker nummer en de
  primaire knop. Eerdere stappen hebben badge "klaar". Latere stappen zijn gedempt, zonder badge
  en zonder knop, met "Wacht op stap *n−1*.".
- **Onvolledig snapshot (SR-01).** Is stap 4 de huidige stap, dan zegt stap 5 niet "Wacht op
  stap 4." maar "Kan al: een snapshot mag onvolledig zijn." met een gewone link "Naar
  Snapshots". Er blijft één primaire knop.
- **Geblokkeerd.** Een geblokkeerde stap is de huidige stap met badge "geblokkeerd", een tekst
  met de oorzaak en géén knop:
  - stap 1, EODHD-identifier ontbreekt: "De EODHD-identifier ontbreekt. Die is alleen bij het
    aanmaken van een aandeel vast te leggen.";
  - stap 2, EODHD-sleutel ontbreekt in de API: "De EODHD-sleutel ontbreekt in de API.";
  - stap 3, stap 2 klaar maar geen enkel boekjaar in kalender of voorstellen: "De ESEF-import
    levert geen bruikbare jaarperiode." met een gewone link "Naar Bedrijfsdata" (SR-02).
- **Naar Gegevens** opent de zoekactie van de rapportage-identiteit, zoals de bestaande link
  "Rapportage-identiteit zoeken" in Bedrijfsdata.
- **Laden en fout.** Zolang een benodigd onderdeel laadt, toont het blok alleen `Loading` met
  "Inrichten laden…", zonder stappen. Kon een onderdeel niet laden, dan alleen de tekst "De
  stand is onbekend: *onderdeel* is niet geladen; zie *onderdeel*.". Het onderdeel zelf heeft
  Opnieuw proberen.
- Het blok is een lijst (`ol`) met toegankelijke naam "Inrichten"; de huidige stap heeft
  `aria-current="step"`. De status staat in tekst, niet alleen in kleur.

### 3. Te doen per oorzaak

- **EODHD-identifier ontbreekt:** één punt bij Gegevens, status "ontbreekt", reden "Alleen vast
  te leggen bij het aanmaken van een aandeel.", zonder knop. Er volgen dan geen datasetpunten.
- **Bedrijfsdata:** de datasets die niet actueel zijn, worden één punt "Bedrijfsdata" met
  status "ontbreekt" (als er één ontbreekt) of anders "verouderd". De reden noemt de datasets
  bij naam ("Ontbreekt: Koersen, Dividenden. Verouderd: Fundamentals.") en, als die er is, de
  laatste leveranciersfout. Ontbreekt de EODHD-sleutel in de API, dan is de reden die blokkade.
- **Boekjaarkalender:** één punt bij Bevestiging zolang stap 3 niet klaar is en er voorstellen
  zijn: status "ontbreekt" bij een kalender zonder boekjaar, anders "onvolledig"; reden "*n*
  boekjaren uit ESEF wachten op bevestiging."
- De punten voor de rapportage-identiteit en voor combinaties met `attention` blijven zoals nu.
- **Geen "0 van 0".** De zin over volledigheid ("Dat zegt niets over volledigheid: …") en de
  tegel "bruikbaar *x* / *y*" verschijnen alleen als er combinaties zijn. Zonder combinaties
  toont de tegel "—" met "Nog geen boekjaarkalender".

### 4. Boekjaarkalender als één tabel (Bevestiging)

`fiscal-calendar.tsx` toont de voorstellen als één tabel in een `table-box`, met toegankelijke
naam "Boekjaarkalender":

- Kolommen: **ESEF-jaarperiode** ("2024-12-30 t/m 2025-12-28"), **Rapportages** (mono) en
  **Boekjaarlabel**: een invoerveld, voorgevuld met het voorgestelde label, met toegankelijke
  naam "Boekjaarlabel *periode*".
- Boven de tabel één zin: zonder boekjaar in de kalender "Er is nog geen boekjaarkalender.
  Controleer de voorgestelde labels en bevestig ze."; anders "*n* ESEF-jaarperioden staan nog
  niet in de kalender." Onder de tabel: "Het label is het jaar waarin de meeste dagen van de
  periode vallen. De kerncijfers gebruiken de twee laatste boekjaren."
- Eén primaire knop "*k* boekjaren bevestigen" (bij één: "1 boekjaar bevestigen"), waarbij *k*
  het aantal regels met een niet-leeg label is. Bij *k* = 0 is de knop uitgeschakeld en gaat er
  geen request uit.
- De knop roept de bestaande bevestiging per gekozen periode na elkaar aan, oudste eerst.
  Tijdens het bevestigen zijn knop en velden uitgeschakeld en meldt een `role="status"`
  "Boekjaren bevestigen: *i* van *k* afgehandeld".
- Een mislukte periode krijgt haar melding in de eigen regel; de volgende perioden gaan door.
  Een 401 stopt de reeks direct en vergrendelt, zoals nu.
- Na de reeks worden kalender en Bevestiging één keer opnieuw gelezen. Bevestigde perioden
  verdwijnen uit de tabel. De overige regels houden hun veldwaarde, ook een leeg of aangepast
  label, en een mislukte regel houdt haar melding (SR-03). Alleen een nieuw voorstel krijgt het
  voorgestelde label. Een volgende klik verstuurt dus alleen de regels die nog een label hebben.
- Mislukt het opnieuw lezen, dan verschijnt de bestaande melding met "Status opnieuw lezen";
  die knop leest alleen en verstuurt geen bevestiging.
- Zonder voorstellen blijft de bestaande tekst "Er zijn nog geen bruikbare ESEF-jaarperioden
  beschikbaar om te bevestigen." met haar links.

### 5. ui.md

Toevoegen in [ui.md](../../../../.claude/rules/ui.md), uit de voorstellen van redesign-ui.md:
de badges "klaar" (`badge-ok`), "nu" (`badge-info`) en "geblokkeerd" (`badge-warn`), en de term
**inrichten** (een dossier brengen tot het eerste snapshot). De overige voorstellen horen bij
latere opdrachten.

### 6. Browserscript

`scripts/import-dossier.mjs` (gebruikt door `verify-f2.6-live.sh`) bevestigt de kalender nu via
het formulier per periode. Het gaat over op de tabel en de knop, en controleert het blok
Inrichten op de punten uit de Acceptatietest eigenaar. Het print per stand één regel
`INRICHTEN <stand> …` en maakt een screenshot op 1280 px licht, plus één op 375 px donker bij
stap 3.

In de droge run controleert het daarnaast de bevestigingsreeks met foutinjectie via
`page.route`, zoals het script al doet bij de import (SR-05):

1. Drie gekozen perioden, de middelste krijgt 409: de eerste en derde staan daarna in de
   kalender, de middelste staat nog in de tabel met haar melding en haar label. Een tweede klik
   verstuurt alleen die periode.
2. Eén regel met een leeg label en één met een aangepast label: de lege blijft een voorstel,
   ook na het herlezen; de aangepaste staat met precies die waarde in de kalender.
3. Een 401 op de tweede POST: er volgt geen derde POST en het ontgrendelscherm verschijnt.

Heeft de fixture minder dan drie voorstellen, dan gebruikt het script er zoveel als er zijn en
injecteert het de fout op de laatste.

## Meetbare acceptatie

1. `propose_fiscal_years` geeft voor 2019-12-30 t/m 2021-01-03 het label "2020", voor
   2021-01-04 t/m 2022-01-02 "2021", voor 2024-12-30 t/m 2025-12-28 "2025", en voor
   2023-07-02 t/m 2024-07-01 (183 dagen in elk jaar) "2024" (pytest, zonder database).
2. `GET …/fiscal-calendar` levert per voorstel `label`; de OpenAPI-driftcontrole in `check.sh`
   is groen.
3. Een geladen dossier zonder snapshot toont het blok Inrichten met precies één stap met badge
   "nu" of "geblokkeerd". Bij "nu" heeft alleen die stap een knop; bij "geblokkeerd" heeft het
   blok geen knop. Tijdens laden of na een laadfout toont het blok geen stappen.
4. Na het eerste snapshot staat er geen blok Inrichten meer en staat de tabel Kerncijfers er.
5. Het fictieve demo-aandeel (geen identifiers) toont stap 1 "geblokkeerd" zonder knop, en Te
   doen bevat geen punt met "Importeer de bedrijfsdata".
6. Bij een dossier zonder combinaties komt de tekst "0 van 0" en "bruikbaar 0 / 0" nergens op de
   pagina voor.
7. Eén klik op "*k* boekjaren bevestigen" bevestigt elke periode met een niet-leeg label, met de
   waarde uit het veld. Een periode met een leeg label of een geweigerde periode blijft in de
   tabel staan, met haar veldwaarde.
8. De droge run toont de drie gevallen uit Resultaat §6.
9. `sh scripts/check.sh` is groen; de verify-scripts uit `verify-select.sh` zijn geslaagd.

## Beoordeelbare acceptatie

- Het blok en de kalendertabel lijken op de artboards op 1280 en 375 px, licht en donker; het
  verslag noemt per scherm wat afwijkt en waarom.
- Erwin ziet bij een nieuw dossier zonder uitleg wat de volgende stap is, en dat een onvolledig
  snapshot al kan.
- Te doen leest als een lijst oorzaken, niet als een herhaling van één gevolg.

## Beschermde invarianten

- De API voor bevestigen van een boekjaar, importeren, keuzes en snapshots verandert niet;
  alleen `PeriodProposal` krijgt een veld.
- Het scherm rekent geen bedragen en geen boekjaarlabels; het label komt van de API.
- Een snapshot blijft mogelijk met openstaande punten (stap 4 blokkeert stap 5 niet).
- Bestaande meldingen, rollen en toegankelijke namen blijven, behalve deze, die vervallen of
  wijzigen: de knop "Periode bevestigen", het veld "Boekjaarlabel" (wordt "Boekjaarlabel
  *periode*"), de placeholder "Bijvoorbeeld 2025", de zin "Bevestig een ESEF-jaarperiode met een
  eigen boekjaarlabel." en de reden "Importeer de bedrijfsdata vanuit dit dossier.".
  `import-dossier.mjs` past mee aan; andere tests en scripts steunen er niet op (gecontroleerd
  met `grep` over `frontend/tests` en `scripts`).
- Onopgeslagen notitietekst overleeft vergrendelen, zoals nu.
- Geen nieuwe dependency; kleuren alleen in de tokenblokken.

## Acceptatietest eigenaar

1. Draai in de werkboom van de branch, zonder sleutel:

   ```bash
   sh scripts/verify-f2.6-live.sh --dry-run
   ```

   Verwacht: exit 0 en `F2.6 LIVE DROGE RUN GESLAAGD`. Het log bevat, in deze volgorde:
   `INRICHTEN voor-identiteit stap 1 nu`, `INRICHTEN na-import stap 3 nu`,
   `INRICHTEN na-kalender stap 4 nu` of `stap 5 nu`, en `INRICHTEN na-snapshot geen blok`.
   Bij stap 3 staat in het veld van periode 2024-12-30 t/m 2025-12-28 het label "2025". De drie
   gevallen uit Resultaat §6 staan als geslaagd in het log.
2. Bekijk de screenshots uit stap 1 in `artifacts/verify-f2.6-live-*/` en vergelijk ze met de
   artboards Dossier-inrichten-nieuw, Telefoon-Dossier-inrichten-nieuw en het blok
   "Bevestiging · nog geen boekjaarkalender" van Toestanden-nieuw. Verwacht: geen horizontale
   overloop van de pagina op 375 px; één primaire knop in het blok.
3. Open in de acceptatieomgeving (`ACCEPTANCE_URL`) het dossier van "AIMM Demo-aandeel".
   Verwacht: Inrichten "stap 1 van 5", stap 1 met badge "geblokkeerd" en de tekst over de
   EODHD-identifier, geen knop in het blok; Te doen heeft één punt bij Gegevens voor de
   EODHD-identifier en geen vier punten bij Bedrijfsdata.

## Budget

Herstelrondes: 2

## Buiten deze opdracht

- Tabbladen en adres per onderdeel (opdracht 3); de knoppen springen tot dan naar een anker.
- Laatste notitie en Dekking naast het blok, en het weghalen van de tegels (opdracht 6).
- Nederlandse begripsnamen en samenvoegen per begrip in Te doen (opdracht 6 en 7).
- Periode in gewone notatie en één datumfunctie (opdracht 2); de tabel toont de periode in ISO.
- Na het aanmaken van een aandeel direct naar Inrichten (opdracht 8).
- Een formulier om een ontbrekende EODHD-identifier vast te leggen (eigen todo-regel, open
  vraag 5).
