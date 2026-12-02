# Bouwverslag — Gerichte herstelbeurt bij Eerste analyse

Gebouwd op 2 december 2026 voor [de bevroren spec](../spec.md).
De SHA-256 van de spec is ongewijzigd:
`96f48d95493ec80a85450808ba92e7b3edb11bdfdd1f8e129b5f0999f8b92f6f`.

## Gedrag en bewijs per requirement

| Requirement | Uitvoering | Bewijs in `backend/tests/test_eerste_analyse.py` |
|---|---|---|
| 1. Herstelvraag | De eerste vraag en het eerste uitvoerschema blijven gelijk. Het eerste leesbare JSON-object wordt vóór de inhoudelijke controles de basis. Daarna vraagt het herstel uitsluitend `wijzigingen_json`, met veldpad en waarde of verwijdering. De vorige uitvoer en alle door de bestaande controles gemelde redenen blijven in de vraag staan. Zonder leesbaar object blijft het volledige bestand nodig. | `test_gerichte_herstelbeurten_bouwen_voort_op_samengestelde_basis` controleert de schemaswitch en herstelvraag; `test_zonder_leesbare_basis_blijft_het_volledige_bestand_nodig` bewijst het onderscheid voor onleesbare JSON en een JSON-lijst. Bestaande prompt- en snapshotgevallen blijven groen. |
| 2. Toepassen | Een lijst wordt op een kopie toegepast, met de bestaande veldpadfuncties. Bestaande velden kunnen worden vervangen of verwijderd; ontbrekende velden worden herkend uit de bestaande aannamevorm. Een onbekend pad weigert de hele lijst. Een toepasbare lijst wordt de nieuwe basis vóór de bestaande controles, inclusief `analyse_run`. De ruwe basis behoudt de dividend-eenheden; de bestaande vertaling werkt op een diepe kopie van het geparseerde document. | De herstelketen vult eerst `opening.cash` aan en corrigeert daarna `scenarios[basis].jaren[1].payout`. Vergelijking van het volledige aannamebestand bewijst behoud van alle overige waarden en redenen. `test_onbekend_pad_verwerpt_ook_eerdere_wijzigingen_in_de_lijst` bewijst dat een eerdere cashwijziging niet doorlekt. `test_verwijderd_veld_ontbreekt_in_de_opgeslagen_aannames` bewijst verwijdering. Een ongeldige payout wordt met de bestaande validatiereden geweigerd. |
| 3. Grens en opslag | Hooguit drie providerbeurten. Succes slaat één volledig gevalideerd bestand op; drie weigeringen geven `mislukt`, de laatste reden en nul runs. | De herstelketen heeft een succes- en faalgeval. Het faalgeval eindigt met exact `scenarios[basis].jaren[1].payout vereist een eindig getal`, na de eerdere afwijkende cash- en payoutweigeringen. `test_een_run_of_laatste_weigering_zonder_run` behoudt het bestaande bewijs voor nul, twee en drie weigeringen. |

De zwaarste gerichte keten gebruikt vier scenario's met elk vijf volledige jaarinvoeren op
de schaal van een grootbedrijf. De echte use-case `analyse_run`, runberekening en herhaling
draaien achter de testprovider en opslagdubbel. Na drie beurten bevat één run beide
correcties en exact de overige oorspronkelijke aannames; herhaling geeft nul verschillen.

`test_replay_4635_met_gerichte_dividendcorrectie` gebruikt daarnaast de opgeslagen
Ahold-aannames en snapshotwaarden uit geval #4635. Alleen de twintig dividendvloeren
veranderen; de schaalweigering verdwijnt, één run wordt opgeslagen en herhaling geeft nul
verschillen. De bestaande tests voor dividend-eenheden, schaalgrens, financieringstekort en
uitsluitend het startsnapshot lezen blijven groen.

## Gewijzigde bestanden

- `backend/src/aimm/application/eerste_analyse.py`: basis en schema per beurt beheren;
  samengesteld bestand door het bestaande validatie- en opslagpad voeren.
- `backend/src/aimm/application/eerste_analyse_herstel.py`: herstelvorm, instructie en
  atomair toepassen; ontbrekende veldnamen uit `Invoer` herkennen zonder nieuwe waardecontrole.
