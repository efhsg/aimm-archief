# Verslag lease-definitie

## Herstel R7

Branch `delivery/run-169-lease-definitie`. De controles hieronder meten productiecode uit
`a865fc4`. De [bevroren spec](../spec.md) heeft nog SHA-256
`0af8143352556a0e88b1c0d98739e4e5dc3489b6f7b5ef74c7532ee9ad34fb4d` en is 5866 bytes.

### Oorzaken en wijzigingen

- **R7-F1.** Als zowel uitkomst als fout niet kunnen worden geschreven, wordt de run-ID
  in hetzelfde API-proces bewaard. Het bestaande herstelpad vóór verzoeken aan Documenten
  sluit ook deze runs af. PostgreSQL zet alleen de opgegeven runs die nog op `bezig`
  staan op `mislukt`. Pas na commit wordt de lijst gewist. Lopende en wachtende
  modelbeurten blijven buiten die lijst. De modelwachtrij blijft serieel. Herstel doet
  geen modelaanroep of schrijfoperatie op waarnemingen.
- **R7-F2.** De selectie keek alleen naar het gevraagde kwartaal. De eerste zoekrun,
  vervolgzoekbeurten en overname toetsen nu per document alle actieve automatische
  waarden voor resultaat vóór belasting waarvoor een kwartaalreferentie bestaat
  (2025-Q1 tot en met Q4). Bedrag, valuta en levering door de laatste geslaagde run
  moeten overeenkomen. Het gevraagde kwartaal moet ook de vastgelegde pagina hebben.
  Een vergelijkend cijfer kan op een andere pagina staan. De API geeft de bestaande
  koppeling met identiek herleverde waarnemingen door. Zo kan de proef een
  herlevering aan de huidige run koppelen met behoud van het oorspronkelijke bewijs.
  De onderliggende tabel bestaat sinds migratie 0024. Begrenzing, leasecontroles en
  aansluiting op het ESEF-jaar zijn gelijk gebleven.

### Regressiebewijs

**R7-F1.** De integratietest pauzeert de eerste actieve modelbeurt. Documenten toont beide
bulkstarts op `bezig`. De test verbreekt de bestaande PostgreSQL-verbindingen van de
API en laat PostgreSQL nieuwe verbindingen met de testdatabase weigeren. De uitkomst
kan niet worden opgeslagen. Ook de foutregistratie komt niet door de databasegrens.
De tweede bulkstart raakt beide uitvalpaden vóór zijn modelbeurt. Bij uitval geeft de
documentenlijst HTTP 503. Na herstel toont het eerste lijstverzoek binnen dezelfde
API beide oorspronkelijke run-ID's op `mislukt` en beide tekstextracties op `gereed`.
De gegevens voldoen daarmee aan de voorwaarden voor beide herleesknoppen. De
losse en de bulkroute geven weer HTTP 202. De test vergelijkt alle modelbeurten met
de expliciet gestarte run-ID's. Op `60abcad` bleven beide starts na herstel op `bezig`.
De bestaande wachtrijregressie bewijst ook dat een ingehaalde run geen modelbeurt krijgt.

**R7-F2.** De terugspeling gebruikt de echte HTTP-routes, PostgreSQL en de
bevestigingsberekening. Zoek-CLI, webbron en modellezer zijn nagebootst. Het
synthetische jaarverslag levert het jaaranker van 2.895 miljoen EUR. Op de oude
code gaf Q4 met 733 miljoen en een vergelijkend Q2-bedrag van 812 miljoen een
`passend` en `toegevoegd`. Na toevoeging van het eigen Q2-bericht met 691 miljoen
stonden beide waarden in het dossier en gaf Bevestiging
`REGEL|resultaat_voor_belasting|2025-Q2|conflict|nee`.

| Scenario op de nieuwe code | Waargenomen |
|---|---|
| De eerste zoekrun geeft Q4 733 en een foutieve Q2 812 | De Q4-kandidaat wordt afgewezen vóór overname. Vervolgzoeken vindt een vervangend Q4-bericht en het eigen Q2-bericht. Alleen 691 miljoen staat bij Q2 in het dossier. Alle vier kwartalen zijn `leidend\|ja` en slagen voor de eindselectie. Bevestiging rapporteert `JAARSOM\|resultaat_voor_belasting\|2025-Q2\|2025\|2895000000`. |
| De foute kandidaat komt uit vervolgzoeken | De proef wijst hem af. Het volgende Q4-bericht slaagt. Alle vier kwartalen slagen voor de eindselectie. |
| Q4 wordt bij overname identiek gelezen, het vergelijkende Q2 verandert van 691 in 812 | Eén herlezing herstelt Q2 naar 691. PostgreSQL bewaart de 812 met intrekreden `vervangen`. De identiek herleverde Q4 behoudt zijn bewijs en slaagt met de nieuwe run voor de eindselectie. |
| Een herlezing laat de foute vergelijking weg, een volgende geeft opnieuw 812 | De eerder actieve 812 blijft zichtbaar voor de controle. De proef stopt met exit 1 na twee herlezingen. |

