# Testsuite terug naar de kern — Verslag van de bouwstap

**Spec:** [spec.md](../spec.md), SHA-256 `a16c88bb…a1e`, broncommit `dcef272`.
**Branch:** `delivery/run-157-testsuite-kern`, bouwcommit `8359fac`. Dit verslag beschrijft
alleen de bouwstap. Niets draaide tegen `aimm-dev`.

## Wijzigingen

| Bestand | Wijziging |
|---|---|
| `frontend/tests/`, `frontend/playwright.config.ts` | Verwijderd: de Playwright-suite |
| `scripts/verify-browser.sh`, `scripts/e2e.sh`, `scripts/verify-f2.1.sh`, `scripts/identity-dossier.mjs` | Verwijderd; `identity-dossier.mjs` werd alleen door `verify-f2.1.sh` gebruikt. `browser-state.mjs` blijft: `verify-f2.6-live.sh` gebruikt hem (kopcommentaar bijgewerkt) |
| `scripts/verify-select.sh` | Regels voor `verify-browser` en `verify-f2.1` weg, met de uitzondering "beide browserproeven" |
| `scripts/verify-1b.sh` | Weg: `browser_state`, de lege status in de browser, de Playwright-smoketest, de browsercontrole in de opleverdoorloop en de browsermelding bij een onbereikbare API. De stap "API onbereikbaar via web" houdt de API-controle (500 zonder request-ID) en leest na herstel de naam via de API terug. De opleverdoorloop gebruikt de naam uit de PATCH-stap |
| `docker/frontend.Dockerfile`, `compose.yaml` | De `e2e`-stage en -dienst zijn alleen nog de Node- en Chromium-runtime voor de hulpscripts; geen `CMD`, geen kopie van `tests`, `playwright.config.ts` en `tsconfig.json`. `@playwright/test` blijft een dependency |
| `README.md`, `project/aimm_implementation_plan.md` (§1 fase 1b, §4, stap 1b) | Beschrijven de nieuwe toestand |
| `backend/tests/` | Gesnoeid volgens de tabel hieronder; `test_fixture_integration.py` verwijderd. Module-docstrings noemen per bestand de kerneigenschap |

Geen wijziging onder `backend/src/` of `frontend/src/`, geen migratie, geen nieuwe dependency.
`project/aimm_todo.md` niet aangeraakt.

## Bewijs

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Acceptatie 1 | `git grep -nE 'verify-browser\|verify-f2\.1\|scripts/e2e\.sh\|smoke\.spec\|playwright\.config\|frontend/tests' -- ':!.ai' …` (uitsluitingen uit de spec) | 1 | geen uitvoer |
| Laag 1 | `sh scripts/check.sh` | 0 | `Koppeling volledig: 6 verify-scripts`, `341 passed, 137 deselected`, `LAAG 1 GESLAAGD` |
| Integratiesuite vóór (op `dcef272`) | `docker compose run --build --rm test` | 0 | `160 passed, 386 deselected in 140.42s`; met build 2 min 42 s |
| Integratiesuite na | idem, op de gesnoeide tests | 0 | `137 passed, 341 deselected in 145.38s`; met build 2 min 43 s |
| Selectie | `sh scripts/verify-select.sh` | 0 | `check.sh`, `test`, `verify-1b.sh`, `verify-deploy.sh` |
| Fase 1 | `sh scripts/verify-1b.sh` op `8359fac` | 0 | `ALLE CONTROLES GESLAAGD`, 5 min 41 s; log `artifacts/verify-1b-20261116T021627Z.log` |
| Deploy | `sh scripts/verify-deploy.sh` op `8359fac`, tegelijk met verify-1b | 0 | `ALLE CONTROLES GESLAAGD`; log `artifacts/verify-deploy-20261116T021628Z.log` |

