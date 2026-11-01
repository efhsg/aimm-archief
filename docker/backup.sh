#!/bin/sh
# Back-updienst (Compose-dienst `backup`): alleen de database, met de migratierol.
#   - Dagelijks: één back-up per UTC-dag, zodra de dienst draait (mislukt: na een uur
#     opnieuw). Planning in deze container; geen host-cron.
#   - Aanvragen uit het beheermenu (tabel backup.jobs): `manual` maakt een back-up;
#     `restore` weigert een back-up met een andere schemaversie (alembic) dan de
#     database, maakt anders eerst een back-up van de huidige stand (`pre-restore`) en
#     zet dan de gekozen back-up terug, in één transactie (mislukt: database ongewijzigd).
#   - Rotatie na elke back-up: maximaal $keep eigen bestanden; de oudste gaan eerst.
#     Eigen bestanden: aimm-<UTC>-<soort>.dump; andere bestanden blijven altijd staan.
#   - Daarna ververst de dienst de lijst voor het menu (backup.files).
# Schema `backup` (aanvragen en lijst) zit niet in een back-up; herstel laat het staan.
#
# Bestemming /backups: standaard het volume `backups` van dit Compose-project. Alleen
# main (project aimm-dev) zet AIMM_BACKUP_DIR naar een hostpad (/srv/aimm-backups); elk
# ander project met AIMM_BACKUP_DIR weigert hier te starten en schrijft dus nooit naar
# die map. De dienst draait als containerroot zonder capabilities: hij schrijft alleen
# in een map die van hem is (rootless agent-Engine: van pma-docker).
# Verbinding via PGHOST, PGUSER, PGPASSWORD en PGDATABASE uit de omgeving.
set -u

dir=/backups
keep=30
main_project=aimm-dev

log() { printf '%s %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*"; }

# SQL via stdin, zodat psql-variabelen (-v naam=waarde) als :'naam' werken.
sql() { psql -X -q -At -v ON_ERROR_STOP=1 "$@"; }

if [ -n "${AIMM_BACKUP_DIR:-}" ] && [ "${AIMM_PROJECT:-}" != "$main_project" ]; then
    log "Geweigerd: AIMM_BACKUP_DIR is alleen voor $main_project (main); project ${AIMM_PROJECT:-onbekend} gebruikt het volume backups"
    exit 1
fi

# Zonder capabilities negeert root de bestandsrechten niet: een map van een andere
# eigenaar (zoals een volume van vóór deze dienst als root draaide) is niet schrijfbaar.
probe="$dir/.aimm-schrijfproef"
if ! : >"$probe" 2>/dev/null || ! rm -f -- "$probe"; then
    log "Geweigerd: $dir is niet schrijfbaar voor de dienst (eigenaar $(stat -c %u:%g "$dir"), dienst $(id -u):$(id -g)); zie README: Probleemdiagnose"
    exit 1
fi

# Eigen bestanden, oud naar nieuw: precies aimm-<8 cijfers>T<6 cijfers>Z-<soort>.dump,
# gelijk aan BACKUP_NAME_PATTERN (aimm.backups.contracts) en migratie 0003.
d8='[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]'
t6='[0-9][0-9][0-9][0-9][0-9][0-9]'
own_files() {
    for path in "$dir"/aimm-${d8}T${t6}Z-daily.dump "$dir"/aimm-${d8}T${t6}Z-manual.dump \
        "$dir"/aimm-${d8}T${t6}Z-pre-restore.dump; do
        [ -f "$path" ] && printf '%s\n' "${path##*/}"
    done | sort
}

# Maakt een back-up; zet $made op de bestandsnaam, of $error bij een mislukking.
make_backup() {
    stamp=$(date -u +%Y%m%dT%H%M%SZ)
    while [ -e "$dir/aimm-$stamp-$1.dump" ]; do
        sleep 1
        stamp=$(date -u +%Y%m%dT%H%M%SZ)
    done
    made="aimm-$stamp-$1.dump"
    part="$dir/.$made.part"
    if error=$(pg_dump --format=custom --exclude-schema=backup --file="$part" 2>&1) &&
        error=$(mv -- "$part" "$dir/$made" 2>&1); then
        log "Back-up gemaakt: $made ($(stat -c %s "$dir/$made") bytes)"
        return 0
    fi
    rm -f -- "$part"
    log "Back-up mislukt: $error"
    made=
    return 1
}

rotate() {
    excess=$(($(own_files | wc -l) - keep))
    [ "$excess" -gt 0 ] || return 0
    own_files | head -n "$excess" | while IFS= read -r old; do
        rm -f -- "$dir/$old" && log "Rotatie: $old verwijderd"
    done
}

# Schemaversie (alembic_version) van de database en van een back-up; leeg als die
# ontbreekt of het bestand geen leesbare back-up is.
db_version() { sql -c "SELECT version_num FROM public.alembic_version"; }
dump_version() {
    pg_restore --data-only --schema=public --table=alembic_version -f - "$dir/$1" 2>/dev/null |
        sed -n '/^COPY public\.alembic_version /,/^\\\.$/p' | sed '1d;$d'
}

# Zet $error als de back-up niet bij de schemaversie van de database past.
check_version() {
    if [ ! -f "$dir/$1" ]; then
        error="back-up $1 ontbreekt in de map"
        return 1
    fi
    if ! database_version=$(db_version) || [ -z "$database_version" ]; then
        error="schemaversie van de database niet leesbaar"
        return 1
    fi
    backup_version=$(dump_version "$1")
    if [ -z "$backup_version" ]; then
        error="schemaversie van de back-up niet leesbaar; is dit een back-up van AIMM?"
        return 1
    fi
    if [ "$backup_version" != "$database_version" ]; then
        error="andere schemaversie: back-up $backup_version, database $database_version. Herstel kan alleen bij dezelfde versie"
        return 1
    fi
}

restore() {
    if error=$(pg_restore --clean --if-exists --single-transaction --exit-on-error \
        --dbname="$PGDATABASE" "$dir/$1" 2>&1); then
        log "Hersteld: $1"
        return 0
    fi
    log "Herstel mislukt, database ongewijzigd: $error"
    return 1
}

# Lijst voor het menu: alleen eigen bestanden, alleen bij een wijziging. Het tijdstip
# is de bestandstijd: een eigen naam met een onmogelijke datum breekt de lijst niet.
listed=
refresh_list() {
    current=$(own_files | while IFS= read -r file; do
        stat -c '%n %s %Y' "$dir/$file"
    done)
    [ "$current" != "$listed" ] || return 0
    {
        echo "BEGIN; DELETE FROM backup.files;"
        # Namen komen uit own_files (vast patroon, zonder aanhalingstekens of spaties).
        printf '%s\n' "$current" | while read -r path size mtime; do
            [ -n "$path" ] || continue
            echo "INSERT INTO backup.files VALUES ('${path##*/}', $size, to_timestamp($mtime));"
        done
        echo "COMMIT;"
    } | sql && listed=$current
}

finish() { # id status bestand melding
    sql -v id="$1" -v status="$2" -v file="$3" -v message="$4" <<'SQL'
UPDATE backup.jobs SET status = :'status', file = NULLIF(:'file', ''),
    message = NULLIF(:'message', ''), finished_at = now() WHERE id = :'id';
SQL
}

run_job() { # id soort [bestand]
    made=
    error=
    case $2 in
        daily | manual)
            if make_backup "$2"; then status=succeeded; file=$made; message=; else
                status=failed; file=; message="Back-up mislukt: $error"; fi
            ;;
        restore)
            file=$3
            if ! check_version "$3"; then
                status=failed; message="Niet hersteld: $error"
                log "Herstel geweigerd: $error"
            elif ! make_backup pre-restore; then
                status=failed; message="Niet hersteld: back-up van de huidige stand mislukt: $error"
            elif restore "$3"; then
                status=succeeded; message="Hersteld; vooraf bewaard als $made"
            else
                status=failed; message="Herstel mislukt, database ongewijzigd (vooraf bewaard als $made): $error"
            fi
            ;;
    esac
    # Na een herstel pas roteren: de gekozen back-up kan de oudste zijn.
    rotate
    finish "$1" "$status" "$file" "$message" || log "Status van aanvraag $1 niet opgeslagen"
    refresh_list
}

