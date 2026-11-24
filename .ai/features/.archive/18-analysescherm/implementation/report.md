# Implementatieverslag — Analysescherm

De SHA-256 van de bevroren [spec.md](../spec.md) is
`92c02f35c909516c6e032dfce9c51cf8d7e4dc8122d0f27bc8edb9186e522301`.
De SHA-256 van het [ontwerp](../design.md) is
`0d1d2f94ce125d48ffd6534b8fb1a49aa81551fcc19225ca4fb5d06e66dc1f61`.

## Herstel na review R3

R3-F1 is hersteld vanaf `9a13918` in `backend/tests/test_runopslag_integration.py` en dit
verslag. De productcode is niet gewijzigd.

| Eis | Waarom de toets de eis nu dekt | Test |
|---|---|---|
| Meetbare acceptatie 1, multiples | De test vergelijkt de API niet meer met `toon`, dat dezelfde projectie gebruikt. Bandbreedten, multiples bij P0 en multiples van P[H] staan als vaste JSON in de test, per run: K/W op H `10` voor de ouder en `10.33333333333333333333333333333333` voor de variant. | `test_analyses_per_effect`, voor ouder en variant |
| Meetbare acceptatie 1, variantvergelijking | Voor elke gewogen en scenariomaat staan oud, nieuw en het exacte verschil als vaste referentie in de test, waaronder Basis V0 met verschil `41.32231404958677685950413223`. De volgorde, rollen en aanduiding voor ongewijzigde maten blijven getoetst. | `test_analyses_per_effect`, voor de variant |
| Vergelijkingen met de opgeslagen run | Onveranderd: kop, gewogen uitkomsten, stress, scenario's, omgekeerde toets, opening en herkomst komen uit `dossier.analytics.toon` van de opgeslagen rij. | `test_analyses_per_effect` |

### Herkomst van de referentiewaarden

- Bron: `toon` in [het R1-integratielog](../../../../../artifacts/analyse-r1-integration.log),
  geprint door `test_varianten_en_identiteit`. Die test maakt dezelfde synthetische ouder en
  EBIT-margevariant als `test_analyses_per_effect`: `_aannames()`, `_marge()` en snapshot
  3 november 2026.
- Regels 206–209 leveren bandbreedten en multiples van de ouder, met K/W op H `10` op regel
  209. Regels 263–266 leveren die van de variant, met `10.33333333333333333333333333333333` op
  regel 266. Regels 271 en 273–280 leveren het variant-effect, met Basis V0 op regel 277.
- Volgens [de CLI-diff](../../../../../artifacts/analyse-r1-toon-diff.log) gaf `toon` uit `main`
  (`937e430`) en uit de branch voor dezelfde synthetische ouder en variant elk een lege diff:
  7.570 en 9.723 bytes. De referentie hangt dus niet af van de projectie op deze branch.
- K(q) is een uitzondering. `test_analyses_per_effect` schrijft zelf koopgrens `50` in de ouder
  en `49.99999999999999999999999999999` in de variant. De K(q)-referentie gebruikt die twee
  waarden, met verschil `-1E-29`. Regel 272 van het log geldt voor de niet-overschreven runs en
  is daarom niet gebruikt.

### Uitgevoerde controles

| Commando | Uitkomst | Log |
|---|---|---|
| `AIMM_DB_PORT=28603 docker compose -p aimm-analyse-192-test run --build --rm -T test pytest -q tests/test_runopslag_integration.py -k "test_analyses_per_effect or test_varianten_en_identiteit"` | Exit 0, twee geslaagd. | [PostgreSQL](../../../../../artifacts/analyse-r3-integration.log) |
| Dezelfde test met tijdelijk `op_h={}` in `analysis_read.py` voor beide runs | Exit 1, `{'op_h': {}}` wijkt af. De wijziging is teruggedraaid. | [Beide leeg](../../../../../artifacts/analyse-r3-mutatie-ph-leeg.log) |
| Idem, alleen voor de ouder en daarna alleen voor de variant | Elk exit 1 op `op_h`. Teruggedraaid. | [Ouder](../../../../../artifacts/analyse-r3-mutatie-ph-leeg-ouder.log), [variant](../../../../../artifacts/analyse-r3-mutatie-ph-leeg-variant.log) |
| Dezelfde test met tijdelijk V0-verschil `999` bij Basis in `_effect` | Exit 1: `Decimal('999') == Decimal('41.32231404958677685950413223')` faalt. Teruggedraaid. | [V0 999](../../../../../artifacts/analyse-r3-mutatie-v0-999.log) |
| Vanaf `backend`: `ruff format --check`, `ruff check` en `MYPYPATH=src mypy` op de testmodule | Exit 0. | [Statisch](../../../../../artifacts/analyse-r3-statisch.log) |
| `sh scripts/verify-select.sh 9a13918` | Exit 0. Selecteert `sh scripts/check.sh` en de integratiesuite, zonder verify-scripts. | [Selectie](../../../../../artifacts/analyse-r3-selectie.log) |
| `git diff --check` en SHA-256 van spec en ontwerp | Exit 0. Beide komen overeen met het manifest. | Terminaluitvoer |

