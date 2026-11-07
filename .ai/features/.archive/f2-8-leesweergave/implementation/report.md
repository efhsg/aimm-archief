# Uitvoering F2.8 leesweergave

## Herstel R2-F1 en R2-F2 (7 november 2026)

Deze herstelronde vertrekt van `e5050d8` en wijzigt uitsluitend de twee gemelde
bevindingen binnen de bestaande spec. Eerdere verslagsecties zijn historisch bewijs.

| Bevinding | Afhandeling en gericht bewijs |
|---|---|
| R2-F1 | `document-reader.tsx` staat herhalen van dezelfde pagina na een fout alleen toe bij expliciet verzenden (`commitDraft(true)`). Focusverlies normaliseert de invoer nog steeds en laadt een werkelijk andere pagina, maar herhaalt dezelfde pagina niet. De browser telt na Tab bij zowel 503 als 404 nul extra passage-aanvragen; de foutmelding blijft staan. Enter na 503 en `requestSubmit()` na 404 leveren ieder precies één aanvraag en herstellen de tekst. Gewijzigde invoer met Tab blijft verwerkt: 2.9 → 2 en 999 → 4. |
| R2-F2 | `company-data.tsx` geeft de bestaande schuifomhulling expliciet `tabIndex={0}`, `role="region"` en de naam `Tabel <symbool> <beurs> verschuiven`. Op 375 px bereikt Tab vanaf de laatste documentactie de regio, is focus zichtbaar en vergroot ArrowRight daadwerkelijk `scrollLeft`. Beide kleurmodi behouden de benoemde native tabel met vijf kolomkoppen; de pagina loopt niet horizontaal over. |

De bestaande ene Chromium-smoketest is gericht uitgebreid in
`frontend/tests/document-reader.ts`. Alle eerdere browsercontroles en herstelpunten
blijven behouden: toegang/opslag, grensfocus, benoemde tekstregio, annulering en late
antwoorden, polling, upload, extractiestart, HTML als tekst, 401 en heropenen na 404.
Er is geen nieuwe testketen of verify-script toegevoegd.

### Uitvoeringsbewijs van deze ronde

Alle commando's zijn vanuit de gebonden worktree uitgevoerd. Alleen synthetische
documenten; de eigen stack `pm36-wt143-9fab3a` en wegwerpprojecten van verify,
nooit `aimm-dev`.

| Commando / controle | Exit | Logpad en waarneming |
|---|---:|---|
| `docker compose build e2e` en `docker compose run --no-deps --name f28-reader-r2-red e2e` (test eerst, oude productimage) | 0 / 1 | `artifacts/reader-r2-red-build.log`, `artifacts/reader-r2-red-browser.log`; de nieuwe controle faalt op de ontbrekende benoemde regio met expliciete tabindex. |
| `sh scripts/check.sh` | 0 | `artifacts/reader-r2-check.log`; `LAAG 1 GESLAAGD`, 111 tests, typen, lint, importgrenzen en API-typedrift groen. |
| `docker compose run --build --rm test` | 0 | `artifacts/reader-r2-integration.log`; 36 integratietests geslaagd, 111 uitgesloten. |
| `docker compose up --build -d --wait web` | 0 | `artifacts/reader-r2-build.log`; productiebuild en gezonde diensten. |
| `docker compose build e2e` en `docker compose run --no-deps --name f28-reader-r2-final e2e` | 0 / 0 | `artifacts/reader-r2-e2e-build.log`, `artifacts/reader-r2-browser.log`; één volledige browsertest geslaagd (17,5 s). Nieuwe regressiecontroles en alle bestaande browsercontroles uitgevoerd. |
| `python3 artifacts/reader-invariants.py` en `git diff --check` | 0 / 0 | `artifacts/reader-r2-invariants.log`, `artifacts/reader-r2-diff-check.log`; bevroren spec-hash, beschermde paden, backend/contracten, tekstveiligheid en whitespace ongewijzigd/groen. |
| `sh scripts/verify-select.sh` | 0 | `artifacts/reader-r2-verify-select.log`; laag 1, `verify-1b`, `verify-f2.1` en `verify-f2.6` geselecteerd. |

