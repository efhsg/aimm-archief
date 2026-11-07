# F2.4 verwijderen — Uitvoering en overdracht

Bouw van [spec.md](../spec.md) volgens [plan.md](../plan.md), run #105, 7 november 2026, in
worktree `aimm-delivery-run-105-f2-4-verwijderen` (Compose-project `pm36-wt145-e8c090`;
verify-scripts in eigen wegwerpprojecten; niet tegen `aimm-dev`). Alle bestanden synthetisch.

**Uitkomst.** De eigenaar kan een document verwijderen. Document, extractie en passages
verdwijnen in één transactie; het bestand pas daarna, buiten de transactie, en alleen als geen
ander document dezelfde inhoud gebruikt. Alle meetbare acceptatiecriteria zijn groen (zie
Commando's). Eén aandachtspunt voor de review: migratie `0009` (alleen een recht, zie onder).

## Gewijzigde bestanden

- `backend/src/aimm/evidence/adapters/postgres.py`: `delete_document` (document en extractie
  `FOR UPDATE`, daarna expliciet `DELETE` passages, extractie, document; geen commit) en
  `file_in_use` (zelfde SHA-256 of zelfde `storage_ref`, bij welk aandeel ook).
- `backend/src/aimm/evidence/adapters/files.py`: `remove` (via `_resolve`, dus nooit buiten de
  documentmap; ontbrekend bestand telt als weg; `fsync` op de submap).
- `backend/src/aimm/evidence/api.py`: protocollen uitgebreid; `Evidence.delete_document`
  (niet-gevonden als het document niet bij dit aandeel hoort), `Evidence.file_in_use`,
  `DocumentStorage.remove`.
- `backend/src/aimm/application/bootstrap.py`: `Runtime.document_file_lock(sha256)`, een
  advisory lock per bestand op een eigen verbinding zonder transactie, zoals `import_lock`.
- `backend/src/aimm/application/use_cases.py`: `delete_document` (transactie, commit, daarna
  onder de lock controleren en opruimen; elke fout daarbij wordt gelogd, niet doorgegeven);
  `add_document` houdt dezelfde lock van opzoeken tot en met de commit.
- `backend/src/aimm/application/http.py`: `DELETE …/documents/{document_id}` → 204, 404
  `Document niet gevonden`; de toegangscontrole eist voor DELETE geen JSON-mediatype meer (wel
  de Origin).
- `backend/migrations/versions/0009_document_delete.py`: `GRANT DELETE ON evidence.documents
  TO aimm_app`.
- `frontend/src/lib/api-client.ts`: `deleteDocument`. `frontend/src/components/security-documents.tsx`:
  knop **Verwijderen**, inline bevestiging met bestandsnaam en "Verwijderen kan niet ongedaan
  worden gemaakt.", **Definitief verwijderen** / **Annuleren**; na succes sluiten leesweergave
  en brontypeformulier van dat document en ververst de lijst. `frontend/src/generated/*`
  opnieuw gegenereerd met `sh scripts/api-types.sh`.
- Tests: nieuw `backend/tests/test_document_delete_integration.py` (9 tests);
  `test_http.py` (DELETE: Origin vereist, geen JSON nodig); `test_documents_integration.py`
  en `test_document_text.py` aangepast aan de nieuwe parameter en het protocol;
  `frontend/tests/document-reader.ts` één stap in de bestaande Playwright-keten.
- Documentatie: `project/aimm_mvp.md` (de alinea uit de spec, letterlijk, als nieuwe alinea
  na de alinea met "met een bronrevisie;"), `README.md` (Verwijderen, Gedeelde bestanden,
  Herstel van een oudere back-up; de zin "Omdat documenten niet verdwijnen …" onder Back-up en
  herstel was niet meer waar en is vervangen; storingsregel bij de 500-download aangevuld),
  `ARCHITECTURE.md` (transactie- en lockvolgorde).

## Gelijktijdig toevoegen en verwijderen van hetzelfde bestand

Volledig in [plan.md](../plan.md#waarom-een-gelijktijdige-toevoeging-nooit-een-document-zonder-bestand-oplevert).
Kort: `add_document` houdt de lock per bestand van opzoeken via wegschrijven tot en met de
commit; `delete_document` houdt hem tijdens "gebruikt nog iemand dit bestand?" en het
verwijderen. Komt de toevoeging eerst, dan ziet de controle haar document; komt ze later, dan
is het bestand weg en schrijft `store` het opnieuw weg vóór het document wordt vastgelegd.
De documentrij zelf wordt buiten de lock verwijderd en gecommit; de controle ziet haar dus
nooit meer.

Bewijs: `test_adding_the_same_file_elsewhere_during_a_delete_never_loses_the_file` houdt een
toevoeging bij ASML vast ná het wegschrijven en vóór het vastleggen, laat het enige andere
document (Ahold) verwijderen en wacht tot dat verwijderen gecommit is en op de lock wacht
(`pg_locks`). Daarna is de download bij ASML 200 met dezelfde bytes. **Mutatieproef:** met de
lock in `delete_document` tijdelijk vervangen door `if True:` faalt de test met
`assert (500, …) == (200, …)`: een document zonder bestand. De code is daarna teruggezet
(`grep -c "if True"` gaf 0) en de volledige suite opnieuw gedraaid.

## Bestand na de commit; mislukt opruimen

- `test_the_file_is_removed_only_after_the_commit_and_outside_a_transaction`: de nep-opslag
  stelt bij `remove` vast dat geen Evidence-transactie open is en dat de database (via een
  aparte verbinding) al nul documenten, extracties en passages toont.
- `test_a_failed_file_removal_keeps_the_document_deleted`: `remove` gooit `PermissionError`;
  de use-case keert normaal terug, de database is leeg, het bestand blijft (wees-bestand) en
  het log toont `Documentbestand niet opgeruimd na verwijderen … PermissionError`.

## Overige vereiste gevallen

| Spec | Test |
|---|---|
| Document, extractie, passages en ongebruikt bestand weg; download en passage 404 | `test_delete_removes_document_text_and_unused_file` (ook extractie starten 404; het andere document blijft) |
| Gedeeld bestand bij twee aandelen | `test_a_shared_file_stays_until_the_last_document_is_deleted` |
| Onbekend, al verwijderd, ander aandeel: 404, niets gewijzigd | `test_unknown_deleted_or_foreign_document_gives_404_and_changes_nothing` (ook onbekend aandeel; tellingen en bestanden gelijk) |
| Opnieuw toevoegen: `created` waar, nieuwe ID | `test_the_same_file_can_be_added_again_as_a_new_document` (nieuwe extractie `bezig`, bestand opnieuw weggeschreven) |
| Extractie die na het verwijderen eindigt | `test_an_extraction_that_ends_after_the_delete_leaves_nothing` (verwijderen tijdens het lezen; `run_extraction` geeft `None`, nul rijen) |
| Rechten productie | `test_the_api_role_may_delete_a_document_but_not_change_its_file`; `test_the_delete_chain_runs_with_the_rights_of_the_api_role` (zie hieronder) |
| Bevestiging, annuleren, leesweergave sluit, lijst ververst | Playwright-stap "verwijderen na bevestiging sluit de leesweergave en ververst de lijst" (via `verify-1b.sh`) |

## Verwijderen met de rechten van `aimm_app` (R1-F2)

De andere integratietests draaien als eigenaar `aimm_test` en zien een ontbrekend recht dus
niet. Daarom kan `aimm_test` nu in een testomgeving omschakelen naar `aimm_app`.

**Inrichting.**
- `docker/db-init.sh`: alleen bij `AIMM_DB_TEST_AS_APP=1` geldt
  `GRANT aimm_app TO aimm_test WITH ADMIN FALSE, INHERIT FALSE, SET TRUE`. Zonder overerving
  krijgt `aimm_test` zelf geen apprechten, ook geen `CONNECT` op de applicatiedatabase. Een
  andere waarde dan `1`, `0` of leeg laat de initialisatie falen.
- `docker/setup-env.sh` zet `AIMM_DB_TEST_AS_APP=1` in elk env-bestand behalve de `.env` van de
  hoofdmap (main, `aimm-dev`). In een bestaande `.env` van een gekoppelde worktree vult het de
  regel aan. `compose.yaml` geeft de waarde alleen aan `db`. Een lidmaatschap geldt voor de
  hele instantie. Daarom komt het alleen in eigen, wegwerpbare instanties: worktrees en
  verify-projecten.
- Een volume van vóór deze inrichting krijgt de grant eenmalig met de hand; de README
  (Opbouw, Databaserollen) beschrijft dat met een controle op `COMPOSE_PROJECT_NAME`.
  Productierechten en migraties zijn ongewijzigd.

**Doelomgeving vóór de wijziging.** Het ging om een gekoppelde worktree (`git-dir` ≠
`git-common-dir`) met `COMPOSE_PROJECT_NAME=pm36-wt145-e8c090` en PostgreSQL 18.6.
`pg_has_role('aimm_test','aimm_app','MEMBER')` gaf `f`. Daarna gaf `sh docker/setup-env.sh`:
"alleen ontbrekende waarden toegevoegd: AIMM_DB_TEST_AS_APP". De grant is eenmalig in dit
volume gezet. `pg_auth_members` geeft daarna
`aimm_test|aimm_app|f|f|t` (admin, inherit, set). Aan `aimm-dev` is niets gewijzigd.

**Test.** `test_the_delete_chain_runs_with_the_rights_of_the_api_role` controleert eerst dat
`aimm_test` kan omschakelen en niets erft (`pg_has_role` SET waar, USAGE onwaar). Anders
faalt de test met een verwijzing naar de README. Opzet en controles lopen als eigenaar. Het
verwijderen loopt via HTTP met een eigen `Runtime`, waarvan elke verbinding start met
`options=-c role=aimm_app`; dat geldt ook voor de lockverbinding. Een SQLAlchemy-event legt
bij elke opdracht `current_user` vast. De test eist dat:
- alleen `aimm_app` voorkomt;
- DELETE op passages, extractie en document is uitgevoerd;
- `pg_advisory_lock` en de controle "gebruikt nog iemand dit bestand?" na de commit zijn
  uitgevoerd;
- het antwoord 204 is, met daarna nul documenten, extracties en passages en een lege
  documentmap.

**Mutatieproef.** Met de `GRANT DELETE` in `0009` tijdelijk vervangen door `pass` faalt de test
met `assert 500 == 204`. De code is teruggezet (`grep -c MUTATIE` gaf 0).

**Nieuw volume.** Twee wegwerpcontainers van de db-image van deze worktree draaiden zonder
poort en zonder benoemd volume:
- met de vlag: één lidmaatschap, `admin=false inherit=false set=true`;
- zonder vlag: geen lidmaatschap.

In beide gevallen weigert `psql -U aimm_test -d aimm` met "User does not have CONNECT
privilege". In een wegwerpclone als hoofdmap schreef `setup-env.sh` de vlag niet, ook niet bij
een tweede run. In het wegwerpproject van `verify-1b` (env via `--env-file`, dus met de vlag)
weigert de database `aimm_test` nog steeds op de applicatiedatabase. Dat het lidmaatschap daar
bestond, heb ik niet afzonderlijk uitgelezen; het volgt uit de code en de containerproef
hierboven.

| Commando (R1-F2, code in `c8f805f`) | Exit | Log |
|---|---|---|
| `docker compose run --build --rm -T test pytest tests/test_document_delete_integration.py -m integration -k api_role`, vóór de grant | 1, `(SET, overerving) = (False, False)` | `artifacts/test-red-20261107T205207Z.log` |
| idem, na de grant (vóór de opmaakcorrectie; de eindversie zit in de volle suite hieronder) | 0, `2 passed` | `artifacts/test-green-20261107T205227Z.log` |
| mutatie zonder `GRANT DELETE` in `0009` (teruggezet) | 1, `assert 500 == 204` | `artifacts/f2-4-verwijderen-mutatie-rol.log` |
| `sh scripts/check.sh` | 0, `LAAG 1 GESLAAGD` | `artifacts/check-20261107T205318Z.log` |
| `docker compose run --build --rm test` | 0, `46 passed` | `artifacts/test-20261107T205330Z.log` |
| `sh scripts/verify-1b.sh` | 0, `ALLE CONTROLES GESLAAGD` | `artifacts/verify-1b-20261107T205404Z.log` |
| `sh scripts/verify-deploy.sh` | 0, `ALLE CONTROLES GESLAAGD` | `artifacts/verify-deploy-20261107T205732Z.log` |
| `sh scripts/verify-compose-setup.sh` | 0, `COMPOSE-SETUP VERIFICATIE GESLAAGD` | `artifacts/verify-compose-setup-20261107T205901Z.log` |
| `sh scripts/verify-f2.1.sh` | 0, `F2.1 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.1-20261107T205904Z.log` |
| `sh scripts/verify-f2.6.sh` | 0, `F2.6 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.6-20261107T210003Z.log` |

Open: bestaande worktreevolumes van andere worktrees hebben de handmatige grant uit de README
nodig. Anders faalt deze ene test daar met de genoemde melding. R1-F1 en R1-F3 blijven
afgewezen, zoals eerder.

## Doelcontrole van de testgrant (R2-F1)

De review vond twee gaten. Ten eerste vergeleek `setup-env.sh` het doelpad letterlijk:
`--env-file .env --project aimm-dev` in de hoofdmap gaf daarom de vlag. Ten tweede kende
`db-init.sh` de doelomgeving niet. Het herstel heeft twee onafhankelijke sloten; beide
controleren vóór een schrijfactie of grant.

- `docker/setup-env.sh`: `--project aimm-dev` wordt geweigerd (exit 2, geen bestand). Het
  doelbestand en de `.env` van de hoofdmap worden gecanonicaliseerd met `realpath -m`. Zo geven
  een relatief pad, een absoluut pad, `..` en een symlink (ook een loze) hetzelfde pad. De
  hoofdmap is de eerste regel van `git worktree list`, dus ook vanuit een gekoppelde worktree.
  Een bestaand env-bestand met `COMPOSE_PROJECT_NAME=aimm-dev` krijgt de vlag niet.
- `compose.yaml` geeft `COMPOSE_PROJECT_NAME` als `AIMM_COMPOSE_PROJECT` aan `db`. Met de vlag
  weigert `docker/db-init.sh` de initialisatie (exit 1) voor `aimm-dev` of een lege naam,
  vóórdat er een rol bestaat. Dit slot werkt ook bij een met de hand gezette vlag.
- README (Databaserollen, tabel met variabelen) en `.env.example` beschrijven beide sloten.

Gevolg voor `aimm-dev`: de nieuwe omgevingsvariabele van `db` laat Compose de db-container bij
de volgende deploy opnieuw maken, op hetzelfde volume. `db-init.sh` draait dan niet; de vlag
staat daar niet. Aan `aimm-dev` is niets gewijzigd of gestart.

**Proef.** Eenmalig script `artifacts/r2f1-proef.sh` (log `artifacts/r2f1-proef.log`, exit 0,
`fouten: 0`). Het draait in een wegwerpclone als hoofdmap met een gekoppelde worktree. Voor
`db-init.sh` gebruikt het wegwerpcontainers van de herbouwde db-image van deze worktree, zonder
poort en met een anoniem volume. Daarna ruimt het alles op.

| Geval | Uitkomst |
|---|---|
| Gemeld: hoofdmap zonder `.env`, `--env-file .env --project aimm-dev` | exit 2, "Geweigerd: --project aimm-dev …", geen `.env` |
| Hoofdmap: `--env-file .env`, absoluut pad met `sub/..`, zonder opties | `.env` zonder vlag |
| Hoofdmap: loze symlink `link.env -> .env` | schrijven geweigerd (noclobber), geen `.env` |
| Worktree: absoluut, relatief (`../clone/.env`) en via een symlink naar de hoofdmap | `.env` van de hoofdmap zonder vlag |
| Worktree: bestaande `.env` met `COMPOSE_PROJECT_NAME=aimm-dev` | vlag niet aangevuld |
| Worktree: nieuwe `.env`; verify-bestand via `--env-file` | vlag 1 |
| `db-init`: vlag 1 + `aimm-dev`; vlag 1 + lege naam | exit 1, "Geweigerd: AIMM_DB_TEST_AS_APP=1 alleen in een testomgeving …" |
| `db-init`: `aimm-dev` zonder vlag | start, 0 lidmaatschappen |
| `db-init`: vlag 1 + testproject | start, 1 lidmaatschap |

**Geldige testomgeving met nieuw volume.** Een vers project (`setup-env.sh --env-file …
--project r2f1-fresh-109745`, dus met de vlag) draaide de roltest: `2 passed`. Het lidmaatschap
was `aimm_app|aimm_test|f|f|t` (admin, inherit, set). Daarna is het project opgeruimd met
`down --volumes --rmi all` (exit 0, geen containers over).

| Commando (R2-F1, code in `a9bc59c`) | Exit | Log |
|---|---|---|
| `sh artifacts/r2f1-proef.sh` | 0, 15× OK, `fouten: 0` | `artifacts/r2f1-proef.log` |
| roltest in een vers verify-achtig project (zie hierboven) | 0, `2 passed` | `artifacts/r2f1-fresh-roltest.log` |
| `sh scripts/check.sh` (vóór de commit, zelfde code) | 0, `LAAG 1 GESLAAGD` | `artifacts/check-20261107T211113Z.log` |
| `docker compose run --build --rm test` (bestaand volume van deze worktree) | 0, `46 passed` | `artifacts/test-20261107T211139Z.log` |
| `sh scripts/verify-1b.sh` | 0, `ALLE CONTROLES GESLAAGD` | `artifacts/verify-1b-20261107T211205Z.log` |
| `sh scripts/verify-deploy.sh` | 0, `ALLE CONTROLES GESLAAGD` | `artifacts/verify-deploy-20261107T211538Z.log` |
| `sh scripts/verify-compose-setup.sh` | 0, `COMPOSE-SETUP VERIFICATIE GESLAAGD` | `artifacts/verify-compose-setup-20261107T211656Z.log` |
| `sh scripts/verify-f2.1.sh` | 0, `F2.1 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.1-20261107T211658Z.log` |
| `sh scripts/verify-f2.6.sh` | 0, `F2.6 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.6-20261107T211755Z.log` |

`verify-select.sh` selecteerde deze vijf verify-scripts. Open: `setup-env.sh` vraagt nu
`realpath -m` (GNU coreutils), net als de runner en de host. Een vlag die iemand met de hand
in een `.env` buiten `aimm-dev` zet, houdt geen slot tegen; dat valt onder de handmatige
grant uit de README. Zelfcontrole: geen punten.

## Commando's en uitkomst

Branch `delivery/run-105-f2-4-verwijderen`: code in `8cc30f3`, verslag in `199ddbb` en de
slotcommit met deze tabel (alleen lokaal; niet gepusht of gemerged). `sh scripts/verify-select.sh` selecteerde: `check.sh`, de integratiesuite,
`verify-1b`, `verify-f2.1`, `verify-f2.6`.

| Commando | Exit | Log |
|---|---|---|
| `sh scripts/check.sh` | 0, `LAAG 1 GESLAAGD` (112 unit-tests) | `artifacts/check-20261107T201438Z.log` |
| `docker compose run --build --rm test` | 0, `45 passed` | `artifacts/test-20261107T201438Z.log` |
| idem, alleen `during_a_delete`, met de lock uitgeschakeld (mutatie, teruggezet) | 1, `assert (500, …) == (200, …)` | `artifacts/f2-4-verwijderen-mutatie.log` |
| `sh scripts/verify-1b.sh` (op `199ddbb`; Playwright-keten met de nieuwe verwijderstap: `1 passed`) | 0, `ALLE CONTROLES GESLAAGD` | `artifacts/verify-1b-20261107T201908Z.log` |
| `sh scripts/verify-f2.1.sh` (op `199ddbb`) | 0, `F2.1 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.1-20261107T202235Z.log` |
| `sh scripts/verify-f2.6.sh` (op `199ddbb`) | 0, `F2.6 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.6-20261107T202335Z.log` |

Een eerste run van de verify-scripts op `8cc30f3` faalde alleen op de controle van een schone
werkboom, omdat dit verslag tijdens de run ontstond (`verify-1b`: alle inhoudelijke stappen
groen, `AFWIJKING in stap 33`; `verify-f2.1` en `verify-f2.6`: stap 0). Na het committen van
het verslag (`199ddbb`, codegelijk aan `8cc30f3`) slaagden alle drie. De logs staan onder
`artifacts/` van deze runworktree en verdwijnen met die worktree; de beslissende regels staan
hierboven.

## Aandachtspunten voor de review

- **Migratie 0009.** De spec zegt "geen schemawijziging". Zonder `GRANT DELETE` faalt
  verwijderen in productie met `permission denied` (`api` draait als `aimm_app`); de tests
  draaien als eigenaar en zouden dat niet zien. `0009` wijzigt geen tabel, kolom of constraint
  en voegt geen `ON DELETE CASCADE` toe; precedent is `0007` (`GRANT UPDATE` op twee kolommen).
  Ik lees de invariant als "geen structuurwijziging". Is dat niet de bedoeling, dan is een
  eigenaarbesluit nodig: zonder dit recht kan de functie niet werken.
- De lock kost bij elke toevoeging één extra korte databaseverbinding (NullPool, zoals
  `import_lock`) en wacht zonder tijdslimiet; een houder doet alleen wegschrijven, een korte
  transactie of een `unlink`.
- Smalle race, geen dataverlies: start iemand **Opnieuw uitlezen** precies terwijl het
  document wordt verwijderd, dan kan dat verzoek op een foreign-key-fout stuiten (500); er
  blijft niets achter. Een toevoeging van hetzelfde bestand bij hetzelfde aandeel tijdens het
  verwijderen kan nog "stond al in dit dossier" melden voor het document dat net verdwijnt.
- Een DELETE die 404 geeft (bijvoorbeeld al in een ander tabblad verwijderd) toont "Niet
  gevonden." maar ververst de lijst niet; de volgende verversing of herladen doet dat wel.
- Bestaande wees-bestanden opruimen valt buiten de opdracht.

Zelfcontrole: 1 punt hersteld (Compleet: de README-zin over back-ups "Omdat documenten niet
verdwijnen" klopte niet meer).
