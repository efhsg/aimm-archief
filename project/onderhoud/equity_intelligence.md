# Moduleonderhoud — Equity Intelligence

## Ronde

- **Ronde 1:** 12 november 2026, `volledig`, bronversie `d90df5f`: EI-2026-01 en -02, beoordeeld
  en uitgesteld met een trigger in de [todo](../aimm_todo.md).
- **Scan 1:** 12 november 2026, bronversie `c5d8610`: geen trigger, geen nieuwe bevinding.
- **Scan 2 (deze):** 12–13 november 2026, modus `scan`, stap 2 van de
  [fase-2-afsluiting](../opdrachten/fase-2-afsluiting.md).
  - **Beoordelaar:** Claude Code (desktop-app), provider Anthropic, model Claude Opus 5.5
    (`claude-opus-5-5`).
  - **Bronversie:** `main` op `733acf18670e621d08a2d5723c12c268968b78b0` (boom `a558236e`),
    gelijk aan de getoetste versie; gelezen uit de werkboom, die bij de start leeg was.
  - **Werkboom bij einde:** HEAD gelijk aan de start; `git status --short` toont dit bestand en
    de verslagen van backups, evidence en securities uit de drie gelijktijdige scans.
  - **Verschil sinds scan 1** (`c5d8610..733acf1`): looprun 129 (F2.3, `a3beee9`, merge
    `28edb59`) voegde migratie `0018`, `text_search.py`, zoeken en herbouw in module, use-cases,
    route `/notes/search`, `cli.py` en importcontracten toe, plus een nieuwe integratietest en
    het zoekveld. Looprun 131 (`64613c5`) wijzigde alleen het scrollen naar de lezer. Ongewijzigd:
    `content.py`, `0017`, `note-editor.tsx`, `bootstrap.py`, `evidence/api.py` en de oude tests.
- **Scope:** `backend/src/aimm/equity_intelligence/`, `text_search.py`, migraties `0017` en
  `0018`; consumenten `bootstrap.py:135-139`, `use_cases.py:929-1083`, `http.py:727-805` en
  `1946-2091`, `cli.py:320-329`, `Evidence.documents` en `Evidence.passage`
  (`evidence/api.py:1317-1318`, `1723-1729`); de drie notitieroutes in `openapi.json`;
  `note-editor.tsx` en de bronopening in `security-documents.tsx`; `[tool.importlinter]`;
  `test_note_content.py`, `test_notes_integration.py`, `test_note_search_integration.py`.
