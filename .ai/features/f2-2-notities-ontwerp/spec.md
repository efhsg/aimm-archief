# F2.2 notities, ontwerp — Leesbare lijst, duidelijke knoppen en een werkbalk die meeloopt

**Sluit:** geen acceptatie-ID; verfijning van F2.2 (Nice-to-have in de
[todo](../../../project/aimm_todo.md)).
**Status:** opgesteld op 12 november 2026 na een ontwerpbeoordeling van het notitiescherm;
ter beoordeling door Erwin, met de keuzes hieronder. Start vanaf de actuele `main`.
**Bronnen:** [F2.2 notities](../.archive/f2-2-notities/spec.md) (Resultaat §3 beschrijft het
gedrag dat blijft); `frontend/src/components/security-notes.tsx`,
`frontend/src/components/note-editor.tsx` en de notitiestijlen in
`frontend/src/app/globals.css`; [testing](../../../.claude/rules/testing.md).
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes ter beoordeling

Aanbeveling: beide zoals hieronder beschreven.

1. **Verwijderen los en rood, niet gevuld.** **Verwijderen** staat rechts in de knoppenrij,
   als gewone knop met rode tekst. Pas **Definitief verwijderen** in de bevestiging is een
   gevulde rode knop (`btn-danger`), zoals bij herstellen van een back-up. Alternatief:
   **Verwijderen** zelf als gevulde rode knop.
2. **Tekstlabels in de werkbalk houden.** De knoppen worden kleiner en gegroepeerd, maar
   houden hun tekst. Iconen vragen een iconenset of eigen SVG's en tooltips; dat is meer werk
   voor weinig winst. Alternatief: iconen met tooltip.

## Resultaat

Alleen de weergave van het onderdeel **Notities** in het dossier verandert. Gedrag, API en
opslag blijven zoals F2.2 ze oplevert.

### 1. Lijst: titel en datum gescheiden

Elke regel in de notitielijst toont de titel op de eerste regel en "Laatst gewijzigd …"
daaronder, kleiner en in de gedempte tekstkleur. Titel en datum raken elkaar niet meer.

### 2. Lijst: de geopende notitie is zichtbaar

De regel van de geopende notitie krijgt een achtergrondkleur en een balk links in de
merkkleur, over titel en datum. Andere regels krijgen die markering niet. Zolang een nieuwe
notitie nog niet is opgeslagen, is geen regel gemarkeerd. `aria-current` blijft op de knop
van de geopende notitie.

### 3. Knoppen onder de editor

- **Opslaan** is de primaire knop (`btn-primary`).
- **Verwijderen** staat rechts in dezelfde rij, met afstand tot **Opslaan** en de
  statusmelding, volgens keuze 1.
- De statusmeldingen ("Niet opgeslagen", "Opslaan…", "Opgeslagen") blijven direct naast
  **Opslaan**.

### 4. Lange notities

- De editor is leeg minimaal 24rem hoog en groeit mee met de inhoud, zoals nu.
- De werkbalk blijft zichtbaar bij scrollen door een notitie die langer is dan het venster:
  hij plakt direct onder de sectienavigatie van het dossier en schuift niet onder die
  navigatie. Voorbij het einde van de editor scrolt hij mee weg.
- De keuzebox van **Bron invoegen** werkt ook als de werkbalk plakt.

### 5. Compacte, gegroepeerde werkbalk

- De werkbalkknoppen gebruiken het kleine formaat (`btn-sm`).
- Vier groepen met zichtbare scheiding (ruimte of een verticale lijn): **Kop**, **Subkop** |
  **Vet**, **Cursief** | **Opsomming**, **Genummerde lijst**, **Citaat** | **Bron invoegen**.
- **Bron invoegen** staat rechts in de werkbalk, met de merkkleur als rand en tekstkleur.
- De bestaande markering van actieve opmaak (`aria-pressed`) blijft.
- Vanaf 1024 px vensterbreedte past de werkbalk op één regel; op een smaller scherm mag hij
  over meer regels lopen.

## Budget

Herstelrondes: 2

## Meetbare acceptatie

