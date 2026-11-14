# Redesign B2 — Overzicht

**Sluit:** geen acceptatie-ID; tweede deel van bundel B uit de
[bouwvolgorde van het redesign](../../../../project/opdrachten/redesign-ui.md#bouwvolgorde).
Bevinding B7 uit de [UX-evaluatie](../../../../project/evaluaties/fase-2/ux-ui.md).
**Volgt op:** [B1 Tabbladen](../redesign-b1-tabbladen/spec.md); start pas na de release daarvan.
**Status:** opgesteld op 14 november 2026 en dezelfde dag door Erwin goedgekeurd, met de
aanbevelingen bij de open vragen en de keuzes.
**Ontwerp:** artboards Dossier-nieuw, Dossier-nieuw-donker, Telefoon-Dossier-nieuw (en
-donker), Dossier-inrichten-nieuw en Telefoon-Dossier-inrichten-nieuw. Koers en Dividend op die
artboards horen bij bundel D. Screenshots buiten Git in
`/opt/dev/aim/aimm/artifacts/redesign-ui/`; de bouwer kopieert ze bij de start naar
`artifacts/redesign-ui/` in de worktree. UI-regels: [ui.md](../../../../.claude/rules/ui.md).
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Open vragen uit redesign-ui.md

- **Open vraag 6 — Laatste notitie.** Aanbeveling: opnemen, uit de lijst die Notities al laadt.
- **Open vraag 11 — kwaliteit van het aandeel.** Aanbeveling: niet nu; het overzicht houdt
  ruimte voor een rij kengetallen onder Kerncijfers.

## Keuzes (goedgekeurd)

1. **Dekking toont de huidige stand, Kerncijfers het snapshot.** Kerncijfers en het verloop komen
   uit het laatste snapshot, zoals nu. Dekking komt uit de combinaties die Bevestiging al laadt;
   die laat zien wat een nieuw snapshot zou bevatten. Een regel onder Dekking zegt dat.
2. **Nederlandse begripsnamen in de frontend.** De catalogus heeft geen korte Nederlandse naam,
   alleen een definitie. Eén tabel in de frontend koppelt elke catalogussleutel aan een naam;
   een onbekende sleutel blijft zichtbaar als sleutel. Alternatief: een veld `label` in de
   catalogus en de API (backendwerk). Aanbeveling: frontend, want het is weergave.
3. **Drie standen in Dekking.** Het artboard toont bruikbaar, keuze nodig en ontbrekend. Een
   combinatie die niet telt zonder te ontbreken (bijvoorbeeld alleen een EODHD-waarde) krijgt
   "telt niet" in plaats van "ontbrekend", zodat het scherm geen ontbrekende waarde meldt die er
   wel is.
4. **Bronverwijzingen bij Laatste notitie vervallen.** De notitielijst heeft geen aantal
   bronverwijzingen; een extra verzoek per notitie is het niet waard.

## Resultaat

### 1. Indeling

- De tegels "In één oogopslag" vervallen (B7).
- Desktop: links het hoofdblok (Inrichten zolang er geen snapshot is, anders Kerncijfers),
  rechts onder elkaar Te doen, Laatste notitie en Dekking. Onder Kerncijfers blijft ruimte voor
  Koers en Dividend (bundel D) en later kengetallen (open vraag 11).
- Telefoon: Te doen, het hoofdblok, Laatste notitie, Dekking.

### 2. Één regel voor elke kaart

Een kaart toont alleen gegevens uit een bron die volledig geladen is. Laadt of herlaadt een bron
waar de kaart op steunt, dan toont de kaart `Loading`. Kon de bron niet laden, dan toont de kaart
"*kaart* is onbekend: *onderdeel* is niet geladen; zie *onderdeel*." Dit geldt voor Inrichten,
Kerncijfers, Te doen, Laatste notitie en Dekking, en voor elke bron: het aandeel, Bevestiging,
Bedrijfsdata, Notities en Snapshots. Het bestaande mechanisme van Inrichten wordt hiervoor
hergebruikt, niet per kaart opnieuw gebouwd.

### 3. Kerncijfers

- Kop "Kerncijfers" met rechts de eenheid ("mln EUR"), als alle getoonde waarden die eenheid
  hebben; anders staat de eenheid per cel, zoals nu.
- Kolommen: **Begrip**, de twee nieuwste boekjaren, **Verloop *eerste*–*laatste***, **Herkomst**.
  Op een telefoon: Begrip, Verloop en het nieuwste boekjaar.
- **Verloop**: per begrip een staafje per boekjaar uit het snapshot, oudste links, het nieuwste
  donker. Staven beginnen bij nul; de hoogte volgt de waarde ten opzichte van de grootste absolute
  waarde in die rij; een negatieve waarde staat onder de nullijn. Inline SVG, geen
  grafiekbibliotheek. Toegankelijke naam met de waarden, bijvoorbeeld "Verloop netto-omzet:
  2024 89.356, 2025 92.352 mln EUR". Met twee boekjaren zijn er twee staafjes (open vraag 4 van
  opdracht 1).