De eerste statische testproef vond een TypeScript-fout in de nieuwe test:
`requestSubmit` op een nog niet vernauwd elementtype
(`artifacts/reader-r2-check-tests.log`, exit 2). Een `instanceof HTMLFormElement`
controle herstelt dit zonder cast of type-uitzondering; bovenstaande laag 1 is daarna
geslaagd. Browserresultaten en synthetische screenshots zijn bewaard in
`artifacts/reader-r2-browser-results/`; de twee tijdelijke e2e-containers zijn verwijderd.

De eerste geselecteerde verificaties draaiden op schone lokale validatiecommit
`18f33b6c35227d9448fb4a4ef20d09faaa458858`:

- `sh scripts/verify-1b.sh`: exit 0, `artifacts/reader-r2-verify-1b-run.log`
  en `artifacts/verify-1b-20261107T013218Z.log`; alle controles en opruimen geslaagd.
- `sh scripts/verify-f2.1.sh`: exit 0, `artifacts/reader-r2-verify-f2.1-run.log`
  en `artifacts/verify-f2.1-20261107T013218Z.log`; identiteit en opruimen geslaagd.
- `sh scripts/verify-f2.6.sh`: exit 1, `artifacts/reader-r2-verify-f2.6-run.log`
  en `artifacts/verify-f2.6-20261107T013218Z.log`. De bestaande dossiercontrole
  selecteerde met `getByRole("region", { name: "Bedrijfsdata" })` ook de nieuwe
  schuifregio. De specifieke naam is daarom gewijzigd naar
  `Tabel <symbool> <beurs> verschuiven`; de sectienaam en beschermde controles
  blijven behouden. Het wegwerpproject is volledig opgeruimd.

Na de naamcorrectie zijn laag 1 en alle geselecteerde verificaties opnieuw geslaagd:

| Definitieve controle / commando | Exit | Logpad en resultaat |
|---|---:|---|
| `sh scripts/check.sh` | 0 | `artifacts/reader-r2-check-final.log`; `LAAG 1 GESLAAGD`, 111 tests, typen, lint, importgrenzen en API-typedrift groen. |
| `sh scripts/verify-1b.sh` | 0 | `artifacts/verify-1b-20261107T013644Z.log` en `artifacts/reader-r2-verify-1b-final-run.log`; `ALLE CONTROLES GESLAAGD`, één volledige browsertest (18,3 s), toegang/opslag, uitval/herstel, geheimencontrole en opruimen geslaagd. |
| `sh scripts/verify-f2.1.sh` | 0 | `artifacts/verify-f2.1-20261107T013644Z.log` en `artifacts/reader-r2-verify-f2.1-final-run.log`; identiteit, dossierisolatie en opruimen geslaagd. |
| `sh scripts/verify-f2.6.sh` | 0 | `artifacts/verify-f2.6-20261107T013644Z.log` en `artifacts/reader-r2-verify-f2.6-final-run.log`; import, lokaal leespad zonder leveranciersrequests, back-up/herstel en opruimen geslaagd. |
| `python3 artifacts/reader-invariants.py` en `git diff --check` | 0 / 0 | `artifacts/reader-r2-invariants-final.log`, `artifacts/reader-r2-diff-check-final.log`; spec, beschermde paden, backend/contracten en whitespace groen. |

Alle drie definitieve verificaties bevestigen bronversie
`39b2e888eb2e28c85db8bfb2a7140b7f24c47165` en een schone werkboom aan begin en
einde. De definitieve browserketen bevat de aangepaste regionaam en alle nieuwe en
eerdere asserts. Daarna is alleen dit verslag bijgewerkt. Alle vereiste technische
controles zijn groen; gereed voor onafhankelijke review.

### Zelfcontrole en grenzen

