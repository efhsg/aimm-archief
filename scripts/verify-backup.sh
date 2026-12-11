#!/bin/sh
# Laag-2-verificatie van de databaseback-up (fase 2, F2.5) in een eigen wegwerpproject
# (scripts/verify-lib.sh), via de API-routes zoals het beheermenu ze gebruikt. Kern:
# de bestemming (geen bind-mount van een projectpad, alleen AIMM_BACKUP_DIR; een
# niet-main-instantie met AIMM_BACKUP_DIR weigert), de rechten van aimm_app op schema
# backup, de dagelijkse en de handmatige back-up, rotatie tot 30 zonder vreemde bestanden
# te raken, herstel met eerst een back-up van de huidige stand, weigering van een back-up
# met een andere schemaversie en een mislukt herstel zonder gevolgen. Documenten (F2.4):
# een bestand van precies 50 MB heen en terug via de web-ingang, de kopie naar
# /backups/documents met dezelfde SHA-256, een mislukte kopie die de back-up laat slagen
# en bij de volgende back-up alsnog volgt, en te openen documenten na herstel van een
# oudere back-up; alleen synthetische bestanden. EODHD (F2.6): hetzelfde herstel zet een
# nieuwere revisie terug naar de dataset van de back-up, gelezen via de API met gelijke
# data en nul leveranciersrequests (nepleverancier scripts/eodhd-fake.mjs, geblokkeerd).
# Analytics (opdracht 7): een run en variant zijn na herstel gelijk en herhaalbaar.
# Beslissen (opdracht 19): advies, beslissing en hun koppeling komen identiek terug.
# Geen geheimen, ook niet de synthetische EODHD-sleutel, in de back-uplogs.
# Stopt bij de eerste afwijking (exit 1); log: artifacts/verify-backup-<UTC>.log. De
# werkinstantie (aimm-dev of een worktree) en de back-upmap van main blijven
# onaangeroerd; geen enkele stap mount een hostpad.
#
# Gebruik vanuit de repository-root: sh scripts/verify-backup.sh
set -u

[ $# -eq 0 ] || {
    echo "Gebruik: sh scripts/verify-backup.sh" >&2
    exit 2
}

verify_name=verify-backup
# shellcheck source=scripts/verify-lib.sh
. "$(dirname "$0")/verify-lib.sh"

# Hostpad van main (README: Back-up en herstel); alleen voor `config` en als waarde in
# de omgeving van een container, nooit gemount.
main_backup_dir=/srv/aimm-backups

# Synthetische EODHD-sleutel: alleen voor de nepleverancier, nooit een echte waarde. Hij
# gaat via de omgeving (`-e NAAM` zonder waarde), zodat hij niet in het log komt.
fake_key=synthetisch-$(od -An -N8 -tx1 /dev/urandom | tr -d ' \n')
FAKE_EODHD_SCRIPT=$(cat "$root/scripts/eodhd-fake.mjs")
export FAKE_EODHD_SCRIPT