1. Laag 1 en de integratiesuite eindigen met exit 0; de geselecteerde verify-scripts volgens
   [testing](../../../.claude/rules/testing.md#welke-controles-bij-welke-wijziging) zijn groen.
2. Bij een venster van 1280 × 800 px, met twee opgeslagen notities en één geopend:
   - per lijstregel ligt de bovenkant van de datum onder de onderkant van de titel;
   - alleen de regel van de geopende notitie heeft een andere achtergrondkleur dan de lijst;
   - alle knoppen van de werkbalk hebben dezelfde bovenkant (één regel);
   - de lege editor is minimaal 384 px hoog;
   - de rechterkant van **Verwijderen** valt samen met de rechterkant van de editor (± 2 px).
3. Na scrollen tot halverwege een notitie van 60 alinea's ligt de werkbalk volledig binnen het
   venster en direct onder de sectienavigatie, zonder overlap.
4. Bij 375 px breedte heeft de pagina geen horizontale scroll.

## Beoordeelbare acceptatie

- Alleen markup in `security-notes.tsx` en `note-editor.tsx` en stijlen in `globals.css`;
  geen inline styles.
- Bestaande klassen (`btn-primary`, `btn-sm`, `btn-danger`) en kleurtokens; geen nieuwe
  kleurwaarden en geen nieuwe dependency.
- De plakpositie van de werkbalk volgt de hoogte van de sectienavigatie, niet een
  losstaand getal dat bij een andere navigatiehoogte verkeerd uitkomt.

## Beschermde invarianten

- Het gedrag uit F2.2 Resultaat §3 blijft: opslaan, waarschuwing bij verlaten,
  revisieconflict, verwijderen met bevestiging en bronverwijzingen.
- Rollen en toegankelijke namen blijven gelijk: regio "Notities", lijst "Notitielijst",
  werkbalk "Opmaak", editor "Notitie", de knoppen bij hun huidige naam. De lijstknop heeft als
  naam alleen de titel.
- Geen wijziging aan backend, API, OpenAPI-typen of migraties.
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd.

## Acceptatietest eigenaar

Browsercontrole in de acceptatieomgeving van de branch (`ACCEPTANCE_URL`), op het fictieve
aandeel uit de seed. Geen sleutel en geen betaalde request.

1. Zet het venster op 1280 × 800 px en open het dossier van het fictieve aandeel. Kies
   **Nieuwe notitie**. Verwacht: de lege editor is minimaal 384 px hoog; de werkbalk staat op
   één regel in vier groepen, met **Bron invoegen** rechts in de merkkleur.
2. Typ de titel "Ontwerpproef één" en een zin. Verwacht: **Opslaan** is gevuld in de
   merkkleur; **Verwijderen** ontbreekt nog. Kies **Opslaan**. Verwacht: "Opgeslagen" naast
   **Opslaan**; **Verwijderen** staat rechts in de rij, met rode tekst.
3. Maak en sla een tweede notitie "Ontwerpproef twee" op. Verwacht: elke lijstregel toont de
   titel met daaronder de datum; alleen "Ontwerpproef twee" heeft achtergrond en balk links.
4. Open "Ontwerpproef één". Verwacht: de markering verhuist naar die regel.
5. Maak een woord vet en zet de cursor erin. Verwacht: **Vet** is gemarkeerd.
6. Voeg 60 korte alinea's toe en scrol tot halverwege de notitie. Verwacht: de werkbalk staat
   volledig in beeld direct onder de sectienavigatie. Kies daar **Kop** met de cursor in een
   alinea. Verwacht: die alinea wordt een kop. Kies **Bron invoegen**. Verwacht: de keuzebox
   is in beeld; kies **Annuleren**.
7. Scrol voorbij het einde van de editor. Verwacht: de werkbalk scrolt mee weg en bedekt
   geen andere onderdelen van het dossier.
8. Kies **Verwijderen**. Verwacht: de bevestiging met **Definitief verwijderen** als gevulde
   rode knop. Kies **Annuleren**. Verwacht: de notitie staat er nog.
9. Zet het venster op 375 × 812 px en herlaad. Verwacht: de lijst staat boven de editor, de
   werkbalk loopt over meer regels en de pagina scrolt niet horizontaal.

Akkoord als elke stap de verwachte uitkomst heeft.

## Buiten deze opdracht

- De andere punten uit de ontwerpbeoordeling: een bronverwijzing als label met icoon, een
  smallere lijstkolom en een grotere onderzoeksvraag.
- Iconen in de werkbalk, een sneltoets voor opslaan en automatisch opslaan.
- Nieuwe tests; de wijziging is zichtbaar en eenvoudig herstelbaar
  ([testing](../../../.claude/rules/testing.md#proportioneel-testen)).