Zelfcontrole: één aanvullend punt hersteld (Consistent): de nieuwe regionaam
conflicteerde met een bestaande browserselector; de naam is specifiek gemaakt.
Normaal navigeren,
gewijzigde en ongewijzigde nummerinvoer, begrenzen, 503/404, expliciet herladen en
focusoverdracht nagelezen en in de browser uitgevoerd. De annulering, request-eigenaar,
componentidentiteit en eerdere herstelpunten zijn behouden. De tabel houdt haar
native semantiek en bestaande lokale overflowbegrenzing. Geen latere fase toegevoegd.

Geen beschermd pad, backend, migratie, API-client, API-contract of gegenereerd type
gewijzigd. De expliciete tabindex maakt toetsenbordtoegang onafhankelijk van
automatische focusbaarheid; een daadwerkelijke WebKit/VoiceOver-proef is niet
uitgevoerd. Onafhankelijke review en eigenaaracceptatie met echte documenten blijven
open. Er is niet gepusht, gemerged of gedeployd.

---

## Herstel R1-F1 tot en met R1-F5 (7 november 2026)

Deze sectie beschrijft de huidige herstelronde op basis van `6d56ecd`. Het eerdere
verslag hieronder blijft als historisch uitvoerbewijs staan. De geaccepteerde spec
is ongewijzigd; uitsluitend de vijf bevindingen zijn hersteld.

| Bevinding | Afhandeling | Gericht browserbewijs |
|---|---|---|
| R1-F1 | `company-data.tsx` omhult iedere tabel met `.company-data-scroll`; `globals.css` laat de tabel zijn oorspronkelijke weergave houden. Alleen de omhulling schuift horizontaal. | Op 375 px blijft de documentbreedte binnen de viewport in beide kleurmodi. De benoemde tabel heeft `display: table` en vijf kolomkoppen. |
| R1-F2 | `document-reader.tsx` verplaatst focus van de gebruikte grensknop naar het paginaveld voordat die knop uitgeschakeld wordt. Andere bediening verplaatst geen focus. | Enter op Volgende tot pagina 4 en Vorige tot pagina 1: de grensknop is uitgeschakeld, het paginaveld houdt focus en Tab/Shift+Tab bereikt de beschikbare knop. |
| R1-F3 | Alleen bij een fout kan hetzelfde paginanummer opnieuw een eigen laadpoging starten. De bestaande annulering en bescherming tegen late antwoorden gelden ook voor die poging. | Pagina 1 geeft 503; hetzelfde nummer met Enter herstelt de tekst met precies één nieuwe aanvraag. Ook een ongeldig API-antwoord op pagina 2 is zo herstelbaar. |
| R1-F4 | Het focusbare `pre` heeft nu `role="region"`, waarop de toegankelijke naam geldig is. | De regio met naam `Pagina 2` is via de toegankelijkheidsrol vindbaar, focusbaar en heeft zichtbare focus. |
| R1-F5 | `security-documents.tsx` sluit het betrokken document pas in de geslaagde callback van `startExtraction`. De callback gebruikt het actuele open document. Polling met `bezig` blijft sluiten. | Een extractiestart met 503 behoudt pagina 2 en de tekst. Een vastgehouden nieuwe start laat lezen en bladeren toe; het antwoord `bezig` sluit de lezer. Een afzonderlijke lijstverversing met `bezig` sluit eveneens. |

De bestaande ene Chromium-smoketest is gericht uitgebreid in
`frontend/tests/document-reader.ts`; geen aparte testketen of nieuw verify-script.
De eerdere asserts voor upload tijdens bladeren, late antwoorden, paginabehoud bij
polling, HTML als tekst, 404 en 401 blijven uitgevoerd. De nieuwe tabelomhulling
maakt ook `verify-f2.6.sh` toepasselijk volgens de bestaande selectie.

Alle vereiste technische controles voor dit herstel zijn groen. Gereed voor een
nieuwe onafhankelijke review.

Geen backend-, migratie-, API-client-, API-contract- of gegenereerde typewijziging
in deze herstelronde. Geen beschermd pad gewijzigd. Alleen synthetische documenten
in het eigen worktreeproject `pm36-wt143-9fab3a` en de wegwerpprojecten van de
verify-scripts; `aimm-dev` is niet gebruikt.

