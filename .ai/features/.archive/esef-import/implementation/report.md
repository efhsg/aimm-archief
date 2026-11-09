# ESEF-import — Uitvoering (run 109)

**Spec:** [spec.md](../spec.md), SHA-256 `6bbec5c2…6926d`, broncommit `f9c1c5d`.
**Branch:** `delivery/run-109-esef-import`. Geen review, merge of release in deze run.

## Resultaat

- **Contract** (`evidence/contracts.py`, `evidence/api.py`): de poort `ReportingSource` heeft
  nu ook `fetch_report(reference) -> ReportDelivery` (ruwe levering: payload, hash van de
  volledige download, ophaaltijd, requests en de identifiers van de onderneming in de
  feiten). `ReportReference` kreeg `data_location` (het te downloaden bestand) en
  `error_count`. `FinancialObservation` kreeg `period_start` en `report_id` (beide leeg bij
  EODHD). Nieuwe contracten `ReportImport`, `ReportOutcome` en `ReportsContent`; de dataset
  van een rapportage is `ReportDataset = Literal["esef"]`, los van `Dataset`, zodat de
  HTTP-typen en OpenAPI ongewijzigd blijven.
- **Normalisatie** (`evidence/normalization.py`, rekenkern): `tagged_financials(facts, table)`
  normaliseert getagde feiten met een mappingtabel per taxonomie (`een`, `som`, `terugval`),
  alleen jaarduren van 364 tot en met 371 dagen voor een stroom en datums voor een stand;
  gelijke feiten tellen één keer, een verschil binnen een rapportage of twee jaarduren met
  dezelfde einddatum maakt de levering ongeldig. Rapportages blijven gescheiden via
  `report_id`. `normalize("esef", …)` leest xBRL-JSON: concept op namespace (IFRS van elk
  jaar), alleen de aspecten concept/entiteit/periode/eenheid, exclusief einde naar inclusief,
  valuta alleen uit een geldige ISO 4217-eenheid, nil geeft niets, tekst is ongeldig met
  vindplaats. Tabel `IFRS_ESEF` volgens de spec, met de niet-gemapte posten en de
  capex-toelichting erbij.
- **Adapter** (`adapters/esef.py`): `find_reports` leest ook `json_url` en `error_count`;
  `fetch_report` downloadt het xBRL-JSON-bestand (één request, limiet 200 MB) en bewaart
  alleen `documentInfo` en de feiten met een eenheid. De transport kreeg een parameter
  `max_bytes` (EODHD blijft 20 MB).
- **Import** (`application/use_cases.py`, `Evidence`): `import_reports` vraagt altijd eerst
  het register, selecteert per periode-einde de laatst geregistreerde filing van de laatste
  vijf afgesloten boekjaren (`select_reports`), slaat actuele filings (30 dagen) over tenzij
  `force`, weigert een filing met registerfouten zonder request en haalt de rest buiten een
  transactie op. `Evidence.record_report` legt per filing levering, waarnemingen en
  importregel in één transactie vast; een andere LEI is een mislukte import met reden. Een
  fout bij het vastleggen van één filing wordt per filing gemeld; de andere gaan door.
  `Evidence.reports` / `company_reports` leest de actuele selectie zonder netwerk.
- **CLI**: `aimm import esef <effect-id> [--force] [--filing <filing-ID>]`; een regel per
  filing met uitkomst, download-hash, normalisatieversie en pakket; exit 1 zodra een filing
  mislukt, het register onbereikbaar is of er geen filings zijn.
- **Migratie 0011**: de datasetcontroles van `deliveries` en `imports` staan `esef` toe;
  `financial_observations` kreeg `period_start`, `report_id` en een controle
  `period_start <= provider_key`; de primaire sleutel is vervangen door een unieke sleutel
  `NULLS NOT DISTINCT` die de rapportage meetelt. Bestaande rijen veranderen niet.