# Mounts uit `docker compose config`, als "dienst type bron doel" in het log; zet
# $binds op de bind-mounts ("bron doel"). De configuratie zelf bevat de geheimen en
# komt daarom niet in het log.
compose_mounts() {
    say "\$ dc --profile tools config (alleen de mounts in dit log)"
    dc --profile tools config >"$out" 2>&1 || fail "docker compose config faalde"
    mounts=$(awk '/^[^ ]/ { in_services = ($0 == "services:") }
        in_services && /^  [^ ].*:$/ { service = $1; sub(/:$/, "", service) }
        in_services && /^      - type: / { type = $3; getline; source = $2; getline; print service, type, source, $2 }' "$out")
    printf '%s\n' "$mounts" | stamp
    binds=$(printf '%s\n' "$mounts" | awk '$2 == "bind" { print $3, $4 }')
}

# SQL als migratierol in de db-container; uitvoer zonder opmaak.
db_sql() { must dc exec -T db sh -c 'psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "$1"' sh "$1"; }

value() { tr -d '\r\n' <"$out"; }

analyse_aannames() {
    dc exec -T api aimm analyse "$@" <"$root/backend/tests/fixtures/analytics-aannamebestand.json"
}

analyse_variant() {
    sed 's/"uitkeringsbasis": "beleid"/"uitkeringsbasis": {"waarde":"capaciteit","reden":"Toets uitkeringsruimte"}/' \
        "$root/backend/tests/fixtures/analytics-aannamebestand.json" |
        dc exec -T api aimm analyse variant "$1"
}

backup_advice() {
    # Vooraf gevuld historisch advies: deze proef toetst behoud bij back-up en herstel.
    dc exec -T api python - "$1" <<'PYADVIES'
import sys
from datetime import UTC, datetime
from uuid import UUID
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.equity_intelligence.contracts import AanbevelingInput
runtime = Runtime(load_settings())
try:
    with runtime.equity_intelligence() as equity:
        record = equity.recommend(UUID(sys.argv[1]), AanbevelingInput(
            "HOUDEN", "Back-upproef", ("EBIT-marge 10%",), "Marge onder 8%", "Back-upproef"),
            datetime.now(UTC))
    print("Aanbeveling", record.id)
finally:
    runtime.dispose()
PYADVIES
}

# SQL als aimm_app; `run`, zodat een weigering gecontroleerd kan worden. Een SQL-fout
# toont alleen de SQLSTATE.
app_sql() { run dc exec -T db sh -c 'PGPASSWORD="$AIMM_DB_APP_PASSWORD" psql -X -h 127.0.0.1 -U aimm_app -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -v VERBOSITY=sqlstate -Atc "$1"' sh "$1"; }

# Node-script via stdin in een wegwerpcontainer van de web-image in het stacknetwerk, met
# de sleutel in AIMM_KEY. Sleutel nooit in het log.
web_run() {
    { dc run --rm -T --no-deps -e AIMM_KEY -e WEB="$web" -e ORIGIN="$origin" web \
        node --input-type=module - "$@" 2>&1; echo $? >"$rc_file"; } | tee "$out" | stamp
    rc=$(cat "$rc_file")
    say "  exit $rc"
}

# API-verzoek via web met de sleutel als bearer (scripts/http-check.mjs). Faalt zonder antwoord.
api() {
    path=$1
    shift
    say "\$ api $path --auth bearer $*"
    web_run "$web$path" --auth bearer "$@" <"$root/scripts/http-check.mjs"
    [ "$rc" -eq 0 ] || fail "geen HTTP-antwoord voor $path"
}

analysis_records() {
    say "Advies en beslissing lezen via de analyseroute"
    web_run "$@" <<'JS'
import assert from "node:assert/strict";
const [path, adviceId] = process.argv.slice(2);
const url = process.env.WEB + path;
const headers = { Authorization: "Bearer " + process.env.AIMM_KEY, "Content-Type": "application/json" };
if (adviceId) {
  const written = await fetch(url + "/decisions", {
    method: "POST", headers,
    body: JSON.stringify({ keuze: "NIET KOPEN", reden: "Back-upproef", aanbeveling_id: adviceId }),
  });
  assert.equal(written.status, 201);
}
const response = await fetch(url, { headers });
assert.equal(response.status, 200);
const { aanbevelingen, beslissingen } = await response.json();
assert.equal(aanbevelingen.length, 1);
assert.equal(beslissingen.length, 1);
assert.equal(beslissingen[0].aanbeveling_id, aanbevelingen[0].id);
console.log("VASTLEGGINGEN " + JSON.stringify({ aanbevelingen, beslissingen }));
JS
    [ "$rc" -eq 0 ] || fail "vastleggingen lezen via analyseroute mislukt"
    records=$(sed -n 's/^VASTLEGGINGEN //p' "$out")
    [ -n "$records" ] || fail "geen advies en beslissing gelezen"
}

# Inline Node-script via stdin (WEB, ORIGIN, AIMM_KEY); $1: wat faalt bij exit ≠ 0.
web_node() {
    say "\$ dc run --rm -T --no-deps web node --input-type=module - (script: $1)"
    web_run
    [ "$rc" -eq 0 ] || fail "$1"
}

# Wacht tot de laatste aanvraag is afgerond; zet $job op "soort|status|bestand".
wait_job() {
    deadline=$(($(date +%s) + 60))
    while :; do
        job=$(dc exec -T db sh -c 'psql -X -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "SELECT kind, status, coalesce(file, '"''"') FROM backup.jobs ORDER BY id DESC LIMIT 1"' | tr -d '\r')
        case $job in *"|succeeded|"* | *"|failed|"*) break ;; esac
        [ "$(date +%s)" -lt "$deadline" ] || fail "aanvraag niet afgerond binnen 60 s: $job"
        sleep 2
    done
    say "Laatste aanvraag: $job"
}

# Aanvraag via de API (202) en wachten op de afloop; $1 is het pad onder /api/v1/backups.
request_job() {
    api "/api/v1/backups$1" --method POST
    expect_status 202
    wait_job
}

backups() { must dc exec -T backup ls -1A /backups; }

own() { grep -E '^aimm-[0-9]{8}T[0-9]{6}Z-(daily|manual|pre-restore)\.dump$' "$out" | tr -d '\r'; }

count_own() { own | wc -l | tr -d ' '; }

# Aantal pre-restore-back-ups in de uitvoer van `backups`.
pre_restores() { own | grep -c -- '-pre-restore\.dump$'; }

pre_set() { own | grep -- '-pre-restore\.dump$' | LC_ALL=C sort; }

check_pre_rotation() {
    backups
    [ "$(pre_restores)" -eq 30 ] || fail "verwacht 30 pre-restore-back-ups"
    newest_pre=$(pre_set | tail -n 1)
    [ "$(pre_set)" = "$(printf '%s\n%s\n' "$prior_pre" "$newest_pre" | tail -n +2)" ] ||
        fail "pre-restore-rotatie hield niet de 30 nieuwste"
}

# Verwachte API-velden: bestand, dumpversie, databaseversie, reden, evt. weigering.
# '-' betekent null.
check_schema() {
    say "Schemastatus via API: $*"
    web_run "$@" <<'JS'
import assert from "node:assert/strict";
const [name, dump, database, reason, refusal] = process.argv.slice(2).map((value) => value === "-" ? null : value);
const response = await fetch(process.env.WEB + "/api/v1/backups", {
  headers: { Authorization: "Bearer " + process.env.AIMM_KEY },
});
assert.equal(response.status, 200);
const { files, jobs } = await response.json();
const file = files.find((item) => item.name === name);
assert.ok(file, name);
assert.equal(file.schema_version, dump);
assert.equal(file.database_schema_version, database);
assert.equal(file.schema_matches, reason === null);
assert.equal(file.schema_reason, reason);
if (refusal) {
  const [job] = jobs;
  assert.equal(job.file, name);
  assert.equal(job.kind, "restore");
  assert.equal(job.status, "failed");
  assert.ok(job.message.includes(refusal), job.message);
}
JS
    [ "$rc" -eq 0 ] || fail "onjuiste schemastatus voor $1"
}