### Nieuw uitvoerbewijs

Alle commando's vanuit de gebonden worktree-root. De controles testen de herstelde
versie; de historische logs onderaan zijn geen vervanging voor deze controles.

| Controle / commando | Exit | Logpad / resultaat |
|---|---:|---|
| `docker compose build e2e` (test eerst) | 0 | `artifacts/reader-r1-red-build.log`. |
| `docker compose run --no-deps --name f28-reader-r1-regression-red e2e` (oude productimage) | 1 | `artifacts/reader-r1-regression-red.log`; de nieuwe tabelassert faalt daadwerkelijk op `block` in plaats van `table`. |
| `sh scripts/check.sh` | 0 | `artifacts/reader-r1-check.log`; 111 tests en alle overige laag-1-controles inclusief API-typedrift groen. |
| `docker compose run --build --rm test` | 0 | `artifacts/reader-r1-integration.log`; 36 PostgreSQL-integratietests geslaagd, 111 uitgesloten. |
| `docker compose up --build -d --wait web` | 0 | `artifacts/reader-r1-build.log`; productiebuild en gezonde diensten. |
| `python3 artifacts/reader-invariants.py` en `git diff --check` | 0 | `artifacts/reader-r1-invariants-final.log`, `artifacts/reader-r1-diff-check-final.log`; spec-hash, beschermde paden, backend/contracten, tekstveiligheid en whitespace gecontroleerd. |
| `docker compose build e2e` en `docker compose run --no-deps --name f28-reader-r1-final e2e` | 0 | `artifacts/reader-r1-e2e-build.log`, `artifacts/reader-r1-browser-final.log`; één volledige browsertest geslaagd (16,0 s). Alle herstelasserts en eerdere ketenasserts uitgevoerd. |
| `sh scripts/check.sh` (definitieve herstelcode en fixture) | 0 | `artifacts/reader-r1-check-final.log`; `LAAG 1 GESLAAGD`, 111 tests en API-typedrift groen. |
| `sh scripts/verify-select.sh` | 0 | `artifacts/reader-r1-verify-select.log`; selecteert laag 1, `verify-1b`, `verify-f2.1` en `verify-f2.6`. |
| `sh scripts/verify-1b.sh` | 0 | `artifacts/verify-1b-20261107T012121Z.log` (ook `artifacts/reader-r1-verify-1b-run.log`); `ALLE CONTROLES GESLAAGD`, één gecombineerde browsertest (18,0 s), toegang/opslag, uitval/herstel, geheimencontrole en opruimen groen. |
| `sh scripts/verify-f2.1.sh` | 0 | `artifacts/verify-f2.1-20261107T012121Z.log` (ook `artifacts/reader-r1-verify-f2.1-run.log`); dossierisolatie, identiteit en opruimen geslaagd. |
| `sh scripts/verify-f2.6.sh` | 0 | `artifacts/verify-f2.6-20261107T012121Z.log` (ook `artifacts/reader-r1-verify-f2.6-run.log`); import, lokaal leespad zonder leveranciersrequests, back-up/herstel en opruimen geslaagd. |

Screenshots staan in `artifacts/reader-r1-browser-final-results/`. Het volledige
lichte dossier, de donkere lezer en de tekstpassage op telefoonbreedte zijn
visueel bekeken: bediening loopt door, tekst blijft leesbaar en de tabel schuift
binnen haar omhulling.

Alle drie geselecteerde verificaties bevestigen bronversie
`e9e6eafdc32da7882f6414589c38525bf772e4ff` en een schone werkboom aan het begin en
einde. Daarna is alleen dit verslag aangevuld. De browserketen in `verify-1b` draait
op de definitieve herstelcode inclusief de tabelomhulling. De eerdere browserproef
gebruikt dezelfde productlogica, vóór alleen de inspringing van de tabel is aangepast.

