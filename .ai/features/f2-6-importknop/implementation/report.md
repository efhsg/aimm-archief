# Bouwverslag F2.6 importknop

Deze stap bouwde de dossierimport en expliciete kalenderbevestiging uit de vastgelegde
spec (SHA-256 `03e384fa0787effb1bfce91a3c7160fc0be4f37eb08a590a38a681e050e232b2`).

## Wijzigingen

- Application: geïnjecteerde EODHD-importadapter, twee bodyloze importroutes, lokaal
  rapportageoverzicht en GET/POST voor de boekjaarkalender. De importregels en
  transacties blijven de bestaande use-cases van de CLI gebruiken.
- Evidence: laatste rapportagepogingen naast de geldige selectie; werkelijk opgeslagen
  waarnemingsbereik; voorstelbevestiging en idempotentie onder de bestaande kalenderlock.
  Geen migratie of nieuwe statusopslag.
- Frontend: vijfdelige importreeks, afzonderlijke imports, blokkades, voortgang, gericht
  herstel, stoppen bij 401/404/409 en onzekere afloop, eerst lokaal herlezen.
  Time-outs 120/600 seconden en rewrite-time-out 660 seconden. Bevestiging krijgt lokale
  jaarvoorstellen, een expliciet label en herladen na import of bevestiging.
- Verificatie: HTTP-integratietests en uitbreiding van bestaande toegangscontroles.
  Het live-script gebruikt browser-state en de e2e-image voor identiteit, import,
  kalender en foutscenario's. Alleen zijn geïsoleerde droge API-proces injecteert
  bestaande ESEF-fixtures via Runtime. Quotum, requesttellingen, toestanden en screenshots
  worden afzonderlijk bewaard.
- README, ARCHITECTURE, compose-toelichting en verifieerselectie bijgewerkt. Spec,
  beschermde scripts en todo niet gewijzigd. Het genoemde bestand
  `project/aimm_development_standards.md` bestaat niet; de actuele coderegels uit
  `.claude/rules/coding-standards.md` zijn gevolgd.

## Uitvoering

| Commando | Exit | Beslissend resultaat | Log |
|---|---:|---|---|
| `cd backend && uv run --locked pytest tests/test_http.py tests/test_evidence_normalization.py tests/test_esef_normalization.py -q` | 0 | 44 passed | `artifacts/import-unit.log` |
| `docker compose run --build --rm test uv run --locked pytest tests/test_import_http_integration.py tests/test_evidence_integration.py tests/test_esef_import_integration.py tests/test_kalender_integration.py -q` | 0 | 26 passed | `artifacts/import-integration.log` |
| `cd backend && uv run --locked mypy` | 0 | Success: no issues found in 98 source files | `artifacts/import-mypy.log` |
| `cd backend && uv run --locked ruff check src tests/test_import_http_integration.py tests/test_http.py` | 0 | All checks passed | `artifacts/import-ruff.log` |
| `cd backend && uv run --locked lint-imports` | 0 | Contracts: 10 kept, 0 broken | `artifacts/import-boundaries.log` |
| `cd frontend && pnpm exec tsc --noEmit` | 0 | Geen typefouten | `artifacts/import-tsc.log` |
| `cd frontend && pnpm exec eslint .` | 0 | Geen meldingen | `artifacts/import-eslint.log` |
| `sh scripts/api-types.sh --check` | 0 | API-typen actueel | `artifacts/import-type-drift.log` |

De regressieproef vond dat bereikbepaling via volledige feiten oude schema's niet kon
lezen. Dit is opgelost met een gerichte opslagquery voor bestaande datumkolommen;
de bestaande migratieproef slaagt nu zonder aanpassing van haar verwachtingen.

## Open uitvoering

De server draait `sh scripts/check.sh` en de volledige integratiesuite volgens
`.claude/rules/testing.md`. Deze bouwstap draait die twee algemene opdrachten daarom
niet zelf. Het live-script en de eigenaardoorloop worden in deze bouwstap niet gestart.
Hun browser-, duur-, bron- en quotumuitkomsten zijn hier nog niet bewezen.

## Geselecteerde verifieerscripts en herstel tijdens deze stap

Op bronversie `8ee6951` zijn de geselecteerde scripts gelijktijdig uitgevoerd.

| Commando | Exit | Beslissend resultaat | Log |
|---|---:|---|---|
| `sh scripts/verify-deploy.sh` | 0 | Verificatie geslaagd, wegwerpproject opgeruimd | `artifacts/verify-deploy-20261113T005210Z.log` |
| `sh scripts/verify-backup.sh` | 0 | Verificatie geslaagd, wegwerpproject opgeruimd | `artifacts/verify-backup-20261113T005210Z.log` |
| `sh scripts/verify-f2.1.sh` | 0 | F2.1 VERIFICATIE GESLAAGD | `artifacts/verify-f2.1-20261113T005210Z.log` |
| `sh scripts/verify-f2.6.sh` | 0 | Verificatie geslaagd, wegwerpproject opgeruimd | `artifacts/verify-f2.6-20261113T005210Z.log` |
| `sh scripts/verify-1b.sh` | 1 | Browser verwachtte de bestaande benoemde tabel met vijf kolommen en focusbaar schuifgebied | `artifacts/verify-1b-20261113T005210Z.log` |

