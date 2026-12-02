# Bouwverslag — Marktgegevens bij importeren, herstel R2

R2-F1 en R2-F2 zijn gericht hersteld op 2 december 2026. De geaccepteerde spec is
ongewijzigd. De volledige controles blijven volgens de Supervisoropdracht bij de server.

## Reparaties en bewijs van deze bouwronde

| Bevinding / eis | Waarom de eis nu houdt | Nieuw uitgevoerd bewijs |
| --- | --- | --- |
| R2-F1 — eigen taak afhandelen na 503 en nieuwe start elders (resultaat 2) | De verzamelactie leest `GET /marktimports/{taak_id}` met het ID van haar eigen start. Migratie 0038 bewaart iedere taak onder haar eigen primaire sleutel; een nieuwe start overschrijft geen oude eindstatus. Een transactiegebonden startslot en een unieke index houden één lopende taak per aandeel aan, ook wanneer een volgende start direct `actueel` zou zijn. De bestaande overzichtsroute blijft actuele dekking en de nieuwste taak leveren voor de rij. | De marktsectie van `scripts/invoerbehoud.mjs` laat A op 5 van 6 pollen, geeft tijdelijk 503, voltooit A als `deels mislukt` en start in tabblad B een nieuwe lopende taak. A leest daarna haar eigen taak-ID, toont `markt: deels mislukt` en telt 6 van 6. De rij toont B als `bezig` met 4 van 5 begrippen, ook na herladen; Koersen is weer bedienbaar. De bestaande succesvolle afloop en overige vijf importonderdelen blijven in dezelfde proef getoetst. |
| R2-F1 — blijvende opslag en bestaande toegang (resultaat 2, invariant) | De taaklezing filtert op zowel dossier als taak-ID en valt onder dezelfde toegang als de overzichts- en startroute. De migratie verandert de sleutel en indexen van de bestaande tabel zonder waarnemingen, snapshots, runs of taakinhoud te herschrijven. | `test_import_bewijs_snapshot_en_eerste_analyse` leest de eerdere succesvolle taak ongewijzigd na een nieuwe `actueel`-start en toetst actuele dekking van vijf begrippen en feiten met de nieuwste taak. `test_taak_dubbele_start_herstart_en_toegang` behoudt dezelfde taak bij dubbele start, bewaart de herstartreden na een volgende start en nog een API-herstart, weigert onbevoegd lezen met 401 en een taak uit een ander dossier met 404. |
| R2-F2 — ERP inmiddels aanwezig tijdens rentebron (resultaat 1) | Iedere voorgestelde bron krijgt direct vóór ophalen opnieuw de publieke Evidence-controle op vandaag geldige waarnemingen. De leestransactie sluit vóór de bronrequest. Een inmiddels aangevuld begrip wordt overgeslagen. De bestaande controle met vergrendeling bij het vastleggen blijft behouden. | `test_erp_aangevuld_tijdens_rentebron_wordt_niet_opgehaald` vraagt rente en ERP, voegt ERP tijdens renteophaling toe en vereist uitsluitend de rentebronrequest; zoeken, ophalen en extractie controleren dat geen transactie openstaat. `test_overlappende_eur_imports_behouden_eerste_erp[rentebron]` pauzeert B met echte PostgreSQL- en documentopslag in de rentebron, laat A rente en ERP committen en hervat B: precies drie bronrequests (A rente, A ERP, B rente), geen ERP-request door B en geen tweede ERP-waarneming. De bestaande volgordes `[zoeken]` en `[vastleggen]` slagen eveneens. |

## Gewijzigde bestanden in R2

- `backend/migrations/versions/0038_marktimport_taken.py`: bestaande taken behouden, primaire sleutel op taak-ID en indexen voor één lopende en de nieuwste taak.
- `backend/src/aimm/application/adapters/marktimports.py`: taken toevoegen in plaats van overschrijven, starts serialiseren en lezen op dossier plus taak-ID.
- `backend/src/aimm/application/marktimport_contracts.py`, `marktgegevens.py` en `http.py`: publieke taaklezing en de nieuwe controle vóór bronophaling; netwerkwerk blijft buiten transacties.
- `frontend/src/components/company-data.tsx`, `frontend/src/lib/api-client.ts`: de verzamelactie pollt haar eigen taak; de rij blijft het overzicht lezen.
- `frontend/src/generated/api.ts`, `openapi.json`: opnieuw gegenereerd uit OpenAPI, niet handmatig bewerkt.
- `backend/tests/test_marktgegevens.py`, `backend/tests/test_marktgegevens_integration.py`, `scripts/invoerbehoud.mjs`: bovenstaande regressieproeven.
- Dit verslag. De bestaande todo-regel verwijst al naar dit dossier en blijft open voor acceptatie.

