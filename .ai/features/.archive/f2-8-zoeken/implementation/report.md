# F2.8 zoeken — Uitvoering en overdracht

Bouw van [spec.md](../spec.md), run #119, 11 november 2026, worktree
`aimm-delivery-run-119-f2-8-zoeken` (eigen Compose-project `pm36-wt163-2f1f19`; verify-scripts
in eigen wegwerpprojecten; nooit tegen `aimm-dev`). Branch `delivery/run-119-f2-8-zoeken`.

**Uitkomst.** De implementatie staat in commit `045eb7f`. De gerichte integratietests en de
geselecteerde verify-scripts zijn groen op die commit. Een browsercontrole van het zoekveld
heb ik niet gedaan; die staat open voor de Acceptatietest eigenaar.

## Wat er gebouwd is

- **Migratie `0016_passage_search.py`.** Gegenereerde kolom `search_vector` (`tsvector`,
  `STORED`) op `evidence.document_passages`: `to_tsvector('english', left(text, 100000)) ||
  to_tsvector('dutch', left(text, 100000))`, met GIN-index `ix_document_passages_search`.
  Geen wijziging van bestaande tekst of rechten. Een nieuwe extractie schrijft passages en
  daarmee de kolom in dezelfde transactie.
- **Evidence.** `contracts.py`: `FragmentPart`, `PassageHit`, `PassageSearch`,
  `InvalidPassageTermError`, `PASSAGE_TERM_MAX_LENGTH = 200` en `PASSAGE_HIT_LIMIT = 50`.
  `api.py`: `passage_term` (leeg na trimmen, meer dan 200 tekens of NUL wordt een fout) en
  `Evidence.search_passages`. `adapters/postgres.py`: één query. Die kiest eerst de beste 51
  passages (alleen extractie `gereed`, dit effect, ingetrokken telt mee). De volgorde is
  `ts_rank`, dan nieuwste document, dan laagste positie. Alleen voor de getoonde 50 maakt
  `ts_headline` een fragment: eerst in het Engels, zonder markering in het Nederlands.
- **Fragment als tekst.** `ts_headline` laat HTML-tags weg. Daarom worden de markeertekens
  `\x01`–`\x03` in de invoer eerst spaties, en wordt `<` tijdelijk `\x03`; de adapter zet dat
  terug. Zo blijft `<b>x</b>` letterlijke tekst. Een fragment eindigt op een woordgrens, dus
  een slotpunt kan wegvallen.
- **Application.** `use_cases.search_passages` (onbekend effect geeft `SecurityNotFoundError`)
  en de route `GET /api/v1/securities/{security_id}/passages?q=…` met dezelfde toegang als de
  documentroutes. De route geeft 404 bij een onbekend effect, en 422 met een Nederlandse
  melding als string-`detail` bij een ongeldige term.
- **Frontend.** `security-documents.tsx`: zoekveld met knop **Zoeken** boven de lijst. Elk
  resultaat toont bestandsnaam, `p. n` of `passage n`, toevoegmoment, de eerste 12 tekens van
  `sha256`, "ingetrokken" en het fragment met `<mark>`; React rendert het als tekst. De link
  heeft `?document=…&positie=…`; een klik opent de lezer ter plekke op die positie en scrolt
  ernaar. Het veld heeft geen `maxLength`, zodat de API een te lange term met een melding
  weigert. Verder `api-client.ts` (`searchPassages` met antwoordcontrole), `globals.css` en de
  gegenereerde typen (`sh scripts/api-types.sh`).
- **Documentatie.** README (Documenten per aandeel → zoeken, tekengrens, PostgreSQL-beperking
  voor woordgroepen, route) en ARCHITECTURE.md (Evidence → zoeken).
- **Test.** `backend/tests/test_passage_search_integration.py` met 15 gevallen. Gedekt zijn
  stam, woordgroep en markering, dezelfde bestandsnaam twee keer, effectgrens, `bezig`,
  `mislukt` en ingetrokken, een nieuwe extractie, de 2-MiB-passage met `grensvoor`/`grensna`,
  `<b>x</b>`, 52 treffers met `truncated`, ongeldige termen (422) en `is`/`"`/`-`. Daarnaast:
  401 en 404, nul netwerkpogingen, en een ongewijzigde passage-inhoud (md5) na zoeken.

Spec, todo en beschermde paden zijn niet gewijzigd.

## Uitgevoerde controles

Selectie met `sh scripts/verify-select.sh`: `check.sh` en `test` (draait de server),
`verify-1b`, `verify-f2.1` en `verify-f2.6`. Logs onder `artifacts/` van deze worktree.

