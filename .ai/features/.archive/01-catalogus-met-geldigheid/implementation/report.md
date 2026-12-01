# Implementatie — Catalogus met geldigheid

## Herstel R3-F1 — oorspronkelijke scan vanuit snapshot

Alleen `frontend/src/components/security-documents.tsx` en de administratie in dit
verslag en `project/aimm_todo.md` zijn in deze ronde gewijzigd.

| Eis / bevinding | Waarom de eis nu houdt en bewijs |
|---|---|
| **R3-F1, resultaat 3–4 en beoordeelbare acceptatie** | De historische bron wordt uit de snapshotlijst geselecteerd onafhankelijk van de extractiestatus. Alleen de tekstlezer vereist nog `gereed`. Zonder tekst toont de bronweergave de oorspronkelijke bestandsnaam en vastgelegde positie met het getelde paginatotaal. Chromium volgt de snapshotlink van een opgeslagen EUR-rente bij actuele USD-valuta naar `oorspronkelijke-rentescan.pdf`, met status `geen_tekst` en **Pagina 2 van 2**. |
| **Oorspronkelijk bestand bereikbaar onafhankelijk van dossierlijst en tekstlezer** | De download staat bij de snapshotbron, zonder voorwaarde op de actuele lijst of extractie; de bestaande downloadfunctie draagt het snapshot-ID over. De proef downloadt de oorspronkelijke tweepagina-PDF en vergelijkt alle 861 bytes, ook na herladen met HTTP 503 op de actuele documentenlijst. Voor de scan wordt geen tekstpassage opgevraagd. |
| **Bestaande tekst- en dossierpaden behouden** | Dezelfde browserproef opent en downloadt de historische tekstbron op passage 2, sluit haar en opent en downloadt de later gedeelde ERP-bron in Alle documenten, ook na een tabwissel. ERP-verzoeken hebben geen snapshot-ID. Daarna slaagt ook het historische tekstpad bij USD-valuta. De eerdere proef voor Bevestiging zonder boekjaren slaagt binnen dezelfde run. |
| **Snapshottoegang behouden** | Geen backendroute, toegangstoets of API-client gewijzigd. De browser controleert dat de historische lijst en download het snapshot-ID blijven gebruiken. De proef bootst API-antwoorden na en bewijst dus geen nieuwe backendautorisatie; het eerdere gerichte API-bewijs blijft beschreven onder R2. |

Uitgevoerde controles (uiteindelijke runs alle exit 0):

- `cd frontend && pnpm exec tsc --noEmit`: geslaagd; `artifacts/r3-typescript.log`.
- `cd frontend && pnpm exec eslint src/components/security-documents.tsx`:
  geslaagd; `artifacts/r3-eslint.log`.
- `docker compose run --build --no-deps -d --name aimm-run268-r3-web web`:
  gewijzigde frontend gebouwd; `artifacts/r3-web-build.log`.
- **Eén gerichte Chromium-proef**:
  `docker compose run --rm -T --no-deps -e E2E_BASE_URL=http://aimm-r3.localhost:3000 -e E2E_WEB_TARGET=aimm-run268-r3-web:3000 e2e node --input-type=module - < artifacts/r3-browser.mjs`:
  geslaagd; proefcode `artifacts/r3-browser.mjs`, paginatekst en verzoeklog
  `artifacts/r3-browser.log`. Geen screenshots gebruikt. De proef gebruikt nagebootste
  API-antwoorden, een opgeslagen snapshotfixture en een PDF met twee fysieke pagina's
  met alleen een rasterafbeelding. De tijdelijke webcontainer is daarna verwijderd
  (`artifacts/r3-cleanup.log`).
- `git diff --check`: geslaagd voor de codewijziging.
- `sha256sum .ai/features/.archive/01-catalogus-met-geldigheid/spec.md`: ongewijzigd,
  `129bb95b690af1ec6e6c06b2e11cc9383ae47e5726bdee3c1af2b8ad10ce9c2c`.