- **Verify**: `scripts/verify-esef-live.sh` (nieuw) en één uitzonderingsregel in
  `scripts/verify-select.sh`, zoals de spec toestaat; `testing.md` noemt dezelfde uitzondering.
- **Documentatie**: README (sectie Gedeponeerde rapportages: ESEF-import), techstack
  (tweede bron), ARCHITECTURE.md (rapportage ophalen en het leespad).
- Niet gewijzigd: EODHD-normalisatie en `NORMALIZATION_VERSION`, HTTP-routes, OpenAPI en
  frontend, overige beschermde paden.

## Bewijs (werkboom, vóór de commit)

| Controle | Commando | Exit | Relevante uitvoer |
|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0 | `163 passed, 63 deselected`; `API-typen actueel`; `LAAG 1 GESLAAGD` |
| Integratiesuite | `docker compose run --build --rm test` | 0 | `63 passed, 163 deselected` |
| Eigenaartest stap 1 en 2 in de runner (zelfde Python-regel, met `uv run` in `backend/` op de echte download uit de hoofdmap) | `uv run --locked python -c "…normalize(\"esef\", …)…" …/aholddelhaize-2025-12-28-en.json` | 0 | 2025-12-28: 19 begrippen, `netto_omzet` 92352, `resultaat_voor_belasting` 2895, `leasebetalingen` 1944, `liquide_middelen` 3547, geen `inkoop_eigen_aandelen`; 2024-12-29: `netto_omzet` 89356, `handelsvorderingen` 2721, `kortlopende_beleggingen` 323, `liquide_middelen` 6157 |

## Bewijs op commit `b8b926b`

`sh scripts/verify-select.sh` selecteert `sh scripts/check.sh`,
`docker compose run --build --rm test` (beide hierboven groen; geen codewijziging sinds) en
`sh scripts/verify-f2.6.sh`.

| Controle | Commando | Exit | Relevante uitvoer |
|---|---|---|---|
| F2.6 (EODHD-import en leespad) | `sh scripts/verify-f2.6.sh` | 0 | `Bronversie b8b926bd…, werkboom schoon`; `F2.6 VERIFICATIE GESLAAGD`; opruimen volledig |
| Eigenaartest stap 3 (echt register, 2026-11-08) | `sh scripts/verify-esef-live.sh` | 0 | `Import esef filing 23719 (boekjaar tot 2025-12-28): gepubliceerd, 39 waarnemingen, 1 request(s)`, `download-hash b86b295989b062eb013ddc7277e1d3347ba15b0e864d710375511f015af86e25`, `normalisatieversie 1`; teruglezen met geblokkeerd netwerk: `WAARDE 23719 2025-12-28 netto_omzet 92352.0 23719 ifrs-full:Revenue 2024-12-30T00:00:00/2025-12-29T00:00:00`, `REQUESTS 0`; `VERIFICATIE GESLAAGD` |
| Omvang ruwe levering (runner, echte download uit de hoofdmap) | `EsefSource(...).fetch_report(...)` met een transport dat het bestand teruggeeft | 0 | 453 feiten, 119 736 bytes, entiteit `724500C9GNBV20UYRX36` |

De download-hash is gelijk aan die uit de ESEF-proef (`b86b295989b062eb…`).

De nieuwe tests: `tests/test_esef_normalization.py` (acceptatie 2, laag 1) en
`tests/test_esef_import_integration.py` (acceptatie 3 en 4: twee filings, herhaling, force,
nieuwe filing, vervanging en mislukte vervanging, verschuivend bereik, andere LEI en
registerfouten, gedeeltelijk succes met CLI-uitvoer en exit 1, onbereikbaar register en
mislukte download, lezen met geblokkeerd register, EODHD-rijen van vóór de migratie, en
het contract met een nep-SEC met twee rapportages in één levering).

## Zelfcontrole

2 punten hersteld (Correct): een commentaar stond bij de verkeerde regel, en een filing
zonder xBRL-JSON telde een request dat niet werd gedaan. Verder:

- Correct: de eerste migratietest kon de "voor"-toestand niet met de nieuwe code lezen;
  vervangen door rijen in de vorm van 0010 die na de migratie ongewijzigd teruglezen.
- Consistent: CLI-uitvoer, README en verify-script gebruiken dezelfde teksten
  (`Import esef filing …`, `download-hash`, `normalisatieversie`).
- Compleet: `grep` op `_read_limited` en `urllib_transport`: alle aanroepen bijgewerkt.
- YAGNI/KISS: geen HTTP-route of frontend (de spec houdt die ongewijzigd), geen apart
  importtabel; de rapportage-import gebruikt `evidence.imports` met de verwijzing in
  `parameters`.

## Herstel review 1 (R1-F1 t/m R1-F4)

- **R1-F1** (gelijke inhoud van een andere filing): een levering hoort nu bij één
  rapportage. `evidence.deliveries` kreeg in migratie 0011 de kolom `report_id`; de unieke
  inhoudssleutel telt die mee (`NULLS NOT DISTINCT`, dus gelijk voor EODHD).
  `Evidence.record_report` zoekt en bewaart de levering met het bron-ID van de filing; de
  EODHD-queries blijven letterlijk die van vóór 0011. Test: in de vervangingstest heeft B
  dezelfde inhoud als A en levert het leespad `report_id` en bronpad van B.
- **R1-F2** (geldbedrag zonder eenheid): de adapter bewaart naast de feiten met een
  eenheid ook elk feit met een gemapt concept (`normalization.esef_mapped`, op namespace),
  zodat de normalisatie het afkeurt. Test: omzet zonder eenheid plus geldige brutomarge
  geeft na `fetch_report` een ongeldige levering met de vindplaats.
- **R1-F3** (registerfouten bij een actuele filing): `import_reports` weegt de weigering
  van het register vóór de actualiteit. Test: zonder `--force` mislukt een eerder
  geïmporteerde filing met `error_count` 2.
- **R1-F4** (eigenaartest stap 1 en 2): de spec zelf kan ik niet wijzigen. Wel controleert
  `verify-esef-live.sh` nu ook alle waarden van stap 1 en 2 (19 begrippen voor 2025-12-28,
  de vier vergelijkende cijfers voor 2024-12-29) uit dezelfde echte filing, met de code van
  de branch en zonder bestand buiten Git. Open voor de eigenaar: stap 1 en 2 van de spec
  verwijzen nog naar de gemergde code en het bestand in de hoofdmap; voorstel is ze te laten
  vervallen ten gunste van stap 3.

### Bewijs herstel op commit `89e7dca`

`sh scripts/verify-select.sh` selecteert `check.sh`, de integratiesuite en `verify-f2.6.sh`.

| Controle | Commando | Exit | Relevante uitvoer |
|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0 | `164 passed, 63 deselected`; `LAAG 1 GESLAAGD` |
| Integratiesuite | `docker compose run --build --rm test` | 0 | `63 passed, 164 deselected` |
| F2.6 | `sh scripts/verify-f2.6.sh` | 0 | `Bronversie 89e7dcae…, werkboom schoon`; `F2.6 VERIFICATIE GESLAAGD` |
| Aansluitproef, met stap 1 en 2 | `sh scripts/verify-esef-live.sh` | 0 | `Bronversie 89e7dcae…, werkboom schoon`; `gepubliceerd, 39 waarnemingen`, `download-hash b86b2959…af86e25`, `normalisatieversie 1`; `REQUESTS 0`; 19 regels `WAARDE 23719 2025-12-28`, o.a. `netto_omzet 92352.0`, `resultaat_voor_belasting 2895.0`, `leasebetalingen 1944.0`, `liquide_middelen 3547.0`; voor 2024-12-29 `netto_omzet 89356.0`, `handelsvorderingen 2721.0`, `kortlopende_beleggingen 323.0`, `liquide_middelen 6157.0`; `VERIFICATIE GESLAAGD` |