| Commando | Exit | Bewijs | Log |
|---|---|---|---|
| `docker compose run --build --rm test pytest -m integration … tests/test_passage_search_integration.py` | 0 | `15 passed in 18.38s` | `artifacts/f2-8-zoeken-gericht.log` |
| ruff format/check, mypy, lint-imports, `pytest -m "not integration"` | 0 | `263 passed`; `Contracts: 7 kept, 0 broken` | console |
| `pnpm exec tsc --noEmit`, `pnpm exec eslint .` | 0 | geen meldingen | console |
| `sh scripts/api-types.sh --check`; `sh scripts/verify-select.sh --check` | 0 | geen drift; koppeling volledig | `artifacts/f2-8-api-types-check.log` |
| `sh scripts/verify-1b.sh` (eerste poging) | 1 | `no space left on device` op de gedeelde Docker-schijf in stap 18; geen codefout | `artifacts/verify-1b-20261111T142723Z.log` |
| `sh scripts/verify-1b.sh` (opnieuw, alleen) | 0 | `ALLE CONTROLES GESLAAGD`; Playwright `1 passed` | `artifacts/verify-1b-20261111T143754Z.log` |
| `sh scripts/verify-f2.1.sh` | 0 | `F2.1 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.1-20261111T143115Z.log` |
| `sh scripts/verify-f2.6.sh` | 0 | `F2.6 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.6-20261111T143335Z.log` |

Een eerste parallelle start van de drie verifies stopte direct in stap 0, omdat de werkboom
nog niet gecommit was. Daarna liepen ze na elkaar. Bij de herhaling van `verify-1b` was
8,0 GB vrij op de Docker-schijf.