**Aantallen en duur.** Tests zonder database: 386 → 341. Integratietests: 160 → 137.
Backendtests in regels: 14.016 → 13.275. De duur van de
integratiesuite bleef gelijk (140 s → 145 s, binnen de spreiding): de tijd zit in de
opbouw en de PostgreSQL-tests die als kern bleven. De winst per run komt van de
verwijderde browserproeven (`verify-browser.sh` ±3 min per poging, `verify-f2.1.sh`) en
van de kortere `verify-1b.sh`.

**Zelfcontrole:** 1 punt hersteld (Correct): `test_http.py::test_invalid_unicode_gives_401_or_422_instead_of_500`
was als triviaal verwijderd, maar toetst ook dat een misvormde sleutel bij ontgrendelen dicht
faalt (401, geen 500). Die test staat ongewijzigd terug.

## Verwijderde en samengevoegde tests, scripts en stappen

| Test, script of stap | Uitkomst | Reden of dekkende test |
|---|---|---|
| `frontend/tests/smoke.spec.ts` (de ene Playwright-test): vergrendelde kaart zonder menu, onjuiste sleutel, ontgrendelen, tabel en tabbladen, hernoemen met fout en herstel, telefoonbreedte, verwijderen met getypte naam, vergrendelen | verwijderd | zichtbaar (keuze 1). De toegangsgrens erin (401 bij foute sleutel, cookie `HttpOnly`/`Strict`/`Path=/api/v1`, vergrendelen) dekken `test_http.py` en de toegangsstap van `verify-1b.sh`; hernoemen en ongeldige namen de stap "Databasecontract" van `verify-1b.sh`; verwijderen van een dossier `test_security_delete_integration.py` |
| `frontend/tests/document-reader.ts` | verwijderd | zichtbaar (documentlezer met nagebootste API). Tekst en passages: `test_document_text.py`, `test_document_text_integration.py`. Het invoerbehoud van een open blok in Bevestiging bij een mislukte herlezing en Opnieuw proberen: `scripts/verify-invoerbehoud.sh` (proef bevestiging) |
| `frontend/tests/overview.ts` | verwijderd | zichtbaar (overzicht, Te doen, Dekking, laadtoestanden met nagebootste API). De rekenregels erachter: `test_snapshot.py`, `test_market_summary.py`, `test_evidence_volledigheid.py` |
| `frontend/tests/company-imports.ts` | verwijderd | zichtbaar (welke notering de knop kiest, status na herlezen). Import per notering zonder dubbele feiten: `test_evidence_integration.py`, `test_import_http_integration.py` |
| `frontend/tests/notes-lock.ts` | vervangen | `scripts/verify-invoerbehoud.sh` (proef notitie): onopgeslagen tekst overleeft de 401 in de poll en bij opslaan, ontgrendelen, een mislukte herlezing en Opnieuw proberen, en gaat daarna mee bij opslaan. De tabbladwissel en Documenten na ontgrendelen: zichtbaar. Opgeslagen notities: `test_notes_integration.py` |
| `frontend/playwright.config.ts` | verwijderd | hoort bij de suite |
| `scripts/e2e.sh` | verwijderd | draaide alleen de smoketest |
| `scripts/verify-browser.sh` | verwijderd | smoketest en browsermelding: zichtbaar; de API-kant van een onbereikbare API blijft in `verify-1b.sh` |
| `scripts/verify-f2.1.sh`, `scripts/identity-dossier.mjs` | verwijderd | dossierweergave, formulier en zoekscherm: zichtbaar. Dubbele ISIN, controlecijfer, ISO 4217, bezette leverancierscode en "weigering schrijft niets": `test_identity_integration.py::test_api_identity_and_rejections_leave_no_partial_writes`, `test_security_identity.py` |
| `verify-1b.sh`, stap "Browser: ontgrendelen en de lege status" | verwijderd | zichtbaar; lege lijst `[]` met cookie en bearer blijft in de toegangsstap |
| `verify-1b.sh`, stap "Playwright-smoketest" | verwijderd | zichtbaar; hernoemen via de API blijft in "Databasecontract" |
| `verify-1b.sh`, browsercontrole in de opleverdoorloop | verwijderd | zichtbaar; dezelfde naam en één effect via de API blijven in die stap |
| `verify-1b.sh`, browsermelding bij een onbereikbare API | verwijderd | zichtbaar; HTTP 500 zonder request-ID en herstel via de API blijven |
| `test_evidence_volledigheid.py::test_volledigheid_e_naar_d_telt_pas_na_documentbevestiging` | verwijderd | dubbel (test_evidence_volledigheid.py::test_volledigheid_leaseaflossingen_vragen_documentbevestiging: E→D onbevestigd van leverancier en handmatig is ongeldig, bevestigd beschikbaar; plus test_volledigheid_keten_normalisatie_koppeling_en_controle voor capex_totaal) |
| `test_evidence_volledigheid.py::test_volledigheid_r4_kwartaalwaarde_leverancier_telt_pas_na_bevestiging` | verwijderd | dubbel (netto_omzet is sinds catalogusversie 5 E→D, dus deze test toetste de E→D-regel: test_volledigheid_keten_normalisatie_koppeling_en_controle (onbevestigde kwartaal- en jaarrij ongeldig), test_volledigheid_leaseaflossingen_vragen_documentbevestiging, en test_volledigheid_r3_toetst_niet_zonder_vier_bruikbare_gekozen_kwartalen voor R3 zonder vier bruikbare kwartalen) |
| `test_evidence_volledigheid.py::test_volledigheid_r4_q4_stand_op_boekjaareinde_houdt_de_kwartaalbron` | verwijderd | dubbel (voorraden is sinds versie 5 E→D; de uitkomst hangt alleen van bevestiging af: test_volledigheid_leaseaflossingen_vragen_documentbevestiging en test_volledigheid_keten_normalisatie_koppeling_en_controle (voorraden ongeldig); de kwartaalvlag: test_volledigheid_koppeling_q4_stand_zonder_jaarrij_houdt_kwartaalvlag) |
| `test_evidence_volledigheid.py::test_volledigheid_samenvatting_per_verplichting` | samengevoegd in test_volledigheid_onvolledig_snapshot_mist_capex_en_conflicteert_aandelenstand | zelfde invoer (onvolledig snapshot); de samenvatting per verplichting is nu een assert in die test |
| `test_kwartalen_automatisch.py::test_ma3_een_verschil_binnen_de_marge_sluit_aan` | verwijderd | dubbel (test_kwartalen_automatisch.py::test_de_marge_is_de_som_van_de_halve_afrondingseenheden: verschil binnen en precies op de marge sluit aan, één eenheid erboven niet) |
| `test_kalender_integration.py::test_onbekend_effect_geeft_een_fout_en_schrijft_niets` | verwijderd | triviaal (onbekend effect geeft een CLI-fout met exit 1; geen schrijfpad bereikt) |
| `test_fixture_integration.py::test_reset_at_head_empties_tables_and_keeps_grants` | verwijderd (bestand weg) | triviaal (testinfrastructuur, geen productregel; leegmaken dat faalt laat andere integratietests luid falen) |
| `test_documents_integration.py::test_missing_file_or_reference_outside_the_map_gives_an_explained_error` | verwijderd | dubbel (test_document_files.py::test_reference_outside_the_document_directory_gives_an_error_even_if_it_exists; de foutmelding bij een ontbrekend bestand is zichtbaar) |
| `test_documents_integration.py::test_each_source_type_is_stored_and_the_same_file_keeps_its_source` | verwijderd | dubbel (test_documents_integration.py::test_correcting_the_source_changes_only_source_type_and_description: een tweede upload laat het brontype staan; het doorkomen van elk brontype is triviaal) |
| `test_documents_integration.py::test_each_dossier_shows_and_returns_only_its_own_unchanged_document` (deel: onbekend document → 404 met tekst) | verwijderd | triviaal |
| `test_documents_integration.py::test_correcting_the_source_changes_only_source_type_and_description` (deel: onbekend document → 404 met tekst) | verwijderd | triviaal; de dossiergrens (ander aandeel → 404) blijft |
| `test_document_text_integration.py::test_text_file_passages_are_numbered_in_order` | verwijderd | dubbel (test_document_text.py::test_text_is_split_on_blank_lines_into_numbered_passages_in_order en ::test_reader_reports_a_failure_as_an_outcome_with_a_short_reason_without_path) |
| `test_html_text.py::test_blocks_inside_a_cell_stay_in_one_row_passage` | samengevoegd in test_html_text.py::test_a_cell_keeps_its_column_and_blocks_or_inline_tags_do_not_split_it | dubbel (zelfde regel: één cel blijft één kolom) |
| `test_html_text.py::test_a_page_with_only_a_script_has_no_passages` | verwijderd | dubbel (test_html_text.py::test_blocks_and_table_rows_become_passages_in_order_without_script_or_style) |
| `test_passage_search_integration.py::test_twee_documenten_met_dezelfde_naam_geven_elk_een_eigen_treffer` | verwijderd | zichtbaar (volgorde en aantal treffers in de lijst) |
| `test_passage_search_integration.py::test_meer_dan_50_treffers_geeft_er_50_met_truncated` | verwijderd | zichtbaar (de afkapmelding staat in de lijst) |
| `test_passage_search_integration.py::test_een_ongeldige_zoekterm_geeft_422_met_melding` | samengevoegd in test_passage_search_integration.py::test_een_vreemde_zoekterm_geeft_een_weigering_of_nul_treffers_nooit_een_500 | lege, witruimte- en te lange term: triviaal (422); het NUL-teken (nooit 500) blijft |
| `test_passage_search_integration.py::test_een_term_zonder_lexemen_geeft_nul_treffers` | samengevoegd in test_passage_search_integration.py::test_een_vreemde_zoekterm_geeft_een_weigering_of_nul_treffers_nooit_een_500 | dubbel (zelfde regel: een vreemde term geeft nooit een 500) |
| `test_passage_search_integration.py::test_woorden_stammen_en_woordgroepen_vinden_de_juiste_passage` (deel: bestandsnaam, mediatype en sha256 in de treffer) | verwijderd | triviaal (veld komt door) |
| `test_passage_search_integration.py::test_toegang_onbekend_effect_en_geen_netwerk_of_wijziging` (deel: onbekend effect → 404), hernoemd naar test_toegang_en_geen_netwerk_of_wijziging | verwijderd | triviaal |
| `test_bevestiging.py::test_zonder_kalender_is_alles_niet_gekoppeld` | samengevoegd in test_koppeling_alleen_via_de_vastgelegde_kalender | dubbel (zelfde regel: koppeling alleen via de vastgelegde kalender; faalgeval lege kalender) |
| `test_bevestiging.py::test_alleen_een_documentwaarde_is_een_bron` | samengevoegd in test_document_bevestigt_ook_een_kwartaal_en_alleen_is_een_bron | dubbel (document als bron; normaal geval en enkel-bron-geval in één test) |
| `test_bevestiging_http_integration.py::test_toegang_zoals_de_andere_routes_en_een_weigering_slaat_niets_op` | verwijderd | dubbel (toegang is één middleware voor heel /api/v1: test_http.py::test_without_valid_key_or_cookie_every_route_gives_401, ::test_access_checks_precede_invalid_json, ::test_cookie_requests_from_a_foreign_origin_or_without_json_cannot_mutate) |
| `test_bevestiging_http_integration.py::test_vreemde_ids_geven_422_zonder_wijziging` | verwijderd | dubbel (test_waarneming_integration.py::test_elk_weigergeval_geeft_een_reden_en_schrijft_niets "hoort niet bij dit effect"; ::test_intrekken_met_reden_en_de_bevestiging_telt_haar_niet_meer "andere onderneming"; test_keuze_snapshot_integration.py::test_keuze_vastleggen_weigeren_vervangen_intrekken_en_vervallen "andere onderneming" bij keuze intrekken; elk met tellingen ongewijzigd) |
| `test_bevestiging_http_integration.py::test_historie_blijft_zichtbaar_buiten_de_vereiste_perioden` | verwijderd | zichtbaar (welke historierijen het overzicht toont); opslag en tellen van intrekking en vervallen keuze: test_keuze_snapshot_integration.py::test_keuze_vastleggen_weigeren_vervangen_intrekken_en_vervallen, test_waarneming_integration.py::test_intrekken_met_reden_en_de_bevestiging_telt_haar_niet_meer |
| `test_bevestiging_http_integration.py::test_elke_route_vertaalt_zonder_netwerk_en_een_onbekend_effect_geeft_404` | ingekort en hernoemd tot test_vastleggen_intrekken_en_lezen_via_http_zonder_netwerk | het deel 404 bij onbekend effect is triviaal (fout→404); kern (geen leveranciersrequest) blijft in deze test |
| `test_bevestiging_http_integration.py::test_een_keuze_bindt_aan_de_getoonde_waarde` (tweede helft: jaar- en kwartaalstand kiezen op bronpad) | deel verwijderd | dubbel (test_keuze_snapshot_integration.py::test_jaar_en_kwartaalstand_uit_een_levering_zijn_te_kiezen_op_bronpad); het binden aan de getoonde waarde blijft |
| `test_snapshot_http_integration.py::test_toegang_zoals_de_andere_routes_en_een_weigering_schrijft_niets` | verwijderd | dubbel (test_http.py, zie hierboven: toegang en Origin/mediatype vóór elke route) |
| `test_snapshot_http_integration.py::test_maken_lijst_en_detail_vertalen_zonder_netwerk_en_tussen_effecten` (asserts lijstvolgorde, sleutelset samenvatting, vorm volledigheid) | deel verwijderd | zichtbaar (volgorde en vorm van de lijst); kern (geen netwerk, geen dubbel snapshot, weigering schrijft niets, exacte decimalen, isolatie tussen ondernemingen) blijft |
| `test_esef_leidend_integration.py::test_een_onleesbare_periode_in_een_opgeslagen_levering_geeft_een_uitkomst` | verwijderd | dubbel (test_esef_leidend.py::test_onleesbare_periode_of_onberekenbare_waarde_geeft_fout_voor_alleen_die_groep voor de periode; test_esef_leidend_integration.py::test_misvormde_kostprijs_leidend_en_weigeringen_zonder_opslag_of_netwerk voor HTTP 200 en CLI-exit 0 bij een `fout`-controle uit een opgeslagen filing; ::test_snapshot_id_volgt_inhoud_en_controle_en_een_oud_snapshot_blijft_gelijk voor een snapshot met `fout`) |
| `test_esef_leidend_integration.py::test_misvormde_kostprijs_leidend_en_weigeringen_zonder_opslag_of_netwerk` (alleen asserts) | ingekort | zichtbaar: de tekst van de EODHD-melding en de regelopmaak van de CLI-uitvoer van `bevestiging`; de bronregel, weigeringen zonder opslag, geen netwerk en CLI-exit 0 blijven |
| `test_migrations.py::test_empty_chain_fails` | verwijderd | dubbel (test_migrations.py::test_two_successors_of_one_revision_name_both_heads toetst dezelfde headtelling) |
| `test_security_identity.py::test_each_share_class_choice_is_stored` | verwijderd | triviaal (een keuzewaarde komt door) |
| `test_security_identity.py::test_repeated_provider_code_in_request_never_reaches_store` | samengevoegd in test_security_identity.py::test_overlapping_provider_in_request_never_reaches_store (geval `same-code`) | dubbel (zelfde regel: één leverancierscode per invoer) |
| `test_security_identity.py::test_invalid_identity_never_reaches_store,` gevallen GBX, stuurteken \x80, klasse "gewoon" en "" | verwijderd (4 van 14 gevallen) | dubbel (zelfde regel als de gevallen ZZZ, \x7f en "Gewone aandelen" in dezelfde test). Koerseenheid 0 staat terug naast NaN: 0 toetst positiviteit, NaN eindigheid |
| `test_identity_integration.py::test_existing_share_class_outside_the_choices_stays_readable` | verwijderd | zichtbaar (een oude aandelenklasse die niet laadt, toont direct een fout op het scherm; geen gegevens weg) |
| `test_security_search.py::test_without_key_the_route_reports_that_search_is_not_configured` | verwijderd | triviaal (configuratiewaarde en foutmelding) |
| `test_security_search.py::test_import_settings_treat_empty_base_url_as_default` | verwijderd | triviaal (configuratiewaarde) |
| `test_security_search.py::test_provider_failure_gives_a_clear_message_without_key_or_stacktrace,` gevallen geen-JSON en geen-lijst | verwijderd (2 van 4 gevallen) | dubbel (de gevallen met de sleutel in body en URLError in dezelfde test toetsen de geheimregel) |
| `test_reporting_identity.py::test_cli_prints_the_candidates_with_their_checks` | verwijderd | zichtbaar (CLI-uitvoer) |
| `test_reporting_identity.py::test_invalid_input_is_refused_without_a_request,` geval "" | verwijderd (1 van 4 gevallen) | dubbel (geval "   " in dezelfde test) |
| `test_note_content.py::test_de_extractor_voegt_opmaak_samen_en_maakt_regels_per_blok` | verwijderd | dubbel (test_note_content.py::test_de_editorfixture_is_geldig_met_zoektekst_en_bronverwijzing: exacte zoektekst met "marge" over opmaak heen en regels per blok) |
| `test_note_content.py::test_een_bronverwijzing_levert_geen_tekst` | verwijderd | dubbel (test_note_content.py::test_de_editorfixture_is_geldig_met_zoektekst_en_bronverwijzing: exacte zoektekst zonder tekst van de bronverwijzing; test_note_search_integration.py::test_titel_opmaak_bronverwijzing_en_dossiergrens zoekt op document-ID en `sourceReference`) |
| `test_note_content.py::test_ongeldige_titel_geeft_een_fout_met_reden` | verwijderd | dubbel voor het NUL-teken (test_notes_integration.py::test_een_weigering_wijzigt_niets_ook_de_zoektekst_niet); lege en te lange titel: triviaal |
| `test_note_content.py::test_een_titel_van_200_tekens_na_trimmen_is_geldig` | verwijderd | triviaal (lengtegrens van een titel) |
| `test_note_content.py::test_ongeldige_inhoud_geeft_een_fout_met_reden,` 7 gevallen (mark als lijst/object, link op bronverwijzing, kop met textAlign, kop met id, positie True, extra attribuut url) | verwijderd (7 van 22 gevallen) | dubbel (zelfde regel als de overgebleven gevallen: mark niet toegestaan, niveau 2 of 3, onbekende velden, positie vanaf 1, precies documentId en position) |
| `test_note_search_integration.py::test_meer_dan_50_treffers_geeft_er_50_met_truncated` | verwijderd | zichtbaar (aantal getoonde treffers) |
| `test_note_search_integration.py::test_een_ongeldige_zoekterm_geeft_422_met_melding` | verwijderd | triviaal (vertaling van een ongeldige zoekterm naar 422) |

