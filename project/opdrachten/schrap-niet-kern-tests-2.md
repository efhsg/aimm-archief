# Tweede ronde: tests buiten de kern schrappen

Doel: de testsuite verder terugbrengen tot [Alleen de kern testen](../../.claude/rules/testing.md#alleen-de-kern-testen).
Aanleiding: een scan op 17 november 2026 vond nog negentien tests voor zoekkwaliteit,
rangorde, weergave of triviaal gedrag. De eerste ronde
([verslag](../aimm_implementation_report_phase2.md#acht-tests-buiten-de-kern-geschrapt-17-november-2026))
schrapte er acht. Geen acceptatie-ID; dit is onderhoud.

## Eindtoestand

Van de negentien tests hieronder is elke test verwijderd, of hij staat er nog met één regel
in het verslag die zegt welke kerneigenschap hij als enige bewaakt. Ongebruikte helpers,
fixtures en imports zijn ook weg. Productiecode, andere tests en verify-scripts zijn
ongewijzigd.

Lees elke test volledig vóór je hem schrapt. Een test blijft staan als hij ook een
kerneigenschap bewaakt die geen andere test dekt: een reken- of bronregel, dataverlies,
de toegangsgrens, geheimen of netwerk. Splits zo'n test niet; laat hem staan.

| Bestand onder `backend/tests/` | Test |
|---|---|
| `test_reporting_identity.py` | `test_the_one_candidate_with_both_checks_is_on_top_and_preselected` |
| `test_reporting_identity.py` | `test_deviations_give_a_notice_and_no_preselection` |
| `test_reporting_identity.py` | `test_an_isin_hit_is_a_candidate_when_the_name_finds_nothing` |
| `test_reporting_identity.py` | `test_name_and_isin_hits_are_merged_once_per_lei` |
| `test_reporting_identity.py` | `test_a_lapsed_registration_is_marked_as_not_active` |
| `test_rapporten_zoeken.py` | `test_ma3_de_eerste_pagina_noemt_de_onderneming_zonder_rechtsvorm` |
| `test_rapporten_zoeken.py` | `test_ma5_nooit_gezochte_perioden_eerst_daarna_het_langst_geleden_gezocht` |
| `test_note_search_integration.py` | `test_titel_opmaak_bronverwijzing_en_dossiergrens` |
| `test_note_search_integration.py` | `test_stopwoord_vindt_niets_en_zoeken_wijzigt_niets` |
| `test_passage_search_integration.py` | `test_alleen_gereed_bij_dit_effect_telt_en_ingetrokken_wel` |
| `test_passage_search_integration.py` | `test_alleen_de_eerste_100000_tekens_zijn_doorzoekbaar` |
| `test_document_rules.py` | `test_accepted_types_include_parameters_and_the_exact_limit` |
| `test_note_content.py` | `test_nesting_tot_en_met_20_niveaus_is_geldig` |
| `test_notes_integration.py` | `test_een_notitie_hoort_bij_een_effect` |
| `test_documents_integration.py` | `test_correcting_the_source_changes_only_source_type_and_description` |
| `test_document_url_integration.py` | `test_content_of_a_withdrawn_document_returns_it_with_its_withdrawal` |
| `test_document_delete_integration.py` | `test_the_same_file_can_be_added_again_as_a_new_document` |
| `test_nulkwartalen.py` | `test_het_overzicht_toont_een_afgeleide_nul_als_bruikbaar_zonder_bronwaarde` |
| `test_bevestiging_http_integration.py` | `test_bewijs_van_een_ander_effect_van_de_onderneming_is_zichtbaar` |

## Verificatie

De controles die `sh scripts/verify-select.sh main` selecteert, zoals bij de eerste ronde:
`check.sh` en de integratiesuite. Draai in de runner Compose met `unset COMPOSE_PROJECT_NAME`,
zodat de `.env` van de worktree de projectnaam bepaalt.
