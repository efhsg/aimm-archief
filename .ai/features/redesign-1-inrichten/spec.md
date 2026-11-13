# Redesign 1 — Inrichten: de weg naar het eerste snapshot

**Sluit:** geen acceptatie-ID; opdracht 1 uit de
[bouwvolgorde van het redesign](../../../project/opdrachten/redesign-ui.md#bouwvolgorde).
Bevindingen B5, B6 en B11a uit de [UX-evaluatie](../../../project/evaluaties/fase-2/ux-ui.md)
en F2 uit de [functionele evaluatie](../../../project/evaluaties/fase-2/functionaliteit.md).
**Status:** opgesteld op 13 november 2026; op 13 november door Erwin goedgekeurd, met de
aanbevelingen bij de open vragen en de keuzes.
**Ontwerp:** canvas "AIMM schermen", artboards Dossier-inrichten-nieuw,
Telefoon-Dossier-inrichten-nieuw, Inrichtingsstroom-nieuw en Toestanden-nieuw (blok
"Bevestiging · nog geen boekjaarkalender"). UI-regels: [ui.md](../../../.claude/rules/ui.md).
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Open vragen uit redesign-ui.md

Deze spec raakt vier open vragen. Erwin beslist; de spec volgt de aanbeveling tot hij anders
kiest.

- **Open vraag 2 — boekjaarlabel voorvullen.** Aanbeveling: het jaar waarin de meeste dagen
  van de periode vallen, bewerkbaar. Bij een gelijk aantal dagen het jaar van de einddatum.
- **Open vraag 3 — alle boekjaren in één keer bevestigen.** Aanbeveling: één knop die de
  bestaande bevestiging per periode na elkaar aanroept en per regel de uitkomst toont.
- **Open vraag 4 — verloop vraagt vijf bevestigde boekjaren.** Aanbeveling: stap 3 biedt alle
  ESEF-jaren aan; "klaar" blijft bij de twee laatste.
- **Open vraag 5 — ontbrekende EODHD-identifier.** Aanbeveling: stap 1 noemt de oorzaak
  zonder knop; een formulier daarvoor is een eigen todo-regel.

## Keuzes ter beoordeling

1. **Het voorgevulde label komt uit de backend.** `propose_fiscal_years` in Evidence levert per
   voorstel een `label`. Het is een domeinregel ("bij welk boekjaar hoort deze periode") en het
   scherm rekent niets. Dit is klein backendwerk: één veld in het contract en OpenAPI, geen
   migratie. Alternatief: de berekening in de frontend; dan is opdracht 10 nog de enige met
   backendwerk, maar rekent het scherm. Aanbeveling: backend.
2. **Te doen blijft naast Inrichten staan.** Het artboard toont tijdens het inrichten geen
   Te doen, maar Laatste notitie en Dekking; die komen pas in opdracht 6. Te doen noemt ook
   punten die geen stap zijn (verouderde bedrijfsdata) en voedt de tellers in de navigatie.
   Alternatief: Te doen verbergen zolang Inrichten staat. Aanbeveling: laten staan.
3. **Een leeg label slaat een periode over.** Met één knop voor alle perioden is er anders geen
   manier om één ESEF-jaar niet te bevestigen. Aanbeveling: overslaan, en de regel blijft
   staan als voorstel.

## Resultaat

Een dossier zonder snapshot toont in het overzicht het blok **Inrichten** met vijf stappen.
Eén stap is de huidige en heeft als enige een knop; die springt naar het juiste onderdeel.
Te doen noemt de oorzaak van een blokkade één keer, en de ontbrekende boekjaarkalender is een
punt. Nergens staat nog "0 van 0". In Bevestiging staat de boekjaarkalender als één tabel met
voorgevulde labels en één knop.

Het dossier blijft de huidige lange pagina; de knoppen springen naar een anker. Tabbladen komen
in opdracht 3.

### 1. Voorgesteld boekjaarlabel (backend)

- `PeriodProposal` in `evidence/contracts.py` krijgt `label: str`: het kalenderjaar met de
  meeste dagen in de periode (begin en einde inclusief); bij gelijkspel het jaar van de
  einddatum. `propose_fiscal_years` vult het; de HTTP-respons van de fiscale kalender neemt het
  over, OpenAPI en `frontend/src/generated/api.ts` worden opnieuw gegenereerd.
- De bevestigingsroute verandert niet: het label dat Erwin bevestigt, komt uit het veld.

### 2. Blok Inrichten (overzicht)

Het blok staat in de overzichtskaart op de plek van Kerncijfers zolang de snapshotlijst geladen
en leeg is. Bestaat er een snapshot, dan verdwijnt het blok en staat Kerncijfers er zoals nu.
Is de snapshotlijst niet geladen, dan blijft de bestaande tekst "De snapshots zijn niet
geladen; zie Snapshots." staan.

De kop is "Inrichten" met rechts "stap *n* van 5". Elke stap heeft een nummer, een titel, een
badge en één regel tekst. De stand volgt alleen uit gegevens die het dossier al laadt; er komt
geen extra request.

| # | Titel | Klaar als | Bron in het dossier | Tekst bij klaar | Tekst bij nu | Knop |
|---|---|---|---|---|---|---|
| 1 | Identiteit bevestigen | vandaag een geldige EODHD-identifier én een geldige ESEF-identifier | het geladen aandeel | "EODHD *code* · rapportage-identiteit bevestigd" | "Zoek en bevestig de rapportage-identiteit. Zonder die identiteit is er geen ESEF-data." | Naar Gegevens |
| 2 | Bedrijfsdata importeren | elke dataset heeft een geslaagde import en er is een geldige ESEF-import | Bedrijfsdata | "Laatste import *datum en tijd*" | "Haal koersen, dividenden, fundamentals en ESEF-rapportages op." | Naar Bedrijfsdata |
| 3 | Boekjaarkalender bevestigen | de twee nieuwste perioden uit kalender en voorstellen samen staan allebei in de kalender (bij minder dan twee: alle) | Bevestiging (fiscale kalender) | "Boekjaren *oudste*–*nieuwste* bevestigd" | "Bevestig de boekjaren uit ESEF. De labels zijn voorgevuld." | Naar Bevestiging |
| 4 | Waarden bevestigen | geen combinatie heeft `attention` | Bevestiging | "*x* van *y* waarden tellen" | "*n* waarden vragen een keuze of een waarneming. Je mag ook een onvolledig snapshot maken." | Naar Bevestiging |
| 5 | Snapshot maken | er is een snapshot (het blok verdwijnt) | Snapshots | — | "Leg de bevestigde waarden vast. Daarna staan hier de kerncijfers." | Naar Snapshots |

- **Huidige stap** is de eerste stap die niet klaar is: badge "nu", donker nummer, primaire knop.
  Eerdere stappen: badge "klaar". Latere stappen: gedempt, zonder badge, met "Wacht op stap
  *n−1*."
- **Geblokkeerd.** Ontbreekt de EODHD-identifier, dan is stap 1 de huidige stap met badge
  "geblokkeerd", de tekst "De EODHD-identifier ontbreekt. Die is alleen bij het aanmaken van een
  aandeel vast te leggen." en géén knop (open vraag 5). Ontbreekt de EODHD-sleutel in de API,
  dan is stap 2 geblokkeerd met "De EODHD-sleutel ontbreekt in de API." en geen knop.
- **Naar Gegevens** opent de zoekactie van de rapportage-identiteit, zoals de bestaande link
  "Rapportage-identiteit zoeken" in Bedrijfsdata.
- **Laden en fout.** Zolang een benodigd onderdeel laadt: `Loading` met "Inrichten laden…".
  Kon een onderdeel niet laden: "De stand is onbekend: *onderdeel* is niet geladen; zie
  *onderdeel*.", naar het voorbeeld van Kerncijfers. Het onderdeel zelf heeft Opnieuw proberen.
- Het blok is een lijst (`ol`) met toegankelijke naam "Inrichten"; de huidige stap heeft
  `aria-current="step"`. De status staat in tekst (badge), niet alleen in kleur.

### 3. Te doen per oorzaak

- **EODHD-identifier ontbreekt:** één punt bij Gegevens, status "ontbreekt", reden "Alleen vast
  te leggen bij het aanmaken van een aandeel.", zonder knop. De vier datasetpunten vervallen dan.
- **Bedrijfsdata:** de datasets die niet actueel zijn, worden één punt "Bedrijfsdata" met
  status "ontbreekt" (als er één ontbreekt) of anders "verouderd". De reden noemt de datasets
  bij naam ("Ontbreekt: Koersen, Dividenden. Verouderd: Fundamentals.") en, als die er is, de
  laatste leveranciersfout. Ontbreekt de EODHD-sleutel in de API, dan is de reden die blokkade.
- **Boekjaarkalender:** één punt bij Bevestiging zolang stap 3 niet klaar is en er voorstellen
  zijn: status "ontbreekt" bij een lege kalender, anders "onvolledig"; reden "*n* boekjaren uit
  ESEF wachten op bevestiging."
- De punten voor de rapportage-identiteit en voor combinaties met `attention` blijven zoals nu.
- **Geen "0 van 0".** De zin over volledigheid ("Dat zegt niets over volledigheid: …") en de
  tegel "bruikbaar *x* / *y*" verschijnen alleen als er combinaties zijn. Zonder combinaties
  toont de tegel "—" met "Nog geen boekjaarkalender".

### 4. Boekjaarkalender als één tabel (Bevestiging)

`fiscal-calendar.tsx` toont de voorstellen als één tabel in een `table-box`, met
toegankelijke naam "Boekjaarkalender":

- Kolommen: **ESEF-jaarperiode** ("2024-12-30 t/m 2025-12-28"), **Rapportages** (mono) en
  **Boekjaarlabel** (invoerveld, voorgevuld met het voorgestelde label, toegankelijke naam
  "Boekjaarlabel *periode*").
- Boven de tabel één zin: zonder kalender "Er is nog geen boekjaarkalender. Controleer de
  voorgestelde labels en bevestig ze."; met kalender "*n* ESEF-jaarperioden staan nog niet in
  de kalender." Onder de tabel: "Het label is het jaar waarin de meeste dagen van de periode
  vallen. De kerncijfers gebruiken de twee laatste boekjaren."
- Eén primaire knop "*n* boekjaren bevestigen" (bij één: "1 boekjaar bevestigen"). Die roept de
  bestaande bevestiging per periode na elkaar aan, oudste eerst; een regel met een leeg label
  wordt overgeslagen (keuze 3).
- Tijdens het bevestigen zijn knop en velden uitgeschakeld en meldt een `role="status"`
  "Boekjaren bevestigen: *k* van *n* afgehandeld". Een mislukte periode krijgt haar melding in
  de eigen regel en de rest gaat door. Een 401 stopt en vergrendelt, zoals nu. Daarna worden
  kalender en Bevestiging één keer opnieuw gelezen; bevestigde perioden verdwijnen uit de tabel.
- Zonder voorstellen blijft de bestaande tekst "Er zijn nog geen bruikbare ESEF-jaarperioden
  beschikbaar om te bevestigen." met haar links.

### 5. ui.md

Toevoegen in [ui.md](../../../.claude/rules/ui.md), uit de voorstellen van redesign-ui.md:

- Badges: "klaar" (`badge-ok`), "nu" (`badge-info`), "geblokkeerd" (`badge-warn`); ook in
  `TONE` in `ui.tsx`.
- Woordenlijst: **inrichten** — een dossier brengen tot het eerste snapshot.

De overige voorstellen (tokens, datumfunctie, periode in gewone notatie, tabbladen, één
primaire knop per onderdeel) horen bij latere opdrachten.

### 6. Browserscript

`scripts/import-dossier.mjs` (gebruikt door `verify-f2.6-live.sh`) bevestigt de kalender nu via
het formulier per periode met "Boekjaarlabel" en "Periode bevestigen". Het script gaat over op
de tabel en de knop, en controleert het blok Inrichten op de punten uit de Acceptatietest
eigenaar. Het print per stand één regel `INRICHTEN <stand> stap <n> <badge>` en maakt een
screenshot op 1280 px licht, plus één op 375 px donker bij stap 3.

## Meetbare acceptatie

1. `propose_fiscal_years` geeft voor 2019-12-30 – 2021-01-03 het label "2020", voor
   2021-01-04 – 2022-01-02 "2021" en voor 2024-12-30 – 2025-12-28 "2025" (pytest, zonder
   database).
2. `GET …/fiscal-calendar` levert per voorstel `label`; de OpenAPI-driftcontrole in `check.sh`
   is groen.
3. Een dossier zonder snapshot toont het blok Inrichten met precies één stap met badge "nu" of
   "geblokkeerd"; alleen die stap heeft een knop.
4. Na het eerste snapshot staat er geen blok Inrichten meer en staat de tabel Kerncijfers er.
5. Het fictieve demo-aandeel (geen identifiers) toont stap 1 "geblokkeerd" zonder knop, en Te
   doen bevat geen punt met "Importeer de bedrijfsdata".
6. Bij een dossier zonder combinaties komt de tekst "0 van 0" en "bruikbaar 0 / 0" nergens op de
   pagina voor.
7. Eén klik op "*n* boekjaren bevestigen" legt alle perioden met een label vast, met de
   voorgevulde labels; een periode met een leeg label blijft een voorstel.
8. `sh scripts/check.sh` is groen; de verify-scripts uit `verify-select.sh` zijn geslaagd.

## Beoordeelbare acceptatie

- Het blok en de kalendertabel lijken op de artboards op 1280 en 375 px, licht en donker; het
  verslag noemt per scherm wat afwijkt en waarom.
- Erwin ziet bij een nieuw dossier zonder uitleg wat de volgende stap is.
- Te doen leest als een lijst oorzaken, niet als een herhaling van één gevolg.

## Beschermde invarianten

- De API voor bevestigen van een boekjaar, importeren, keuzes en snapshots verandert niet;
  alleen `PeriodProposal` krijgt een veld.
- Het scherm rekent geen bedragen en geen boekjaren; het label komt van de API.
- Een snapshot blijft mogelijk met openstaande punten (stap 4 blokkeert stap 5 niet).
- Bestaande meldingen, rollen en toegankelijke namen blijven, behalve deze, die vervallen of
  wijzigen: de knop "Periode bevestigen", de placeholder "Bijvoorbeeld 2025", de zin "Bevestig
  een ESEF-jaarperiode met een eigen boekjaarlabel." en de reden "Importeer de bedrijfsdata
  vanuit dit dossier.". `import-dossier.mjs` past mee aan; andere tests en scripts steunen er
  niet op (gecontroleerd met `grep` over `frontend/tests` en `scripts`).
- Onopgeslagen notitietekst overleeft vergrendelen, zoals nu.
- Geen nieuwe dependency, geen inline `style` behalve voor dynamische waarden, kleuren alleen in
  de tokenblokken.

## Acceptatietest eigenaar

1. Draai in de werkboom van de branch, zonder sleutel:

   ```bash
   sh scripts/verify-f2.6-live.sh --dry-run
   ```

   Verwacht: exit 0 en `F2.6 LIVE DROGE RUN GESLAAGD`. Het log bevat, in deze volgorde:
   `INRICHTEN voor-identiteit stap 1 nu`, `INRICHTEN na-import stap 3 nu`,
   `INRICHTEN na-kalender stap 4 nu` of `stap 5 nu`, en `INRICHTEN na-snapshot geen blok`.
   Bij stap 3 staat in het veld van periode 2024-12-30 t/m 2025-12-28 het label "2025".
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