# Volgende aanvraag uit het menu: "id|soort|bestand", of leeg.
claim() {
    sql <<'SQL'
UPDATE backup.jobs SET status = 'running'
WHERE id = (SELECT id FROM backup.jobs WHERE status = 'requested' ORDER BY id LIMIT 1
            FOR UPDATE SKIP LOCKED)
RETURNING id, kind, coalesce(file, '');
SQL
}

# Dagelijkse back-up nodig: nog geen geslaagde vandaag (UTC), en geen poging in het
# afgelopen uur. Bij een open aanvraag levert de insert niets op.
claim_daily() {
    sql <<'SQL'
INSERT INTO backup.jobs (kind, status)
SELECT 'daily', 'running'
WHERE NOT EXISTS (
    SELECT 1 FROM backup.jobs WHERE kind = 'daily' AND (
        (status = 'succeeded' AND requested_at >= date_trunc('day', now(), 'UTC'))
        OR requested_at > now() - interval '1 hour'))
ON CONFLICT DO NOTHING
RETURNING id;
SQL
}

trap 'log "Gestopt"; exit 0' TERM INT

log "Back-updienst gestart: map $dir, maximaal $keep eigen back-ups"
rm -f -- "$dir"/.aimm-*.dump.part
ready=
while :; do
    if [ -z "$ready" ]; then
        # Een onderbroken aanvraag (container gestopt) blokkeert anders de volgende.
        if sql -c "UPDATE backup.jobs SET status = 'failed', finished_at = now(),
                message = 'Onderbroken: de back-updienst is herstart' WHERE status = 'running'" &&
            refresh_list; then
            ready=1
            log "Database bereikbaar; aanvragen worden verwerkt"
        fi
    elif job=$(claim) && [ -n "$job" ]; then
        IFS='|' read -r id kind file <<EOF
$job
EOF
        log "Aanvraag $id: $kind${file:+ $file}"
        run_job "$id" "$kind" "$file"
    elif id=$(claim_daily) && [ -n "$id" ]; then
        log "Dagelijkse back-up (aanvraag $id)"
        run_job "$id" daily
    else
        refresh_list
    fi
    sleep 5 &
    wait $!
done
