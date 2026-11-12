# Moduleonderhoud — Equity Intelligence

## Ronde

- **Datum:** 12 november 2026. Ronde 1, modus `volledig`: de eerste beoordeling van de module
  volgens [module-review](../../.claude/skills/module-review.md).
- **Beoordelaar:** Claude Code (desktop-app), provider Anthropic, model Claude Opus 5.5
  (`claude-opus-5-5`).
- **Bronversie:** `main` op `d90df5fb5a637dd3b056a6d78865b9e2d5a51db5` (boom `9d89e99a`),
  gelezen uit de werkboom.
- **Werkboom bij start:** `git status --short` leeg.
- **Werkboom bij einde:** `git status --short` toont dit bestand en
  `?? project/onderhoud/backups.md`, van een gelijktijdige moduleronde buiten deze scope. HEAD
  is gelijk aan de start; `git diff --name-only d90df5f..HEAD` is leeg.
- **Scope:**
  - `backend/src/aimm/equity_intelligence/` (`contracts.py`, `content.py`, `api.py`,
    `adapters/postgres.py`)
  - `backend/migrations/versions/0017_notes.py`
  - consumenten: `backend/src/aimm/application/bootstrap.py:135-139`,
    `use_cases.py:927-1061`, `http.py:726-782` en `1923-2037`; voor de verwijzingscontrole
    `Evidence.documents` en `Evidence.passage` (`evidence/api.py:1317-1318`, `1723-1729`)
  - in `frontend/src/generated/openapi.json`: `/api/v1/securities/{security_id}/notes` en
    `/{note_id}`
  - `frontend/src/components/note-editor.tsx` (editorschema en bronlabel), omdat `content.py`
    zich daarop beroept
  - `[tool.importlinter]` in `backend/pyproject.toml`
  - tests: `backend/tests/test_note_content.py`, `backend/tests/test_notes_integration.py`;
    `scripts/verify-select.sh`
- **Lopend werk:** geen branch of worktree bevat bij de start wijzigingen in de scope
  (`git diff --name-only main...<branch>` voor alle lokale branches). F2.2 staat op `main`
  (looprun 123–125); F2.3 is een open spec en niet gebouwd.
- **Uitkomst:** ronde afgerond, nog niet beoordeeld. Twee bevindingen, beide Gedrag zonder
  bron; geen functionele fout, geen structurele afwijking.
