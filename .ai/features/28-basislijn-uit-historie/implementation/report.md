# Bouwverslag — basislijn uit de historie

Het actuele [herstel van R1-F1 en R1-F2](repair-r1.md) staat apart beschreven.
Onderstaande uitvoeringsresultaten horen bij bouwstap #5141 en zijn in de herstelstap
niet opnieuw uitgevoerd.

## Gebouwd

| Vereiste | Wijziging en onderbouwing | Toegevoegde gedragstest (niet uitgevoerd) |
|---|---|---|
| 1. Eén boekjaar en vijf verhoudingen | Analytics selecteert uitsluitend het laatste afgesloten snapshotboekjaar en de balans op dat jaareinde. Rente gebruikt bij oplossen de opgeloste runopening. Decimalprecisie is 34; ontbrekende begrippen, niet-positieve noemers en ongeldige uitkomsten krijgen een reden zonder afgeleide waarde. Geen terugval op kwartalen of oudere jaren. | `test_volledig_boekjaar_en_opgeloste_opening`, `test_niet_positief_resultaat_blijft_analistinvoer`, `test_geen_ongeldige_basis_of_terugval` in `test_basislijn.py`. |
| 2. Basislijn voor de agent | De eerste prompt toont waarden, regels, boekjaar en lacuneredenen. De aannamevorm laat de vijf jaarvelden en openingswerkkapitaal toe als weggelaten veld. De prompt vraagt reden en bron bij afwijkingen en noemt de uitzondering voor operationele leases. Eigen waarden blijven behouden, ook zonder reden. | `test_basislijn_van_eerste_analyse_naar_nieuwer_snapshot`; `test_alle_scenariojaren_en_eigen_waarden_zonder_reden`; provider/API-test met `eigen` en `operationeel`. |
| 3. Invullen en herkomst | De bestaande invoeroplosser vult alleen ontbrekende velden in alle scenariojaren. De herkomst bevat precies `bron: basislijn`, `boekjaar` en `regel`, zonder reden. Openingswerkkapitaal krijgt zekerheid `afgeleid`. Aannames blijven ongewijzigd opgeslagen, zodat weggelaten velden bij een nieuwe analyse opnieuw worden afgeleid. Herhaling blijft de opgeslagen opgeloste invoer gebruiken. | `test_basislijn_via_provider_api_en_opslag` doorloopt vier scenario's met elk vijf jaren, PostgreSQL-opslag, detail-API en herhaling; de test met een nieuwer snapshot gebruikt 2026 naast 2025 en controleert beide runs opnieuw. |
| 4. Analyse toont afwijkingsredenen | Alleen de leesprojectie van Analyse onderdrukt redenen bij waarden die gelijk zijn aan de opgeslagen basislijn. Een expliciete afwijkingsreden blijft zichtbaar. Openingsherkomst toont kort het afleidingsboekjaar; formules blijven in de opgeslagen herkomst. Rapportcode en rapportprojectie zijn niet gewijzigd. | De provider/API-test met `eigen` levert zowel een gelijke waarde met reden als een afwijking met bronreden, en verwacht alleen die afwijkingsreden in de betreffende jaarvelden. |
| Ketenregistratie | `28-basislijn-uit-historie` staat bij `eersteanalyse` in `scripts/verify-ahold-keten-live.sh`. | Shellsyntax gecontroleerd; de keten zelf niet uitgevoerd. |

De implementatie gebruikt de bestaande runopslag, snapshotcontracten en transactie-eigenaar.
De publieke runingang exporteert de pure basislijnafleiding voor de prompt. Rekenregels,
rekenversie, migraties en bestaande opgeslagen runs zijn niet aangepast. Er is geen nieuwe
zoekbeurt, herstelvorm of verplichte AI-beurt toegevoegd.

## Uitgevoerd

Dependencies geïnstalleerd met `uv sync --locked` en `pnpm install --frozen-lockfile`
(beide exit 0); lockfiles zijn niet gewijzigd. De volgende controles zijn daadwerkelijk
uitgevoerd, alle met exit 0. Pythoncommando's draaien vanuit `backend`, frontendcommando's
vanuit `frontend`, de overige vanuit de worktree-root.

| Commando | Waargenomen resultaat | Log onder `artifacts/basislijn-28/` |
|---|---|---|
| `uv run --locked ruff check` op de negen gewijzigde Pythonbestanden hieronder | `All checks passed!` | `ruff.log` |
| `uv run --locked ruff format --check` op dezelfde negen bestanden | `9 files already formatted` | `format.log` |
| `uv run --locked mypy` | `Success: no issues found in 216 source files` | `mypy.log` |
| `uv run --locked lint-imports` | `Contracts: 15 kept, 0 broken` | `importgrenzen.log` |
| `pnpm exec tsc --noEmit` | Geen meldingen | `tsc.log` |
| `pnpm exec eslint src/components/security-analyses.tsx` | Geen meldingen | `eslint.log` |
| `sh scripts/api-types.sh --check` | API-typen actueel | `api-types.log` |
| `sh scripts/verify-select.sh --check` | Koppeling volledig: 9 verify-scripts | `verify-koppeling.log` |
| `sh -n scripts/verify-ahold-keten-live.sh` | Geen syntaxfouten | `shellsyntax.log` |

Eerdere lintmeldingen over vertakkingen, testlengte en tuple-opbouw en een testtypeconflict
zijn hersteld vóór deze groene eindcontroles.

`git diff --check` gaf exit 0. De SHA-256 van `spec.md` is ongewijzigd:
`827a7f8a4aac0d35bce1b4335b4c481a257e7e2ca0706b9b4cef2614e9f14e3e`.

## Geraakte bestanden

- `backend/src/aimm/analytics/basislijn.py` — pure afleiding met lacuneredenen.
- `backend/src/aimm/analytics/_run_input.py` — invullen na oplossen van de opening.
- `backend/src/aimm/analytics/runs.py` — publieke export voor de prompt.
- `backend/src/aimm/analytics/broncontrole.py` — zekerheid van afgeleid werkkapitaal.
- `backend/src/aimm/application/eerste_analyse_prompt.py` — basislijn en optionele velden.
- `backend/src/aimm/application/analysis_read.py` — redenen bij afwijkingen.
- `backend/tests/test_basislijn.py` — rekenregels, bronselectie, domeinen en eigen waarden.
- `backend/tests/test_eerste_analyse.py` — testprovider en nieuwe analyse op nieuwer boekjaar.
- `backend/tests/test_eerste_analyse_integration.py` — API, opslag, broncontrole en herhaling.
- `frontend/src/components/security-analyses.tsx` — korte herkomstweergave.
- `scripts/verify-ahold-keten-live.sh` — registratie bij `eersteanalyse`.
- Dit verslag, `design.md` in het featuredossier en de voortgangsregel in `project/aimm_todo.md`.

## Nog onbewezen

Volgens de Build-opdracht zijn geen tests uitgevoerd. `sh scripts/check.sh`, pytest,
de integratiesuite en de live-keten zijn niet gedraaid; hun resultaat is onbekend.
De toegevoegde tests bevatten de uitvoerbare bewijslast, maar hun slagen is nog geen waarneming.
Ook de uiteindelijke browserweergave is niet uitgevoerd.
