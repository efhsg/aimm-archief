# Redesign C2 — Documenten en lezer

**Sluit:** geen acceptatie-ID; tweede deel van bundel C uit de
[bouwvolgorde van het redesign](../../../../project/opdrachten/redesign-ui.md#bouwvolgorde).
Bevindingen B9 en B10 uit de [UX-evaluatie](../../../../project/evaluaties/fase-2/ux-ui.md).
**Volgt op:** [C1](../redesign-c1-onderdelen/spec.md) (`formatPeriod` en de regels uit A).
**Status:** opgesteld op 14 november 2026 en dezelfde dag door Erwin goedgekeurd, met de
aanbevelingen bij de open vragen en de keuzes.
**Ontwerp:** artboards Documenten-nieuw, Documenten-nieuw-donker, Telefoon-Documenten-nieuw (en
-donker), Telefoon-Documentenlijst-nieuw, en de blokken Documenten in Toestanden-nieuw.
Screenshots buiten Git in `/opt/dev/aim/aimm/artifacts/redesign-ui/`; de bouwer kopieert ze bij
de start naar `artifacts/redesign-ui/` in de worktree. UI-regels:
[ui.md](../../../../.claude/rules/ui.md).
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Open vragen uit redesign-ui.md

Geen.

## Keuzes (goedgekeurd)

1. **De bestandsnaam opent de lezer.** De knop "Tekst lezen" per document vervalt; de
   bestandsnaam is een knop met die naam als toegankelijke naam. `document-reader.ts` gebruikt
   "Tekst lezen" dertien keer en past mee aan. Alternatief: de knop "Tekst lezen" houden naast de
   naam; dat is drukker dan het artboard. Aanbeveling: bestandsnaam.
2. **De knop in de lezer houdt de naam "Tekst sluiten".** Het artboard toont "Sluiten"; de
   langere naam zegt wat er sluit en tests steunen erop. Zichtbaar staat "Sluiten", de
   toegankelijke naam is "Tekst sluiten" (de zichtbare tekst zit erin).

## Resultaat

### 1. Indeling

- Bovenaan het zoekveld "Zoeken in documenten" met de knop Zoeken, over de breedte.
- Desktop met een geopend document: links de lijst van 360 px, rechts de lezer over de rest van
  de breedte (B9). Zonder geopend document krijgt de lijst de hele breedte.
- Telefoon: de lijst; een geopend document opent de lezer over de volle breedte, met
  "Tekst sluiten" terug naar de lijst.

### 2. Lijst

- Kaart "Alle documenten" met rechts de lichte knop **Document toevoegen**. Die opent de twee
  bestaande formulieren "Bestand toevoegen" en "Toevoegen vanaf URL" in de kaart, met hun
  huidige velden, knoppen en meldingen, plus "Annuleren" (B10). Het native bestandsveld krijgt
  een eigen label "Kies een bestand", zodat de browsertekst niet de enige uitleg is.
- Per document: de bestandsnaam (keuze 1), dan "*brontype* · *soort* · *grootte* · *aantal*
  pagina's of passages", dan "Toegevoegd *datum en tijd*" met de extractiebadge.
- Alleen bij het geopende document staan de acties: Opnieuw uitlezen, Brontype wijzigen en
  Verwijderen (die laatste niet gevuld). Bij de andere documenten geen acties.
- Een ingetrokken document blijft in de lijst met de badge "ingetrokken" en "Ingetrokken op …".

### 3. Lezer

- Kop met de bestandsnaam in mono en rechts "Tekst sluiten" (keuze 2).
- Een vaste balk met Vorige, het veld Pagina (of Passage), "van *n*", Volgende en rechts
  "Fysieke pagina in de PDF".
- De tekst staat in een vlak met een vaste hoogte (de rest van het scherm, minstens 480 px) en
  eigen verticale scroll; de balk blijft in beeld.
- Lange regels breken af in plaats van weg te lopen (B9): de PDF-tekst behoudt spaties en
  regeleinden, maar breekt een te lange regel af. Tabellen in een HTML-document scrollen in hun
  eigen kader, zoals nu ("Tabel … verschuiven").

### 4. Tests

`frontend/tests/document-reader.ts` en `frontend/tests/notes-lock.ts` openen een document via de
bestandsnaam en openen de formulieren eerst met "Document toevoegen". Andere namen blijven.
In `scripts/verify-select.sh` komt `frontend/src/components/document-reader.tsx` →
`verify-browser`; dat pad selecteert nu geen controle.

## Meetbare acceptatie

1. Zonder geopend document toont de lijst geen acties Opnieuw uitlezen, Brontype wijzigen of
   Verwijderen.
2. Op 1280 px met een geopend document is de lijst 360 px breed en vult de lezer de rest.
3. In de lezer heeft geen regel van de PDF-tekst een breedte groter dan het tekstvlak
   (`scrollWidth` van het tekstvlak gelijk aan `clientWidth`).
4. Na scrollen in de tekst staat de balk met Vorige en Volgende nog in beeld.
5. De formulieren "Bestand toevoegen" en "Toevoegen vanaf URL" verschijnen pas na "Document
   toevoegen" en werken met hun bestaande meldingen.
6. Op 375 px is `scrollWidth` gelijk aan `innerWidth` op het tabblad Documenten, met en zonder
   geopend document.
7. `sh scripts/check.sh` is groen; de verify-scripts uit `verify-select.sh` zijn geslaagd, met de
   aangepaste tests.

## Beoordeelbare acceptatie

- Documenten en lezer lijken op hun artboards op 1280 en 375 px, licht en donker; het verslag
  noemt wat afwijkt en waarom.
- Een pagina van een jaarverslag is te lezen zonder zijwaarts te scrollen.

## Beschermde invarianten

- Geen wijziging aan API, backend of database.
- De vindplaatslink `?document=…&positie=…` opent Documenten met de lezer op die plek.
- Bestaande meldingen, rollen en toegankelijke namen blijven, behalve de knop "Tekst lezen"
  (keuze 1) en de altijd zichtbare formulieren.
- Uitgelezen tekst blijft tekst: geen HTML uit een document wordt uitgevoerd.
- Geen nieuwe dependency.

## Acceptatietest eigenaar

1. Open in de acceptatieomgeving (`ACCEPTANCE_URL`) het dossier van "AIMM Demo-aandeel",
   tabblad Documenten, op 1280 px. Klik "Document toevoegen", kies "Toevoegen vanaf URL" en haal
   op: `https://media.aholddelhaize.com/media/xiknotj4/financial-statements-and-sustainability-notes.pdf`
   (dezelfde URL als `scripts/verify-f2.9-acceptance-live.sh`). Verwacht: het document staat in
   de lijst; na het uitlezen de badge "extractie gereed".
2. Klik de bestandsnaam en ga naar pagina 3. Verwacht: de lijst links 360 px, de lezer rechts,
   geen regel die rechts wegloopt; na scrollen staat de paginabalk nog in beeld.
3. Maak screenshots op 1280 en 375 px, licht en donker, met en zonder geopend document, en meet
   op 375 px `scrollWidth` tegen `innerWidth`. Vergelijk met de artboards. Verwacht: geen
   overloop; de afwijkingen benoemd.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- Zoeken in documenten zelf; alleen de plek van het veld verandert.
- Bevestiging ([C3](../../redesign-c3-bevestiging/spec.md)).
