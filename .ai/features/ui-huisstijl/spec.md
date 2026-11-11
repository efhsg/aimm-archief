# UI huisstijl — De schermen van AIMM in de stijl van aim_old

**Status:** opgesteld op 11 november 2026; ter beoordeling door Erwin, met de keuzes hieronder.
Staat los van de functionele specs; zie Volgorde. De [todo](../../../project/aimm_todo.md)
beheert de bouwvolgorde.
**Plan:** [MVP §2](../../../project/aimm_mvp.md): een sobere webinterface. Alleen vormgeving;
gedrag, API en teksten blijven gelijk, behalve waar Resultaat iets noemt.
**Bron:** de admin-UI van aim_old: `yii/web/css/tokens.css` (v1.2.0), `yii/web/css/admin.css`,
`yii/src/views/layouts/main.php` en `docs/design/frontend/frontend_redesign.md`. Wat nodig is,
staat hieronder; de bouwer heeft aim_old niet nodig.
**Ontwerp:** canvas "AIMM schermen" van de eigenaar, met zeven schermen
(<https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr>). Het canvas staat niet in de repository;
deze spec is leidend.
**Bronnen:** [implementatieplan §4, frontend](../../../project/aimm_implementation_plan.md#frontend-en-api);
[testing](../../../.claude/rules/testing.md).
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes ter beoordeling

1. **Huisstijl van aim_old**: kleuren, typografie, ruimte, kaarten, tabellen, badges en knoppen.
   Twee kleuren donkerder voor AA-contrast: secundaire tekst `#4d6c79` (was `#5a7a88`, faalt op
   de paginakleur) en waarschuwingstekst `#8a6508` (was `#b8860b`, faalt op zijn achtergrond).
2. **Gewone CSS**: één `globals.css` met tokens als custom properties en een kleine set klassen.
   Geen CSS-framework of componentbibliotheek, zoals het implementatieplan vraagt.
3. **Lettertypen lokaal**: Inter (400, 500, 600, 700) en IBM Plex Mono (400, 500) via
   `@fontsource`-pakketten met exacte versies in pnpm. Geen request naar Google of een andere host.
4. **Donker volgt het systeem**, zoals nu (`prefers-color-scheme`), met de donkere tokens van aim_old.
5. **Het dossier blijft één pagina.** Een sectienavigatie met ankers, geen tabbladen: elk
   onderdeel blijft geladen en houdt zijn toestand.

## Resultaat

### 1. Tokens en basis

In `frontend/src/app/globals.css`, op `:root` (licht) en onder `prefers-color-scheme: dark`:

| Token | Licht | Donker | Gebruik |
|---|---|---|---|
| `--brand` / `--brand-hover` | `#1a4a55` / `#153d47` | gelijk | primaire knop, links, actief |
| `--brand-dark` | `#0d2a32` | gelijk | voettekst |
| `--text` / `--text-2` | `#1a3540` / `#4d6c79` | `#e8eef0` / `#a0b4bc` | tekst / secundair |
| `--page` / `--surface` / `--elevated` / `--muted` | `#f0f4f5` / `#fff` / `#f8fafa` / `#e6eef0` | `#0d1a1f` / `#152328` / `#1a3038` / `#1a3540` | vlakken |
| `--border` / `--border-subtle` | `#d0dce0` / `#e6eef0` | `#2a4a55` / `#1a3540` | lijnen |
| `--ok` + `-bg` | `#3b755f` + `#e8f0ec` | `#6fb597` + `#1a2f28` | geslaagd |
| `--warn` + `-bg` | `#8a6508` + `#fdf6e3` | `#d9b45a` + `#2c2614` | aandacht |
| `--err` + `-bg` | `#a5443f` + `#f5e8e7` | `#e08a84` + `#2a1f1e` | fout, ontbrekend |
| `--info` + `-bg` | `#1a4a55` + `#e6eef0` | `#8fd0e2` + `#1a3540` | informatief |
| `--focus` | `rgba(74,184,213,.6)` | gelijk | focusring 3 px, offset 2 px |

Ruimte in stappen van 4 px; radius 8 px (knop, veld), 12 px (kaart), rond (badge); schaduw
`0 1px 2px rgba(26,53,64,.05)`. Tekst 15 px Inter; getallen, identifiers (ISIN, LEI, ticker,
bestandsnaam van een back-up) en uitgelezen tekst in IBM Plex Mono met `tabular-nums`.
Klikdoelen minstens 44 px hoog, behalve kleine knoppen (32 px) in een rij. `prefers-reduced-motion`
schakelt overgangen uit. Kleuren staan alleen in de tokens.

### 2. Klassen

`container` (max. 1280 px, zijmarge 24 px; 16 px onder 480 px), `page-head`, `card` met
`card-h`, `card-b` en `card-note`, `btn` met `btn-primary`, `btn-secondary`, `btn-danger` en
`btn-sm`, `badge` met `badge-ok`, `badge-warn`, `badge-err`, `badge-info` en `badge-neutral`,
`field-label`, `input`, `select`, `detail` (een `dl` in twee kolommen), `table` (kop op
`--elevated`, regels met `--border-subtle`, `num` rechts uitgelijnd), `table-box` (horizontaal
scrollen), `rows` (een lijst als tabelregels), `alert`, `mono`, `muted` en `visually-hidden`.
De huidige klasse `label` (een kader rond "Fictief") wordt `badge badge-neutral`.

Statussen krijgen een badge; de tekst blijft gelijk en draagt de betekenis:

| Badge | Teksten |
|---|---|
| `badge-ok` | bevestigd, extractie gereed, Actueel, Gepubliceerd |
| `badge-info` | leidend, bezig, valuta en notering |
| `badge-neutral` | één bron, brontype, Fictief, aantal |
| `badge-warn` | keuze nodig, conflict, geen tekst, Verouderd, ingetrokken |
| `badge-err` | ontbrekend, ongeldig, mislukt, Ontbreekt |

### 3. Schermen

- **Kader** (`app/layout.tsx`): kop met het logo hieronder, "AIMM" en de regel
  "Aandelendossier en analyse", en hoofdmenu Aandelen, Nieuw aandeel, Beheer (`aria-current`
  op de actieve pagina); voettekst op `--brand-dark` met "AIMM — lokaal, één gebruiker".
  `<main>` blijft per pagina; **Vergrendelen** blijft binnen `<main>`. Het logo is ook `app/icon.svg`:

  ```svg
  <svg viewBox="0 0 32 32" width="32" height="32" xmlns="http://www.w3.org/2000/svg">
    <path fill="#1a4a55" d="M16 2L4 28h6l6-14 6 14h6L16 2zm0 8l4 10h-8l4-10z"/>
    <path fill="#4ab8d5" d="M14 18l-3 3 5 5 10-12-3-2-7 8-2-2z"/>
  </svg>
  ```

- **Ontgrendelen**: een gecentreerde kaart van hoogstens 420 px met logo, kop, uitleg, melding
  en veld; de sleutel in Plex Mono.
- **Aandelen**: paginakop met **Nieuw aandeel** en **Vergrendelen**; daarnaast twee kaarten:
  de lijst (naam vet, notering en ISIN in mono, de gekozen regel met `--info-bg`) en Details
  (kop niveau 3, `detail`, notering als blok, naamveld met **Opslaan**, knop "Dossier openen").
  Onder 1024 px staan ze onder elkaar.
- **Aandeel aanmaken**: smalle kolom (960 px) met twee genummerde kaarten, "1 Zoeken" (veld,
  resultaten als `table` in een `table-box`) en "2 Gegevens" (fieldsets Effect en Notering als
  raster van velden; acties rechts onder).
- **Dossier**: kruimelpad, eyebrow "Aandelendossier", de naam van het aandeel als `h1`, daaronder
  onderneming, ISIN en badges voor notering, klasse en rapportage-identiteit. Dan een
  sectienavigatie (`nav` "Onderdelen van het dossier", ankers, actieve sectie gemarkeerd,
  terugloop naar meerdere regels op een telefoon) en per onderdeel een kaart: Aandeel en
  Rapportage-identiteit naast elkaar vanaf 1024 px, dan Documenten, Bedrijfsdata en Bevestiging.
  Staan bij het bouwen al Notities, Snapshots of het zoekveld op `main`, dan krijgen die
  dezelfde vorm (canvas).
- **Documenten**: twee toevoegformulieren naast elkaar op `--elevated`; de lijst blijft een
  `ul` met per document de bestandsnaam als knop, badges (brontype, extractie, ingetrokken),
  herkomst en acties rechts; de lezer als omkaderd blok met een balk (Vorige, paginaveld, totaal,
  Volgende, "Fysieke pagina in de PDF") en de tekst in Plex Mono.
- **Bedrijfsdata**: `table` per notering met caption, actualiteit als badge.
- **Bevestiging**: een werkbalk met filter en ESEF-controles; per combinatie een regel met begrip
  in mono, periode, statusbadge en per bron de waarde in mono met vindplaats; het formulier voor
  waarneming of keuze als omkaderd blok op `--elevated` in die regel.
- **Beheer**: kaart Back-ups met **Back-up maken** in de kop, uitleg, taakstatus, `table`; de
  herstelvraag als omkaderd blok in foutkleur met **Bevestig herstel** als `btn-danger`.

### 4. Documentatie

README: een korte alinea over de huisstijl en dat kleuren alleen in de tokens staan.

## Volgorde

Bouw na of naast de functionele specs. Raakt een functionele branch dezelfde componenten,
dan neemt de tweede die landt de vorm of de functie van de eerste over bij het bijwerken met `main`.

## Budget

Herstelrondes: 2

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0; de controles uit `sh scripts/verify-select.sh`
   eindigen met exit 0, inclusief de Playwright-tests en de browserscripts in `scripts/*.mjs`.
2. `git diff --stat main...HEAD -- frontend/tests scripts backend` is leeg: tests, scripts en
   backend wijzigen niet.
3. Kleuren alleen in de tokens: `grep -rnE '#[0-9a-fA-F]{3,8}\b|rgba?\(' frontend/src` vindt
   alleen regels in de tokenblokken van `globals.css` en in `app/icon.svg`.
4. Geen externe host: de build van `web` bevat geen `fonts.googleapis.com` of `fonts.gstatic.com`
   (`grep -r` op `.next` in het image), en de lettertypen komen van de eigen origin.
5. Contrast: elk paar tekst/achtergrond uit de tokentabel (tekst, tekst-2 en de vier
   statuskleuren op hun `-bg` en op `--surface`), licht en donker, haalt 4,5:1. Het verslag toont
   de berekende waarden; het proefscript staat in `artifacts/`.

## Beoordeelbare acceptatie

- Elk scherm volgt het canvas; afwijkingen staan met reden in het verslag.
- De CSS blijft klein en leesbaar; geen inline `style` behalve voor dynamische waarden.
- Rollen, toegankelijke namen, kopniveaus en zichtbare teksten waarop tests en scripts steunen,
  zijn ongewijzigd. Nieuw zijn alleen het kader, de `h1` van het dossier, de sectienavigatie en
  de knop "Dossier openen".
- Focus is zichtbaar op elk bedienbaar element; geen informatie alleen in kleur.

## Beschermde invarianten

- Geen wijziging aan backend, API, OpenAPI-typen, tests of scripts.
- Geen nieuw gedrag: geen extra requests, geen gewijzigde formulieren of foutafhandeling.
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd.

## Acceptatietest eigenaar

Browsercontrole in de acceptatieomgeving van de branch (`ACCEPTANCE_URL`), op 1280 en 375 px
breed, licht en donker (via de systeeminstelling of de emulatie van de browser). Geen sleutel en
geen betaalde request.

1. Open de app vergrendeld. Verwacht: de kaart Ontgrendelen; een foute sleutel toont de melding
   in foutkleur.
2. Ontgrendel. Verwacht: kop met logo en menu, Aandelen met lijst en Details; op 375 px onder
   elkaar en zonder horizontaal scrollen van de pagina.
3. Maak het aandeel Ahold Delhaize handmatig aan (ISIN NL0011794037, Gewoon, XAMS AD in EUR).
   Verwacht: twee genummerde kaarten; na aanmaken het dossier met de naam als kop.
4. Voeg het jaarverslag toe vanaf
   `https://media.aholddelhaize.com/media/xiknotj4/financial-statements-and-sustainability-notes.pdf`,
   brontype jaarverslag; open na `gereed` de lezer op pagina 3. Verwacht: badges voor brontype en
   extractie, de lezer als omkaderd blok met mono tekst.
5. Gebruik de sectienavigatie naar Bevestiging en terug. Verwacht: de pagina springt naar het
   onderdeel; de actieve sectie is gemarkeerd.
6. Open Beheer en klik Herstellen bij een back-up, daarna Annuleren. Verwacht: het omkaderde
   herstelblok met de rode knop; na Annuleren is het weg.
7. Tab door één scherm. Verwacht: een zichtbare focusring op elk element.

Akkoord als elke stap de verwachte uitkomst heeft, in beide breedtes en beide kleurmodi.

## Buiten deze opdracht

- Een eigen thema-schakelaar, animaties, grafieken of een dashboard.
- Nieuwe functies, zoals een filter in de aandelenlijst of tabbladen in het dossier.
- De pdf-rapportstijl van aim_old.