- `backend/src/aimm/analytics/runs.py`: uitsluitend de bestaande `veldpad` en `lijstpad`
  expliciet exporteren, zodat Application het bestaande formaat via de publieke ingang gebruikt.
- `backend/tests/test_eerste_analyse.py`: gerichte gedragstests, historische replay en
  testprovider voor wijzigingslijsten.
- `backend/tests/test_eerste_analyse_integration.py`: bestaande testleveringen laten
  herstellen met wijzigingslijsten; financiële verwachtingen en controles behouden.
- Dit verslag en `project/aimm_todo.md`: bouwadministratie.

Runopslag, rekenversies, rekenkern, routes en de eerste aannamevorm zijn niet gewijzigd.
De bestaande lokale bron- en snapshotroute blijft in gebruik.

## Uitgevoerde controles

Logs staan onder `artifacts/23-gerichte-herstelbeurt/` in deze worktree.

| Controle | Resultaat | Log |
|---|---|---|
| `uv run --locked pytest tests/test_eerste_analyse.py tests/test_marktgegevens.py -q` vanuit `backend` | Exit 0; **47 passed in 6.39s** | `unit.log` |
| Tegenproef: alleen `eerste_analyse.py` tijdelijk terug naar `HEAD`, nieuwe gedragstests draaien, implementatie terugzetten via `finally` | Pytest exit 1 zoals verwacht; **7 failed, 21 deselected**. Alle nieuwe gevallen falen zonder de implementatie. | `baseline-rood.log` |
| Ruff formatcontrole, Ruff lint en mypy op de vijf gewijzigde Python-bestanden | Exit 0; opmaak conform, lint schoon, geen typefouten | `bestanden.log` |
| `uv run --locked lint-imports` vanuit `backend` | Exit 0; **15 kept, 0 broken** | `snel.log` |
| `sh scripts/verify-select.sh` | Exit 0; laag 1 en betrokken integratietests geselecteerd | `selectie.log` |
| `git diff --check` | Exit 0 | Geen uitvoer |

Herhaalbare bestandscontroles vanuit `backend` (de variabele bevat exact de gecontroleerde paden):

```sh
herstelbestanden="src/aimm/analytics/runs.py src/aimm/application/eerste_analyse.py src/aimm/application/eerste_analyse_herstel.py tests/test_eerste_analyse.py tests/test_eerste_analyse_integration.py"
uv run --locked ruff format --check $herstelbestanden
uv run --locked ruff check $herstelbestanden
uv run --locked mypy $herstelbestanden
```

De tegenproef gebruikte:

```sh
uv run --locked pytest tests/test_eerste_analyse.py -q -k 'gerichte_herstelbeurten or onbekend_pad or zonder_leesbare_basis or verwijderd_veld or replay_4635_met'
```

## Herstel review #4827 — R1-F1 en R1-F2

| Bevinding | Concrete wijziging en bewijs |
|---|---|
| R1-F1 | `eerste_analyse.py` voert de bestaande controles uit op `deepcopy(basis)`, zonder JSON-tussenstap. Getaltypen blijven behouden en dividendvertaling wijzigt de ruwe herstelbasis niet. `_aannames` ontvangt nu het geparseerde document; de directe aanroepen in beide testbestanden volgen die interne signatuur. `test_decimale_h_behoudt_oorspronkelijke_validatiereden_zonder_run` levert expliciet JSON met `h: 5.0`: de eerste weigering bevat exact `h heeft een ongeldige waarde: Decimal('5.0')`; na drie weigeringen zijn er nul runs en is dit ook de laatste reden. |
| R1-F2 | `eerste_analyse_herstel.py` herkent het eerstvolgende ontbrekende lijstitem via de bestaande `lijstpad`-functie en de bestaande aannamevorm. Vervangen, aanvullen en verwijderen blijven op de werkkopie gebeuren; een onbekend pad weigert de gehele lijst. `test_ontbrekend_vijfde_jaar_aanvullen_met_een_veldpad` levert bij `n=5` en vier basisjaren alleen `scenarios[basis].jaren[5]`. Eén gevalideerde run is gelijk aan het volledige verwachte bestand, inclusief de eerste vier jaren; herhaling geeft nul verschillen. Het tweede geval weigert eerst dezelfde aanvulling gevolgd door een onbekend pad; de volgende beurt voegt jaar vijf alsnog precies één keer toe. |

