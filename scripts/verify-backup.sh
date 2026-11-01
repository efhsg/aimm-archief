#!/bin/sh
# Laag-2-verificatie van de databaseback-up (fase 2, F2.5) in een eigen wegwerpproject
# (scripts/verify-lib.sh): automatische en handmatige back-up (beheermenu), rotatie tot
# 30 met een vreemd bestand, herstel via het menu met de back-up van vóór het herstel,
# een mislukt herstel zonder gevolgen, rechten van aimm_app, en dat een niet-main-
# instantie niet naar een externe map (Drive) schrijft. Stopt bij de eerste afwijking
# (exit 1); log en screenshots: artifacts/verify-backup-<UTC>.log en …-<label>.png.
# De werkinstantie (aimm-dev of een worktree) en de echte Drive-map blijven onaangeroerd.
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

drive="$root/artifacts/.verify-backup-$started-drive"

# SQL als migratierol in de db-container; uitvoer zonder opmaak.
db_sql() { must dc exec -T db sh -c 'psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "$1"' sh "$1"; }

# SQL als aimm_app; `run`, zodat een weigering gecontroleerd kan worden.
app_sql() { run dc exec -T db sh -c 'PGPASSWORD="$AIMM_DB_APP_PASSWORD" psql -X -h 127.0.0.1 -U aimm_app -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -Atc "$1"' sh "$1"; }

# API-verzoek met de sleutel als bearer (`--auth none` erachter: zonder), vanuit de
# e2e-container in het stacknetwerk; scripts/http-check.mjs via stdin. Faalt zonder antwoord.
api() {
    path=$1
    shift
    say "\$ api $path --auth bearer $*"
    { dc run --rm -T --no-deps -e AIMM_KEY e2e node --input-type=module - "$web$path" --auth bearer "$@" \
        <"$root/scripts/http-check.mjs" 2>&1; echo $? >"$rc_file"; } | tee "$out" | stamp
    rc=$(cat "$rc_file")
    say "  exit $rc"
    [ "$rc" -eq 0 ] || fail "geen HTTP-antwoord voor $path"
}

# Beheermenu in Chromium (scripts/backup-menu.mjs); screenshot naar artifacts/.
menu() {
    label=$1
    shift
    shot="$root/artifacts/verify-backup-$started-$label.png"
    say "\$ dc run --rm -T --no-deps e2e node --input-type=module - $* < scripts/backup-menu.mjs"
    dc run --rm -T --no-deps e2e node --input-type=module - "$@" <"$root/scripts/backup-menu.mjs" >"$out" 2>&1
    rc=$?
    sed -n 's/^PNG //p' "$out" | base64 -d >"$shot" 2>/dev/null
    sed -i '/^PNG /d' "$out"
    stamp <"$out"
    say "  exit $rc; screenshot $shot"
    [ "$rc" -eq 0 ] || fail "beheermenu: $* niet gereed"
}

# Wacht tot de laatste aanvraag is afgerond; zet $job op "soort|status|bestand|melding".
wait_job() {
    deadline=$(($(date +%s) + 60))
    while :; do
        job=$(dc exec -T db sh -c 'psql -X -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "SELECT kind, status, coalesce(file, '"''"'), coalesce(message, '"''"') FROM backup.jobs ORDER BY id DESC LIMIT 1"')
        case $job in *"|succeeded|"* | *"|failed|"*) break ;; esac
        [ "$(date +%s)" -lt "$deadline" ] || fail "aanvraag niet afgerond binnen 60 s: $job"
        sleep 2
    done
    say "Laatste aanvraag: $job"
}

backups() { must dc exec -T backup ls -1A /backups; }

count_own() { grep -cE '^aimm-[0-9]{8}T[0-9]{6}Z-(daily|manual|pre-restore)\.dump$' "$out"; }

say "AIMM verificatie back-up; log: $log"

begin "Omgeving vastleggen"
must docker version --format 'Docker Engine {{.Server.Version}}'
must docker compose version
must git log -1 --format='Commit %H %s'
run git status --short

begin "Wegwerpproject: eigen env-bestand, projectnaam, web- en databasepoort"
create_project

begin "Images bouwen (met buildcache)"
must dc --profile tools build api web backup e2e

begin "Database starten, migreren en seeden"
must dc up -d --wait --wait-timeout 120 db
must dc run --rm -T migrate
expect "Running upgrade 0002 -> 0003"
must dc run --rm -T api aimm seed
security_id=$(sed -n "s/.*(id \(.*\))$/\1/p" "$out")
[ -n "$security_id" ] || fail "geen effect-ID uit de seed"

begin "Rechten: aimm_app leest schema backup en voegt alleen een aanvraag toe"
app_sql "SELECT count(*) FROM backup.jobs, backup.files" || fail "aimm_app kan backup niet lezen"
for denied in "UPDATE backup.jobs SET status = 'failed'" \
    "INSERT INTO backup.jobs (kind, status) VALUES ('manual', 'succeeded')" \
    "DELETE FROM backup.files" "CREATE TABLE backup.verboden (id int)"; do
    app_sql "$denied" && fail "aimm_app mag: $denied"
    expect "permission denied"
done
app_sql "INSERT INTO backup.jobs (kind, file) VALUES ('restore', '../../etc/passwd')" &&
    fail "ongeldige bestandsnaam geaccepteerd"
expect "ck_jobs_file"

