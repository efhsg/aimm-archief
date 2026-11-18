# Verslag lease-definitie

## Herstel R4

Branch `delivery/run-169-lease-definitie`. De code is gecontroleerd op `95c8082`.
De [bevroren spec](../spec.md) heeft nog SHA-256
`0af8143352556a0e88b1c0d98739e4e5dc3489b6f7b5ef74c7532ee9ad34fb4d` en is 5866 bytes.

### Oorzaken, wijzigingen en regressiebewijs

| Bevinding | Oorzaak en herstel | Waargenomen regressiebewijs |
|---|---|---|
| R4-F1 | Een actuele keuze hield een combinatie bruikbaar nadat de eigen automatische waarde uit de invoer van de modelvraag was gefilterd. Bij de gewone open combinaties komen nu de oudere actieve automatische waarnemingen van dit document waarvan de periode nog in de kalender staat. Dit gebruikt dezelfde effectieve catalogusversie als de versieregel, inclusief identieke herleveringen. | In `test_lease_definitie_nieuwe_versie_vraagt_oude_gekozen_waarden_opnieuw` vraagt de upgrade zowel de gekozen kwartaalomzet als de gekozen leaseaflossing opnieuw. De identieke omzet houdt haar ID, bewijs en geldige keuze, ook na een lege run onder dezelfde nieuwe versie. De ontbrekende leaseaflossing wordt ingetrokken en haar bewaarde keuze is vervallen. |
| R4-F2 | De bulkstart sloeg ingetrokken rapporten over en het vastleggen van een losse run weigerde ze vóór de versieregel. Beide routes verwerken nu bewaarde jaarverslagen en kwartaalberichten ook na intrekking. De bestaande schrijfgrens voor handmatige waarnemingen geldt nog. | `test_lease_definitie_herleest_ingetrokken_documenten` doorloopt beide routes. Een lege run onder dezelfde versie en een run onder de nieuwe versie van een ander document laten de automatische waarde staan. Alleen de upgraderun van het eigen rapport trekt haar in. De bewaarde handmatige waarneming en het snapshot zijn gelijk aan hun eerdere inhoud. |
| R4-F3 | De vervolgzoekvraag kende de afgewezen URL's niet en de lus beschouwde HTTP 201 als bewijs van het kwartaal. De zoekvraag bevat nu per beurt de al geprobeerde URL's en de verwerking controleert die lijst ook zelf. Een vervolgkandidaat telt pas nadat zijn eigen voltooide run het resultaat voor het gevraagde kwartaal heeft geleverd. Voor 2025 gebruikt zowel de selectie van ontbrekende kwartalen als de eindcontrole het vastgelegde bedrag en de pagina. | De offline terugspeling leest de afgewezen URL en Q3-waarneming uit `20261118T013913Z` en het Q2-document en zijn waarneming uit `20261118T012638Z`. R3 accepteerde het nagebootste HTTP 201 met Q3. R4 sloeg de herhaalde URL over, wees het Q3-bericht af en accepteerde daarna Q2 met 691.000.000 EUR op p. 11. De eindselectie koos de vier juiste kwartaalruns. Twee nagebootste zoekbeurten, twee nagebootste toevoegingen en nul echte requests. |
| R4-F4 | De proceslock zat alleen rond de bulkroute. De gemeenschappelijke figure-use-case neemt nu de lock vóór de vraag en houdt die tot de uitkomst is vastgelegd. Meteen na het wachten controleert de use-case of de start nog actueel is. In Documenten wachten beide herleesknoppen op actuele runstatussen en op het einde van lopende figure-runs. | `test_lease_definitie_bulk_en_losse_herlezing_delen_de_modelwachtrij` start beide HTTP-routes terwijl de eerste bulkbeurt wordt vastgehouden. De losse run bereikt de wachtrij en wacht op de eerste beurt. Van de twee bulkstarts en de losse start lezen alleen de eerste bulkstart en de losse start, in die volgorde. |