- **Herkomst**: ESEF, EODHD, document of keuze, van de nieuwste waarde. Is die niet bruikbaar,
  dan "—" in de cellen en de status als badge in Herkomst.
- Voetregel: "Snapshot met peildatum *datum*" (`formatDate`), de badge "onvolledig" als het
  snapshot onvolledig is, en rechts de link "Naar Snapshots".

### 4. Te doen

- Kaart met kop "Te doen" en rechts het aantal punten.
- Elk punt: onderdeel (klein), begrip in het Nederlands met periode (keuze 2), statusbadge, de
  reden, en een knop "Naar *onderdeel*". Alleen het eerste punt heeft een primaire knop; de
  andere een lichte knop.
- Punten met hetzelfde begrip en dezelfde reden worden één punt met de boekjaren samen:
  "Leasebetalingen 2021–2025" bij aaneengesloten jaren, anders "2021, 2023".
- De punten per oorzaak uit opdracht 1 blijven.

### 5. Laatste notitie

Kaart met de titel en "Gewijzigd *datum en tijd*" van de laatst gewijzigde notitie uit de lijst
van Notities, en een lichte knop "Openen". Openen gaat naar Notities en opent die notitie, via
dezelfde route als een klik in de lijst (inclusief de vraag bij onopgeslagen tekst). Zonder
notities: "Nog geen notities." met een link "Naar Notities".

### 6. Dekking van de gegevens

- Kop "Dekking van de gegevens" met rechts "*x* van *y* bruikbaar".
- Raster: rijen de vijf begrippen van Kerncijfers, kolommen de vijf nieuwste boekjaren uit
  Bevestiging. Elke cel een teken met tekst voor schermlezers: ✓ bruikbaar (`usable`), ? keuze
  nodig (`choice_needed`, niet bruikbaar), – telt niet (de rest) (keuze 3). Kleur volgt de
  badgekleuren; het teken draagt de betekenis.
- Legenda onder het raster, en de regel "Huidige stand; een nieuw snapshot legt deze vast."
- Zonder boekjaarkalender: "Verschijnt zodra de boekjaarkalender is bevestigd."

### 7. Browserscript

`scripts/import-dossier.mjs` controleert na het snapshot in de droge run: Kerncijfers met een
verloop per begrip, Te doen, Dekking met "*x* van *y* bruikbaar", en geen tegels. Het maakt
screenshots van het Overzicht op 1280 en 375 px, licht en donker.

### 8. ui.md

In [ui.md](../../../../.claude/rules/ui.md), uit de voorstellen van redesign-ui.md:

- **Grafiek**: staven beginnen bij nul; een grafiek heeft een toegankelijke naam met de waarden;
  kleur draagt geen betekenis zonder teken of tekst; het scherm tekent alleen waarden die de API
  levert en rekent geen nieuwe waarden uit.
