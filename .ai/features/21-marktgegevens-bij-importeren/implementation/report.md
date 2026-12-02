# Bouwverslag — Marktgegevens bij importeren, herstel R5

R5-F1 is gericht hersteld op 2 december 2026. De geaccepteerde spec en de
verplichte functieparameter zijn ongewijzigd.

## R5-F1 — ketenaanroepen geven de Runtime-lock door

| Gewijzigde eis | Waarom de eis nu houdt | Gericht bewijs |
| --- | --- | --- |
| Resultaat 6: bestaande kasbrug en R2-documentopbouw blijven aanroepbaar | Beide `use_cases.record_observation`-aanroepen in `scripts/verify-ahold-keten-live.sh` geven nu `marktbegrip_lock=runtime.marktbegrip_lock` door, zoals HTTP en CLI. De vijf positionele argumenten blijven gelijk. | De twee oorspronkelijke aanroepexpressies zijn uit hun Python-heredocs gehaald en geïsoleerd uitgevoerd tegen een functie met de actuele argumentlijst. Alle vijf argumenten, de identiteit van de Runtime-lock en de optionele standaardwaarden kloppen. Zonder het lockargument geven beide expressies de verwachte `TypeError`. |
| Verplicht contract blijft geldig voor alle aanroepers | De handtekening van `application/use_cases.py` is niet aangepast. Alle zes use-caseaanroepen in bijgehouden Python en Python-heredocs binden tegen deze handtekening: HTTP, CLI, twee tests en beide ketenstappen. | `inspect.Signature.bind` slaagt zes keer; `marktbegrip_lock` heeft aantoonbaar geen standaardwaarde. |

## Bestanden en uitvoering R5

Gewijzigd: `scripts/verify-ahold-keten-live.sh` (alleen beide lockargumenten) en dit
verslag. De todo-regel verwijst al naar dit verslag; eigenaaracceptatie blijft open.
De zoekcontrole met `rg -n record_observation --hidden` onderscheidt de zes
use-caseaanroepen van de rechtstreekse Evidence-aanroepen, documentatie en
gegenereerde HTTP-operationnamen. Die overige vermeldingen zijn geen aanroepen
van de gewijzigde use-casehandtekening.

| Commando | Exitstatus en waarneming | Bewijs |
| --- | --- | --- |
| `uv run --locked --project backend python artifacts/r5-binding.py` | 0; zes bindingen geldig, beide herstelde expressies uitgevoerd, beide tegenproeven falen terecht zonder lock | `artifacts/r5-binding.py`, `artifacts/r5-binding.log` |
| `sh -n scripts/verify-ahold-keten-live.sh` | 0; shellsyntax geldig | `artifacts/r5-shell-syntax.log` |
| `sh scripts/verify-select.sh` | 0; selecteert laag 1, integratiesuite, F2.6 en invoerbehoud | `artifacts/r5-selectie.log` |
| `sha256sum .ai/features/21-marktgegevens-bij-importeren/spec.md` | 0; blijft `3831a241390b8d938a00169b1d4a0de80f0d30529e33de6fd417369f799590f6` | `artifacts/r5-spec-hash.log` |

De eerste poging met systeem-Python 3.13 kon de bestaande Python 3.15-syntax in
`use_cases.py` niet parsen. De bewijsproef is daarna met project-Python 3.15.2
uitgevoerd en geslaagd. De proef vervangt uitsluitend annotaties en functiebody
om de argumentbinding zonder database, leveranciers of applicatie-imports te
controleren; zij bewijst geen live opslag.

Volledige servercontroles en onafhankelijke review volgen via de vaste route.
De live Ahold-proef is niet uitgevoerd en blijft bij de acceptatiehook:
`sh scripts/verify-ahold-keten-live.sh --acceptatie`. Geen bekend resterend punt
voor R5-F1 binnen deze gerichte reparatie.

## Eerder verslag R4 (historisch)

# Bouwverslag — Marktgegevens bij importeren, herstel R4

R4-F1 is gericht hersteld op 2 december 2026. De geaccepteerde spec is niet
gewijzigd. De volledige controles blijven volgens de Supervisoropdracht bij de server.

