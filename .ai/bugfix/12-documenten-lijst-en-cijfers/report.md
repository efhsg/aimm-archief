# Documenten: één woord, een lijst, en een vinkje dat niet te veel belooft

**Status:** open
**Vastgelegd:** 5 december 2026 (Erwin, beoordeling van Documenten bij ASML)
**Herkomst:** code op `main` na run 320, alleen gelezen; aimm-dev alleen gelezen (figure-runs ASML); geldt voor
elk aandeel.
**Git-basis bij onderzoek:** `5edf4379`
**Specreview:** 293 review_1 verwerkt (R1-H1 tot en met R1-L6); R1-M3 volgt de woordenlijst van ui.md
("ophalen": een document van een URL halen), dus geen besluit nodig.
**Ontwerp:** [design.md](design.md); [Schermen en huisstijl](../../../.claude/rules/ui.md); vorige stap:
[bugfix 10](../.archive/10-documenten-gaten-dichten/report.md)

Doel: Erwin ziet op Documenten in zijn eigen woorden welke documenten er zijn en of ze cijfers leverden, en kan
daarin zoeken. Vereiste kwaliteit: alleen opgeslagen waarden die de API al levert; geen nieuwe route.

## Symptoom

1. **Drie woorden voor één ding.** De kaart heet Documenten, de knop Rapporten zoeken, en de tekst zegt "Nog niet
   naar rapporten gezocht." en "Rapporten zoeken mislukt". Erwin vraagt of rapporten iets anders zijn dan
   documenten.
2. **Zoeken zonder te weten wat er is.** Zoeken in documenten toont alleen "{n} documenten met tekst" en een
   zoekveld. Welke documenten dat zijn, staat nergens bij elkaar: het raster toont alleen vinkjes, en Overige
   documenten alleen wat buiten het raster valt.
3. **Het vinkje belooft te veel.** Bij ASML hebben jaarverslag 2022 en 2023 een ✓, terwijl hun cijferlezing 0
   waarden aannam en 21 en 20 afwees (bugfix `html-tabelcijfers`). Het scherm toont dat alleen in de lezer, na
   een klik.

## Oorzaak

1. Bugfix 09 en 10 hielden de naam van de achtergrondtaak (`report-searches`, "Rapporten zoeken") aan als
   schermtekst (`security-documents.tsx`, antwoordblok, `report()` en de knop).
2. `DocumentSearch` staat alleen in de Fold "Zoeken in documenten"; de documenten zelf staan er niet bij.
3. `exception()` maakt alleen een "!" bij een mislukte extractie of figure-run, of bij `geen_tekst`. Een figure-run die `gereed` is
   met `accepted` 0 en `rejected` ≥ 1 geeft een gewoon ✓.

## Gewenst gedrag

Volgens [design.md](design.md):

1. **Eén woord.** Op het scherm heten ze overal documenten, en het halen ervan heet ophalen (woordenlijst
   [ui.md](../../../.claude/rules/ui.md)), zodat het niet lijkt op Zoeken in documenten. De knop wordt
   **Documenten ophalen**, bij een open periode of mislukte zoekrun **Opnieuw ophalen**. De teksten worden "Nog
   geen documenten opgehaald.", "Documenten ophalen mislukt: {reden}.", "Documenten ophalen starten…" en, in de
   voortgang, "{Provider} zoekt documenten…"; ook Te doen noemt het onderdeel "Documenten ophalen". De
   API-namen blijven zoals ze zijn.
2. **Alle documenten.** De Fold "Zoeken in documenten" heet **Alle documenten**, met titelregel "{n} documenten"
   (enkelvoud bij 1). Open bevat ze eerst het zoekveld, dan een tabel met per document, nieuwste periode eerst:
   naam (link die de lezer opent), soort, perioden en cijfers. De cijfertekst is die van de lezer (`figuresText`)
   zonder tijdstip; zonder figure-run blijft de cel leeg. Een ingetrokken document staat erin met de badge
   `ingetrokken`. Documenten zonder periode staan achteraan, op naam. n is het aantal rijen, ingetrokken
   documenten meegeteld; zonder documenten is er geen tabel. De regel Overige documenten vervalt; die documenten
   staan in deze tabel.
3. **Geen vinkje als alles is afgewezen.** Is de laatste figure-run van een actief document `gereed` met
   `accepted` 0 en `rejected` ≥ 1, dan krijgt het vakje een "!" in plaats van ✓. Naam en `title` zijn "{Soort}
   {label}: geen waarde aangenomen ({r} afgewezen)". Onder het antwoordblok staat dan een regel zoals bij een
   mislukte figure-run, met **Openen**: die opent de lezer, zoals een klik op de cel. **Opnieuw lezen** komt er
   niet bij, want opnieuw lezen geeft dezelfde uitkomst. Bij 0 aangenomen en 0 afgewezen blijft het ✓: het
   document had niets voor de gevraagde begrippen, zoals een persbericht. Dit komt niet in Te doen.
4. **Wat blijft.** Antwoordblok, actualiteit, raster, lezer en Te doen blijven verder zoals in bugfix 10. Alleen de
   module frontend (`security-documents.tsx`) en de tabelregel van `documententaak` in
   `scripts/verify-ahold-keten-live.sh`; geen API-wijziging, geen migratie.