De drie nieuwe regressiegevallen zijn vóór de productreparatie uitgevoerd en faalden
alle drie op de gemelde afwijkingen (**3 failed, 28 deselected**, pytest exit 1).
Na herstel zijn de gerichte controles op de laatste code uitgevoerd:

| Commando vanuit `backend`, tenzij anders vermeld | Resultaat | Log onder `artifacts/23-gerichte-herstelbeurt/` |
|---|---|---|
| `uv run --locked pytest tests/test_eerste_analyse.py -q -k 'decimale_h or ontbrekend_vijfde_jaar'` vóór reparatie | Exit 1, 3 regressiegevallen rood | `review-4827-rood.log` |
| `uv run --locked pytest tests/test_eerste_analyse.py tests/test_marktgegevens.py -q` | Exit 0, **50 passed in 7.97s**, inclusief bestaande herstelketens, Ahold-replay en startsnapshotgevallen | `review-4827-unit.log` |
| `uv run --locked ruff format --check $herstelbestanden`, `uv run --locked ruff check $herstelbestanden`, `uv run --locked mypy $herstelbestanden` | Alle drie exit 0; vier bestanden conform, lint schoon, geen typefouten | `review-4827-bestanden.log` |
| `uv run --locked lint-imports` | Exit 0, 15 kept, 0 broken | `review-4827-imports.log` |
| `sh scripts/verify-select.sh` vanuit de worktree-root | Exit 0; volledige controles geselecteerd voor de server | `review-4827-selectie.log` |

`herstelbestanden` bevat bij deze herstelbeurt exact:
`src/aimm/application/eerste_analyse.py src/aimm/application/eerste_analyse_herstel.py tests/test_eerste_analyse.py tests/test_eerste_analyse_integration.py`.
Daarnaast zijn dit verslag en de bestaande voortgangsregel in `project/aimm_todo.md` bijgewerkt.
`git diff --check` slaagt. De spec behoudt dezelfde SHA-256. Er zijn geen aanvullende
productwijzigingen of open bevindingen binnen R1-F1/R1-F2 vastgesteld.

## Herstel R2-F1 — ontbrekend basisscenario

Resultaat 2 geldt nu ook voor een volledig ontbrekend scenario in een bestaande
scenariolijst. `backend/src/aimm/application/eerste_analyse_herstel.py` leest de toegestane
rollen uit de itemvorm van `Invoer` en herkent hun paden via de bestaande `lijstpad`.
Een wijziging op `scenarios[basis]` voegt het ontbrekende basisscenario achteraan toe;
de andere scenario's behouden hun inhoud en volgorde. Er is geen nieuwe waardecontrole:
de bestaande validatie en `analyse_run` beoordelen het samengestelde bestand.
De toepassing blijft op een diepe kopie; een later onbekend pad weigert de hele lijst.

De enige toegevoegde regressietest,
`test_ontbrekend_basisscenario_aanvullen_met_een_rolpad` in
`backend/tests/test_eerste_analyse.py`, gebruikt de bestaande testprovider en het
grootbedrijfgeval met vier vijfjaarspaden. Beurt één mist alleen het basisscenario;
beurt twee levert uitsluitend dat scenario inclusief reden op `scenarios[basis]`.
Na exact twee beurten is de opdracht gereed met precies één run. Vergelijking van het
volledige aannamebestand bewijst behoud van de overige aannames; de providerbasis blijft
intact en herhaling geeft nul verschillen. De bestaande tests voor atomaire afwijzing,
ongeldige payout, ontbrekend vijfde jaar en historische Ahold-replay slagen eveneens.

