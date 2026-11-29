# Herstelverslag documenten-actueel — R2-F1 en R2-F2

Deze stap werkte tegen de vastgezette spec
`c5669c2c1f1df3bff253f6412a20bbc2ce726016c6aabbdf5e9d2596166d0f7d`.
De spec is ongewijzigd. R2-F2 heeft uitvoeringsbewijs; R2-F1 blijft open door
tegenstrijdige eisen in de spec.

## Regel, wijziging en bewijs

| Bevinding | Geschonden regel | Werk en waarneming van deze stap |
|---|---|---|
| R2-F1 | Resultaat 3 vereist dat de aanbevelingsopdracht `Evidence.document_actualiteit` gebruikt. | De bestaande CLI en `application/analysis_decisions.py::aanbeveling_vastleggen` onderzocht: ze lezen en bewaren aangeleverd advies en citaten. De aansluiting ontbreekt. Die consument wijzigen valt buiten de eis dat alleen Evidence en de bestaande zoekrun veranderen. Geen codewijziging of test die deze eis als vervuld voorstelt. |
| R2-F2 | De meetbare keteneis verlangt op 28 november 2026 een toegevoegd document voor ieder ontbrekend label en vervolgens `actueel` met 2026-Q3. | De gedeelde zoekinstructie zoekt nu expliciet per gevraagde periode, met uitgeschreven kwartaalnamen en actuele publicaties. Als resultaten alleen een pagina met downloads noemen, zoekt dezelfde tool binnen het uitgeversdomein naar documenttitel en PDF. De uiteindelijke live-keten voegde 2026-Q1, Q2 en Q3 toe en gaf daarna `actueel` met 2026-Q3. De uitgelezen eerste pagina's noemen de juiste onderneming en kwartalen. |
| Betrokken grensdekking (ook R2-F3) | De afgeleide Q3-periode wordt vanaf einde + 60 dagen verwacht; de proefdatum is 28 november. | De bestaande integratietest gebruikt nu dezelfde 2025-kwartaalgrenzen als de herstelde Ahold-basis: 30 maart, 29 juni, 28 september en 28 december. Hij toetst op 25 november alleen ontbrekend Q1/Q2, vanaf 26 november ook Q3, zoekt op 28 november en bewijst daarna `actueel` met Q3. Alle 9 tests in het integratiebestand slagen. |

De zoekinstructie geldt voor iedere onderneming en gevraagde periode. Er zijn geen
Ahold-URL's toegevoegd aan productcode, geen extra bronnen of routes, en geen
validaties of toegangseisen versoepeld. De kandidaatgrens en de bestaande
zoekvolgorde blijven intact.

## Bestanden

- `backend/src/aimm/evidence/adapters/report_prompt.py`: de gedeelde zoekinstructie.
- `backend/tests/test_rapporten_zoeken_integration.py`: bestaande ketentest met
  de herstelde grenzen, de 60-dagengrens en zoeken op 28 november.
- `project/aimm_todo.md`: één open voortgangsregel met verwijzing naar dit verslag.
- Dit verslag: werk, bewijs en resterende beperking van deze stap.

## Uitvoering