## R4-F1 — handmatige opslag en import delen één sessielock

| Gewijzigde eis | Waarom de eis nu houdt | Uitgevoerd bewijs |
| --- | --- | --- |
| Resultaat 1: een handmatige marktcommit voorkomt onnodige bronophaling | `POST /observations` en de CLI geven verplicht `Runtime.marktbegrip_lock` aan `use_cases.record_observation`. Die use-case bepaalt eerst de slotkoersnotering, sluit de leestransactie en verkrijgt daarna de sessielock vóór de schrijftransactie. De lock komt pas na commit of rollback vrij. | `test_post_en_import_delen_eur_lock[post]` houdt de echte POST naar het tweede EUR-dossier na de INSERT en vóór commit tegen. De import in het eerste EUR-dossier ziet ERP nog als ontbrekend en wacht aantoonbaar in `pg_locks`. Na de POST-commit ziet de laatste dekkingscontrole ERP 0,0463: nul ERP-bronrequests, POST 201 en import `geslaagd`. Beide snapshots gebruiken de handmatige ERP. |
| Resultaat 1: een POST passeert geen import tussen laatste controle en bronrequest | De import houdt haar bestaande sessielock van de laatste dekkingscontrole tot na de opslagcommit. Zij gebruikt de gedeelde sleutelbepaling en neemt in Evidence geen tweede lock op een andere verbinding. De overbodige oude transactielock is verwijderd; de laatste opslagcontrole en alle waarnemingsvalidatie blijven bestaan. | `test_post_en_import_delen_eur_lock[import]` pauzeert import na de laatste controle en vóór `add_document_from_url` het webverzoek uitvoert. De echte POST in het andere EUR-dossier wacht in PostgreSQL. Na vrijgave volgt één ERP-request; import en POST ronden af, met vijf begrippen in beide dossiers. De vier bestaande import-overlapvolgordes slagen eveneens. |
| De sleutel volgt catalogus en opgeloste valuta/onderneming; transacties blijven kort | De publieke pure Evidence-functie `market_observation_scope` gebruikt de catalogusgeldigheid, de opgeloste slotkoersvaluta en het ondernemings-ID. Import en handmatige opslag gebruiken dezelfde functie. Niet-marktwaarnemingen openen hun bestaande schrijftransactie zonder marktlock. Zoeken, bronophaling en extractie blijven buiten de transacties. | `test_handmatige_lock_omsluit_transactie` toetst ERP met EUR uit de tweede notering terwijl de eerste USD is, sectorbèta per onderneming, en gewone omzet zonder marktlock. Bij normaal einde en bij gesimuleerde commitfout eindigt de transactie vóór unlock. De bestaande importunitproeven toetsen netwerk- en extractiewerk buiten transacties. |
| Bestaande validatie, opslag en toegang blijven werken | Het vastleggen loopt door dezelfde Evidence-validatie en PostgreSQL-opslag. De HTTP-route blijft achter dezelfde toegang en heeft hetzelfde request-/responsecontract. | De gerichte integratiebestanden behouden onder meer import → bewijs → snapshot → Eerste analyse, vijf marktwaarden en belastingtarief 0,258, gedeelde EUR-bronnen, USD, ontbrekende sleutel/fundamentals, toegang, herstart, handmatige CLI-opslag en geweigerde waarnemingen, en verwijderen/intrekken met bronbehoud. |

## Controle van andere schrijfpaden

Gericht gezocht op `record_observation`, `record_missing_market_observation`,
`_record_market`, `add_observation` en de SQL-insert in `evidence.manual_observations`.
De productieroutes voor nieuwe geldige marktwaarnemingen zijn handmatige opslag
(POST en CLI via de use-case) en marktimport. Beide zijn nu geserialiseerd.

`Evidence.record_figure_run` is het overige pad naar dezelfde opslagtabel.
`completeness.open_requirements` vraagt alleen bedragen/aantallen uit boekjaren;
marktbegrippen hebben fractie/verhouding en een publicatiedag. `_figure_values`
weigert ongevraagde begrippen/periodes. Dit huidige extractiepad kan daardoor niet
rechtstreeks een geldige marktwaarneming toevoegen. Keuzes schrijven geen
waarneming; intrekkingen en verwijderingen voegen geen actieve waarde toe.
Rechtstreekse Evidence-aanroepen in tests zijn proefopbouw, geen productieroute.