begin "Automatisch: de dagelijkse back-up bij de start van de dienst"
must dc up -d --wait --wait-timeout 180 api web backup
wait_job
case $job in "daily|succeeded|aimm-"*"-daily.dump|") ;; *) fail "geen geslaagde dagelijkse back-up: $job" ;; esac
backups
[ "$(count_own)" -eq 1 ] || fail "verwacht precies één back-up"
must docker inspect -f '{{range .Mounts}}{{.Type}}:{{.Name}}:{{.Destination}} {{end}}' "$(container backup)"
expect "volume:${project}_backups:/backups"

begin "Geen Drive buiten main: een ander project met AIMM_BACKUP_DIR weigert te starten"
mkdir "$drive" || fail "kan testmap $drive niet maken"
say "\$ AIMM_BACKUP_DIR=$drive dc run --rm -T --no-deps backup"
(
    AIMM_BACKUP_DIR=$drive
    export AIMM_BACKUP_DIR
    dc run --rm -T --no-deps backup
) >"$out" 2>&1 && fail "backup startte met AIMM_BACKUP_DIR in $project"
stamp <"$out"
expect "Geweigerd: AIMM_BACKUP_DIR is alleen voor aimm-dev"
[ -z "$(ls -A "$drive")" ] || fail "er staat iets in de testmap $drive"
rmdir "$drive" || fail "kan testmap $drive niet verwijderen"
say "Testmap bleef leeg en is verwijderd"

begin "Handmatig via het beheermenu: Back-up maken"
menu back-up backup
wait_job
case $job in "manual|succeeded|aimm-"*"-manual.dump|") ;; *) fail "geen geslaagde handmatige back-up: $job" ;; esac

begin "Rotatie: 31 eigen bestanden worden er 30, de oudste gaat; vreemde bestanden blijven"
# 28 oude eigen bestanden erbij (2 echte) = 30, plus vreemde bestanden met bijna-namen.
must dc exec -T backup sh -c 'cd /backups && for d in $(seq 1 28); do
    : >"aimm-202501$(printf %02d "$d")T000000Z-daily.dump"; done &&
    echo vreemd >notities.txt && : >aimm-20240101T000000Z-weekly.dump &&
    : >aimm-20240101T000000Z-daily.dump.bak && : >Aimm-20240101T000000Z-daily.dump'
backups
[ "$(count_own)" -eq 30 ] || fail "verwacht 30 eigen bestanden vóór de back-up"
api /api/v1/backups --method POST
expect "HTTP 202"
wait_job
backups
[ "$(count_own)" -eq 30 ] || fail "na rotatie geen 30 eigen bestanden"
expect_not "aimm-20250101T000000Z-daily.dump"
expect "aimm-20250102T000000Z-daily.dump"
for foreign in notities.txt aimm-20240101T000000Z-weekly.dump aimm-20240101T000000Z-daily.dump.bak \
    Aimm-20240101T000000Z-daily.dump; do
    expect "$foreign"
done
db_sql "SELECT count(*) FROM backup.files"
[ "$(tr -d '\r\n' <"$out")" = 30 ] || fail "het menu toont niet de 30 eigen bestanden"

begin "Herstel via het beheermenu, met eerst een back-up van de huidige stand"
db_sql "UPDATE securities.securities SET name = 'Stand van de back-up' WHERE id = '$security_id'"
api /api/v1/backups --method POST
wait_job
chosen=$(printf '%s' "$job" | cut -d'|' -f3)
db_sql "UPDATE securities.securities SET name = 'Stand vóór herstel' WHERE id = '$security_id'"
menu herstel restore "$chosen"
wait_job
case $job in "restore|succeeded|$chosen|Hersteld; vooraf bewaard als aimm-"*"-pre-restore.dump") ;;
    *) fail "herstel niet geslaagd: $job" ;; esac
pre=${job##*vooraf bewaard als }
api "/api/v1/securities/$security_id"
expect '"name":"Stand van de back-up"'
backups
expect "$pre"
expect "$chosen"
[ "$(count_own)" -eq 30 ] || fail "na herstel geen 30 eigen bestanden"
must dc exec -T backup sh -c "pg_restore --data-only --table=securities -f - /backups/$pre | grep -c 'Stand vóór herstel'"
must dc run --rm -T migrate alembic current
expect "(head)"

begin "Mislukt herstel (onleesbaar bestand) laat de database ongewijzigd"
# De nieuwste nepback-up: de oudere zijn inmiddels weggeroteerd.
api /api/v1/backups/aimm-20250128T000000Z-daily.dump/restore --method POST
expect "HTTP 202"
wait_job
case $job in "restore|failed|aimm-20250128T000000Z-daily.dump|Herstel mislukt, database ongewijzigd"*) ;;
    *) fail "verwacht een mislukt herstel: $job" ;; esac
api "/api/v1/securities/$security_id"
expect '"name":"Stand van de back-up"'

begin "Toegang: zonder sleutel 401"
api /api/v1/backups --auth none
expect "HTTP 401"

begin "Geen geheimen in de logs van de back-updienst"
dc logs --no-color backup >"$out" 2>&1
stamp <"$out"
for name in POSTGRES_PASSWORD AIMM_API_KEY AIMM_DB_APP_PASSWORD; do
    value=$(env_value "$name")
    if grep -qF -- "$value" "$out" || grep -qF -- "$value" "$log"; then
        fail "de waarde van $name staat in de logs"
    fi
done

say "ALLE CONTROLES GESLAAGD"
