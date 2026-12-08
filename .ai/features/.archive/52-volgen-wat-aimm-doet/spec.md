# Volgen wat AIMM doet

**Doel** — De belegger ziet op het overzicht van een dossier wat AIMM op de achtergrond doet, wat misging met de
 oorzaak en het gevolg voor de analyse, en of het laatste snapshot ouder is dan nieuwe gegevens. In de lijst Aandelen en
op elk ander tabblad ziet hij dat er iets loopt of misging, zonder elk tabblad te openen.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en `coding-standards.md`: de route leest alleen
wat de modules al opslaan, via hun publieke API; geen nieuwe tabel, geen tweede herstelmechanisme. Het scherm volgt
[ui.md](../../../../.claude/rules/ui.md). Elk aandeel; Novo Nordisk B (`DK0062498333`) is proefgeval.
Ontwerp: [design.md](design.md). Specreview 293 review_1 verwerkt (L1–L6).

**Aanleiding** (Erwin, 8 december 2026). Een mislukte marktimport of eerste analyse zag hij pas in haar eigen tabblad;
na het inrichten zei het overzicht niet wat er liep. **Besluit Erwin, 8 december 2026:** ontwerp versie 3 in het canvas
"Dossier – volgen wat AIMM doet".

## Resultaat

1. **Activiteit per aandeel.** `GET /api/v1/securities/{id}/activiteit` geeft per soort taak de laatste keer, in de
   volgorde van design.md: Bedrijfsdata importeren (`evidence.imports` per dataset, SEC en ESEF inbegrepen),
   Marktgegevens aanvullen (`marktimports`), Documenten zoeken (`report_searches`), Documenten lezen (extracties en
   cijferruns van de documenten), Eerste analyse opstellen en Aanbeveling opstellen (laatste analyse). Per taak:
   `soort`, `status` (`bezig`, `klaar`, `onvolledig`, `mislukt`, `nog niet gestart`), `gestart`, `geeindigd` (null als
   de bron hem niet heeft), `uitkomst`, `reden` en `gevolg` uit de opgeslagen velden volgens de tabel in design.md,
   en `nieuwer_dan_snapshot`. Een soort die voor dit aandeel niet geldt, ontbreekt.
   Documenten lezen toont de laatst gestarte lopende leesactie zolang er een extractie of cijferrun bezig is, en
   anders de laatst gestarte leesactie. Bij een mislukte leesactie geldt in plaats van de tekst in de tabel:
   "Deze leesactie leverde geen nieuwe cijfers op." Als er nog actieve cijfers van dit document zijn, volgt:
   "Eerder vastgelegde cijfers uit dit document blijven beschikbaar."
2. **Verouderd.** `nieuwer_dan_snapshot` is waar als de taak na het `recorded_at` van het laatste snapshot nieuwe
   waarden opleverde: een import met uitkomst `published`, een cijferrun `gereed` die nieuwe waarden heeft vastgelegd,
   of een marktimport `geslaagd` of `deels mislukt` (vergeleken op `gestart`, want de marktimport heeft geen eindtijd). De
   route geeft ook `snapshot_verouderd` (een van de taken is nieuwer) met het tijdstip van het laatste snapshot.
3. **Lijst.** `GET /api/v1/securities/activiteit` geeft per aandeel de dringendste stand (`mislukt`, `bezig`,
   `verouderd` of niets) met de naam van de taak, uit dezelfde functie als resultaat 1.
4. **Onderbroken is mislukt.** Zoekruns, extracties en aanbevelingsopdrachten die bij een herstart op `bezig` staan,
   worden `mislukt` met reden "onderbroken door een herstart". Eén herstelgrens bij de start sluit alle
   opdrachttabellen af, ook de drie die nu een eigen herstelklasse hebben (`FigureRunRecovery`,
   `EersteAnalyseHerstel`, `MarktImportHerstel`); hun redenen blijven gelijk. De bevestiging bij een lopende zoekrun
   blijft; alleen de uitleg over een achtergebleven zoekrun vervalt. De `--keep`-tak van
   `verify-rapporten-zoeken-nazorg-live.sh` verwacht na een herstart `mislukt` in plaats van `bezig`.
