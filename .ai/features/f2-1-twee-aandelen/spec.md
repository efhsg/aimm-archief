# F2.1 twee echte aandelen — Bewijs met eigen notitie en document per dossier

**Sluit:** F2.1. Opdracht 3 in de [todo](../../../project/aimm_todo.md).
**Status:** keuzes akkoord door Erwin (12 november 2026); klaar voor de lus van PromptManager.
Start na de merge van [F2.3 zoeken in notities](../.archive/f2-3-zoeken-notities/spec.md), vanaf de
actuele `main`.
**Plan:** [plan van aanpak §5, F2.1](../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import):
maak twee verschillende echte aandelen aan en voeg per aandeel een notitie en document toe.
Stabiele, verschillende identiteiten; ieder dossier toont uitsluitend de juiste koppelingen.
**Bronnen:** verslagen van [zoeken bij aanmaken](../.archive/f2-1-zoeken/implementation/report.md),
[aandelenklasse](../.archive/f2-1-aandelenklasse/implementation/report.md),
[snapshots in het dossier](../.archive/f2-9-dossier-snapshot/implementation/report.md#open-punten-1)
en [UI in de huisstijl](../.archive/ui-huisstijl/implementation/report.md#open-punten).
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes

Akkoord Erwin, 12 november 2026: alle vier zoals hieronder beschreven.

1. **Micron als tweede aandeel.** Micron Technology (NASDAQ MU, USD) is het tweede
   praktijkdossier van het MVP en nodig voor F6.4. Alternatief: een tweede Nederlands aandeel.
2. **Eén codewijziging.** F2.1 bewijst bestaande functies. De enige bouw is het herstel van de
   open reviewbevinding uit run 122: een vindplaatslink scrolt te vroeg.
3. **Open acceptatie hier afronden.** Deze acceptatietest legt de eigenaaracceptatie vast van
   zoeken bij aanmaken en de aandelenklasse, draait de snapshotstap van `verify-f2.9-live.sh`
   (één betaalde EODHD-ronde, met toestemming via deze spec) en bekijkt de lezer opnieuw in
   beide breedtes en kleurmodi.
4. **De vergelijking met het ontwerpcanvas vervalt.** Het canvas staat buiten de repository en
   de UI is op 12 november geaccepteerd.

## Resultaat

1. **Vindplaatslink.** Een link naar een document op een positie (`?document=…&positie=…`)
   scrolt pas als de tekst van die positie in de lezer staat. Daarna staan de kop en de
   paginabediening van de lezer in beeld, onder de vaste sectienavigatie, ook op 375 px. Dat
   geldt voor elke plek die zo'n link toont: Bevestiging, het snapshotdetail, treffers in
   documenten en bronverwijzingen in notities. Lukt het laden niet, dan blijft de bestaande
   foutmelding met **Opnieuw proberen** staan.
2. **Verslag.** Het verslag legt de uitkomst per stap van de acceptatietest vast, met de twee
   effect-ID's.

## Budget

Herstelrondes: 2

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0; `docker compose run --build --rm test` eindigt met
   exit 0.
2. Een eenmalige browserproef in `artifacts/` (Chromium, 375 × 812 px) klikt op een
   vindplaatslink naar pagina 3 van een uitgelezen PDF met minstens drie pagina's. Na het
   laden ligt de bovenkant van de lezerkop op of onder de onderkant van de sectienavigatie en
   binnen het venster; de paginabediening ligt binnen het venster. Op de code vóór het herstel
   faalt dezelfde proef. Het verslag noemt beide uitkomsten en het logpad.

## Beoordeelbare acceptatie

- Het herstel zit op één plek in de lezer of de link, niet per scherm.
- Geen nieuwe dependency; geen wijziging van backend, migraties of API-typen.

## Beschermde invarianten

- Foutafhandeling van de lezer en de andere schermen blijft zoals in run 122 geaccepteerd.
- Identiteiten, documenten, notities en snapshots wijzigen niet door deze opdracht.
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd.

## Acceptatietest eigenaar

Browsercontrole in de acceptatieomgeving van de branch (`ACCEPTANCE_URL`), op 1280 px breed
tenzij anders vermeld. Stap 1, 2, 3 en 11 vragen `EODHD_API_KEY` in de omgeving; zoeken doet
twee requests en de live-proef één begrensde import.

1. Draai in de worktree van de branch `docker compose up -d --force-recreate api`, met
   `EODHD_API_KEY` in de omgeving. Verwacht: exit 0; daarna geeft zoeken resultaten in plaats
   van alleen handmatige invoer.
2. Open **Nieuw aandeel** en zoek `Ahold`. Kies de notering op Euronext Amsterdam. Verwacht:
   het formulier is ingevuld en de aandelenklasse is leeg; zonder keuze kan het niet worden
   verzonden. Kies Gewoon en maak het aandeel aan. Verwacht: het dossier van Ahold Delhaize
   met ISIN NL0011794037 en identifier `AD.AS`. Noteer de URL.
3. Doe hetzelfde met `Micron` en de notering op NASDAQ in USD. Zoeken laat het MIC-veld leeg,
   omdat de EODHD-beurscode `US` meerdere beurzen omvat; vul `XNAS` in. Verwacht: het dossier
   van Micron Technology met ISIN US5951121038. Noteer de URL.
4. Draai in de worktree `sh scripts/verify-f2.8-live.sh`. Verwacht: exit 0 en
   `VERIFICATIE GESLAAGD`; het jaarverslag staat bij Ahold Delhaize met extractie `gereed`.
5. Draai in de worktree
   `printf 'Micron Technology: zqxmicron geheugenprijzen stegen.\n' > artifacts/micron-notitie.txt`.
   Voeg dat bestand bij Micron toe in Documenten met brontype overig en omschrijving
   "Acceptatieproef". Verwacht: extractie `gereed`.
6. Maak bij Ahold Delhaize de notitie "These Ahold" met de zin "Marge zqxahold." en via
   **Bron invoegen** het jaarverslag pagina 3. Maak bij Micron de notitie "These Micron" met de
   zin "Cyclus zqxmicron." en een bronverwijzing naar `micron-notitie.txt` passage 1. Verwacht:
   beide opgeslagen.
7. Verwacht bij Ahold Delhaize: in Documenten alleen het jaarverslag, in Notities alleen
   "These Ahold"; zoeken in notities en in documenten op `zqxmicron` geeft geen treffers. Bij
   Micron: alleen `micron-notitie.txt` en "These Micron"; zoeken op `zqxahold` en
   `"income before income taxes"` geeft geen treffers; zoeken in documenten op `zqxmicron`
   geeft passage 1.
8. Draai in de worktree `docker compose up -d --force-recreate api web` en open daarna de twee
   genoteerde URL's. Verwacht: dezelfde dossiers met dezelfde notities en documenten.
9. Zet het venster op 375 × 812 px. Open "These Ahold" en klik op de bron
   "financial-statements-and-sustainability-notes.pdf p. 3". Verwacht: na het laden staan de
   kop en de paginabediening van de lezer in beeld, onder de sectienavigatie, met pagina 3.
10. Bekijk de lezer van het jaarverslag op pagina 3 op 1280 en 375 px, licht en donker.
    Verwacht: rechts naast de lijst (1280 px) of eronder (375 px), leesbaar in beide modi,
    zonder horizontaal scrollen van de pagina.
11. Draai in de worktree `sh scripts/verify-f2.9-live.sh`, met `EODHD_API_KEY` in de omgeving.
    Verwacht: exit 0 en een regel die begint met `VERIFICATIE GESLAAGD`.

Akkoord als elke stap de verwachte uitkomst heeft.

## Buiten deze opdracht

- Bedrijfsdata of ESEF voor Micron; SEC-XBRL is opdracht 13.
- Wijzigen van de aandelenklasse van een bestaand aandeel.
- De afsluiting van fase 2 (opdracht 4).
