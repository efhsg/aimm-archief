#!/bin/sh
# Back-updienst (Compose-dienst `backup`): de database, met de migratierol, en de
# documenten van Evidence.
#   - Dagelijks: één back-up per UTC-dag, zodra de dienst draait (mislukt: na een uur
#     opnieuw). Planning in deze container; geen host-cron.
#   - Aanvragen uit het beheermenu (tabel backup.jobs): `manual` maakt een back-up;
#     `restore` weigert een back-up met een andere schemaversie (alembic) dan de
#     database, maakt anders eerst een back-up van de huidige stand (`pre-restore`) en
#     zet dan de gekozen back-up terug, in één transactie (mislukt: database ongewijzigd).
#   - Bij start en na een schemaversiewijziging: een handmatige back-up als er geen
#     passende dump is, behalve bij een schone start met lege back-upmap.
#   - Rotatie na elke back-up: maximaal $keep eigen bestanden per soort.
#     Eigen bestanden: aimm-<UTC>-<soort>.dump; andere bestanden blijven altijd staan.
#   - Daarna ververst de dienst de lijst voor het menu (backup.files).
#   - Documenten (F2.4): na elke geslaagde dump kopieert de dienst de nog ontbrekende
#     bestanden uit /documents (volume `documents`, alleen lezen) naar
#     /backups/documents. Ná de dump, zodat elk document uit de dump erin staat.
#     Bestanden zijn onveranderlijk en heten naar hun SHA-256: alleen toevoegen, buiten
#     de rotatie. Een mislukte kopie staat in het log; de volgende back-up kopieert de
#     ontbrekende bestanden alsnog.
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
documents=/documents
documents_copy=$dir/documents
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
files_of_kind() {
    for path in "$dir"/aimm-${d8}T${t6}Z-"$1".dump; do
        [ -f "$path" ] && printf '%s\n' "${path##*/}"
    done | LC_ALL=C sort
}

own_files() {
    for kind in daily manual pre-restore; do
        files_of_kind "$kind"
    done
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
        copy_documents
        return 0
    fi
    rm -f -- "$part"
    log "Back-up mislukt: $error"
    made=
    return 1
}

