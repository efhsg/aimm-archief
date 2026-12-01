# Bouwverslag — Marktgegevens aanvullen

Gebouwd voor run 275, uitsluitend voor [de vastgezette spec](../spec.md).
De SHA-256 van de spec bleef
`1f52de2e5f86766608862b7e3fcb69426f7b2a07b7d639a5e048a3ff841430d3`.
De code staat in commit `797f5df3ad36a8bd3b6aed53d445b447a0d895cf`.

## Resultaat en bewijs per requirement

| Requirement | Wat deze stap bouwde | Uitgevoerd bewijs |
|---|---|---|
| 1. Toetsen | Evidence geeft ontbrekende catalogusbegrippen terug via dezelfde `_market_values` als het snapshot. Application bepaalt de notering op de startsnapshotpeildatum en weigert een ontbrekende of onduidelijke slotkoersnotering vóór zoeken. | `test_alleen_ontbrekende_begrippen_en_analyse_met_herselectie`: drie lokale valutawaarden, alleen belastingtarief en sectorbèta gevraagd. `test_zonder_eenduidige_notering_geen_zoekbeurt`: nul zoek- en analysebeurten. De PostgreSQL-proef met `lokaal=True` gebruikt drie valutawaarden uit een ander dossier. De bestaande eerste-analyseproeven behouden hun startsnapshot bij volledige lokale dekking. |
| 2. Zoeken | Een aparte JSON-lezer gebruikt de bestaande provideruitvoering met uitsluitend de providerzoektool. De prompt bevat catalogusomschrijving, MVP-definitie, eenheid, valuta of lokaal opgeslagen vestigingsland, bedrijfscontext en uiterste publicatiedag P. De gewone analyselezer houdt zijn uitvoering zonder tools. | `test_zoek_json_gebruikt_alleen_providerzoektool`: providerzoeken toegestaan, lokale toolaanroep geweigerd. De normale aanvullingstest controleert de gevraagde begrippen en het vestigingsland. De bestaande providerproeven in `test_rapporten_zoeken.py` en `test_documentcijfers.py` slagen mee. |
| 3. Bewijzen en vastleggen | Ophalen via `add_document_from_url` met brontype `statistiek`, vervolgens de bestaande extractie uitvoeren en de eerste passage met het letterlijke brongetal kiezen. Vastleggen gebruikt `record_observation`, nu met een optionele peildatum voor de notering. Hooguit drie zoekbeurten, telkens alleen voor wat lokaal nog ontbreekt. | De PostgreSQL-proef bewaart opgehaalde HTML-documenten, URL-herkomst, extracties en waarnemingen met vindplaats. `test_weigering_per_begrip_geen_waarneming_of_analyse` toetst ontbrekend getal, publicatie na P, bronfout en extractiefout: geen waarneming of analysebeurt. `test_herstel_vraagt_alleen_wat_na_eerdere_poging_ontbreekt` bewijst gedeeltelijke opslag, beperkte herhaalvragen en hergebruik bij een volgende opdracht. |
| 4. Nieuw snapshot | Na opslag volgt de gewone `make_snapshot` op P. De opdracht bewaart het nieuwe snapshot-ID en de analyse gebruikt dat snapshot. Ook bedrijfswaarden worden opnieuw geselecteerd. | `test_eerste_analyse_haalt_bewijs_en_herselecteert`: vijf marktwaarden in het runsnapshot, belastingtarief exact `0.258`, gewijzigde lokale omzet van `1000` naar `92352000000` opgenomen, oud snapshot ongewijzigd en opgeslagen run herhaalbaar. De proef gebruikt vier vijfjaarsscenario's met 881 miljoen aandelen. |
| 5. Melden | Tijdens het aanvullen bewaart Application status `bezig` met reden `Marktgegevens aanvullen`; Analyse toont die reden naast de status. Resterende lacunes geven `mislukt`, catalogusnamen en de laatste weigering vóór een analysebeurt. | De testprovider controleert de opgeslagen voortgang tijdens de zoekbeurt. De faalproeven controleren prefix `Marktgegevens ontbreken: `, begripsnaam, laatste weigering en nul analysebeurten. TypeScript, ESLint en de webbuild slagen. Geen browserbeoordeling van deze voortgangsweergave uitgevoerd. |

Alle AI-beurten en het ophalen en uitlezen van bestanden gebeuren buiten de dossiertransactie.
De unittests controleren dat bij de provider en de document-/extractiegrens. Opslag gebruikt
de bestaande use-cases en modulecontracten; de importgrenzencontrole houdt alle 15 contracten.
Er is geen nieuwe route, tabel of migratie. Analytics en de bestaande
`scripts/marktbegrippen-proef.py` zijn ongewijzigd.

## Aangepaste bestanden