Ontwikkelproeven: de eerste twee browserpogingen kwamen niet voorbij de bestaande
smoketest omdat de eigen applicatiedatabase nog geen tabellen/aandeel had. De
seedpoging faalde met exit 1 (`artifacts/reader-r1-seed.log`). De bestaande migraties
zijn expliciet uitgevoerd (exit 0, `artifacts/reader-r1-migrate.log`) en daarna is
het synthetische demo-aandeel geseed (exit 0, `artifacts/reader-r1-seed-ready.log`).
Daarna ving de test de tabelregressie. De eerste proef met de reparatie liep door
alle toegankelijkheids- en laadherstelasserts heen, maar faalde op een onvolledige
503-fixture zonder `X-Request-ID` (`artifacts/reader-r1-browser.log`). De gedeelde
client vertaalde die terecht naar API-onbereikbaarheid. De fixture kreeg dezelfde
header als de passagefixture; de foutverwachting en productieclient zijn behouden.

### Zelfcontrole en resterende acceptatie

Zelfcontrole: geen aanvullende codebevindingen. Op de herstel-diff zijn normale
navigatie, beide grenzen, herladen na een fout, mislukte en vertraagde
extractiestart en polling nagelezen. De lezer houdt
zijn eigen controller en componentidentiteit bij polling; de documentactie behoudt
haar eigen controller. De callback sluit uitsluitend het op dat moment geopende
betrokken document. Geen voorbereidingen voor latere fasen toegevoegd.

De toegankelijkheidsproef controleert Chromium-rollen, namen, native tabelweergave,
toetsenbordfocus en telefoonbreedte. Dit bewijst geen daadwerkelijke
WebKit/VoiceOver-uitspraak; een handmatige schermlezerproef is niet uitgevoerd.
De onafhankelijke review en eigenaaracceptatie met echte documenten blijven open.
Er is niet gepusht, gemerged of gedeployd.

---

## Eerdere implementatie en uitvoering (vóór deze herstelronde)

## Status en invoer

Gebouwd en lokaal uitgevoerd op 7 november 2026, uitsluitend in de gebonden
worktree `/projects/aim/aimm-delivery-run-102-f2-8-leesweergave`, branch
`delivery/run-102-f2-8-leesweergave`. Gereed voor onafhankelijke review. Alle vereiste
technische controles zijn groen; eigenaaracceptatie na release blijft open.

- Broncommit: `bccaef694cf7bebd52c4d8d95500c755208364c1` (`main`).
- Bevroren input: `da3c8a8b293cab6f549734244ff06faff02b84847214364930f0e19978f6e41a`.
- Geaccepteerde spec: `../spec.md`, 7474 bytes; SHA-256 gecontroleerd en onveranderd:
  `3aa0a22b13f4948068f00b8acb8f4a96b8d46d28601c693e831ec885f4b06ce9`.
- `project/aimm_development_standards.md` bestaat niet in deze bronversie.
  De canonieke `.claude/rules/coding-standards.md` uit `CLAUDE.md` is gevolgd,
  samen met de overige regels en het implementatieplan.

## Wijzigingen en keuzes

| Bestand | Uitvoering |
|---|---|
| `frontend/src/lib/api-client.ts` | Eén nieuwe aanroep naar de bestaande passage-route. Controleert document-ID, positie en teksttype aan de transportgrens. Hergebruikt toegang, annulering, time-outs en foutvertaling. |
| `frontend/src/components/document-reader.tsx` | Eén lezer voor fysieke PDF-pagina's en tekstpassages. Vorige/volgende, begrensde nummerinvoer, laden, lege pagina en fouten; alleen React-tekstweergave. |
| `frontend/src/components/security-documents.tsx` | Alleen `gereed` krijgt lezen/sluiten. Hoogstens één open document, altijd beginnen op 1. Heropenen ververst de lijst. Nieuwe extractie en een verversing met een niet-gereed document sluiten de lezer. |
| `frontend/src/app/globals.css` | Flexbediening die doorloopt, monospace en horizontaal schuiven binnen de PDF-lezer; doorlopende tekstpassages en zichtbare toetsenbordfocus. Op smalle schermen schuift ook de bestaande bedrijfsdatatabel binnen zichzelf. |
| `frontend/tests/document-reader.ts`, `frontend/tests/smoke.spec.ts` | De bestaande ene Chromium-smoketest voert ook de lezerketen uit met synthetische documenten en volledig nagebootste API, inclusief upload, polling, verlate antwoorden, fouten en telefoonbreedte. |
| `project/aimm_todo.md` | Status en verwijzing naar dit verslag; review/eigenaaracceptatie niet afgevinkt. |