wait_sql() {
    wait_deadline=$(($(date +%s) + 60))
    while :; do
        db_sql "$1"
        [ -n "$(value)" ] && return 0
        [ "$(date +%s)" -lt "$wait_deadline" ] || fail "verwachte SQL-uitkomst bleef uit: $1"
        sleep 1
    done
}

# Per bestand in /backups/documents: "<SHA-256 van de inhoud> <bestandsnaam>", gesorteerd.
copied_documents() {
    must dc exec -T backup sh -c 'cd /backups/documents 2>/dev/null || exit 0
        for f in [0-9a-f][0-9a-f]/*; do
            [ -f "$f" ] && printf "%s %s\n" "$(sha256sum <"$f" | cut -d" " -f1)" "${f#*/}"
        done'
    copies=$(tr -d '\r' <"$out" | LC_ALL=C sort)
    [ -z "$(printf '%s\n' "$copies" | awk 'NF && $1 != $2')" ] || fail "kopie met een andere SHA-256 dan haar naam"
}

# Nepleverancier in EODHD-vorm als losse container in het stacknetwerk; cleanup in
# verify-lib.sh ruimt deze `run -d`-container op via het projectlabel.
start_fake() {
    fake_container="$project-eodhd"
    FAKE_EODHD_KEY=$fake_key
    export FAKE_EODHD_KEY
    must dc run -d --no-deps --name "$fake_container" \
        -e FAKE_EODHD_KEY -e FAKE_EODHD_SCRIPT web \
        sh -c 'exec node --input-type=module -e "$FAKE_EODHD_SCRIPT"'
    deadline=$(($(date +%s) + 30))
    until docker exec "$fake_container" node -e "fetch('http://127.0.0.1:8080/__count').then(() => process.exit(0), () => process.exit(1))" 2>/dev/null; do
        [ "$(date +%s)" -lt "$deadline" ] || fail "nepleverancier start niet"
        sleep 1
    done
}

fake() { must docker exec "$fake_container" node -e "fetch('http://127.0.0.1:8080$1', { method: '${2:-GET}' }).then((r) => r.text()).then(console.log)"; }

# Teller van de nepleverancier; stil, zodat de functie in $(…) bruikbaar is.
requests() {
    docker exec "$fake_container" node -e "fetch('http://127.0.0.1:8080/__count').then((r) => r.json()).then((b) => console.log(b.requests))" 2>&1
}

# Import van dataset $1 via de CLI; sleutel en adres van de nepleverancier staan alleen
# tijdens deze aanroep in de omgeving.
eodhd_import() {
    EODHD_API_KEY=$fake_key
    EODHD_BASE_URL="http://$fake_container:8080/api"
    export EODHD_API_KEY EODHD_BASE_URL
    run dc run --rm -T -e EODHD_API_KEY -e EODHD_BASE_URL api aimm import eodhd "$eodhd_id" --dataset "$@"
    unset EODHD_API_KEY EODHD_BASE_URL
    [ "$rc" -eq 0 ] || fail "EODHD-import exit $rc"
}

# Leest bedrijfsdata via de API (scripts/company-data-read.mjs); zet $reading op de
# uitvoer zonder tijdstempels.
read_data() {
    say "\$ dc run --rm -T --no-deps web node --input-type=module - $web $eodhd_id < scripts/company-data-read.mjs"
    web_run "$web" "$eodhd_id" <"$root/scripts/company-data-read.mjs"
    [ "$rc" -eq 0 ] || fail "lezen via de API mislukt (exit $rc)"
    reading=$(grep -E '^(API|DATASET) ' "$out")
}

say "AIMM verificatie back-up; log: $log"

source_commit start

begin "Wegwerpproject: eigen env-bestand, projectnaam, web- en databasepoort"
create_project

begin "Geen bind-mount van een projectpad; alleen AIMM_BACKUP_DIR (docker compose config)"
compose_mounts
[ -n "$mounts" ] || fail "geen mounts gevonden in docker compose config"
[ -z "$binds" ] || fail "bind-mounts zonder AIMM_BACKUP_DIR: $binds"
say "Met AIMM_BACKUP_DIR=$main_backup_dir (tijdelijk geëxporteerd, daarna weer ongezet):"
AIMM_BACKUP_DIR=$main_backup_dir
export AIMM_BACKUP_DIR
compose_mounts
unset AIMM_BACKUP_DIR
[ "$binds" = "$main_backup_dir /backups" ] || fail "verwacht alleen $main_backup_dir op /backups, gevonden: $binds"

begin "Images bouwen (met buildcache)"
must dc build db api web backup

begin "Database starten, migreren en seeden"
must dc up -d --wait --wait-timeout 120 db
must dc run --rm -T migrate
db_sql "SELECT version_num FROM public.alembic_version"
head=$(value)
[ -n "$head" ] || fail "geen schemaversie in de database"
must dc run --rm -T api aimm seed
db_sql "SELECT id FROM securities.securities"
security_id=$(value)
[ -n "$security_id" ] || fail "geen effect-ID uit de seed"