Zelfcontrole herstel: 2 punten hersteld (Correct: de EODHD-query raakte onder schema 0010
de nieuwe kolom; Consistent: README noemt nu ook gemapte feiten zonder eenheid).

## Herstel review 2 (R2-F1, R2-F2)

- **R2-F1** (eigenaartest stap 1 en 2): niet met code te herstellen. Beide stappen draaien
  volgens de spec "met de gemergde code" in de hoofdmap, op een download in
  `/projects/aim/aimm/artifacts/` die de acceptatieseed niet maakt en die niet in Git mag.
  Vóór de merge heeft de hoofdmap (`f9c1c5d`) de ESEF-normalisatie nog niet. Alleen de
  eigenaar kan de spec aanpassen. Zonder codewijziging opnieuw uitgevoerd: hetzelfde
  commando met de code van deze branch (`uv run` in `backend/` van de worktree) op de
  bestaande download, exit 0, log `artifacts/eigenaar-stap1-2-20261108T232028Z.log`:
  19 begrippen voor 2025-12-28 met `netto_omzet` 92352, `resultaat_voor_belasting` 2895,
  `leasebetalingen` 1944 en `liquide_middelen` 3547, zonder `inkoop_eigen_aandelen`;
  voor 2024-12-29 `netto_omzet` 89356, `handelsvorderingen` 2721,
  `kortlopende_beleggingen` 323 en `liquide_middelen` 6157.
  Besluit nodig: stap 1 en 2 laten vervallen ten gunste van stap 3 (`verify-esef-live.sh`
  controleert dezelfde waarden), of ze na de merge laten uitvoeren.
- **R2-F2** (niet blokkerend): stap 3 vraagt netwerktoegang tot `filings.xbrl.org`. Dat
  staat zo in de spec; de proef slaagde op 2026-11-08 (zie hierboven).

## Herstel review 3 (R3-F1, R3-F2)

- **R3-F1** (eigenaartest stap 1 en 2): ongewijzigd ten opzichte van R2-F1 en niet met code
  te herstellen. De spec schrijft voor beide stappen een commando voor in de hoofdmap
  (`/projects/aim/aimm/backend`) op een download onder `/projects/aim/aimm/artifacts/`. Die
  download staat niet in Git en de acceptatieseed maakt hem niet. De bouwer mag `spec.md`
  niet wijzigen, dus de stappen blijven zoals ze zijn. Sinds `89e7dca` is alleen
  documentatie gewijzigd; het bewijs van R2-F1 met de branchcode blijft geldig. Besluit
  van Erwin nodig: stap 1 en 2 laten vervallen ten gunste van stap 3, of ze na de merge
  uitvoeren.
- **R3-F2** (niet blokkerend): gelijk aan R2-F2; stap 3 vraagt toegang tot
  `filings.xbrl.org`, zoals de spec voorschrijft.

## Herstel review 4 (R4-F1, R4-F2)

- **R4-F1** (eigenaartest stap 1 en 2): gelijk aan R2-F1 en R3-F1 en niet met code te
  herstellen. De oorzaak zit in de tekst van `spec.md`: stap 1 en 2 draaien in de hoofdmap
  met de gemergde code, op een download die niet in Git mag en die de acceptatieseed niet
  maakt. Alleen Erwin kan `spec.md` wijzigen. Sinds `89e7dca` is geen code gewijzigd. Het
  commando van stap 1 opnieuw gedraaid met de code van deze branch (`uv run` in `backend/`
  van de worktree) op de bestaande download
  `/projects/aim/aimm/artifacts/esef-proef/download/aholddelhaize-2025-12-28-en.json`:
  exit 0, log `artifacts/eigenaar-stap1-2-20261108T232542Z.log`, 19 begrippen voor
  2025-12-28 en alle genoemde waarden van stap 1 en 2 gelijk, zonder
  `inkoop_eigen_aandelen`. Besluit van Erwin nodig: stap 1 en 2 laten vervallen ten gunste
  van stap 3, of ze na de merge in de hoofdmap uitvoeren.