De lezer heeft een eigen AbortController per pagina. Bij wisselen of sluiten wordt
de oude aanvraag geannuleerd; beide antwoordtakken controleren ook `signal.aborted`.
De documentactie behoudt haar eigen controller. De polling vervangt alleen de lijst;
een ongewijzigd open document behoudt zijn component en geselecteerde pagina.

Een 404 verwijst naar sluiten en opnieuw openen om de lijst te verversen. Een 401
gebruikt de bestaande ontgrendelroute. Andere fouten blijven zichtbaar in de lezer,
terwijl navigatie beschikbaar blijft. Transportfouten bevatten geen documenttekst.

De browsertest vond daadwerkelijk horizontale pagina-overloop op 375 px door de
bestaande bedrijfsdatatabel. Die is met een kleine mediaregel lokaal begrensd; de
PDF-lezer zelf schoof al binnen zijn kader. Dit is nodig om de telefoonacceptatie
voor de volledige dossierpagina te halen.

Geen backend, migratie, API-route, gegenereerd type, dependency, lockfile of
beschermd pad gewijzigd. De oorspronkelijke bestanden blijven alleen downloads.
Documenttekst staat uitsluitend in componentgeheugen; geen browseropslag, URL,
HTML-injectie of tekstlogging. Alleen synthetische fixtures gebruikt. De controles
richten zich op het eigen Compose-project `pm36-wt143-9fab3a` of op het
wegwerpproject van `verify-1b`; nooit op `aimm-dev`.

## Uitvoeringsbewijs

Alle commando's vanuit de worktree-root. Logs en synthetische screenshots staan in
het genegeerde `artifacts/`; ze zijn uitvoerbewijs, geen productiegegevens.

| Controle / commando | Exit | Logpad / resultaat |
|---|---:|---|
| `sh scripts/check.sh` (eerste doorloop) | 0 | `artifacts/reader-check-first.log`; laag 1 groen. |
| `sh scripts/check.sh` (vervolg) | 0 | `artifacts/reader-check.log`; laag 1 groen, 111 tests. |
| `sh scripts/check.sh` (productcode en afzonderlijk lezerscenario) | 0 | `artifacts/reader-check-final.log`; `LAAG 1 GESLAAGD`, 111 tests, TypeScript, ESLint, importgrenzen en API-typedrift groen. |
| `sh scripts/check.sh` (lezerscenario in bestaande smoketest) | 0 | `artifacts/reader-check-browser-integration.log`; `LAAG 1 GESLAAGD`, 111 tests en API-typedrift groen. |
| `sh scripts/check.sh` (schone validatiecommit `c700aac`) | 0 | `artifacts/reader-check-commit.log`; `LAAG 1 GESLAAGD`, 111 tests, typen, lint, importgrenzen en API-typedrift groen. |
| `docker compose run --build --rm test` | 0 | `artifacts/reader-integration.log`; 36 PostgreSQL-integratietests geslaagd, 111 uitgesloten. |
| `docker compose up --build -d --wait web` | 0 | `artifacts/reader-build.log`; productiebuild en gezonde diensten na de breedtecorrectie. |
| `docker compose build e2e` | 0 | `artifacts/reader-e2e-build.log`; browserfixture-image vóór samenvoegen met de bestaande smoketest. |
| `docker compose run --no-deps --name f28-reader-browser-102 e2e pnpm exec playwright test tests/document-reader.spec.ts` | 0 | `artifacts/reader-browser-final.log`; afzonderlijk lezerscenario geslaagd (15,3 s; totale run 16,5 s). Productcode en asserts zijn daarna behouden; alleen de testaanroep is in de bestaande smoketest opgenomen. |
| `python3 artifacts/reader-invariants.py` | 0 | `artifacts/reader-invariants.log`; spec-hash, beschermde paden, backend/contracten en gevoelige lezerpaden gecontroleerd. |
| `git diff --check` | 0 | `artifacts/reader-diff-check.log`; geen whitespacefouten. |
| `sh scripts/verify-select.sh` | 0 | `artifacts/reader-verify-select.log`; selecteert laag 1, `verify-1b` (client) en `verify-f2.1` (security-component). |
| `sh scripts/verify-f2.1.sh` | 0 | `artifacts/verify-f2.1-20261107T010234Z.log` (ook `artifacts/reader-verify-f2.1-run.log`); identiteit, dossierisolatie, herladen en opruimen geslaagd. |
| `sh scripts/verify-f2.1.sh` (schone validatiecommit `c700aac`) | 0 | `artifacts/verify-f2.1-20261107T010626Z.log` (ook `artifacts/reader-verify-f2.1-final-run.log`); opnieuw geslaagd en volledig opgeruimd. |
| `sh scripts/verify-1b.sh` (eerste run) | 1 | `artifacts/verify-1b-20261107T010234Z.log` (ook `artifacts/reader-verify-1b-run.log`); beide browsertests slaagden, maar het script verwacht letterlijk `1 passed`. Zie herstel hieronder. |
| `sh scripts/verify-1b.sh` (schone validatiecommit `c700aac`) | 0 | `artifacts/verify-1b-20261107T010626Z.log` (ook `artifacts/reader-verify-1b-final-run.log`); `ALLE CONTROLES GESLAAGD`, één gecombineerde browsertest geslaagd (17,4 s), toegang, opslag, herstart, readiness, geheimencontrole en volledig opruimen groen. |