begin "Rechten: aimm_app leest schema backup en wijzigt er niets"
app_sql "SELECT count(*) FROM backup.jobs, backup.files" || fail "aimm_app kan backup niet lezen"
app_sql "UPDATE backup.jobs SET status = 'failed'" && fail "aimm_app mag een aanvraag wijzigen"
expect "42501"
app_sql "INSERT INTO backup.jobs (kind, file) VALUES ('restore', '../../etc/passwd')" &&
    fail "ongeldige bestandsnaam geaccepteerd"
expect "23514"

begin "Automatisch: de dagelijkse back-up bij de start van de dienst"
must dc up -d --wait --wait-timeout 180 api web backup
wait_job
case $job in "daily|succeeded|aimm-"*"-daily.dump") ;; *) fail "geen geslaagde dagelijkse back-up: $job" ;; esac
daily=$(printf '%s' "$job" | cut -d'|' -f3)
backups
[ "$(count_own)" -eq 1 ] || fail "verwacht precies één back-up"
check_schema "$daily" "$head" "$head" -
# Het documentvolume is alleen-lezen voor de back-updienst: een back-up wijzigt geen document.
must docker inspect -f '{{range .Mounts}}{{.Type}}:{{.Name}}:{{.Destination}}:rw={{.RW}}{{println}}{{end}}' "$(container backup)"
mounts=$(tr -d '\r' <"$out" | sed '/^$/d' | sort | tr '\n' ' ')
[ "$mounts" = "volume:${project}_backups:/backups:rw=true volume:${project}_documents:/documents:rw=false " ] ||
    fail "backup: mounts '$mounts'"

begin "Niet-main met AIMM_BACKUP_DIR weigert te starten (alleen de omgeving, geen mount)"
backups
before=$(cat "$out")
run dc run --rm -T --no-deps -e AIMM_BACKUP_DIR=$main_backup_dir backup &&
    fail "backup startte met AIMM_BACKUP_DIR in $project"
backups
[ "$(cat "$out")" = "$before" ] || fail "de inhoud van /backups is veranderd"

begin "Bij start telt een passende dump die nog niet in het overzicht staat"
must dc stop backup
indexed_daily=aimm-20250201T000000Z-daily.dump
must dc run --rm -T --no-deps --entrypoint mv backup "/backups/$daily" "/backups/$indexed_daily"
must dc up -d backup
wait_sql "SELECT name FROM backup.files WHERE name = '$indexed_daily' AND schema_version = '$head'"
check_schema "$indexed_daily" "$head" "$head" -
db_sql "SELECT count(*) FROM backup.jobs WHERE kind = 'manual'"
[ "$(value)" = 0 ] || fail "passende back-up leidde tot een extra manual"

begin "Een migratie bij stilstand verandert direct de lijst en levert bij start een passende manual"
# Leg in de wegwerpcontainer de laatste aanvraag vast aan elke rondegrens (sleep 5).
# De herstart hieronder zorgt dat de dienst de tijdelijke sleep uit PATH gebruikt.
say "Plaats de rondewaarneming in de wegwerpcontainer backup"
dc exec -T backup sh -c 'cat > /usr/local/bin/sleep && chmod 755 /usr/local/bin/sleep' <<'SH' ||
    fail "rondewaarneming installeren mislukt"