Na de mutaties toont `git status` alleen de testmodule als gewijzigd.

### Ontbrekend bewijs

- `sh scripts/check.sh` en de volledige integratiesuite zijn niet lokaal gedraaid. Die horen
  bij de servercontroles.
- `toon` is in deze ronde niet opnieuw tegen `937e430` gediffd. Het bewijs van de lege diff is
  dat uit R1.

## Herstel na review R2

R2-F1 is hersteld vanaf `99b4788e79059c63cf2a7a8918b064c65d7d4120` in
`backend/tests/test_runopslag_integration.py` en dit verslag.

| Eis | Waarom de toets de eis dekt | Test |
|---|---|---|
| Resultaat 1, openingswaarden met herkomst | Beide responsen moeten exact de vijf posten uit `analytics-aannamebestand.json` bevatten, met omzet `"100"`, aandelen `"1"` en cash, bruto schuld en werkkapitaal elk `"0"`. De volledige mapvergelijking faalt bij een lege map, een ontbrekende post of een verkeerde waarde. De vergelijkingen van P0-bron en openingsherkomst blijven staan. | `test_analyses_per_effect`, voor ouder en variant |
| Resultaat 1, kop en uitkomsten | De test vergelijkt de runidentiteit, versies, methode, gewogen uitkomsten, stress, alle scenariogegevens met gewichten en de omgekeerde toets inclusief volledige `vaste_invoer` met de opgeslagen run. De multiples worden vergeleken met `toon` voor dezelfde run. Het synthetische snapshot heeft geen historische boekjaren. | `test_analyses_per_effect`, voor ouder en variant |
| Resultaat 1, variantvergelijking | De test behoudt de exacte toets op het ene gewijzigde EBIT-margepad en toetst voor elke gewogen en scenariomaat oud, nieuw en het ongeronde verschil tegen `toon`. Ook de scenariorollen en aanduiding voor ongewijzigde scenariomaten worden gecontroleerd. | `test_analyses_per_effect`, voor de variant |
| Meetbare acceptatie 1, lijst | De samenvatting wordt nu ook op het opgeslagen tijdstip vergeleken. De bestaande controles op de q-grens, volgorde, gewijzigde aanname, toegang, isolatie, het lege effect, de koers- en snapshotdatums en gemengde multiplematen blijven gelden. | `test_analyses_per_effect`, `test_snapshotkeuze_en_ontbrekende_verwijzingen` en `test_analysedetail_gemengde_multiplematen` |

| Gerichte controle | Uitkomst | Log |
|---|---|---|
| Vanaf `backend`: `.venv/bin/ruff format --check tests/test_runopslag_integration.py` en `.venv/bin/ruff check tests/test_runopslag_integration.py` | Beide exit 0. | [Ruff](../../../../../artifacts/analyse-r2-ruff.log) |
| Vanaf `backend`: `MYPYPATH=src .venv/bin/mypy tests/test_runopslag_integration.py` | Exit 0. De eerdere aanroep zonder `MYPYPATH=src` gaf exit 1 omdat mypy de geïnstalleerde modules niet als getypeerde broncode herkende. | [mypy](../../../../../artifacts/analyse-r2-mypy-bronpad.log), [eerste aanroep](../../../../../artifacts/analyse-r2-mypy.log) |
| `git diff --check` en SHA-256-controle tegen het bevroren manifest | Exit 0. Beide dossierbestanden komen overeen met het manifest. | [Diff en hashes](../../../../../artifacts/analyse-r2-scope.log) |
| `sh scripts/verify-select.sh 99b4788e79059c63cf2a7a8918b064c65d7d4120` | Exit 0. Selecteert laag 1 en de PostgreSQL-integratiesuite, zonder verify-scripts. | [Selectie](../../../../../artifacts/analyse-r2-selectie.log) |

