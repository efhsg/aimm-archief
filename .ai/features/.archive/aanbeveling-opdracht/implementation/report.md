# Uitvoering aanbevelingsopdracht

## Herstelronde R3 — 29 november 2026

R3-F1 is hersteld. De geaccepteerde spec is ongewijzigd.

| Eis / bevinding | Waarom deze nu geldt | Gericht bewijs |
|---|---|---|
| R3-F1 / Resultaat 2–3 | Ziet de statuslezing `gereed` nadat de passages nog ontbraken, dan herleest `_wacht_op_passages` eenmaal de laatste opdracht, actualiteit en passages in een nieuwe korte transactie. Pas daarna mag de foutreden over ontbrekende passages volgen. | De bestaande Ahold-overlapproef heeft nu ook `tussen_lezingen`: synchronisatie laat de Q3-extractie committen na de eerste passagelezing en vóór de statuslezing. Die variant faalde vóór herstel (geen adviesbeurt) en slaagt daarna. Beide afrondingsmomenten leveren uitsluitend voor de nieuwste opdracht `gereed`, één adviesbeurt en precies één aanbeveling. Het opgeslagen Q3-citaat heeft dezelfde tekst, vindplaats en extractierevisie als de gebruikte passage. |
| Beschermde invarianten en begrensd wachten | De bestaande deadline van 180 seconden en slaap buiten de transactie blijven behouden; de extra herlezing is begrensd tot één keer. HTTP en adviesbeurt blijven buiten transacties. | De bestaande wachtvarianten voor succes, extractiefout, timeout en ingehaald worden slagen. De extra variant `gereed_zonder_passages` toont dat ook na herlezing zonder passages geen advies wordt opgeslagen en de bestaande foutreden volgt. |
| OpenAPI-afwijking #4013 | `frontend/src/generated/` is opnieuw gegenereerd met `sh scripts/api-types.sh`; beide bestanden volgen nu de actuele OpenAPI-export. | `sh scripts/api-types.sh --check` slaagt. |

### Uitgevoerde controles

Definitieve controles eindigden met exitstatus 0. `uv`-commando's zijn vanuit
`backend` uitgevoerd, overige vanuit de worktree-root.

| Commando | Resultaat | Log |
|---|---|---|
| `docker compose build test` | Verse testimage gebouwd | `artifacts/r3-build.log` |
| `docker compose run --rm -T test uv run --locked pytest -o addopts= tests/test_aanbevelingsopdracht_integration.py -q --tb=short` | 4 PostgreSQL-integratietests geslaagd, inclusief beide overlapmomenten en API-/rapportbehoud | `artifacts/r3-integratie.log` |
| `uv run --locked pytest -o addopts= tests/test_aanbevelingsopdracht.py -q --tb=short` | 39 eenheidstests geslaagd | `artifacts/r3-unit.log` |
| `uv run --locked mypy` | Geen fouten in 191 bronbestanden | `artifacts/r3-mypy.log` |
| `uv run --locked ruff check src/aimm/application/aanbevelingsopdracht.py tests/test_aanbevelingsopdracht.py tests/test_aanbevelingsopdracht_integration.py` | Geslaagd | `artifacts/r3-lint.log` |
| `uv run --locked ruff format --check src/aimm/application/aanbevelingsopdracht.py tests/test_aanbevelingsopdracht.py tests/test_aanbevelingsopdracht_integration.py` | 3 bestanden correct geformatteerd | `artifacts/r3-format.log` |
| `sh scripts/api-types.sh` | Beide API-bestanden gegenereerd | `artifacts/r3-api-types.log` |
| `sh scripts/api-types.sh --check` | Geen drift | `artifacts/r3-api-check.log` |

De regressieproef vóór herstel eindigde bewust met exitstatus 1:
`docker compose run --rm -T test uv run --locked pytest -o addopts= tests/test_aanbevelingsopdracht_integration.py -k 'nieuwste_opdracht and tussen_lezingen' -q --tb=short`;
log `artifacts/r3-regressie-rood.log`. `git diff --check` slaagt. Een eerste
gerichte lint-/formatcontrole vroeg nog om de bestaande testuitzondering uit
te breiden voor de extra parameter en één regel te formatteren; dit is hersteld.

Gewijzigd: `backend/src/aimm/application/aanbevelingsopdracht.py`,
`backend/tests/test_aanbevelingsopdracht.py`,
`backend/tests/test_aanbevelingsopdracht_integration.py`,
`frontend/src/generated/api.ts`, `frontend/src/generated/openapi.json` en dit verslag.
De genoemde `project/aimm_development_standards.md` bestaat niet; de actuele
codestandaard uit `.claude/rules/coding-standards.md` en `ARCHITECTURE.md` is gevolgd.

