#!/bin/sh
# Laag-2-verificatie van de databaseback-up (fase 2, F2.5) in een eigen wegwerpproject
# (scripts/verify-lib.sh): automatische en handmatige back-up (beheermenu), rotatie tot
# 30 met een vreemd bestand, herstel via het menu met de back-up van vóór het herstel,
# weigering van een back-up met een andere schemaversie (menu) of een onleesbaar bestand,
# een mislukt herstel zonder gevolgen, rechten van aimm_app, de dienst als containerroot
# zonder capabilities, en de bestemming: geen
# bind-mount van een projectpad (alleen AIMM_BACKUP_DIR mag), en een niet-main-instantie
# met AIMM_BACKUP_DIR weigert. Stopt bij de eerste afwijking (exit 1); log en
# screenshots: artifacts/verify-backup-<UTC>.log en …-<label>.png. De werkinstantie
# (aimm-dev of een worktree) en de back-upmap van main blijven onaangeroerd; geen
# enkele stap mount een hostpad.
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

source_commit start

begin "Omgeving vastleggen"
must docker version --format 'Docker Engine {{.Server.Version}}'
must docker compose version

begin "Wegwerpproject: eigen env-bestand, projectnaam, web- en databasepoort"
create_project

begin "Geen bind-mount van een projectpad; alleen AIMM_BACKUP_DIR (docker compose config)"
compose_mounts
[ -n "$mounts" ] || fail "geen mounts gevonden in docker compose config"
[ -z "$binds" ] || fail "bind-mounts zonder AIMM_BACKUP_DIR: $binds"
say "Zonder AIMM_BACKUP_DIR: alleen volumes, geen bind-mounts"
say "Met AIMM_BACKUP_DIR=$main_backup_dir (tijdelijk geëxporteerd, daarna weer ongezet):"
AIMM_BACKUP_DIR=$main_backup_dir
export AIMM_BACKUP_DIR
compose_mounts
unset AIMM_BACKUP_DIR
[ "$binds" = "$main_backup_dir /backups" ] || fail "verwacht alleen $main_backup_dir op /backups, gevonden: $binds"
say "Met AIMM_BACKUP_DIR: precies één bind-mount, $binds"

begin "Images bouwen (met buildcache)"
must dc --profile tools build db api web backup e2e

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
# Alleen het schrijfbare back-upvolume en het documentvolume alleen-lezen (F2.4): het
# VOLUME-pad van de postgres-image heeft een tmpfs en levert dus geen anoniem volume op.
# Eén mount per regel, gesorteerd: de volgorde van docker inspect ligt niet vast.
must docker inspect -f '{{range .Mounts}}{{.Type}}:{{.Name}}:{{.Destination}}:rw={{.RW}}{{println}}{{end}}' "$(container backup)"
mounts=$(tr -d '\r' <"$out" | sed '/^$/d' | sort | tr '\n' ' ')
[ "$mounts" = "volume:${project}_backups:/backups:rw=true volume:${project}_documents:/documents:rw=false " ] ||
    fail "backup: mounts '$mounts'"
# Containerroot zonder capabilities; de map en de back-up zijn van die gebruiker.
must dc exec -T backup sh -c 'id -u; grep ^CapEff /proc/self/status; stat -c "%u %a %n" /backups /backups/*.dump'
[ "$(sed -n 1p "$out" | tr -d '\r')" = 0 ] || fail "backup draait niet als containerroot"
expect_regex '^CapEff:[[:space:]]+0+$'
expect "0 700 /backups"
expect_regex '^0 644 /backups/aimm-[0-9]{8}T[0-9]{6}Z-daily\.dump$'

begin "Niet-main met AIMM_BACKUP_DIR weigert te starten (alleen de omgeving, geen mount)"
backups
before=$(cat "$out")
run dc run --rm -T --no-deps -e AIMM_BACKUP_DIR=$main_backup_dir backup &&
    fail "backup startte met AIMM_BACKUP_DIR in $project"