Dit herstel wijzigt alleen de testdekking en het verslag. Volgens de testregels volstaan hier
lokale statische controles. Uitvoeringsbewijs voor de aangescherpte assertions op PostgreSQL
blijft open tot de servercontrole. De eerdere uitvoeringslogs hieronder zijn van vóór R2.

## Herstel na review R1

| Bevinding | Herstel | Waargenomen bewijs |
|---|---|---|
| R1-F1 | Gericht opruimen vereist een tijdgestempelde `BEWAARD:`-regel voor precies het gevraagde project. Het controleert de logafsluiting en de bewaarregel onder het logslot en houdt het slot vast tot de verwijdering klaar is. | Een afgesloten log met vrij slot en alleen `AFWIJKING: verwachtte BEWAARD: wegwerpproject <naam>; melding bleef uit` gaf exit 1. De proef bevestigde dat de claimcontainer, het volume, het env-bestand met dezelfde inhoud en het andere project aanwezig bleven. De bestaande weigeringen, het behoud bij een verwijderfout en volledige gerichte verwijdering slaagden ook. |
| R1-F2 | De indexvergelijking formatteert de opgeslagen indexwaarde met `formatPercent` en het opgeslagen verschil met dezelfde formatter in pp. | Chromium toonde bij de opgeslagen Ahold-ouderrun **4,60%**. Het bestaande rekenvoorbeeld geeft verschil 0,02. Met die waarde in de browserrespons verscheen **2,00 pp**. |
| R1-F3 | De economische scenariosamenvatting toont de gedeelde opgeslagen maat met dezelfde statusbadge en redenenweergave als de scenariorijen. Verschillende uitkomsten blijven per scenario zichtbaar. | Chromium toonde bij de economische Ahold-ouderrun de status **niet van toepassing** en letterlijk **Geen multipleverkoop.** in de scenariosamenvatting. |
| R1-F4 | De detailtest vergelijkt voor zowel de synthetische ouderrun als de EBIT-margevariant de exacte P0-bron en openingsherkomst van alle vijf openingsposten. | `test_analyses_per_effect` slaagde op PostgreSQL met beide vergelijkingen. Dezelfde toets controleert effectisolatie, de ongewijzigde runrijen en de netwerkblokkade tijdens het lezen. |
| R1-F5 | De bronweergave laat de technische oorsprongs-ID weg en toont de bron, datum, vindplaats en opgeslagen reden. | Chromium vond bij de gewijzigde P0 in de USD-koersvariant de bron, datum, vindplaats en reden. De leverings-UUID uit de API kwam nergens voor in de tekst van Analyse, ook met Meer gegevens geopend. Het scherm mat 375/375 px. |

Herstelbestanden zijn `scripts/verify-cleanup.sh`, `frontend/src/components/security-analyses.tsx`,
`backend/tests/test_runopslag_integration.py` en dit verslag.

