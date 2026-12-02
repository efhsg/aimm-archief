# Bouwverslag — Marktgegevens bij importeren, herstel R1

R1-F1 t/m R1-F7 zijn hersteld. Productcode: `1e7004d`; de aangevulde browserproef:
`7306d59`. De geaccepteerde spec is niet gewijzigd: SHA-256
`3831a241390b8d938a00169b1d4a0de80f0d30529e33de6fd417369f799590f6`.

## Reparaties en gericht bewijs

| Bevinding / eis | Waarom de eis nu houdt | Uitgevoerd bewijs |
| --- | --- | --- |
| R1-F1 — pas tellen bij eindstatus (resultaat 2) | Na een geaccepteerde start blijft de verzamelactie dezelfde taak pollen. Een tijdelijke leesfout toont alleen een marktstatusfout en verhoogt de teller niet. Alleen een eindstatus voor het geaccepteerde taak-ID telt mee. | `scripts/invoerbehoud.mjs`: tijdelijke HTTP 503 tijdens de lopende taak, teller blijft 5 van 6, lezen herstelt terwijl de taak nog bezig is, daarna pas 6 van 6 bij `geslaagd`. |
| R1-F2 — geïsoleerde marktstatusfout (resultaat 2, invariant) | Een fout bij `GET /marktimports` maakt alleen de marktstand onbekend. De vijf andere importrijen blijven hun eigen gegevens gebruiken; hun rapport aan Inrichten en Te doen blijft beschikbaar. Onbevoegde toegang blijft de bestaande vergrendeling volgen. | Browserproef met uitsluitend marktstatus-503: Inrichten en Te doen houden exact hun inhoud en alle vijf individuele importknoppen zijn beschikbaar. |
| R1-F3 — bestaande importknoppen (invariant) | Een lopende servertaak blokkeert alleen de individuele marktknop. De overige knoppen volgen hun bestaande voorwaarden. De verzamelactie behoudt haar bestaande blokkade tijdens uitvoering. | Browserproef herlaadt tijdens `bezig` en toetst afzonderlijk de vijf bestaande knoppen. |
| R1-F4 — actuele dekking bij eindstatus (resultaat 2) | De use-case leest eerst de taak en daarna de dekking. Een terminale taak is pas opgeslagen nadat haar waarnemingen gecommit zijn; de daaropvolgende dekking ziet die waarnemingen. | `test_eindstatus_leest_dekking_na_taak` laat de laatste waarnemingen tijdens de taaklezing verschijnen en vereist `geslaagd` met vijf begrippen en vijf feiten. |
| R1-F5 — overlappende EUR-imports (resultaat 1) | Na de zoekbeurt wordt opnieuw gelezen wat ontbreekt. Vastleggen vergrendelt bovendien per begrip en geldigheid, voor EUR over dossiers heen, en controleert daaronder opnieuw of de waarneming nog ontbreekt. Het bestaande opname- en bewijsmechanisme blijft de enige route. Zoeken, bronophaling en extractie gebeuren buiten deze opslagtransactie. | `test_overlappende_eur_imports_behouden_eerste_erp[zoeken]`: twee EUR-dossiers, eerste ERP commit tijdens tweede zoekbeurt; tweede haalt geen bron meer op. `[vastleggen]`: bron is al opgehaald vóór de eerste commit; het latere voorstel legt geen tweede ERP vast en verdringt de eerste niet. Beide taken slagen. De unitomgeving controleert ook dat zoek-, ophaal- en extractiewerk buiten de transactie gebeurt. |
| R1-F6 — vrijdagkoers op zaterdag (resultaat 6) | Snapshotopbouw en het bewaren van de koersdag voor de warme basis gebruiken dezelfde publieke lokale Evidence-selectie. Hergebruik accepteert de werkelijke handelsdag in het inclusieve venster P−7 t/m P. Zonder bruikbare koers blijft de koude opbouw gelden. | `test_vrijdagkoers_bruikbaar_voor_zaterdagsnapshot`: echte PostgreSQL-koersimport op vrijdag, dezelfde koers in het zaterdagsnapshot, met vrijdag als brondatum; buiten het venster geen koers. `test_warme_basis_gebruikt_snapshotvenster` toetst vrijdag, de venstergrens, te oud, toekomst en ontbreken. De originele warm/koud-shellsectie is ook geïsoleerd uitgevoerd: vrijdag → warm, acht dagen oud → koud (`artifacts/r1-warme-basis.log`). |
| R1-F7 — Geldt voor op 375 px (resultaat 4) | De toepassingscel gebruikt het bestaande `data-label`-patroon van de gestapelde tabel. | Browserproef toetst de zichtbare ondernemingscel en op 375 px de CSS-labeltekst “Geldt voor”, op 375/1280 px in licht/donker zonder pagina-overloop. |
| Correctie #20 — passagekeuze (resultaat 1) | De al aanwezige keuze geeft de eerste passage met brongetal én opgegeven broncontext voorrang; zonder die context blijft de eerste passage met het getal gelden. De bestaande bewijscontrole blijft gelijk. | `test_passage_kiest_context_bij_herhaald_getal` toetst beide keuzes, inclusief een herhaalde passende passage. De bestaande integratieproef toetst daarnaast de sectorbètarij en belastingbron. |

## Gewijzigde bestanden

