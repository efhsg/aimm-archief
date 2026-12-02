# Bouwverslag — Aanbeveling na de eerste analyse

## Gedrag en bewijs

| Eis | Wijziging en waargenomen bewijs |
|---|---|
| Eén aanbevelingsopdracht bij gereed, voor de laatste opgeslagen run | `eerste_analyse.uitvoer` gebruikt de bestaande `start_in_dossier` in dezelfde transactie als de status `gereed`. Tijdens herstel wordt niets gestart. Ook na ongeldig herstel krijgt de laatst opgeslagen run de opdracht. `test_aanbeveling_pas_bij_gereed_voor_laatste_run` toetst normaal gereed, een blijvend geblokkeerde modelzone, ongeldig herstel en mislukken zonder run. Elke AI-analysebeurt controleert dat nog geen aanbevelingsopdracht is gestart; de start controleert status, run-ID en transactie. |
| Geen opdracht zonder run | De foutafhandeling geeft zonder opgeslagen run `None` terug. De variant `zonder_run` controleert een mislukte eerste analyse, nul runs en nul aanbevelingsopdrachten. |
| Analyse toont voortgang en daarna advies of foutreden | De bestaande achtergrondtaak voert na de commit de teruggegeven aanbevelingsopdracht uit via `_aanbeveling_achtergrond`. `test_eerste_analyse_tot_aanbeveling_en_pdf` leest tijdens de adviesbeurt via HTTP een gereedgekomen eerste analyse en een aanbevelingsopdracht met status `bezig` en starttijd. Daarna leest hij kwaliteit, kans en risico bij succes, of `mislukt` met `Proeffout` en geen aanbeveling. De bestaande schermcode verwerkt deze velden al en kiest de knoptekst op basis van aanwezige aanbevelingen; frontendcode is niet gewijzigd. |
| Dezelfde aanbeveling in de PDF | De geslaagde ketenproef vraagt de PDF op voor de gekoppelde laatste run en leest de echte PDF met `pdftotext`. Pagina 1 bevat `ADVIES · O` en de onderbouwing; pagina 3 bevat beide argumenten uit kans en risico. Het rapportpad en de rapportopmaak zijn ongewijzigd. |
| Transactiegrenzen en bestaande gegevens behouden | Alleen de opdracht wordt binnen de afrondingstransactie aangemaakt. De uitvoering volgt daarna. De ketenproef leest de analyse tijdens de adviesbeurt, controleert het ongewijzigde snapshot, twee opgeslagen runs, geen opdracht voor de tussenrun en herhaling met nul verschillen. De bestaande aanbevelingsproef controleert behoud van advies en PDF na een mislukte herpoging; de bestaande nieuwe-analyseproef slaagt ook. |
| Registratie bij `eersteanalyse` | De stappentabel van `verify-ahold-keten-live.sh` noemt `25-aanbeveling-na-eerste-analyse` bij `eersteanalyse`. Shellsyntax en verify-koppeling zijn gecontroleerd. |

De zwaarste ketenproef gebruikt de bestaande opgeslagen Ahold-invoer en snapshotwaarden
uit replay #4635. Dividendcorrectie en bufferherstel doorlopen drie analysebeurten en
bewaren twee runs. Alleen de laatste krijgt één aanbevelingsbeurt. De bronpassage en
adviesuitvoer zijn testdata; dit bewijst geen inhoudelijk oordeel van een echte AI-provider
over bronnen uit 2026.

## Bestanden

- `backend/src/aimm/application/eerste_analyse.py`: bestaande aanbevelingsstart bij beide afrondingspaden; geeft de opdracht terug.
- `backend/src/aimm/application/http.py`: achtergrondkoppeling naar de bestaande aanbevelingsuitvoering.
- `backend/tests/test_eerste_analyse.py`: vier startvarianten en controle vóór iedere analysebeurt.
- `backend/tests/test_eerste_analyse_integration.py`: twee API-/opslag-/PDF-ketens; testschrijvers onderscheiden analyse en advies. De herstartdouble geeft expliciet `None` terug wanneer uitvoering wordt overgeslagen.
- `scripts/verify-ahold-keten-live.sh`: registratie bij `eersteanalyse`.
- `project/aimm_todo.md` en dit verslag: voortgang en uitvoeringsbewijs.