| Commando | Uitkomst | Log |
|---|---|---|
| `sh -n scripts/verify-cleanup.sh`, `python3 artifacts/analyse-cleanup-proef.py` en `sh scripts/verify-cleanup.sh` | Alle exit 0. De gerichte proef bevat de extra `AFWIJKING`-regel. De bestaande selectie hield het bewaarde Ahold-proefproject aan. | [Gerichte proef](../../../../../artifacts/analyse-r1-cleanup-gericht.log), [selectie](../../../../../artifacts/analyse-r1-cleanup-select.log) |
| `AIMM_DB_PORT=28603 docker compose -p aimm-analyse-192-test run --build --rm -T test pytest -q tests/test_runopslag_integration.py` | Exit 0, 12 geslaagd. De afzonderlijke testdatabase is na de `toon`-vergelijking opgeruimd. | [PostgreSQL](../../../../../artifacts/analyse-r1-integration.log) |
| `cd backend && uv run --locked pytest -q tests/test_analytics.py::test_marge_en_indexvergelijking` | Exit 0, één geslaagd. | [Rekenvoorbeeld](../../../../../artifacts/analyse-r1-indexvoorbeeld.log) |
| `docker compose -p <proefproject> --env-file <proef-env> up -d --build --no-deps web`, daarna `docker compose -p <proefproject> --env-file <proef-env> run --rm -T --no-deps e2e node --input-type=module - <Ahold-ID> <ouder-ID> <USD-ID> <koersvariant-ID> < artifacts/analyse-r1-browser.mjs` met Ahold-ouder en USD-koersvariant uit het bewaarde proefproject hieronder | Beide exit 0. De weergaveproef hergebruikte het bewaarde project en speelde voor het vergelijkbare verschil alleen in Chromium het bestaande rekenvoorbeeld af. | [Build](../../../../../artifacts/analyse-r1-web-build.log), [Chromium](../../../../../artifacts/analyse-r1-browser.log), [proefbestand](../../../../../artifacts/analyse-r1-browser.mjs) |
| `git show 937e430:backend/src/aimm/application/cli.py \| AIMM_DB_PORT=28603 docker compose -p aimm-analyse-192-test run --rm -T test python -c "$(cat artifacts/analyse-toon-diff.py)"` | Exit 0. Dezelfde opgeslagen ouderrun gaf aan beide kanten 7.570 bytes en dezelfde EBIT-margevariant 9.723 bytes. Beide diffs waren leeg. | [CLI-diff](../../../../../artifacts/analyse-r1-toon-diff.log) |
| `pnpm exec tsc --noEmit` en `pnpm exec eslint src/components/security-analyses.tsx` vanuit `frontend`. `uv run --locked ruff format --check tests/test_runopslag_integration.py` en `uv run --locked ruff check tests/test_runopslag_integration.py` vanuit `backend`. | Alle exit 0. | [Frontend](../../../../../artifacts/analyse-r1-frontend.log), [Ruff](../../../../../artifacts/analyse-r1-ruff.log) |

`git diff --check` gaf exit 0 en beide bevroren hashes kwamen overeen met het manifest.
De volledige laag 1 en integratiesuite vallen onder de servercontroles. Voor dit herstel is
de live-leveranciersproef niet opnieuw uitgevoerd en zijn geen nieuwe screenshots gemaakt.

## Resultaten per eis

| Eis | Waarom dit werkt | Uitgevoerde proef |
|---|---|---|
| Eén projectie | Het detail en `toon` gebruiken dezelfde opgeslagen maten, historische multiples, invoerverschillen en Decimal-aftrekking. Afwezige velden krijgen geen maat. K(q) en K_s krijgen alleen bij bruikbaar een waarde. | Synthetische `toon`-diff, versie- en variantintegratietests en de exacte Ahold-vergelijking. |
| Runs per effect | De adapter sorteert op vastleggingstijd en ID. De use-case nummert per effect, vergelijkt K(q) met P0 op volle precisie en leest valuta en koersdatum uit de opgeslagen bron. | `test_analyses_per_effect` toetst drie effecten en gelijke centweergave bij tegengestelde q-uitkomsten. `test_snapshotkeuze_en_ontbrekende_verwijzingen` toetst 3 november 2026 als snapshotpeildatum en 2 november 2026 als koersdatum. |
| API en alleen-lezen | De twee GET-routes begrenzen de lezing tot het gevraagde effect en gebruiken de bestaande toegang. De API geeft financiële getallen als decimale tekst door. | De integratietests toetsen 401, 404, een leeg dossier, bytegelijke runrijen en lijst en detail terwijl netwerkverbindingen buiten PostgreSQL geblokkeerd zijn. De OpenAPI-driftcontrole slaagt. |
| Tabblad Analyse | De hash bepaalt de runselectie. Het scherm gebruikt de geleverde gewichten, vaste invoer, statussen, redenen, herkomst en exacte nulverschillen. De opmaakfuncties verzorgen de weergaveprecisie. | Chromium tegen de bewaarde Ahold- en USD-dossiers, met breedtemeting, selectieherstel en de verschillende toestanden in het browserlog. |
| UI-regels | `ui.md` beschrijft analyse, variant, badges en de nieuwe formatteerfuncties. Het tabblad gebruikt de bestaande tokens en de gedeelde begripsnamen. | TypeScript, ESLint en de screenshots in licht en donker. |
| Ahold-proef en USD-dossier | De live-proef vergelijkt de decimale API-inhoud met `toon` voor dezelfde Ahold-runs. `--keep` maakt vier USD-proefruns, simuleert versie 2/2.0 op de USD-ouderrun en start web. | De gewone Ahold-proef, de proef met `--keep` en de gerichte USD-proef. |
| Opruimen per project | `--apply --project` valideert de naam, weigert de werkinstantie en houdt het logslot vast tijdens de verwijdering. Bij achtergebleven resources blijft het env-bestand bestaan. | De Docker-proef controleert een verkeerd BEWAARD-bericht, een bezet slot, een open log, een gesimuleerde werkinstantie, een volume in gebruik en volledige verwijdering van één project met behoud van het andere. |
| Kerntests | De tests dekken effectisolatie, precieze q-classificatie, oudere runs, kredietblokkade, gemengde multiplematen en bytegelijke opslag. | 12 PostgreSQL-tests in `test_runopslag_integration.py` en twee gerichte Analytics-tests. |
| Verslag | De uitvoeringslogs, de CLI-diff en de beelden staan hieronder. | Artefacten in `artifacts/`. |