Laag 1 en beide geselecteerde verificaties draaien op
`c700aac4de5043624f95397c65238680ac7e22cd`; de scripts bevestigen deze bronversie en
een schone werkboom aan begin en einde. Daarna is uitsluitend dit verslag bijgewerkt.
De PostgreSQL-suite controleert dezelfde ongewijzigde backend en productcode.
De API-export en gegenereerde transporttypen blijven identiek aan de broncommit.

Ontwikkelproeven en herstel:

- De eerste imagebuild eindigde met exit 1 door mogelijk ontbrekende arrayleden in
  de testfixture (`artifacts/reader-red-build.log`). De fixture krijgt nu een
  expliciete aanwezigheidscontrole; TypeScript en de productiebuild zijn daarna groen.
- De eerste browserrun eindigde met exit 1 omdat de uploadfixture een bestaand ID
  terugstuurde; de applicatie meldde terecht een duplicaat
  (`artifacts/reader-browser-red.log`). De fixture heeft nu een eigen ID.
- De telefoonproef eindigde vóór de CSS-correctie met exit 1 op de controle van de
  documentbreedte (`artifacts/reader-browser-phone-red.log`). Het bijbehorende beeld
  staat in `artifacts/reader-phone-red-results/dossier-light-phone.png`.
- Na de CSS-correctie slaagde de gehele keten met exit 0
  (`artifacts/reader-browser.log`). De definitieve run voegt ook een expliciete
  telefooncontrole voor tekstpassages en controle op lege browseropslag toe.
- `verify-1b` controleert letterlijk `1 passed`, terwijl de eerste opzet twee
  geslaagde tests opleverde. Zonder het beschermde script of een assert te wijzigen
  is het lezerscenario daarom opgenomen als stap in de bestaande smoketest, met een
  aparte helper onder `frontend/tests/`. De oorspronkelijke toegang-/opslagasserties
  en alle nieuwe lezerasserties blijven uitgevoerd. Het script en zijn criteria
  blijven ongewijzigd. De eerste verificaties draaiden op de schone lokale commit
  `6a5d0fdf61edf8376699ee14e468acab3f5bffff`; de productcode verandert daarna niet.

## Acceptatiebewijs

