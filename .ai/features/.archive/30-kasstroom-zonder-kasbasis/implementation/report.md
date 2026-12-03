# Bouwverslag — Kasstroom zonder kasbasis

De aanvullingen van de herstelstap staan in [Herstelverslag R1](repair-r1.md).

## Wijzigingen per resultaat

| Resultaat | Uitvoering | Toegevoegde of aangepaste gedragstest (niet uitgevoerd) |
|---|---|---|
| 1. Kasstroom | Jaar-kasbasis, vaste kascapex en rente-addback verwijderd. Capex en leaseaflossing volgen de omzet. Rente blijft in NI. Operationele leases rekenen met nul, ook bij een opgegeven waarde. Jaarbrug en cashcontrole trekken leaseaflossing af; de schuldstand krijgt geen extra mutatie. | `test_analytics.py::test_kasstroom_uit_modeltoestand_en_leaseaflossing_met_omzet`: twee groeiende jaren, SBC, belasting, rente, cashcorrectie, negatieve leaseverhouding en operationele leases. |
| 2. Leaserente | Eén gedeelde regel bepaalt het rentedeel in leasebetalingen voor basislijn en kasbrug: alleen bij de afleiding betalingen minus rente. Een afzonderlijke hoofdsom of ontbrekende rente geeft rentedeel nul. | `test_basislijn.py::test_leasebasis_volgt_hoofdsom_en_anders_betalingen` en `test_kasbrug.py::test_leaserente_wordt_alleen_bij_afgeleide_hoofdsom_uit_betalingen_gehaald`. |
| 3. Basislijn | Beide nieuwe velden komen uit hetzelfde laatste FY en dezelfde catalogusbegrippen. Ontbrekende of ongeldige uitkomsten blijven open met reden. De bestaande aanvulling en herkomst gelden voor alle scenariojaren; eigen waarden blijven staan. | `test_basislijn.py::test_volledig_boekjaar_en_opgeloste_opening`, `test_geen_ongeldige_basis_of_terugval` en `test_alle_scenariojaren_en_eigen_waarden_zonder_reden`. De provider/opslagtest volgt automatisch beide extra jaarvelden. |
| 4. Oude invoer | Het rekencontract en de prompt bieden geen jaar-kasbasis. `los_op` verwijdert het veld vóór validatie van zijn inhoud en noemt ieder verwijderd jaarveld in de herkomst. Rekenversie is 11; herhalen vereist 11. Opslag en het leespad van bestaande runs krijgen geen mutatie. | `test_basislijn.py::test_oude_jaar_kasbasis_vervalt_zonder_subvelden_te_valideren`, `test_kasbrug.py::test_oude_kasbasis_wordt_genegeerd_en_versie10_blijft_leesbaar`, plus het leesbehoud van de echte v9-fixture in `test_runopslag.py` en de opslagtest. |
| 5. Kasbrug | Zes rijen, met leaseaflossing als laatste rij. Historische rente en het rentedeel van leases sluiten in overige niet-kasposten; het model toont overige niet-kasposten + SBC-addback + cashcorrectie. Alle vier kasstromen op H worden vóór historische controles gevuld. Modelvindplaats vervalt uit de toets, herstelinformatie en rapportbronnen. | `test_kasbrug.py::test_gecombineerde_lease_en_rentelast_tellen_een_keer`, `test_ontbrekende_historie_houdt_alle_scenariopunten_op_h` en de bestaande toets voor leases binnen CFO. |
| 6. Rapportketen | De bestaande rapportgrafiek gebruikt de vier opgeslagen waarden op H. De kasbrug bevat leaseaflossing. De ketenstap `kasbrug` toetst versie 11, zes rijen en vier scenariopunten; feature 30 is geregistreerd bij `eersteanalyse`. | `test_rapport.py::test_fy_basislijn_via_testprovider_tot_scenarios_en_kasbrug_in_pdf`: provider → snapshotbasislijn → opgeslagen run → kasbrug → PDF-tekst p. 2/p. 4. Met groei nul, FY-marge/capex, cashcorrectie nul en cash-SBC is het verwachte basis-J1 € 1,987 mrd, oftewel € 2,220 mrd minus € 163 mln werkkapitaal en € 70 mln SBC (tolerantie 0,5%). De zes rijen sluiten op beide totalen en het verschil. |

## Bestanden

- Rekenkern: `backend/src/aimm/analytics/{contracts,api,projection}.py`.
- Oplossen en kasbrug: `backend/src/aimm/analytics/{_run_input,basislijn,kasbrug,runs}.py`.
- Prompt, herstelcontext en rapport: `backend/src/aimm/application/{eerste_analyse_prompt,eerste_analyse,rapport_schema}.py`.
- Gedragstests: `backend/tests/test_{analytics,basislijn,kasbrug,eerste_analyse,eerste_analyse_integration,rapport,runopslag,runopslag_integration,nieuwe_analyse_integration,sensitivity_integration}.py`.
- Actuele invoerfixtures: `backend/tests/fixtures/{analytics-aannamebestand,ahold-aannames,ahold-raster-invoer,eerste-analyse-4635}.json`. Deze geven expliciet leaseverhouding nul waar hun bestaande synthetische rekenpad geen leaseaflossing bevat. De historische v9-runfixture blijft intact.
- Ketenregistratie en versiecontroles: `scripts/verify-ahold-keten-live.sh`.
- Rekenregel: `project/aimm_mvp.md`, Bijlage A.4. Voortgang: `project/aimm_todo.md`.

