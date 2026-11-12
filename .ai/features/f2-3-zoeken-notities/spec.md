# F2.3 zoeken in notities — Notities vinden op hun actuele tekst

**Sluit:** F2.3. Opdracht 2 in de [todo](../../../project/aimm_todo.md).
**Status:** opgesteld op 12 november 2026; ter beoordeling door Erwin, met de keuzes
hieronder. Start na de merge van [F2.2 notities](../.archive/f2-2-notities/spec.md), vanaf de actuele
`main`, met de dan volgende migratie.
**Plan:** [plan van aanpak §5, F2.3](../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import):
zoek een unieke testterm, wijzig die term en herbouw de zoekrepresentatie. De juiste notitie
wordt gevonden; verwijderde tekst verdwijnt uit de actuele treffers; herbouw levert dezelfde
actuele treffers.
**Bronnen:** [techstack, documentopslag en zoeken](../../../project/aimm_techstack.md#documentopslag-en-zoeken--vastgesteld);
[F2.8 zoeken](../.archive/f2-8-zoeken/spec.md) en het
[verslag](../.archive/f2-8-zoeken/implementation/report.md) daarvan;
[codestandaard](../../../.claude/rules/coding-standards.md); [testing](../../../.claude/rules/testing.md).
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes ter beoordeling

Aanbeveling: alle drie zoals hieronder beschreven.

1. **Dezelfde zoeksemantiek als passages, met gedeelde querybouw.** Zoeken in passages kreeg
   in run 119 na vijf herstelrondes een querybouw die stopwoorden, woordgroepen en beide
   talen correct behandelt. Die pure Python-code (`_PASSAGE_TERM_*`, `_with_placeholders`,
   `_fragment` en hun constanten) verhuist uit de Evidence-adapter naar
   `backend/src/aimm/text_search.py`, zonder infrastructuurimport. Beide adapters gebruiken
   die module; het gedrag van zoeken in passages verandert niet. Alternatief: de code kopiëren
   en Evidence ongemoeid laten.
2. **Een eigen vectorfunctie per schema.** De nieuwe migratie maakt
   `equity_intelligence.note_search_vector(text)` met dezelfde inhoud als
   `evidence.passage_search_vector` uit migratie 0016. Migraties liggen vast, en een module
   gebruikt geen databaseobject van een andere module.
3. **Herbouw via de CLI.** `aimm notities herbouw` berekent `search_text` van alle notities
   opnieuw. Er komt geen HTTP-route en geen knop.

## Resultaat

De eigenaar zoekt in de notities van een aandeel en opent een treffer.

1. **Zoekrepresentatie.** De volgende migratie geeft `equity_intelligence.notes` een
   gegenereerde kolom `search_vector` (`tsvector`, `STORED`) over de titel, een regeleinde en
   `search_text`, via `note_search_vector`, met een GIN-index. De tekengrens (100.000) en de
   positiegrens gelden zoals bij passages. Opslaan schrijft inhoud, `search_text` en dus de
   vector in één transactie; een `409` of `422` verandert niets.
2. **HTTP.** `GET /api/v1/securities/{security_id}/notes/search?q=…`, met dezelfde toegang als
   de notitieroutes en geregistreerd vóór `/notes/{note_id}`. De zoekterm volgt dezelfde
   regels als bij passages (woorden, `"woordgroep"`, `-woord`, `OR`; een woord telt als het in
   een van beide talen iets betekent). Alleen notities van dit effect tellen. Antwoord:
   hoogstens 50 treffers, best passend eerst, dan laatst gewijzigd, plus `truncated`. Per
   treffer: notitie-ID, titel, revisie, `updated_at` en een fragment rond de treffer als lijst
   van tekstdelen met per deel of het een treffer is. Een lege, te lange (meer dan 200 tekens)
   of NUL bevattende zoekterm geeft `422`; een term zonder betekenisvol woord geeft nul
   treffers; een onbekend effect geeft `404`.
3. **Herbouw.** `aimm notities herbouw` berekent in één transactie `search_text` van elke
   notitie opnieuw uit `content` met de huidige extractor. Revisie, `updated_at`, titel en
   inhoud blijven gelijk. Uitvoer: `Herbouwd: N notities, M gewijzigd`; exit 0. Een tweede run
   meldt `0 gewijzigd`.
4. **Dossier.** In het onderdeel Notities staat boven de lijst een zoekveld met de knop
   **Zoeken**. Een treffer toont titel, laatst gewijzigd en het fragment met de treffers
   gemarkeerd; een klik opent de notitie in de editor. Geen treffers: "Geen treffers in
   notities". Bij `truncated`: "Meer dan 50 treffers; verfijn de zoekterm." Een `422` staat als
   melding bij het veld.
5. **Documentatie.** README (zoeken in notities, herbouw en wanneer die nodig is: na een
   wijziging van de extractor) en ARCHITECTURE.md (de zoekroute bij Equity Intelligence en de
   gedeelde `text_search`).

## Budget

Herstelrondes: 2

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0, inclusief importgrenzen en OpenAPI-drift;
   `docker compose run --build --rm test` eindigt met exit 0, met alle bestaande tests van
   zoeken in passages ongewijzigd groen.
2. **Integratie** (PostgreSQL, geen netwerk):
   - een notitie van effect A met de unieke term `zqxalpha` geeft bij zoeken op `zqxalpha`
     precies die notitie, met revisie 1 en een gemarkeerd fragment;
   - na een wijziging die `zqxalpha` vervangt door `zqxbeta` (revisie 2) geeft `zqxalpha` nul
     treffers en `zqxbeta` de notitie met revisie 2;
   - een `PUT` met verouderde revisie (`409`) laat de treffers ongewijzigd;
   - na het verwijderen van de notitie geeft `zqxbeta` nul treffers;
   - een term in de titel wordt gevonden; een woord dat opmaak splitst ("be" vet, "lasting"
     normaal) wordt gevonden als `belasting`; het document-ID van een bronverwijzing en het
     woord `sourceReference` geven nul treffers;
   - een notitie van effect A is niet te vinden via effect B;
   - **herbouw:** zet `search_text` van een notitie met SQL op een lege tekst; zoeken op haar
     term geeft nul treffers. Na `aimm notities herbouw` geven dezelfde zoektermen dezelfde
     treffers als vóór de ingreep, met gelijke revisie en `updated_at`; een tweede herbouw
     meldt `0 gewijzigd`;
   - meer dan 50 treffers geeft er 50 met `truncated` waar;
   - `q` leeg, met alleen spaties, van 201 tekens of met NUL geeft `422`; `is` geeft nul
     treffers.
3. Zonder geldige toegang `401`; een onbekend effect `404`. Zoeken en herbouw doen nul
   requests naar een leverancier of het web.

## Beoordeelbare acceptatie

- De route vertaalt alleen; query en fragment komen uit de opslagadapter van Equity
  Intelligence via een publiek contract, zonder ORM-objecten.
- `text_search.py` bevat alleen de verplaatste code en importeert geen SQLAlchemy, FastAPI
  of module van AIMM; de importgrenzen in `backend/pyproject.toml` leggen dat vast.
- Geen nieuwe abstractie voor zoeken over modules heen.
- Tekst blijft tekst in de browser; geen `dangerouslySetInnerHTML`. Transporttypen zijn
  gegenereerd uit OpenAPI.

## Beschermde invarianten

- Inhoud, titel, revisie en `updated_at` van notities veranderen niet door zoeken of herbouw;
  geen van beide maakt een verwijderde notitie opnieuw aan.
- Zoeken in passages geeft dezelfde treffers als vóór de verhuizing.
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd.

## Acceptatietest eigenaar

Browsercontrole in de acceptatieomgeving van de branch (`ACCEPTANCE_URL`). Geen sleutel en
geen externe bron.

1. Open het fictieve aandeel uit de seed. Maak de notitie "Zoekproef" met de zin "De marge
   van zqxalpha steeg.", met `zqx` vet. **Opslaan**. Verwacht: opgeslagen.
2. Zoek in Notities `zqxalpha`. Verwacht: één treffer "Zoekproef" met `zqxalpha` gemarkeerd.
   Klik erop. Verwacht: de notitie opent in de editor.
3. Vervang `zqxalpha` door `zqxbeta` en sla op. Zoek `zqxalpha`. Verwacht: "Geen treffers in
   notities". Zoek `zqxbeta`. Verwacht: één treffer "Zoekproef".
4. Maak het aandeel handmatig aan: Koninklijke Ahold Delhaize N.V., naam Ahold Delhaize,
   ISIN NL0011794037, aandelenklasse Gewoon, notering XAMS AD in EUR. Zoek in zijn Notities
   `zqxbeta`. Verwacht: "Geen treffers in notities".
5. Draai in de worktree van de branch `docker compose run --rm api aimm notities herbouw`.
   Verwacht: exit 0 en `0 gewijzigd`. Zoek bij het fictieve aandeel opnieuw `zqxbeta`.
   Verwacht: dezelfde treffer.
6. Zoek de letter `a` precies 201 keer achter elkaar. Verwacht: een melding bij het veld;
   er verschijnen geen resultaten.

Akkoord als elke stap de verwachte uitkomst heeft.

## Buiten deze opdracht

- Zoeken over alle aandelen, of over notities en documenten samen.
- Zoeken op de naam van een brondocument in een notitie.
- Markering van de treffer in de editor, filters en semantisch zoeken.
- Een HTTP-route of knop voor herbouw.