## Gewijzigde bestanden R4

- `backend/src/aimm/application/use_cases.py`: verplichte lockinjectie en lockscope
  rond de schrijftransactie van handmatige opslag; gedeeld locktype.
- `backend/src/aimm/application/http.py`, `cli.py`: dezelfde Runtime-sessielock
  doorgeven aan de use-case.
- `backend/src/aimm/application/marktgegevens.py`: dezelfde publieke sleutelbepaling
  gebruiken binnen de bestaande importlockscope.
- `backend/src/aimm/evidence/api.py`, `adapters/postgres.py`: gedeelde sleutelbepaling,
  contractdocumentatie en verwijderen van de oude afzonderlijke transactielock.
- `backend/tests/test_market.py`: lock vóór de transactie en vrijgave na commit/rollback.
- `backend/tests/test_marktgegevens_integration.py`: gedeelde bestaande proefopbouw,
  PostgreSQL-wachtcontrole binnen de marktlockruimte en beide echte POST-volgordes.
- `backend/tests/test_document_volledig_verwijderen_integration.py`: bestaande
  use-caseaanroep aanpassen aan de verplichte lockinjectie.
- Dit verslag. De bestaande todo-regel verwijst al naar dit dossier en blijft open
  voor eigenaaracceptatie.

## Uitvoering R4

Alle onderstaande resultaten zijn in deze bouwronde waargenomen. De integratieproef
draaide in de geïsoleerde Compose-stack van deze worktree.

| Commando | Exitstatus en resultaat | Log |
| --- | --- | --- |
| `cd backend && uv run --locked pytest -q -m 'not integration' tests/test_market.py tests/test_marktgegevens.py` | 0; 30 geslaagd | `artifacts/r4-unit.log` |
| `docker compose run --build --rm test pytest -q -m integration -n 0 -p no:cacheprovider tests/test_marktgegevens_integration.py tests/test_market_integration.py tests/test_waarneming_integration.py tests/test_document_volledig_verwijderen_integration.py` | 0; 19 geslaagd, inclusief beide POST-volgordes en vier bestaande import-overlapvolgordes | `artifacts/r4-integratie.log` |
| Tegenproef in dezelfde testimage: `docker compose run --rm -T test python -` met uitsluitend `use_cases.record_observation` omwikkeld zodat zijn geïnjecteerde lock `nullcontext()` is; pytest alleen `test_post_en_import_delen_eur_lock[import]` | 1, verwacht; “De tweede actie wacht niet op de marktbegriplock”. De importlock bleef actief; geen bronbestand gewijzigd voor deze tegenproef. | `artifacts/r4-zonder-postlock.log` |
| `cd backend && uv run --locked ruff check` op de negen gewijzigde Python-bestanden | 0; geen fouten | `artifacts/r4-lint.log` |
| `cd backend && uv run --locked ruff format --check` op dezelfde bestanden | 0; alle negen correct geformatteerd | `artifacts/r4-format.log` |
| `cd backend && uv run --locked mypy` met dezelfde negen bestanden als argumenten | 0; negen bestanden zonder typefouten | `artifacts/r4-types.log` |
| `cd backend && uv run --locked lint-imports` | 0; alle 15 contracten behouden | `artifacts/r4-importgrenzen.log` |
| `git diff --check`; `sha256sum .ai/features/21-marktgegevens-bij-importeren/spec.md` | 0; geen whitespacefouten; spec blijft `3831a241390b8d938a00169b1d4a0de80f0d30529e33de6fd417369f799590f6` | `artifacts/r4-diff.log`, `artifacts/r4-spec-hash.log` |
| `sh scripts/verify-select.sh` | 0; selecteert laag 1, integratiesuite, F2.6 en invoerbehoud | `artifacts/r4-selectie.log` |

## Overdracht R4

