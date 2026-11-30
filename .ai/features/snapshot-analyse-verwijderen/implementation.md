# Snapshot en analyse verwijderen — verslag van de bouwstap

**Spec:** [spec.md](spec.md), SHA-256 `45fa8415…7f`, broncommit `1c60808`. Alleen deze bouwstap.

## Per resultaat

1. **Wat verdwijnt.** `application/verwijderen.py` bepaalt de analyses op het snapshot of de gekozen
   analyse plus alle afstammelingen via `parent_id` (ook op andere snapshots). Equity Intelligence
   wist beslissingen en aanbevelingen en geeft de citaat-ID's uit onderbouwing én aannames; Analytics
   wist de runs (opdrachten via de cascade uit 0030); Evidence wist die citaten en zo nodig het
   snapshot. Documenten, keuzes, waarnemingen en andere analyses blijven. Een lopende opdracht vindt
   haar opdracht niet meer: `start_aanbeveling_report_search` (bestaand, onder opdrachtslot) start
   geen extra zoekbeurt, `aanbeveling_vastleggen` faalt en de foutstatus schrijft niets.
   Tests: `test_deleting_an_analysis_takes_its_variant_and_dependents_only`,
   `test_deleting_a_snapshot_takes_its_analyses_and_their_variants`,
   `test_a_running_order_of_a_deleted_variant_writes_nothing_and_searches_no_more`.
2. **API.** `DELETE …/snapshots/{id}` en `DELETE …/analyses/{run_id}` met de bevestigde ID's als
   herhaalde queryparameter `analyses`: `204`, `404` (onbekend of ander aandeel), `409` met de
   actuele lijst `{id, nummer}` als die afwijkt; niets gewijzigd.
   Test: `test_another_list_or_another_security_refuses_and_changes_nothing`.
3. **Eén transactie, eigen databasefuncties.** Migratie `0031`: `equity_intelligence.delete_analyses`,
   `analytics.delete_runs`, `evidence.delete_citations`, `evidence.delete_snapshot`
   (`SECURITY DEFINER`, vaste `search_path`, alleen `EXECUTE` voor `aimm_app`). Vangnet tegen
   onvolledig wissen: nieuwe sleutel `run_snapshot` (run → snapshot), de bestaande sleutels naar
   ouder en run, een uitgestelde trigger op aanbevelingen en beslissingen (run en citaten moeten weg
   zijn) en de weigering in `delete_citations` zolang een aanbeveling het citaat gebruikt.
   Overlap: een INSERT na het wissen faalt op de sleutel (`RunBronOntbreektError` → HTTP `404`,
   CLI exit 1); een eerder opgeslagen run laat het wissen weigeren (`409`) en gaat mee na opnieuw
   bevestigen. Tests: `test_creating_a_run_on_a_snapshot_being_deleted_never_leaves_a_run_without_snapshot`,
   `test_a_failure_in_the_last_module_deletes_nothing`,
   `test_direct_calls_or_deletes_cannot_commit_an_incomplete_deletion`. `ARCHITECTURE.md` bijgewerkt.
4. **Scherm.** `components/history-delete.tsx` (op `ConfirmBlock`) in snapshotdetail en analysekaart:
   leest bij openen de analyses, noemt de nummers "met hun aanbevelingen en beslissingen" of "Er
   hangen geen analyses aan dit snapshot.", dan "Dit kan niet ongedaan worden gemaakt." met "Naar
   Beheer". Bij `409` toont het blok de actuele lijst en vraagt opnieuw. Na verwijderen: statusregel
   met tijdstip; Snapshots herlaadt (overzicht volgt via het nieuwste snapshot) en Analyse herleest.
5. **Nummering.** Ongewijzigd afgeleid uit de overgebleven runs (`analysenummers`).

Ketenproef: stap `verwijderen` (keep ja, map `snapshot-analyse-verwijderen`, vereist `nieuweanalyse`).

## Overige wijzigingen

- `tests/test_security_delete_integration.py`: in de dossierproef wist de regel "Evidence twee keer"
  nu eerst adviezen en runs, omdat een run naar haar snapshot verwijst; de weigering blijft.
- `frontend/src/generated/*` opnieuw gegenereerd; `ApiError` draagt bij 409/422 het antwoord.

## Bewijs

| Controle | Exit | Uitkomst |
|---|---|---|
| `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_snapshot_analyse_verwijderen_integration.py` | 0 | 7 passed |
| Buurtests (security/document delete, runopslag, nieuwe analyse, opdracht, onderbouwing, rapport, sensitivity, keuze/snapshot) | 0 | 79 passed |
| `sh scripts/check.sh` | 0 | `LAAG 1 GESLAAGD` |

Logs: `artifacts/snapshot-analyse-verwijderen/` (buiten Git).

## Open punten

- De browsermeting (375 px, `scrollWidth == innerWidth`, en de intussen opgeslagen variant in het
  blok) is niet geautomatiseerd: de repo heeft geen Playwright-opzet meer. Het 409-gedrag zelf is
  in de integratietest bewezen.
- De ketenproef (live EODHD) is niet gedraaid in deze stap.