De eerste browserrun vond een onjuiste verwachting in de proef: HTTP 503 wordt door
de bestaande API-client vertaald naar “De API is niet bereikbaar.” Na correctie van
uitsluitend die proefverwachting slaagt de hele run. De productcode is daarbij niet
gewijzigd. De brede controles blijven aan de server; live-Ahold en eigenaaracceptatie
zijn in deze ronde niet uitgevoerd.

## Herstel Review #4486 en servercontrole #4484

Deze ronde wijzigt uitsluitend `frontend/src/components/security-documents.tsx`,
`backend/tests/test_market_integration.py` en de administratie in dit verslag en
`project/aimm_todo.md`. De overige wijzigingen waren bij aanvang aanwezig.

| Eis / bevinding | Herstel en bewijs |
|---|---|
| **R2-F1 — Alle documenten blijft de dossierlijst (resultaat 3)** | De lijst leest zonder `snapshot_id`. Een afzonderlijke snapshotlijst levert alleen de metadata voor de aangeklikte historische bron. De passagelezer en download gebruiken uitsluitend de snapshotcontext van die actieve bron; sluiten of een gewone bron openen laat die context los. Chromium opent de oude EUR-rentebron op passage 2, downloadt en sluit haar, opent en downloadt daarna de later gedeelde EUR-ERP-bron, wisselt naar Bevestiging en terug en herhaalt het openen en downloaden. De proef controleert dat ERP-verzoeken geen snapshot-ID dragen. |
| **Historische toegang na valutawissel behouden (resultaat 3–4)** | Een historische bron hoeft niet in de actuele dossierlijst te staan om via haar snapshot te openen en te downloaden. Dezelfde bestaande routes controleren de toegang. Chromium herhaalt openen, downloaden en sluiten bij actuele USD-valuta: de gewone lijst bevat geen EUR-bronnen. De gerichte PostgreSQL-test bevestigt historisch openen met sleutel en sessie, weigeringen zonder toegang, met een verkeerd snapshot of voor een andere bron, en onveranderde snapshotinhoud. |
| **mypy #4484** | De lambda met standaardargument is vervangen door een transportfunctie met getypeerde URL, bytes en retourtuple. De gerichte mypy-controle slaagt; de historische integratieketen doorloopt beide transportaanroepen. |

Uitgevoerde controles op deze herstelronde (uiteindelijke runs alle exit 0):

- `cd backend && MYPYPATH=src uv run --locked mypy tests/test_market_integration.py`:
  geen fouten in het geselecteerde bestand. Log: `artifacts/r2-mypy.log`.
  De eerste aanroep zonder `MYPYPATH=src` kon lokale bronmodules bij deze losse
  bestandsselectie niet als getypeerde modules vinden; de expliciete bronzoekroute
  herstelt die controleomgeving, zonder mypy-instellingen te wijzigen.
- `cd backend && uv run --locked ruff check tests/test_market_integration.py`
  en `uv run --locked ruff format --check tests/test_market_integration.py`:
  geslaagd. Logs: `artifacts/r2-ruff.log`, `artifacts/r2-format.log`.
- `cd frontend && pnpm exec tsc --noEmit` en
  `pnpm exec eslint src/components/security-documents.tsx`: geslaagd.
  Logs: `artifacts/r2-typescript.log`, `artifacts/r2-eslint.log`.
- `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_market_integration.py::test_historische_slotkoersvaluta_en_snapshotbron_na_valutawissel`:
  **1 geslaagd**. Log: `artifacts/r2-integration.log`.
- `docker compose run --build --no-deps -d --name aimm-run268-r2-web web`:
  tijdelijke webcontainer met de gewijzigde frontend gebouwd; log:
  `artifacts/r2-web-build.log`. Na de proef verwijderd.
- `docker compose run --rm -T --no-deps -e E2E_BASE_URL=http://aimm-r2.localhost:3000 -e E2E_WEB_TARGET=aimm-run268-r2-web:3000 e2e node --input-type=module - < artifacts/r2-browser.mjs`:
  **geslaagd**. Proefcode: `artifacts/r2-browser.mjs`; tekst- en verzoeklog:
  `artifacts/r2-browser.log`. De browser gebruikt nagebootste API-antwoorden;
  de genoemde integratietest toetst de echte backendtoegang. Ook de bestaande
  proef voor Bevestiging zonder boekjaren in deze browsercode slaagt.
