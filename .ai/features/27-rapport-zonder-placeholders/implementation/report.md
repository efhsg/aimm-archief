# Bouwverslag — Rapport zonder placeholders

De bestaande rapportketen toont ontbrekende inhoud als gewone zinnen met een oorzaak.
De kaarten, pagina's en huisstijl blijven behouden. De spec en het design zijn niet gewijzigd.

## Resultaat en bewijs

| Vereiste | Wijziging en waargenomen bewijs |
|---|---|
| 1. Gewone taal | `ontbreekt()` geeft een zin met onderdeel en reden. Kwaliteit, Kans en Risico tonen bij ontbrekende onderbouwing ‘Nog geen oordeel’ met een reden eronder. P. 4 heet dan ‘Het bedrijf’. Een ontbrekende aanbeveling en een aanbeveling zonder onderbouwing krijgen hun eigen oorzaak. De bestaande PDF-test controleert de ontbrekende tekst, titel en redenen. |
| 2. Geen leeg vlak | Lege grafiekvakken gebruiken hun gemeten teksthoogte. Op p. 1 schuiven uitkeringen en scenario's door; op p. 2 de volgtabel; op p. 3 de bewijskaart. Lege bedrijfskaarten krimpen; een lege kasbrugtoets volgt de hoogte van de kasbuffer. De PDF-posities van dezelfde Ahold-invoer vóór/na tonen: ‘Terug’ op p. 1 van 385,74 naar 341,96 pt, ‘volgen?’ op p. 2 van 676,27 naar 577,61 pt, ‘Waarom’ op p. 3 van 556,88 naar 346,88 pt. |
| 3. Hele zinnen | De voorbehouden krijgen de ruimte die na bronnen, begrippen en voetregel overblijft. Korte rijen geven ruimte aan langere. Overlopend proza eindigt op een volledige zin met een ellips. Korte as- en waardelabels behouden hele woorden. De bestaande proef met acht voorbehouden is verlengd: alle acht teksten staan volledig op p. 5. Met de oorspronkelijke productcode ontbreken alle acht slotzinnen; met deze wijziging zijn alle acht aanwezig. |
| 4. Passende kolomkop | De kop krijgt twee regels; de eerste tabelrij begint lager. `pdftotext -bbox` plaatst ‘Modelzone dan’ binnen x=499–549 pt, met onderkant 261,17 pt boven de eerste scheidingslijn op y=266 pt. |
| 5. Rapport van opgeslagen run | De rapport-use-case leest de opgeslagen Ahold-proefvariant via de bestaande interfaces. Opnieuw rapporteren geeft identieke PDF-bytes; invoer en uitvoer blijven gelijk. Herhaling geeft nul analyseverschillen. Het historische opgeslagen Ahold-v6-record levert ook een PDF. |

## Uitvoering

De bijgewerkte stap `tekstruimte` noemt `27-rapport-zonder-placeholders`. Het nieuwe
proefinvoerfragment maakt via de bestaande variantroute een run zonder aanbeveling of
verkoopmaatstaf, zonder historische/modelkasbasis en met acht lange voorbehouden.
Het start geen aanbevelingsopdracht en schrijft de runlink via de bestaande logfunctie.

Datzelfde fragment is lokaal uitgevoerd op de bestaande Ahold-replay #4635. De variant
is bewaard in de geheugenopslag van die replay en door de echte rapport-use-case gelezen:
zes pagina's, alle acht voorbehouden volledig op p. 5 en broncontrole op p. 6. Een
netwerkverbinding vanuit Python was tijdens rapportgeneratie verboden. Dit is bewijs met
vaste invoer en gesimuleerde opslag/provider; het is geen uitvoering op run `74e843ff` of
een PostgreSQL-proef. De lokale bronselectie is niet gewijzigd; alleen de aanwezigheid
van een aanbeveling wordt aanvullend doorgegeven om de juiste reden te tonen.