#!/bin/sh
if [ "$#" -eq 1 ] && [ "$1" = 5 ]; then
    last_job=$(psql -X -qAt -v ON_ERROR_STOP=1 -c "
        SELECT id, kind, status FROM backup.jobs
        WHERE backup.database_version() = 'verify_live' ORDER BY id DESC LIMIT 1")
    [ -z "$last_job" ] || printf 'Verificatieronde: %s\n' "$last_job"
fi
exec /usr/bin/sleep "$@"
SH
must dc stop backup
db_sql "UPDATE public.alembic_version SET version_num = 'verify_start'"
check_schema "$indexed_daily" "$head" verify_start version_mismatch
must dc start backup
wait_sql "SELECT file FROM backup.jobs WHERE kind = 'manual' AND status = 'succeeded'"
other=$(value)
check_schema "$other" verify_start verify_start -

begin "Een versieovergang tijdens een lopende aanvraag levert in de volgende ronde één passende manual"
# pg_dump heeft zijn snapshot genomen wanneer het tegen deze tabelvergrendeling wacht.
dc exec -T -e PGAPPNAME=verify_backup_hold db sh -c '
    exec psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" \
        -c "BEGIN; LOCK TABLE securities.securities IN ACCESS EXCLUSIVE MODE; SELECT pg_sleep(90)"
' > /dev/null 2>&1 &
holder=$!
wait_sql "SELECT pid FROM pg_stat_activity WHERE application_name = 'verify_backup_hold' AND wait_event = 'PgSleep'"
holder_db_pid=$(value)
api "/api/v1/backups" --method POST
expect_status 202
wait_sql "SELECT j.id FROM backup.jobs j WHERE j.kind = 'manual' AND j.status = 'running'
    AND EXISTS (SELECT 1 FROM pg_stat_activity WHERE application_name = 'pg_dump' AND wait_event_type = 'Lock')"
running_id=$(value)
db_sql "UPDATE public.alembic_version SET version_num = 'verify_live'"
db_sql "SELECT pg_terminate_backend($holder_db_pid)"
wait "$holder" || :
round_deadline=$(($(date +%s) + 60))
while :; do
    round_logs=$(dc logs --no-color backup) || fail "rondewaarneming lezen mislukt"
    rounds=$(printf '%s\n' "$round_logs" | sed -n 's/^.* | Verificatieronde: //p' | head -n 2)
    [ "$(printf '%s\n' "$rounds" | awk 'NF { n++ } END { print n+0 }')" -lt 2 ] || break
    [ "$(date +%s)" -lt "$round_deadline" ] || fail "twee rondegrenzen met leesbare nieuwe versie bleven uit"
    sleep 1
done
say "Rondegrenzen met verify_live (id|soort|status):"
printf '%s\n' "$rounds" | stamp
[ "$(printf '%s\n' "$rounds" | head -n 1)" = "$running_id|manual|succeeded" ] ||
    fail "de lopende aanvraag was niet klaar aan het begin van de eerste passende ronde"
next_round=$(printf '%s\n' "$rounds" | tail -n 1)
IFS='|' read -r live_id live_kind live_status <<EOF
$next_round
EOF
[ "$live_id" -gt "$running_id" ] && [ "$live_kind" = manual ] && [ "$live_status" = succeeded ] ||
    fail "geen geslaagde manual-poging in de eerste passende controleronde"
db_sql "SELECT file FROM backup.jobs WHERE id = $live_id AND kind = 'manual' AND status = 'succeeded'"
live=$(value)
check_schema "$live" verify_live verify_live -
db_sql "SELECT file FROM backup.jobs WHERE id = $running_id AND status = 'succeeded'"
check_schema "$(value)" verify_start verify_live version_mismatch
db_sql "SELECT string_agg(kind || ':' || status, ',' ORDER BY id) FROM backup.jobs WHERE id > $running_id"
[ "$(value)" = "manual:succeeded" ] || fail "na de lopende aanvraag werd niet precies één manual gemaakt"
db_sql "UPDATE public.alembic_version SET version_num = '$head'"

begin "Rotatie per soort: 31 daily, 31 manual en 2 pre-restore, plus een vreemd bestand"
must dc exec -T backup sh -c 'cd /backups && for d in $(seq 1 30); do
    : >"aimm-202501$(printf %02d "$d")T000000Z-daily.dump"; done
    for d in $(seq 1 27); do
        : >"aimm-202501$(printf %02d "$d")T000000Z-manual.dump"; done
    for d in 01 02; do
        cp "$1" "aimm-202501${d}T000000Z-pre-restore.dump" || exit 1
    done
    : >aimm-20240101T000000Z-daily.dump.bak' sh "$indexed_daily"
request_job ""
case $job in "manual|succeeded|aimm-"*"-manual.dump") ;; *) fail "geen geslaagde handmatige back-up: $job" ;; esac
backups
for backup_kind in daily manual; do
    [ "$(own | grep -c -- "-$backup_kind\.dump$")" -eq 30 ] ||
        fail "na rotatie geen 30 $backup_kind-bestanden"
    grep -qx "aimm-20250101T000000Z-$backup_kind.dump" "$out" && fail "oudste $backup_kind is niet weg"
    grep -qx "aimm-20250102T000000Z-$backup_kind.dump" "$out" || fail "oudste bewaarde $backup_kind ontbreekt"
done
[ "$(pre_restores)" -eq 2 ] || fail "pre-restore-reeks gewijzigd door rotatie"
grep -qx aimm-20240101T000000Z-daily.dump.bak "$out" || fail "het vreemde bestand is verwijderd"

