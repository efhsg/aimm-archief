# Verslag lease-definitie — herstel R3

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