### Gewijzigde bestanden

- `backend/src/aimm/application/{bootstrap,http,use_cases}.py`
- `backend/src/aimm/evidence/{api,contracts,adapters/postgres}.py`
- `backend/tests/test_documentcijfers_integration.py`
- `frontend/src/generated/{openapi.json,api.ts}` en `frontend/src/lib/api-client.ts`
- `scripts/verify-rapporten-zoeken-live.sh`
- `.ai/features/.archive/lease-definitie/implementation/report.md`

### Controles

| Commando | Exit | Log onder `artifacts/` | Uitkomst |
|---|---:|---|---|
| `sh scripts/verify-select.sh 60abcad` | 0 | `lease-r7-select.log` | Laag 1, integratiesuite, F2.6 en invoerbehoud geselecteerd. |
| `LEASE_RUN=lease-r7-f1-baseline sh artifacts/lease-r6-pytest.sh tests/test_documentcijfers_integration.py -q -k herstelt_actieve_bulk` op de oude productiecode | 1 | `lease-r7-f1-baseline-20261118T034926Z.log` | Beide runs bleven na databaseherstel op `bezig`. |
| `LEASE_RUN=lease-r7-pytest sh artifacts/lease-r6-pytest.sh tests/test_documentcijfers_integration.py -q` | 0 | `lease-r7-pytest-20261118T035705Z.log` | `20 passed in 32.70s`, inclusief uitval tijdens de modelbeurt, uitval bij API-start en de gedeelde modelwachtrij. |
| `sh artifacts/lease-r7-replay.sh` | 0 | `lease-r7-replay-20261118T035429Z.log` | `5 passed in 28.57s`. De proef verwacht het conflict op de oude versie en controleert de herstelde scenario's hierboven. |
| `sh scripts/verify-invoerbehoud.sh` | 0 | `verify-invoerbehoud-20261118T035705Z.log` | Notitietekst en invoer in het open bevestigingsblok bleven bewaard. |
| `sh scripts/verify-f2.6.sh` | 0 | `verify-f2.6-20261118T035705Z.log` | Vier requests aan de nepleverancier voor import en nul extra requests bij lokaal lezen. |
| `sh scripts/api-types.sh` | 0 | `lease-r7-api-types.log` | OpenAPI en TypeScript opnieuw gegenereerd. |
| `ruff format`, `ruff check --fix`, `eslint --fix` op de gewijzigde code | 0 | sessie-uitvoer | Alle controles geslaagd op de gewijzigde bronbestanden. |
| `sh -n`, Python-compile van de ingebedde hulpen, vergelijking van de eindcontroles, spec-hash en `git diff --check` | 0 | `lease-r7-static.log` | Geldige syntaxis. De eindselectie en de lease- en ESEF-controles zijn bytegelijk aan `60abcad`. De spec-hash klopt. |

De eerste integratierun onderbrak ook een verbinding van de testfixture, waardoor de
volgende test niet kon starten. De definitieve test sluit alleen API-verbindingen.
De eerste F2.6-build wees op het vereiste veld in de clientparser. De parser leest
het veld nu met dezelfde validatie als de overige lijsten. Zie respectievelijk
`lease-r7-pytest-20261118T035436Z.log` en `verify-f2.6-20261118T035545Z.log`.
De volledige integratiesuite en `sh scripts/check.sh` zijn de serverchecks van deze lus.

### Resterende acceptatiegaten

- Meetbare acceptatie 4 vereist de betaalde Ahold-liveproef. De terugspeling gebruikt
  een synthetisch jaaranker en toont het gedrag van de bevestigingsberekening. Er is
  geen nieuwe betaalde proef gestart. Het leasebewijs op de echte ESEF-bron staat open.
- De terugspeling ondervond dat een correct vergelijkend cijfer een kwartaal al
  bruikbaar kan maken voordat het eigen kwartaalbericht wordt gelezen. Als de modelvraag
  die combinatie dan overslaat, faalt de proef op het vereiste bewijs uit het eigen
  rapport. De modelvraag en die eindvoorwaarde zijn behouden.
- Bij een blijvende afwijking na overname faalt het wegwerpdossier na twee herlezingen.
  De foutieve waarneming blijft in dat dossier actief zolang een figure-run van hetzelfde
  document haar niet vervangt.
- De uitvaltest bewijst de benodigde status en beide herleesroutes via HTTP. De
  specifieke knopstatus direct na database-uitval is niet in de browser bekeken.

Zelfcontrole: 2 punten hersteld (Correct: uitval beperkt tot API-verbindingen. Consistent:
de clientparser leest de herleveringen uit het gegenereerde API-contract).

---

## Herstel R6