- `git diff --check`: geslaagd. De spec-SHA blijft
  `129bb95b690af1ec6e6c06b2e11cc9383ae47e5726bdee3c1af2b8ad10ce9c2c`.

Een vergelijkingspoging tegen de al aanwezige webcontainer was geen bruikbare
R2-regressiemeting: die frontend miste al de eerdere R1-correctie voor Bevestiging
zonder boekjaren. Dit is geen bewijs voor R2-F1; alleen de hierboven beschreven
gerichte proef tegen de nieuw gebouwde frontend geldt als uitgevoerd browserbewijs.

De server herhaalt de brede controles. De live-Ahold-proef en eigenaaracceptatie
blijven open; die zijn in deze herstelronde niet uitgevoerd.

## Herstel Review #4477

R1-F1 t/m R1-F6 zijn hersteld op basis van de geaccepteerde specificatie na
correctie #16. `spec.md` is niet gewijzigd; gecontroleerde SHA-256:
`129bb95b690af1ec6e6c06b2e11cc9383ae47e5726bdee3c1af2b8ad10ce9c2c`.
Er zijn geen migraties, nieuwe opslagpaden, routes of externe bronaanvragen toegevoegd.

## Eisen en onderscheidend bewijs

| Bevinding | Waarom de eis nu houdt | Uitgevoerd bewijs |
|---|---|---|
| **R1-F1 — marktvaluta op P** | Application kiest voor de vijf marktbegrippen de bestaande EODHD-slotkoersnotering waarvan de identifier op P geldig is. De overige bedrijfsdata houden hun bestaande bronselectie. Zonder geldige notering op P wordt geen actuele valuta als vervanging gebruikt. | `test_snapshot_gebruikt_slotkoersnotering_op_peildatum`: EUR op 30 juni, USD op 28 november en vandaag, geen valuta vóór de identifiergeldigheid; actuele ESEF- en bedrijfsdataselectie blijven gelijk. `test_historische_slotkoersvaluta_en_snapshotbron_na_valutawissel`: een vandaag gemaakt junisnapshot neemt de EUR-rente op; het novembersnapshot neemt de USD-rente op. De bestaande tests voor historische aandelenstanden en slotkoersen slagen. |
| **R1-F2 — bronlink uit bewaard snapshot** | De bestaande lijst-, download- en passageroute accepteren `snapshot_id`. Evidence controleert eerst dat het snapshot bij de onderneming hoort en leest uitsluitend de documenten die zijn opgeslagen bronnen gebruiken. De bewaarde bron bepaalt het document, onafhankelijk van de huidige valuta. De frontend draagt deze context vanaf de snapshotlink via de lijst en download tot de passagelezer. De bestaande sessie-/sleutelcontrole blijft op dezelfde routers staan. | De historische API-keten bewaart een EUR-snapshot vóór de USD-periode en opent nadien zijn EUR-document en passage 2 met URL. Een ongebruikte bron, een gewoon document van een ander dossier, een vreemd/ontbrekend snapshot en een aanvraag zonder toegang worden geweigerd. Zonder snapshotcontext blijft de EUR-bron bij de huidige USD-notering afgeschermd. De bewaarde snapshotinhoud blijft gelijk. Chromium volgt de echte frontendlink tot passage 2 met nagebootste API-antwoorden. |
| **R1-F3 — één bron, twee geldigheden** | De documentvaluta wordt bij marktinvoer alleen vergeleken als het begrip per valuta geldt. Een ondernemingsbegrip kan daardoor dezelfde toegankelijke marktbron gebruiken. De waarneming houdt de geldigheid van haar begrip: rente wordt gedeeld, bèta blijft bij de onderneming. Het gewone waarnemingspad en de toegang tot gewone dossierdocumenten blijven behouden. | `test_een_marktbron_voor_valuta_en_onderneming_in_beide_volgordes`, voor zowel rente-eerst als bèta-eerst: beide opgeslagen, dezelfde rente met document in het tweede dossier, geen gedeelde bèta. Een gewoon document uit het eerste dossier blijft ontoegankelijk en kan in het tweede dossier geen bèta onderbouwen. |
| **R1-F4 — Bevestiging vóór boekjaar** | De tabel is beschikbaar zonder kalender. Zonder boekjaren kiest Toon standaard Alles, zodat ook een reeds gedeelde waarde zonder aandachtspunt zichtbaar blijft. De bestaande invoeractie blijft bereikbaar. | De API-test bevestigt een lege kalender met gedeelde rente en publicatiedag. Chromium toont alle vijf marktregels en hun invoeractie, toont de gedeelde rente met datum en opent de publicatiedaginvoer voor bèta. De bestaande browserproef voor invoerbehoud slaagt eveneens. |
| **R1-F5 — publicatiedagen volgens #16** | De fixture gebruikt 9 januari 2026 voor de Europese sectorbèta en 17 december 2025 voor het Vpb-tarief. De bronnotities en redenen noemen respectievelijk de volledige gegevensupdate, sectorrij en kolom, en PDF-pagina 22/tabel 26/tweede schijf. De URL's wijzen naar de aangeleverde bronnen; de notities bevatten ook de publicatieverwijzingen. Zowel de Ahold-proefhelper als de API-test vergelijken snapshotdatums met vaste verwachtingen buiten de fixture. | `test_valutabron_gedeeld_beschermd_en_behouden_na_dossierverwijdering` toetst op 28 november 2026 alle vijf waarden met ±0,5% en de vijf onafhankelijk vastgelegde publicatiedatums. De helper is met Ruff gecontroleerd; de volledige live-Ahold-proef is aan de eigenaar/server. |
| **R1-F6 — bescherming door tweede dossier** | De integratietest verwijdert eerst het snapshot van het brondossier. Hij toont daarna expliciet dat uitsluitend het tweede snapshot het rentedocument tegenhoudt. Pas dan probeert hij verwijderen en intrekken via API en rechtstreeks als `aimm_app`. | Dezelfde API-keten toetst alle weigeringen, onveranderde waarnemingen/keuzes/intrekkingen, de volledige documentenlijst en het tweede snapshot. Na verwijderen van het brondossier blijven ook ongebruikte valutabronnen bestaan; het tweede dossier neemt de rente opnieuw op en opent het document. Het gewone verwijderpad voor de ongebruikte bron slaagt. |