- **Beoordeling:** 12 november 2026, getoetst tegen code en bronnen door een aparte Claude
  Code-toetsing en op verzoek van Erwin verwerkt; zie [Beoordeling](#beoordeling). Op zeven
  plekken wezen regelverwijzingen naar `api.py` en `adapters/postgres.py` buiten die bestanden;
  die zijn gecorrigeerd. EI-2026-01 neigt na beoordeling naar Functionele fout.
- **Afsluiting:** 12 november 2026. EI-2026-01 en -02 zijn uitgesteld met een trigger in de
  [todo](../aimm_todo.md); daarmee is de ronde afgerond. De module heeft twee open bevindingen.
- **Scan 1:** 12 november 2026, modus `scan`, dezelfde beoordelaar. Bronversie `main` op
  `c5d861079aad1f762215758435c9e16cc0730581` (boom `27bd73b4`), gelezen uit de werkboom; scope
  als ronde 1. Werkboom bij start en einde: `git status --short` leeg op dit bestand na; HEAD
  bleef `c5d8610`. Binnen de scope wijzigde sinds `d90df5f` alleen: `http.py` (docstring
  `ChoiceResponse`, r467-468), `evidence/api.py` (`Evidence._inputs` geeft de kalender aan
  `current_choices`, r1543-1550) en in `openapi.json` de beschrijving van `ChoiceResponse`, alle
  uit looprun 127 (Evidence). Geen notitiecode, notitieroute, `Evidence.passage` of
  `Evidence.documents` gewijzigd. Herbeoordeeld: K5, K6, K7 en K13 op het verschil, steekproef
  K10 en K12; bewijs hergebruikt van `4849737` en `f21364f`
  ([Hergebruikt bewijs](#hergebruikt-bewijs)). Geen trigger afgegaan, geen nieuwe bevinding:
  geen nieuw signaal binnen de onderzochte scope. Alle regelverwijzingen in dit verslag zijn
  bijgewerkt naar `c5d8610` (`http.py` +1 na r467, `evidence/api.py` +1 na r1542, README +4 na
  r630, todo +3 na r83 en +6 na r170).

## Bronnen

| Bron | Toepassingsbereik | Latere besluiten |
|---|---|---|
| [ARCHITECTURE.md](../../ARCHITECTURE.md#equity-intelligence) r319-338 | Actuele module: notities (F2.2), grens met Evidence | Geen |
| [codestandaard](../../.claude/rules/coding-standards.md) r14-31 (Opslagmodellen), r33-40 (Transacties), r104-107 (HTTP-grens), r109-127 (Exacte importgrenzen) | Actuele regels voor alle modules; Securities is het referentiepatroon | Geen |
| [definitie §27](../aimm_definition.md#27-modulaire-architectuur) r935-950; §28 r986 | Langetermijnrichting: module bezit eigen data; §28 noemt voor Equity Intelligence claims, theses en forecasts, geen notities | MVP gaat voor de bouwscope voor: "Research valt onder Equity Intelligence" (MVP r72) |
| [plan van aanpak](../aimm_plan_van_aanpak.md) v1.4, §2 Beoordelingsregel, §5 F2.2 en F2.3 (r136-137) | Fase 2; F2.2 gebouwd, F2.3 open | Geen |
| [MVP](../aimm_mvp.md) v1.22, r68-72 (modules), r273 (notities: alleen actuele inhoud), r153-161 (notitieverwijzing beschermt geen document), r284-303 (notities en analysegebruik) | MVP-scope | Besluit 12 november 2026 (r286-291) |
| [techstack](../aimm_techstack.md) r308-342 (Tiptap), r366-370 (bronverwijzing volgt actuele extractie), r377-416 (documentopslag en zoeken, uitzondering r404-410) | Vastgestelde technologie; zoekvector en herbouw horen bij F2.3 | Uitzondering `sourceReference` zonder zoektekst (12 november) |
| [F2.2 notities](../../.ai/features/.archive/f2-2-notities/spec.md) | Gebouwd in looprun 123, vervolg 124 (lege start), gearchiveerd | Besluiten 1-8 (12 november); lege start (r8-9) |
| [F2.2 notities, ontwerp](../../.ai/features/.archive/f2-2-notities-ontwerp/spec.md) | Alleen weergave in de frontend; "Geen wijziging aan backend, API" (r102). Gemerged in run 125 (`60c553e`) | — |
| [F2.3 zoeken in notities](../../.ai/features/.archive/f2-3-zoeken-notities/spec.md) | Open spec, ter beoordeling; nog geen gedrag op `main` | — |
| [README](../../README.md#notities-in-het-dossier-f22) r953-1000 | Gebruikersdocumentatie van notities en API | Geen |

Het implementatieplan noemt notities alleen als fasescope (r78, r118) en is geen bron voor
dit contract. Het [verslag](../../.ai/features/.archive/f2-2-notities/implementation/report.md)
is invoer, geen bron.

## Contract

### Hergebruikt bewijs

Niets is opnieuw uitgevoerd. Stand bij scan 1, voor bronversie `c5d8610`:

| Controle | Testcommit | Vindplaats | Toepasbaar op de bronversie |
|---|---|---|---|
| `sh scripts/check.sh`, exit 0 (`lint-imports` 9 kept, `tests/test_note_content.py` geslaagd, 301 passed, API-typen actueel) | `4849737` (boom `203bc2f2`, gelijk aan releasecommit `633b367`) | `artifacts/release-20261112T182311Z.log` r25-103 (laag 1 op het mergeresultaat; lokaal, buiten Git); runspoor looprun 127, [evi-keuze-vervalt](../../.ai/features/.archive/evi-keuze-vervalt/implementation/report.md) r29-30 | Ja, regel 2: voorouder van de bronversie, en `git diff --name-only 4849737..c5d8610` bevat alleen `*.md` (6 bestanden) |
| `docker compose run --build --rm test` (`pytest -m integration`), exit 0 | `f21364f` (boom `c8ab4028`, de "inhoud" in het runspoor) | runspoor looprun 127, r24 | Ja, regel 3: `sh scripts/verify-select.sh f21364f` selecteert alleen `sh scripts/check.sh`; het verschil (`backups-view.tsx` uit looprun 128 en Markdown) raakt de integratiesuite niet |
| `check.sh` en integratiesuite, exit 0 | `7e54867` | runspoor looprun 126, [sec-identifier-per-effect](../../.ai/features/.archive/sec-identifier-per-effect/implementation/report.md) r139-140 | Historisch voor `c5d8610`: `verify-select.sh 7e54867` selecteert ook de integratiesuite. Gold in ronde 1 via regel 2; vervangen door de rijen hierboven |
| Acceptatieproef F2.2 (browser, echte backend), AKKOORD | `33bfa42` | runspoor looprun 124, [f2-2-notities](../../.ai/features/.archive/f2-2-notities/implementation/report.md) r125 | Historisch: sindsdien wijzigde `note-editor.tsx` (`c767de7`, alleen markup; de extensieconfiguratie is gelijk gebleven) |

Het bewijs van looprun 128 (boom `21a5cc35` = `a8cbd6f`) is niet gebruikt:
`verify-select.sh ba8252b` selecteert de integratiesuite, omdat de Evidence-wijziging van run
127 erna kwam. `verify-select.sh` drukt `sh scripts/check.sh` altijd af, ook bij een verschil
van alleen Markdown (`verify-select.sh 633b367`); voor `check.sh` beslist dus regel 1 of 2.

Per contractzin, en waarom:

- `4849737` (`check.sh`, regel 2): K2 en K12 via de importcontracten (releaselog r47-63), en
  K3, K4 en K5 via `test_note_content.py` (r86).
- `f21364f` (integratiesuite, regel 3): K1, K3, K5, K6, K7, K8, K9, K10, K11 en K13 via
  `test_notes_integration.py`.
- K4 voor de echte editor: alleen de acceptatieproef van `33bfa42`, historisch.

Tot ronde 1 (`d90df5f`) wijzigde sinds de release van run 124 (`33bfa42`) in de backendscope
niets (`git log 33bfa42..d90df5f` op de scopepaden geeft alleen `c767de7`, frontend). Sinds
`d90df5f` wijzigden alleen de Evidence-regels uit [Scan 1](#ronde).

### Scan 1: herbeoordeling en steekproef

- **Gewijzigd herbeoordelingspad:** op het benoemde onderdeel geen. Op bestandsniveau wel:
  `http.py` (K5 `NoteRequest`, K13 `_notes_router`) en `evidence/api.py` (K6 en K7
  `Evidence.passage`, `Evidence.documents`). De hunks raken alleen `ChoiceResponse`
  (`http.py:467-468`) en `Evidence._inputs` (`evidence/api.py:1543-1550`). K5, K6, K7 en K13
  zijn daarom op het verschil herbeoordeeld: de code op de nieuwe regels is gelezen
  (`http.py:726-732`, `1936-1944`, `1982-1995`; `evidence/api.py:1317-1318`, `1723-1729`) en
  is gelijk aan ronde 1. Oordelen ongewijzigd; bewijs zoals hierboven.
- **Steekproef:** alle zinnen zijn in ronde 1 op dezelfde dag beoordeeld. Bij gelijke leeftijd
  gekozen: K10, de effectgrens (een fout in de toegangsgrens is een risico uit Proportioneel
  testen), en K12, de enige zin met "niet geverifieerd".
  - K10: elke query filtert op `security_id` (`adapters/postgres.py:40`, `51`, `90`, `109`);
    lijst en aanmaken controleren het effect (`use_cases.py:974-975`, `990-991`);
    `test_notes_integration.py:241` en `:268` eisen `404` via een ander of onbekend effect.
    Waargenomen klopt, geverifieerd voldaan (`f21364f`).
  - K12: `bootstrap.py:135-139` geeft één sessie en transactie; de adapter commit niet
    (`adapters/postgres.py:5` is de enige vermelding, in de docstring). Elke use-case schrijft
    in één laatste transactie (`use_cases.py:993-994`, `1052-1053`, `1060-1061`); de controles
    vooraf lezen in eigen korte transacties. Importcontract "Use-cases importeren geen
    bootstrap of adapters" KEPT (releaselog r55). Waargenomen klopt; geverifieerd blijft
    "niet geverifieerd met een gerichte test", zonder bevinding.

### K1 — Eigen gegevens

- **Zin:** notities staan alleen in `equity_intelligence.notes`: titel, Tiptap-JSON (`jsonb`),
  `schema_version` 1, revisie, `search_text` en tijden. Het effect en een document staan er
  alleen als ID; er is geen verwijzende sleutel naar een andere module.
- **Bron:** F2.2 r55-59 en besluit 1; techstack r377-391; ARCHITECTURE r321-324; definitie §27.
- **Code:** `backend/migrations/versions/0017_notes.py:29-53`; `api.py:78-92`;
  `adapters/postgres.py:57-76`.
- **Bescherming:** `test_notes_integration.py:119` (opgeslagen rij), `:283` (document
  verwijderd, notitie blijft).
- **Waargenomen:** klopt. De back-up (`docker/backup.sh:73`, alles behalve schema `backup`)
  neemt het schema mee.
- **Geverifieerd:** voldaan.
- **Testcommit:** `f21364f` (integratiesuite, regel 3); in ronde 1 `7e54867`.
- **Herbeoordeling bij wijziging van:** `backend/migrations/versions/*`, `adapters/postgres.py`.

### K2 — Importgrens

- **Zin:** Equity Intelligence importeert geen andere module; Evidence, Securities en Backups
  importeren Equity Intelligence niet. Alleen `bootstrap.py` importeert de adapter, en
  Application gebruikt `content.py` niet direct.
- **Bron:** ARCHITECTURE r331-332; codestandaard r109-127; F2.2 Beoordeelbare acceptatie (r169-170).
- **Code:** imports in `equity_intelligence/*.py`; `bootstrap.py:18-19`; `use_cases.py:22-29`.
- **Bescherming:** importcontracten `backend/pyproject.toml` (adapters beschermd, "Application
  gebruikt alleen de voordeur van Equity Intelligence", "Evidence kent Equity Intelligence
  niet", domein importeert Application niet, contracten zonder infrastructuur, acyclisch).
- **Waargenomen:** klopt. De module importeert alleen stdlib, SQLAlchemy (adapter) en zichzelf.
- **Geverifieerd:** voldaan voor de vastgelegde richtingen. Dat Equity Intelligence zelf
  Evidence of Securities niet importeert, bewaakt geen contract; alleen review (notitie, geen
  bevinding: geen risico uit Proportioneel testen).
- **Testcommit:** `4849737` (importcontracten in `check.sh`, regel 2); in ronde 1 `7e54867`.
- **Herbeoordeling bij wijziging van:** `backend/pyproject.toml`, imports in `equity_intelligence/`.

### K3 — Titel

- **Zin:** de titel is na trimmen niet leeg, hoogstens 200 tekens en zonder NUL-teken of
  ongeldige Unicode; anders `InvalidNoteError` met reden, aan de HTTP-grens `422`.
- **Bron:** F2.2 r65-66, r96.
- **Code:** `content.py:61-78`; `http.py:1978-1979`, `2018-2019`; constraint `ck_notes_title`
  (`0017_notes.py:36-37`).
- **Bescherming:** `test_note_content.py:190-200`; `test_notes_integration.py:165`.
- **Waargenomen:** klopt. Aanmaken en wijzigen gebruiken dezelfde `prepare_note`. Python trimt
  ruimer dan `btrim` in de constraint, dus de database weigert nooit wat de module toelaat.
- **Geverifieerd:** voldaan.
- **Testcommit:** `4849737` (`test_note_content.py` in `check.sh`, regel 2) en `f21364f` (integratiesuite, regel 3); in ronde 1 `7e54867`.
- **Herbeoordeling bij wijziging van:** `content.py`, `0017_notes.py`.

### K4 — Inhoud volgens het editorschema

- **Zin:** de backend laat precies de nodes, marks en attributen van de geconfigureerde editor
  toe; een andere node, mark of attribuut, een NUL-teken, nesting dieper dan 20 of meer dan
  1 MB JSON geeft een fout met reden.
- **Bron:** F2.2 r60-66; techstack r329-335; README r964-967.
- **Code:** `content.py:33-230`; `frontend/src/components/note-editor.tsx:194-202` (StarterKit
  zonder `code`, `codeBlock`, `horizontalRule`, `strike`, `underline`, `link`; koppen 2 en 3).
- **Bescherming:** `test_note_content.py:80-188` (handgeschreven editorfixture plus 22
  ongeldige gevallen).
- **Waargenomen:** klopt. Positie en lijststart zijn begrensd op 2³¹−1, zodat de opzoeking in
  Evidence geen databasefout geeft.
- **Geverifieerd:** voldaan voor de backend. Dat de echte editor alleen deze vorm oplevert,
  toonde alleen de acceptatieproef van run 124 (historisch); de fixture is niet uit de editor
  afgeleid.
- **Testcommit:** `4849737` (`check.sh`, regel 2); in ronde 1 `7e54867`.
- **Herbeoordeling bij wijziging van:** `content.py`, `note-editor.tsx` (extensies),
  `frontend/package.json` (Tiptap-versie).

### K5 — Zoektekst

- **Zin:** elke opslag leidt `search_text` af in leesvolgorde: opmaak voegt zonder spatie
  samen, elk tekstblok is een regel, `hardBreak` is een regeleinde, een bronverwijzing levert
  geen tekst. Inhoud en zoektekst staan in dezelfde opdracht; de API kan de zoektekst niet zetten.
- **Bron:** F2.2 r75-80 en besluit 5; techstack r404-416.
- **Code:** `content.py:159-230`; `adapters/postgres.py:57-104`; `http.py:726-732`
  (`extra="forbid"`).
- **Bescherming:** `test_note_content.py:80-121`; `test_notes_integration.py:119`, `:165`.
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan. Dat een request met `search_text` wordt geweigerd, is niet apart
  getest (notitie).
- **Testcommit:** `4849737` (`test_note_content.py` in `check.sh`, regel 2) en `f21364f` (integratiesuite, regel 3); in ronde 1 `7e54867`.
- **Herbeoordeling bij wijziging van:** `content.py`, `adapters/postgres.py`, `NoteRequest` in `http.py`.

### K6 — Nieuwe bronverwijzing

- **Zin:** een bronverwijzing die nieuw is ten opzichte van de opgeslagen revisie wijst naar
  een bestaande pagina of passage van een document van hetzelfde effect, ook als het document
  is ingetrokken. Een verwijzing die al in de opgeslagen revisie stond, blijft geldig.
- **Bron:** F2.2 r67-70 en besluit 3; MVP r153-161; ARCHITECTURE r331-337.
- **Code:** `api.py:93-106`; `use_cases.py:952-967`, `988-994`, `1048-1053`;
  `evidence/api.py:1723-1729`.
- **Bescherming:** `test_notes_integration.py:283` (ander effect, onbekende positie, onbekend
  document `422`; opslaan na verwijderen document; nieuwe verwijzing naar verwijderd document `422`).
- **Waargenomen:** klopt. De controle loopt in een eigen korte transactie vóór het opslaan; een
  document dat daartussen verdwijnt, eindigt als `available: false`, zoals bedoeld.
- **Geverifieerd:** voldaan.
- **Testcommit:** `f21364f` (integratiesuite, regel 3); in ronde 1 `7e54867`.
- **Herbeoordeling bij wijziging van:** `api.py`, `use_cases.py` (notities), `Evidence.passage`.

### K7 — Lezen met bronstatus

- **Zin:** lezen geeft per bronverwijzing bestandsnaam, mediatype, `withdrawn_at` en
  `available`; `available` is false als het document of de positie niet meer bestaat.
- **Bron:** F2.2 r71-74, r88-89; techstack r366-369; MVP r302-303.
- **Code:** `use_cases.py:997-1030`; `http.py:1982-1995`.
- **Bescherming:** `test_notes_integration.py:283` (verwijderd document, ingetrokken document).
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan voor verwijderd en ingetrokken; niet geverifieerd voor een
  verdwenen positie bij een bestaand document (notitie).
- **Testcommit:** `f21364f` (integratiesuite, regel 3); in ronde 1 `7e54867`.
- **Herbeoordeling bij wijziging van:** `use_cases.get_note`, `Evidence.documents`, `Evidence.passage`.

### K8 — Revisie

- **Zin:** aanmaken geeft revisie 1; elke geslaagde wijziging verhoogt de revisie met 1, ook
  bij gelijke inhoud. Een andere opgeslagen revisie geeft `409` met de actuele revisie en
  wijzigt niets. De vergelijking zit in dezelfde SQL-opdracht, zodat van twee gelijktijdige
  wijzigingen precies één slaagt.
- **Bron:** F2.2 r90-92 en besluit 4; MVP r286-289; ARCHITECTURE r327-329.
- **Code:** `api.py:78-124`; `adapters/postgres.py:77-104`; `http.py:1926-1930`, `2020-2021`.
- **Bescherming:** `test_notes_integration.py:119`, `:165`, `:194` (gelijktijdig).
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan.
- **Testcommit:** `f21364f` (integratiesuite, regel 3); in ronde 1 `7e54867`.
- **Herbeoordeling bij wijziging van:** `api.py`, `adapters/postgres.py`.

### K9 — Definitief verwijderen

- **Zin:** verwijderen is definitief en alleen bij de verwachte revisie; anders `409` met de
  actuele revisie. Daarna geeft elke route voor die notitie `404`.
- **Bron:** F2.2 r93-95 en besluit 4; MVP r286.
- **Code:** `api.py:125-131`; `adapters/postgres.py:105-114`; `http.py:2024-2035`.
- **Bescherming:** `test_notes_integration.py:241`.
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan.
- **Testcommit:** `f21364f` (integratiesuite, regel 3); in ronde 1 `7e54867`.
- **Herbeoordeling bij wijziging van:** `api.py`, `adapters/postgres.py`.

### K10 — Effectgrens

- **Zin:** een notitie is alleen via haar eigen effect te lezen, wijzigen of verwijderen;
  een onbekend effect, een onbekende notitie of een notitie van een ander effect geeft `404`.
- **Bron:** F2.2 r96-97.
- **Code:** `adapters/postgres.py:36-114` (elke query filtert op `security_id`);
  `use_cases.py:974-975`, `990-991`.
- **Bescherming:** `test_notes_integration.py:241`, `:268`.
- **Waargenomen:** klopt. Lezen, wijzigen en verwijderen controleren het effect niet apart;
  de filter op `security_id` geeft dan `404`. Securities kent geen verwijderen, dus een
  notitie kan niet verweesd raken.
- **Geverifieerd:** voldaan.
- **Testcommit:** `f21364f` (integratiesuite, regel 3); in ronde 1 `7e54867`.
- **Herbeoordeling bij wijziging van:** `adapters/postgres.py`, `use_cases.py` (notities).

### K11 — Weigeringen en andere modules

- **Zin:** een `409`, `404` of `422` laat de opgeslagen notitie ongewijzigd. Notities wijzigen
  geen documenten, passages, waarnemingen of snapshots.
- **Bron:** F2.2 Beschermde invarianten (r177-178).
- **Code:** `use_cases.py:980-1061` (Evidence alleen via `passage` en `documents`).
- **Bescherming:** `test_notes_integration.py:119` (tellingen Evidence voor en na), `:165`, `:346`.
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan.
- **Testcommit:** `f21364f` (integratiesuite, regel 3); in ronde 1 `7e54867`.
- **Herbeoordeling bij wijziging van:** `use_cases.py` (notities).

### K12 — Transactie-eigenaar

- **Zin:** de use-case bepaalt de transacties via de contextfactory; de adapter commit niet.
  Elke use-case schrijft hoogstens één rij in één transactie.
- **Bron:** codestandaard r33-40; ARCHITECTURE r333-335.
- **Code:** `bootstrap.py:135-139`; `adapters/postgres.py` (geen `commit`);
  `use_cases.py:980-1061`.
- **Bescherming:** importcontract "Use-cases importeren geen bootstrap of adapters"; verder review.
- **Waargenomen:** klopt. Fouten worden in `http.py` buiten de transactiecontext vertaald.
- **Geverifieerd:** niet geverifieerd met een gerichte test. Met één schrijfopdracht per
  use-case is een gedeeltelijke write niet mogelijk; geen bevinding.
- **Testcommit:** `4849737` (importcontract in `check.sh`, regel 2); in ronde 1 `7e54867`.
- **Herbeoordeling bij wijziging van:** `use_cases.py` (notities), `bootstrap.py`.

### K13 — Toegang en netwerk

- **Zin:** elke notitieroute vraagt geldige toegang (`401`); schrijvende routes met
  sessiecookie vragen de juiste Origin (`403`); `POST` en `PUT` vragen JSON (`415`); notities
  doen geen request naar een leverancier of het web.
- **Bron:** F2.2 Meetbare acceptatie 4 (r161-163); codestandaard r42-54.
- **Code:** `http.py:1936-1944` (`Depends(access.require)`).
- **Bescherming:** `test_notes_integration.py:346`; `network == []` in `:119` en `:346`.
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan.
- **Testcommit:** `f21364f` (integratiesuite, regel 3); in ronde 1 `7e54867`.
- **Herbeoordeling bij wijziging van:** `http.py` (`_notes_router`, toegang).

### Vergelijking van de schrijfpaden

Aanmaken (`POST`) en wijzigen (`PUT`) gebruiken dezelfde `prepare_note`: dezelfde
titelcontrole, inhoudscontrole en zoektekst. Aanmaken controleert alle verwijzingen, wijzigen
alleen de nieuwe; dat volgt de bron (K6). Er is geen seed, CLI of herbouw die notities schrijft.
De enige unieke sleutel is `id`. Twee consumenten stellen eisen aan de opgeslagen inhoud: het
leespad controleert haar opnieuw tegen de huidige validator (EI-2026-02), en de editor zoekt
het label van een bron hoofdlettergevoelig op (EI-2026-01).

## Bevindingen

| ID | Klasse | Locatie | Bron | Last of risico | Zekerheid |
|---|---|---|---|---|---|
| EI-2026-01 | Gedrag zonder bron | `backend/src/aimm/equity_intelligence/content.py:118-126`; `frontend/src/components/note-editor.tsx:18-20`, `44-49`, `81-87`; `use_cases.py:1011-1013` | F2.2 r63-64: `documentId` "(UUID)"; geen bron over hoofdletters of de vorm van de UUID | De backend accepteert een `documentId` in hoofdletters en slaat die ongewijzigd op; de verwijzing zelf vergelijkt hij genormaliseerd. De API geeft `document_id` in kleine letters terug. De editor zoekt het label op met `documentId#positie`, hoofdlettergevoelig. Zo'n verwijzing toont daardoor "bron passage N" zonder bestandsnaam, ook bij een PDF. Bij een verwijderd document toont ze een link in plaats van "bron niet meer beschikbaar" (MVP r302-303). Alleen bereikbaar via de API; **Bron invoegen** schrijft kleine letters. Laag risico. | [ZEKER] voor de code; [TE VERIFIËREN] voor de weergave (niet in een browser getoond) |
| EI-2026-02 | Gedrag zonder bron | `api.py:33-35`, `101-104`; `content.py:233-235`; `use_cases.py:1006`; `http.py:1986-1991` | Techstack r334-335: "bij wijziging van hun opgeslagen structuur, schemamigraties"; geen bron over opgeslagen notities die de huidige validator niet meer aanvaardt | Lezen en wijzigen controleren de opgeslagen inhoud opnieuw met de volledige validator (`source_references` → `_read`). Voldoet een opgeslagen notitie daar niet meer aan, dan geeft `GET` een `500` (alleen `NoteNotFoundError` wordt vertaald) en `PUT` een `422` over de opgeslagen inhoud. De notitie is dan via het dossier niet meer te openen of op te slaan. Nu onbereikbaar: alle opgeslagen inhoud kwam door dezelfde validator. Het risico ontstaat bij een validator die iets weigert wat eerder mocht, zonder migratie van bestaande notities. De herbouw uit de F2.3-spec (r53-56) loopt dan ook vast. | [ZEKER] voor de code; het risico is voorwaardelijk |

Geen functionele fout, structurele afwijking, verouderde documentatie of tegenstrijdige
betekenis gevonden binnen de bronnen. De zoekvector, zoekroute en herbouw uit de techstack
(r393, r412-416) ontbreken nog; die staan als F2.3 in plan en todo (opdracht 2) en zijn hier
geen bevinding.

**Scan 1:** geen nieuwe bevindingen, in geen enkele klasse. De gewijzigde code binnen de scope
(docstring `ChoiceResponse`, `Evidence._inputs`) is Evidence-gedrag met een eigen bron, de
[spec evi-keuze-vervalt](../../.ai/features/.archive/evi-keuze-vervalt/spec.md); notities
gebruiken geen keuzes of kalender. Er is geen nieuw gedrag zonder bron binnen de scope.

### Beoordeling

| ID | Oordeel | Reden |
|---|---|---|
| EI-2026-01 | Gedeeltelijk geldig; neigt naar Functionele fout | Het gedrag klopt: `content.py:122` vergelijkt met `.lower()` en slaat de invoer ongewijzigd op; `http.py:767` geeft kleine letters terug; de editor (`note-editor.tsx:46-48`) vindt dan geen label. Gemist gevolg: de link opent de lezer niet (`security-documents.tsx:255`, `421`). Gemiste bronnen: [F2.2](../../.ai/features/.archive/f2-2-notities/spec.md) r27 en r108-110, README r970-973 en r991-993 en MVP r157-159 schrijven label, openen van de lezer en "bron niet meer beschikbaar" voor. Alleen de vorm van de UUID is ongeregeld; het gevolg in beeld wijkt af van de spec. Hoofdletters komen alleen via de API of geplakte HTML binnen, niet via **Bron invoegen**. Laag risico. |
| EI-2026-02 | Geldig; nu onbereikbaar | Het gedrag klopt (`api.py:33-35` → `content.py:233-235`; `http.py:1986-1991` vertaalt alleen `NoteNotFoundError`, dus `500`). Nu onbereikbaar: er is alleen migratie `0017_notes.py`, een verwijderd document maakt een notitie niet ongeldig (`use_cases.py:1013-1019`), en de enige validatorwijziging verruimde. Gemist gevolg: zo'n notitie is via de UI ook niet te verwijderen, want **Verwijderen** staat alleen bij een geopende notitie (`security-notes.tsx:357`). |

## Herstelpakket

Voorstel, nog niet beoordeeld; er is niets uitgevoerd. Scan 1 voegt niets toe: geen nieuwe
bevinding, geen afgegane trigger.

### EI-2026-01 — vorm van `documentId`

Keuze voor Erwin, met aanbeveling A.

- **A (aanbevolen), bugfix:** `content.py` weigert een `documentId` die niet de canonieke vorm in
  kleine letters heeft (`str(UUID(x)) != x`), met de bestaande reden "geen UUID". De inhoud
  blijft dan ongewijzigd opgeslagen, zoals F2.2 Meetbare acceptatie 3 eist ("dezelfde
  JSON-waarde"). Wat anders wordt: de API weigert hoofdletters met `422`. Geraakte consumenten:
  geen; **Bron invoegen** schrijft al kleine letters, dus het UI-pad verandert niet.
  Acceptatie: een geval in `test_note_content.py` met een `documentId` in hoofdletters geeft
  `InvalidNoteError` met "UUID"; de editorfixture blijft geldig.
- **B:** geen wijziging; leg vast dat alleen de editor notities schrijft.
- **C:** de backend zet `documentId` om naar kleine letters. Dat wijzigt de opgeslagen JSON en
  botst met "dezelfde JSON-waarde"; niet aanbevolen.

Bij A hoort een controle op echte gegevens, buiten de spec en na de release: tel op `aimm-dev`
de notities met een `documentId` met hoofdletters
(`content::text ~ '"documentId": ?"[^"]*[A-F]'`). Beslisregel: 0 is voldaan; meer dan 0 vraagt
een eenmalige omzetting naar kleine letters, met een besluit van Erwin.

### EI-2026-02 — oude inhoud na een strengere validator

Aanbeveling: nu geen wijziging. Uitstellen met de trigger hieronder. Bij die trigger hoort in
dezelfde spec: een migratie van bestaande notities naar het nieuwe schema (techstack r334-335),
en een leespad dat een ongeldige opgeslagen notitie niet als `500` laat eindigen. Ook de
herbouw van F2.3 moet dan weten wat er met zo'n notitie gebeurt.

## Open punten

Op 12 november 2026 opgenomen in de [todo](../aimm_todo.md), beide onder Nice-to-have
(r175-176).

| ID | Trigger voor heroverweging | Voorgestelde todo-regel |
|---|---|---|
| EI-2026-01 | Bij de volgende wijziging aan `equity_intelligence/content.py` of `note-editor.tsx` | `- [ ] Laat een documentId in hoofdletters de verwijzing niet breken (weigeren of normaliseren), zodat label en lezer werken zoals de F2.2-spec vraagt (EI-2026-01).` |
| EI-2026-02 | Een wijziging van `content.py` die iets weigert wat eerder geldig was, een verhoging van `NOTE_SCHEMA_VERSION`, of de bouw van de herbouw in F2.3 | `- [ ] Neem bij een strengere notitievalidator of nieuw notitieschema een migratie van bestaande notities op, en laat lezen van een ongeldige notitie niet met 500 eindigen (EI-2026-02).` |

**Triggers bij scan 1** (`d90df5f..c5d8610`, alleen `main`):

- EI-2026-01: niet afgegaan. `git diff --name-only d90df5f..c5d8610` bevat geen
  `equity_intelligence/content.py` en geen `note-editor.tsx`.
- EI-2026-02: niet afgegaan. `content.py` is ongewijzigd; `NOTE_SCHEMA_VERSION` is nog 1
  (`backend/src/aimm/equity_intelligence/contracts.py:14`); er is geen notitiemigratie na
  `0017_notes.py`. Van de F2.3-herbouw staat niets op `main`: `search_vector` komt in
  `backend/src/` alleen bij Evidence voor (`evidence/adapters/postgres.py:199`), en de
  [F2.3-spec](../../.ai/features/.archive/f2-3-zoeken-notities/spec.md) is ongewijzigd en niet
  gearchiveerd.

## Niet onderzocht

- Geen test, build of container gedraaid; `aimm-dev` niet bekeken. Of daar notities met een
  `documentId` in hoofdletters bestaan, is onbekend.
- De oorspronkelijke logs van het hergebruikte bewijs; alleen de runsporen zijn gelezen. Een
  runspoor van looprun 123 staat niet in het verslag; het bewijs van run 124 en 126 dekt die
  code wel.
- De frontend buiten het editorschema en de labelopzoeking: `security-notes.tsx`, de
  waarschuwing bij verlaten, het 401-pad (`notes-lock.ts`) en de weergave uit run 125.
- `Evidence.passage` en `Evidence.documents` zelf, buiten hun gebruik door de notitie-use-cases.
- Herstel van een back-up met schema `equity_intelligence` (rechten van `aimm_app` na herstel).
- Buiten de bronnenlijst, wel opgemerkt: [project/aimm_todo.md](../aimm_todo.md) r22-27, r39,
  r79 en r167 melden F2.2 en het notitieontwerp nog als niet gestart of ter beoordeling, en
  "laatste migratie is 0016", terwijl looprun 123–125 op `main` staan. De spec
  [f2-2-notities-ontwerp](../../.ai/features/.archive/f2-2-notities-ontwerp/spec.md) stond toen
  nog niet in het archief; dat is op 12 november met de hand hersteld. Niet beoordeeld als bevinding; de todo valt
  buiten deze ronde.
- Scan 1: branches buiten `main`. Werk aan notities (F2.2-vervolg) of zoeken in notities (F2.3)
  op een eigen branch is niet beoordeeld; de lokale branchlijst toont geen F2.3-branch.
- Scan 1: welke opdrachten "Controles op het samengevoegde resultaat (item #1325)" in het
  runspoor van looprun 127 omvatten; het runspoor noemt ze niet. Het bewijs voor `check.sh`
  komt daarom uit het releaselog, dat voor de integratiesuite uit regel 3.
- Scan 1: de Evidence-wijziging zelf (`completeness.py`, `current_choices`) en de gewijzigde
  Evidence-tests; die horen bij het [moduleverslag Evidence](evidence.md).

## Meting

- **Start:** 12 november 2026, 18:03 (CET), volgens `date` bij de startcontrole.
- **Einde:** 12 november 2026, 18:11 (CET), volgens `date` bij de slotcontrole.
- **Omvang van dit bestand:** 342 regels, ongeveer 22,7 kB, gemeten vóór het invullen van deze
  meting.
- **Scan 1:** start 19:32, einde 19:37 (CET), volgens `date`; daarna 432 regels, ongeveer
  31,6 kB, gemeten vóór het invullen van deze regel.