Volledige controles, live-acceptatie en onafhankelijke herreview blijven zoals
opgedragen bij de vaste serverroute; hun nieuwe resultaat is nog onbekend.
De zwaarste uitgevoerde regressie is de PostgreSQL-keten met twee Ahold-opdrachten
en de Q3-commit precies tussen passagelezing en statuslezing. De proef gebruikt
de bestaande testprovider en testwebbron, geen echte live-provider.

## Herstelronde R2 — 29 november 2026

R2-F1 t/m R2-F3 en de mypy-fout uit servercheck #4005 zijn hersteld.
De onderstaande uitvoering hoort bij deze worktree; oudere bewijzen verderop
zijn historisch. De spec is niet gewijzigd.

| Bevinding / eis | Wijziging en reden | Bewijs in deze ronde |
|---|---|---|
| R2-F1 / Resultaat 1, Meetbare acceptatie | De live-proef geeft de geselecteerde provider door en verwerkt de drie retourwaarden. Zij voert de automatisch samen met de run opgeslagen opdracht uit, maakt geen tweede opdracht en controleert hetzelfde opdracht-ID tot status `gereed`. De bestaande Q3-tekst-, bron- en citaatcontroles blijven staan. De PDF-controles op `ADVIES · O` en vier koppen in `verify-ahold-keten-live.sh` zijn ongewijzigd. | Syntaxcontrole geslaagd; aanroep en retourcontract nagelezen. De echte provider-/PDF-keten is in deze ronde uitdrukkelijk niet uitgevoerd; die blijft voor de geplande live-stap. |
| R2-F2 / Resultaat 1 | `analyse_in_dossier` bouwt het antwoord binnen de bestaande transactie. `nieuwe_analyse` retourneert het complete antwoord met run en opdracht; na commit plant HTTP direct de achtergrondtaak zonder databaseherlezing. Iedere fout bij antwoordopbouw draait ook run en opdracht terug. | `test_opdrachtopslagfout_rolt_run_terug_en_post_kan_opnieuw[antwoord]`: tijdelijke leesfout geeft 500 zonder nieuwe run of opdracht; daarna 201 met uitgevoerde opdracht (terminale foutreden door ontbrekende actualiteit), vervolgens 200 met hetzelfde opdracht-ID. Precies één nieuwe run en één opdracht. De bestaande opslagfoutvariant slaagt ook. |
| R2-F3 / Resultaat 1–3, 5 | Periodedekking blijft afzonderlijk van passagebeschikbaarheid. Ontbreken passages van het vereiste nieuwste document terwijl de extractie `bezig` is, dan wacht de opdracht maximaal 180 seconden met korte leestransacties. Zij hergebruikt die extractie en leest telkens laatste opdracht, actualiteit en passages opnieuw vóór de adviesbeurt. Wachten, HTTP en LLM blijven buiten transacties; terminale extractiefout, ontbrekende passages of timeout leveren geen advies op. | `test_nieuwste_opdracht_wacht_op_q3_extractie_van_oudere_opdracht`: oude opdracht voegt Q3 toe, extractie wacht tot de nieuwste opdracht dekking heeft gelezen en op passages wacht. Daarna één zoekbeurt, één extractie, één adviesbeurt met Q3, één aanbeveling en uitsluitend de nieuwste opdracht `gereed`. Vier eenheidsvarianten toetsen gereed, extractiefout, timeout en ingehaald worden; wachten en providerbeurt controleren de transactiegrens. |
| Servercheck #4005 / ReportFinder | Beide testzoekers typeren `provider` als `Literal["codex", "claude"]`, volgens de bestaande poort. | Mypy: geen fouten in 191 bronbestanden. |

### Uitgevoerde controles

Alle definitieve onderstaande commando's eindigden met exitstatus 0. Commando's
met `uv` zijn vanuit `backend` uitgevoerd, overige vanuit de worktree-root.