## Gewijzigde bestanden in deze herstelronde

- `backend/src/aimm/application/use_cases.py`: marktselectie op P en snapshotgebonden documenttoegang.
- `backend/src/aimm/application/{http,verwijderen}.py`: snapshotcontext op de bestaande leesroutes en documentenlijst.
- `backend/src/aimm/evidence/api.py`: snapshotbroncontrole, gemengde marktbron en marktselectie naast de bestaande bedrijfsdataselectie.
- `backend/tests/test_market.py` en `test_market_integration.py`: regressies voor de zes bevindingen.
- `backend/tests/fixtures/market-observations.json` en `scripts/marktbegrippen-proef.py`: brondata volgens #16 en onafhankelijke datumverwachtingen.
- `frontend/src/app/aandelen/[id]/page.tsx`, `frontend/src/components/{security-dossier,security-snapshots,security-documents,document-reader}.tsx` en `frontend/src/lib/api-client.ts`: snapshotcontext vanaf de bronlink tot het lezen en downloaden.
- `frontend/src/components/security-confirmation.tsx`: marktinvoer zonder bevestigd boekjaar.
- `frontend/src/generated/{api.ts,openapi.json}`: gegenereerd met `sh scripts/api-types.sh`.
- Dit verslag en de eigen voortgangsregel in `project/aimm_todo.md`.

## Uitvoering en logs

Alle onderstaande controles zijn in deze herstelronde uitgevoerd en eindigden met exit 0.

- **34 eenheidstests geslaagd** — vanuit `backend`:
  `uv run --locked pytest -q -m 'not integration' tests/test_market.py tests/test_snapshot.py tests/test_document_rules.py`.
  Log: `artifacts/r1-unit.log`.