`test_fixture_integration.py` toetste de testopzet (leegmaken van `aimm_test` behoudt de
rechten), geen productregel. Een fout daarin laat de andere integratietests luid falen.

## Kerneigenschap per overgebleven testbestand

Elk testbestand noemt zijn kerneigenschap in de module-docstring. Kort:

- ESEF: `test_esef_normalization.py`, `test_esef_gewogen_aandelen.py`, `test_esef_leidend.py` (bronregels en toleranties), `test_esef_leidend_integration.py`, `test_esef_import_integration.py` (geen dubbelen of gedeeltelijke writes, geen netwerk, snapshot verandert niet, migratie).
- Evidence: `test_evidence_normalization.py`, `test_evidence_volledigheid.py`, `test_kwartalen_automatisch.py`, `test_fiscal_proposal.py` (reken- en bronregels); `test_evidence_integration.py`, `test_import_http_integration.py`, `test_kalender_integration.py`, `test_kwartalen_integration.py` (geen dubbele feiten, geen netwerkfallback, geen geheim in uitvoer, weigering schrijft niets).
- Bevestiging en snapshots: `test_bevestiging.py`, `test_snapshot.py`, `test_market_summary.py` (rekenregels); `test_bevestiging_http_integration.py`, `test_waarneming_integration.py`, `test_keuze_snapshot_integration.py`, `test_snapshot_http_integration.py` (geen netwerk, weigering schrijft niets, snapshot verandert niet, geen dubbel snapshot).
- Documenten: `test_document_files.py`, `test_document_rules.py`, `test_document_text.py`, `test_html_text.py`, `test_web_source.py` (opslaggrens, bronregels, netwerkgrens); `test_documents_integration.py`, `test_document_delete_integration.py`, `test_document_text_integration.py`, `test_document_url_integration.py`, `test_passage_search_integration.py` (dataverlies, dubbelen, geen webrequest in leespaden).
- Toegang en identiteit: `test_auth.py`, `test_http.py` (toegangsgrens), `test_config.py` (geen geheim in fouten), `test_migrations.py`, `test_seed_integration.py`, `test_security_identity.py`, `test_identity_integration.py`, `test_security_delete_integration.py`, `test_security_search.py`, `test_reporting_identity.py`, `test_reporting_identity_integration.py`.
- Notities: `test_notes_integration.py`, `test_note_content.py`, `test_note_search_integration.py` (geen ongemerkt overschrijven, alleen laadbare inhoud, index volgt de tekst).