- **R4-F2** (niet blokkerend): gelijk aan R2-F2; stap 3 vraagt toegang tot
  `filings.xbrl.org`, zoals de spec voorschrijft.

## Herstel review 5 (R5-F1, R5-F2)

- **R5-F1** (eigenaartest stap 1 en 2): gelijk aan R2-F1 tot en met R4-F1 en niet door de
  bouwer te herstellen. De tekst van `spec.md` laat beide stappen in de hoofdmap draaien,
  met de gemergde code, op een download die niet in Git mag en die de acceptatieseed niet
  maakt. Alleen Erwin kan `spec.md` wijzigen. Sinds `89e7dca` is geen code gewijzigd. Stap 1
  opnieuw gedraaid met de code van deze branch op de bestaande download: exit 0, log
  `artifacts/eigenaar-stap1-2-20261108T232805Z.log`, 19 begrippen voor 2025-12-28, alle
  genoemde waarden van stap 1 en 2 gelijk, geen `inkoop_eigen_aandelen`. Een volgende
  herstelronde levert hetzelfde op; besluit van Erwin nodig: stap 1 en 2 laten vervallen ten
  gunste van stap 3, of ze na de merge in de hoofdmap uitvoeren.
- **R5-F2** (niet blokkerend): gelijk aan R2-F2; stap 3 vraagt toegang tot
  `filings.xbrl.org`, zoals de spec voorschrijft.

## Herstel review 6 (R6-F1 t/m R6-F3)

- **R6-F1** (nil-feit bij de terugval): opgelost. Een nil-feit is nu aanwezig maar geen
  waarneming. `_esef_fact` geeft voor een nil-feit zijn sleutel, en `tagged_financials`
  krijgt die sleutels als `nil`. Bij een terugval kiest de normalisatie het eerste concept
  dat er voor de periode is, ook als het nil is; dan volgt geen waarneming. Een nil
  `CashAndCashEquivalentsIfDifferentFromStatementOfFinancialPosition` naast
  `CashAndCashEquivalents` 50 geeft dus geen `liquide_middelen`. Test:
  `test_som_alleen_compleet_en_kas_valt_alleen_terug_als_kas_zonder_blokkade_ontbreekt`
  faalde eerst en slaagt nu.
- **R6-F2** (eigenaartest stap 1 en 2): gelijk aan R2-F1 tot en met R5-F1 en niet door de
  bouwer te herstellen; alleen Erwin kan `spec.md` wijzigen. Stap 1 opnieuw gedraaid met de
  code van deze branch (na R6-F1) op de bestaande download: exit 0, log
  `artifacts/eigenaar-stap1-2-20261108T233209Z.log`, 19 begrippen voor 2025-12-28 met
  `netto_omzet` 92352.0, `resultaat_voor_belasting` 2895.0, `leasebetalingen` 1944.0 en
  `liquide_middelen` 3547.0, geen `inkoop_eigen_aandelen`; voor 2024-12-29 `netto_omzet`
  89356.0, `handelsvorderingen` 2721.0, `kortlopende_beleggingen` 323.0 en
  `liquide_middelen` 6157.0. Besluit van Erwin nodig: stap 1 en 2 laten vervallen ten
  gunste van stap 3, of ze na de merge in de hoofdmap uitvoeren.
- **R6-F3** (niet blokkerend): gelijk aan R2-F2; stap 3 vraagt toegang tot
  `filings.xbrl.org`, zoals de spec voorschrijft.