# Kopieert de documenten die nog niet in $documents_copy staan: eerst naar een
# tijdelijke naam, dan de SHA-256 tegen de bestandsnaam controleren en hernoemen. Een
# mislukking breekt de databaseback-up niet af, maar staat in het log.
copy_documents() {
    [ -d "$documents" ] || return 0
    doc_copied=0
    doc_failed=0
    for doc_sub in "$documents" "$documents"/*/; do
        [ -d "$doc_sub" ] || continue
        if [ ! -r "$doc_sub" ] || [ ! -x "$doc_sub" ]; then
            log "Documentkopie mislukt: map ${doc_sub#"$documents"} niet leesbaar"
            doc_failed=$((doc_failed + 1))
        fi
    done
    for doc_path in "$documents"/[0-9a-f][0-9a-f]/*; do
        doc_name=${doc_path##*/}
        [ -f "$doc_path" ] && [ ${#doc_name} -eq 64 ] || continue
        case $doc_name in *[!0-9a-f]*) continue ;; esac
        doc_rel=${doc_path#"$documents"/}
        doc_target=$documents_copy/$doc_rel
        [ -f "$doc_target" ] && continue
        doc_part=${doc_target%/*}/.$doc_name.part
        if mkdir -p -- "${doc_target%/*}" && cp -- "$doc_path" "$doc_part" &&
            [ "$(sha256sum <"$doc_part" | cut -d' ' -f1)" = "$doc_name" ] &&
            mv -- "$doc_part" "$doc_target"; then
            doc_copied=$((doc_copied + 1))
        else
            rm -f -- "$doc_part"
            log "Documentkopie mislukt: $doc_rel"
            doc_failed=$((doc_failed + 1))
        fi
    done
    if [ "$doc_failed" -gt 0 ]; then
        log "Documentkopie onvolledig: $doc_failed mislukt; de volgende back-up kopieert de ontbrekende bestanden alsnog"
        return 1
    fi
    [ "$doc_copied" -eq 0 ] || log "Documenten gekopieerd: $doc_copied naar $documents_copy"
}

rotate() {
    for rotation_kind in daily manual pre-restore; do
        files_of_kind "$rotation_kind" | head -n "-$keep" | while IFS= read -r old; do
            rm -f -- "$dir/$old" && log "Rotatie: $old verwijderd"
        done
    done
}

# Schemaversie (alembic_version) van de database en van een back-up; leeg als die
# ontbreekt of het bestand geen leesbare back-up is.
db_version() { sql -c "SELECT backup.database_version()"; }
dump_version() {
    dump_sql=$(pg_restore --data-only --schema=public --table=alembic_version -f - "$dir/$1" 2>/dev/null) ||
        return 1
    printf '%s\n' "$dump_sql" | sed -n '/^COPY public\.alembic_version /,/^\\\.$/p' |
        sed '1d;$d' | awk 'NR == 1 { version = $0 } END { if (NR == 1) print version }'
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
    if ! backup_version=$(dump_version "$1") || [ -z "$backup_version" ]; then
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
refresh_list() {
    current=$(own_files | while IFS= read -r file; do
        stat -c '%n %s %i %Z %y' "$dir/$file"
    done)
    [ "${listed+x}" != x ] || [ "$current" != "$listed" ] || return 0
    {
        echo "BEGIN; DELETE FROM backup.files;"
        echo "COPY backup.files (name, size_bytes, created_at, schema_version) FROM STDIN WITH (FORMAT csv);"
        printf '%s\n' "$current" | while read -r path size _inode _ctime mtime; do
            [ -n "$path" ] || continue
            version=$(dump_version "${path##*/}") || version=
            [ -z "$version" ] || version=$(printf '"%s"' "$(printf '%s' "$version" | sed 's/"/""/g')")
            printf '%s,%s,%s,%s\n' "${path##*/}" "$size" "$mtime" "$version"
        done
        printf '\\.\nCOMMIT;\n'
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
    [ -z "$made" ] || rotate
    refresh_list
    finish "$1" "$status" "$file" "$message" || log "Status van aanvraag $1 niet opgeslagen"
}

# Eén poging per waargenomen versie. Een open aanvraag krijgt eerst haar beurt.
observed_version=
claim_version_backup() {
    if ! new_version=$(db_version) || [ -z "$new_version" ] ||
        [ "$new_version" = "$observed_version" ]; then
        return 1
    fi
    if [ -z "$observed_version" ] && [ -z "$listed" ] &&
        [ -z "$(find "$dir" -mindepth 1 -maxdepth 1 -print -quit)" ] &&
        [ "$(sql -c "SELECT NOT EXISTS (SELECT 1 FROM backup.jobs)")" = t ]; then
        observed_version=$new_version
        return 1
    fi
    if ! has_match=$(sql -v version="$new_version" <<'SQL'
SELECT EXISTS (SELECT 1 FROM backup.files WHERE schema_version = :'version');
SQL
    ); then
        return 1
    fi
    if [ "$has_match" = t ]; then
        observed_version=$new_version
        return 1
    fi
    id=$(sql -c "INSERT INTO backup.jobs (kind, status) VALUES ('manual', 'running')
        ON CONFLICT DO NOTHING RETURNING id") && [ -n "$id" ] || return 1
    observed_version=$new_version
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

log "Back-updienst gestart: map $dir, maximaal $keep eigen back-ups per soort"
rm -f -- "$dir"/.aimm-*.dump.part "$documents_copy"/*/.*.part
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
    fi
    if [ -z "$ready" ] || ! refresh_list; then
        :
    elif claim_version_backup; then
        log "Back-up voor schemaversie $observed_version (aanvraag $id)"
        run_job "$id" manual
    elif job=$(claim) && [ -n "$job" ]; then
        IFS='|' read -r id kind file <<EOF
$job
EOF
        log "Aanvraag $id: $kind${file:+ $file}"
        run_job "$id" "$kind" "$file"
    elif id=$(claim_daily) && [ -n "$id" ]; then
        log "Dagelijkse back-up (aanvraag $id)"
        run_job "$id" daily
    fi
    sleep 5 &
    wait $!
done
