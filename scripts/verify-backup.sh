#!/bin/sh
# Laag-2-verificatie van de databaseback-up (fase 2, F2.5) in een eigen wegwerpproject
# (scripts/verify-lib.sh): automatische en handmatige back-up (beheermenu), rotatie tot
# 30 met een vreemd bestand, herstel via het menu met de back-up van vóór het herstel,
# weigering van een back-up met een andere schemaversie (menu) of een onleesbaar bestand,
# een mislukt herstel zonder gevolgen, rechten van aimm_app, de dienst als containerroot
# zonder capabilities, en de bestemming: geen
# bind-mount van een projectpad (alleen AIMM_BACKUP_DIR mag), en een niet-main-instantie
# met AIMM_BACKUP_DIR weigert. Documenten (F2.4): een bestand van precies 50 MB heen en
# terug via de web-ingang (Next.js) en 50 MB + 1 byte geweigerd, de kopie naar
# /backups/documents met dezelfde SHA-256, een mislukte kopie die de back-up laat slagen
# en bij de volgende back-up alsnog volgt, en te openen documenten na herstel van een
# oudere back-up; alleen synthetische bestanden. EODHD (F2.6): hetzelfde herstel zet een
# nieuwere revisie terug naar de dataset van de back-up, met gelijke gelezen data en nul
# leveranciersrequests (nepleverancier scripts/eodhd-fake.mjs, geblokkeerd), en de
# synthetische sleutel staat niet in de back-uplogs. Stopt bij de eerste afwijking (exit 1); log en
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
    if grep -q '^BLOK ' "$out"; then
        sed -n 's/^BLOK //p' "$out" | base64 -d >"${shot%.png}-blok.png" 2>/dev/null
        say "  bevestigingsblok ${shot%.png}-blok.png"
    fi
    sed -i '/^PNG /d; /^BLOK /d' "$out"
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

# Node-script via stdin in de e2e-container, met de sleutel als bearer en de web-origin
# (WEB, ORIGIN, AIMM_KEY); het script print nooit de sleutel. $1: wat faalt bij exit ≠ 0.
web_node() {
    say "\$ dc run --rm -T --no-deps e2e node --input-type=module - (script: $1)"
    { dc run --rm -T --no-deps -e AIMM_KEY -e WEB="$web" -e ORIGIN="$origin" e2e \
        node --input-type=module - 2>&1; echo $? >"$rc_file"; } | tee "$out" | stamp
    rc=$(cat "$rc_file")
    say "  exit $rc"
    [ "$rc" -eq 0 ] || fail "$1"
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
        -e FAKE_EODHD_KEY -e FAKE_EODHD_SCRIPT e2e \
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
    docker exec "$fake_container" node -e "fetch('http://127.0.0.1:8080/__count').then((r) => r.text()).then(console.log)" 2>&1 |
        sed -n 's/.*"requests":\([0-9]*\).*/\1/p'
}

expect_requests() {
    count=$(requests)
    [ "$count" = "$1" ] || fail "verwacht $1 leveranciersrequests, geteld: $count"
    say "Leveranciersrequests: $count"
}

# Import van dataset eod via de CLI; sleutel en adres van de nepleverancier staan alleen
# tijdens deze aanroep in de omgeving.
eodhd_import() {
    EODHD_API_KEY=$fake_key
    EODHD_BASE_URL="http://$fake_container:8080/api"
    export EODHD_API_KEY EODHD_BASE_URL
    run dc run --rm -T -e EODHD_API_KEY -e EODHD_BASE_URL api aimm import eodhd "$eodhd_id" --dataset eod "$@"
    unset EODHD_API_KEY EODHD_BASE_URL
    [ "$rc" -eq 0 ] || fail "EODHD-import exit $rc"
}