| Commando (vanuit de worktree-root tenzij anders vermeld) | Resultaat | Log |
|---|---|---|
| In `backend`: `uv run --locked pytest -q tests/test_rapporten_zoeken.py tests/test_actualiteit_proeftoegang.py` | Exit 0; 18 geslaagd met de uiteindelijke zoekinstructie. | `artifacts/documenten-r2-gericht.log` |
| `docker compose build test` | Exit 0. | `artifacts/documenten-r2-testbuild.log` |
| `docker compose run --rm test pytest -q tests/test_rapporten_zoeken_integration.py` | Exit 0; 9 geslaagd, inclusief bekende URL zonder nieuwe ophaling en de gecorrigeerde actualiteitsketen. | `artifacts/documenten-r2-integratie.log` |
| In `backend`: `uv run --locked ruff check src/aimm/evidence/adapters/report_prompt.py tests/test_rapporten_zoeken_integration.py` en dezelfde paden met `ruff format --check` | Exit 0 voor beide; de laatste verfijning van de zoektekst is ook afzonderlijk gecontroleerd. | Terminal |
| In `backend`: `uv run --locked mypy src/aimm/evidence/adapters/report_prompt.py tests/test_rapporten_zoeken_integration.py` | Exit 0; geen typefouten. Daarna veranderde uitsluitend zoektekst en administratie. | `artifacts/documenten-r2-mypy.log` |
| `sh scripts/verify-select.sh` | Exit 0; selecteert laag 1, integratiesuite en `verify-f2.6` voor het totale verschil met main. Laag 1 en de volledige integratiesuite zijn niet door deze stap gedraaid; die zijn servercontroles in de lus. | `artifacts/documenten-r2-selectie.log` |
| `sh scripts/verify-f2.6.sh` | Exit 0. Hierna veranderde alleen de zoektekst en administratie. | `artifacts/verify-f2.6-20261129T191023Z.log` |
| `PROMPTMANAGER_TASK_PATH=.ai/features/documenten-actueel sh scripts/verify-ahold-keten-live.sh --acceptatie` op `6d63c3b` | Exit 1; de eerste zoektekst leverde nog geen Q3-kandidaat. De verplichte controle bleef actief en stopte de proef. | `artifacts/verify-ahold-keten-live-20261129T191004Z.log` |
| Hetzelfde commando op `33981ab` met de uiteindelijke zoektekst | Exit 0; volledige keten van vaste 2025-voorgangers via ontbrekend Q1/Q2/Q3 naar drie toegevoegde 2026-documenten en `actueel` met Q3. Kalender bleef gelijk. Alleen het zoekproces kreeg AI-zoektoegang; EODHD was daarbij afwezig. | `artifacts/verify-ahold-keten-live-20261129T191433Z.log` |
| Python-controle van alle lokale links in verslag en todo | Exit 1 op de bestaande todo-link naar `../.ai/features/herstel-oudere-dump/spec.md`; niet gewijzigd binnen deze opdracht. | Terminal |
| `git diff --check`, `sha256sum .ai/features/documenten-actueel/spec.md` en gerichte Python-controle op Markdown-afbakening en links van deze wijziging | Exit 0; spec-hash gelijk aan de vastgezette hash, links van deze wijziging bestaan. | Terminal |

De laatste live-proef bouwde de basis koud op doordat de Evidence-wijziging de
momentopnamesleutel wijzigt. De basis had vijf Q4-documenten en geen 2026-documenten.
Na de basisimport is de leverancierstoegang gesloten. De actualiteitsstap duurde
53,6 seconden, de volledige scriptuitvoering 186,0 seconden.

De opgeslagen kandidaten voor 2026-Q1/Q2/Q3 hebben elk uitkomst `toegevoegd` en een
document-ID. De Q3-kandidaat verwijst naar
`https://media.aholddelhaize.com/media/voehurnq/ahold-delhaize-q3-2026-interim-report.pdf`;
de uitgelezen tekst noemt `Q3 2026 Report` en uitgifte op 4 november 2026.
Het eindresultaat verwijst naar dat document, met periode-einde 27 september 2026.
Het log bevat ook de uitgelezen teksten van Q1 en Q2.

## Open specprobleem

R2-F1 kan niet binnen beide huidige eisen worden uitgevoerd. De Supervisor moet
vastleggen welke aanbevelingsconsument de actualiteit gebruikt en de toegestane
wijzigingsgrens daarvoor verruimen, of de aansluiting apart specificeren. Het
opstellen van aanbevelingen staat bovendien expliciet buiten deze opdracht.
Deze stap heeft de spec en de aanbevelingscode daarom niet veranderd.

Het geslaagde live-bewijs toont één echte zoekbeurt met de uiteindelijke instructie;
de modeluitkomst blijft afhankelijk van de zoekprovider. De eerste mislukte proef
blijft als bewijs bewaard en is niet als geslaagd gerapporteerd.
