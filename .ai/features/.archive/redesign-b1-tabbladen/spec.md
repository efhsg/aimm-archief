# Redesign B1 — Dossier als tabbladen

**Sluit:** geen acceptatie-ID; eerste deel van bundel B uit de
[bouwvolgorde van het redesign](../../../../project/opdrachten/redesign-ui.md#bouwvolgorde).
Bevindingen B4 en B7a uit de [UX-evaluatie](../../../../project/evaluaties/fase-2/ux-ui.md).
Het tweede deel, het overzicht, staat in [B2](../../redesign-b2-overzicht/spec.md) en volgt hierna.
**Status:** opgesteld op 14 november 2026 en dezelfde dag door Erwin goedgekeurd, met de
aanbevelingen bij de open vragen en de keuzes.
**Ontwerp:** artboards Dossier-nieuw, Telefoon-Dossier-nieuw en hun donkere varianten (kop en
tabbladen). Screenshots buiten Git in `/opt/dev/aim/aimm/artifacts/redesign-ui/`; de bouwer
kopieert ze bij de start naar `artifacts/redesign-ui/` in de worktree. UI-regels:
[ui.md](../../../../.claude/rules/ui.md).
**Besluit van Erwin (13 november 2026):** één onderdeel in beeld, een eigen adres per onderdeel,
alle onderdelen blijven geladen; volgorde Overzicht, Documenten, Notities, Bevestiging,
Snapshots, Bedrijfsdata, Gegevens.
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Open vragen uit redesign-ui.md

Geen.

## Keuzes (goedgekeurd)

1. **Het adres is de hash.** `/aandelen/<id>#bevestiging` opent Bevestiging. Alle bestaande
   links in het dossier (`#bevestiging`, `#gegevens` enzovoort) werken dan ongewijzigd en worden
   tabwissels. Terug en vooruit in de browser wisselen van tabblad. Alternatief: een eigen pad
   per onderdeel (`/aandelen/<id>/bevestiging`); dat vraagt een route per onderdeel en het
   aanpassen van elke link. Aanbeveling: hash.
2. **Links, geen ARIA-tabwidget.** Elk tabblad is een link met een adres in de bestaande
   navigatie "Onderdelen van het dossier"; het actieve heeft `aria-current="page"`. Een
   `tablist` met pijltoetsen past slecht bij tabbladen met een eigen adres. Aanbeveling: links.
3. **De tegels gaan mee in het tabblad Overzicht.** Ze verdwijnen pas in B2. Bovenaan elk
   tabblad zouden ze nu op elk onderdeel herhaald worden.

## Resultaat

### 1. Kop en tabbladen

- Bovenaan het dossier blijven kruimelpad, naam (met "Fictief") en de regel met onderneming,
  ISIN, notering en klasse. Het woord "Aandelendossier" boven de naam vervalt.
- Daaronder één rij tabbladen in de vaste volgorde: **Overzicht, Documenten, Notities,
  Bevestiging, Snapshots, Bedrijfsdata, Gegevens**. Een tabblad met punten in Te doen toont het
  aantal, zoals de huidige navigatie.
- Precies één onderdeel is zichtbaar. De andere blijven gekoppeld en geladen; ze staan
  verborgen met het attribuut `hidden`. Wisselen doet geen nieuw verzoek aan de API en laat
  invoer staan, ook onopgeslagen notitietekst.
- De rij is niet vast bij scrollen. Op een telefoon is het één rij die zelf horizontaal scrolt;
  het actieve tabblad schuift in beeld. De pagina loopt niet over.
- De scroll-spy van de huidige navigatie, `--section-nav-h` en de vaste positie vervallen (B4,
  B7a).

### 2. Adres en wisselen

Eén regel voor elke manier van wisselen: het actieve onderdeel volgt uit de hash.

- Geen of een onbekende hash: Overzicht.
- Een klik op een tabblad, een link `#<onderdeel>` in een onderdeel (Te doen, Inrichten,
  "Gegevens controleren", "Rapportage-identiteit zoeken", de links in de kalender), terug en
  vooruit, en herladen: allemaal via de hash.
- `?document=<id>&positie=<n>` (de vindplaatslink) opent Documenten met de lezer op die plek,
  ook zonder hash.
- Na een wissel via een link in een onderdeel krijgt het nieuwe onderdeel de focus (een element
  met `tabindex="-1"` aan zijn begin), en staat de tabbladrij bovenaan in beeld. Na een klik op
  een tabblad blijft de focus op dat tabblad.

### 3. Vergrendelen

Ongewijzigd: vergrendeld toont `main` de kaart Ontgrendelen met daaronder alleen Notities, op
welk tabblad Erwin ook stond. Na ontgrendelen staat hetzelfde tabblad weer open.

### 4. Tests en scripts

Deze steunen erop dat alle onderdelen tegelijk zichtbaar zijn, en openen voortaan eerst het
tabblad, via een klik of een adres met hash:

| Bestand | Onderdelen |
|---|---|
| `frontend/tests/smoke.spec.ts` | Gegevens (hernoemen) |
| `frontend/tests/notes-lock.ts` | Documenten, Notities |
| `frontend/tests/document-reader.ts` | Documenten, Notities; focus na "Gegevens controleren" |
| `frontend/tests/company-imports.ts` | Bedrijfsdata |
| `scripts/import-dossier.mjs` | Overzicht, Bedrijfsdata, Bevestiging, Snapshots, Gegevens |
| `scripts/company-data-read.mjs` | Bedrijfsdata |
| `scripts/identity-dossier.mjs` | alleen de kop; geen aanpassing verwacht |

Een gevonden extra afhankelijkheid wordt op dezelfde manier aangepast en in het verslag
genoemd.

### 5. ui.md en selectie

- In [ui.md](../../../../.claude/rules/ui.md): **Tabbladen in het dossier** — één onderdeel in
  beeld, alle onderdelen geladen, het adres is de hash; op een telefoon één horizontaal
  schuivende rij. Het woord "dossier" in de woordenlijst wordt "alles over één aandeel, in
  tabbladen".
- In `scripts/verify-select.sh`: `frontend/src/components/dossier-*.tsx` → `verify-browser`.

## Meetbare acceptatie

1. Het dossier toont zeven tabbladen in de vaste volgorde; precies één heeft
   `aria-current="page"` en precies één onderdeel is zichtbaar.
2. `/aandelen/<id>#snapshots` opent Snapshots, ook na herladen; daarna Bevestiging kiezen en
   terug in de browser opent Snapshots weer.
3. Een tabbladwissel doet geen verzoek aan de API (gemeten in de smoketest of een bestaande
   browsertest).
4. Onopgeslagen tekst in een notitie staat er nog na een wissel naar Bevestiging en terug, met
   "Niet opgeslagen".
5. "Gegevens controleren" in Bedrijfsdata en "Naar Bevestiging" in Inrichten openen Bevestiging
   en zetten de focus daar.
6. Een vindplaatslink `?document=…&positie=…` opent Documenten met de lezer op die pagina.
7. Op 375 px is `scrollWidth` gelijk aan `innerWidth`; de tabbladrij scrolt binnen zichzelf en
   staat niet vast bij scrollen.
8. `sh scripts/check.sh` is groen; de verify-scripts uit `verify-select.sh` zijn geslaagd, met de
   aangepaste tests.

## Beoordeelbare acceptatie

- Kop en tabbladen lijken op de artboards op 1280 en 375 px, licht en donker; het verslag noemt
  wat afwijkt en waarom.
- Het dossier voelt als één plek met onderdelen, niet als een lange pagina.

## Beschermde invarianten

- Geen wijziging aan API, backend of database.
- Onopgeslagen notitietekst overleeft vergrendelen, ontgrendelen en elke tabbladwissel.
- Elke bestaande link in het dossier blijft werken.
- Bestaande meldingen, rollen en toegankelijke namen blijven, behalve het woord
  "Aandelendossier" boven de naam.
- Geen nieuwe dependency.

## Acceptatietest eigenaar

1. Draai in de werkboom van de branch, zonder sleutel:

   ```bash
   sh scripts/verify-f2.6-live.sh --dry-run
   ```

   Verwacht: exit 0 en `F2.6 LIVE DROGE RUN GESLAAGD`; de standen van Inrichten en de
   bevestigingsgevallen slagen met tabbladen.
2. Open in de acceptatieomgeving (`ACCEPTANCE_URL`) het dossier van "AIMM Demo-aandeel" op
   1280 px. Klik elk tabblad aan. Verwacht: steeds één onderdeel, de hash in de adresbalk
   wisselt mee. Herlaad op `#gegevens`. Verwacht: Gegevens open. Ga terug in de browser.
   Verwacht: het vorige tabblad.
3. Open Notities, maak een nieuwe notitie en typ een zin zonder op te slaan. Open Bevestiging en
   daarna weer Notities. Verwacht: de zin staat er nog, met "Niet opgeslagen".
4. Maak screenshots van het dossier op 1280 en 375 px, licht en donker, en meet op 375 px
   `scrollWidth` tegen `innerWidth`. Vergelijk kop en tabbladen met de artboards. Verwacht: geen
   overloop; de afwijkingen benoemd.

## Budget

Herstelrondes: 2

## Buiten deze opdracht

- De inhoud van Overzicht: kerncijfers met verloop, dekking, Laatste notitie en het weghalen
  van de tegels ([B2](../../redesign-b2-overzicht/spec.md)).
- De inhoud van de andere onderdelen (bundel C).
