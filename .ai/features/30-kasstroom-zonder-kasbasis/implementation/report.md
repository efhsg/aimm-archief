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