- **Begripsnamen in het Nederlands** in Te doen, Bevestiging en Snapshots, via de ene tabel in
  de frontend.
- Woordenlijst: **verloop** (de waarden van één begrip over de boekjaren), **dekking** (per
  begrip en boekjaar of de waarde bruikbaar is), **telt / telt niet** (of een waarde in een
  nieuw snapshot komt).

## Meetbare acceptatie

1. Het Overzicht heeft geen tegels meer.
2. Met een snapshot toont Kerncijfers per begrip zoveel staafjes als het snapshot boekjaren
   heeft, met een toegankelijke naam die elke waarde noemt; zonder snapshot staat Inrichten er,
   zoals in opdracht 1.
3. Laadt Bevestiging opnieuw (bijvoorbeeld na het bevestigen van een boekjaar), dan tonen Te doen
   en Dekking `Loading` en geen oude stand; dezelfde proef voor Notities en Laatste notitie.
4. Twee combinatiepunten met hetzelfde begrip en dezelfde reden over 2024 en 2025 worden één
   punt "… 2024–2025".
5. Openen bij Laatste notitie opent Notities met die notitie; met onopgeslagen tekst in een
   andere notitie verschijnt eerst de bestaande vraag.
6. Dekking toont het aantal bruikbare cellen gelijk aan het aantal combinaties met `usable` in
   het raster.
7. Op 375 px is `scrollWidth` gelijk aan `innerWidth` op het Overzicht, met en zonder snapshot.
8. `sh scripts/check.sh` is groen; de verify-scripts uit `verify-select.sh` zijn geslaagd.

## Beoordeelbare acceptatie

- Het Overzicht lijkt op Dossier-nieuw en Dossier-inrichten-nieuw (zonder Koers en Dividend) op
  1280 en 375 px, licht en donker; het verslag noemt wat afwijkt en waarom.
- In één blik is te zien wat de kerncijfers zijn, wat er te doen is en hoe compleet de gegevens
  zijn.

## Beschermde invarianten

- Geen wijziging aan API, backend of database.
- Kerncijfers tonen alleen waarden uit het snapshot; geen herberekening, geen afronding buiten
  de bestaande weergave in miljoenen.
- Inrichten, Te doen per oorzaak en de laadregels uit opdracht 1 blijven gelden.
- Bestaande meldingen, rollen en toegankelijke namen blijven, behalve de groep "In één
  oogopslag" en de tegels. Tests en scripts die erop steunen passen mee aan.
- Geen nieuwe dependency; geen grafiekbibliotheek.

## Acceptatietest eigenaar

1. Draai in de werkboom van de branch, zonder sleutel:

   ```bash
   sh scripts/verify-f2.6-live.sh --dry-run
   ```

   Verwacht: exit 0 en `F2.6 LIVE DROGE RUN GESLAAGD`. Het script controleert na het snapshot
   Kerncijfers met verloop, Te doen en Dekking, en maakt screenshots van het Overzicht op 1280 en
   375 px, licht en donker.
2. Vergelijk die screenshots met Dossier-nieuw, Telefoon-Dossier-nieuw en de donkere varianten.
   Verwacht: dezelfde indeling zonder Koers en Dividend; de afwijkingen benoemd.
3. Open in de acceptatieomgeving (`ACCEPTANCE_URL`) het dossier van "AIMM Demo-aandeel". Maak
   in Notities een notitie met titel "Proef" en sla op. Open Overzicht. Verwacht: Laatste
   notitie "Proef" met tijdstip; Openen opent die notitie in Notities.

## Budget

Herstelrondes: 2

## Buiten deze opdracht

- Koers en Dividend (bundel D).
- Kengetallen over kwaliteit (open vraag 11, fase 3).
- Een veld `label` in de catalogus; de frontendtabel kan later vervallen als de API namen levert.