| Commando | Resultaat | Log |
|---|---|---|
| `docker compose build test` | Verse testimage gebouwd | `artifacts/r2-build.log` |
| `docker compose run --rm -T test uv run --locked pytest -o addopts= tests/test_nieuwe_analyse_integration.py tests/test_aanbevelingsopdracht_integration.py -q --tb=short` | 6 PostgreSQL-integratietests geslaagd; beide overlapproeven, beide rollbackvarianten, bestaande API- en rapportproeven | `artifacts/r2-integratie.log` |
| `uv run --locked pytest -o addopts= tests/test_aanbevelingsopdracht.py -q --tb=short` | 38 eenheidstests geslaagd | `artifacts/r2-unit.log` |
| `uv run --locked mypy` | Geen fouten in 191 bestanden | `artifacts/r2-mypy.log` |
| `uv run --locked ruff check <zeven gewijzigde Python-bestanden onder backend>` | Geslaagd | `artifacts/r2-lint.log` |
| `uv run --locked ruff format --check <dezelfde zeven bestanden>` | 7 bestanden correct geformatteerd | `artifacts/r2-format.log` |
| Python `compile` op `scripts/aanbeveling-live-proef.py` | Syntax geldig, geen live-aanroep | `artifacts/r2-live-script-syntax.log` |

De eerste gerichte lint-/typecontrole meldde nog importvolgorde, een te grote
functie en een testimport zonder expliciete export. Die zijn gecorrigeerd met
een kleine wachthelper en een module-import; de definitieve controles slagen.
Volledige laag 1, volledige integratiesuite en live-ketenproef blijven zoals
opgedragen voor de geplande serverstappen. Het volledige acceptatieresultaat
van deze ronde is daarom nog onbekend. De zwaarste uitgevoerde regressie is de
PostgreSQL-keten met twee overlappende opdrachten en vertraagde Q3-extractie.

### Gewijzigde bestanden

- `scripts/aanbeveling-live-proef.py`: provider, drie retourwaarden, automatische opdracht en ID-controle.
- `backend/src/aimm/application/analysis_read.py`: antwoordopbouw in een bestaande dossiertransactie.
- `backend/src/aimm/application/nieuwe_analyse.py`: compleet antwoord atomair met run en opdracht.
- `backend/src/aimm/application/http.py`: achtergrondtaak direct na commit, zonder herlezing.
- `backend/src/aimm/application/aanbevelingsopdracht.py`: begrensd wachten en opnieuw toetsen van opdracht, actualiteit en passages.
- `backend/tests/test_nieuwe_analyse_integration.py`: antwoordleesfout, rollback en herhaling.
- `backend/tests/test_aanbevelingsopdracht_integration.py`: vertraagde Q3-extractie en providerannotaties.
- `backend/tests/test_aanbevelingsopdracht.py`: wachten buiten transacties, fout, timeout en inhalen.
- `.ai/features/.archive/aanbeveling-opdracht/implementation/report.md` en `project/aimm_todo.md`: bewijs en voortgang.

## Mergevoorbereiding — 29 november 2026

Op verzoek van de Supervisor is uitsluitend in
`backend/tests/test_nieuwe_analyse_integration.py` de controle op de automatisch
gestarte opdracht verplaatst: direct na de bestaande snapshotcontrole, vóór de
herhaalde POST. De assertie op rekenversie 7 blijft op de runbranch staan.
`test_nieuwe_analyse_via_http` behoudt de controles op status `mislukt`, een
gevulde foutreden en dezelfde opdracht na herhaling. Productgedrag is niet gewijzigd.

De alleen-lezen driewegvergelijking gebruikte `git merge-file -p` met tijdelijke
bestandskopieën binnen deze worktree, zonder index, branches of refs te wijzigen:

- Runbranch HEAD: `2e3168f1c2b0d7b8beb845d4d7513424bddbda04`.
- Main: `80a8a2a7c9a46d689d7271f981d212924f51f972`.
- Gemeenschappelijke basis: `c8e19aaf1edec9409142345dfd5579327701c63a`.
- Vóór verplaatsing: exit 1, één conflictblok.
- Na verplaatsing: exit 0, geen conflictmarkers. De samengevoegde tekst bevat
  rekenversie 8 uit main en behoudt alle genoemde opdrachtcontroles in de
  gevraagde volgorde. De controle op de werkboom bevestigt rekenversie 7.
- Log: `artifacts/aanbeveling-opdracht-merge-vergelijking.log`.

Gewijzigde bestanden in deze ronde: de genoemde integratietest en dit verslag.
Er zijn in deze ronde geen gedragstests uitgevoerd. PromptManager verzorgt de
feitelijke samenvoeging en daarna de serverchecks en onafhankelijke review op
het samengevoegde resultaat; die resultaten zijn nog onbekend. De eerdere
uitvoeringsbewijzen hieronder zijn historisch en niet opnieuw uitgevoerd.