## Geraakte bestanden

- Opslag en projecties — `backend/src/aimm/analytics/adapters/postgres.py`, `backend/src/aimm/analytics/runs.py` en `analysis_read.py`, `cli.py`, `http.py` in `backend/src/aimm/application/`.
- Frontend — `security-analyses.tsx`, `security-dossier.tsx`, `dossier-overview.tsx` en `ui.tsx` in `frontend/src/components/`, `frontend/src/app/globals.css`, `frontend/src/lib/api-client.ts` en `frontend/src/generated/{api.ts,openapi.json}`.
- Proeven en documentatie — `backend/tests/test_runopslag_integration.py`, `scripts/verify-ahold-keten-live.sh`, `scripts/verify-cleanup.sh`, `.claude/rules/ui.md` en dit verslag.

## Letterlijke `toon`-diff

Voor dezelfde PostgreSQL-rijen gaf de CLI uit `main` (`937e430`) en de CLI uit de werkbranch
7.570 bytes voor de ouder en 9.723 bytes voor de variant. Beide diffs bevatten nul regels.
[Uitvoer van de vergelijking](../../../../../artifacts/analyse-toon-diff.log)

| Run | Diff |
|---|---|
| Ouder `4c1fdfca-59ce-40d7-8377-9c7bb9cbf933` | leeg |
| Variant `ac8971c4-9565-441b-a5fb-9815967e8be2` | leeg |

## Uitgevoerde controles

| Commando | Uitkomst | Log |
|---|---|---|
| `sh scripts/verify-ahold-keten-live.sh` | Exit 0. Acht runs. K(q), IRR, stressverlies, V0, P[H], verkoop op H, K_s, bandbreedte, multiple bij P0, invoerverschillen en effect komen exact overeen met `toon`. | [Ahold](../../../../../artifacts/verify-ahold-keten-live-20261124T182100Z.log) |
| `sh scripts/verify-ahold-keten-live.sh --keep` | Exit 0. Acht Ahold-runs en vier extra USD-proefruns. Beide dossiers worden geserveerd. | [Ahold en USD](../../../../../artifacts/verify-ahold-keten-live-20261124T182107Z.log) |
| `docker compose run --build --rm -T test pytest --tb=short -q tests/test_runopslag_integration.py` | Exit 0, 12 geslaagd op PostgreSQL in een afzonderlijk proefproject. | [Integratietests](../../../../../artifacts/analyse-integration-definitief.log) |
| `uv run --locked pytest -q tests/test_analytics.py -k 'tekort_op_opening_blijft_blokkeren_na_herstel or gewogen_omslagmultiple_zonder_passende_maat'` | Exit 0, twee gerichte rekenproeven geslaagd. | [Kerntests](../../../../../artifacts/analyse-modeltests.log) |
| `sh scripts/verify-invoerbehoud.sh` | Exit 0. Invoer blijft behouden bij vergrendelen, herlezen en wisselen in het dossier. | [Invoerbehoud](../../../../../artifacts/verify-invoerbehoud-20261124T182100Z.log) |
| `sh scripts/verify-cleanup.sh` en `python3 artifacts/analyse-cleanup-proef.py` | Beide exit 0. Gericht opruimen verwijdert uitsluitend het gevraagde project en zijn env-bestand. Bij de beproefde weigeringen bleven resources en env-bestand bestaan. Na de gesimuleerde verwijderfout bleef het env-bestand bij het achtergebleven volume. | [Bestaande selectie](../../../../../artifacts/analyse-cleanup-select.log), [gerichte proef](../../../../../artifacts/analyse-cleanup-gericht.log) |
| Ruff format en lint, mypy en import-linter | Exit 0. 13 importcontracten intact. | [Backend](../../../../../artifacts/analyse-backend-check.log) |
| `pnpm exec tsc --noEmit` en `pnpm exec eslint .` | Beide exit 0. | [Frontend](../../../../../artifacts/analyse-frontend-definitief.log) |
| `sh scripts/api-types.sh --check` | Exit 0. Het schema en de TypeScript-typen komen overeen met de export. | [Driftcontrole](../../../../../artifacts/analyse-openapi-check.log) |
| `sh scripts/verify-select.sh --check`, `sh -n` op beide verify-scripts en `git diff --check` | Exit 0. | Terminaluitvoer |
| `sh artifacts/analyse-browser-bewaard.sh` | Exit 0. Breedtetoets, lijst, variant, links, herladen en Terug, de drie verkoopvarianten, onbekende run, USD-proeven en via Nieuw aandeel geopend leeg dossier. | [Chromium](../../../../../artifacts/analyse-browser-bewaard.log) |