## Uitvoering R2

Alle onderstaande eindcontroles zijn in deze bouwronde uitgevoerd met exitstatus 0.

| Commando | Waargenomen resultaat / log |
| --- | --- |
| `cd backend && uv run --locked pytest -q -m 'not integration' tests/test_marktgegevens.py` | 19 geslaagd; `artifacts/r2-unit.log`. Inclusief drie lokale valutawaarden, ontbrekende waarden zonder AI-beurt en Eerste analyse op het startsnapshot zonder zoeken, ophalen of extra snapshot. |
| `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_marktgegevens_integration.py` | 11 geslaagd; `artifacts/r2-integratie.log`. Inclusief de vijf marktwaarden met bronbewijs → snapshot → Eerste analyse, lokale EUR-waarden, USD, ontbrekende sleutel/fundamentals, foutafhandeling, toegang, herstart en de drie overlapvolgordes. |
| `docker compose --profile tools build web e2e` en `docker compose up -d --no-deps --wait --wait-timeout 120 web` | Geslaagd, inclusief productiebuild; `artifacts/r2-browser-build.log`, `artifacts/r2-browser-start.log`. Alleen de gebonden worktree, niet aimm-dev. |
| `docker compose --profile tools run --rm -T --no-deps e2e node --input-type=module - < artifacts/r2-markt-browser.mjs` | Geslaagd; `artifacts/r2-browser.log`. Het invoerbestand is de ongewijzigde bron van `scripts/invoerbehoud.mjs`, met uitsluitend `deletion(page)` aangeroepen. Dit omvat de marktketen en de bestaande snapshot-/analyseverwijderproeven. Beide tabbladen gebruiken nagebootste API-antwoorden; de afzonderlijke integratieproeven toetsen de echte opslag en HTTP-routes. |
| `cd backend && uv run --locked mypy` | 211 bestanden zonder fouten; `artifacts/r2-mypy.log`. |
| `cd backend && uv run --locked lint-imports` | 15 contracten behouden; `artifacts/r2-importgrenzen.log`. |
| `cd frontend && pnpm exec tsc --noEmit` | Geslaagd; `artifacts/r2-types.log`. |
| `cd frontend && pnpm exec eslint src/components/company-data.tsx src/lib/api-client.ts` | Geslaagd; `artifacts/r2-frontend-lint.log`. |
| `uv run --locked --project backend ruff format --check` en `ruff check` op de zeven gewijzigde Python-bestanden | Geslaagd; `artifacts/r2-format.log`, `artifacts/r2-lint.log`. |
| `sh scripts/api-types.sh` en `sh scripts/api-types.sh --check` | Gegenereerd en actueel; `artifacts/r2-api-generatie.log`, `artifacts/r2-api-drift.log`. |
| `node --check scripts/invoerbehoud.mjs`, `git diff --check`, spec-hashcontrole | Geslaagd; `artifacts/r2-syntax.log`. |

## Overdracht R2

`sh scripts/verify-select.sh eed92977c03e7da94c35b508f25c91a100c02778` selecteert
laag 1, de integratiesuite, F2.6 en invoerbehoud (`artifacts/r2-selectie.log`). De volledige
uitvoeringen blijven bij de server. Deze ronde draaide uitsluitend de hierboven beschreven
gerichte gedragsproeven en snelle controles. Er zijn geen bekende open punten voor R2-F1 of
R2-F2 na deze proeven. Migratie 0038 is alleen vooruit, volgens het bestaande patroon.

De live eigenaaracceptatie is hier niet herhaald. De twee SQLAlchemy-deprecatiewaarschuwingen
in de integratielog komen uit bestaande code in Equity Intelligence. Het in de rol genoemde
`project/aimm_development_standards.md` ontbreekt; de huidige `.claude/rules/`, architectuur
en implementatiecontracten zijn gevolgd.

## Eerder verslag R1 (historisch)

Onderstaand verslag is overgenomen uit de vorige ronde; de genoemde uitvoeringen zijn
geen nieuw bewijs van deze R2-bouwronde.

### Bouwverslag — Marktgegevens bij importeren, herstel R1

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