## Herstelronde R1 — 29 november 2026

R1-F1, R1-F2 en R1-F3 zijn gericht hersteld. Onderstaande resultaten zijn in
deze worktree uitgevoerd; het oudere bouwverslag daaronder is historisch bewijs
en is in deze ronde niet opnieuw volledig uitgevoerd.

| Bevinding / eis | Herstel en waarom de eis geldt | Uitgevoerde proef |
|---|---|---|
| R1-F1 / Resultaat 5 | De bestaande lijst met 15 weigeringen roept nu de echte CLI-parser en `cli._run` aan, die via `aanbeveling_vastleggen` schrijft. De overige velden en periodedekking zijn geldig, zodat onder meer de vreemde bron en positie `2.0` hun eigen fout raken. Na iedere weigering zijn aanbevelingen én citaten nog nul. De historische fixture blijft uitsluitend voor vooraf ingevulde oude adviezen en hun lees-/citaatproeven. | `test_onderbouwing_weigert_ongeldige_invoer_en_bewaart_tekst_vindplaats_en_revisie` slaagt. |
| R1-F2 / Resultaat 1 | Nieuwe run en automatische opdracht worden nu binnen dezelfde dossiertransactie opgeslagen. Een fout na de opdracht-INSERT draait beide terug. Een volgende POST maakt de run en opdracht alsnog; een verdere herhaling geeft dezelfde run zonder nieuwe opdracht. | `test_opdrachtopslagfout_rolt_run_terug_en_post_kan_opnieuw`: geïnjecteerde opslagfout geeft HTTP 500, geen nieuwe run en geen opdracht; daarna 201 en 200 met precies één nieuwe run en één opdracht. |
| R1-F3 / Resultaat 1–2 | Het controleren van de laatste opdracht en het starten van haar zoekrun delen nu één transactie met een rijslot op de opdracht. Een oudere opdracht kan daardoor geen zoekrun meer starten nadat de nieuwere opdracht is vastgelegd. Zoekprovider, ophalen, extractie en adviesbeurt blijven buiten deze transactie. | `test_ingehaalde_opdracht_kan_nieuwere_q3_zoektocht_niet_afbreken`: twee overlappende Ahold-opdrachten met uitsluitend ontbrekende 2026-Q3-dekking. De oude wacht vóór de zoekstart, de nieuwe wacht in de zoeker totdat de oude stopt. Er volgt één zoekbeurt en één aanbeveling; de nieuwste opdracht eindigt `gereed`. |

De overlapproef gebruikt PostgreSQL, de echte achtergrond-use-case, een testzoeker,
een aangeleverde Q3-tekst via `FakeWeb` en een testschrijver. De gesimuleerde
peildatum is 4 december 2026, wanneer Q3 volgens de bestaande actualiteitsregel
verwacht wordt. Dit is geen nieuwe live-provider- of eigenaaracceptatieproef.

### Controles van deze herstelronde

Alle onderstaande definitieve controles eindigden met exitstatus 0:

| Commando vanuit de worktree-root | Uitkomst | Log |
|---|---|---|
| `docker compose build test` | Testimage gebouwd | `artifacts/r1-build.log` |
| `docker compose run --rm -T test uv run --locked pytest -o addopts= tests/test_onderbouwing_integration.py::test_onderbouwing_weigert_ongeldige_invoer_en_bewaart_tekst_vindplaats_en_revisie tests/test_nieuwe_analyse_integration.py::test_opdrachtopslagfout_rolt_run_terug_en_post_kan_opnieuw tests/test_aanbevelingsopdracht_integration.py::test_ingehaalde_opdracht_kan_nieuwere_q3_zoektocht_niet_afbreken -q --tb=short` | 3 regressieproeven geslaagd | `artifacts/r1-gericht.log` |
| `docker compose run --rm -T test uv run --locked pytest -o addopts= tests/test_onderbouwing_integration.py tests/test_nieuwe_analyse_integration.py tests/test_aanbevelingsopdracht_integration.py -q --tb=short` | 9 betrokken integratietests geslaagd, inclusief bestaand HTTP-, CLI- en rapportgedrag | `artifacts/r1-integratie.log` |
| `cd backend && uv run --locked pytest -o addopts= tests/test_aanbevelingsopdracht.py -q --tb=short` | 34 eenheidstests geslaagd, inclusief providerbeurt buiten transactie | `artifacts/r1-unit.log` |
| `uv run --locked ruff check <de zeven gewijzigde Python-bestanden>` vanuit `backend` | Geslaagd | `artifacts/r1-lint.log` |
| `uv run --locked ruff format --check <de zeven gewijzigde Python-bestanden>` vanuit `backend` | 7 bestanden correct geformatteerd | `artifacts/r1-format.log` |
| `git diff --check` | Geslaagd vóór deze verslagaanvulling | Runspoor |
| `sha256sum .ai/features/.archive/aanbeveling-opdracht/spec.md` | Ongewijzigd: `38ce00dff2f18d80c45901cc53d5715516cd9e0c0bca1cde4a7fb5deda21e68c` | Runspoor |