Geen bekend open punt voor R4-F1 na deze gerichte proeven. Volledige laag 1,
integratiesuite en verify-scripts blijven bij de server; live eigenaaracceptatie is
hier niet herhaald. De twee SQLAlchemy-deprecatiewaarschuwingen komen uit bestaande
code in Equity Intelligence. Geen migratie, HTTP-contract of frontendtype gewijzigd.

## Eerder verslag R3 (historisch)

Onderstaande uitvoeringen zijn eerder bewijs en geen nieuwe R4-uitvoering.

# Bouwverslag — Marktgegevens bij importeren, herstel R3

R3-F1 is gericht hersteld op 2 december 2026. De geaccepteerde spec is niet gewijzigd.
De volledige controles blijven volgens de Supervisoropdracht bij de server.

## R3-F1 — wederzijdse uitsluiting vóór bronophaling

| Gewijzigde eis | Waarom de eis nu houdt | Uitgevoerd bewijs |
| --- | --- | --- |
| Resultaat 1: alleen ontbrekende begrippen ophalen, ook bij overlap na de laatste controle | De use-case verkrijgt per begrip en geldigheidsbereik een sessielock vóór `_vastleggen` de actuele dekking opnieuw leest. Het bereik is de noteringsvaluta voor valutabegrippen en het ondernemings-ID voor ondernemingsbegrippen. De lock blijft vast tot de waarneming is gecommit of de poging is afgebroken. Na wachten slaat een import een inmiddels geldig begrip over, inclusief bronophaling. | `test_overlappende_eur_imports_behouden_eerste_erp[bronverzoek]` pauzeert A ná de laatste controle en vóór het webverzoek. B start op dezelfde ontbrekende ERP; de hoofdthread ziet een wachtende advisory lock in PostgreSQL en geeft A vrij terwijl B wacht. Beide taken eindigen als `geslaagd`, doen samen één ERP-bronverzoek en nemen in hun snapshots exact dezelfde ERP met hetzelfde waarnemings-ID op. |
| Bestaande opslagcontrole blijft beschikbaar; zoeken en HTTP blijven buiten transacties | `Runtime.marktbegrip_lock` volgt het bestaande patroon met een eigen verbinding van de `NullPool`-engine op `AUTOCOMMIT`, expliciete unlock in `finally` en verbindingssluiting bij afbreken. De twee 32-bits locksleutels gebruiken een aparte sleutelruimte (ASCII `AIMM`), gescheiden van documentlocks en de bestaande 64-bits transactielock bij waarnemingsopslag. De korte lees- en schrijftransacties sluiten binnen de sessielock; zoeken blijft erbuiten. | Dezelfde PostgreSQL-proef bij `[vastleggen]` houdt de sessielock tot de commit en voltooit de bestaande opslagroute zonder lockconflict. Alle vier overlapvolgordes (`zoeken`, `rentebron`, `bronverzoek`, `vastleggen`) slagen met één ERP-request. De bestaande unitomgeving controleert nu tevens de lockscope bij bronophaling, de vastgehouden lock tijdens extractie en opslag, geen open transactie bij zoeken/ophalen/extractie en vrijgave na normale of mislukte pogingen. |
| Bestaande markt- en analyseketen blijft werken | Geen nieuwe bron-, bewijs- of opslagroute; alleen de bestaande poging wordt geserialiseerd. | De gerichte integratiefile behoudt de keten import → bronbewijs → snapshot → Eerste analyse, vijf marktwaarden en belastingtarief 0,258, gedeelde lokale valutawaarden, EUR/USD, import zonder fundamentals of sleutel, toegang, dubbele start, herstart en vrijdagkoersselectie. De unitfile behoudt onder andere analyse op het startsnapshot zonder zoeken, ophalen of extra snapshot en ontbreken vóór een AI-beurt. |

De overlaptest gebruikt nu twee workers. Daardoor kan de hoofdthread de lockhouder
vrijgeven terwijl de andere worker in PostgreSQL wacht. De fase `rentebron` verwacht
nu ook maar één renteverzoek: de tweede import wacht ook voor dat gedeelde begrip.
Beide dossiers blijven vijf geldige begrippen hebben en hun ERP-snapshotwaarden zijn
identiek, inclusief bron, publicatiedag en reden.