- **50 PostgreSQL-integratietests geslaagd**:
  `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_market_integration.py tests/test_snapshot_http_integration.py tests/test_keuze_snapshot_integration.py tests/test_waarneming_integration.py tests/test_document_volledig_verwijderen_integration.py`.
  Log: `artifacts/r1-integration-final.log`. Dit omvat de volledige lokale marktketen met
  geblokkeerd uitgaand verkeer en de bestaande snapshot-, keuze-, waarnemings- en verwijdergevallen.
- **Gerichte Chromium-proef geslaagd**:
  `docker compose run --rm -T --no-deps e2e node --input-type=module - < artifacts/r1-browser.mjs`.
  Log: `artifacts/r1-browser.log`; proefcode: `artifacts/r1-browser.mjs`.
  De proef leest paginatekst en onderschept de API-verzoeken; er zijn geen screenshots gebruikt.
- **Bestaande browserproef invoerbehoud geslaagd**:
  `docker compose run --rm -T --no-deps -e E2E_BASE_URL=http://aimm-r1.localhost:3000 -e E2E_WEB_TARGET=aimm-run268-r1-web:3000 e2e node --input-type=module - < scripts/invoerbehoud.mjs`.
  Log: `artifacts/r1-invoerbehoud.log`.
- Beide browserproeven gebruikten een afzonderlijke tijdelijke webcontainer met de gewijzigde
  frontend, gebouwd met `docker compose run --build --no-deps -d --name aimm-run268-r1-web web`.
  Buildlog: `artifacts/r1-web-build.log`. Deze testcontainer is na de proeven verwijderd.
- **Ruff check en format --check** op de vier gewijzigde Pythonbronbestanden, de twee
  markt-testbestanden en `scripts/marktbegrippen-proef.py`:
  `artifacts/r1-ruff.log`, `artifacts/r1-format.log`.
- **mypy**, vier gewijzigde Pythonbronbestanden zonder fouten: `artifacts/r1-mypy.log`.
  **Import-linter**, 15 contracten behouden: `artifacts/r1-imports.log`.
- **TypeScript** (`cd frontend && pnpm exec tsc --noEmit`) en **ESLint** op de zeven
  gewijzigde frontendbronbestanden: `artifacts/r1-frontend-types.log`, `artifacts/r1-eslint.log`.
- **API-driftcontrole** (`sh scripts/api-types.sh --check`): `artifacts/r1-api-types-check.log`.
- `git diff --check` en `sha256sum .ai/features/.archive/01-catalogus-met-geldigheid/spec.md` geslaagd.

De eerste gerichte runs vonden twee onjuiste testaannames over het responseveld `validity`
en twee regressies doordat de eerste implementatie ook de bestaande bedrijfsdataselectie
op P zette. Die zijn hersteld; bovenstaande resultaten zijn van de uiteindelijke paden.

## Nog uit te voeren

- De server draait `sh scripts/check.sh`, de brede integratiesuite en de verdere luscontroles.
  Deze brede runs zijn hier niet herhaald.
- De eigenaaracceptatie met `sh scripts/verify-ahold-keten-live.sh --acceptatie` en het
  handmatig volgen van een marktwaarde blijven open. De live-Ahold-keten is hier niet gedraaid.
- `project/aimm_development_standards.md` ontbreekt in deze worktree. De aanwezige regels
  onder `.claude/rules/`, `ARCHITECTURE.md` en het Securities-referentiepatroon zijn gevolgd.

<!-- promptmanager-loop-run-trace run=268 -->
## Runspoor looprun #268

Dit runspoor vat het opgeslagen bewijs van looprun #268 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 268
- Keten: `Implementation loop`
- Branch: `delivery/run-268-01-catalogus-met-geldigheid` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `459ae6cd1854`, spec `129bb95b690a`

### Release