- `backend/src/aimm/application/marktgegevens.py`: coördinatie van zoeken, bewijs, herhalen en herselectie.
- `backend/src/aimm/application/eerste_analyse.py`: aanvullen vóór de analysebeurt.
- `backend/src/aimm/application/bootstrap.py`: samenstelling van de marktzoeker en bestaande documentpoorten.
- `backend/src/aimm/application/http.py`: bestaande achtergrondopdracht krijgt die afhankelijkheden.
- `backend/src/aimm/application/adapters/eerste_analyses.py`: nieuw snapshot-ID met de opdracht bewaren.
- `backend/src/aimm/application/use_cases.py`: optionele peildatum bij waarnemingen.
- `backend/src/aimm/evidence/api.py`: publieke lokale marktselectie, bedrijfscontext en eerste getalpassage.
- `backend/src/aimm/evidence/adapters/codex.py` en `claude.py`: JSON-zoeklezers op de bestaande CLI-uitvoering.
- `frontend/src/components/security-analyses.tsx`: voortgangsreden tonen.
- `backend/tests/test_marktgegevens.py` en `test_marktgegevens_integration.py`: gericht gedragsbewijs.
- `backend/tests/test_eerste_analyse.py` en `test_eerste_analyse_integration.py`: bestaande scenario's voorzien van hun volledige lokale marktdekking, met dezelfde verwachte analyse-uitkomsten.
- `scripts/verify-ahold-keten-live.sh` en `scripts/marktaanvulling-proef.py`: stap `marktaanvulling` voor opdrachtmap `05-marktgegevens-aanvullen`, rechtstreeks na de basis. De stap herstelt alleen de AI-login, houdt EODHD afgesloten, start en volgt de eerste analyse en controleert vijf opgehaalde bewijsbronnen. De waarden en URL's gaan naar `artifacts/acceptatie/marktaanvulling-waarden.log`. Deze alternatieve start wordt uitsluitend via de opdrachtselectie geactiveerd; de bestaande algemene keten houdt haar aangeleverde marktwaarden.

Frontendtypen zijn opnieuw uit OpenAPI gegenereerd. Dat gaf geen inhoudelijke diff;
de bestaande API-vorm blijft gelijk. Het voortgangsbericht gebruikt het bestaande redenveld.

## Uitgevoerde controles

Commando's zijn vanuit de worktreeroot uitgevoerd, tenzij hieronder `cd backend` of
`cd frontend` staat. Logs staan onder `artifacts/` en blijven buiten Git.

| Controle | Uitkomst | Log |
|---|---|---|
| `cd backend && uv run --locked pytest -q tests/test_marktgegevens.py tests/test_eerste_analyse.py tests/test_market.py tests/test_marktinvoer.py tests/test_rapporten_zoeken.py tests/test_documentcijfers.py` | Exit 0; 63 geslaagd. | `artifacts/marktgegevens-unit.log` |
| `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_marktgegevens_integration.py tests/test_eerste_analyse_integration.py` | Exit 0; 18 geslaagd, inclusief bestaande Ahold-replays en herstel/opslagfoutproeven. Twee bestaande SQLAlchemy-deprecatiewaarschuwingen. | `artifacts/marktgegevens-integratie.log` |
| `cd backend && uv run --locked ruff format --check` en `uv run --locked ruff check`, beide met de onderstaande 14 bestandspaden | Exit 0. Ook de nieuwe Python-proef is gecontroleerd. | `artifacts/marktgegevens-statisch.log` |
| `cd backend && uv run --locked mypy` | Exit 0; 207 bestanden. | `artifacts/marktgegevens-statisch.log` |
| `cd backend && uv run --locked lint-imports` | Exit 0; 15 contracten behouden. | `artifacts/marktgegevens-statisch.log` |
| `cd frontend && pnpm exec tsc --noEmit && pnpm exec eslint src/components/security-analyses.tsx` | Exit 0. | `artifacts/marktgegevens-frontend.log` (geen foutuitvoer) |
| `sh scripts/api-types.sh` en `sh scripts/api-types.sh --check` | Beide exit 0; gegenereerde typen actueel, zonder contractdiff. | `artifacts/marktgegevens-api-types.log`, `artifacts/marktgegevens-api-drift.log` |
| `sh scripts/verify-f2.6.sh` | Exit 0. Vier datasets geïmporteerd via de CLI; daarna lezen met geblokkeerde nepleverancier en gelijkblijvende requestteller. Geen sleutel in logs, webbuild, database of API-omgeving. Wegwerpproject opgeruimd. | `artifacts/verify-f2.6-20261201T232527Z.log` |
| `sh -n scripts/verify-ahold-keten-live.sh`, `backend/.venv/bin/python -m py_compile scripts/marktaanvulling-proef.py`, `git diff --check`, spec-hashcontrole | Exit 0; oorspronkelijke spec-hash behouden. | `artifacts/marktgegevens-scripts.log` (spec-hash) |

De bestandargumenten voor beide Ruff-controles, relatief aan `backend/`:

```text
src/aimm/application/marktgegevens.py
src/aimm/application/bootstrap.py
src/aimm/application/eerste_analyse.py
src/aimm/application/http.py
src/aimm/application/use_cases.py
src/aimm/application/adapters/eerste_analyses.py
src/aimm/evidence/api.py
src/aimm/evidence/adapters/codex.py
src/aimm/evidence/adapters/claude.py
tests/test_marktgegevens.py
tests/test_marktgegevens_integration.py
tests/test_eerste_analyse.py
tests/test_eerste_analyse_integration.py
../scripts/marktaanvulling-proef.py
```

## Nog niet uitgevoerd en bronbeperking

- `sh scripts/check.sh` als volledige run en de volledige integratiesuite zijn aan de server gelaten, volgens de Build-instructie. Bovenstaand gericht bewijs is zelf uitgevoerd.
- De live Ahold-bronnenproef `sh scripts/verify-ahold-keten-live.sh --acceptatie` is hier niet uitgevoerd. Daardoor zijn de vijf actuele openbare bronuitkomsten en het belastingtarief uit de genoemde ministeriële publicatie nog niet met live uitvoering aangetoond. De PostgreSQL-proeven gebruiken synthetische bronnen en controleren `0.258` exact.
- `project/aimm_development_standards.md` uit de roltekst ontbreekt in deze worktree. Gevolgd zijn `CLAUDE.md`, alle `.claude/rules/`, de projectconfiguratie en de modulebeschrijvingen in `ARCHITECTURE.md`.