begin "Herstel via de API, met eerst een back-up van de huidige stand"
# EODHD: vóór de back-up de dataset met drie prijswaarnemingen en de gelezen referentie.
start_fake
api /api/v1/securities --method POST --json '{"company_name":"Verzonnen Voorbeeld N.V.","name":"Verzonnen Voorbeeld","isin":"NL000VRZN004","share_class":"Gewoon","listings":[{"exchange":"XAMS","symbol":"VRZN","currency":"EUR","quote_unit":"1","provider_identifiers":[{"provider":"eodhd","code":"VRZN.AS","valid_from":"2026-01-01"}]}]}' --field id
expect_status 201
eodhd_id=$(sed -n 's/^FIELD \([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$eodhd_id" ] || fail "geen effect-ID voor EODHD"
eodhd_import eod
# De fundamentals geven het boekjaar en daarmee de rekenvaluta van het snapshot.
eodhd_import fundamentals
read_data
expect "DATASET eod current prijzen 3 "
eodhd_reference=$reading
# Peildatum op de laatste slotkoers van de nepleverancier (scripts/eodhd-fake.mjs).
must dc exec -T api aimm snapshot maken "$eodhd_id" --peildatum 2026-10-30
snapshot_id=$(sed -n 's/^Snapshot \([0-9a-f-]\{36\}\) .*/\1/p' "$out")
[ -n "$snapshot_id" ] || fail "geen snapshot-ID voor Analytics"
must analyse_aannames run --effect "$eodhd_id" --snapshot "$snapshot_id"
run_id=$(sed -n 's/^Run \([0-9a-f-]\{36\}\) (nieuw)$/\1/p' "$out")
[ -n "$run_id" ] || fail "geen run-ID voor Analytics"
must analyse_variant "$run_id"
variant_id=$(sed -n 's/^Run \([0-9a-f-]\{36\}\) (nieuw)$/\1/p' "$out")
[ -n "$variant_id" ] || fail "geen variant-ID voor Analytics"
must dc exec -T api aimm analyse toon "$run_id"
run_reference=$(cat "$out")
must dc exec -T api aimm analyse toon "$variant_id"
variant_reference=$(cat "$out")
must backup_advice "$run_id"
advice_id=$(awk '/^Aanbeveling / {print $2}' "$out")
[ -n "$advice_id" ] || fail "geen advies-ID"
analysis_path="/api/v1/securities/$eodhd_id/analyses/$run_id"
analysis_records "$analysis_path" "$advice_id"
records_reference=$records
db_sql "UPDATE securities.securities SET name = 'Stand van de back-up' WHERE id = '$security_id'"
request_job ""
chosen=$(printf '%s' "$job" | cut -d'|' -f3)
# Na de back-up: een nieuwe EODHD-revisie met vier prijswaarnemingen en een andere naam.
fake /__mode/changed POST
eodhd_import eod --force
fake /__mode/blocked POST
read_data
expect "DATASET eod current prijzen 4 "
db_sql "UPDATE securities.securities SET name = 'Stand vóór herstel' WHERE id = '$security_id'"
api "/api/v1/securities/$eodhd_id" --method DELETE
expect_status 204
api "$analysis_path"
expect_status 404
backups
pre_count=$(pre_restores)
request_job "/$chosen/restore"
case $job in "restore|succeeded|$chosen") ;; *) fail "herstel niet geslaagd: $job" ;; esac
backups
pre=$(own | grep -- '-pre-restore\.dump$' | sort | tail -n 1)
[ "$(pre_restores)" -eq $((pre_count + 1)) ] || fail "geen back-up van de stand vóór herstel"
grep -qx "$chosen" "$out" || fail "de herstelde back-up $chosen is weg"
[ "$(own | grep -c -- '-daily\.dump$')" -eq 30 ] || fail "daily-reeks gewijzigd door herstel"
[ "$(own | grep -c -- '-manual\.dump$')" -eq 30 ] || fail "manual-reeks gewijzigd door herstel"
must dc exec -T backup sh -c "pg_restore --data-only --table=securities -f - /backups/$pre | grep -c 'Stand vóór herstel'"
db_sql "SELECT name FROM securities.securities WHERE id = '$security_id'"
[ "$(value)" = "Stand van de back-up" ] || fail "na herstel niet de naam uit de back-up"
db_sql "SELECT version_num FROM public.alembic_version"
[ "$(value)" = "$head" ] || fail "na herstel niet op schemaversie $head"
# EODHD na hetzelfde herstel: de dataset van de back-up, via de API gelezen met
# geblokkeerde leverancier.
blocked_from=$(requests)
read_data
[ "$reading" = "$eodhd_reference" ] || fail "na herstel andere EODHD-data dan in de back-up"
[ "$(requests)" = "$blocked_from" ] || fail "lezen na herstel deed leveranciersrequests"
say "EODHD-herstel: dezelfde data en geen extra leveranciersrequests ($blocked_from)"
must dc exec -T api aimm analyse toon "$run_id"
[ "$(cat "$out")" = "$run_reference" ] || fail "run verschilt na herstel"
must dc exec -T api aimm analyse toon "$variant_id"
[ "$(cat "$out")" = "$variant_reference" ] || fail "variant verschilt na herstel"
for restored_run in "$run_id" "$variant_id"; do
    must dc exec -T api aimm analyse herhaal "$restored_run"
    expect "0 verschillen"
done
say "Analytics-herstel: run en variant zijn gelijk en herhaalbaar"
analysis_records "$analysis_path"
[ "$records" = "$records_reference" ] || fail "advies of beslissing verschilt na herstel"
say "Advies, beslissing en koppeling identiek na herstel"

begin "Herstel van een back-up met een andere schemaversie: geweigerd vóór enige wijziging"
check_schema "$other" verify_start "$head" version_mismatch
backups
pre_count=$(pre_restores)
request_job "/$other/restore"
case $job in "restore|failed|$other") ;; *) fail "verwacht een geweigerd herstel: $job" ;; esac
check_schema "$other" verify_start "$head" version_mismatch "andere schemaversie: back-up verify_start, database $head"
db_sql "SELECT name FROM securities.securities WHERE id = '$security_id'"
[ "$(value)" = "Stand van de back-up" ] || fail "geweigerd herstel wijzigde de data"
backups
[ "$(pre_restores)" -eq "$pre_count" ] || fail "geweigerd herstel maakte toch een pre-restore-back-up"
db_sql "SELECT version_num FROM public.alembic_version"
[ "$(value)" = "$head" ] || fail "schemaversie gewijzigd door een geweigerd herstel"