5. **Wat Erwin ziet.** Bij ASML → Documenten staat bovenaan **Documenten ophalen**. In het raster staat een "!"
   met "geen waarde aangenomen" bij jaarverslag 2022 en 2023, zolang bugfix `html-tabelcijfers` daar nog geen
   cijfer opleverde, en bij de twee HTML-kwartaalberichten (2026-Q2 en 2026-Q3); voor één daarvan blijft dat ook
   na die bugfix. Onderaan opent **Alle documenten** het zoekveld en de lijst van alle documenten met hun
   cijfers. Documenten buiten het raster, zoals Betas.html, en zonder zoekrun alle documenten, staan alleen nog
   in die dichte sectie.

## Acceptatie

- Geen nieuwe test: dit is presentatie ([testing.md](../../../.claude/rules/testing.md)). De bestaande proef
  `scripts/invoerbehoud.mjs` blijft slagen.
- Het "!" bij "geen waarde aangenomen" heeft geen proefdata in de Ahold-basis. De review beoordeelt het in de
  code; Erwin ziet het na de release bij ASML (Gewenst gedrag 5).
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` draait de stap `documententaak`. De tabelregel krijgt map
  `12-documenten-lijst-en-cijfers` erbij; de stap zelf verandert niet. Erwin opent Ahold → Documenten in de
  acceptatieomgeving op 375 en 1280 px. Hij ziet:
  - **Opnieuw ophalen** bij de overgeslagen periode, en nergens het woord "rapporten";
  - onderaan **Alle documenten** met het aantal;
  - open: het zoekveld, en een tabel met elk document, zijn soort, perioden en cijfers, waaronder de vijf
    Q4-berichten die het log onder `OVERIGE DOCUMENTEN` noemt;
  - op 375 px scrollt de pagina niet horizontaal; de tabel scrollt in haar eigen `table-box`.

## Buiten deze opdracht

Een nieuwe API-route of een nieuw API-veld; de lezer zelf; Bevestiging; de cijferlezing uit HTML (bugfix
`html-tabelcijfers`); de namen in de API, de CLI en de code (`report-searches`).

## Reparatie

**Oorzaak:** zoals onder Oorzaak: de schermteksten volgden de taaknaam "Rapporten zoeken"; de documenten zelf
stonden alleen verspreid over raster en Overige documenten; `exception()` kende geen figure-run die `gereed` is met
0 aangenomen en ≥ 1 afgewezen.

**Wijziging** (`frontend/src/components/security-documents.tsx`):

1. Schermteksten, Te doen en de bevestigingsvraag zeggen documenten en ophalen: **Documenten ophalen**,
   **Opnieuw ophalen**, "Nog geen documenten opgehaald.", "Documenten ophalen mislukt: {reden}.", "Documenten
   ophalen starten…", "{Provider} zoekt documenten…". API- en codenamen blijven.
2. `noneAccepted()` geeft het aantal afgewezen waarden bij een actief document waarvan de laatste figure-run
   `gereed` is met 0 aangenomen; `exception()` maakt daarvan "!" met "geen waarde aangenomen ({r} afgewezen)".
   De uitzonderingenlijst krijgt per zo'n document de regel met **Openen** (opent de lezer). `failures()` en dus
   Te doen blijven ongewijzigd.
3. De Fold heet **Alle documenten** met "{n} documenten" (`count`, enkelvoud bij 1). Onder het zoekveld staat
   een tabel in een `table-box` (`allDocuments()`: nieuwste periode-einde eerst, dan op bestandsnaam; zonder
   periode achteraan), met naam als link naar de lezer, badge `ingetrokken`, soort, perioden in mono en
   `figuresFound()`: de tekst van `figuresText()` zonder tijdstip; `figuresText()` gebruikt die nu zelf.
4. `others` in `periodGrid()`, de regel Overige documenten en de CSS `.documents-others` zijn weg.

`scripts/verify-ahold-keten-live.sh`: de tabelregel `documententaak` noemt nu ook map
`12-documenten-lijst-en-cijfers`; de stap zelf is ongewijzigd.

**Bewijs:** geen nieuwe test (presentatie, zie Acceptatie). `tsc --noEmit` en `eslint` op
`security-documents.tsx` gaven geen meldingen; `sh -n` op het verify-script slaagde. Er zijn geen tests gedraaid.

### Herstelronde R1

- **R1-F1** (geschonden: Gewenst gedrag 4, het raster blijft zoals in bugfix 10). `extract()` werkt alleen de
  extractie bij; de oude figure-run bleef staan, en de vroege return van "geen waarde aangenomen" verdrong
  "extractie bezig" en "uitlezen mislukt". Herstel: de controle staat nu als laatste in `exception()`, en
  `noneAccepted()` telt alleen bij een extractie die `gereed` is. Zo krijgt ook de regel onder het antwoordblok
  geen oude uitkomst bij een nieuwe of mislukte extractie.
- **R1-F2** (geschonden: Gewenst gedrag 3 en 5, de regel hoort bij een "!" in het raster). `unaccepted` neemt
  nu alleen de documenten in de vakjes van het raster (`grid.shown`), elk één keer; zonder zoekrun is het
  raster leeg en staat er dus geen regel.
- **R1-F3** niet gewijzigd: de regels voor `.documents-others` horen alleen bij de vervallen regel Overige
  documenten; terugzetten laat dode CSS achter. `globals.css` is deel van de frontendmodule.

**Bewijs:** geen nieuwe test (presentatie). `tsc --noEmit` en `eslint` op `security-documents.tsx`: exit 0,
geen meldingen. Er zijn geen tests gedraaid.