- Releasecommit: `37d470f99cc7`
- Mergecommit: `52a7ba9e4c8e`
- Gedeployde commit: `52a7ba9e4c8e`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `459ae6cd1854`, spec `129bb95b690a`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `459ae6cd1854`, spec `129bb95b690a`
- Eerdere controlerondes: 4

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `6f419f519008`, spec `55cc62232596`, bevindingen: 6
  - hoog: Resultaat 4 vereist de slotkoersvaluta op peildatum P, maar bij een dossier met EUR tot 30 juni en USD vanaf 1 juli geeft een snapshot dat op 1 december voor 30 juni wordt gemaakt USD door aan Evidence en zoekt het dus de verkeerde marktwaarnemingen.
  - hoog: De beoordeelbare acceptatie vereist dat elke marktwaarde naar haar document en positie leidt, maar zodra een effect met een bestaand EUR-snapshot naar een USD-slotkoersnotering overgaat, verdwijnt het EUR-document uit zijn lijst en geeft de bronlink HTTP 404 doordat de documentroute de valuta van v…
  - hoog: Resultaten 1–3 kennen geldigheid toe aan begrippen, maar bij één aangeleverde tekst met de risicovrije rente en sectorbèta uit de Ahold-kapitaalkostenbeoordeling wordt een geldige sectorbèta geweigerd zodra de rente eerst is opgeslagen, terwijl de omgekeerde volgorde beide waarden accepteert en het…
  - hoog: Resultaat 3 vereist dat een dossier gedeelde marktwaarnemingen toont, maar bij een tweede EUR-dossier zonder bevestigde boekjaren verbergt Bevestiging alle marktregels en hun invoeractie, ook wanneer de API de gedeelde rente al met waarde en publicatiedag levert.
  - hoog: De Ahold-acceptatie vereist vijf waarden met hun publicatiedag op 28 november 2026, maar de proef slaat voor sectorbèta en belastingtarief conventioneel 1 januari op en vergelijkt de snapshotdatums met diezelfde aannames, waardoor beide publicatiedagen onbewezen blijven terwijl de proef slaagt.
  - middel: De integratietest moet bescherming door het snapshot van het tweede dossier aantonen, maar alle verwijder- en intrekweigeringen worden gecontroleerd terwijl ook het snapshot van het brondossier de rente gebruikt, waardoor de test eveneens slaagt als alleen dat eerste snapshot de bron beschermt.
  - Tegelijk met de controles (item #4475): controles green in 204 s, review in 296 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `5e477d9622f7`, spec `129bb95b690a`, bevindingen: 1
  - hoog: Resultaat 3 vereist dat een EUR-dossier gedeelde documenten toont en opent, maar na het openen en sluiten van een rentebron uit een ouder snapshot blijft ‘Alle documenten’ beperkt tot de bronnen van dat snapshot, waardoor een inmiddels gedeelde EUR-ERP-bron ook na wisselen van tabblad uit de lijst …
  - Tegelijk met de controles (item #4484): controles red in 137 s, review in 187 s
- Reviewronde 3: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `7e8ef1772507`, spec `129bb95b690a`, bevindingen: 1
  - hoog: Na een wissel van EUR naar USD opent de bronlink voor een opgeslagen EUR-rente op pagina 2 van een gescande PDF geen lezer of download, omdat de historische download alleen bij extractiestatus ‘gereed’ verschijnt terwijl AIMM een scan met status ‘geen\_tekst’ en twee getelde pagina’s wel accepteert,…
  - Tegelijk met de controles (item #4491): controles green in 217 s, review in 107 s
- Reviewronde 4: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `459ae6cd1854`, spec `129bb95b690a`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #4498): controles green in 201 s, review in 50 s

### Acceptatieproeven

- Versie `37d470f99cc7`: AFKEUREN
  - P1-F1: Expected: Het verify-script slaagt. Observed: Container pm36-wt289-285e0e-web-1 Creating Container pm36-wt289-285e0e-web-1 Created Container pm36-wt289-285e0e-db-1 Waiting Container pm36-wt289-285e0e-db-1 Healthy Container pm36-wt289-285e0e-web-1 Starting Container pm36-wt289-285e0e-web-1 Started C…

### Eigenaarsbesluiten

- 2026-12-01 15:54:57: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