## Uitgevoerd bewijs

Vanuit `backend/`, met de vastgelegde dependencies (`uv sync --locked`, exit 0):

| Commando | Exit | Log |
|---|---|---|
| `uv run --locked ruff format --check .` | 0 | `artifacts/30-ruff-format.log` |
| `uv run --locked ruff check .` | 0 | `artifacts/30-ruff-check.log` |
| `uv run --locked mypy` | 0 | `artifacts/30-mypy.log` — 216 bronbestanden |
| `uv run --locked lint-imports` | 0 | `artifacts/30-imports.log` — 15 grenzen behouden |

Vanuit de worktree-root:

| Commando | Exit | Log |
|---|---|---|
| `sh scripts/verify-select.sh --check` | 0 | `artifacts/30-verify-select.log` |
| `sh -n scripts/verify-ahold-keten-live.sh` | 0 | `artifacts/30-shell.log` |
| `git diff --check` | 0 | `artifacts/30-diff.log` |

## Open bewijs en aandachtspunten

Gedragstests, PDF-uitvoering, `sh scripts/check.sh`, integratiesuite en live-proef zijn niet gedraaid: de Build-opdracht laat tests aan de server. Het gedrag op de echte Ahold-data is daarom nog niet waargenomen. De tabel hierboven beschrijft testdekking, geen geslaagde testuitvoering.

De eindwaarderegel (`valuation.py`), gerealiseerde kasberekening (`gerealiseerd`) en het contract `historische_kasbasis` zijn niet gewijzigd. Er zijn geen databasemigraties of updates aan opgeslagen runs toegevoegd.

Het genoemde `project/aimm_development_standards.md` bestaat niet in deze worktree; de bestaande referentiecode, `.claude/rules/coding-standards.md` en de Analytics-sectie van `ARCHITECTURE.md` zijn gevolgd. `spec.md` is niet gewijzigd.

<!-- promptmanager-loop-run-trace run=294 -->
## Runspoor looprun #294

Dit runspoor vat het opgeslagen bewijs van looprun #294 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 294
- Keten: `Implementation loop`
- Branch: `delivery/run-294-30-kasstroom-zonder-kasbasis` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `7690d58f2ce9`, spec `1f2bbf90c3bf`

### Release

- Releasecommit: `38f089b905ca`
- Mergecommit: `5c9614a3efe5`
- Gedeployde commit: `5c9614a3efe5`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_onderbouwing_integration.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Opdracht `sh scripts/check.sh dabb087ae44e2f3c2f78e74fbc4e117fdf759a31`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `7690d58f2ce9`, spec `1f2bbf90c3bf`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_url_integration.py tests/te…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `7690d58f2ce9`, spec `1f2bbf90c3bf`
- Eerdere controlerondes: 1

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `76f57b1f45c6`, spec `1f2bbf90c3bf`, bevindingen: 4
  - hoog: De rapporttest voor resultaat 6 faalt voor beide providervarianten en maakt 'sh scripts/check.sh' rood, omdat hij Leaseaflossing zoekt in 'rows', dat altijd leeg is, terwijl de rij in 'comparison' staat.
  - hoog: De meetbare acceptatie ‘Aansluiting’ wordt in laag 1 op deze runner volledig overgeslagen doordat 'pdftotext' ontbreekt, waardoor ook de verplichte controle op € 1,987 mrd en de optelling van de zes rijen wegvalt.
  - hoog: Bij verder geldige providerinvoer met 'scenarios\[basis\].jaren = null' veroorzaakt het verwijderen van de kasbasis een 'TypeError', waardoor Eerste analyse direct afbreekt waar voorheen een gerichte herstelbeurt volgde en de invariant ‘geen nieuwe weigering’ wordt geschonden.
  - hoog: Bij een v10-ouder met onomhulde scenario’s en een bruikbare FY-basislijn weigert de variantvalidator een verder identiek v11-aannamebestand dat alleen 'jaren\[\*\].kasbasis' weglaat met ‘Gewijzigde variantvelden vereisen een reden’, hoewel resultaat 4 het veld verwijdert en resultaat 6 weigeringen op …
  - Tegelijk met de controles (item #5169): controles red in 83 s, review in 264 s

### Acceptatieproeven

- Versie `38f089b905ca`: AKKOORD

### Eigenaarsbesluiten

- 2026-12-03 15:10:25: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