De eerste proefruns faalden door onjuiste proefopzet (verwachte exception in
plaats van HTTP 500 en een kalender zonder Q3); die zijn gecorrigeerd. De drie
regressieproeven en vervolgens alle negen betrokken integratietests slagen.
Volledige laag 1, de volledige integratiesuite en live-/eigenaaracceptatie blijven
in deze ronde aan de server, zoals gevraagd. Geen resterende bekende bevinding
binnen R1-F1–F3; het volledige serverresultaat is nog onbekend.

### Gewijzigde bestanden in deze herstelronde

- `backend/src/aimm/application/aanbevelingsopdracht.py`: opdrachtstart binnen bestaande transactie.
- `backend/src/aimm/application/nieuwe_analyse.py`: run en automatische opdracht atomair bewaren.
- `backend/src/aimm/application/http.py`: achtergrondtaak plannen met de samen opgeslagen opdracht; bewaakte zoekstart gebruiken.
- `backend/src/aimm/application/use_cases.py`: laatste opdracht controleren en zoekrun starten onder hetzelfde rijslot.
- `backend/tests/test_onderbouwing_integration.py`: bestaande weigeringen via de echte CLI.
- `backend/tests/test_nieuwe_analyse_integration.py`: opslagfout en herhaalde POST.
- `backend/tests/test_aanbevelingsopdracht_integration.py`: overlappende opdrachten met ontbrekende Q3-dekking.
- `.ai/features/.archive/aanbeveling-opdracht/implementation/report.md`: dit uitvoeringsbewijs.
- `project/aimm_todo.md`: verwijzing naar het herstelbewijs.

## Eerdere bouwronde (historisch)

Gebouwd: een achtergrondopdracht na een nieuwe analyse (201), handmatig opnieuw
te starten met 202. Application bewaart de laatste opdracht; Equity Intelligence
bewaart het advies. Alleen de laatst gestarte opdracht kan haar advies schrijven.
De migratie 0030 voegt opslag toe zonder bestaande aanbevelingen te herschrijven.

## Resultaat per eis