| Controle | Commando | Exit | Relevante uitvoer |
|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0 | `164 passed, 63 deselected`; `LAAG 1 GESLAAGD` |
| Integratiesuite | `docker compose run --build --rm test` | 0 | `63 passed, 164 deselected` |
| F2.6 | `sh scripts/verify-f2.6.sh` | 0 | `Bronversie 3e647769…, werkboom schoon`; `F2.6 VERIFICATIE GESLAAGD` |

Zelfcontrole herstel: geen. De terugval geldt alleen voor `liquide_middelen`; `een` en
`som` negeren nil-sleutels zoals voorheen.

## Eigenaarsakkoord (R7-F1, R7-F2)

- **R7-F1** (eigenaartest stap 1 en 2): opgelost met het akkoord van Erwin. De
  acceptatietest in `spec.md` heeft nu één stap: `sh scripts/verify-esef-live.sh` vóór de
  merge, in de werkboom van de deliverybranch, met de branchcode in een wegwerpproject. Alle
  waarden van de oude stap 1 en 2 blijven vereist, net als 19 begrippen voor 2025-12-28 en het
  ontbreken van `inkoop_eigen_aandelen`. De spec noemt de registertoegang en het teruglezen
  met geblokkeerd netwerk expliciet. Een onbereikbaar register laat de acceptatie open. In
  `verify-esef-live.sh` zijn alleen de commentaarverwijzingen naar "stap 1, 2 en 3"
  aangepast; de controles zijn ongewijzigd.
- **R7-F2** (niet blokkerend): de proef vraagt toegang tot `filings.xbrl.org` en niet de
  fictieve acceptatieseed; de spec zegt dat nu zelf. Geen echte filing in Git.

| Controle | Commando | Exit | Relevante uitvoer |
|---|---|---|---|
| Acceptatietest eigenaar, commit `e3abb0d` | `sh scripts/verify-esef-live.sh` | 0 | Log `artifacts/verify-esef-live-20261108T234156Z.log`. `Bronversie e3abb0df6983fb3fb2cb28ce35ad9d968af5e6ed, werkboom schoon` (begin en einde); `Import esef filing 23719 (boekjaar tot 2025-12-28): gepubliceerd, 39 waarnemingen, 1 request(s)`, `download-hash b86b295989b062eb013ddc7277e1d3347ba15b0e864d710375511f015af86e25`, `normalisatieversie 1`; teruglezen met geblokkeerd netwerk: `REQUESTS 0`; 19 regels `WAARDE 23719 2025-12-28`, o.a. `netto_omzet 92352.0`, `resultaat_voor_belasting 2895.0`, `leasebetalingen 1944.0`, `liquide_middelen 3547.0`; voor 2024-12-29 `netto_omzet 89356.0`, `handelsvorderingen 2721.0`, `kortlopende_beleggingen 323.0`, `liquide_middelen 6157.0`; 0 regels met `inkoop_eigen_aandelen`; `VERIFICATIE GESLAAGD`; wegwerpproject opgeruimd |
| Laag 1, commit `e3abb0d` | `sh scripts/check.sh` | 0 | Log `artifacts/check-e3abb0d.log`; `164 passed, 63 deselected`; `API-typen actueel`; `LAAG 1 GESLAAGD` |

Zelfcontrole herstel: 1 punt hersteld (Compleet: verwijzingen naar stap 1–3 in het
commentaar van `verify-esef-live.sh`). Geen productiegegevens gewijzigd; aimm-dev niet
gebruikt.

## Beperkingen

- De tweede nepimplementatie (vorm van de SEC) slaat op met dataset `esef`: `ReportDataset`
  kent alleen die waarde, en een SEC-dataset hoort bij de SEC-implementatie. Leverancier,
  taxonomietabel en rapportagegrens zijn die van de nep-SEC.
- De spec noemt een uitbreiding van "de controles op leverancier"; schema `evidence` heeft
  geen controle op de leverancier, dus alleen de datasetcontroles zijn uitgebreid.
- De todo is niet bijgewerkt; dat volgt na review, release en acceptatie door Erwin.