## Open punten

1. Opgelost in de herstelronde: zie Herstel na review.
2. De R4-tak van `completeness.py` (een kwartaalwaarde van de leverancier bij een E-begrip) had
   al vóór deze opdracht geen onderscheidende test: de verwijderde R4-tests gebruikten
   E→D-begrippen. Geen dekking verloren, wel een bestaand gat.
3. `test_identity_integration.py::test_existing_share_class_outside_the_choices_stays_readable`
   is als zichtbaar verwijderd: een oude aandelenklasse die niet laadt, geeft direct een
   fout op het scherm en verliest geen gegevens. Dit is een grensgeval.
4. Testbestanden importeren helpers uit elkaar (`AHOLD`, `_block_network`, `FakeEodhd` en
   andere); die helpers zijn bewust behouden.

## Herstel na review (R1-F1, R1-F2)

Startcommit van de herstelronde: `2d74928` (merge van eigenaarcommit `27c84cf` uit `main`,
met de aangepaste keuze 1, Resultaat en Meetbare acceptatie 6). Herstelcommits `3e01b0e` en
`151740f` (alleen het kopcommentaar van `invoerbehoud.mjs`, zodat acceptatie 1 weer leeg is).

| Bevinding | Herstel |
|---|---|
| R1-F1: invoerbehoud zonder automatische controle | Nieuw `scripts/verify-invoerbehoud.sh` met `scripts/invoerbehoud.mjs` in de `e2e`-container, zonder Playwright-testrunner, met de API nagebootst in de browser. Proef notitie uit `notes-lock.ts`; proef bevestiging uit de stap "mislukte herlezing en Opnieuw proberen" van `document-reader.ts`, inclusief de verzonden keuze met dezelfde reden. Alleen `web` en `e2e` starten; geen db of api |
| R1-F2: koerseenheid 0 | Geval terug in `test_security_identity.py::test_invalid_identity_never_reaches_store`, naast NaN |

