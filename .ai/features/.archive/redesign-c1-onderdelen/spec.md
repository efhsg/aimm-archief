# Redesign C1 — Bedrijfsdata, Snapshots, Gegevens en Notities

**Sluit:** geen acceptatie-ID; eerste deel van bundel C uit de
[bouwvolgorde van het redesign](../../../../project/opdrachten/redesign-ui.md#bouwvolgorde).
Bevindingen B3 (technische ID's), B8 en B11 uit de
[UX-evaluatie](../../../../project/evaluaties/fase-2/ux-ui.md), en de bevinding over Snapshots
daar.
**Volgt op:** [B2 Overzicht](../redesign-b2-overzicht/spec.md), gereleased in run 141. C2 (Documenten) en C3
(Bevestiging) volgen hierna.
**Status:** opgesteld op 14 november 2026 en dezelfde dag door Erwin goedgekeurd, met de
aanbevelingen bij de open vragen en de keuzes. Statusregel van Bedrijfsdata vereenvoudigd na run
142 (keuze 3), besluit van Erwin op 14 november. Keuzes 4 en 5 na run 143, besluit van Erwin
op 14 november.
**Ontwerp:** artboards Bedrijfsdata-nieuw, Snapshots-nieuw, Gegevens-nieuw, Notities-nieuw en hun
telefoonvarianten, plus de blokken Bedrijfsdata, Snapshots en Notities in Toestanden-nieuw.
Screenshots buiten Git in `/opt/dev/aim/aimm/artifacts/redesign-ui/`; de bouwer kopieert ze bij
de start naar `artifacts/redesign-ui/` in de worktree. UI-regels:
[ui.md](../../../../.claude/rules/ui.md).
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Open vragen uit redesign-ui.md

- **Open vraag 8 — "Onderzoeksvraag" wordt "Titel".** Aanbeveling: wijzigen.

## Keuzes (goedgekeurd)

1. **Meldingen van een import in deze sessie blijven letterlijk.** De samenvatting na een
   import ("Afgehandeld: 5 van 5", "eod: geslaagd", "niet uitgevoerd", "Uitkomst onbekend" en de
   andere) blijft zoals hij is; tests en scripts steunen erop. Nieuw is dat hij pas verschijnt na
   een import in deze sessie (B8). Daarvoor staat er een statusregel over de opgeslagen stand.
2. **Eén functie voor een periode.** `formatPeriod(start, end)` in `ui.tsx` geeft
   "30 dec 2024 – 28 dec 2025". De regel in `ui.md` dat een periode ISO mag blijven, vervalt.
   C1 past hem toe op zijn eigen schermen; C3 doet dat in Bevestiging en de kalendertabel.
3. **De statusregel leidt niets af uit eerdere pogingen.** Run 142 probeerde in de frontend te
   bepalen welke mislukte ESEF-poging nog telt; drie reviews vonden drie randgevallen. Welke
   fout nog open staat, is domeinkennis van de API. De statusregel volgt daarom alleen de
   actualiteit die de API levert. Een open fout na heropenen tonen vraagt een veld in de API;
   dat is een eigen opdracht.
4. **De juridische naam alleen uit een zoekactie in deze sessie.** De API bewaart de juridische
   naam niet bij de bevestigde identifier. Na zoeken en bevestigen blijft de naam zichtbaar
   binnen dezelfde sessie; daarbuiten staat er "Niet opgeslagen; zichtbaar na opnieuw zoeken".
   Blijvende opslag van de naam is een aparte API-opdracht, buiten C1.
5. **Het ESEF-bereik is een periode, geen boekjaarlabel.** Run 143 leidde boekjaren af uit het
   periode-einde; bij een boekjaar van 53 weken gaf dat een ander label dan de API. Het scherm
   rekent daarom geen boekjaarlabel uit: het toont `formatPeriod` met het vroegste periodebegin
   en het laatste periode-einde van de rapportages, plus hun aantal.

## Resultaat

### 1. Bedrijfsdata (`company-data.tsx`)

- Kaart "Bedrijfsdata" met rechts de lichte knop "Alle bedrijfsdata importeren".
- **Statusregel** onder de kop (keuze 3), alleen uit wat de API per dataset levert
  (`freshness`, `current_until`, `last_success`): "Alle datasets actueel · laatste import
  *datum en tijd*", of "Ontbreekt: *datasets*. Verouderd: *datasets*.". De regel kijkt
  niet naar mislukte pogingen (`last_failure`, `attempts`). Geen "niet uitgevoerd" zonder import
  in deze sessie (B8).
- **Laatste fout per regel.** Heeft een dataset een `last_failure` die nieuwer is dan zijn
  `last_success`, dan staat in die regel "Laatste poging mislukt op *datum en tijd*: *reden*".
  Voor ESEF geldt dit niet per rapportage; mislukte ESEF-pogingen staan alleen in de samenvatting
  na een import in deze sessie.
- **Tabel** met kolommen **Dataset** (Koersen, Dividenden, Splitsingen, Fundamentals, ESEF),
  **Opgeslagen bereik** (`formatPeriod`), **Laatste import** (`formatDateTime`), **Feiten**
  (rechts, mono), **Actueel tot** (`formatDate`), en per regel de knop "Importeren". De lange
  uitleg tussen haakjes achter de datasetnamen verhuist naar de voetregel.
- **ESEF** als één regel (keuze 5): "*periode* · *n* rapportages" in Opgeslagen bereik, met
  `formatPeriod` van het vroegste periodebegin tot het laatste periode-einde van de rapportages.
  Het begin van een rapportage is het begin van haar eigen boekjaar, niet van vergelijkende
  cijfers. Geen afgeleid boekjaarlabel, geen `published` of andere Engelse statuswaarde, geen
  ISO-tijd.
- Een geblokkeerde dataset toont de oorzaak in de regel en, waar die bestaat, de link naar de
  oplossing ("Rapportage-identiteit zoeken").
- Na een import in deze sessie verschijnt de bestaande samenvatting (keuze 1) onder de
  statusregel, met haar huidige knoppen en links.
- Voetregel: "Importeren haalt gegevens op bij EODHD en ESEF en slaat ze lokaal op. Welke waarden
  tellen, bepaal je in Bevestiging." plus de korte uitleg per dataset.
- Op een telefoon wordt elke regel een blok.

### 2. Snapshots (`security-snapshots.tsx`)

- Bovenaan één regel: "Peildatum" met datumveld (standaard vandaag), de primaire knop
  "Snapshot maken" en de zin "Een snapshot legt de nu bevestigde waarden vast en verandert
  daarna nooit."
- **Lijst** als tabel: **Peildatum** (`formatDate`, als link die het detail opent),
  **Uitkomst** (badge "onvolledig", of gewone tekst "volledig"), **Afwijkingen** (rechts),
  **Vastgelegd** (`formatDateTime`), **Catalogus** ("versie *n*"). Het geopende snapshot is
  gemarkeerd.
- **Detail** als kaart "Snapshot *peildatum*" met "Sluiten": één regel met het aantal opgenomen
  waarden, de eenheid en de tellingen per afwijking; daarna een tabel **Begrip** (Nederlandse
  naam uit de tabel van B2), **Boekjaar**, **Waarde** (rechts, mono), **Herkomst** ("ESEF,
  automatisch", "ESEF, met documentonderbouwing", "keuze: *reden*"). Eerst de vijf begrippen van
  Kerncijfers, met "Getoond *k* van *n*" en "Alles tonen".
- De volledigheidscontrole, de bronregelversie en de controles staan ingeklapt onder
  "Controles en herkomst". Geen UUID in de gewone weergave; het snapshot-ID staat alleen daar.
- De bestaande uitkomstmeldingen ("Snapshot nieuw", "bestond al") blijven letterlijk, als
  `StatusLine`.

### 3. Gegevens (`security-detail.tsx`, `reporting-identity.tsx`)

- Twee kaarten naast elkaar (op een telefoon onder elkaar): **Aandeel** en
  **Rapportage-identiteit**.
- Aandeel: Onderneming, ISIN, Aandelenklasse, Notering ("AD XAMS · EUR · 1 EUR per koerspunt"),
  EODHD-identifier ("AD.AS · geldig vanaf *datum*"), daaronder het veld Naam met Opslaan. De ID's
  van aandeel, onderneming en notering staan ingeklapt onder "Technische ID's" (B3).
- Rapportage-identiteit: LEI, Juridische naam, Geldig vanaf, Gekoppeld aan, en de bestaande badge
  "rapportage-identiteit bevestigd"; zoeken en bevestigen werken zoals nu. "Opnieuw zoeken" opent
  de bestaande zoekactie. De juridische naam staat er na zoeken en bevestigen in deze sessie;
  anders "Niet opgeslagen; zichtbaar na opnieuw zoeken" (keuze 4).

### 4. Notities (`security-notes.tsx`, `note-editor.tsx`)

- Links de lijst met "Nieuwe notitie" en het zoekveld; rechts de editor.
- Het titelveld heet **Titel** (open vraag 8).
- Opslaan, "Niet opgeslagen" en Verwijderen staan in één voetregel onder de editor; Verwijderen
  staat apart rechts en is nooit gevuld (B11, ui.md → Knoppen).
- De lijst toont per notitie de titel en "Gewijzigd *datum en tijd*".

### 5. ui.md en browserscripts

- In [ui.md](../../../../.claude/rules/ui.md): **Periode** via `formatPeriod` ("30 dec 2024 –
  28 dec 2025"); de zin dat een periode of peildatum ISO mag blijven, vervalt. In de woordenlijst:
  **Titel** — de naam van een notitie; niet "Onderzoeksvraag".
- `frontend/tests/notes-lock.ts` gebruikt "Titel" in plaats van "Onderzoeksvraag".
- In `scripts/verify-select.sh`: `frontend/src/components/reporting-identity.tsx` en
  `note-editor.tsx` → `verify-browser`; die selecteren nu geen controle.
- `scripts/import-dossier.mjs` controleert in de droge run de statusregel van Bedrijfsdata, het
  ESEF-bereik (ook met nagebootste rapportages, zie Meetbare acceptatie 2), de juridische naam na
  bevestigen en het detail van het snapshot (tabel, geen UUID), en maakt screenshots van deze vier onderdelen
  op 1280 en 375 px, licht en donker.

## Meetbare acceptatie

1. Bedrijfsdata toont bij het openen geen "niet uitgevoerd" en geen ISO-tijd; na "Alle
   bedrijfsdata importeren" verschijnt de bestaande samenvatting met "Afgehandeld: 5 van 5".
   Na heropenen toont de statusregel geen fout, ook als er een oudere mislukte ESEF-poging is.
2. De ESEF-regel toont `formatPeriod` en het aantal rapportages, en geen `published`. Eén
   rapportage over 2025-06-29–2026-07-04 (53 weken, met vergelijkende cijfers over het jaar
   ervoor) geeft "29 jun 2025 – 4 jul 2026 · 1 rapportage". Rapportages over 2023-04-01–2024-03-31
   en 2025-06-29–2026-07-04 geven "1 apr 2023 – 4 jul 2026 · 2 rapportages".
3. Snapshots: het datumveld staat op vandaag; de lijst is een tabel; het detail toont de
   begrippen in het Nederlands en geen UUID buiten "Controles en herkomst".
4. Gegevens toont geen UUID buiten "Technische ID's"; hernoemen in de smoketest slaagt. Na
   zoeken en bevestigen staat de juridische naam in de kaart Rapportage-identiteit.
5. Notities: het veld heet "Titel"; Verwijderen heeft geen gevulde stijl.
6. `formatPeriod` geeft voor 2024-12-30 en 2025-12-28 "30 dec 2024 – 28 dec 2025".
7. Op 375 px is `scrollWidth` gelijk aan `innerWidth` op deze vier onderdelen.
8. `sh scripts/check.sh` is groen; de verify-scripts uit `verify-select.sh` zijn geslaagd, en
   `sh scripts/verify-f2.6-live.sh --dry-run` slaagt.

## Beoordeelbare acceptatie

- De vier onderdelen lijken op hun artboards op 1280 en 375 px, licht en donker; het verslag
  noemt per scherm wat afwijkt en waarom.
- De stand van de bedrijfsdata is in één blik te lezen en spreekt een geslaagde import niet
  tegen.

## Beschermde invarianten

- Geen wijziging aan API, backend of database.
- Bestaande meldingen, rollen en toegankelijke namen blijven, behalve het label
  "Onderzoeksvraag" (wordt "Titel") en de vaste kolom Uitkomst in Bedrijfsdata. De samenvatting
  na een import blijft letterlijk.
- Onopgeslagen notitietekst overleeft vergrendelen en tabbladwissels.
- De laadregel uit B2 blijft gelden: een kaart toont geen stand uit een bron die nog laadt.
- Geen nieuwe dependency.

## Acceptatietest eigenaar

1. Draai in de werkboom van de branch, zonder sleutel:

   ```bash
   sh scripts/verify-f2.6-live.sh --dry-run
   ```

   Verwacht: exit 0 en `F2.6 LIVE DROGE RUN GESLAAGD`, met de controles uit Resultaat §5.
2. Vergelijk de screenshots uit stap 1 met Bedrijfsdata-nieuw, Snapshots-nieuw, Gegevens-nieuw,
   Notities-nieuw en hun telefoonvarianten. Verwacht: geen overloop; de afwijkingen benoemd.
3. Open in de acceptatieomgeving (`ACCEPTANCE_URL`) het dossier van "AIMM Demo-aandeel", tabblad
   Notities. Maak een notitie met de titel "Proef" en sla op. Verwacht: het veld heet "Titel",
   de lijst toont "Proef" met "Gewijzigd …", Verwijderen staat rechts in de voetregel.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- Documenten en lezer ([C2](../../redesign-c2-documenten/spec.md)).
- Bevestiging en de kalendertabel ([C3](../../redesign-c3-bevestiging/spec.md)).