begin "Onleesbare dumpversie en ontbrekende databaseversie blijven zichtbaar en blokkeren herstel"
unreadable=aimm-20250102T000000Z-daily.dump
check_schema "$unreadable" - "$head" backup_version_unknown
request_job "/$unreadable/restore"
[ "$job" = "restore|failed|$unreadable" ] || fail "verwacht weigering voor onleesbare dump: $job"
check_schema "$unreadable" - "$head" backup_version_unknown "schemaversie van de back-up niet leesbaar"
db_sql "SELECT version_num FROM public.alembic_version"
[ "$(value)" = "$head" ] || fail "weigering van onleesbare dump wijzigde de databaseversie"
db_sql "SELECT name FROM securities.securities WHERE id = '$security_id'"
[ "$(value)" = "Stand van de back-up" ] || fail "weigering van onleesbare dump wijzigde de data"
backups
[ "$(pre_restores)" -eq "$pre_count" ] || fail "weigering van onleesbare dump maakte een pre-restore"
db_sql "ALTER TABLE public.alembic_version RENAME TO verify_alembic_version"
check_schema "$chosen" "$head" - database_version_unknown
check_schema "$unreadable" - - database_version_unknown
request_job "/$chosen/restore"
[ "$job" = "restore|failed|$chosen" ] || fail "verwacht weigering zonder databaseversie: $job"
check_schema "$chosen" "$head" - database_version_unknown "schemaversie van de database niet leesbaar"
db_sql "SELECT to_regclass('public.alembic_version') IS NULL, version_num FROM public.verify_alembic_version"
[ "$(value)" = "t|$head" ] || fail "weigering wijzigde de opgeslagen versie"
db_sql "SELECT name FROM securities.securities WHERE id = '$security_id'"
[ "$(value)" = "Stand van de back-up" ] || fail "weigering zonder databaseversie wijzigde de data"
backups
[ "$(pre_restores)" -eq "$pre_count" ] || fail "weigering zonder databaseversie maakte een pre-restore"
check_schema "$chosen" "$head" - database_version_unknown
db_sql "ALTER TABLE public.verify_alembic_version RENAME TO alembic_version"

begin "Herstel de oudste van 30 passende pre-restore-back-ups voordat die wordt geroteerd"
must dc exec -T backup sh -c 'cd /backups && for d in $(seq 1 29); do
    cp "$1" "aimm-202501$(printf %02d "$d")T000000Z-pre-restore.dump" || exit 1
done' sh "$chosen"
backups
[ "$(pre_restores)" -eq 30 ] || fail "verwacht vóór herstel 30 pre-restore-back-ups"
prior_pre=$(pre_set)
oldest_pre=$(printf '%s\n' "$prior_pre" | head -n 1)
db_sql "UPDATE securities.securities SET name = 'Stand vóór herstel van oudste' WHERE id = '$security_id'"
request_job "/$oldest_pre/restore"
[ "$job" = "restore|succeeded|$oldest_pre" ] || fail "herstel van oudste pre-restore niet geslaagd: $job"
check_pre_rotation
db_sql "SELECT name FROM securities.securities WHERE id = '$security_id'"
[ "$(value)" = "Stand van de back-up" ] || fail "oudste pre-restore bracht de data niet terug"

begin "Mislukt herstel (een afhankelijk object blokkeert) laat de database ongewijzigd"
# Een geldige back-up met de juiste versie; een view op de tabel laat de DROP van
# pg_restore --clean falen, midden in de transactie.
backups
[ "$(pre_restores)" -eq 30 ] || fail "verwacht vóór mislukt herstel 30 pre-restore-back-ups"
prior_pre=$(pre_set)
db_sql "CREATE VIEW public.verify_blokkade AS SELECT id FROM securities.securities"
db_sql "UPDATE securities.securities SET name = 'Stand vóór mislukt herstel' WHERE id = '$security_id'"
request_job "/$chosen/restore"
case $job in "restore|failed|$chosen") ;; *) fail "verwacht een mislukt herstel: $job" ;; esac
check_pre_rotation
must dc exec -T backup sh -c "pg_restore --data-only --table=securities -f - /backups/$newest_pre | grep -c 'Stand vóór mislukt herstel'"
db_sql "SELECT name FROM securities.securities WHERE id = '$security_id'"
[ "$(value)" = "Stand vóór mislukt herstel" ] || fail "mislukt herstel wijzigde de data"
db_sql "SELECT count(*) FROM pg_views WHERE viewname = 'verify_blokkade'"
[ "$(value)" = 1 ] || fail "de blokkerende view is weg: het herstel is niet teruggedraaid"
db_sql "DROP VIEW public.verify_blokkade"