`verify-select.sh` koppelt het script aan precies de vijf paden uit de spec
(`note-editor.tsx`, `document-reader.tsx`, `lock-state.tsx`, `unlock-form.tsx`,
`api-client.ts`); script en hulpscript selecteren zichzelf via de bestaande regels voor
`scripts/`. `ui.tsx` staat niet in de koppeling en selecteert het script dus niet.

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Acceptatie 1 | `git grep -nE …` uit de spec, op `151740f` | 1 | geen uitvoer |
| Koppeling | `sh scripts/verify-select.sh --check` | 0 | `Koppeling volledig: 7 verify-scripts` |
| Gerichte test | `uv run --frozen pytest -q tests/test_security_identity.py` (in `backend/`) | 0 | `14 passed` |
| Mutatieproef R1-F2 | idem, met in `securities/api.py:303` tijdelijk ` or listing.quote_unit <= 0` weg (daarna teruggezet, niet gecommit) | 1 | alleen het geval koerseenheid 0 faalt: `1 failed, 13 passed` |
| Selectie herstel-diff | `sh scripts/verify-select.sh 2d74928` | 0 | `check.sh`, `test`, `verify-invoerbehoud.sh` |
| Acceptatie 6, proef | `sh scripts/verify-invoerbehoud.sh` op `3e01b0e` | 0 | `GESLAAGD notitie`, `GESLAAGD bevestiging`, `INVOERBEHOUD VERIFICATIE GESLAAGD`, 1 min 16 s; log `artifacts/verify-invoerbehoud-20261116T023609Z.log` |
| Acceptatie 6, proef na de laatste codecommit | `sh scripts/verify-invoerbehoud.sh` op `03ad5b8` | 0 | `GESLAAGD notitie`, `GESLAAGD bevestiging`, `INVOERBEHOUD VERIFICATIE GESLAAGD`, 1 min 9 s; log `artifacts/verify-invoerbehoud-20261116T023817Z.log` |
| Acceptatie 6, selectie | wegwerpclone op `3e01b0e`, per bestand een commit met één regel erbij, dan `sh scripts/verify-select.sh 3e01b0e` | 0 | `note-editor.tsx`: `check.sh`, `verify-invoerbehoud.sh`; `ui.tsx`: alleen `check.sh` |