De twee live-scripts liepen op `1c8b715`. Daarna heb ik web in het bewaarde proefproject
opnieuw gebouwd met de opmaakcorrecties. De Chromium-proef en de screenshots gebruiken
die build. [Web-build](../../../../../artifacts/analyse-web-bewaard-lijst.log)

De Ahold-margevariant toont q 10%, K(q) van 45,27 naar 40,88 EUR en de gewogen IRR
van 21,00% naar 16,72%. Het ongeronde IRR-verschil
`−0,04286883426690253935266539427` verschijnt als **−4,29 pp**. De gewogen
P/FCFE-omslagmultiple toont **17,24×**. Negatief in de stressvariant toont een
verkoopprijs van **17,35 EUR** bij **5,54× EV/EBITDA**.

De testregels voor deze bouwstap beperken de lokaal gedraaide set tot gerichte
tests en verify-scripts. De integrale `sh scripts/check.sh` en de volledige
integratiesuite zijn in deze stap niet gedraaid.

## Screenshots

`document.documentElement.scrollWidth` en `innerWidth` waren beide 375 voor
lijst en variant in licht en donker. De EV/EBITDA-variant en de USD-buffervariant
maten eveneens 375/375 px. Op 1280 px maten alle vier beelden 1280/1280 px.

| Venster en kleur | Lijst | Margevariant |
|---|---|---|
| 1280 px licht | [PNG](../../../../../artifacts/analysescherm/lijst-1280-light.png) | [PNG](../../../../../artifacts/analysescherm/variant-1280-light.png) |
| 1280 px donker | [PNG](../../../../../artifacts/analysescherm/lijst-1280-dark.png) | [PNG](../../../../../artifacts/analysescherm/variant-1280-dark.png) |
| 375 px licht | [PNG](../../../../../artifacts/analysescherm/lijst-375-light.png) | [PNG](../../../../../artifacts/analysescherm/variant-375-light.png) |
| 375 px donker | [PNG](../../../../../artifacts/analysescherm/lijst-375-dark.png) | [PNG](../../../../../artifacts/analysescherm/variant-375-dark.png) |

## Bewaard proefproject