- `backend/src/aimm/application/marktgegevens.py`: volgorde status/dekking, herlezing na zoeken en bewaakte opslag.
- `backend/src/aimm/evidence/api.py`: publieke bewaakte marktimport en gedeelde slotkoersselectie.
- `backend/src/aimm/evidence/adapters/postgres.py`: transactiegebonden scopevergrendeling; geen commit of netwerk.
- `frontend/src/components/company-data.tsx`: geïsoleerde marktstatus, blijven pollen en individuele knopvoorwaarden.
- `frontend/src/components/security-snapshots.tsx`: mobiel toepassingslabel.
- `scripts/verify-ahold-keten-live.sh`: hergebruik volgens het snapshotvenster. Ook een al aanwezige lege `with`-regel in de actualiteitsproef verwijderd: die gaf een Python-syntaxfout en blokkeerde de bestaande keten.
- `scripts/invoerbehoud.mjs`: regressiebewijs voor status-503, teller, Inrichten, Te doen, knoppen en mobiel label.
- `backend/tests/test_marktgegevens.py`, `test_marktgegevens_integration.py`, `test_actualiteit_proeftoegang.py`: bovenstaande regressietoetsen. De actualiteitstest is afgebakend tot haar eigen shellfunctie.
- Dit bouwverslag. De todo verwijst al naar dit verslag; acceptatie staat nog open.

## Uitvoering

Onderstaande eindcontroles zijn nieuw uitgevoerd en eindigden met exitstatus 0.
De twee verify-scripts toetsten `7306d59` met een schone werkboom. De overige controles
toetsten dezelfde productcode; latere wijzigingen betroffen alleen de browserproef en dit verslag.

| Commando | Resultaat / log |
| --- | --- |
| `cd backend && uv run --locked pytest -q -m 'not integration' tests/test_marktgegevens.py tests/test_actualiteit_proeftoegang.py tests/test_market.py tests/test_snapshot.py tests/test_eerste_analyse.py` | 56 geslaagd; `artifacts/r1-unit.log`. |
| `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_marktgegevens_integration.py tests/test_market_integration.py` | 11 geslaagd; `artifacts/r1-integratie.log`. Inclusief vijf marktwaarden met bronbewijs → nieuw snapshot → Eerste analyse op dat startsnapshot, EUR/USD, lokale valutawaarden, sleutel/fundamentals ontbreken, weigering, toegang, dubbele start, herstart en bestaande valutabronbescherming. |
| `sh scripts/verify-invoerbehoud.sh` | Geslaagd; `artifacts/verify-invoerbehoud-20261202T030038Z.log`. Inclusief bestaande notitie-, bevestiging-, analyse- en verwijderflows. |
| `sh scripts/verify-f2.6.sh` | Geslaagd; `artifacts/verify-f2.6-20261202T030038Z.log`. Bestaande EODHD-imports en lokaal lezen met geblokkeerde leverancier blijven werken. |
| `cd backend && uv run --locked mypy` | 210 bestanden zonder fouten; `artifacts/r1-mypy.log`. |
| `cd backend && uv run --locked lint-imports` | 15 contracten behouden; `artifacts/r1-importgrenzen.log`. |
| `cd frontend && pnpm exec tsc --noEmit` | Geslaagd; `artifacts/r1-types.log`. |
| `cd frontend && pnpm exec eslint src/components/company-data.tsx src/components/security-snapshots.tsx` | Geen fouten of waarschuwingen; `artifacts/r1-frontend-lint.log`. |
| `uv run --locked --project backend ruff format --check` en `ruff check` op de zes gewijzigde Python-bestanden | Geslaagd; `artifacts/r1-format.log`, `artifacts/r1-lint.log`. |
| `sh scripts/api-types.sh --check` | OpenAPI-typen actueel; `artifacts/r1-api-drift.log`. Geen handmatige typewijziging. |
| `sh -n scripts/verify-ahold-keten-live.sh`, `node --check scripts/invoerbehoud.mjs`, `git diff --check` | Geslaagd; `artifacts/r1-syntax.log`. |

De eerste browseruitvoeringen stopten op ontbrekende Bevestiging-testdata en daarna op
een foutverwachting die de bestaande generieke API-503-melding niet volgde. De proefdata
en die verwachting zijn hersteld; alle hierboven beschreven gedragsassertions blijven staan.
De bestaande actualiteitstest ontdekte de genoemde lege `with`-regel; die is eveneens hersteld.

## Open voor de server en eigenaar

`sh scripts/verify-select.sh eed92977c03e7da94c35b508f25c91a100c02778` selecteerde laag 1,
de integratiesuite, F2.6 en invoerbehoud (`artifacts/r1-selectie.log`). De volledige laag 1
en integratiesuite zijn volgens de bouwopdracht aan de server gelaten. De geselecteerde
verify-scripts en gerichte gedragsproeven zijn hierboven uitgevoerd.

De live proef `sh scripts/verify-ahold-keten-live.sh --acceptatie` met echte leveranciers
is hier niet gedraaid; die blijft voor de acceptatiehook en eigenaar. Er is geen nieuwe
handmatige visuele beoordeling gedaan van alle analysekaarttoestanden. De twee
SQLAlchemy-deprecatiewaarschuwingen in de integratielog komen uit bestaande code in
Equity Intelligence.

Het opgegeven `project/aimm_development_standards.md` bestaat niet; de actuele
projectregels, architectuur en implementatiecontracten zijn gevolgd.