# Leest bedrijfsdata via API en dossier; zet $reading op de uitvoer zonder tijdstempels.
read_data() {
    say "\$ dc run --rm -T --no-deps e2e node --input-type=module - $eodhd_id < scripts/company-data-read.mjs"
    { dc run --rm -T --no-deps e2e node --input-type=module - "$eodhd_id" \
        <"$root/scripts/company-data-read.mjs" 2>&1; echo $? >"$rc_file"; } | tee "$out" | stamp
    rc=$(cat "$rc_file")
    [ "$rc" -eq 0 ] || fail "lezen via API en dossier mislukt (exit $rc)"
    reading=$(grep -E '^(API|DATASET|DOSSIER) ' "$out")
}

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
# EODHD: vóór de back-up de dataset met drie prijswaarnemingen en de gelezen referentie.
start_fake
api /api/v1/securities --method POST --json '{"company_name":"Verzonnen Voorbeeld N.V.","name":"Verzonnen Voorbeeld","isin":"NL000VRZN004","share_class":"Gewoon","listings":[{"exchange":"XAMS","symbol":"VRZN","currency":"EUR","quote_unit":"1","provider_identifiers":[{"provider":"eodhd","code":"VRZN.AS","valid_from":"2026-01-01"}]}]}'
expect "HTTP 201"
eodhd_id=$(sed -n 's/^{"id":"\([0-9a-f-]\{36\}\)".*/\1/p' "$out")
[ -n "$eodhd_id" ] || fail "geen effect-ID voor EODHD"
eodhd_import
expect "Import eod VRZN.AS: gepubliceerd"
read_data
expect "DATASET eod current prijzen 3"
eodhd_reference=$reading
db_sql "UPDATE securities.securities SET name = 'Stand van de back-up' WHERE id = '$security_id'"
api /api/v1/backups --method POST
wait_job
chosen=$(printf '%s' "$job" | cut -d'|' -f3)
# Na de back-up: een nieuwe EODHD-revisie met vier prijswaarnemingen en een andere naam.
fake /__mode/changed POST
eodhd_import --force
expect "Import eod VRZN.AS: gepubliceerd, 4 feiten"
fake /__mode/blocked POST
read_data
expect "DATASET eod current prijzen 4"
[ "$reading" != "$eodhd_reference" ] || fail "de nieuwe EODHD-revisie is niet zichtbaar"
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
# EODHD na hetzelfde herstel: de dataset van de back-up, lokaal gelezen met geblokkeerde
# leverancier.
blocked_from=$(requests)
say "Leveranciersrequests: $blocked_from"
read_data
expect "DATASET eod current prijzen 3"
[ "$reading" = "$eodhd_reference" ] || fail "na herstel andere EODHD-data dan in de back-up"
expect_requests "$blocked_from"
db_sql "SELECT count(*) FROM evidence.price_observations"
[ "$(tr -d '\r\n' <"$out")" = 3 ] || fail "na herstel niet de drie oorspronkelijke prijswaarnemingen"
say "EODHD-herstel: dezelfde data en geen extra leveranciersrequests"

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