`check.sh` en de integratiesuite draait de server na deze stap (testing.md, lus van
PromptManager). Niet gedaan: een mutatieproef die de proef op invoerbehoud laat falen
door productiecode te wijzigen; de proef is overgenomen uit tests die op `main` slaagden.

**Open punt.** De proef bevestiging raakt `security-confirmation.tsx` en `security-dossier.tsx`,
de proef notitie ook `security-notes.tsx` en `security-dossier.tsx`. Een wijziging aan die
bestanden selecteert het script niet, omdat de spec de selectie tot vijf paden beperkt.
Erwin kan die paden later toevoegen.

**Zelfcontrole:** geen punten.

<!-- promptmanager-loop-run-trace run=157 -->
## Runspoor looprun #157

Dit runspoor vat het opgeslagen bewijs van looprun #157 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 157
- Keten: `Implementation loop`
- Branch: `delivery/run-157-testsuite-kern` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `00f4422f666f`, spec `ede7438d2566`

### Release

- Releasecommit: `4e154bcd6e85`
- Mergecommit: `f6f39496b80a`
- Gedeployde commit: `f6f39496b80a`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `00f4422f666f`, spec `ede7438d2566`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `00f4422f666f`, spec `ede7438d2566`
- Eerdere controlerondes: 1

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `ba902c06eb70`, spec `a16c88bb7425`, bevindingen: 2
  - hoog: Het verbod op browser- en componenttests botst met het verplichte behoud van automatische dataverliescontroles: de verwijderde notes-lock.ts en document-reader.ts bewaakten behoud van onopgeslagen invoer tijdens vergrendelen en herlezen, terwijl pytest zonder browser of componentuitvoering deze Rea…
  - hoog: Het geschrapte geval koerseenheid 0 bewaakte positiviteit en is niet dubbel met NaN, dat uitsluitend eindigheid toetst: een bestandsloze mutatieproef zonder de voorwaarde quote\_unit \<= 0 accepteert nul terwijl alle 13 behouden identiteitsgevallen blijven slagen, waardoor deze eerder geteste bronreg…
  - Tegelijk met de controles (item #1977): controles green in 232 s, review in 263 s
- Reviewronde 2: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `00f4422f666f`, spec `ede7438d2566`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #1983): controles green in 281 s, review in 266 s

### Acceptatieproeven

- Versie `4e154bcd6e85`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-16 03:46:31: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