begin "Documenten via de web-ingang: precies 50 MB heen en terug, byte voor byte gelijk"
web_node "documenten via de web-ingang" <<JS
import { createHash, randomBytes } from "node:crypto";
const headers = { Authorization: \`Bearer \${process.env.AIMM_KEY}\`, Origin: process.env.ORIGIN };
const documents = \`\${process.env.WEB}/api/v1/securities/$security_id/documents\`;
const sha = (bytes) => createHash("sha256").update(bytes).digest("hex");
const add = async (name, type, body) => {
  const r = await fetch(\`\${documents}?filename=\${encodeURIComponent(name)}&source_type=jaarverslag\`,
    { method: "POST", headers: { ...headers, "Content-Type": type }, body, signal: AbortSignal.timeout(300_000) });
  if (r.status !== 201) throw new Error(\`\${name}: HTTP \${r.status}\`);
  return r.json();
};
const big = Buffer.concat([Buffer.from("%PDF-1.7\n"), randomBytes(50 * 1024 * 1024 - 9)]);
const doc = await add("jaarverslag 50MB.pdf", "application/pdf", big);
const down = await fetch(\`\${documents}/\${doc.id}\`, { headers, signal: AbortSignal.timeout(300_000) });
const bytes = Buffer.from(await down.arrayBuffer());
const note = await add("notulen.txt", "text/plain", "Notulen AVA — synthetisch\n");
console.log(\`GROOT status=\${down.status} grootte=\${bytes.length} gelijk=\${bytes.equals(big)} sha-api=\${doc.sha256 === sha(big)}\`);
console.log(\`SHA \${doc.sha256} \${note.sha256}\`);
JS
grep -qx "GROOT status=200 grootte=52428800 gelijk=true sha-api=true" "$out" ||
    fail "het document van 50 MB kwam niet ongeschonden terug"
big_sha=$(sed -n 's/^SHA \([0-9a-f]\{64\}\) [0-9a-f]\{64\}$/\1/p' "$out")
text_sha=$(sed -n 's/^SHA [0-9a-f]\{64\} \([0-9a-f]\{64\}\)$/\1/p' "$out")
[ -n "$big_sha" ] && [ -n "$text_sha" ] || fail "geen SHA-256 van de toegevoegde documenten"

begin "Mislukte documentkopie: de back-up slaagt, het document ontbreekt in de kopie"
big_ref=$(printf '%s' "$big_sha" | cut -c1-2)/$big_sha
# Tijdelijk onleesbaar voor de back-updienst (containerroot zonder capabilities).
must dc exec -T api chmod 600 "/data/documents/$big_ref"
request_job ""
case $job in "manual|succeeded|aimm-"*"-manual.dump") ;; *) fail "back-up niet geslaagd bij een mislukte kopie: $job" ;; esac
copied_documents
[ "$copies" = "$text_sha $text_sha" ] || fail "verwacht alleen het tekstbestand in /backups/documents: $copies"
must dc exec -T api chmod 644 "/data/documents/$big_ref"

begin "Volgende back-up kopieert het alsnog: elk document in /backups/documents, met dezelfde SHA-256"
request_job ""
case $job in "manual|succeeded|aimm-"*"-manual.dump") ;; *) fail "geen geslaagde back-up: $job" ;; esac
older=$(printf '%s' "$job" | cut -d'|' -f3)
db_sql "SELECT sha256 || ' ' || sha256 FROM evidence.documents ORDER BY 1"
expected=$(tr -d '\r' <"$out" | LC_ALL=C sort)
copied_documents
[ "$copies" = "$expected" ] || fail "documenten en kopieën verschillen: '$copies' tegenover '$expected'"

begin "Herstel van de oudere back-up $older: de documenten daaruit zijn te openen"
web_node "nieuw document na de back-up" <<JS
const r = await fetch(\`\${process.env.WEB}/api/v1/securities/$security_id/documents?filename=na-backup.txt&source_type=jaarverslag\`, { method: "POST",
  headers: { Authorization: \`Bearer \${process.env.AIMM_KEY}\`, Origin: process.env.ORIGIN, "Content-Type": "text/plain" },
  body: "Toegevoegd na de back-up\n" });
console.log(\`HTTP \${r.status}\`);
JS
expect_status 201
request_job "/$older/restore"
case $job in "restore|succeeded|$older") ;; *) fail "herstel niet geslaagd: $job" ;; esac
web_node "documenten na herstel" <<JS
import { createHash } from "node:crypto";
const headers = { Authorization: \`Bearer \${process.env.AIMM_KEY}\` };
const documents = \`\${process.env.WEB}/api/v1/securities/$security_id/documents\`;
const list = await (await fetch(documents, { headers })).json();
console.log(\`LIJST \${list.map((d) => d.sha256).sort().join(" ")}\`);
for (const d of list) {
  const r = await fetch(\`\${documents}/\${d.id}\`, { headers, signal: AbortSignal.timeout(300_000) });
  const sha = createHash("sha256").update(Buffer.from(await r.arrayBuffer())).digest("hex");
  console.log(\`OPEN \${d.sha256} status=\${r.status} gelijk=\${sha === d.sha256}\`);
}
JS
[ "$(sed -n 's/^LIJST //p' "$out")" = "$(printf '%s\n%s\n' "$big_sha" "$text_sha" | LC_ALL=C sort | tr '\n' ' ' | sed 's/ $//')" ] ||
    fail "na herstel niet precies de documenten van de back-up"
[ "$(grep -c '^OPEN [0-9a-f]\{64\} status=200 gelijk=true$' "$out")" -eq 2 ] || fail "een document uit de back-up is niet te openen"

begin "Geen geheimen in de logs van de back-updienst"
dc logs --no-color backup >"$out" 2>&1
for name in POSTGRES_PASSWORD AIMM_API_KEY AIMM_DB_APP_PASSWORD; do
    value=$(env_value "$name")
    if grep -qF -- "$value" "$out" || grep -qF -- "$value" "$log"; then
        fail_without_logs "de waarde van $name staat in de logs"
    fi
done
if grep -qF -- "$fake_key" "$out" || grep -qF -- "$fake_key" "$log"; then
    fail_without_logs "de EODHD-sleutel staat in de logs van de back-updienst of in dit log"
fi
say "Geen geheimen en geen EODHD-sleutel in de back-uplogs"

source_commit end
say "ALLE CONTROLES GESLAAGD"