| Criterium uit de spec | Bewijs |
|---|---|
| Alleen `gereed` krijgt lezen; bestaande extractieacties blijven | Eerste browserstap: zes statussen/typen, twee leesacties, één eerste en vijf herhaalde extractieacties. |
| Openen op 1, bladeren, invoer en grenzen | PDF-pagina's 1–4; invoer 3, 999 → 4 en −5 → 1; knoppen uit aan grenzen. Wisselen PDF/tekst en heropenen starten op 1. |
| Witruimtepagina | Pagina 3 met spaties, tab, regeleinde en form feed toont de volledige voorgeschreven melding. |
| Late antwoorden | Pagina 2 wordt aantoonbaar vastgehouden tot pagina 3 gekozen is; het vrijgegeven oude antwoord overschrijft pagina 3 niet. |
| Onbetrouwbare tekst | Script- en HTML-fixture verschijnt letterlijk; geen `script`/`img`-element en geen uitgevoerde marker. |
| Fysieke PDF, layout, passages | Zichtbaar fysiek-paginalabel en totaal; exacte `textContent` inclusief spaties/regeleinden. Monospace/pre voor PDF; pre-wrap zonder overloop voor tekstpassage. |
| Onafhankelijk lezen | Een vastgehouden upload slaagt na bladeren en wisselen van document. Polling verhoogt het aantal lijstrequests zonder extra passage-aanvraag of wijziging van pagina 2. |
| Opnieuw uitlezen en refresh | Nieuwe extractie sluit direct; lijststatus `bezig` sluit eveneens. Daarna opnieuw `gereed` maakt heropenen mogelijk. |
| Fouten en verlopen sessie | 503 laat navigatie toe; 404 toont hersteladvies en heropenen vraagt de lijst opnieuw op; verkeerd document-ID wordt afgewezen; 401 toont Ontgrendelen. |
| Laden en toegankelijkheid | Vastgehouden pagina toont `Pagina laden…` met role status. Zichtbaar nummerlabel en totaal; foutmeldingen met role alert; Tab bereikt Volgende met zichtbare focus en Enter bladert. |
| Lichte/donkere telefoonweergave | Beide modi op 375 × 812: paginabreedte blijft binnen viewport, bediening loopt door en alleen de PDF-regel schuift intern. Synthetische screenshots visueel bekeken. |
| Geen tekst in browseropslag of URL | Browserasserties bevestigen lege localStorage/sessionStorage en dezelfde dossier-URL. Statische zelfcontrole vindt geen opslag-, HTML- of loggingpad in de lezer. |
| Laag 1, integraties, contract en selectie | Alle verplichte commando's hierboven zijn met exit 0 afgerond. De gecombineerde smoketest op de validatiecommit omvat zowel de bestaande toegang-/opslagketen als alle lezerstappen. |

Screenshots uit het geslaagde afzonderlijke lezerscenario zijn gekopieerd naar
`artifacts/reader-browser-final-results/`: `reader-light-phone.png`,
`reader-dark-phone.png`, `reader-text-phone.png` en de twee volledige dossierbeelden.

## Zelfcontrole en open punten

Zelfcontrole: de normale keten (openen, bladeren, passagewissel, sluiten) en de
faalketen (vertraagd antwoord, API-fout, ongeldig antwoord en verlopen sessie)
doorlopen. Twee punten hersteld: bestaande tabeloverloop op telefoonbreedte en
aansluiting van het lezerscenario op de bestaande ene smoketest (Compleet/Consistent).
Controllerlevensduur, gedeelde client, componentidentiteit bij polling,
veilig tekstgebruik en de volledige wijzigingsdiff nagelezen; geen resterende
codebevindingen. Geen voorbereidingen voor zoeken, PDF-inbedding of latere stappen.

Open: onafhankelijke review en de vijf acceptatiestappen met echte documenten door
Erwin na release. Niet uitgevoerd tegen zijn werkinstantie. Geen technische controle,
codebevinding of contractblokkade blijft open. Er is niet gepusht, gemerged of gedeployd.