De dossiers zijn bereikbaar vanaf de host van Docker.
[Ahold-dossier](http://aimm-verify-20261124t182107z-407b2d.localhost:8602/aandelen/b4238c23-7856-417c-b508-5615f714fc60#analyse) ·
[USD-dossier](http://aimm-verify-20261124t182107z-407b2d.localhost:8602/aandelen/3737a922-b83d-4b4e-b0ff-5ae9a8a1a8d2#analyse)

| Proefrun | Run-ID |
|---|---|
| Ahold ouder | `9a26920d-8685-4dbf-937c-56cb4fbaf14a` |
| Ahold margevariant | `4934665c-77c5-451a-b83c-a774c752f612` |
| Ahold EV/EBITDA | `4db3a62c-9740-4bc2-a169-b3891cb05967` |
| Ahold P/FCFE | `9186b719-cb48-416c-99cd-3486e81d3e37` |
| Ahold stress | `65ecf51f-73ef-44a4-a325-9276051c0201` |
| USD ouder versie 2/2.0 | `1eebf567-b8f5-46ed-afbb-242a4f4fb199` |
| USD kredietlacune | `3fa315aa-58d0-4500-ae7f-ad1ad4712e6c` |
| USD buffertekort | `6fdd97d1-782c-4be5-a193-1345f85062ba` |
| USD koersvariant | `6e325f50-ef52-4b1c-93a6-5236fb30257f` |

Het env-bestand staat op `artifacts/.verify-ahold-keten-live-20261124T182107Z.env`.

```sh
sh scripts/verify-cleanup.sh --apply --project aimm-verify-20261124t182107z-407b2d
```

<!-- promptmanager-loop-run-trace run=192 -->
## Runspoor looprun #192

Dit runspoor vat het opgeslagen bewijs van looprun #192 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 192
- Keten: `Implementation loop`
- Branch: `delivery/run-192-18-analysescherm` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `0fe7be6ecac5`, spec `92c02f35c909`

### Release

- Releasecommit: `ee185195f83d`
- Mergecommit: `d33448839039`
- Gedeployde commit: `d33448839039`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `0fe7be6ecac5`, spec `92c02f35c909`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `0fe7be6ecac5`, spec `92c02f35c909`
- Eerdere controlerondes: 3

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `c997242de3e7`, spec `92c02f35c909`, bevindingen: 5
  - hoog: Resultaat 7 en eigenaarstest 5 vereisen een passende bewaarregel, maar een afgesloten log met vrij slot en alleen de tekst 'AFWIJKING: verwachtte BEWAARD: wegwerpproject \<naam\>; melding bleef uit' doorstaat de substringcontrole en leidt tot verwijdering van het project.
  - hoog: Bij de opgeslagen Ahold-ouderrun toont Indexvergelijking het indexrendement als '0,046' in plaats van '4,60%', terwijl dezelfde formatter voor het bestaande vergelijkbare rekenvoorbeeld '0,02' in plaats van '2,00 pp' toont, in strijd met Resultaat 4.
  - hoog: Bij de economische Ahold-ouderrun toont de samenvatting van de scenario-omslagmultiples alleen de reden 'Geen multipleverkoop.', terwijl Resultaat 4 vereist dat de opgeslagen status 'niet van toepassing' ook zichtbaar is.
  - hoog: Meetbare acceptatie 1 vraagt een integratietoets op de exacte detailprojectie van de synthetische ouderrun en EBIT-margevariant, maar beide controles zouden nog slagen als de API voor die runs een lege P0-bron of lege openingsherkomst terugstuurt.
  - middel: In de USD-koersvariant van eigenaarstest 4 toont de nieuwe zijde bij P0 de UUID van de levering onder 'oorsprong', hoewel de via Resultaat 4 geldende UI-regels technische ID’s alleen bij Gegevens toelaten.
  - Tegelijk met de controles (item #2836): controles green in 201 s, review in 191 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `a47c9268ff42`, spec `92c02f35c909`, bevindingen: 1
  - hoog: Meetbare acceptatie 1 vereist een exacte detailprojectie voor de synthetische ouderrun en EBIT-margevariant, maar de test controleert nu alleen de herkomst van de openingsposten en zou voor beide runs nog slagen als de API 'opening: {}' teruggeeft en daarmee onder meer de opgeslagen omzet van 100 w…
  - Tegelijk met de controles (item #2843): controles green in 218 s, review in 84 s
- Reviewronde 3: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `43cd250ca3c8`, spec `92c02f35c909`, bevindingen: 1
  - hoog: Meetbare acceptatie 1 vereist een exacte detailprojectie, maar de nieuwe assertions vergelijken de API met 'toon' uit dezelfde projectie en slagen voor de synthetische ouderrun en EBIT-margevariant ook met lege P\[H\]-multiples en voor de variant met een V0-verschil van 999 bij Basis in plaats van 41…
  - Tegelijk met de controles (item #2850): controles green in 192 s, review in 144 s
- Reviewronde 4: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `0fe7be6ecac5`, spec `92c02f35c909`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #2857): controles green in 188 s, review in 32 s

### Acceptatieproeven

- Versie `ee185195f83d`: ONVOLLEDIG

### Eigenaarsbesluiten

- 2026-11-24 20:24:53: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
