# Uitvoering F2.8 leesweergave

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