begin "Documenten via de web-ingang: precies 50 MB heen en terug, 50 MB + 1 byte geweigerd"
web_node "documenten via de web-ingang" <<JS
import { createHash, randomBytes } from "node:crypto";
const base = process.env.WEB, headers = { Authorization: \`Bearer \${process.env.AIMM_KEY}\`, Origin: process.env.ORIGIN };
const documents = \`\${base}/api/v1/securities/$security_id/documents\`;
const sha = (bytes) => createHash("sha256").update(bytes).digest("hex");
let failed = 0;
const check = (label, ok) => { console.log(\`\${ok ? "OK  " : "FOUT"} \${label}\`); if (!ok) failed += 1; };
const add = (name, type, body) => fetch(\`\${documents}?filename=\${encodeURIComponent(name)}&source_type=jaarverslag\`,
  { method: "POST", headers: { ...headers, "Content-Type": type }, body, signal: AbortSignal.timeout(300_000) });
const big = Buffer.concat([Buffer.from("%PDF-1.7\n"), randomBytes(50 * 1024 * 1024 - 9)]);
const up = await add("jaarverslag 50MB.pdf", "application/pdf", big);
const doc = await up.json();
check(\`50 MB (\${big.length} bytes) toegevoegd: HTTP \${up.status}, \${doc.size_bytes} bytes\`, up.status === 201 && doc.size_bytes === big.length);
check("SHA-256 van de API gelijk aan het origineel", doc.sha256 === sha(big));
const down = await fetch(\`\${documents}/\${doc.id}\`, { headers, signal: AbortSignal.timeout(300_000) });
const bytes = Buffer.from(await down.arrayBuffer());
check(\`50 MB opgehaald: HTTP \${down.status}, \${bytes.length} bytes, byte-voor-byte gelijk\`, down.status === 200 && bytes.equals(big));
const again = await add("kopie.pdf", "application/pdf", big);
check(\`zelfde bestand opnieuw: HTTP \${again.status}, zelfde document\`, again.status === 200 && (await again.json()).id === doc.id);
const over = await add("te-groot.pdf", "application/pdf", Buffer.concat([big, Buffer.from("x")]));
check(\`50 MB + 1 byte: HTTP \${over.status} \${await over.text()}\`, over.status === 413);
const text = await add("notulen.txt", "text/plain", "Notulen AVA — synthetisch\n");
const note = await text.json();
check(\`tekstbestand toegevoegd: HTTP \${text.status}\`, text.status === 201);
console.log(\`SHA \${doc.sha256} \${note.sha256}\`);
process.exit(failed ? 1 : 0);
JS
big_sha=$(sed -n 's/^SHA \([0-9a-f]\{64\}\) [0-9a-f]\{64\}$/\1/p' "$out")
text_sha=$(sed -n 's/^SHA [0-9a-f]\{64\} \([0-9a-f]\{64\}\)$/\1/p' "$out")
[ -n "$big_sha" ] && [ -n "$text_sha" ] || fail "geen SHA-256 van de toegevoegde documenten"
db_sql "SELECT count(*) FROM evidence.documents"
[ "$(tr -d '\r\n' <"$out")" = 2 ] || fail "verwacht twee documenten: een weigering liet iets achter"

begin "Mislukte documentkopie: de back-up slaagt, het log meldt het"
big_ref=$(printf '%s' "$big_sha" | cut -c1-2)/$big_sha
# Tijdelijk onleesbaar voor de back-updienst (containerroot zonder capabilities).
must dc exec -T api chmod 600 "/data/documents/$big_ref"
api /api/v1/backups --method POST
expect "HTTP 202"
wait_job
case $job in "manual|succeeded|aimm-"*"-manual.dump|") ;; *) fail "back-up niet geslaagd bij een mislukte kopie: $job" ;; esac
must dc logs --no-color backup
expect "Documentkopie mislukt: $big_ref"
expect "Documentkopie onvolledig: 1 mislukt"
copied_documents
[ "$copies" = "$text_sha $text_sha" ] || fail "verwacht alleen het tekstbestand in /backups/documents: $copies"
must dc exec -T api chmod 644 "/data/documents/$big_ref"

begin "Volgende back-up kopieert het alsnog: elk document in /backups/documents, met dezelfde SHA-256"
api /api/v1/backups --method POST
wait_job
case $job in "manual|succeeded|aimm-"*"-manual.dump|") ;; *) fail "geen geslaagde back-up: $job" ;; esac
older=$(printf '%s' "$job" | cut -d'|' -f3)
db_sql "SELECT sha256 || ' ' || sha256 FROM evidence.documents ORDER BY 1"
expected=$(tr -d '\r' <"$out" | LC_ALL=C sort)
copied_documents
[ "$copies" = "$expected" ] || fail "documenten en kopieën verschillen: '$copies' tegenover '$expected'"
say "Beide documenten staan in /backups/documents; inhoud, naam en metadata hebben dezelfde SHA-256"

begin "Herstel van de oudere back-up $older: de documenten daaruit zijn te openen"
web_node "nieuw document na de back-up" <<JS
const r = await fetch("$web/api/v1/securities/$security_id/documents?filename=na-backup.txt&source_type=jaarverslag", { method: "POST",
  headers: { Authorization: \`Bearer \${process.env.AIMM_KEY}\`, Origin: process.env.ORIGIN, "Content-Type": "text/plain" },
  body: "Toegevoegd na de back-up\n" });
console.log(\`nieuw document na de back-up: HTTP \${r.status}\`);
process.exit(r.status === 201 ? 0 : 1);
JS
api "/api/v1/backups/$older/restore" --method POST
expect "HTTP 202"
wait_job
case $job in "restore|succeeded|$older|Hersteld; vooraf bewaard als aimm-"*) ;; *) fail "herstel niet geslaagd: $job" ;; esac
web_node "documenten na herstel" <<JS
import { createHash } from "node:crypto";
const headers = { Authorization: \`Bearer \${process.env.AIMM_KEY}\` };
const documents = "$web/api/v1/securities/$security_id/documents";
const list = await (await fetch(documents, { headers })).json();
let failed = list.map((d) => d.sha256).sort().join(" ") === ["$big_sha", "$text_sha"].sort().join(" ") ? 0 : 1;
console.log(\`\${failed ? "FOUT" : "OK  "} na herstel de documenten van de back-up: \${list.map((d) => d.filename).join(", ")}\`);
for (const d of list) {
  const r = await fetch(\`\${documents}/\${d.id}\`, { headers, signal: AbortSignal.timeout(300_000) });
  const sha = createHash("sha256").update(Buffer.from(await r.arrayBuffer())).digest("hex");
  const ok = r.status === 200 && sha === d.sha256;
  if (!ok) failed += 1;
  console.log(\`\${ok ? "OK  " : "FOUT"} te openen: \${d.filename}, HTTP \${r.status}, SHA-256 \${sha === d.sha256 ? "gelijk" : "anders"}\`);
}
process.exit(failed ? 1 : 0);
JS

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
if grep -qF -- "$fake_key" "$out" || grep -qF -- "$fake_key" "$log"; then
    fail_without_logs "de EODHD-sleutel staat in de logs van de back-updienst of in dit log"
fi
say "Geen EODHD-sleutel in back-uplogs"

source_commit end
say "ALLE CONTROLES GESLAAGD"