Daarnaast zijn het bestaande historische Ahold-v6-record en een gevuld rapport met zes
onderbouwingsvelden van elk 300 tekens gerenderd en als tekst gelezen.

| Controle | Commando en resultaat |
|---|---|
| Bestaande rapporttests | `PATH="$PWD/artifacts/27-rapport-zonder-placeholders/bin:$PATH" uv run --locked --project backend pytest backend/tests/test_rapport.py -q --basetemp=artifacts/27-rapport-zonder-placeholders/pdf-tests`: **12 geslaagd**, exit 0. De lokale `pdftotext`-doorgever gebruikt uitsluitend een losse container met de bestaande backendimage, zonder database of stack. |
| Ahold, historisch record en gevuld rapport | `PYTHONPATH=backend/tests uv run --locked --project backend python artifacts/27-rapport-zonder-placeholders/bewijs.py`: **geslaagd**, exit 0. |
| PDF-posities en volledige voorbehouden | `uv run --locked --project backend python artifacts/27-rapport-zonder-placeholders/posities.py`: **geslaagd**, exit 0. |
| Onderscheid met oorspronkelijke code | De bijgewerkte bestaande voorbehouden-test met `PYTHONPATH` naar de oorspronkelijke productcode: **verwacht gefaald**, exit 1, op de aanwezige placeholder. De vóór-PDF toont bovendien de acht afgebroken voorbehouden. |
| Ruff | Vanuit `backend`: `uv run --locked ruff check` en `ruff format --check` op de gewijzigde Pythonbestanden: **geslaagd**, exit 0. |
| Typen en modulegrenzen | Vanuit `backend`: `uv run --locked mypy`: **214 bestanden zonder fouten**; `uv run --locked lint-imports`: **15 contracten behouden**. Beide exit 0. |
| Script en diff | `sh -n scripts/verify-ahold-keten-live.sh`, `sh scripts/verify-select.sh --check` en `git diff --check`: **geslaagd**, exit 0. |

Logs en PDF's staan in `artifacts/27-rapport-zonder-placeholders/`: `pytest.log`,
`keten.log`, `posities.log`, `voor-herstel.log`, `ruff.log`, `format.log`, `mypy.log`,
`imports.log`, `ahold-rapport.pdf`, `ahold-v6.pdf`, `gevuld.pdf` en de bijbehorende tekst.
Er zijn geen nieuwe testfuncties toegevoegd.

## Gewijzigde bestanden

- `backend/src/aimm/application/rapport_schema.py`: teksten, neutrale koppen en oorzaken.
- `backend/src/aimm/application/rapport.py`: aanwezigheid van de gelezen aanbeveling doorgeven.
- `backend/src/aimm/report/cover.py`, `price_quality.py`, `valuation.py`, `company.py`: hoogte en plaatsing bij ontbrekende inhoud.
- `backend/src/aimm/report/canvas.py`, `audit.py`: zinsgrenzen en ruimte voor voorbehouden.
- `backend/src/aimm/report/source_check.py`: ruimte voor kolomkoppen.
- `backend/tests/test_rapport.py`: bestaande proeven aanpassen en de acht voorbehouden verlengen.
- `scripts/verify-ahold-keten-live.sh`: registratie, bestaande tekstverwachtingen en vaste proefvariant.
- Dit verslag en de voortgangsregel in `project/aimm_todo.md`.

## Open controles en documentatie

De volledige `sh scripts/check.sh`, integratiesuite en live-ketenproef zijn niet lokaal
uitgevoerd; de lusopdracht laat die volledige uitvoeringen aan de server. De gerichte
rapporttests en bestandscontroles hierboven zijn wel uitgevoerd.

`project/aimm_development_standards.md` bestaat niet in deze worktree. De coderegels uit
`.claude/rules/coding-standards.md` en de rapportmodulebeschrijving in `ARCHITECTURE.md`
zijn gevolgd. Spec-SHA-256: `62e3429015450d259b6eb3668c59b0fd4e9244e602b413f9091ec836db122515`.