expect "Geweigerd: AIMM_BACKUP_DIR is alleen voor aimm-dev"
backups
[ "$(cat "$out")" = "$before" ] || fail "de inhoud van /backups is veranderd"
say "Geweigerd vóór enige back-up; /backups ongewijzigd"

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

begin "Herstel van een back-up met een andere schemaversie: geweigerd in het menu"
db_sql "SELECT version_num FROM public.alembic_version"
head=$(tr -d '\r\n' <"$out")
[ -n "$head" ] || fail "geen schemaversie in de database"
# Een back-up met een oudere versie nabootsen: versie en naam tijdelijk anders.
db_sql "UPDATE public.alembic_version SET version_num = '0002'"
db_sql "UPDATE securities.securities SET name = 'Stand van de andere versie' WHERE id = '$security_id'"
api /api/v1/backups --method POST
wait_job
other=$(printf '%s' "$job" | cut -d'|' -f3)
db_sql "UPDATE public.alembic_version SET version_num = '$head'"
db_sql "UPDATE securities.securities SET name = 'Stand van de back-up' WHERE id = '$security_id'"
must dc exec -T backup sh -c "pg_restore --data-only --table=alembic_version -f - /backups/$other | grep -x 0002"
backups
pre_count=$(grep -c -- '-pre-restore\.dump$' "$out")
menu weigering restore-refused "$other"
expect "Mislukt: Herstel ($other). Niet hersteld: andere schemaversie: back-up 0002, database $head. Herstel kan alleen bij dezelfde versie"
wait_job
case $job in "restore|failed|$other|Niet hersteld: andere schemaversie: back-up 0002, database $head."*) ;;
    *) fail "verwacht een geweigerd herstel: $job" ;; esac
api "/api/v1/securities/$security_id"
expect '"name":"Stand van de back-up"'
backups
[ "$(grep -c -- '-pre-restore\.dump$' "$out")" -eq "$pre_count" ] || fail "geweigerd herstel maakte toch een pre-restore-back-up"
db_sql "SELECT version_num FROM public.alembic_version"
[ "$(tr -d '\r\n' <"$out")" = "$head" ] || fail "schemaversie gewijzigd door een geweigerd herstel"
say "Geweigerd vóór enige wijziging: naam, schemaversie en back-ups ongewijzigd"

begin "Onleesbaar bestand: herstel geweigerd"
# De nieuwste nepback-up (leeg bestand): de oudere zijn inmiddels weggeroteerd.
api /api/v1/backups/aimm-20250128T000000Z-daily.dump/restore --method POST
expect "HTTP 202"
wait_job
case $job in "restore|failed|aimm-20250128T000000Z-daily.dump|Niet hersteld: schemaversie van de back-up niet leesbaar"*) ;;
    *) fail "verwacht een geweigerd herstel: $job" ;; esac
api "/api/v1/securities/$security_id"
expect '"name":"Stand van de back-up"'

begin "Mislukt herstel (een afhankelijk object blokkeert) laat de database ongewijzigd"
# Een geldige back-up met de juiste versie; een view op de tabel laat de DROP van
# pg_restore --clean falen, midden in de transactie.
db_sql "CREATE VIEW public.verify_blokkade AS SELECT id FROM securities.securities"
db_sql "UPDATE securities.securities SET name = 'Stand vóór mislukt herstel' WHERE id = '$security_id'"
api "/api/v1/backups/$chosen/restore" --method POST
expect "HTTP 202"
wait_job
case $job in "restore|failed|$chosen|Herstel mislukt, database ongewijzigd"*) ;;
    *) fail "verwacht een mislukt herstel: $job" ;; esac
api "/api/v1/securities/$security_id"
expect '"name":"Stand vóór mislukt herstel"'
db_sql "SELECT count(*) FROM pg_views WHERE viewname = 'verify_blokkade'"
[ "$(tr -d '\r\n' <"$out")" = 1 ] || fail "de blokkerende view is weg: het herstel is niet teruggedraaid"
db_sql "DROP VIEW public.verify_blokkade"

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

source_commit end
say "ALLE CONTROLES GESLAAGD"