5. **Scherm.** Op het overzicht de kaart **Activiteit** onder Te doen (op een telefoon Te doen en Activiteit vóór de
   hoofdkaarten); de statusregel boven de tabbladen op elk ander tabblad; elke mislukte taak als punt in Te doen met
   Naar Activiteit, telt bij haar tabblad; een verouderd snapshot als punt "Snapshot · verouderd" bij Snapshots; de
   kolom AIMM in de lijst Aandelen. Opnieuw proberen gebruikt de bestaande startroute van de taak. Zolang de importlus
   van dit scherm loopt, toont de rij Bedrijfsdata `bezig` met de onderdelen uit Bedrijfsdata; Inrichten stap 2 toont
   dan één zin met een link naar Activiteit in plaats van de eigen voortgangslijst. Ververst elke 3 s zolang een taak
   `bezig` is. Frontendtypen via `api-types.sh`; README §*Rapportage-identiteit op de dossierpagina* noemt Activiteit.
6. **Wat Erwin ziet.** Na de release opent hij Novo Nordisk B. Activiteit toont Marktgegevens aanvullen `mislukt` met
   de reden en het gevolg, en Bedrijfsdata importeren `klaar` met "Het laatste snapshot … is ouder dan deze
   gegevens". Te doen toont beide punten; op het tabblad Analyse staat de statusregel; in de lijst Aandelen staat bij
   Novo `mislukt` · Marktgegevens aanvullen. Hij kiest Opnieuw proberen en ziet de rij naar `bezig` gaan.

## Meetbare acceptatie

- `backend/tests/test_activiteit.py`: één normaal geval (mislukte marktimport en een import `published` na het
  snapshot geven `mislukt` met reden en gevolg en `nieuwer_dan_snapshot`) en één faalgeval (een import `unchanged`
  na het snapshot geeft geen verouderd).
- `backend/tests/test_herstel.py` (of de bestaande hersteltest): een zoekrun op `bezig` van vóór de start wordt
  `mislukt` met de reden; een zoekrun van ná de start blijft `bezig`.
- `sh scripts/check.sh` slaagt, met de controle op frontendtypen.

## Beoordeelbare acceptatie

Op 375 en 1280 px, licht en donker: Activiteit, de statusregel, de punten in Te doen en de kolom AIMM volgen
design.md, met de in resultaat 1 beschreven tekst voor een mislukte leesactie.

## Beschermde invarianten

- Geen nieuwe tabel of migratie; geen leveranciers- of modelrequest in de leesroutes.
- Herstelredenen, meldingen en bestaande startroutes blijven gelijk, met één uitzondering op de startvoorwaarde.
  De bestaande startroute voor de eerste analyse laat een herpoging toe als een herstart de opdracht onderbrak en
  er alleen tussenruns van die opdracht zijn opgeslagen. Voor runs van vóór deze release mag de startroute een
  herpoging weigeren als de opgeslagen gegevens onvoldoende bewijs bevatten dat die runs tussenruns van de
  onderbroken opdracht zijn. Een afgeronde eerste analyse blijft beschermd tegen opnieuw starten.

## Buiten deze opdracht

Wie een taak startte (niet opgeslagen), een logboek van eerdere keren, afhankelijkheden tussen taken, meldingen
buiten AIMM en het opruimen van de bestaande pollers per tabblad. Een lopende import zien de lijst Aandelen en andere
sessies niet: de import is een lus in het scherm, geen serverjob.

## Acceptatietest eigenaar

`sh scripts/verify-activiteit-live.sh --acceptatie`
Het script maakt Novo Nordisk B (`DK0062498333`, `NOVO-B.CO`) via de API, stelt de identiteit vast, importeert
koersen, dividenden, splitsingen en ESEF, maakt een snapshot en importeert daarna fundamentals (EODHD). Het start de
marktimport en herstart de API zodra die `bezig` meldt, zonder de modelbeurt af te wachten. Het eist via de API:
Marktgegevens aanvullen `mislukt` met een reden die "onderbroken door een herstart" bevat, Bedrijfsdata importeren met
`nieuwer_dan_snapshot`, `snapshot_verouderd` waar, en in de lijst bij Novo `mislukt`. Het log noemt per eis de
uitkomst. Erwin opent in de acceptatieomgeving **Aandelen** en **Novo Nordisk B** en ziet resultaat 6.