## Uitgevoerde controles

Logs staan onder [`artifacts/25-aanbeveling-na-eerste-analyse/`](../../../../artifacts/25-aanbeveling-na-eerste-analyse/).
Commando's zijn uitgevoerd vanuit de worktree-root, tenzij anders vermeld.

| Controle | Commando en resultaat | Log |
|---|---|---|
| Regressie vóór productwijziging | `uv run --locked --project backend pytest backend/tests/test_eerste_analyse.py -q -k aanbeveling_pas`: drie startvarianten falen omdat de opdracht ontbreekt; zonder-run slaagt. | `regressie.log` |
| Betrokken eenheidstests | `uv run --locked --project backend pytest backend/tests/test_eerste_analyse.py backend/tests/test_aanbevelingsopdracht.py backend/tests/test_nieuwe_analyse.py backend/tests/test_marktgegevens.py -q`: **69 geslaagd**, exit 0. | `unit.log` |
| API, PostgreSQL en PDF | `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_eerste_analyse_integration.py tests/test_aanbevelingsopdracht_integration.py tests/test_nieuwe_analyse_integration.py`: **17 geslaagd**, twee herstartgevallen falen door een `MagicMock` als teruggegeven opdracht, exit 1. De double is aangepast aan het gewijzigde retourcontract, zonder verwachtingen te verwijderen. | `integration.log` |
| Definitieve keten- en herstartproeven | `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_eerste_analyse_integration.py -k 'eerste_analyse_tot or onderbroken'`: **4 geslaagd**, exit 0. Samen met de vorige uitvoering zijn alle **19 verschillende integratiegevallen** geslaagd. | `integration-herstel.log` |
| Formatter, lint, typen | `uv run --locked --project backend ruff format --check`, `uv run --locked --project backend ruff check` en `uv run --locked --project backend mypy`, ieder op de vier hierboven genoemde Pythonbestanden: **exit 0**. | `format.log`, `lint.log`, `types.log` |
| Importgrenzen | Vanuit `backend`: `uv run --locked lint-imports`: **15 behouden, 0 gebroken**, exit 0. | `imports.log` |
| Shell, selectie, diff en spec | `sh -n scripts/verify-ahold-keten-live.sh`, `sh scripts/verify-select.sh --check`, `sh scripts/verify-select.sh`, `git diff --check` en `sha256sum .ai/features/25-aanbeveling-na-eerste-analyse/spec.md`: exit 0. Spec-SHA is ongewijzigd: `6ef9f53cba5d27adf9b5a2ccac8206afd37eac11b11f912c66ea4d03f270764d`. | `administratie.log` |

De eerste gerichte uitvoering had één onjuiste testverwachting: de eenvoudige unit-store
bewaart ook gelijke runs, zodat drie pogingen daar drie runs geven. De proef controleert
nu de laatste van die drie; de echte PostgreSQL-keten controleert twee verschillende runs.
De eerste bestandscontroles vonden importvolgorde, een subprocess-pad en een te breed
afgeleid type in de nieuwe proef. De definitieve bestandscontroles slagen.

## Resterend bewijs

`sh scripts/check.sh` en de volledige integratiesuite zijn niet lokaal uitgevoerd,
conform de bouwopdracht om volledige runs aan de server te laten. De live-keten en een
echte aanbevelingsbeurt met actuele bronnen zijn niet uitgevoerd. Browserweergave en
knopteksten zijn in deze stap alleen via het bestaande schermpad gelezen.

Het genoemde `project/aimm_development_standards.md` bestaat niet in deze worktree;
de coderegels uit `.claude/rules/` zijn gevolgd.
