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
   bevestigen. Herhaalde aanmaak (R1-F1): vindt het opzoeken na de deduplicerende INSERT de gelijke
   run niet meer, dan probeert `PostgresRunStore.add` de INSERT opnieuw; de sleutels naar snapshot
   en ouder geven dan `404`, en bestaan beide nog, dan blijft de deduplicatie gelden.
   Antwoordopbouw (R2-F1): verdwijnt het snapshot of de ouder nadat de run voor het antwoord is
   gelezen, dan zet `nieuwe_analyse` `InvalidSnapshotError` om in `SnapshotNotFoundError` en leest
   `analyse_in_dossier` de ouder via `dossier_run` (`AnalysisNotFoundError`); beide geven `404`.
   Test: `test_herhaalde_post_geeft_404_als_het_snapshot_verdwijnt_tijdens_het_antwoord`.
   Tests: `test_creating_a_run_on_a_snapshot_being_deleted_never_leaves_a_run_without_snapshot`,
   `test_a_repeated_creation_overlapping_a_deletion_finds_its_run_or_fails_as_not_found`,
   `test_a_failure_in_the_last_module_deletes_nothing`,
   `test_direct_calls_or_deletes_cannot_commit_an_incomplete_deletion`. `ARCHITECTURE.md` bijgewerkt.
4. **Scherm.** `components/history-delete.tsx` (op `ConfirmBlock`) in snapshotdetail en analysekaart:
   leest bij openen de analyses, noemt de nummers "met hun aanbevelingen en beslissingen" of "Er
   hangen geen analyses aan dit snapshot.", dan "Dit kan niet ongedaan worden gemaakt." met "Naar
   Beheer". Bij `409` toont het blok de actuele lijst en vraagt opnieuw. Na verwijderen: statusregel
   met tijdstip. Na beide acties lezen Snapshots, Analyse en het overzicht (via het nieuwste
   snapshot) opnieuw: een verwijderde snapshot verhoogt `snapshotRevision`, een verwijderde analyse
   het nieuwe `analysisRevision` voor Snapshots. Browserproef 5 in `scripts/invoerbehoud.mjs`.
5. **Nummering.** Afgeleid uit de overgebleven runs (`analysenummers`). Schuift het nummer van de
   open analyse in de herlezen lijst op, dan leest het detail opnieuw (R1-F2); een open
   verwijderblok met oude nummers sluit. Browserproef 5: na het wissen van snapshot 1 tonen lijst,
   open detail en verwijderkop van C nr. 1; zonder het herlezen faalt de proef.

Ketenproef: stap `verwijderen` (keep ja, map `snapshot-analyse-verwijderen`, vereist `nieuweanalyse`).

## Overige wijzigingen

- `tests/test_security_delete_integration.py`: in de dossierproef wist de regel "Evidence twee keer"
  nu eerst adviezen en runs, omdat een run naar haar snapshot verwijst; de weigering blijft.
- `frontend/src/generated/*` opnieuw gegenereerd; `ApiError` draagt bij 409/422 het antwoord.
- In de dossierproef heeft het losse document nu één verwijzing (A's onderbouwingscitaat; A's
  aannamecitaat staat op het andere document). Na het wissen van A blijft het staan en geeft zijn
  eigen `DELETE` als `aimm_app` `204` (R1-F3).
- `scripts/invoerbehoud.mjs` (de bestaande `e2e`-container) kreeg proef 5 voor verwijderen (R1-F4).

## Bewijs

| Controle | Exit | Uitkomst |
|---|---|---|
| `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_snapshot_analyse_verwijderen_integration.py` | 0 | 7 passed |
| Buurtests (security/document delete, runopslag, nieuwe analyse, opdracht, onderbouwing, rapport, sensitivity, keuze/snapshot) | 0 | 79 passed |
| `sh scripts/check.sh` | 0 | `LAAG 1 GESLAAGD` |
| Ronde 1: `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_snapshot_analyse_verwijderen_integration.py` | 0 | 8 passed (`integratie-r1.log`) |
| Ronde 1, tegenproef: dezelfde test zonder het adapterherstel (`-k "repeated_creation or deleting_an_analysis"`) | 1 | 1 failed met `NoResultFound`, 1 passed (`integratie-r1-zonder-fix.log`) |
| Ronde 1: `sh scripts/verify-invoerbehoud.sh` (tijdelijke WIP-commit, daarna `reset --soft`) | 0 | proeven 1–5 GESLAAGD (`invoerbehoud-r1.log`) |
| Ronde 1, tegenproef: idem zonder herlezen van het detail | 1 | MISLUKT op kop "Analyse nr. 1" (`invoerbehoud-r1-zonder-fix.log`) |
| Ronde 1: `sh scripts/verify-f2.6.sh` (geselecteerd) | 0 | geslaagd (`verify-f2.6-r1.log`) |
| Ronde 1: `ruff format --check`, `ruff check`, `mypy`, `tsc --noEmit`, `eslint .` | 0 | schoon |
| Ronde 2, tegenproef: `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_nieuwe_analyse_integration.py -k herhaalde_post` zonder herstel | 1 | `assert 422 == 404` (`integratie-r2-zonder-fix.log`) |
| Ronde 2: idem met herstel, `tests/test_nieuwe_analyse_integration.py tests/test_snapshot_analyse_verwijderen_integration.py` | 0 | 12 passed (`integratie-r2.log`) |
| Ronde 2: `pytest tests/test_nieuwe_analyse.py`, `ruff format --check`, `ruff check`, `mypy src tests` | 0 | 10 passed, schoon (`lint-r2.log`) |

Logs: `artifacts/snapshot-analyse-verwijderen/` (buiten Git).

## Open punten

- De browserproef draait met een nagebootste API; de echte keten dekt de integratietest en de
  live ketenproef.
- De ketenproef (live EODHD) is niet gedraaid in deze stap.