<!-- promptmanager-loop-run-trace run=109 -->
## Runspoor looprun #109

Dit runspoor vat het opgeslagen bewijs van looprun #109 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 109
- Keten: `Implementation loop`
- Branch: `delivery/run-109-esef-import` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: basiscommit `7b353e5433af`, wijzigingen `4f53cda18c2b`, spec `1640c4d2a9e3`

### Release

- Releasecommit: `7b353e5433af`
- Mergecommit: `3b3e4f304fa9`
- Gedeployde commit: `3b3e4f304fa9`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie basiscommit `7b353e5433af`, wijzigingen `4f53cda18c2b`, spec `1640c4d2a9e3`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie basiscommit `7b353e5433af`, wijzigingen `4f53cda18c2b`, spec `1640c4d2a9e3`
- Eerdere controlerondes: 7

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd ‘Niet vastgelegd’, oordeel FAIL, score 6, gecontroleerde versie basiscommit `9dc68ac2f1fd`, wijzigingen `4f53cda18c2b`, spec `6bbec5c2967c`, bevindingen: 4
  - hoog: Bij vervanging van filing A door B met dezelfde numerieke payload wordt dezelfde levering hergebruikt en worden B-waarnemingen niet opgeslagen, waardoor een uitgevoerde leesproef import B toont met report\_id en bronpad van A.
  - hoog: De adapter verwijdert geldfeiten zonder eenheid vóór de validatie, waardoor een uitgevoerde proef met omzet zonder unit en geldige brutomarge succesvol normaliseert terwijl de oorspronkelijke levering terecht InvalidDeliveryError geeft.
  - hoog: De actualiteitscontrole slaat een recent geïmporteerde filing over voordat error\_count wordt gecontroleerd, waardoor een uitgevoerde proef met twee registerfouten failed=False oplevert in plaats van de voorgeschreven mislukte import.
  - hoog: Eigenaarteststappen 1 en 2 vereisen een echt JSON-bestand uit de hoofdmap dat de acceptatieseed niet aanmaakt en gebruiken bovendien code buiten de deliverybranch, waardoor deze stappen niet uitvoerbaar zijn tegen uitsluitend de eigen acceptatieomgeving.
- Reviewronde 2: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd ‘Niet vastgelegd’, oordeel FAIL, score 8, gecontroleerde versie basiscommit `d17f08f9838f`, wijzigingen `4f53cda18c2b`, spec `6bbec5c2967c`, bevindingen: 2
  - hoog: Eigenaarteststappen 1 en 2 vereisen nog steeds een echte download die de acceptatieseed niet aanmaakt en gebruiken code uit de hoofdmap; de aanvullende controles in het live-script vervangen deze verplichte stappen niet zonder eigenaarsbesluit.
  - middel: De echte registeraanroep en download van filing 23719 uit eigenaarteststap 3 kunnen niet worden geoefend met uitsluitend de fictieve acceptatieseed en vereisen toegang tot de externe dienst filings.xbrl.org.
- Reviewronde 3: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd ‘Niet vastgelegd’, oordeel FAIL, score 8, gecontroleerde versie basiscommit `5e7717a24171`, wijzigingen `4f53cda18c2b`, spec `6bbec5c2967c`, bevindingen: 2
  - hoog: Eigenaarteststappen 1 en 2 vereisen nog steeds een echte download die de acceptatieseed niet aanmaakt en draaien code uit de hoofdmap buiten de deliverybranch; de aanvullende controles in verify-esef-live.sh vervangen deze verplichte stappen niet zonder eigenaarsbesluit.
  - middel: De echte registeraanroep en download van filing 23719 uit eigenaarteststap 3 zijn niet te oefenen met uitsluitend de fictieve acceptatieseed en vereisen toegang tot de externe dienst filings.xbrl.org.
