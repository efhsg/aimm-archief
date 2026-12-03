# Bouwverslag — Opening op de peildatum

## Wat nog niet vaststaat

- **Tests niet gedraaid.** Volgens de opdracht zijn alleen lint, typen, import-grenzen en API-typen gedraaid.
  De drie nieuwe tests en de bijgewerkte bestaande tests zijn dus nog niet uitgevoerd; dat doen de servercontroles.
- **Veldnaam.** De spec noemt het analyseveld `opening`. `Analyse.opening` bestaat al en bevat de openingswaarden,
  die het scherm per veld toont. Het nieuwe veld heet daarom `Analyse.openingsdatum`; in de opgeloste invoer van de
  run heet het sinds R1 ook `openingsdatum` (speccorrectie #26).
- **Voorbehoud bij terugval.** Sinds R2 staat bij elke opening op een bekend boekjaareinde precies één
  voorbehoud vooraan, ook als de peildatum het boekjaareinde is of de agent alle drie de posten zelf invult
  ([herstelverslag R1](repair-r1.md), [R2](repair-r2.md)).

## Wijzigingen per resultaat

| Resultaat | Uitvoering | Bewijs (test) |
|---|---|---|
| 1. Openingsdatum | `completeness.opening_values` neemt de nieuwste EODHD-kwartaalsleutel na het laatste boekjaareinde en uiterlijk op de peildatum. Sinds R3 telt elke sleutel strikt na het boekjaareinde, ook de Q4-sleutel 31 december na een einde op 28 december. Voor de vijf posten gelden dezelfde regels als in de volledigheidscontrole (`_problems`: teken, leveranciersnul, eenheid, valuta). Zijn alle vijf geldig, dan zet `make_snapshot` ze op de peildatum, met de kwartaaldatum in de bron en als `bevestigd` met alleen EODHD (één bron, zoals de aandelenstand). Anders krijgt elke post de uitspraak `ontbrekend` met de oorzaak. Catalogus 18: de vijf posten vragen ook de peildatum, als gewenste combinatie (`O`). | `test_opening_peildatum.py::test_bronregel_kwartaalbalans_of_terugval[True/False]` |
| 2. Normalisatie | `_YEARLY_ONLY` is weg en `bruto_schuld_totaal` komt ook uit `quarterly`; `NORMALIZATION_VERSION = 4`. Een kwartaalsleutel koppelt nooit aan een boekjaar (`_eodhd_links` gebruikt alleen boekjaren), dus jaareinden, R4 en `with_gross_debt` blijven gelijk. | `test_evidence_normalization.py::test_normalisatie_fundamentals_…` (verwachting: nu ook de kwartaalrij) |
| 3. Terugval | `basislijn.openingsdatum` valt terug op het laatste boekjaareinde. De oorzaak komt uit de volledigheidscontrole van het snapshot (`SnapshotInvoer.opening_reden`); een ouder snapshot krijgt een vaste oorzaak. `_terugvalvoorbehoud` zet één item `{tekst, bron}` vooraan `beslissende_lacunes`. | dezelfde test, tak `False` |
| 4. Opening | `_vul_opening_in` vult weggelaten `cash`, `bruto_schuld` (niet bij `operationeel`) en `werkkapitaal` (voorraden + handelsvorderingen − leveranciers, als afgeleide waarde met bronvindplaatsen). Een eigen waarde wint. De omzet is `netto_omzet` van het laatste boekjaar, ook tegenover een agentgetal (R2); aandelen zijn ongewijzigd. De basislijn toont `opening.cash`, `opening.bruto_schuld` en `opening.werkkapitaal` met `openingsdatum` en rekent in de prompt de rentevoeten tegen die opening; verhoudingen en de kasbrug blijven op het boekjaar. In de aannamevorm zijn `cash` en `bruto_schuld` niet meer verplicht; de prompt zegt dat ze weg mogen blijven. | `test_opening_vult_weggelaten_posten_en_agentwaarde_wint` (Ahold Q3: kas 3,559, schuld 19,747, werkkapitaal −1,049 mrd; agentkas blijft; `operationeel` weigert zonder schuld) |
| 5. Nieuwe analyse | `snapshotvariant` zet elke verwijzing van kas, schuld of werkkapitaal om naar `{"snapshot": "openingsdatum"}` van het nieuwe snapshot, met de reden ‘Nieuwe analyse op snapshot …’, net als P0 (R1, R2). Sinds R3 blijft een geldige werkkapitaalverwijzing staan als het werkkapitaal op het nieuwe boekjaareinde onberekenbaar is (vermeld in het voorbehoud), en gaat bij `operationeel` een schuldverwijzing op datum naar het nieuwe boekjaareinde. Bij `operationeel` blijft de schuld staan. Een weggelaten post vult `los_op` opnieuw. Verwijderen kon niet: `_valideer_variant` vraagt dan een reden. | `test_nieuwe_analyse_verwijst_naar_de_nieuwe_openingsdatum` |
| 6. Zichtbaar | De opgeloste invoer krijgt `openingsdatum: {datum, soort, posten}`; `posten` bevat alleen de paden die AIMM vulde (R1). `Analyse.openingsdatum` levert dat veld. In de broncontrole en in Openingswaarden staat ‘per {datum}’ als tweede regel onder elke gevulde post (`.analysis-post-date`, 13 px, tekst 2), met ‘, laatste boekjaareinde’ bij een terugval; de kop Openingswaarden heeft geen datum (R1). In het rapport staat ‘ · per {datum}’ in de kolom Herkomst. `broncontrole.py` en de uitvoer zijn niet gewijzigd. | `scripts/invoerbehoud.mjs` kent `openingsdatum` (fixture met kwartaal en `null`) |
| 7. Wat Erwin ziet | Ketenregistratie: `33-opening-op-de-peildatum` bij `eersteanalyse` in `scripts/verify-ahold-keten-live.sh`. | — |

## Bestanden

- Evidence: `backend/src/aimm/evidence/{catalog,completeness,api,contracts,normalization}.py`.
- Analytics: `backend/src/aimm/analytics/{basislijn,_run_input,run_contracts,snapshotvariant}.py`.
- Application: `backend/src/aimm/application/{use_cases,analysis_read,eerste_analyse_prompt,rapport_schema}.py`.
- Frontend: `frontend/src/components/security-analyses.tsx`, `frontend/src/app/globals.css`, `frontend/src/generated/{api.ts,openapi.json}`.
- Tests: `backend/tests/test_opening_peildatum.py` (nieuw), `test_basislijn.py` en `test_evidence_normalization.py` (verwachting volgt de spec).
- Scripts: `scripts/invoerbehoud.mjs`, `scripts/verify-ahold-keten-live.sh`.

## Uitgevoerd bewijs

| Commando | Exit |
|---|---|
| `uv run --locked ruff format --check .` en `uv run --locked ruff check .` (backend) | 0 |
| `uv run --locked mypy` (backend, 218 bestanden) | 0 |
| `uv run --locked lint-imports` (15 contracten behouden) | 0 |
| `pnpm exec tsc --noEmit`, `pnpm exec eslint src` (frontend) | 0 |
| `sh scripts/api-types.sh` en daarna `sh scripts/api-types.sh --check` | 0 |

Niet gedraaid: pytest, `check.sh`, de integratiesuite en `verify-invoerbehoud.sh`.

## Aandachtspunten

- Catalogus 18 maakt figure-runs onder catalogus 17 verouderd, zoals bij elke catalogusversie.
- Een snapshot zonder kwartaalbalans na het boekjaar toont voortaan vijf gewenste combinaties `ontbrekend` op de
  peildatum, met de oorzaak.

<!-- promptmanager-loop-run-trace run=302 -->
## Runspoor looprun #302

Dit runspoor vat het opgeslagen bewijs van looprun #302 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 302
- Keten: `Implementation loop`
- Branch: `delivery/run-302-33-opening-op-de-peildatum` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `122f6c4efa91`, spec `07a948b23644`

### Release

- Releasecommit: `8740f19d40cb`
- Mergecommit: `e71d9ea8f61f`
- Gedeployde commit: `e71d9ea8f61f`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run:
  - 2026-12-03 22:34:41: eigenaar accepteerde de release: Updating the branch with main gives a merge conflict in scripts/invoerbehoud.mjs. Merge main into the worktree and resolve it.

### Controles

- Testdienst gedraaid: `sh scripts/check.sh`
- Testdienst hergebruikt van item #5420 (basis `d9266b9ae1b2`): `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_bevestiging_http_integration.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_notes_integration.py`, `tests/test_onderbouwing_integration.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`, `sh scripts/verify-invoerbehoud.sh`
- Opdracht `sh scripts/check.sh d9266b9ae1b248b17aec660146ff96d4d2796851`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `122f6c4efa91`, spec `07a948b23644`
- Eerdere controlerondes: 8

### Hoofdbranch

- Hoofdbranch `80452aa09f0c` samengevoegd vóór de review: merge `cf6e8d3299a2`
- Controles op het samengevoegde resultaat (item #5357): uitkomst red
- Conflict met hoofdbranch `1cd2188c0759` vóór de review in `scripts/invoerbehoud.mjs`
- Hoofdbranch `36c1faa0a348` samengevoegd vóór de review: merge `8740f19d40cb`
- Controles op het samengevoegde resultaat (item #5434): uitkomst green

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `aa972e95b54d`, spec `b7703ca74c8a`, bevindingen: 8
  - hoog: De bestaande integratiefixture bevat 48 waarnemingen zodra de kwartaalschuld wordt genormaliseerd, waardoor de importtest op regel 194 en de hernormalisatietest op regel 262 allebei falen op hun verwachting van 47.
  - hoog: Bij een geldige balans van 30 juni en een balans van 30 september die alleen eigen vermogen bevat, kiest Evidence 30 juni omdat het de nieuwste sleutel pas na het filter op de vijf openingsposten bepaalt, terwijl resultaat 1 terugval op het boekjaareinde vereist.
  - hoog: Een EODHD-levering met een geldige jaarsectie en 'shortLongTermDebtTotal: "N/A"' in de kwartaalbalans wordt nu volledig afgewezen, terwijl die levering eerder slaagde en resultaat 1 bij een ongeldige kwartaalpost terugval op het boekjaareinde vereist.
  - hoog: Bij een ouderrun waarin 'opening.werkkapitaal' via een snapshotverwijzing naar het boekjaareinde is ingevuld, blijft die verwijzing op een nieuwer snapshot met een geldige kwartaalbalans staan en rekent de variant met de oude waarde, in strijd met resultaat 5.
  - hoog: Een snapshot zonder bruikbare kwartaalbalans en met drie expliciete agentwaarden krijgt wel 'boekjaareinde' als openingssoort, maar mist door de lege lijst 'gevuld' het eerste voorbehoud met de terugvalreden dat resultaat 3 vereist.
  - hoog: Een aannamebestand voor het Ahold-snapshot met 'opening.omzet' als verwijzing naar 'netto\_omzet' over 2024 wordt geaccepteerd zolang dat jaar in het snapshot staat, waardoor de run omzet over 2024 gebruikt terwijl resultaat 4 en de Ahold-acceptatie omzet over 2025 vereisen.
  - middel: Bij een kwartaalanalyse geeft de API datum, soort en gevulde posten terug onder 'openingsdatum', waardoor een afnemer die volgens resultaat 6 'opening.datum' leest geen datum krijgt.
  - middel: Bij een analyse met kwartaalopening en een eigen kaswaarde plaatst de kop ‘Opening per 30 sep 2026’ ook die kaswaarde onder de kwartaaldatum, hoewel resultaat 6 de datering beperkt tot de posten die AIMM uit die balans vulde.
  - Tegelijk met de controles (item #5348): controles red in 182 s, review in 226 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `a3e476b98bbf`, spec `dce68dddc425`, bevindingen: 6
  - hoog: Bij een complete EODHD-balans van 30 juni en een balans van 30 september met alleen 'totalAssets' opent AIMM op 30 juni, doordat normalisatie voor september geen rij bewaart, terwijl resultaat 1 bij die onvolledige laatste balans terugval op het boekjaareinde eist.
  - hoog: Een eerder geldige EODHD-levering met jaaromzet en een kwartaalbalans die alleen 'shortLongTermDebtTotal: 100' bevat zonder 'Balance\_Sheet.currency\_symbol' wordt nu volledig afgewezen, terwijl resultaat 1 de onbruikbare kwartaalbalans moet laten terugvallen op het boekjaareinde.
  - hoog: Als de ouderrun voor werkkapitaal naar de voorraden van 2025 verwijst en het nieuwe snapshot terugvalt op boekjaareinde 2026 zonder leveranciersschulden, laat de reparatie de oude verwijzing staan en rekent de variant met de voorraden van 2025, in strijd met resultaat 5.
  - hoog: Op een snapshot van 28 december 2025 dat dit boekjaareinde draagt, bewaart AIMM 'boekjaareinde' als openingssoort zonder terugvalreden, waardoor het eerste voorbehoud ontbreekt dat resultaat 3 vraagt bij een opening op het boekjaareinde.
  - hoog: Op het Ahold-snapshot met € 92,352 mrd netto-omzet uit ESEF over 2025 blijft een numerieke agentaanname van € 89,354 mrd met reden de modelomzet bepalen, terwijl resultaat 4 en de Ahold-acceptatie de omzet van boekjaar 2025 eisen.
  - hoog: De reparatie herschrijft de ontbrekende omzetverwijzing naar 2026 uit 'scripts/verify-ahold-keten-live.sh:915' vóór validatie naar het aanwezige boekjaar 2025, waardoor AIMM een run opslaat waar de bestaande ketenproef een fout vóór opslag vereist.
  - Tegelijk met de controles (item #5357): controles red in 179 s, review in 164 s
- Reviewronde 3: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `388dcc5478e6`, spec `73103215fec9`, bevindingen: 5
  - hoog: Met boekjaareinde 28 december 2025, peildatum 5 januari 2026 en alle vijf geldige balansposten op de EODHD-kwartaalsleutel 31 december 2025 opent AIMM op 28 december, terwijl resultaat 1 de nieuwste geldige sleutel na het boekjaareinde en uiterlijk op de peildatum voorschrijft.
  - hoog: Als een ouderrun voor werkkapitaal naar voorraden 2025 verwijst en het nieuwe snapshot die waarde behoudt maar door een ontbrekende kwartaalbalans terugvalt op boekjaareinde 2026 zonder leveranciersschulden, weigert Nieuwe analyse nu vóór opslag met ‘opening.werkkapitaal ontbreekt’, terwijl dezelfd…
  - hoog: Bij operationele leases blijft een expliciete snapshotverwijzing naar bruto schuld zonder leases van 2025 staan als de nieuwe analyse terugvalt op boekjaareinde 2026 en die schuldpost daar beschikbaar is, waardoor de run met de oude schuld rekent in strijd met resultaat 5.
  - hoog: Op het Ahold-snapshot met beschikbare jaaromzet wordt een expliciete ongeldige invoer zoals 'opening.omzet: null' vóór de invoervalidatie vervangen door € 92,352 mrd, waardoor AIMM een run kan opslaan waar de bestaande validatie de invoer afwees.
  - middel: Een verwijzing naar de omzet van 2024 met als reden ‘ESEF 2024, € 89,354 mrd’ wordt voor resultaat 4 omgezet naar de omzet van 2025, maar de analyse toont de oude bronreden bij de nieuwe waarde van € 92,352 mrd.
- Reviewronde 4: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `0dc77be5e4a0`, spec `07a948b23644`, bevindingen: 2
  - hoog: Bij een verder geldige Ahold-invoer met 'opening.omzet' op '0' en een reden vervangt AIMM die nul door € 92,352 mrd vóór de bestaande toets op positieve openingsomzet, waardoor de run wordt opgeslagen waar de beschermde rekenregel de invoer eerder afwees.
  - middel: Een omzetverwijzing naar 'bedrijfsresultaat\_ifrs' over 2025 met als reden ‘Bedrijfsresultaat 2025, € 3,542 mrd’ wordt voor resultaat 4 vervangen door € 92,352 mrd netto-omzet, maar de analyse toont nog de reden van het bedrijfsresultaat doordat de vergelijking alleen het boekjaar controleert.
  - Tegelijk met de controles (item #5413): controles green in 112 s, review in 88 s
- Reviewronde 5: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `122f6c4efa91`, spec `07a948b23644`, bevindingen: 1
  - middel: Bij een geldige kasbrugverklaring die op de vervolgpagina 70 regels beslaat en geen tussentijdse zinseinden heeft, toont het PDF alleen ‘…’, waardoor de lezer de verklaring voor de afwijking mist.
  - Tegelijk met de controles (item #5434): controles green in 62 s, review in 95 s

### Acceptatieproeven

- Versie `84f27e9ff932`: ONVOLLEDIG
- Versie `d9266b9ae1b2`: AFKEUREN
- Versie `8740f19d40cb`: AFKEUREN

### Eigenaarsbesluiten

- 2026-12-03 22:34:41: release geaccepteerd, archiveren gekozen
- 2026-12-03 23:49:01: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