De versieregel bij ingetrokken documenten volgt het bereik van de spec. Documentintrekking
bewaart het bestand en de vindplaatsen. De oudere beperking op figure-runs botste met het
voorschrift dat ieder jaarverslag en kwartaalbericht een run krijgt. Een geschikte,
bewaarde bron kan via de bestaande bewijscontrole ook een vervangende automatische waarde
leveren. De applicatie draait één API-proces. Een start die tijdens een lopende modelbeurt
wordt ingehaald kan zijn uitkomst niet meer vastleggen.

### Gewijzigde bestanden

- `backend/src/aimm/evidence/api.py`
- `backend/src/aimm/evidence/contracts.py`
- `backend/src/aimm/evidence/adapters/report_prompt.py`
- `backend/src/aimm/application/use_cases.py`
- `backend/src/aimm/application/http.py`
- `backend/tests/test_documentcijfers_integration.py`
- `frontend/src/components/security-documents.tsx`
- `scripts/verify-rapporten-zoeken-live.sh`
- `.ai/features/lease-definitie/implementation/report.md`

### Controles

| Commando | Exit | Log | Uitkomst |
|---|---:|---|---|
| `sh scripts/verify-select.sh ee7c5ce` | 0 | `artifacts/lease-r4-select.log` | Laag 1, integratiesuite en F2.6 geselecteerd. De server draait laag 1 en de volledige integratiesuite. |
| `dc --profile tools run --build --rm test pytest -m integration tests/test_documentcijfers_integration.py -k "oude_gekozen or herleest_ingetrokken or delen_de_modelwachtrij" -q` vóór herstel van productiecode | 1 | `artifacts/lease-r4-rood-20261118T023736Z.log` | Ontbrekende gekozen combinaties, afgebroken losse herlezing en parallelle modelbeurt gereproduceerd. De aanvankelijke bulkassertie verwachtte een niet-geëxporteerd `document_id`; de definitieve test vergelijkt de IDs van de runs en hun documentstatus. |
| `dc --profile tools run --build --rm test pytest -m integration tests/test_documentcijfers_integration.py -q` | 0 | `artifacts/lease-r4-pytest-20261118T024330Z.log` | `15 passed in 28.80s`. Het eigen wegwerpproject is opgeruimd. |
| `sh scripts/verify-f2.6.sh` | 0 | `artifacts/verify-f2.6-20261118T024330Z.log` | `F2.6 VERIFICATIE GESLAAGD`. Vier requests aan de nepleverancier voor de import en nul extra tijdens lokaal lezen. Het eigen wegwerpproject is opgeruimd. |
| `backend/.venv/bin/python artifacts/lease-r4-replay.py` | 0 | `artifacts/lease-r4-replay.log` | Bestaande zoek- en figure-uitvoer teruggespeeld. Beide vervolgvragen sluiten eerdere URL's uit. Q3 met HTTP 201 wordt afgewezen en Q2 wordt gekozen. |
| `sh -n scripts/verify-rapporten-zoeken-live.sh` en Python-parse van de drie ingebedde helpers | 0 | `artifacts/lease-r4-script.log` | Syntaxis geldig. De controles op bruikbaarheid, lease en de aansluiting op het ESEF-jaar zijn bytegelijk aan `ee7c5ce`. |
| `uv run --locked ruff format .` en `uv run --locked ruff check --fix .` (backend) | 0 | `artifacts/lease-r4-ruff.log` | Na formatteren 123 bestanden ongewijzigd en alle lintcontroles groen. |
| `pnpm exec eslint --fix src/components/security-documents.tsx` en `pnpm exec tsc --noEmit -p .` (frontend) | 0 | `artifacts/lease-r4-eslint.log`, `artifacts/lease-r4-tsc.log` | Geen meldingen. |
| `git diff --check` en lokale Markdown-linkcontrole met `python3` | 0 | `artifacts/lease-r4-report-links.log` | De verwijzing naar `../spec.md` klopt. |

### Resterende acceptatiegaten