Branch `delivery/run-169-lease-definitie`. De code is gecontroleerd op `75ae879`.
De [bevroren spec](../spec.md) is niet gewijzigd. Er is geen betaalde live-proef gestart.

### Oorzaken, wijzigingen en regressiebewijs

| Bevinding | Oorzaak en herstel | Waargenomen regressiebewijs |
|---|---|---|
| R6-F1 | De lifespan probeerde onderbroken runs één keer af te sluiten. Was PostgreSQL toen onbereikbaar, dan kwam er geen tweede poging en bleven de runs op `bezig`. Nu legt het API-proces zijn starttijd vast. Zolang het afsluiten niet gelukt is, probeert een dependency op de routers van Documenten het vóór elk verzoek opnieuw. De opslag zet alleen runs op `mislukt` die vóór die starttijd begonnen (`started_at < :before`). Een run van het huidige proces blijft dus lopen, en herhalen is veilig. De toegangscontrole blijft vóór de dependency liggen, in de middleware. De frontend is ongewijzigd: na het herladen leest de pagina Documenten, en dat sluit de oude runs af. | `test_lease_definitie_na_een_herstart_blokkeren_open_runs_niet`, nu met database-uitval. Een run van het vorige proces staat op `bezig`. De nieuwe app start terwijl de database onbereikbaar is: de lijst geeft 503. Na het herstel start eerst een run van dit proces. Het eerstvolgende verzoek toont dan de oude run als `mislukt` ("onderbroken door een herstart"), terwijl de nieuwe run op `bezig` blijft en daarna `gereed` wordt. Daarna start "Alle cijfers opnieuw lezen" weer (202) en eindigt op `gereed`. Een late uitkomst van de oude run schrijft niets. Op de oude productiecode faalt de test: de oude run blijft `bezig`. |
| R6-F2 | Alleen een figure-run van hetzelfde document kan een automatische waarde intrekken; dat is een beschermde invariant. Een document met een afgewezen bedrag in het dossier blijft daarom actief en geeft een conflict. R5 beschermde alleen de vervolgkandidaten. Nu loopt "Rapporten zoeken" in een zoekdossier: dezelfde ondernemingsnaam, de echte ISIN en dezelfde kalender, zonder ESEF of EODHD. Zonder documenten zijn alle tien kalenderperioden open, net als in het dossier, dus de zoekvraag is gelijk. Het dossier krijgt de proef-ISIN `NLAIMPROEF17`, want een ISIN is uniek. Elke kandidaat, uit de zoekrun of uit een vervolgzoekbeurt, wordt in het zoekdossier getoetst (`toetsen`, `aanvullen`). Alleen een passende kandidaat komt in het dossier (`overnemen`) en wordt daar opnieuw getoetst. Wijkt die tweede lezing af, dan leest de documentroute "Cijfers opnieuw lezen" hem hoogstens twee keer opnieuw. Een lezing met het juiste bedrag vervangt de afwijkende waarde ("vervangen"). `matches_quarter` eist nu dat elke actieve automatische waarde van het document voor dat kwartaal uit de laatste run komt. Blijft de lezing afwijken, dan faalt de proef met een reden. De begrenzing (2 kwartalen, 2 zoekbeurten, 3 URL's), alle leasecontroles en de aansluiting op het ESEF-jaar zijn ongewijzigd. | Zie de terugspeling hieronder. |

**Terugspeling R6-F2 met de echte bevestigingsberekening.** `artifacts/lease_r6_replay_test.py`
draait de ingebedde API-hulp van het script tegen de echte API en PostgreSQL, voor de oude
scriptversie (`be18f4c`) en de nieuwe. De zoek-CLI, de webbron en de modellezer zijn
nagebootst, zonder echte requests. Een jaardocument levert Q1 723, Q3 748, Q4 733 en het jaar
2.895, als jaaranker. Het juiste Q2-bericht toont 691 (Q2 2025) en 1.414 (H1 2025).

| Scenario | Oud | Nieuw |
|---|---|---|
| Eerste zoekrun levert voor 2025-Q2 een bericht met 812; een vervolgzoekbeurt vindt 691 | 812 en 691 beide actief, `REGEL\|resultaat_voor_belasting\|2025-Q2\|conflict\|nee`. `quarter_run` koos wel de juiste run. | `PROEF\|2025-Q2\|afgewezen\|…ahold-h1-2025.txt\|zoekrun`, daarna `passend` en `KANDIDAAT\|2025-Q2\|toegevoegd\|…\|overname`. In het dossier staat alleen 691 actief; Q1 tot en met Q4 zijn `leidend\|ja`. |
| Tweede lezing na overname neemt de H1-kolom (1.414), de herlezing 691 | De hulp stopt met "wijkt af van de proef"; 1.414 blijft actief, Q1 tot en met Q4 `nee`. | `HERLEZING\|2025-Q2\|…`, daarna `KANDIDAAT … overname`. 1.414 is ingetrokken met reden "vervangen", alleen 691 is actief; Q1 tot en met Q4 `leidend\|ja`. |
| Ook elke herlezing neemt 1.414 | — | Na twee herlezingen stopt de hulp met "blijft afwijken van de proef" (exit 1). Zie de resterende gaten. |

### Gewijzigde bestanden

- `backend/src/aimm/application/http.py`
- `backend/src/aimm/application/use_cases.py`
- `backend/src/aimm/evidence/api.py`
- `backend/src/aimm/evidence/adapters/postgres.py`
- `backend/tests/test_documentcijfers_integration.py`
- `scripts/verify-rapporten-zoeken-live.sh`
- `.ai/features/.archive/lease-definitie/implementation/report.md`

### Controles

| Commando | Exit | Log | Uitkomst |
|---|---:|---|---|
| `sh scripts/verify-select.sh be18f4c` | 0 | `artifacts/lease-r6-select.log` | `check.sh`, integratiesuite en `verify-f2.6.sh` geselecteerd. |
| `sh artifacts/lease-r6-pytest.sh tests/test_documentcijfers_integration.py -q -k herstart` op de oude productiecode | 1 | `artifacts/lease-r6-pytest-20261118T032915Z.log` | `1 failed`: de oude run bleef `bezig` na databaseherstel. |
| Zelfde, op `8cdd3f0` | 0 | `artifacts/lease-r6-pytest-20261118T032840Z.log` | `1 passed`. |
| `sh artifacts/lease-r6-replay.sh` | 0 | `artifacts/lease-r6-replay-20261118T033455Z.log` | `5 passed`, uitvoer als in de tabel hierboven. Wegwerpproject en tijdelijke kopieën opgeruimd. |
| `sh artifacts/lease-r6-pytest.sh tests/test_documentcijfers_integration.py tests/test_identity_integration.py -q` op `75ae879` | 0 | `artifacts/lease-r6-pytest-20261118T033605Z.log` | `22 passed in 27.04s`. |
| `sh scripts/check.sh` op `75ae879` | 0 | `artifacts/lease-r6-check.log` | `LAAG 1 GESLAAGD`: mypy zonder fouten in 123 bestanden, 424 unit-tests geslaagd, 10 importcontracten gehouden, API-typen actueel. |
| `sh scripts/verify-f2.6.sh` op `75ae879` | 0 | `artifacts/verify-f2.6-20261118T033605Z.log` | `F2.6 VERIFICATIE GESLAAGD`, 4 leveranciersrequests voor de import en geen extra bij lokaal lezen. |
| `uv run --locked ruff format`, `ruff check --fix .`, `mypy` (backend) | 0 | uitvoer in deze sessie | Geen bevindingen. |
| `sh -n` en Python-parse van de drie ingebedde helpers; de shellregels voor ontbrekende kwartalen en overname op nagebootste uitvoer | 0 | uitvoer in deze sessie | Syntaxis geldig; een afgewezen kwartaal wordt een vervolgkwartaal, en dezelfde URL wordt één keer overgenomen. |

De volledige integratiesuite draait de server in de lus.

### Resterende acceptatiegaten

- Meetbare acceptatie 4 staat open. Er is in R6 geen betaalde live-proef gestart. Het
  zoekdossier en de overname zijn alleen in de terugspeling aangetoond.
- Blijft het model in het dossier na twee herlezingen afwijken, dan blijft dat bedrag in het
  wegwerpdossier actief en faalt de proef met een reden. Zonder een nieuwe figure-run van
  hetzelfde document kan geen route een automatische waarde intrekken (beschermde invariant).
- Elke kandidaat kost nu een extra figure-run: één in het zoekdossier en één in het
  dossier, plus hoogstens twee herlezingen bij een afwijking. Dat verlengt de live-proef.
- Het dossier van de live-proef heeft de proef-ISIN `NLAIMPROEF17`; de echte ISIN staat op het
  zoekdossier. Met `--keep` ziet de eigenaar dat in het dossier.
- De knop en de status per document zijn nog niet in de browser beoordeeld.

Zelfcontrole: 1 punt hersteld (Correct: de terugspeling pakte de PROEF-regels verkeerd uit;
het script zelf was niet geraakt).

---

## Eerder verslag — herstel R5

Branch `delivery/run-169-lease-definitie`. De code is gecontroleerd op `c2a0140`.
De [bevroren spec](../spec.md) is niet gewijzigd. Er is geen betaalde live-proef gestart.

### Servermeting #2307 (`sh scripts/check.sh`, exit 1)

De werkelijke fout was een mypy-fout in de test van R4:
`tests/test_documentcijfers_integration.py:455: Name "use_cases.FigureReader" is not defined`.
`use_cases` importeert `FigureReader` uit `aimm.evidence.api`, maar exporteert die naam niet
opnieuw. Onder `strict = true` geldt `no_implicit_reexport`, dus mypy kent de naam via
`use_cases` niet. Python zelf vindt het attribuut wel, daarom slaagde pytest.
Het lokale `artifacts/check.log` verklaart de meting niet: het is van 02:16 UTC, vóór de
R4-commit van 02:43 UTC, en telt 122 in plaats van 123 bronbestanden. `check.sh` is in R4 na
de laatste wijziging niet opnieuw gedraaid.
Herstel: de test importeert `FigureReader` rechtstreeks uit `aimm.evidence.api`. Er is geen
controle verzwakt.

### Oorzaken, wijzigingen en regressiebewijs

| Bevinding | Oorzaak en herstel | Waargenomen regressiebewijs |
|---|---|---|
| R5-F1 | Runs op `bezig` kregen nooit een einde als het API-proces tijdens de bulkherlezing wegviel. Documenten schakelt beide knoppen terecht uit zolang een run `bezig` is. De lifespan van de API zet nu bij de start elke run op `bezig` op `mislukt` met reden "onderbroken door een herstart" (`use_cases.interrupt_figure_runs`). Alleen het API-proces draait figure-runs, met één uvicorn-proces (`docker/backend.Dockerfile`). Een onbereikbare database houdt de start niet tegen. De proceslock en de controle op ingehaalde runs blijven ongewijzigd. Zo blijft de bescherming tegen dubbele modelbeurten tijdens normale verwerking bestaan. | `test_lease_definitie_na_een_herstart_blokkeren_open_runs_niet`: een bulkstart blijft op `bezig` staan. Na de start van een nieuwe app (`with _client(runtime)`) toont de documentlijst `mislukt`, en een nieuwe bulkherlezing loopt tot `gereed`. Een late uitkomst van de onderbroken run schrijft niets en roept het model niet aan. `test_lease_definitie_bulk_en_losse_herlezing_delen_de_modelwachtrij` blijft groen. |
| R5-F2 | R4 liet een ingetrokken rapport via de gewone herleesroute nieuwe waarden vastleggen. Nu krijgt een ingetrokken document een vraag zonder combinaties, dus geen modelbeurt. `record_figure_run` legt bij een ingetrokken document geen enkel voorstel vast, ook als het model cijfers teruggeeft. Alleen de versieregel trekt nog oude automatische waarnemingen in. | `test_lease_definitie_ingetrokken_rapport_levert_geen_nieuwe_waarde`: het rapport wordt tijdens de modelbeurt ingetrokken en het model levert `leaseaflossingen` en `leasebetalingen`. De run is `gereed` met 0 geaccepteerd. De enige automatische waarneming is de oude, met reden "vervangen na nieuwe catalogusversie". `test_lease_definitie_herleest_ingetrokken_documenten` blijft groen: de handmatige waarneming, de keuze en het snapshot blijven gelijk. |
| R5-F3 | Het brontype werd alleen bij de start gecontroleerd. Nu beslist het actuele brontype ook in `figure_request`, vóór de modelaanroep, en onder de exclusieve documentlock in `record_figure_run`. Is het document geen jaarverslag of kwartaalbericht meer, dan wordt de run `mislukt` met reden "het document is geen jaarverslag of kwartaalbericht meer". Er verandert dan geen waarneming. | `test_lease_definitie_een_geplande_run_van_een_presentatie_levert_geen_cijfers[False/True]`: een ingeplande bulkrun waarvan het document vóór of tijdens de modelbeurt `presentatie` wordt. Beide eindigen `mislukt`, zonder automatische waarneming. Vóór de beurt volgt geen modelaanroep, tijdens de beurt precies één. |
| R5-F4 | `aanvullen` voegde een vervolgkandidaat direct aan het dossier toe. Een afgewezen bedrag bleef daar actief en conflicteerde met de juiste bron. Nu maakt het script één proefdossier: dezelfde ondernemingsnaam, een geldige proef-ISIN `NLAIMPROEF17` en dezelfde kalender via `fiscal_calendar`, maar zonder ESEF of EODHD. Een vervolgkandidaat wordt eerst daar gelezen. Alleen bij een passend kwartaalbedrag en een passende pagina komt hij in het dossier, waar `matches_quarter` opnieuw controleert. Wijkt de tweede lezing af, dan faalt de proef met een reden. De begrenzing (2 kwartalen, 2 zoekbeurten, 3 URL's) en alle leasecontroles zijn ongewijzigd. | Zie de terugspeling hieronder. |

**Terugspeling R5-F4 met de echte bevestigingsberekening.** `artifacts/lease_r5_replay_test.py`
draait de ingebedde API-hulp van het script (`kwartalen`, `proefdossier`, `aanvullen`, `waarden`)
tegen de echte API en PostgreSQL. De zoek-CLI, de webbron en de modellezer zijn nagebootst.
Er zijn geen echte requests. De zoekbeurt levert eerst een bericht met 812 mln voor 2025-Q2,
daarna het juiste bericht met 691 mln. Een jaardocument levert Q1 723, Q3 748, Q4 733 en het
jaar 2.895. Het jaar speelt de rol van het jaaranker. Dezelfde proef draait op de oude
scriptversie (`19f1fc9`) en de nieuwe.

| Versie | Waargenomen uitvoer van `waarden` voor het dossier |
|---|---|
| Oud | `REGEL\|resultaat_voor_belasting\|2025-Q2\|conflict\|nee`, met `BRONWAARDE … document\|812000000` en `…\|691000000`. Q1, Q3 en Q4 zijn `één bron\|nee`. `quarter_run` koos wel de juiste run. Dat bewijst dat een juiste selectie het conflict niet voorkomt. |
| Nieuw | `PROEF\|2025-Q2\|afgewezen\|…ahold-h1-2025.txt`, daarna `PROEF\|…\|passend` en `KANDIDAAT\|2025-Q2\|toegevoegd`. Q1 tot en met Q4 zijn `leidend\|ja`, met `JAARSOM\|resultaat_voor_belasting\|2025-Q2\|2025\|2895000000`. Alleen `BRONWAARDE … document\|691000000` staat in het dossier. 812 mln staat alleen in het proefdossier. Er waren vier modelbeurten: het jaar, twee proeven en de herlezing in het dossier. |

### Gewijzigde bestanden

- `backend/src/aimm/evidence/api.py`
- `backend/src/aimm/evidence/adapters/postgres.py`
- `backend/src/aimm/application/use_cases.py`
- `backend/src/aimm/application/http.py`
- `backend/tests/test_documentcijfers_integration.py`
- `scripts/verify-rapporten-zoeken-live.sh`
- `.ai/features/.archive/lease-definitie/implementation/report.md`

### Controles

| Commando | Exit | Log | Uitkomst |
|---|---:|---|---|
| `sh scripts/verify-select.sh d0d785e` | 0 | `artifacts/lease-r5-select.log` | `check.sh`, integratiesuite en `verify-f2.6.sh` geselecteerd. |
| `sh artifacts/lease-r5-pytest.sh tests/test_documentcijfers_integration.py -k "herstart or levert_geen_nieuwe_waarde or presentatie_levert_geen_cijfers"` op de oude productiecode | 1 | `artifacts/lease-r5-rood-20261118T030026Z.log` | `4 failed`: run bleef `bezig`, het ingetrokken rapport accepteerde 2 waarden en beide presentatieruns werden `gereed`. |
| Zelfde proefscript, `tests/test_documentcijfers_integration.py tests/test_identity_integration.py` | 0 | `artifacts/lease-r5-groen-20261118T030130Z.log` | `22 passed in 28.51s`. Het wegwerpproject is opgeruimd. |
| `sh artifacts/lease-r5-replay.sh` | 0 | `artifacts/lease-r5-replay-20261118T030933Z.log` | `2 passed`, uitvoer als in de tabel hierboven. Het wegwerpproject en de tijdelijke kopieën in `backend/tests` zijn opgeruimd. |
| `sh scripts/check.sh` op `c2a0140` | 0 | `artifacts/lease-r5-check.log` | `LAAG 1 GESLAAGD`. mypy meldt geen fouten in 123 bestanden, 424 unit-tests slaagden en er zijn 10 importcontracten. |
| `sh scripts/verify-f2.6.sh` op `c2a0140` | 0 | `artifacts/verify-f2.6-20261118T031031Z.log` | `F2.6 VERIFICATIE GESLAAGD`, met 4 requests voor de import en geen extra requests tijdens lokaal lezen. Het wegwerpproject is opgeruimd. |
| `uv run --locked ruff format .`, `ruff check --fix .`, `mypy`, `lint-imports` (backend) | 0 | uitvoer in deze sessie | Geen bevindingen. |
| `sh -n scripts/verify-rapporten-zoeken-live.sh` | 0 | uitvoer in deze sessie | Syntaxis geldig. |

De volledige integratiesuite draait de server in de lus.

### Resterende acceptatiegaten

- Meetbare acceptatie 4 staat open. Er is in R5 geen betaalde live-proef gestart. Het
  proefdossier en de dubbele lezing van een geaccepteerde vervolgkandidaat zijn alleen in de
  terugspeling aangetoond. Leest het model hetzelfde bericht in het dossier anders dan in de
  proef, dan faalt de proef met een reden. Het afwijkende bedrag telt dan wel in het dossier.
- Een vervolgkandidaat kost nu een extra figure-run in het proefdossier, en bij acceptatie nog
  één in het dossier.
- Kandidaten uit de oorspronkelijke zoekrun komen, zoals in het product, direct in het
  dossier. Alleen de vervolgkandidaten van stap 3b gaan via het proefdossier.
- De knop en de status per document zijn nog niet in de browser beoordeeld. De frontend is in
  R5 ongewijzigd: na een herstart toont de lijst `mislukt`, waardoor de knoppen weer werken.

Zelfcontrole: 2 punten hersteld (Correct: een boekjaar in het proefdossier kan alleen via de
CLI-route en niet via de API; Consistent: geprobeerde URL's van een proef tellen ook bij de
volgende vervolgzoekvraag).

---

## Eerder verslag — herstel R4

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
- `.ai/features/.archive/lease-definitie/implementation/report.md`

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
- `.ai/features/.archive/lease-definitie/implementation/report.md`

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

<!-- promptmanager-loop-run-trace run=169 -->
## Runspoor looprun #169

Dit runspoor vat het opgeslagen bewijs van looprun #169 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 169
- Keten: `Implementation loop`
- Branch: `delivery/run-169-lease-definitie` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `01050ba3362b`, spec `0af814335255`

### Release

- Releasecommit: `877d570e3199`
- Mergecommit: `a1b8ee05997f`
- Gedeployde commit: `a1b8ee05997f`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `01050ba3362b`, spec `0af814335255`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `01050ba3362b`, spec `0af814335255`
- Eerdere controlerondes: 7

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `fea8610561c3`, spec `0af814335255`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #2282): controles green in 223 s, review in 119 s
- Reviewronde 2: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `a54ad84b5edf`, spec `0af814335255`, bevindingen: 6
  - hoog: P1-F1 blijft open: eerst leverde 2024-Q2 voor beide begrippen 462000000 EUR, terwijl op 39e97dd het eigen kwartaalbericht alleen leasebetalingen leverde en de proef stopte doordat 2025-Q2 naar hetzelfde document verwees als 2025-Q3, waardoor alle vier kwartalen van 2025 onbruikbaar bleven en de oor…
  - kritiek: De knop ‘Waarneming intrekken’ verschijnt ook bij automatische waarnemingen en de API voert die intrekking uit, terwijl de beschermde invariant dit voorbehoudt aan een figure-run van hetzelfde document.
  - hoog: Bij een catalogusupgrade kan een geldige gebruikerskeuze voor bijvoorbeeld automatische kwartaalomzet vervallen doordat de keuze de combinatie tijdens het samenstellen van de modelvraag bruikbaar houdt, waarna de run haar ongevraagde bronwaarneming intrekt.
  - hoog: Een identieke waarde die versie N+1 opnieuw levert blijft gekoppeld aan de run onder N, waardoor een volgende run onder diezelfde N+1 de zojuist bevestigde waarde alsnog zonder vervanging intrekt als het model haar weglaat.
  - hoog: De live-proef controleert per kwartaal alleen 'usable', zodat zij ook kan slagen wanneer de jaarsom steunt op een documentjaarwaarde en de vereiste aansluiting op het ESEF-jaar ontbreekt.
  - middel: Als alleen leaseaflossingen gevraagd worden, kan het instructiewoord ‘never’ een geldige hoofdsom onder ‘Repayment of lease liabilities’ onderdrukken wanneer de rente apart in een toelichting staat, omdat de prompt de uitzondering voor die uitsplitsing geen voorrang geeft en de bestaande test de mo…
- Reviewronde 3: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `d408b1d104c0`, spec `0af814335255`, bevindingen: 4
  - hoog: De versieregel laat een gekozen automatische 'leaseaflossingen' voor 2025-Q1 actief wanneer N+1 die waarde niet opnieuw levert, terwijl de specificatie voorschrijft dat de waarneming wordt ingetrokken en de keuze bewaard blijft.
  - hoog: De live-proef zoekt elk kwartaalbericht één keer en breekt vóór de leasecontrole af wanneer de kandidaat voor 2025-Q2 hetzelfde bestand oplevert als die voor Q3, zoals in de eerdere proef gebeurde, waardoor zij de ontbrekende Q2-waarde niet kan herstellen.
  - hoog: Een gelijktijdige verwijdering tussen de bulkselectie en de documentlock geeft HTTP 500 en draait ook de starts voor de overige documenten terug, terwijl een wijziging naar 'presentatie' tussen de brontypecontrole en de lock alsnog een figure-run voor dat document kan starten.
  - middel: Een tweede klik tijdens de achtergrondverwerking kan parallelle modelbeurten starten en laat zelfs ingehaalde runs die nog in de eerste wachtrij staan het model aanroepen, omdat de runstatus pas na die aanroep wordt gecontroleerd.
  - Tegelijk met de controles (item #2295): controles green in 199 s, review in 328 s
- Reviewronde 4: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `09f569a2f8be`, spec `0af814335255`, bevindingen: 4
  - hoog: Een geldige keuze voor bijvoorbeeld automatische kwartaalomzet houdt de combinatie bruikbaar tijdens het samenstellen van de modelvraag, waardoor die run het cijfer niet opnieuw kan leveren en de catalogusupgrade de waarneming intrekt en de keuze laat vervallen, ook als het document hetzelfde corre…
  - hoog: Een ingetrokken jaarverslag of kwartaalbericht krijgt geen bulkherlezing en een losse herlezing stopt vóór de versieregel, waardoor een oude automatische leaseaflossing uit dat document actief blijft en ook niet handmatig kan worden ingetrokken.
  - hoog: De herstelzoekvraag voor 2025-Q2 sluit eerder afgewezen URL’s niet uit en stopt bij de eerste HTTP 201 vóór controle van het kwartaal, zodat de proef opnieuw vóór de leasecontrole kan stranden op een herhaalde URL of een verkeerd bericht terwijl een eerdere proef de juiste bron vond.
  - middel: Tijdens een bulkherlezing blijft de losse herleesknop voor een document beschikbaar en kan die via de route buiten de proceslock een tweede modelbeurt starten terwijl de eerste nog loopt.
  - Tegelijk met de controles (item #2301): controles green in 199 s, review in 352 s
- Reviewronde 5: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `5dacf3b353e2`, spec `0af814335255`, bevindingen: 4
  - hoog: Als het API-proces tijdens een bulkherlezing wegvalt, blijven de opgeslagen runs op 'bezig' staan en schakelt de documentenlijst beide herleesknoppen blijvend uit, ook na het herladen van de pagina.
  - hoog: Een bulkherlezing kan uit een ingetrokken rapport opnieuw actieve cijfers toevoegen die in de bevestiging meetellen, terwijl de specificatie het bestaande herleesgedrag alleen uitbreidt met het intrekken van oude automatische waarnemingen.
  - hoog: Wie tijdens een bulkherlezing een wachtend kwartaalbericht naar 'presentatie' corrigeert, kan alsnog actieve cijfers uit die presentatie krijgen doordat de run het brontype bij het lezen en vastleggen niet opnieuw controleert.
  - hoog: Als de live-proef een vervolgkandidaat voor 2025-Q2 afwijst wegens een verkeerd kwartaalbedrag, blijft dat bedrag actief en kan het met het bedrag uit het alsnog gevonden juiste bericht conflicteren, waardoor de proef vóór de leasecontrole strandt.
  - Tegelijk met de controles (item #2307): controles red in 173 s, review in 270 s
- Reviewronde 6: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `efb4f647de05`, spec `0af814335255`, bevindingen: 2
  - hoog: Als PostgreSQL tijdens de eenmalige herstelpoging bij de API-herstart onbereikbaar is, blijven de oude runs na databaseherstel op 'bezig' staan en blijven beide herleesknoppen ook na het herladen van de pagina uitgeschakeld.
  - hoog: Een kandidaat uit de eerste zoekrun kan een verkeerd kwartaalbedrag actief achterlaten in het hoofddossier, waardoor ook na toevoeging van het juiste bericht het kwartaalconflict blijft bestaan en de live-proef vóór de leasecontrole strandt.
  - Tegelijk met de controles (item #2313): controles green in 193 s, review in 193 s
- Reviewronde 7: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `1f33f1c5e75b`, spec `0af814335255`, bevindingen: 2
  - hoog: Als PostgreSQL tijdens een bulkherlezing zowel het opslaan van de uitkomst als het registreren van de fout verhindert, blijft de run ook na databaseherstel en het herladen van de pagina op 'bezig' staan en blijven beide herleesknoppen uitgeschakeld tot de API herstart.
  - hoog: Een eerste zoekkandidaat met het juiste bedrag voor 2025-Q4 en een verkeerd bedrag voor 2025-Q2 passeert de selectie en de overname, waardoor de live-proef na toevoeging van het juiste Q2-bericht alsnog op het kwartaalconflict strandt vóór de leasecontrole.
  - Tegelijk met de controles (item #2319): controles green in 150 s, review in 275 s
- Reviewronde 8: rol `[Loop] Review`, provider `claude`, model aangevraagd `gpt-6.2-sol`, uitgevoerd claude-opus-5-5, oordeel PASS, score 8, gecontroleerde versie inhoud `01050ba3362b`, spec `0af814335255`, bevindingen: 1
  - middel: In de live-proef kan een correct cijfer voor hetzelfde boekjaar uit een ander document de vraag aan het eigen kwartaalbericht onderdrukken: sluiten bijvoorbeeld 2025-Q1 tot en met Q4 uit een Q4-bericht via de jaarsom, dan vraagt figure\_request resultaat\_voor\_belasting voor het eigen Q2-bericht niet…

### Acceptatieproeven

- Versie `b0e3505414dd`: AFKEUREN
  - P1-F1: Expected: Het script eindigt met exitstatus 0. Leasebetalingen zijn bruikbaar voor 2024-Q1 tot en met 2025-Q4. Geen actieve automatische leaseaflossingen zijn gelijk aan leasebetalingen van hetzelfde kwartaal. Observed: Het script eindigde met exitstatus 1. Alle acht leasekwartalen waren bruikbaar.…
- Versie `877d570e3199`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-18 05:29:49: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