## Gewijzigde bestanden in R3

- `backend/src/aimm/application/bootstrap.py`: sessielock op aparte autocommitverbinding,
  eigen sleutelruimte en injectie in `MarktBronnen`.
- `backend/src/aimm/application/marktgegevens.py`: lock per begrip en valuta/onderneming
  rond de laatste dekkingscontrole tot en met de bestaande opslagcommit.
- `backend/tests/test_marktgegevens.py`: lockscope en levensduur toetsen binnen de
  bestaande gedragsproeven, inclusief afgebroken pogingen.
- `backend/tests/test_marktgegevens_integration.py`: vier overlapvolgordes, echte
  PostgreSQL-wachtcontrole, vrijgave vanuit de hoofdthread en gelijke ERP-snapshotbronnen.
- Dit verslag. De bestaande todo-regel verwijst al naar dit dossier en blijft open
  voor eigenaaracceptatie.

## Uitvoering R3

Onderstaande controles zijn in deze bouwronde uitgevoerd tegen de gewijzigde code.

| Commando | Exitstatus en waargenomen resultaat | Log |
| --- | --- | --- |
| `cd backend && uv run --locked pytest -q -m 'not integration' tests/test_marktgegevens.py` | 0; 19 geslaagd | `artifacts/r3-unit.log` |
| `docker compose run --rm test pytest -q -m integration -n 0 -p no:cacheprovider tests/test_marktgegevens_integration.py` | 0; 12 geslaagd, inclusief vier overlapvolgordes en de bestaande markt-/analyseketen; de testimage is vooraf met `--build` gebouwd | `artifacts/r3-integratie.log` |
| Tegenproef: dezelfde gebouwde testimage, uitsluitend `[bronverzoek]`, met `Runtime.marktbegrip_lock = lambda self, scope: nullcontext()` in het testproces | 1, verwacht; de regressieproef faalt met “De tweede import wacht niet op de marktbegriplock”. Geen bronbestand is hiervoor gewijzigd. | `artifacts/r3-zonder-lock.log` |
| `cd backend && uv run --locked ruff check` op de vier gewijzigde Python-bestanden | 0; geen fouten | `artifacts/r3-lint.log` |
| `cd backend && uv run --locked ruff format --check` op dezelfde vier bestanden | 0; alle vier correct geformatteerd | `artifacts/r3-format.log` |
| `cd backend && uv run --locked mypy src/aimm/application/bootstrap.py src/aimm/application/marktgegevens.py tests/test_marktgegevens.py tests/test_marktgegevens_integration.py` | 0; vier bestanden zonder typefouten | `artifacts/r3-types.log` |
| `cd backend && uv run --locked lint-imports` | 0; alle 15 contracten behouden | `artifacts/r3-importgrenzen.log` |
| `git diff --check`; `sha256sum .ai/features/21-marktgegevens-bij-importeren/spec.md` | 0; geen whitespacefouten; spec blijft `3831a241390b8d938a00169b1d4a0de80f0d30529e33de6fd417369f799590f6` | `artifacts/r3-diff.log`, `artifacts/r3-spec-hash.log` |
| `sh scripts/verify-select.sh` | 0; selecteert laag 1, integratiesuite, F2.6 en invoerbehoud | `artifacts/r3-selectie.log` |

## Overdracht R3

Geen bekende open punten voor R3-F1 na de gerichte proeven. De volledige laag 1,
integratiesuite en geselecteerde verify-scripts blijven bij de server. De live
eigenaaracceptatie is hier niet herhaald. De twee SQLAlchemy-deprecatiewaarschuwingen
komen uit bestaande code in Equity Intelligence. Geen migratie, HTTP-contract of
frontendtype gewijzigd. Het ontbrekende `project/aimm_development_standards.md` is
vervangen door de actuele `.claude/rules/`, architectuur en implementatiecontracten
als leesbron; dit verandert geen projectbestand.

## Eerder verslag R2 (historisch)

De onderstaande uitvoeringen zijn eerder bewijs en geen nieuwe R3-uitvoering.

### Bouwverslag — Marktgegevens bij importeren, herstel R2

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