- **Uitkomst scan 2:** de trigger van EI-2026-02 is afgegaan (de herbouw uit F2.3 is gebouwd),
  met gedragswijziging. Dat is volgens stap 5.5 van de skill een **concreet signaal**; advies:
  een volledige ronde. Inhoudelijk wijkt geen contractzin af van haar bron, en er is geen
  nieuwe bevinding. Zie [Bevindingen](#bevindingen).

## Bronnen

| Bron | Toepassingsbereik | Latere besluiten |
|---|---|---|
| [ARCHITECTURE.md](../../ARCHITECTURE.md#equity-intelligence) r319-348, Gedeelde zoekcode r350-355 | Actuele module: notities (F2.2), zoeken en herbouw (F2.3), grens met Evidence | Geen |
| [codestandaard](../../.claude/rules/coding-standards.md) r14-31 (Opslagmodellen), r33-40 (Transacties), r42-54 (Leespad), r106-109 (HTTP-grens), r111-129 (Exacte importgrenzen) | Actuele regels voor alle modules | r80-84: ARCHITECTURE beheert nu het Securities-gedrag (`60e3ff5`); raakt deze module niet |
| [definitie §27](../aimm_definition.md#27-modulaire-architectuur) r935-950; §28 r986 | Langetermijnrichting: module bezit eigen data; §28 noemt claims, theses en forecasts, geen notities | MVP gaat voor de bouwscope voor (MVP r72) |
| [plan van aanpak](../aimm_plan_van_aanpak.md) v1.4, §5 F2.2 en F2.3 (r136-137) | Fase 2; F2.2 en F2.3 gebouwd | Geen |
| [MVP](../aimm_mvp.md) v1.22, r68-72, r153-161, r273, r284-303 | MVP-scope van notities en analysegebruik | Besluit 12 november 2026 (r286-291) |
| [techstack](../aimm_techstack.md) r308-342 (Tiptap), r366-370, r377-416 (opslag en zoeken) | Vastgestelde technologie | Uitzondering `sourceReference` zonder zoektekst |
| [F2.2 notities](../../.ai/features/.archive/f2-2-notities/spec.md) | Gebouwd in looprun 123–124 | Besluiten 1-8; lege start (r8-9) |
| [F2.2 notities, ontwerp](../../.ai/features/.archive/f2-2-notities-ontwerp/spec.md) | Alleen frontendweergave (run 125) | — |
| [F2.3 zoeken in notities](../../.ai/features/.archive/f2-3-zoeken-notities/spec.md) | Gebouwd in looprun 129, gearchiveerd | Keuzes 1-3 akkoord (r17-33) |
| [README](../../README.md#notities-in-het-dossier-f22) r953-1001, [zoeken](../../README.md#zoeken-in-notities-f23) r1002-1028 | Gebruikersdocumentatie van notities, zoeken en herbouw | Geen |

Implementatieplan en -verslagen zijn invoer, geen bron; de F2.1-spec (run 131) raakt de module niet.

## Contract

### Hergebruikt bewijs

Niets is opnieuw uitgevoerd. Stand bij scan 2, voor bronversie `733acf1`:

| Controle | Testcommit | Vindplaats | Toepasbaar op de bronversie |
|---|---|---|---|
| `sh scripts/check.sh`, exit 0 (`lint-imports` 10 kept, `test_note_content.py` geslaagd, 301 passed, API-typen actueel) | `85ab0d1` (boom `31508a07`, gelijk aan het mergeresultaat `c019178` in het releaselog) | `artifacts/release-20261112T225009Z.log` r20-99 (lokaal, buiten Git); runspoor looprun 131, [f2-1-twee-aandelen](../../.ai/features/.archive/f2-1-twee-aandelen/implementation/report.md) | Ja, regel 2: voorouder van `733acf1`, en `git diff --name-only 85ab0d1..733acf1` bevat alleen `*.md` (6 bestanden) |
| `docker compose run --build --rm test` (integratiesuite), exit 0 | `85ab0d1` (inhoud `31508a073b7a` in het runspoor) | runspoor looprun 131, Controles | Ja, regel 2, zoals hierboven |
| Acceptatieproef F2.3 (browser), AKKOORD 6/6 | `7613214` | runspoor looprun 129, [f2-3-zoeken-notities](../../.ai/features/.archive/f2-3-zoeken-notities/implementation/report.md) r91 | Historisch; sindsdien wijzigden alleen lezer en scrollen (run 131), niet `security-notes.tsx` |
| Acceptatieproef F2.2 (browser), AKKOORD | `33bfa42` | runspoor looprun 124, [f2-2-notities](../../.ai/features/.archive/f2-2-notities/implementation/report.md) r125 | Historisch; alleen voor K4 aan de editorkant |

Het bewijs van scan 1 (`4849737`, `f21364f`) is vervangen. `check.sh` dekt K2 en K12
(releaselog r42-59) en K3–K5 (r82); de integratiesuite dekt K1, K3, K5–K11 en K13–K15.

### Scan 2: herbeoordeling en steekproef

- **Gewijzigd herbeoordelingspad:** K1 (`migrations/versions/*`, adapter), K2
  (`pyproject.toml`, imports), K5, K8, K9 en K10 (adapter), K6, K10, K11 en K12
  (`use_cases.py`, notities), K13 (`http.py`, nieuwe router). Elk opnieuw beoordeeld tegen
  code en bewijs. Nieuw gedrag met een eigen bron: K14 (zoeken) en K15 (herbouw). K7 is
  ongewijzigd (`get_note`, `Evidence.documents` en `Evidence.passage` gelijk).
- **Steekproef:** K3 en K4, de enige ongewijzigde zinnen die sinds ronde 1 niet opnieuw zijn
  beoordeeld (K7 kreeg dat in scan 1). Beide gelijk aan ronde 1; zie hieronder.
- **Bijgesteld:** K10 en K12 golden letterlijk niet meer voor de herbouw (geen effectfilter;
  meer rijen per transactie). Geen bron eist dat; de zinnen zijn aangepast, oordeel "klopt".
- **Testcommit** van elke zin: `85ab0d1`, tenzij anders vermeld.

### K1 — Eigen gegevens

- **Zin:** notities staan alleen in `equity_intelligence.notes`: titel, Tiptap-JSON, revisie,
  `search_text`, de gegenereerde `search_vector` en tijden. Effect en document staan er alleen
  als ID; de zoekfunctie hoort bij het eigen schema.
- **Bron:** F2.2 r55-59, besluit 1; F2.3 keuze 2 (r28-31); ARCHITECTURE r321-324, r340-344.
- **Code:** `0017_notes.py:29-53`; `0018_note_search.py:30-57`; `api.py:113-126`;
  `adapters/postgres.py:68-86`. **Bescherming:** `test_notes_integration.py:119`, `:283`;
  `test_note_search_integration.py:103`.
- **Oordeel:** waargenomen klopt (`note_search_vector` staat in het eigen schema;
  `docker/backup.sh:73` neemt het schema mee); geverifieerd voldaan.
- **Herbeoordeling bij wijziging van:** `backend/migrations/versions/*`, `adapters/postgres.py`.

### K2 — Importgrens

- **Zin:** Equity Intelligence importeert geen andere module van AIMM, alleen de pure
  `aimm.text_search`; Evidence, Securities en Backups importeren Equity Intelligence niet.
  Alleen `bootstrap.py` importeert de adapter.
- **Bron:** ARCHITECTURE r331-332, r350-355; codestandaard r111-129; F2.3 r100-101.
- **Code:** `adapters/postgres.py:14-25`; `bootstrap.py:18-19`. **Bescherming:**
  importcontracten in `backend/pyproject.toml`, waaronder r137 en r150-160 ("De gedeelde
  zoekcode kent geen module van AIMM"); 10 kept (releaselog r48-59).
- **Oordeel:** waargenomen klopt; geverifieerd voldaan voor de vastgelegde richtingen; de
  richting van Equity Intelligence naar andere modules bewaakt alleen review (notitie).
- **Herbeoordeling bij wijziging van:** `backend/pyproject.toml`, imports in
  `equity_intelligence/` en `text_search.py`.

### K3 — Titel (steekproef scan 2)

- **Zin:** de titel is na trimmen niet leeg, hoogstens 200 tekens en zonder NUL-teken of
  ongeldige Unicode; anders `InvalidNoteError`, aan de HTTP-grens `422`.
- **Bron:** F2.2 r65-66, r96.
- **Code:** `content.py:61-78`; `api.py:34-39`; `http.py:2032-2033`, `2072-2073`;
  `ck_notes_title` (`0017_notes.py:36-37`). **Bescherming:** `test_note_content.py:188-200`;
  `test_notes_integration.py:165`.
- **Oordeel:** waargenomen klopt (aanmaken en wijzigen gebruiken dezelfde `prepare_note`);
  geverifieerd voldaan.
- **Herbeoordeling bij wijziging van:** `content.py`, `0017_notes.py`.

### K4 — Inhoud volgens het editorschema (steekproef scan 2)

- **Zin:** de backend laat precies de nodes, marks en attributen van de editor toe; iets
  anders, een NUL-teken, nesting dieper dan 20 of meer dan 1 MB JSON geeft een fout met reden.
- **Bron:** F2.2 r60-66; techstack r329-335; README r964-967.
- **Code:** `content.py:33-230`; `note-editor.tsx:194-202`. **Bescherming:**
  `test_note_content.py:80-188` (`check.sh`).
- **Oordeel:** waargenomen klopt (bestanden sinds ronde 1 ongewijzigd); geverifieerd voldaan voor
  de backend, voor de echte editor alleen de acceptatieproef van `33bfa42` (historisch).
- **Herbeoordeling bij wijziging van:** `content.py`, `note-editor.tsx`, `frontend/package.json`.

### K5 — Zoektekst

- **Zin:** elke opslag en elke herbouw leidt `search_text` af met dezelfde extractor; een
  bronverwijzing levert geen tekst. De zoekvector volgt titel en `search_text` in dezelfde
  opdracht; de API kan de zoektekst niet zetten.
- **Bron:** F2.2 r75-80, besluit 5; F2.3 Resultaat 1 en 3; techstack r404-416.
- **Code:** `content.py:159-230`; `api.py:38`, `177`; `adapters/postgres.py:68-114`,
  `199-203`; `0018_note_search.py:53-57`; `http.py:727-733` (`extra="forbid"`).
- **Bescherming:** `test_note_content.py:80-121`; `test_notes_integration.py:119`, `:165`;
  `test_note_search_integration.py:133` (opmaak; document-ID geeft nul treffers).
- **Oordeel:** waargenomen klopt; geverifieerd voldaan. Een request met `search_text` is niet
  apart getest (notitie).
- **Herbeoordeling bij wijziging van:** `content.py`, `adapters/postgres.py`, `NoteRequest`.

### K6 — Nieuwe bronverwijzing

- **Zin:** een bronverwijzing die nieuw is ten opzichte van de opgeslagen revisie wijst naar
  een bestaande pagina of passage van een document van hetzelfde effect, ook als het document
  is ingetrokken; een al opgeslagen verwijzing blijft geldig.
- **Bron:** F2.2 r67-70, besluit 3; MVP r153-161; ARCHITECTURE r331-337.
- **Code:** `api.py:128-140`; `use_cases.py:954-969`, `990-996`, `1050-1055`;
  `evidence/api.py:1723-1729`. **Bescherming:** `test_notes_integration.py:283`.
- **Oordeel:** waargenomen klopt (gelijk aan scan 1, +2 regels door imports); geverifieerd
  voldaan.
- **Herbeoordeling bij wijziging van:** `api.py`, `use_cases.py` (notities), `Evidence.passage`.

### K7 — Lezen met bronstatus

- **Zin:** lezen geeft per bronverwijzing bestandsnaam, mediatype, `withdrawn_at` en
  `available`; `available` is false als het document of de positie niet meer bestaat.
- **Bron:** F2.2 r71-74, r88-89; techstack r366-369; MVP r302-303.
- **Code:** `use_cases.py:999-1032`; `http.py:2037-2049`. **Bescherming:**
  `test_notes_integration.py:283`.
- **Oordeel:** waargenomen klopt (pad ongewijzigd); geverifieerd voldaan, behalve een verdwenen
  positie bij een bestaand document (notitie).
- **Herbeoordeling bij wijziging van:** `use_cases.get_note`, `Evidence.documents`,
  `Evidence.passage`.

### K8 — Revisie

- **Zin:** aanmaken geeft revisie 1; elke geslaagde wijziging verhoogt haar met 1. Een andere
  opgeslagen revisie geeft `409` en wijzigt niets; de vergelijking zit in dezelfde
  SQL-opdracht. Zoeken en herbouw wijzigen revisie en `updated_at` niet.
- **Bron:** F2.2 r90-92, besluit 4; F2.3 r108-109; ARCHITECTURE r327-329.
- **Code:** `api.py:113-159`; `adapters/postgres.py:88-114`, `199-203`; `http.py:1946-1950`,
  `2074-2075`. **Bescherming:** `test_notes_integration.py:119`, `:165`, `:194`;
  `test_note_search_integration.py:103` (409 laat treffers gelijk), `:154` (herbouw).
- **Oordeel:** waargenomen klopt; geverifieerd voldaan.
- **Herbeoordeling bij wijziging van:** `api.py`, `adapters/postgres.py`.

### K9 — Definitief verwijderen

- **Zin:** verwijderen is definitief en alleen bij de verwachte revisie; anders `409`. Daarna
  geeft elke route voor die notitie `404` en vindt zoeken haar niet meer.
- **Bron:** F2.2 r93-95, besluit 4; MVP r286; F2.3 r81.
- **Code:** `api.py:160-164`; `adapters/postgres.py:116-125`; `http.py:2079-2089`.
  **Bescherming:** `test_notes_integration.py:241`; `test_note_search_integration.py:103`.
- **Oordeel:** waargenomen klopt; geverifieerd voldaan.
- **Herbeoordeling bij wijziging van:** `api.py`, `adapters/postgres.py`.

### K10 — Effectgrens

- **Zin:** een notitie is alleen via haar eigen effect te lezen, wijzigen, verwijderen of te
  vinden; een onbekend effect, een onbekende notitie of een notitie van een ander effect geeft
  `404` of geen treffer. Alleen de herbouw (CLI) werkt over alle notities.
- **Bron:** F2.2 r96-97; F2.3 r47, r53.
- **Code:** filter op `security_id` in `adapters/postgres.py:51`, `62`, `101`, `120`, `151`;
  zonder filter alleen `185-203` (herbouw, geen HTTP-route: `cli.py:320-329`);
  `use_cases.py:976-977`, `992-993`, `1073-1074`.
- **Bescherming:** `test_notes_integration.py:241`, `:268`;
  `test_note_search_integration.py:133` (dossiergrens), `:210` (onbekend effect `404`).
- **Oordeel:** waargenomen klopt; geverifieerd voldaan.
- **Herbeoordeling bij wijziging van:** `adapters/postgres.py`, `use_cases.py` (notities).

### K11 — Weigeringen en andere modules

- **Zin:** een `409`, `404` of `422` laat de opgeslagen notitie en haar treffers ongewijzigd.
  Notities, zoeken en herbouw wijzigen geen documenten, passages, waarnemingen of snapshots.
- **Bron:** F2.2 Beschermde invarianten (r177-178); F2.3 r43, r106-110.
- **Code:** `use_cases.py:982-1083` (Evidence alleen via `passage` en `documents`).
  **Bescherming:** `test_notes_integration.py:119`, `:165`, `:346`;
  `test_note_search_integration.py:103`, `:210`.
- **Oordeel:** waargenomen klopt; geverifieerd voldaan.
- **Herbeoordeling bij wijziging van:** `use_cases.py` (notities).

### K12 — Transactie-eigenaar

- **Zin:** de use-case bepaalt de transacties via de contextfactory; de adapter commit niet.
  Elke schrijvende use-case schrijft in één transactie: een notitie per handeling, of bij de
  herbouw alle gewijzigde zoekteksten samen.
- **Bron:** codestandaard r33-40; ARCHITECTURE r333-335; F2.3 r53.
- **Code:** `bootstrap.py:135-139`; `adapters/postgres.py:6` (commit alleen in de docstring);
  `use_cases.py:995-996`, `1054-1055`, `1062-1063`, `1082-1083`; `cli.py:320-329` vertaalt de
  fout buiten de transactie.
- **Bescherming:** importcontract "Use-cases importeren geen bootstrap of adapters" KEPT
  (releaselog r50); verder review.
- **Oordeel:** waargenomen klopt: faalt de herbouw halverwege, dan volgt rollback. Niet
  geverifieerd met een gerichte test (notitie: alleen de herleidbare zoektekst is betrokken).
- **Herbeoordeling bij wijziging van:** `use_cases.py` (notities), `bootstrap.py`, `cli.py`.

### K13 — Toegang en netwerk

- **Zin:** elke notitie- en zoekroute vraagt geldige toegang (`401`); schrijvende routes met
  sessiecookie vragen de juiste Origin (`403`); `POST` en `PUT` vragen JSON (`415`); notities,
  zoeken en herbouw doen geen request naar een leverancier of het web.
- **Bron:** F2.2 r161-163; F2.3 r93-94; codestandaard r42-54.
- **Code:** `http.py:1953-1984`, `1987-1995` (`Depends(access.require)`), opgenomen in
  `http.py:976-977`.
- **Bescherming:** `test_notes_integration.py:346`; `test_note_search_integration.py:210`
  (`401`); `network == []` in notities `:119`, `:346` en zoeken `:103`, `:133`, `:210`.
- **Oordeel:** waargenomen klopt; geverifieerd voldaan, behalve "geen netwerk" bij de herbouw
  (`:154` blokkeert het netwerk niet; notitie).
- **Herbeoordeling bij wijziging van:** `http.py` (notitierouters, toegang).

### K14 — Zoeken (nieuw in scan 2)

- **Zin:** zoeken vindt notities van dit effect op titel en tekst, met dezelfde zoekterm en
  querybouw als passages; hoogstens 50 treffers, best passend eerst, dan laatst gewijzigd, met
  `truncated` en een fragment als tekstdelen. Een lege, te lange (>200) of NUL bevattende term
  geeft `422`; een term zonder betekenisvol woord geeft nul treffers.
- **Bron:** F2.3 Resultaat 2 (r44-52); README r1002-1016; ARCHITECTURE r340-348.
- **Code:** `api.py:47-59`, `165-167`; `contracts.py:20-21`, `73-110`;
  `adapters/postgres.py:127-183`; `text_search.py`; `use_cases.py:1066-1076`;
  `http.py:1953-1984`, vóór `_notes_router` opgenomen (`976-977`).
- **Bescherming:** `test_note_search_integration.py:103`, `:133`, `:186`, `:199`, `:210`.
- **Oordeel:** waargenomen klopt; geverifieerd voldaan.
- **Herbeoordeling bij wijziging van:** `adapters/postgres.py`, `text_search.py`,
  `0018_note_search.py`, `api.py` (`note_term`).

### K15 — Herbouw (nieuw in scan 2)

- **Zin:** `aimm notities herbouw` leidt in één transactie `search_text` van elke notitie
  opnieuw af; inhoud, titel, revisie en `updated_at` blijven gelijk. Weigert de huidige controle
  een opgeslagen notitie, dan meldt de herbouw welke, wijzigt niets en eindigt met exit 1.
- **Bron:** F2.3 Resultaat 3 (r53-56), keuze 3; README r1018-1028 (het faalgeval alleen daar,
  r1026-1028).
- **Code:** `api.py:169-183`; `adapters/postgres.py:185-203`; `use_cases.py:1079-1083`;
  `cli.py:320-329`. **Bescherming:** `test_note_search_integration.py:154` (normaal pad; tweede
  run `0 gewijzigd`).
- **Oordeel:** waargenomen klopt; geverifieerd voldaan voor het normale pad, niet voor het
  faalpad (exit 1; notitie, zie EI-2026-02).
- **Herbeoordeling bij wijziging van:** `api.py` (`rebuild_search_text`), `content.py`, `cli.py`.

### Vergelijking van de schrijfpaden

Aanmaken, wijzigen en herbouw leiden `search_text` af met dezelfde `check_content`
(`api.py:38`, `177`); aanmaken en wijzigen delen de titelcontrole; aanmaken controleert alle
verwijzingen, wijzigen alleen de nieuwe (K6). Geen seed schrijft notities; de enige unieke
sleutel is `id`. Lezen en herbouw eisen dat opgeslagen inhoud de huidige validator doorstaat
(EI-2026-02); de editor zoekt het bronlabel hoofdlettergevoelig op (EI-2026-01).

## Bevindingen

| ID | Klasse | Locatie | Bron | Last of risico | Zekerheid |
|---|---|---|---|---|---|
| EI-2026-01 | Gedrag zonder bron; na beoordeling neigt het naar Functionele fout | `content.py:118-126`; `note-editor.tsx:18-20`, `44-49`, `81-87`; `use_cases.py:1013-1015`; `security-documents.tsx:255`, `412` | F2.2 r63-64 (`documentId` "(UUID)"); F2.2 r27, r108-110, README r970-973, r991-993 en MVP r157-159 schrijven label, lezer en "bron niet meer beschikbaar" voor | Een `documentId` in hoofdletters wordt geaccepteerd en ongewijzigd opgeslagen (`content.py:122` vergelijkt met `.lower()`); de API geeft kleine letters terug (`http.py:768`). De editor vindt dan geen label, en de link opent de lezer niet (vergelijking op `id` in `security-documents.tsx:412`). Alleen via de API of geplakte HTML; **Bron invoegen** schrijft kleine letters. Laag risico. | [ZEKER] voor de code; [TE VERIFIËREN] voor de weergave |
| EI-2026-02 | Gedrag zonder bron | `api.py:42-44`, `136-139`, `169-179`; `content.py:233-235`; `use_cases.py:1008`; `http.py:2040-2045` | Techstack r334-335 ("bij wijziging van hun opgeslagen structuur, schemamigraties"); geen bron over een opgeslagen notitie die de huidige validator niet meer aanvaardt, behalve voor de herbouw (README r1026-1028) | Lezen en wijzigen controleren de opgeslagen inhoud opnieuw. Voldoet een notitie niet meer, dan geeft `GET` `500` (alleen `NoteNotFoundError` wordt vertaald) en `PUT` `422`; via de UI is ze dan ook niet te verwijderen (**Verwijderen** alleen bij een geopende notitie, `security-notes.tsx:425`). Sinds run 129 stopt ook de herbouw dan geheel (exit 1, niets gewijzigd), zoals de README zegt. Nu onbereikbaar: er is geen strengere validator of nieuw schema. | [ZEKER] voor de code; het risico is voorwaardelijk |

Geen functionele fout, structurele afwijking, verouderde documentatie of tegenstrijdige
betekenis. Voor de herbouw bij ongeldige inhoud gezocht met `grep` op "herbouw" in `README.md`,
`ARCHITECTURE.md`, `project/*.md` en de F2.3-spec: alleen README r1026-1028 regelt het, en de
code volgt dat; geen nieuwe bevinding.

**Scan 2:** geen nieuwe bevindingen, in geen enkele klasse. Er is nog geen opgeloste of
afgewezen bevinding.

## Herstelpakket

Voorstel, nog niet beoordeeld; er is niets uitgevoerd.

### EI-2026-01 — vorm van `documentId`

- **A (aanbevolen), bugfix:** `content.py` weigert een `documentId` die niet de canonieke vorm
  in kleine letters heeft (`str(UUID(x)) != x`), met de bestaande reden "geen UUID". De inhoud
  blijft ongewijzigd opgeslagen, zoals F2.2 Meetbare acceptatie 3 eist. De API weigert dan
  hoofdletters met `422`; het UI-pad verandert niet. Acceptatie: een geval in
  `test_note_content.py` met hoofdletters geeft `InvalidNoteError` met "UUID". Dit is ook een
  trigger van EI-2026-02: doe de controle hieronder vóór de release.
- **B:** geen wijziging; leg vast dat alleen de editor notities schrijft.
- **C:** de backend zet `documentId` om naar kleine letters; dat botst met "dezelfde
  JSON-waarde". Niet aanbevolen.

Controle op echte gegevens bij A, buiten de spec: tel op `aimm-dev` de notities met een
`documentId` met hoofdletters (`content::text ~ '"documentId": ?"[^"]*[A-F]'`). Beslisregel: 0
is voldaan; meer is een eenmalige omzetting, met een besluit van Erwin.

### EI-2026-02 — oude inhoud na een strengere validator

Nu geen wijziging. De herbouw is met run 129 geregeld (stopt, wijzigt niets; README r1026-1028).
Open: een migratie bij een strengere validator of nieuw schema (techstack r334-335), en een
leespad dat een ongeldige notitie niet als `500` laat eindigen.

## Open punten

Beide staan in de [todo](../aimm_todo.md), Nice-to-have (r176-177).
| ID | Trigger voor heroverweging | Voorgestelde todo-regel |
|---|---|---|
| EI-2026-01 | Bij de volgende wijziging aan `equity_intelligence/content.py` of `note-editor.tsx` | Ongewijzigd (todo r176). |
| EI-2026-02 | Een wijziging van `content.py` die iets weigert wat eerder geldig was, of een hogere `NOTE_SCHEMA_VERSION` | `- [ ] EI-2026-02: neem bij een strengere notitievalidator of een nieuw notitieschema een migratie van bestaande notities op, en laat lezen van een ongeldige notitie niet met 500 eindigen. Trigger: zo'n wijziging aan content.py of een hogere NOTE_SCHEMA_VERSION.` (vervangt todo r177: de herbouw in F2.3 is gebouwd) |

**Triggers bij scan 2** (`c5d8610..733acf1`, alleen `main`):

- EI-2026-01: niet afgegaan; `content.py` en `note-editor.tsx` ongewijzigd. Run 131 liet de
  vergelijking op `id` (`security-documents.tsx:412`) en de start uit `open` (r255-256) gelijk.
- EI-2026-02: **afgegaan** door de herbouw uit F2.3 (`api.py:169-183`), met gedragswijziging:
  een ongeldige opgeslagen notitie laat nu ook de herbouw falen. De andere triggers niet:
  `content.py` ongewijzigd, `NOTE_SCHEMA_VERSION` is 1 (`contracts.py:14`). Risico blijft
  voorwaardelijk en nu onbereikbaar.

## Niet onderzocht

- Geen test, build of container gedraaid; `aimm-dev` niet bekeken (hoofdletters in
  `documentId` daar onbekend). Van het bewijs alleen runsporen en het releaselog van run 131.
- De querybouw in `text_search.py` zelf (zie het [moduleverslag Evidence](evidence.md)).
- Frontend buiten editorschema, labelopzoeking en zoekveld; het zoekveld niet in een browser.
- `Evidence.passage` en `Evidence.documents` zelf; herstel van een back-up met schema
  `equity_intelligence` (rechten en de functie uit `0018`); branches buiten `main`.

## Meting

- **Scan 2:** start 12 november 2026 23:57, einde 13 november 00:07 (CET), volgens `date`.
- **Omvang van dit bestand:** 349 regels, gemeten vóór het invullen van dit getal.