| Commando vanuit `backend`, tenzij anders vermeld | Resultaat | Log onder `artifacts/23-gerichte-herstelbeurt/` |
|---|---|---|
| `uv run --locked pytest tests/test_eerste_analyse.py -q -k ontbrekend_basisscenario` vóór reparatie | Exit 1; **1 failed, 31 deselected**: drie beurten in plaats van twee | `review-r2-f1-rood.log` |
| `uv run --locked pytest tests/test_eerste_analyse.py -q` op de laatste code | Exit 0; **32 passed in 5.53s** | `review-r2-f1-unit.log` |
| `uv run --locked ruff format --check src/aimm/application/eerste_analyse_herstel.py tests/test_eerste_analyse.py` | Exit 0; twee bestanden conform | `review-r2-f1-format.log` |
| `uv run --locked ruff check src/aimm/application/eerste_analyse_herstel.py tests/test_eerste_analyse.py` | Exit 0; lint schoon | `review-r2-f1-lint.log` |
| `uv run --locked mypy src/aimm/application/eerste_analyse_herstel.py tests/test_eerste_analyse.py` | Exit 0; geen typefouten | `review-r2-f1-typen.log` |
| `sh scripts/verify-select.sh` vanuit de worktree-root | Exit 0; laag 1 en integratietests geselecteerd voor de server | `review-r2-f1-selectie.log` |

Daarnaast zijn dit verslag en de bestaande voortgangsregel in `project/aimm_todo.md`
bijgewerkt. `git diff --check` slaagt. De acceptatievoorbereiding uit bouw #4841 in
`scripts/verify-ahold-keten-live.sh` blijft ongewijzigd: `eersteanalyse` is gekoppeld aan
`23-gerichte-herstelbeurt` en heeft `marktbegrippen` als afhankelijkheid. De bevroren spec
is niet gewijzigd en heeft de hierboven vermelde geaccepteerde SHA-256. Geen resterende
bevinding binnen R2-F1 vastgesteld; volledige controles en de eigenaarproef blijven bij
de server en eigenaar.

## Open controles en bronverwijzing

`sh scripts/check.sh` en de PostgreSQL-integratiesuite zijn hier niet uitgevoerd: de
bouwopdracht laat de volledige runs aan de server. Hun uitkomst is hier onbekend.

Het in de rol genoemde `project/aimm_development_standards.md` bestaat niet in deze worktree.
De actuele coderegels uit `.claude/rules/coding-standards.md` en de verwijzingen in
`.claude/config/project.md` zijn gevolgd. Geen specprobleem vastgesteld.

<!-- promptmanager-loop-run-trace run=283 -->
## Runspoor looprun #283

Dit runspoor vat het opgeslagen bewijs van looprun #283 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 283
- Keten: `Implementation loop`
- Branch: `delivery/run-283-23-gerichte-herstelbeurt` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `973eaac74245`, spec `96f48d95493e`

### Release

- Releasecommit: `063d62da1a09`
- Mergecommit: `15f3884259da`
- Gedeployde commit: `15f3884259da`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `973eaac74245`, spec `96f48d95493e`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_url_integration.py tests/te…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `973eaac74245`, spec `96f48d95493e`
- Eerdere controlerondes: 4

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `8bd2c34f0fa9`, spec `d7e30e53b35f`, bevindingen: 2
  - hoog: De spec vereist dat de eerste beurt gelijk blijft en alle bestaande controles gelden, maar 'json\_tekst' zet '"h":5.0' vóór validatie om naar '"h":5', waardoor het testdossier direct 'gereed' werd met één opgeslagen run terwijl het oorspronkelijke validatiepad 'h heeft een ongeldige waarde: Decimal(…
  - hoog: Resultaat 2 vereist dat ontbrekende velden uit de aannamevorm per veldpad kunnen worden aangevuld, maar bij N=5 en vier basisjaren krijgt 'scenarios\[basis\].jaren\[5\]' met de geldige vijfde jaarinvoer de melding 'onbekend of niet bereikbaar veldpad', waarna de opdracht na drie beurten met nul runs ei…
  - Tegelijk met de controles (item #4825): controles green in 83 s, review in 128 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `54a16b2a257c`, spec `96f48d95493e`, bevindingen: 1
  - hoog: Resultaat 2 vereist dat ontbrekende velden via het bestaande veldpad worden aangevuld, maar bij een verder geldig dossier zonder basisscenario weigert AIMM het volledige ontbrekende scenario op 'scenarios\[basis\]' met 'onbekend of niet bereikbaar veldpad', waarna de opdracht na drie beurten eindigt …
  - Tegelijk met de controles (item #4842): controles green in 73 s, review in 81 s

### Acceptatieproeven

- Versie `d5dac14c3c1a`: AFKEUREN
- Versie `063d62da1a09`: AFKEUREN

### Eigenaarsbesluiten

- 2026-12-02 16:16:54: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