- Reviewronde 4: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd ‘Niet vastgelegd’, oordeel FAIL, score 8, gecontroleerde versie basiscommit `ad3cb0217c55`, wijzigingen `4f53cda18c2b`, spec `6bbec5c2967c`, bevindingen: 2
  - hoog: Eigenaarteststappen 1 en 2 vereisen een echte download die de acceptatieseed niet aanmaakt en draaien code buiten de deliverybranch; de aanvullende controles in verify-esef-live.sh vervangen deze verplichte stappen niet zonder eigenaarsbesluit.
  - middel: De echte registeraanroep en download van filing 23719 uit eigenaarteststap 3 zijn niet uitvoerbaar met uitsluitend de fictieve acceptatieseed en vereisen toegang tot filings.xbrl.org.
- Reviewronde 5: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd ‘Niet vastgelegd’, oordeel FAIL, score 8, gecontroleerde versie basiscommit `1351ac8d5c85`, wijzigingen `4f53cda18c2b`, spec `6bbec5c2967c`, bevindingen: 2
  - hoog: Eigenaarteststappen 1 en 2 vereisen nog steeds een echte download die de acceptatieseed niet aanmaakt en draaien code buiten de deliverybranch; de aanvullende controles in verify-esef-live.sh vervangen deze verplichte stappen niet zonder eigenaarsbesluit.
  - middel: De echte registeraanroep en download van filing 23719 uit eigenaarteststap 3 zijn niet uitvoerbaar met uitsluitend de fictieve acceptatieseed en vereisen toegang tot de externe dienst filings.xbrl.org.
- Reviewronde 6: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd ‘Niet vastgelegd’, oordeel FAIL, score 7, gecontroleerde versie basiscommit `ed5cdc10b6f8`, wijzigingen `4f53cda18c2b`, spec `6bbec5c2967c`, bevindingen: 3
  - hoog: Een aanwezig nil-feit voor CashAndCashEquivalentsIfDifferentFromStatementOfFinancialPosition wordt als ontbrekend behandeld, waardoor een uitgevoerde proef met CashAndCashEquivalents=50 toch liquide\_middelen=50 oplevert terwijl de spec terugval uitsluitend bij een ontbrekend concept toestaat.
  - hoog: Eigenaarteststappen 1 en 2 vereisen nog steeds een echte download die de acceptatieseed niet aanmaakt en draaien code buiten de deliverybranch; de aanvullende controles in verify-esef-live.sh vervangen deze verplichte stappen niet zonder eigenaarsbesluit.
  - middel: De echte registeraanroep en download van filing 23719 uit eigenaarteststap 3 zijn niet uitvoerbaar met uitsluitend de fictieve acceptatieseed en vereisen toegang tot filings.xbrl.org.
- Reviewronde 7: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd ‘Niet vastgelegd’, oordeel FAIL, score 8, gecontroleerde versie basiscommit `0915b90b3d5d`, wijzigingen `4f53cda18c2b`, spec `6bbec5c2967c`, bevindingen: 2
  - hoog: Eigenaarteststappen 1 en 2 vereisen nog steeds een echte download die de acceptatieseed niet aanmaakt en draaien code buiten de deliverybranch; de aanvullende controles in verify-esef-live.sh vervangen deze verplichte stappen niet zonder eigenaarsbesluit.
  - middel: De echte registeraanroep en download van filing 23719 uit eigenaarteststap 3 zijn niet uitvoerbaar met uitsluitend de fictieve acceptatieseed en vereisen toegang tot filings.xbrl.org.
- Reviewronde 8: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd ‘Niet vastgelegd’, oordeel PASS, score 9, gecontroleerde versie basiscommit `7b353e5433af`, wijzigingen `4f53cda18c2b`, spec `1640c4d2a9e3`, bevindingen: geen bevindingen

### Eigenaarsbesluiten

- 2026-11-09 00:06:21: beschermde paden geaccepteerd: `scripts/verify-select.sh`
- 2026-11-09 10:30:08: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