De tabelstructuur en toegankelijke namen zijn hersteld. De bestaande browserfixtures
geven nu ook `import_available` terug. De toetsenbordcontrole doorloopt expliciet de
nieuwe controlelink en lokale statusknop voordat zij het schuifgebied controleert;
haar controles op vijf kolommen, focus, horizontaal scrollen en schermbreedte blijven staan.
De herstel-diff wordt geselecteerd vanaf `8ee6951` en gericht opnieuw gecontroleerd.

Zelfcontrole: regressie in oud-schema-lezen hersteld; bestaande rapportage-inhoud blijft
hetzelfde contract houden; toegankelijkheid van de tabel hersteld. De live-proef telt
alleen imports van leverancier `eodhd` voor het EODHD-budget en bevat een afzonderlijk
leeg registergeval zonder kalender of voorstellen. Syntaxcontroles van de browser- en
shellscripts en compilatie van het geïsoleerde fixturescript eindigden met exit 0.

De herhaalde `verify-f2.6.sh` op `7a6126f` eindigde met exit 0
(`artifacts/verify-f2.6-20261113T005839Z.log`, F2.6 VERIFICATIE GESLAAGD).
De gerichte browserproef op die versie eindigde met exit 1
(`artifacts/verify-browser-20261113T005839Z.log`): de gewijzigde algemene 503-vertaling
veranderde ook de bestaande databasefout in de documentlezer. Die vertaling is nu
uitsluitend voor importroutes aangepast; andere requests houden de bestaande melding.
Een onleesbaar import-503-antwoord blijft onzeker. De bestaande browserverwachting voor
de documentlezer is behouden. De browserproef wordt voor deze correctie opnieuw uitgevoerd.

De browserproef op `31f5123` eindigde met exit 0:
`sh scripts/verify-browser.sh`, `artifacts/verify-browser-20261113T010115Z.log`,
**BROWSER VERIFICATIE GESLAAGD**. Dit omvat de herstelde browserketen en de controles
op een onbereikbare API en database. De eerdere mislukte runs blijven hierboven vermeld.
De importsamenvatting noemt daarnaast expliciet de uitkomst van elk van de vijf onderdelen.


## Laatste uitvoering en resterende punten

- `sh scripts/verify-f2.6.sh` op `bceb5f3`: exit 0, **F2.6 VERIFICATIE GESLAAGD**;
  log `artifacts/verify-f2.6-20261113T010439Z.log`. Het wegwerpproject is opgeruimd.
- TypeScript en ESLint zijn na de laatste frontendwijziging opnieuw uitgevoerd met
  exit 0; logs `artifacts/import-tsc.log` en `artifacts/import-eslint.log`.
- Shell-/Node-syntaxcontrole en Python-compilatie van de proefscripts: exit 0;
  `artifacts/import-script-syntax.log` (geen foutuitvoer).
- De oorspronkelijke volledige `verify-1b.sh` is na herstel niet integraal herhaald;
  de betreffende browserketen is wel opnieuw volledig uitgevoerd met exit 0 via
  `verify-browser.sh`. De twee rode tussenresultaten zijn hierboven verklaard.
- De volledige servercontroles en de live-proef blijven open voor deze bouwstap.
  Er zijn geen echte leveranciersrequests gedaan. Looptijd, quotum en de volledige
  nieuwe import-/kalenderbrowserflow tegen echte bronnen zijn daarom nog niet bewezen.
- De geaccepteerde spec heeft nog dezelfde SHA-256. Beschermde paden en todo zijn
  ongewijzigd. Geen schemawijziging of nieuwe dependency.

## Gewijzigde bestanden

- `.ai/features/f2-6-importknop/implementation/report.md`
- `ARCHITECTURE.md`
- `README.md`
- `backend/src/aimm/application/bootstrap.py`
- `backend/src/aimm/application/config.py`
- `backend/src/aimm/application/http.py`
- `backend/src/aimm/application/use_cases.py`
- `backend/src/aimm/evidence/adapters/postgres.py`
- `backend/src/aimm/evidence/api.py`
- `backend/src/aimm/evidence/contracts.py`
- `backend/tests/test_http.py`
- `backend/tests/test_import_http_integration.py`
- `compose.yaml`
- `frontend/next.config.ts`
- `frontend/src/components/company-data.tsx`
- `frontend/src/components/fiscal-calendar.tsx`
- `frontend/src/components/reporting-identity.tsx`
- `frontend/src/components/security-confirmation.tsx`
- `frontend/src/components/security-dossier.tsx`
- `frontend/src/generated/api.ts`
- `frontend/src/generated/openapi.json`
- `frontend/src/lib/api-client.ts`
- `frontend/tests/document-reader.ts`
- `frontend/tests/notes-lock.ts`
- `scripts/browser-state.mjs`
- `scripts/eodhd-fake.mjs`
- `scripts/import-dossier.mjs`
- `scripts/import-fixture-api.py`
- `scripts/verify-f2.6-live.sh`
- `scripts/verify-select.sh`