- Meetbare acceptatie 4 staat open. De laatste echte proef strandde op het ontbrekende Q2-bericht.
  In de eerdere echte proef die Q2 vond, was de automatische leaseaflossing in 2024-Q2
  gelijk aan de leasebetaling van 462 miljoen EUR. De terugspeling bewijst de herstelde
  kwartaalkeuze. Er is in R4 geen nieuwe betaalde live-proef gestart, dus de acht kwartalen
  en hun aansluiting op ESEF zijn op deze branch nog niet live aangetoond.
- Een achteraf afgewezen HTTP 201-kandidaat blijft zichtbaar in het tijdelijke dossier.
  De eindcontroles toetsen de bruikbaarheid en leasewaarden van het hele dossier.
- De knop en status per document zijn nog niet in de browser beoordeeld.

Zelfcontrole: twee punten hersteld. De bulkregressie toetst de publieke run-ID's en de
oorspronkelijke kandidaten voor 2025 ondergaan dezelfde kwartaalcontrole als de aanvulling.

---

## Eerder verslag — herstel R3

Branch `delivery/run-169-lease-definitie`, herstelronde na review R3. De geaccepteerde spec is
niet gewijzigd.

## Eigenaarbesluit R3-F1

Erwin koos "bewaren en als vervallen markeren". Een figure-run onder een nieuwere
catalogusversie trekt een oude automatische waarneming van hetzelfde document in wanneer hij
haar niet opnieuw levert, ook als een keuze haar kiest. De keuze zelf wordt niet ingetrokken;
`current_choices` markeert haar daarna als vervallen, omdat haar waarneming is ingetrokken.
Handmatige waarnemingen en snapshots blijven ongewijzigd. Dit besluit vervangt de eerdere
opdracht (R2-F3) om zulke keuzes geldig te houden.

## Wijzigingen

| Bevinding | Wijziging |
|---|---|
| R3-F1 | `Evidence.record_figure_run` beschermt een gekozen waarneming niet meer; `_chosen` is weg. Test `test_lease_definitie_nieuwe_versie_trekt_ook_een_gekozen_waarde_in_en_de_keuze_vervalt` vervangt de test die het tegendeel eiste. |
| R3-F2 | `scripts/verify-rapporten-zoeken-live.sh` stap 3b: een gevraagd kwartaal zonder toegevoegd bericht krijgt een gerichte vervolgzoekopdracht voor alleen dat kwartaal (commando `aanvullen`), met alleen nog niet geprobeerde https-URL's via "document toevoegen vanaf URL". Begrensd: hoogstens 2 kwartalen, 2 zoekbeurten en 3 URL's per kwartaal. De aanvulling volgt daarna dezelfde controles als de zoekrun (bedrag en pagina van `resultaat_voor_belasting`, alle leasecontroles, jaarsom op het ESEF-jaar). Ontbreekt het echte bericht, dan faalt de proef met "geen kwartaalbericht toegevoegd voor …" of op het bedrag. |
| R3-F3 | Brontype en intrekking beslissen nu onder de exclusieve documentlock. `Evidence.start_figure_run` vergrendelt eerst en controleert daarna; `start_all_figure_runs` slaat een intussen verwijderd, ingetrokken of van brontype gewijzigd document over, zodat de andere starts blijven staan. De opslagmethode `start_figure_run` vergrendelt niet meer zelf; de aanroeper houdt de lock. |
| R3-F4 | `figure_request` geeft een ingehaalde run een reden ("ingehaald door een nieuwere start"), zodat die het model niet aanroept. De achtergrondwachtrij van "Alle cijfers opnieuw lezen" loopt onder één proceslock (`_ALL_FIGURES`, één uvicorn-proces): een tweede wachtrij wacht tot de lopende modelbeurt klaar is. De knop staat uit zolang een document cijfers leest. Verwerking na elkaar en de status per document blijven. |

Gewijzigde bestanden:

- `backend/src/aimm/evidence/api.py`
- `backend/src/aimm/evidence/adapters/postgres.py`
- `backend/src/aimm/application/http.py`
- `backend/tests/test_documentcijfers_integration.py`
- `frontend/src/components/security-documents.tsx`
- `scripts/verify-rapporten-zoeken-live.sh`
- `.ai/features/lease-definitie/implementation/report.md`

## Regressiebewijs

| Kernregel | Test |
|---|---|
| R3-F1: oude waarneming ingetrokken, keuze bewaard en vervallen | `test_lease_definitie_nieuwe_versie_trekt_ook_een_gekozen_waarde_in_en_de_keuze_vervalt` |
| R3-F3: geen 500, geen run voor verwijderd of `presentatie`, start voor het overige document blijft | `test_lease_definitie_alle_cijfers_beslist_onder_de_documentlock` (een verouderde documentlijst simuleert de race) |
| R3-F4: ingehaalde run roept het model niet aan | uitbreiding van `test_ma5_herlezen_raakt_alleen_vervangen_waarden_en_een_ingehaalde_run_schrijft_niet` |

De proceslock van R3-F4 heeft geen eigen test: gelijktijdigheid in threads is niet kort en
betrouwbaar te toetsen. De ingehaalde-runregel hierboven beperkt wat een tweede wachtrij kan
doen.

## Controles

| Controle | Exit | Log | Uitkomst |
|---|---|---|---|
| `uv run --locked ruff format .` en `ruff check --fix .` (backend) | 0 | — | 123 bestanden ongewijzigd; geen bevindingen |
| `pnpm exec eslint src/components/security-documents.tsx`, `pnpm exec tsc --noEmit -p .` | 0, 0 | `artifacts/eslint-r3.log`, `artifacts/tsc-r3.log` | geen fouten |
| `docker compose --profile tools run --build --rm test pytest -m integration tests/test_documentcijfers_integration.py -q` | 0 | `artifacts/pytest-documentcijfers-r3-20261118T022040Z.log` | 13 passed |
| Zelfde tests op de oude code (api.py, postgres.py, http.py van HEAD) | 1 | `artifacts/pytest-documentcijfers-r3-rood-20261118T022127Z.log` | 3 failed: precies de drie regressietests hierboven |
| `sh scripts/verify-f2.6.sh` op commit `e7aa868` | 0 | `artifacts/verify-f2.6-20261118T022302Z.log` | F2.6 VERIFICATIE GESLAAGD; wegwerpproject opgeruimd |
| `sh -n` en Python-parse van de API-hulp in het live-script | 0 | — | syntaxis klopt |
| Detectie van stap 3b op de zoekuitvoer van `artifacts/verify-rapporten-zoeken-live-20261118T013913Z.log` | 0 | — | vindt `2025-Q2` als enige ontbrekend kwartaal en zet de foute URL `…/rdfix25b/ahold-delhaize-q2-2025-interim-report.pdf` in de lijst van geprobeerde URL's |

`check.sh` en de volledige integratiesuite draait de server in de lus.

## Resterende acceptatiegaten

- **Meetbare acceptatie 4 (live) is niet bewezen.** Er is in deze ronde geen betaalde live-proef
  gestart; daarvoor is afzonderlijke toestemming van Erwin nodig. De laatste live-proef
  (`artifacts/verify-rapporten-zoeken-live-20261118T013913Z.log`) faalde in stap 7 op
  "geen kwartaalbericht toegevoegd voor 2025-Q2". Stap 3b is alleen statisch en op die
  bestaande uitvoer gecontroleerd; of de vervolgzoekopdracht het echte Q2-bericht vindt, blijkt
  pas uit een nieuwe live-proef.
- Stap 3b kost bij een ontbrekend kwartaal extra zoekbeurten van de AI-provider (hoogstens vier).
- De beoordeelbare acceptatie (knop en status per document) is niet in de browser bekeken.

Zelfcontrole: 1 punt hersteld (Correct: dubbele kwartalen in de detectie van stap 3b, door
herhaalde regels in de zoekuitvoer, nu ontdubbeld).
