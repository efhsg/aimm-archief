# Redesign C3 — Bevestiging

**Sluit:** geen acceptatie-ID; derde deel van bundel C uit de
[bouwvolgorde van het redesign](../../../project/opdrachten/redesign-ui.md#bouwvolgorde).
**Volgt op:** [C2](../.archive/redesign-c2-documenten/spec.md); gebruikt `formatPeriod` uit
[C1](../.archive/redesign-c1-onderdelen/spec.md) en de Nederlandse begripsnamen uit
[B2](../.archive/redesign-b2-overzicht/spec.md).
**Status:** opgesteld op 14 november 2026 en dezelfde dag door Erwin goedgekeurd, met de
aanbevelingen bij de open vragen en de keuzes.
**Ontwerp:** artboards Bevestiging-nieuw, Bevestiging-nieuw-donker, Telefoon-Bevestiging-nieuw
(en -donker), en het blok "Bevestiging · nog geen boekjaarkalender" in Toestanden-nieuw.
Screenshots buiten Git in `/opt/dev/aim/aimm/artifacts/redesign-ui/`; de bouwer kopieert ze bij
de start naar `artifacts/redesign-ui/` in de worktree. UI-regels:
[ui.md](../../../.claude/rules/ui.md).
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Open vragen uit redesign-ui.md

Geen. Wel de open ontwerpkeuze uit de opdracht: op elke regel de knop "Waarneming vastleggen"
oogt druk (keuze 2).

## Keuzes (goedgekeurd)

1. **Toon per boekjaar.** De keuzelijst Toon krijgt als standaard het nieuwste boekjaar en
   daarnaast elk ander boekjaar, "Aandacht nodig" en "Alles". "Keuze nodig" vervalt; "Aandacht
   nodig" dekt het. Een combinatie met een datum in plaats van een boekjaar staat onder "Alles".
2. **Rustiger "Waarneming vastleggen".** Een regel die aandacht vraagt (status ontbrekend,
   keuze nodig of `attention`) krijgt de lichte knop; elke andere regel een tekstlink in de
   secundaire kleur. Zo trekt alleen de regel met werk de aandacht, en blijft vastleggen overal
   mogelijk. Alternatief: de actie alleen op aandachtsregels; dan kan Erwin een bevestigde waarde
   niet meer met een document onderbouwen. Aanbeveling: knop of tekstlink.
3. **Eén blok per regel.** Kiezen, waarneming vastleggen en intrekken openen een blok direct
   onder de regel; er staat er hooguit één open. Het blok voor kiezen toont alle bronwaarden als
   keuzerondjes met hun vindplaats, de bestaande uitleg, het veld Reden en "Keuze opslaan" /
   "Annuleren".

## Resultaat

### 1. Kaart en kop

- Kaart "Bevestiging" met rechts de eenheid ("mln EUR") als alle bedragen die eenheid hebben.
- Werkbalk: "Toon" met de keuzelijst (keuze 1), daarnaast "Boekjaren *eerste*–*laatste*
  bevestigd · *x* van *y* waarden tellen in een nieuw snapshot", rechts "ESEF-controles (*n*)"
  als uitklapbare lijst zoals nu.
- Voetregel: "Een eenduidige ESEF-waarde telt automatisch; EODHD is daarnaast informatief."
- Ontbrekende bronnen en kalendertekorten blijven als melding boven de tabel.

### 2. Tabel

- Kolommen: **Begrip** (Nederlandse naam), **Status** (badge), **ESEF**, **EODHD**,
  **Document** (bedragen rechts in mono, "—" zonder waarde), **In snapshot** ("telt" of
  "telt niet"), en een kolom voor de actie (keuze 2).
- Het jaar staat in de keuzelijst, niet in elke regel; bij "Aandacht nodig" en "Alles" staat het
  boekjaar achter de begripsnaam.
- De reden, controles, ingetrokken waarnemingen en de keuzegeschiedenis staan in het blok van de
  regel (keuze 3), niet in de tabel.
- Op een telefoon wordt elke regel een blok met begrip, status, de drie bronwaarden onder elkaar
  en de actie.

### 3. Blokken per regel

- **Kiezen** (keuze 3): de vraag "Welke waarde telt voor *begrip* *boekjaar*?", per bron een
  keuzerondje met waarde en vindplaats (de link naar de lezer blijft), de bestaande uitleg over
  wat telt, het veld Reden, "Keuze opslaan" en "Annuleren".
- **Waarneming vastleggen**: het bestaande formulier (document, pagina of passage, waarde,
  valuta, corrigeert, reden), in het blok.
- **Intrekken** van een waarneming of keuze: het bestaande formulier met reden, in het blok.
- Een open blok sluit met "Annuleren" of "Sluiten"; een tweede blok openen sluit het eerste.
  Onopgeslagen invoer in een blok vraagt eerst bevestiging, zoals bij een notitie.

### 4. Boekjaarkalender

De tabel uit opdracht 1 toont de periode met `formatPeriod` ("30 dec 2024 – 28 dec 2025").
De toegankelijke naam van het labelveld wordt "Boekjaarlabel *periode in gewone notatie*".

### 5. Tests en scripts

- `scripts/import-dossier.mjs` kiest het boekjaar in Toon, leest de ESEF-waarde uit de cel van
  de regel Netto-omzet, zoekt de kalenderregel op de gewone notatie, en legt in de droge run
  een keuze vast via het nieuwe blok. Het maakt screenshots van Bevestiging op 1280 en 375 px,
  licht en donker, met een open keuzeblok.
- `frontend/tests/document-reader.ts` volgt de vindplaatslink vanuit het keuzeblok.
- Een gevonden extra afhankelijkheid wordt op dezelfde manier aangepast en in het verslag
  genoemd.

## Meetbare acceptatie

1. Bij openen toont Toon het nieuwste boekjaar en staan alleen de combinaties van dat boekjaar in
   de tabel.
2. Elke regel heeft één actie; regels die aandacht vragen een lichte knop, de andere een
   tekstlink.
3. Kiezen in het blok legt de keuze met reden vast; de regel toont daarna de uitkomst van de API:
   ‘telt’ als de API de keuze bruikbaar verklaart (zoals bij een ESEF- of documentwaarde), anders
   ‘telt niet’. Annuleren legt niets vast.
4. Er is hooguit één blok open; met onopgeslagen invoer vraagt een tweede blok eerst
   bevestiging.
5. Een waarneming vastleggen en intrekken werkt via het blok, met de bestaande meldingen.
6. De kalendertabel toont "30 dec 2024 – 28 dec 2025" voor die periode.
7. Op 375 px is `scrollWidth` gelijk aan `innerWidth` op Bevestiging, ook met een open blok.
8. `sh scripts/check.sh` is groen; de verify-scripts uit `verify-select.sh` zijn geslaagd, en
   `sh scripts/verify-f2.6-live.sh --dry-run` slaagt.

## Beoordeelbare acceptatie

- Bevestiging lijkt op de artboards op 1280 en 375 px, licht en donker; het verslag noemt wat
  afwijkt en waarom.
- Per boekjaar is in één blik te zien welke waarden tellen en waar werk ligt.

## Beschermde invarianten

- Geen wijziging aan API, backend of database; de bronregel en wat telt komen van de API.
- Het scherm rekent niets: status, "telt" en wat te kiezen is komen uit de combinaties.
- Bestaande meldingen blijven letterlijk. De optie "Periode *label*" in Toon, de optie "Keuze
  nodig", de lijst "Combinaties" en de per-regel lijst met bronwaarden vervallen; tests en scripts
  die erop steunen passen mee aan.
- Onopgeslagen invoer gaat niet verloren door een tabbladwissel of een tweede blok.
- Geen nieuwe dependency.

## Acceptatietest eigenaar

1. Draai in de werkboom van de branch, zonder sleutel:

   ```bash
   sh scripts/verify-f2.6-live.sh --dry-run
   ```

   Verwacht: exit 0 en `F2.6 LIVE DROGE RUN GESLAAGD`, met de keuze via het blok uit Resultaat
   §5.
2. Vergelijk de screenshots uit stap 1 met Bevestiging-nieuw, Telefoon-Bevestiging-nieuw en de
   donkere varianten. Verwacht: geen overloop; de afwijkingen benoemd, ook de rustiger actie
   (keuze 2).
3. Bereid in de acceptatieomgeving Ahold voor met het bestaande live-script, in de werkboom van de
   branch (gratis openbare bronnen):

   ```bash
   sh scripts/verify-f2.9-acceptance-live.sh
   ```

   Verwacht: exit 0 en `INRICHTING GESLAAGD` met een `DOSSIER=`-regel. Open die URL, tabblad
   Bevestiging. Verwacht: Toon staat op het nieuwste boekjaar; Netto-omzet toont de ESEF-waarde
   "92.352" en "telt". Leg bij Resultaat voor belasting een waarneming vast uit het jaarverslag
   (pagina 3, waarde 2895000001, reden "Proef") en kies daarna die documentwaarde met reden
   "Proef". Verwacht: de regel toont "telt" en de keuze staat in het blok van de regel.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- Een eigen veld `label` in de catalogus.
- Wijzigingen aan de bronregel of aan wat automatisch telt.