| Eis | Waarom de eis nu geldt | Bewijs |
|---|---|---|
| 1 — Start, status en eigenaar | De bestaande analyseroute start alleen bij 201. De handmatige route controleert aandeel en run vóór het starten. Advies, citaten en gereed-status worden onder hetzelfde opdrachtslot opgeslagen. | `test_nieuwe_analyse_via_http` toetst automatisch starten en geen herstart bij 200. `test_api_202_404_en_rapport_na_mislukte_herpoging` toetst 202, 401 en 404 zonder opdracht bij een ander aandeel. `test_ingehaald_tijdens_beurt_schrijft_geen_advies` toetst de laatste schrijver. |
| 2 — Actualiteit op P | P komt uit de opgeslagen run. Bij ontbrekende actualiteit gebruikt de worker de bestaande zoekrun op P, extraheert nieuwe documenten en toetst opnieuw. Blijvende veroudering schrijft alleen een foutstatus met reden. | `test_veroudering_zoekt_en_toetst_opnieuw`, de faalgevallen in `test_mislukt_met_reden_en_zonder_advies` en ketenstap `actualiteit`. |
| 3 — Invoer | De beurt krijgt opgeslagen koersdatum en modeluitkomsten, plus passages met document-ID, positie en extractierevisie. Evidence beperkt de passages tot verwachte perioden in het venster, nieuwste eerst, maximaal 300.000 tekens. | `test_prompt_bevat_opgeslagen_model_en_passages`, `test_passages_nieuwste_eerst_alleen_verwacht_en_maximaal_300000_tekens` en de echte Ahold-beurt. |
| 4 — Uitvoer | De bestaande read-only CLI-startroute levert één JSON-beurt zonder tools. AIMM schrijft de auteur van de providerbeurt. Vier oordelen, volgdatum en numerieke drempel, volledige aannames en voorwaardelijke afwijking staan in het uitvoercontract. | `test_geslaagde_provider_auteur_citaten_en_status`, `test_numerieke_volgdrempel_blijft_leesbaar_bij_opslag` en de echte provideruitvoer. |
| 5 — Geldigheid en citaten | CLI en worker gebruiken dezelfde invoercontrole en `aanbeveling_vastleggen`. Alle bronregels, koppen, volgdatum, afwijking, nieuwste periode en q-toets worden vóór opslag gecontroleerd. Citaten moeten overeenkomen met de gebruikte tekst en revisie; fouten draaien de adviestransactie terug. | Normaal- en faalgevallen in `test_aanbevelingsopdracht.py`; API/CLI-integratie; bestaande R2-bronweigeringen; vergelijking van een echt Q3-aannamecitaat in de keten. |
| 6 — Analyse | De kaart toont opstellen/herhalen, starttijd en foutreden. Polls worden na mutaties vernieuwd zodat een ouder antwoord geen nieuwe opdrachtstatus terugzet. Oude tekstaannames en nieuwe gestructureerde aannames blijven leesbaar. | De echte Chromium-proef toetst starttijd, foutreden, beide aannameformaten en 375 px zonder horizontale paginascroll. Typen, lint en invoerbehoud slagen. |
| 7 — Rapport | Het rapport blijft de nieuwste opgeslagen aanbeveling lezen. Een mislukte herpoging schrijft geen nieuw advies en verdringt het bestaande advies dus niet. De bestaande terugval blijft aanwezig. Historische rapport- en back-upproeven vullen oude adviezen vooraf. | API-integratie bewijst hetzelfde advies en dezelfde PDF na mislukking. De browserproef toetst opnieuw PDF 200 na de handmatige herpoging; R2 en de terugvalproeven slagen. |

## Uitgevoerde controles

De productcode is gecontroleerd op `b52b2586e8265fbae79b78ba9af5acccbd3ff8ec`.
Alle onderstaande commando's eindigden met exitstatus 0.

| Commando | Uitkomst | Log onder `artifacts/` |
|---|---|---|
| `sh scripts/check.sh` | 752 eenheidstests; formattering, lint, mypy, importgrenzen, frontendtypen/lint en API-typendrift geslaagd | `aanbeveling-check.log` |
| `uv run --locked pytest tests/test_aanbevelingsopdracht.py -q` vanuit `backend` | 34 gerichte tests geslaagd; inbegrepen in laag 1 | `aanbeveling-gericht.log` |
| Gerichte PostgreSQL-opdracht hieronder | 32 tests geslaagd | `aanbeveling-integratie-eind.log` |
| `sh scripts/verify-test-databases.sh` | Database-afbakening en terugvalproeven geslaagd | `verify-test-databases-20261129T211909Z.log` |
| `sh scripts/verify-f2.6.sh` | Leveranciers- en historische bronproeven geslaagd | `verify-f2.6-20261129T211909Z.log` |
| `sh scripts/verify-invoerbehoud.sh` | Chromium-invoerbehoud geslaagd | `verify-invoerbehoud-20261129T213717Z.log` |
| `sh scripts/verify-backup.sh` | Back-up/herstel, inclusief historisch advies en beslissing, geslaagd | `verify-backup-20261129T213717Z.log` |
| `PROMPTMANAGER_TASK_PATH=.ai/features/.archive/aanbeveling-opdracht sh scripts/verify-ahold-keten-live.sh --acceptatie` | Alle geselecteerde ketenstappen geslaagd, inclusief `aanbeveling`, `advies`, `usdadvies`, `r2advies`, `tekstruimte` en `voorpagina` | `verify-ahold-keten-live-20261129T213717Z.log` |
| `docker compose run --rm -T --no-deps e2e node --input-type=module - <security_id> <run_id> < artifacts/aanbeveling-browser.mjs` | Echte API/browserketen, zonder nagebootste antwoorden; voortgang, foutreden, behoud en oude tekst gecontroleerd | `aanbeveling-browser.log` |
| `sh scripts/verify-select.sh --check`, `git diff --check` en shellsyntaxcontroles | Koppelingen en syntax geldig | Uitvoer in het runspoor |

De gerichte PostgreSQL-opdracht was:

```sh
docker compose run --build --rm test uv run --locked pytest \
  tests/test_aanbevelingsopdracht_integration.py \
  tests/test_nieuwe_analyse_integration.py \
  tests/test_runopslag_integration.py \
  tests/test_onderbouwing_integration.py \
  tests/test_rapport_integration.py -q
```