Zelfcontrole: 1 punt hersteld (Consistent: de README zei nog "een leesscherm volgt pas met
het zoeken").

## Open punten

- Browsercontrole van zoekveld, resultaten en de klik naar de lezer: niet gedaan in deze
  stap. De Acceptatietest eigenaar (stap 3 t/m 6) dekt die.
- De tekengrens 100.000 staat in de migratie en ook in de fragmentexpressie van de adapter.
  Wijzigt de grens, dan moeten beide mee.

## Herstelronde 1 (R1-F1, R1-F2)

Startcommit van de ronde: `0fb4e00`; herstelcommit `2a5f42f`.

- **R1-F1** (Resultaat 3: een klik opent de lezer op die positie). De `key` van
  `DocumentReader` hing alleen af van document en positie; bij een tweede klik op dezelfde
  treffer bleef de lezer staan waar de gebruiker had gebladerd. Nu telt `openHit` de klikken
  (`opened`) en zit die teller in de `key`, zodat elke klik de lezer opnieuw opent op de
  positie van de treffer (`frontend/src/components/security-documents.tsx`).
- **R1-F2** (Resultaat 2: `-woord` sluit uit). Een OF van de twee volledige taalqueries liet
  een uitsluiting door via de andere taalvorm: `tax -belastingen` vond in het Engels nog
  "belasting" (Engels `belastingen`, Nederlands `belast`). Nu wordt in beide taalqueries elke
  woordvorm de OF van de twee vormen van hetzelfde woord (via `ts_debug` per taal), en moeten
  beide taalqueries treffen (`&&`). Zo telt een treffer en een uitsluiting voor beide vormen,
  en houdt elke taal haar eigen stopwoorden en woordafstanden. Het fragment markeert met de
  OF van beide queries, omdat `ts_headline` per taal een tekstdeel zoekt dat de hele query
  dekt (`backend/src/aimm/evidence/adapters/postgres.py`).
- Nieuwe integratietest `test_uitsluiten_geldt_voor_beide_taalvormen_van_het_woord`:
  `belastingen`, `-belastingen`, `tax -belastingen`, `tax -before -belastingen` ("before" is
  alleen in het Engels een stopwoord) en `tax -taxes`.

| Commando | Exit | Resultaat | Log |
|---|---|---|---|
| `docker compose run --build --rm test pytest -m integration tests/test_passage_search_integration.py -q` | 0 | `16 passed` | `artifacts/run119-r1-search.log` |
| `ruff format --check`, `ruff check`, `mypy` (backend) | 0 | `All checks passed!`; `no issues found in 83 source files` | `artifacts/run119-r1-backend-lint.log` |
| `pnpm exec tsc --noEmit`, `pnpm exec eslint .` | 0 | geen meldingen | `artifacts/run119-r1-frontend-lint.log` |
| `sh scripts/verify-f2.1.sh` (op `2a5f42f`) | 0 | geslaagd; wegwerpproject opgeruimd | `artifacts/verify-f2.1-20261111T150108Z.log` |
| `sh scripts/verify-f2.6.sh` (op `2a5f42f`) | 0 | geslaagd; wegwerpproject opgeruimd | `artifacts/verify-f2.6-20261111T150108Z.log` |

De selectie kwam uit `sh scripts/verify-select.sh 0fb4e00`. `check.sh` en de volledige
integratiesuite draait de server zelf. Een eerste start van beide verifies stopte in stap 0,
omdat de herstel nog niet gecommit was.

Zelfcontrole: 1 punt hersteld (Correct: het fragment bleef bij `&&` beperkt tot de
woordgroep; nu markeert het met de OF van beide queries).

Open in deze ronde:

- R1-F1 is niet in een browser nagelopen; de wijziging is alleen statisch gecontroleerd.
  Stap 4 van de Acceptatietest eigenaar dekt de klik naar de lezer.
- Een OR-term met een woord dat alleen in één taal een stopwoord is (`before or tax`) vindt
  nu alleen passages met `tax`, omdat de Engelse query `before` laat vallen en beide queries
  moeten treffen. Dat is strenger dan voorheen, maar sluit niets ten onrechte in.

## Herstelronde 2 (R2-F1)

Startcommit van de ronde: `f0283b4`; herstelcommits `d7cad76` (adapter en test) en
`876bfb8` (extra controle op de markering).

- **R2-F1** (Resultaat 2: de zoekterm volgt `websearch_to_tsquery` met beide configuraties).
  Geschonden regel: een woord dat in één taal iets betekent, telt als zoekwoord. De EN van
  twee taalqueries liet elke taal haar eigen stopwoorden weglaten; zo werd `before OR tax`
  in het Engels `tax` en verloor de OF zijn treffer met alleen "before". Nu is er één query:
  `websearch_to_tsquery('simple')` levert de structuur met elk woord; een woord met een vorm
  in een van beide talen wordt een plaatshouder; `to_tsquery('english')` laat alleen de
  stopwoorden van beide talen weg, met de juiste afstand in een woordgroep; daarna wordt elke
  plaatshouder de OF van de vormen van dat woord in beide talen. Zo gelden OF, EN,
  uitsluiting en woordgroep voor beide taalvormen. Het fragment gebruikt dezelfde query
  (`backend/src/aimm/evidence/adapters/postgres.py`).
- Nieuwe integratietest `test_een_stopwoord_van_een_taal_blijft_een_zoekwoord`: `before`,
  `before OR tax`, `de OR before`, `before tax`, `income -before` en `before die` (een
  Engels-only en een Nederlands-only stopwoord samen, met een gemarkeerd deel). Op de code
  van `f0283b4` faalt deze test op `before OR tax` (`artifacts/r2-old-code.log`).

| Commando | Exit | Resultaat | Log |
|---|---|---|---|
| `docker compose run --build --rm test pytest -m integration tests/test_passage_search_integration.py` (op de code van `876bfb8`) | 0 | `17 passed` | `artifacts/r2-passage-search.log` |
| Dezelfde test `-k stopwoord` met de adapter van `f0283b4` | 1 | `before OR tax` mist passage 1 | `artifacts/r2-old-code.log` |
| `uv run ruff format --check`, `ruff check`, `mypy src tests` (backend) | 0 | `All checks passed!`; `no issues found in 66 source files` | console |
| `sh scripts/verify-f2.6.sh` (op `876bfb8`) | 0 | geslaagd; wegwerpproject opgeruimd | `artifacts/verify-f2.6-20261111T152343Z.log` |

De selectie kwam uit `sh scripts/verify-select.sh f0283b4`. `check.sh` en de volledige
integratiesuite draait de server zelf.

Zelfcontrole: 1 punt hersteld (YAGNI: een aparte markeerquery bleek bij proef niet nodig,
`artifacts/r2-marked-probe.log`, en is teruggedraaid). Het open punt over `before or tax`
uit herstelronde 1 is hiermee opgelost.

Open in deze ronde:

- R2-F2 (niet blokkerend) betreft de Acceptatietest eigenaar in `spec.md`: stap 2 vraagt een
  echte externe PDF die de seed niet bevat. Alleen de eigenaar wijzigt de spec; deze ronde
  laat hem ongewijzigd.

## Herstelronde 3 (R3-F1, R3-F2)

Startcommit van de ronde: `a3b81b7`; herstelcommits `1064632` (zoekherstel) en `7a69161`
(acceptatiepad).

- **R3-F1** (Resultaat 2: woordgroep). Oorzaak: `english || dutch` verschuift de Nederlandse
  posities tot direct achter de laatste Engelse positie. Daardoor sloot een woordgroep aan op
  de grens tussen de talen. Oorspronkelijke reproductie (`artifacts/r3-repro-old.log`):
  `to_tsvector('english','Income taxes.') || to_tsvector('dutch','Income taxes.')` geeft
  `'incom':1,3 'tax':2 'taxes':4`, en `tax <-> (incom | income)` treft (`t`). Herstel in
  migratie `0016`: tussen de talen staat een tijdelijke woordvorm `'aimm gap':1000` (met een
  spatie, die de parser nooit maakt), en `ts_delete` haalt die weer weg. De Nederlandse
  posities beginnen zo 1.000 posities later; een zoekterm van hoogstens 200 tekens heeft een
  kleinere woordafstand. Na herstel geeft dezelfde proef `'incom':1,1003 'tax':2
  'taxes':1004` en geen treffer (`f`). De grens van 100.000 tekens, beide taalconfiguraties
  en de querybouwer zijn ongewijzigd. Migratie en README noemen de tussenruimte; bij posities
  boven 16.383 vervalt ook die, en dat staat bij de bestaande PostgreSQL-beperking.
- Nieuwe integratietest `test_een_woordgroep_loopt_niet_over_de_grens_tussen_de_talen`:
  "Income taxes." en "Tax income rose."; `"tax income"` vindt alleen passage 2 en
  `"income taxes"` alleen passage 1. Op de oude migratie faalt hij: `"tax income"` gaf ook
  passage 1 (`artifacts/r3-test-old.log`). De eerdere reproducties `before OR tax` en
  `tax -belastingen` staan in de bestaande tests `test_een_stopwoord_van_een_taal_blijft_een_zoekwoord`
  en `test_uitsluiten_geldt_voor_beide_taalvormen_van_het_woord`; beide blijven groen.
- **R3-F2** (Acceptatietest eigenaar, stap 2). Op aanwijzing van de regisseur, met
  toestemming van de eigenaar, is alleen stap 2 van de spec gewijzigd. Die stap draait nu
  `sh scripts/verify-f2.8-live.sh` tegen dezelfde acceptatieomgeving, en de browser toont
  daarna het jaarverslag met extractie `gereed`. Stap 1 en 3 t/m 6, met de pagina-3-
  verwachting, zijn ongewijzigd. Het script gebruikt het Compose-project uit de `.env` van de
  worktree, dus geen wegwerpproject, en weigert in de hoofdmap (aimm-dev). Het zoekt het
  aandeel met ISIN NL0011794037 uit stap 1 (ontbreekt het, dan faalt het met "doe eerst
  stap 1"). Het voegt de Ahold-PDF toe via de API (201, of 200 als hij er al staat) en wacht
  op `gereed 111`. Daarna controleert het de SHA-256 en zoekt het `"income before income
  taxes"` met een gemarkeerde treffer op pagina 3. `verify-select.sh` selecteert het niet
  (naamregel `verify-*-live`).

| Commando | Exit | Resultaat | Log |
|---|---|---|---|
| Alleen-lezen SQL-proef oude en nieuwe vector (`psql` in de db-container) | 0 | oud `t`, nieuw `f` | `artifacts/r3-repro-old.log` |
| `docker compose run --build --rm test pytest -m integration tests/test_passage_search_integration.py -q -k grens_tussen` (oude migratie) | 1 | `1 failed`; `"tax income"` gaf ook passage 1 | `artifacts/r3-test-old.log` |
| `docker compose run --build --rm test pytest -m integration tests/test_passage_search_integration.py -q` (nieuwe migratie) | 0 | `18 passed in 27.33s` | `artifacts/r3-passage-search.log` |
| `uv run ruff format --check .`, `ruff check .`, `mypy src tests` (backend) | 0 | `All checks passed!`; `no issues found in 66 source files` | `artifacts/r3-backend-lint.log` |
| `sh scripts/verify-select.sh --check` | 0 | `Koppeling volledig: 7 verify-scripts` | console |
| `sh .promptmanager/acceptance-start.sh pm36-wt163-2f1f19` | 0 | `ACCEPTANCE_URL=http://pm36-wt163-2f1f19.localhost:8507` | `artifacts/r3-acceptance-start.log` |
| `sh scripts/verify-f2.8-live.sh` zonder aandeel | niet vastgelegd (uitvoer via `grep`) | `EFFECTEN MET ISIN 0`, `AFWIJKING in stap 2`, `VERIFICATIE MISLUKT` | `artifacts/verify-f2.8-live-20261111T155436Z.log` |
| Aandeel van stap 1 via `POST /api/v1/securities`, daarna `sh scripts/verify-f2.8-live.sh` (op `7a69161`) | 0 | `STATUS 201`, SHA-256 `b4f2e2…ae91`, `EXTRACTIE gereed 111`, treffers p. 19, p. 3 en p. 52, `PAGINA 3 gemarkeerd`, `VERIFICATIE GESLAAGD` | `artifacts/verify-f2.8-live-20261111T155452Z.log` |
| Tekst van p. 3, 19 en 52 via de passage-API | 0 | elk bevat letterlijk "income before income taxes" | `artifacts/r3-live-pages.log` |
| `docker compose down --volumes` (eigen project van de worktree) | 0 | acceptatieomgeving weer leeg, zodat stap 1 het aandeel zelf aanmaakt | console |

De run zonder aandeel was vóór een kleine aanpassing van de foutmelding; die meldt nu "doe
eerst stap 1". De selectie `sh scripts/verify-select.sh a3b81b7` gaf alleen `check.sh` en
`test`; die draait de server zelf.

Beslissende uitvoer van de live-proef:

```
EFFECTEN MET ISIN 1
STATUS 201
MEDIATYPE application/pdf
SHA256 b4f2e280c883925ef8f6650f40832d53bb51363a495fcc40198ffe5d90fdae91
EXTRACTIE gereed 111
ZOEKEN 200
TREFFER p. 19 gemarkeerd: Income | taxes | Tax | Income
TREFFER p. 3 gemarkeerd: income | Income | before | income | taxes | Income | taxes
PAGINA 3 gemarkeerd
TREFFER p. 52 gemarkeerd: income | before | income | taxes
VERIFICATIE GESLAAGD: jaarverslag in de acceptatieomgeving, gereed, treffer op pagina 3
```

Zelfcontrole: 1 punt hersteld (Correct: `:1000` in de migratie las SQLAlchemy als
bindparameter; nu `\:` met een toelichting).

Open in deze ronde:

- De browsercontrole (stap 1 en 3 t/m 6) is niet door mij gedaan; die hoort bij de
  Acceptatietest eigenaar. Stap 2 is met het script bewezen in de acceptatieomgeving van
  deze worktree, daarna is die omgeving teruggezet.
- In een passage met meer dan 16.383 woordposities vervalt ook de tussenruimte; daar kan een
  woordgroep missen of ten onrechte treffen. Dat staat als PostgreSQL-beperking in migratie
  en README.
- Een bestaande database met de oude `0016` krijgt de nieuwe kolom niet vanzelf. Alleen
  deze branch had `0016`; de worktree-database is daarom met `down --volumes` geleegd.

## Herstelronde 4 (R4-F1)

Startcommit van de ronde: `2cefcb9`; herstelcommit `d531849`.

- **R4-F1** (Resultaat 2: woordgroep). Oorzaak: de vector voegde de talen samen met `||`.
  Dat verschuift de Nederlandse posities tot achter de Engelse; de tussenruimte van ronde 3
  verdwijnt zodra posities boven 16.383 samenvallen. Zo trof `"tax income"` het Engelse `tax`
  op 16.382 gevolgd door het Nederlandse `incom` op 16.383. Ook met één taal trof een
  woordgroep ten onrechte: een woord op 16.382 en elk later woord (afgekapt op 16.383) staan
  dan "naast elkaar".
- **Herstel** in migratie `0016`: geen `||` en geen tussenruimte meer. De IMMUTABLE functie
  `evidence.passage_search_vector(text)` zet de Engelse en de Nederlandse vorm van elk woord op
  de echte woordpositie. Dat kan, omdat beide configuraties dezelfde parser en dus dezelfde
  posities hebben (gecontroleerd met een gemengde zin met stopwoorden, getallen, e-mail en URL).
  Elke positie boven 15.383 wordt 16.383. Woorden in die zone hebben onderling afstand 0, en
  tot een woord ervoor minstens 1.000; een term van 200 tekens vraagt nooit zo'n afstand. Een
  woordgroep voorbij positie 15.383 wordt zo gemist, nooit ten onrechte gevonden; losse woorden
  blijven vindbaar. De grens van 100.000 tekens, beide taalconfiguraties, de querybouwer en
  de route zijn ongewijzigd. README en ARCHITECTURE.md beschrijven dit.
- **Regressietest** `test_een_woordgroep_loopt_niet_over_de_grens_tussen_de_talen`, uitgebreid:
  één document met "Income taxes.", `"Income " + 8190 × "net loss " + "tax."` (73.721 tekens),
  een passage met `tax` op positie 16.382 en `other income` daarna, en "Tax income rose.".
  `"tax income"` vindt alleen passage 4; `"income taxes"` alleen passage 1; `"net loss"`
  passage 2 en 3.

| Commando | Exit | Resultaat | Log |
|---|---|---|---|
| `docker compose run --rm -T test python - < artifacts/f28-r4-proef.py` (querybouwer van de adapter; oude expressie tegenover `evidence.passage_search_vector`) | 0 | zie hieronder | `artifacts/f28-r4-proef.log` |
| `docker compose run --build --rm test pytest -q tests/test_passage_search_integration.py -k grens_tussen` met de oude `0016` | 1 | `1 failed`: `"tax income"` gaf passage 3 | `artifacts/r4-test-old.log` |
| `docker compose run --build --rm test pytest -q tests/test_passage_search_integration.py` (nieuwe `0016`) | 0 | `18 passed in 30.98s` | `artifacts/r4-passage-search.log` |
| `uv run ruff format --check .`, `ruff check .`, `mypy src tests` (backend) | 0 | `All checks passed!`; `no issues found in 66 source files` | `artifacts/r4-backend-lint.log` |
| `sh scripts/verify-select.sh 2cefcb9` | 0 | `check.sh`, `test`, `verify-f2.6` | console |
| `sh scripts/verify-f2.6.sh` (op `d531849`) | 0 | `F2.6 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.6-20261111T161121Z.log` |

Beslissende uitvoer van de proef (passages: `kort` "Income taxes.", `lang` de reproductie
van 73.721 tekens, `grens` met `tax` op 16.382, `echt` "Tax income rose.", plus drie korte):

```
lengte lang: 73721
"tax income"                     oud   ['lang', 'grens', 'echt']
"tax income"                     nieuw ['echt']
"income taxes"                   oud   ['kort', 'belasting', 'zonder']
"income taxes"                   nieuw ['kort', 'belasting', 'zonder']
before OR tax                    oud   ['kort', 'lang', 'grens', 'echt', 'voor', 'belasting', 'zonder']
before OR tax                    nieuw ['kort', 'lang', 'grens', 'echt', 'voor', 'belasting', 'zonder']
tax -belastingen                 oud   ['kort', 'lang', 'grens', 'echt', 'zonder']
tax -belastingen                 nieuw ['kort', 'lang', 'grens', 'echt', 'zonder']
"net loss"                       oud   ['lang', 'grens']
"net loss"                       nieuw ['lang', 'grens']
```

Via de zoekroute dekken de integratietests dezelfde gevallen: de nieuwe regressietest, en
`before OR tax` en `tax -belastingen` in de bestaande stopwoord- en uitsluitingstests. Ook
`"income before income taxes"`, de 2-MiB-grens (`grensvoor`/`grensna`) en `is`/`"`/`-`
blijven groen. De selectie gaf `check.sh` en `test`; die draait de server zelf.

Zelfcontrole: 2 punten hersteld (Correct: een proefbewering `"net loss tax"` viel in de
afgekapte zone en is geschrapt; Consistent: commentaar in de adapter en ARCHITECTURE.md
noemen de echte woordpositie).

Open in deze ronde:

- Het acceptatiepad (live-script en browsercontrole op pagina 3) is ongewijzigd en in deze
  ronde niet opnieuw gedraaid. Een PDF-pagina heeft naar verwachting veel minder dan 15.383
  woordposities, zodat de afgekapte zone de treffer op pagina 3 niet raakt; dat heb ik niet
  gemeten.
- Een database met een eerdere `0016` krijgt de functie niet vanzelf. Alleen deze branch had
  `0016`; de database van de worktree is leeg en de testdatabase wordt per run opnieuw opgebouwd.
- Het eenmalige proefscript staat in `artifacts/f28-r4-proef.py`.

## Herstelronde 5 (R5-F1)

Startcommit van de ronde: `64bda09`; herstelcommit `77f07ec`.

- **R5-F1** (Resultaat 2: de zoekterm volgt `websearch_to_tsquery` met beide configuraties).
  Oorzaak: de querybouwer haalde de taalvormen uit `ts_debug` op de ruwe term en koppelde die
  aan de woorden van `websearch_to_tsquery('simple')`. De zoekterm deelt tekst soms anders op
  dan de tekstparser: `https://example.com/report.pdf` wordt `https` en
  `/example.com/report.pdf`, terwijl `ts_debug` `example.com/report.pdf`, `example.com` en
  `/report.pdf` geeft. Zonder gekoppelde vorm werden beide woorden als stopwoord weggelaten,
  zodat `tax https://example.com/report.pdf` "Income taxes." vond.
- **Herstel** in `evidence/adapters/postgres.py`: de vormen komen nu van de woorden in de
  structuur zelf. Elk woord gaat opnieuw door `ts_debug` in de drie configuraties. Een woord
  is alleen een stopwoord als het daar als één geheel terugkomt en beide talen het weglaten.
  Komt het niet als geheel terug, dan houdt het zijn eigen vorm en is het nooit een
  stopwoord. Migratie, route, contract en de rest van de querybouwer zijn ongewijzigd.
- **Regressietest**: in `test_een_stopwoord_van_een_taal_blijft_een_zoekwoord` geeft
  `tax https://example.com/report.pdf` nul treffers.

| Commando | Exit | Resultaat | Log |
|---|---|---|---|
| alleen-lezen proef in de worktree-database: `websearch_to_tsquery` simple/english/dutch op de term | 0 | alle drie `'tax' & 'https' & '/example.com/report.pdf'` | console |
| `docker compose run --build --rm test pytest -q tests/test_passage_search_integration.py -k stopwoord_van_een_taal` met de oude adapter | 1 | `1 failed`: `assert [(…, 2)] == []` | `artifacts/r5-test-old.log` |
| `docker compose run --build --rm test pytest -q tests/test_passage_search_integration.py` (nieuwe adapter) | 0 | `18 passed in 33.05s` | `artifacts/r5-passage-search.log` |
| `uv run ruff format --check src tests`, `ruff check src tests`, `mypy` op de twee gewijzigde bestanden (backend) | 0 | `All checks passed!`; `no issues found in 2 source files` | console |
| `sh scripts/verify-select.sh 64bda09` | 0 | `check.sh`, `test`, `verify-f2.6` | console |
| `sh scripts/verify-f2.6.sh` (op `77f07ec`) | 0 | `F2.6 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.6-20261111T162622Z.log` |

Beslissende uitvoer van de vormenquery in de proef (woord, vormen):

```
/example.com/report.pdf|{/example.com/report.pdf,…}
https|{https,https}
before|{befor}
die|{die}
belastingen|{belastingen,belast}
is|{}
```

De bestaande tests voor `before OR tax`, `-belastingen`, `"income before income taxes"` en
`is`/`"`/`-` blijven groen. `check.sh` en `test` draait de server zelf.

Zelfcontrole: geen.

Open in deze ronde:

- Het acceptatiepad (live-script en browsercontrole) is in deze ronde niet opnieuw gedraaid.

## Release hervatten en browsercontrole acceptatie (11 november 2026)

### Blokkade van de deploy

Release #1178 mergede en pushte `main` (`origin/main = 7d2e17b`), maar `deploy.sh` weigerde
door het ongevolgde bestand `.ai/features/lichtere-verify/spec.md` in de hoofdmap
(`artifacts/release-20261111T164137Z.log` in de hoofdmap).

Bij controle om 16:43Z stond dat bestand er al niet meer. Ik heb het niet verplaatst of
verwijderd. Waarneming:

- `git status --porcelain=v1` in `/projects/aim/aimm`: leeg; `## main...origin/main` op `7d2e17b`.
- De map `.ai/features/` is gewijzigd om 16:42:52Z, 18 seconden na de weigering; de map
  `lichtere-verify/` bestaat niet meer en staat nergens anders op het bestandssysteem.
- Een andere sessie schreef om 16:42:16Z een kopie naar
  `/projects/aim/aimm/artifacts/triage-lichtere-verify-20261111/spec-before.md`
  (6372 bytes, SHA-256 `b05720b9949cfe22c3b9ef2694f89b6633b74d29e79c80b5ffb297bf455908ad`).
  Of die kopie gelijk is aan het weggehaalde bestand, is onbekend.

Bewaarkopie buiten de repository, zodat het werk niet verloren gaat als `artifacts/` wordt
opgeruimd:

| Oorspronkelijke locatie | Bewaarlocatie | SHA-256 |
|---|---|---|
| `/projects/aim/aimm/.ai/features/lichtere-verify/spec.md` (via de kopie `artifacts/triage-lichtere-verify-20261111/spec-before.md`) | `/home/appuser/aimm-parked/lichtere-verify-20261111/spec.md` | `b05720b9949cfe22c3b9ef2694f89b6633b74d29e79c80b5ffb297bf455908ad` |

Herstel, pas nadat de server de release heeft afgerond:

```sh
mkdir -p /projects/aim/aimm/.ai/features/lichtere-verify
cp -p /home/appuser/aimm-parked/lichtere-verify-20261111/spec.md /projects/aim/aimm/.ai/features/lichtere-verify/spec.md
sha256sum /projects/aim/aimm/.ai/features/lichtere-verify/spec.md   # b05720b9…908ad
```

Controleer eerst of de sessie die de spec weghaalde, hem niet al elders heeft teruggezet.
Zet de spec anders niet terug in de hoofdmap zolang een deploy kan lopen.

### Browsercontrole, stappen 2–6

Uitgevoerd in Chromium 156.0.8078.80 (image `mcr.microsoft.com/playwright:v1.64.1-noble`,
`playwright-core` 1.64.1 uit `frontend/node_modules`). De container draaide in het netwerk
`pm36-wt163-2f1f19_default`. De browser opende de echte origin
`http://pm36-wt163-2f1f19.localhost:8507`; `--host-resolver-rules` verbond die met `web:3000`,
zoals `frontend/playwright.config.ts`. Ontgrendeld via het formulier met de sleutel uit `.env`.
Het aandeel `ed0fddd9-91fc-4198-9393-c214e25290f9` en document
`494ed152-139d-45bb-92d9-1e3564fd7859` uit de eerdere acceptatierun zijn gebruikt.

Commando (proefscript buiten de repository, `/tmp/f28-browser-script/acc.cjs`):
`docker create … node /script/acc.cjs; docker start -a …` — exit 0,
`BROWSERCONTROLE GESLAAGD`. Log en schermafbeeldingen in
`artifacts/acceptatie-browser-20261111/` van deze worktree.

| Stap | Uitkomst | Waarneming in de browser |
|---|---|---|
| 2 | zoals verwacht | Na herladen van `/aandelen/ed0fddd9-…`: "financial-statements-and-sustainability-notes.pdf Jaarverslag PDF · 1,5 MB · 11 nov 2026, 16:39 Tekst uitgelezen: 111 pagina's". De UI toont extractie `gereed` als "Tekst uitgelezen: N pagina's" (`security-documents.tsx:121-123`). |
| 3 | zoals verwacht | Zoeken op `"income before income taxes"` gaf drie treffers: "· p. 19", "· p. 3", "· p. 52". Bij p. 3: "11 nov 2026, 16:39 · b4f2e280c883"; `<mark>`-delen `income, Income, before, income, taxes, Income, taxes`, in het fragment "Income before income taxes 2,895 2,222". |
| 4 | zoals verwacht | Na een klik op "p. 3": de lezer staat op "Pagina 3 van 111" en begint met "Consolidated … income statement € million, except per share data". |
| 5 | zoals verwacht | Zoeken op `zzqxvw`: "Geen treffers in uitgelezen documenten"; geen resultatenlijst. |
| 6 | zoals verwacht | Zoeken op 201 keer `a`: onder het veld "Gebruik een zoekterm van hoogstens 200 tekens." Het veld krijgt `aria-invalid="true"` en `aria-describedby="document-search-error"`. Er is geen resultatenlijst en geen melding over treffers. |

De browser deed geen requests naar andere hosts dan de acceptatie-origin.

Beperkingen:

- De handelingen zijn geautomatiseerd met Playwright, niet met de hand uitgevoerd. De
  schermafbeeldingen `stap2`–`stap6` zijn nagekeken.
- Na de klik in stap 4 blijft de adresbalk `/aandelen/ed0fddd9-…` zonder
  `?document=…&positie=…`. De link heeft dat `href`, maar de klik opent de lezer in de pagina.
  De acceptatietest vraagt alleen de lezer op pagina 3; ik meld het als waarneming.
- Stap 1 en het live-script van stap 2 zijn niet opnieuw gedraaid; die komen uit de eerdere
  acceptatierun (`artifacts/verify-f2.8-live-20261111T163958Z.log`, exit 0).

<!-- promptmanager-loop-run-trace run=119 -->
## Runspoor looprun #119

Dit runspoor vat het opgeslagen bewijs van looprun #119 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 119
- Keten: `Implementation loop`
- Branch: `delivery/run-119-f2-8-zoeken` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `58a2dc26389d`, spec `34d78f7584ff`

### Release

- Releasecommit: `efcc6177671b`
- Mergecommit: `ce305181f14c`
- Gedeployde commit: `ce305181f14c`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run:
  - 2026-11-11 17:41:34: eigenaar accepteerde de release
  - Release (item #1178), 2026-11-11 17:42:34, uitkomst: failed, merge `7d2e17bda39e`: The release command failed (exit 1).

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `58a2dc26389d`, spec `34d78f7584ff`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `58a2dc26389d`, spec `34d78f7584ff`
- Eerdere controlerondes: 6

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `9f41024249fb`, spec `e6802a4a84ae`, bevindingen: 2
  - hoog: Browserproef: klik op een treffer op pagina 3, blader naar pagina 4 en klik dezelfde treffer opnieuw; de lezer blijft op pagina 4 doordat de key gelijk blijft en DocumentReader zijn positie alleen bij initialisatie overneemt, in strijd met Resultaat 3.
  - hoog: De OR-combinatie van volledige taalqueries omzeilt uitsluitingen bij woordverbuiging: een alleen-lezen PostgreSQL-proef vindt 'Income taxes en belasting.' zowel met 'belastingen' als met '-belastingen' en 'tax -belastingen', waardoor het beloofde uitsluiten met '-woord' niet correct werkt.
- Reviewronde 2: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `6680bb87cd9e`, spec `e6802a4a84ae`, bevindingen: 2
  - hoog: De AND-combinatie verliest geldige OR-treffers: een alleen-lezen PostgreSQL-proef met de actuele querybouwer vindt 'Income before depreciation.' met 'before', maar niet met 'before OR tax', omdat de Engelse stopwoordverwerking 'tax' verplicht maakt, in strijd met Resultaat 2.
  - middel: Acceptatiestap 2 vereist een echte externe PDF, maar de fictieve seed bevat die niet en de test noemt geen live verify-script, waardoor de bronophaling en de daarvan afhankelijke pagina-3-controles niet via het voorgeschreven acceptatiepad uitvoerbaar zijn.
- Reviewronde 3: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `b05e9a9c3966`, spec `e6802a4a84ae`, bevindingen: 2
  - hoog: Een alleen-lezen PostgreSQL-proef met de actuele querybouwer vindt de woordgroep "tax income" in 'Income taxes.' doordat de Engelse eindpositie aansluit op de Nederlandse beginpositie, terwijl beide afzonderlijke taalqueries niets vinden, waardoor Resultaat 2 onjuiste woordgroeptreffers oplevert.
  - middel: Acceptatiestap 2 vereist een echte externe PDF die de fictieve seed niet bevat en noemt geen live verify-script, waardoor de bronophaling en de daarvan afhankelijke pagina-3-controles niet via het voorgeschreven acceptatiepad uitvoerbaar zijn.
- Reviewronde 4: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `1f03ad7dad3d`, spec `821ea3528dc3`, bevindingen: 1
  - hoog: R3-F1 blijft bestaan bij langere passages: een alleen-lezen PostgreSQL-proef met de actuele querybouwer en migratie-expressie vindt "tax income" in 'Income ' + 8190 maal 'net loss ' + 'tax.' (73.721 tekens), terwijl beide afzonderlijke taalqueries niets vinden, doordat de tussenruimte verzadigt en …
- Reviewronde 5: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `a7b13be20c9e`, spec `821ea3528dc3`, bevindingen: 1
  - hoog: Een alleen-lezen PostgreSQL-proef met de actuele querybouwer reduceert 'tax https://example.com/report.pdf' tot alleen 'tax' en vindt daardoor 'Income taxes.', terwijl beide oorspronkelijke websearch\_to\_tsquery-taalqueries die passage afwijzen: onbekende querylexemen worden ten onrechte als stopwoo…
- Reviewronde 6: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `07643ac0f5d4`, spec `821ea3528dc3`, bevindingen: geen bevindingen
- Reviewronde 7: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `58a2dc26389d`, spec `34d78f7584ff`, bevindingen: geen bevindingen

### Acceptatieproeven

- Versie `b5d7d140496e`: ONVOLLEDIG
- Versie `31c41741b87b`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-11 17:41:34: release geaccepteerd, archiveren gekozen
- 2026-11-11 18:12:19: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