## Zwaarste praktijkproef

Ahold-run `9f8f16c0-d407-4b35-9066-199c784fd736` heeft snapshotpeildatum
28 november 2026. De opdracht werd **gereed in 28 seconden**, met auteur
`AIMM · claude claude-sonnet-5-5 · 2026-11-29`.
De broncontrole omvat het echte [Q3-bericht van 2026](https://media.aholddelhaize.com/media/voehurnq/ahold-delhaize-q3-2026-interim-report.pdf).
Van een dragende aanname zijn tekst, pagina 2 en extractierevisie
`c3592280-e853-4497-9358-4ff386676eb3` vergeleken met de gebruikte passage.
PDF-pagina 1 bevat `ADVIES · O` en alle vier opgeslagen onderbouwingskoppen.

De daaropvolgende browserproef startte handmatig een herpoging in de API zonder
AI-login. De kaart toonde ‘Wordt opgesteld’ met lokale starttijd, daarna ‘mislukt’
met de concrete loginreden. Het eerdere advies bleef identiek, gestructureerde
aannames bleven zichtbaar en de rapportaanvraag gaf 200. Ook een vooraf gevuld
advies met oude tekstaannames was in Analyse leesbaar. Voor de eerste GET na de
POST gebruikte de proef één seconde netwerklatentie, zonder responsinhoud te
vervangen. De proef leest paginatekst en gebruikt geen screenshots.

## Aandachtspunten

- De zoekprovider kan een gevraagd bericht weglaten: één eerdere zoekbeurt miste Q3.
  De opdracht weigert bij blijvende ontbrekende actualiteit een advies op te slaan.
- Het in de rol genoemde `project/aimm_development_standards.md` bestaat niet in
  deze bronversie. De aanwezige `.claude/rules/coding-standards.md`, projectconfiguratie
  en het Securities-patroon zijn gevolgd.
- De spec is ongewijzigd; SHA-256 blijft
  `38ce00dff2f18d80c45901cc53d5715516cd9e0c0bca1cde4a7fb5deda21e68c`.

## Gewijzigde bestanden

- `.ai/features/.archive/aanbeveling-opdracht/implementation/report.md`
- `ARCHITECTURE.md`
- `backend/migrations/versions/0030_aanbevelingsopdrachten.py`
- `backend/src/aimm/application/aanbeveling_contracts.py`
- `backend/src/aimm/application/aanbeveling_invoer.py`
- `backend/src/aimm/application/aanbeveling_prompt.py`
- `backend/src/aimm/application/aanbeveling_validatie.py`
- `backend/src/aimm/application/aanbevelingsopdracht.py`
- `backend/src/aimm/application/adapters/aanbevelingen.py`
- `backend/src/aimm/application/analysis_decisions.py`
- `backend/src/aimm/application/analysis_read.py`
- `backend/src/aimm/application/bootstrap.py`
- `backend/src/aimm/application/cli.py`
- `backend/src/aimm/application/http.py`
- `backend/src/aimm/application/use_cases.py`
- `backend/src/aimm/equity_intelligence/adapters/postgres.py`
- `backend/src/aimm/equity_intelligence/api.py`
- `backend/src/aimm/equity_intelligence/contracts.py`
- `backend/src/aimm/evidence/actualiteit.py`
- `backend/src/aimm/evidence/adapters/claude.py`
- `backend/src/aimm/evidence/adapters/codex.py`
- `backend/src/aimm/evidence/api.py`
- `backend/src/aimm/evidence/contracts.py`
- `backend/tests/conftest.py`
- `backend/tests/legacy_advies_fixture.py`
- `backend/tests/test_aanbevelingsopdracht.py`
- `backend/tests/test_aanbevelingsopdracht_integration.py`
- `backend/tests/test_nieuwe_analyse_integration.py`
- `backend/tests/test_onderbouwing_integration.py`
- `backend/tests/test_rapport_integration.py`
- `backend/tests/test_runopslag_integration.py`
- `frontend/src/components/security-analyses.tsx`
- `frontend/src/generated/api.ts`
- `frontend/src/generated/openapi.json`
- `frontend/src/lib/api-client.ts`
- `project/aimm_todo.md`
- `scripts/aanbeveling-live-proef.py`
- `scripts/aanbeveling-proef.py`
- `scripts/verify-ahold-keten-live.sh`
- `scripts/verify-backup.sh`

<!-- promptmanager-loop-run-trace run=244 -->
## Runspoor looprun #244

Dit runspoor vat het opgeslagen bewijs van looprun #244 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 244
- Keten: `Implementation loop`
- Branch: `delivery/run-244-aanbeveling-opdracht` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `2ae1878188dc`, spec `38ce00dff2f1`

### Release

- Releasecommit: `3dced9fd133a`
- Mergecommit: `eeb38dec1bb4`
- Gedeployde commit: `eeb38dec1bb4`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `2ae1878188dc`, spec `38ce00dff2f1`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `2ae1878188dc`, spec `38ce00dff2f1`
- Eerdere controlerondes: 3

### Hoofdbranch

- Conflict met hoofdbranch `80a8a2a7c9a4` vóór de review in `backend/tests/test_nieuwe_analyse_integration.py`
- Hoofdbranch `80a8a2a7c9a4` samengevoegd vóór de review: merge `726fc3aefa31`
- Controles op het samengevoegde resultaat (item #4005): uitkomst red
- Hoofdbranch `23ace72fc503` samengevoegd vóór de review: merge `7c4326cf4c35`
- Controles op het samengevoegde resultaat (item #4013): uitkomst red

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `f025e8da6582`, spec `38ce00dff2f1`, bevindingen: 3
  - hoog: De bestaande weigeringstoetsen voor onder meer een bron van een ander aandeel en bronpositie 2.0 roepen nu alleen de gekopieerde testfixture aan, waardoor ze groen blijven als 'aimm aanbeveling vastleggen' die invoer ten onrechte opslaat en de meetbare eis ‘Behoud de bestaande weigeringstoetsen’ ni…
  - hoog: Als bij een toegelaten Ahold-snapshotvariant de database na de runcommit uitvalt tijdens het opslaan van de opdracht, geeft de herhaalde POST 200 voor dezelfde opgeslagen run zonder ooit automatisch een opdracht te starten, terwijl Resultaat 1 die start bij een nieuw aangemaakte run vereist.
  - hoog: Bij twee opdrachten voor dezelfde Ahold-run met ontbrekende Q3-dekking kan de ingehaalde opdracht alsnog haar zoekrun starten zodra de nieuwere al zoekt, waardoor ze die zoektocht afbreekt en de nieuwste opdracht ‘mislukt’ opslaat voordat Q3 binnenkomt, in strijd met Resultaat 1 dat alleen de laats…
  - Tegelijk met de controles (item #3983): controles green in 82 s, review in 186 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `1a04831781a1`, spec `38ce00dff2f1`, bevindingen: 3
  - hoog: De verplichte Ahold-ketenstap uit Meetbare acceptatie stopt met 'TypeError' omdat de aanroep van 'nieuwe\_analyse' het nieuwe argument 'provider' mist, waardoor de proef geen gereed advies, Q3-citaat of PDF oplevert.
  - hoog: Bij een toegelaten Ahold-variant kan een databasefout tijdens de herlezing na de commit een opgeslagen opdracht permanent op ‘bezig’ laten staan, want de eerste POST plant de achtergrondtaak nog niet in en de herhaalde POST geeft 200 zonder die alsnog te starten, in strijd met Resultaat 1.
  - hoog: Bij twee opdrachten voor dezelfde Ahold-run kan de ingehaalde zoekrun Q3 na de tweede start als gedekt opslaan terwijl de extractie nog bezig is, waardoor de nieuwste opdracht het zoeken overslaat en volgens de bronvereiste van Resultaat 5 onvermijdelijk ‘mislukt’ opslaat, ook als de extractie daar…
  - Tegelijk met de controles (item #4005): controles red in 58 s, review in 115 s
- Reviewronde 3: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `0aeb8168fc5e`, spec `38ce00dff2f1`, bevindingen: 1
  - hoog: Bij twee opdrachten voor dezelfde Ahold-run kan de extractie van het 2026-Q3-bericht slagen tussen het ophalen van de passages en de tweede statuslezing, waarna de nieuwste opdracht bij extractiestatus ‘gereed’ toch ‘mislukt’ opslaat met ‘Geen passages uit de nieuwste verwachte periode’, zonder de …
  - Tegelijk met de controles (item #4013): controles red in 85 s, review in 82 s
- Reviewronde 4: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `2ae1878188dc`, spec `38ce00dff2f1`, bevindingen: geen bevindingen

### Acceptatieproeven

- Versie `3dced9fd133a`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-30 10:36:09: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
