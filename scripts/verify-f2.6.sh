#!/bin/sh
# EODHD-import en lokaal leespad (F2.6) met een synthetische nepleverancier
# (scripts/eodhd-fake.mjs) in een eigen wegwerpproject, nooit aimm-dev of de echte
# leverancier. Import van de vier datasets via de CLI; ruwe payload, feiten en herkomst;
# herhaalde import zonder dubbele feiten; een ongeldige levering laat de dataset staan;
# lezen via API en dossier met een geblokkeerde leverancier, ook na herstel van een
# back-up, met nul leveranciersrequests (teller van de nepleverancier).
# Log: artifacts/verify-f2.6-<UTC>.log. Gebruik: sh scripts/verify-f2.6.sh
set -u
[ $# -eq 0 ] || { echo 'Gebruik: sh scripts/verify-f2.6.sh' >&2; exit 2; }
verify_name=verify-f2.6
. "$(dirname "$0")/verify-lib.sh"

# Synthetische sleutel: alleen voor de nepleverancier, nooit een echte waarde. Hij gaat
# via de omgeving (`-e NAAM` zonder waarde), zodat hij niet in het log komt.
fake_key=synthetisch-$(od -An -N8 -tx1 /dev/urandom | tr -d ' \n')
FAKE_EODHD_SCRIPT=$(cat "$root/scripts/eodhd-fake.mjs")
export FAKE_EODHD_SCRIPT

db_sql() { must dc exec -T db sh -c 'psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "$1"' sh "$1"; }
sql_is() { db_sql "$1"; [ "$(tr -d '\r' <"$out")" = "$2" ] || fail "verwacht '$2' voor: $1"; }

api() {
    path=$1
    shift
    say "\$ api $path --auth bearer $*"
    { dc run --rm -T --no-deps -e AIMM_KEY e2e node --input-type=module - "$web$path" --auth bearer "$@" \
        <"$root/scripts/http-check.mjs" 2>&1; echo $? >"$rc_file"; } | tee "$out" | stamp
    rc=$(cat "$rc_file")
    [ "$rc" -eq 0 ] || fail "geen HTTP-antwoord voor $path"
}

fake() { must docker exec "$fake_container" node -e "fetch('http://127.0.0.1:8080$1', { method: '${2:-GET}' }).then((r) => r.text()).then(console.log)"; }

# Teller van de nepleverancier; stil, zodat de functie in $(…) bruikbaar is.
requests() {
    docker exec "$fake_container" node -e "fetch('http://127.0.0.1:8080/__count').then((r) => r.text()).then(console.log)" 2>&1 |
        sed -n 's/.*"requests":\([0-9]*\).*/\1/p'
}

# Telt stil hoe vaak de sleutel in de importgegevens en ruwe leveringen staat.
key_in_database() {
    dc exec -T db sh -c 'psql -X -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "COPY (SELECT parameters::text || coalesce(error, '"''"') FROM evidence.imports UNION ALL SELECT payload::text FROM evidence.deliveries) TO STDOUT"' |
        grep -cF -- "$fake_key"
}

expect_requests() {
    count=$(requests)
    [ "$count" = "$1" ] || fail "verwacht $1 leveranciersrequests, geteld: $count"
    say "Leveranciersrequests: $count"
}

import() {
    run dc run --rm -T -e EODHD_API_KEY -e EODHD_BASE_URL api aimm import eodhd "$security_id" "$@"
}

# Leest API en dossier; zet $reading op de uitvoer zonder tijdstempels.
read_data() {
    say "\$ dc run --rm -T --no-deps e2e node --input-type=module - $security_id < scripts/company-data-read.mjs"
    { dc run --rm -T --no-deps e2e node --input-type=module - "$security_id" \
        <"$root/scripts/company-data-read.mjs" 2>&1; echo $? >"$rc_file"; } | tee "$out" | stamp
    rc=$(cat "$rc_file")
    [ "$rc" -eq 0 ] || fail "lezen via API en dossier mislukt (exit $rc)"
    reading=$(grep -E '^(API|DATASET|DOSSIER) ' "$out")
}

wait_job() {
    deadline=$(($(date +%s) + 90))
    while :; do
        job=$(dc exec -T db sh -c 'psql -X -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "SELECT kind, status, coalesce(file, '"''"') FROM backup.jobs ORDER BY id DESC LIMIT 1"')
        case $job in *"|succeeded|"* | *"|failed|"*) break ;; esac
        [ "$(date +%s)" -lt "$deadline" ] || fail "back-upaanvraag niet afgerond binnen 90 s: $job"
        sleep 2
    done
    say "Laatste back-upaanvraag: $job"
}

begin "Gecommitte bronversie vastleggen"
must git rev-parse HEAD
source_sha=$(cat "$out")
must git status --porcelain=v1
[ ! -s "$out" ] || fail "commit eerst de werkboom; deze proef vereist een schone bronversie"

begin "Wegwerpproject, images, migratie en stack"
create_project
fake_container="$project-eodhd"
must dc --profile tools build db api web test e2e backup
must dc up -d --wait db
must dc run --rm -T migrate
expect "Running upgrade 0004 -> 0005"
must dc up -d --wait api web backup
wait_job

begin "Integratietests (PostgreSQL, nep-transport met requestteller)"
must dc run --rm -T test pytest -m integration -p no:cacheprovider -W error -v

begin "Effect met een eodhd-identifier en de nepleverancier"
api /api/v1/securities --method POST --json '{"company_name":"Verzonnen Voorbeeld N.V.","name":"Verzonnen Voorbeeld","isin":"NL000VRZN004","share_class":"Gewoon","listings":[{"exchange":"XAMS","symbol":"VRZN","currency":"EUR","quote_unit":"1","provider_identifiers":[{"provider":"eodhd","code":"VRZN.AS","valid_from":"2026-01-01"}]}]}'
expect "HTTP 201"
security_id=$(sed -n 's/^{"id":"\([0-9a-f-]\{36\}\)".*/\1/p' "$out")
[ -n "$security_id" ] || fail "geen effect-ID"
FAKE_EODHD_KEY=$fake_key
export FAKE_EODHD_KEY
# Het label laat verify-lib.sh de container ook na een afwijking opruimen; `down`
# verwijdert een draaiende `run -d`-container niet.
must dc run -d --no-deps --name "$fake_container" --label "nl.aimm.verify=$project" \
    -e FAKE_EODHD_KEY -e FAKE_EODHD_SCRIPT e2e \
    sh -c 'exec node --input-type=module -e "$FAKE_EODHD_SCRIPT"'
deadline=$(($(date +%s) + 30))
until docker exec "$fake_container" node -e "fetch('http://127.0.0.1:8080/__count').then(() => process.exit(0), () => process.exit(1))" 2>/dev/null; do
    [ "$(date +%s)" -lt "$deadline" ] || fail "nepleverancier start niet"
    sleep 1
done
expect_requests 0

begin "1. Import van de vier datasets: ruwe payload, feiten en herkomst"
run dc run --rm -T api aimm import eodhd "$security_id" --dataset eod
[ "$rc" -eq 2 ] || fail "import zonder EODHD_API_KEY moet weigeren met exit 2"
expect "EODHD_API_KEY"
expect_requests 0
EODHD_API_KEY=$fake_key
EODHD_BASE_URL="http://$fake_container:8080/api"
export EODHD_API_KEY EODHD_BASE_URL
for dataset in eod div splits fundamentals; do
    import --dataset "$dataset" || fail "import $dataset exit $rc"
    expect "Import $dataset VRZN.AS: gepubliceerd"
done
expect_requests 4
sql_is "SELECT string_agg(dataset || ':' || outcome || ':' || http_status || ':' || request_count || ':' || fact_count, ' ' ORDER BY dataset) FROM evidence.imports" \
    "div:published:200:1:2 eod:published:200:1:3 fundamentals:published:200:1:0 splits:published:200:1:1"
sql_is "SELECT string_agg(i.dataset || ' ' || i.endpoint || ' ' || coalesce(i.endpoint_version, '-') || ' ' || i.parameters::text, ' | ' ORDER BY i.dataset) FROM evidence.imports i" \
    'div div/{code} - {"fmt": "json", "from": "2016-01-01"} | eod eod/{code} - {"to": "'"$(date -u +%F)"'", "fmt": "json", "from": "'"$(($(date -u +%Y) - 5))-$(date -u +%m-%d)"'"} | fundamentals v1.1/fundamentals/{code} v1.1 {"fmt": "json"} | splits splits/{code} - {"fmt": "json"}'
sql_is "SELECT count(*) FROM evidence.deliveries d JOIN evidence.imports i ON i.delivery_id = d.id WHERE d.content_hash ~ '^[0-9a-f]{64}\$' AND d.provider_code = 'VRZN.AS'" 4
# Ruwe payload ongewijzigd bewaard, inclusief float-ruis en tekstgetallen.
sql_is "SELECT payload #>> '{Highlights,PercentInstitutions}' FROM evidence.deliveries WHERE dataset = 'fundamentals'" 41.230000000000004
sql_is "SELECT payload -> 1 ->> 'unadjustedValue' FROM evidence.deliveries WHERE dataset = 'div'" 0.31000
# Feiten: decimaal, valuta van de notering, leeg blijft leeg, dividend uit unadjustedValue.
sql_is "SELECT string_agg(trade_date || ' ' || close || ' ' || coalesce(high::text, 'leeg') || ' ' || currency, ', ' ORDER BY trade_date) FROM evidence.price_observations" \
    "2026-10-28 17.035 17.2 EUR, 2026-10-29 17.25 17.31 EUR, 2026-10-30 17.18 leeg EUR"
sql_is "SELECT string_agg(kind || ' ' || ex_date || ' ' || coalesce(amount::text, '-') || ' ' || coalesce(currency, '-') || ' ' || coalesce(numerator::text || '/' || denominator, '-'), ', ' ORDER BY kind, ex_date) FROM evidence.capital_actions" \
    "dividend 2025-04-22 0.58 EUR -, dividend 2025-08-11 0.31000 EUR -, split 2019-06-03 - - 3.000000/2.000000"
# Herkomst: elk feit hoort bij een levering met een geslaagde import van die dataset.
sql_is "SELECT count(*) FROM evidence.price_observations p JOIN evidence.imports i ON i.delivery_id = p.delivery_id AND i.dataset = 'eod' AND i.outcome = 'published'" 3
found=$(key_in_database)
[ "$found" = 0 ] || fail "sleutel $found keer in importgegevens of ruwe leveringen"
say "Sleutel niet in importgegevens of ruwe leveringen"

begin "2. Herhaalde import: actueel overslaan; geforceerd geen dubbele feiten, wel een controle"
import --dataset eod || fail "import zonder --force exit $rc"
expect "overgeslagen, lokale dataset is actueel; 0 requests"
expect_requests 4
for dataset in eod div splits fundamentals; do
    import --dataset "$dataset" --force || fail "geforceerde import $dataset exit $rc"
    expect "Import $dataset VRZN.AS: ongewijzigd"
done
expect_requests 8
sql_is "SELECT (SELECT count(*) FROM evidence.imports WHERE outcome = 'unchanged') || ' ' || (SELECT count(*) FROM evidence.deliveries) || ' ' || (SELECT count(*) FROM evidence.price_observations) || ' ' || (SELECT count(*) FROM evidence.capital_actions)" "4 4 3 3"

begin "Ongeldige levering: mislukt, de laatste geldige dataset blijft actueel"
fake /__mode/invalid POST
import --dataset eod --force && fail "een ongeldige levering mag niet slagen"
expect "Import eod VRZN.AS: mislukt, 0 feiten, HTTP 200"
expect "ongeldige levering: eod[0].close: geen getal"
expect "status actueel"
expect_requests 9
sql_is "SELECT (SELECT count(*) FROM evidence.deliveries) || ' ' || (SELECT count(*) FROM evidence.price_observations)" "5 3"
fake /__mode/normal POST

begin "3. Leverancier geblokkeerd: lezen via API en dossier geeft dezelfde data en nul requests"
read_data
expect "DATASET eod current prijzen 3 handelingen 0 laatste-slot 17.18"
expect "DATASET div current prijzen 0 handelingen 2 laatste-slot - eerste-bedrag 0.58"
expect "DOSSIER Bedrijfsdata"
expect "laatste poging mislukt"
reference=$reading
fake /__mode/blocked POST
blocked_from=$(requests)
read_data
[ "$reading" = "$reference" ] || fail "andere data bij geblokkeerde leverancier"
expect_requests "$blocked_from"
import --dataset splits --force && fail "een import moet falen bij een geblokkeerde leverancier"
expect "HTTP 403"
expect_requests $((blocked_from + 1))
read_data
[ "$reading" != "$reference" ] || fail "de mislukte import van splits ontbreekt in de status"
reference=$reading
say "Na de geblokkeerde import leest het dossier de mislukte poging, met dezelfde feiten"

begin "4. Back-up, nieuwe revisie, herstel via de back-updienst en opnieuw lezen"
api /api/v1/backups --method POST
expect "HTTP 202"
wait_job
case $job in "manual|succeeded|aimm-"*"-manual.dump") ;; *) fail "geen geslaagde back-up: $job" ;; esac
chosen=$(printf '%s' "$job" | cut -d'|' -f3)
fake /__mode/changed POST
import --dataset eod --force || fail "import van de nieuwe revisie exit $rc"
expect "Import eod VRZN.AS: gepubliceerd, 4 feiten"
fake /__mode/blocked POST
before_restore=$(requests)
read_data
[ "$reading" != "$reference" ] || fail "de nieuwe revisie is niet zichtbaar"
expect "DATASET eod current prijzen 4"
api "/api/v1/backups/$chosen/restore" --method POST
expect "HTTP 202"
wait_job
case $job in "restore|succeeded|$chosen") ;; *) fail "herstel niet geslaagd: $job" ;; esac
read_data
[ "$reading" = "$reference" ] || fail "na herstel andere data dan in de back-up"
expect_requests "$before_restore"
sql_is "SELECT count(*) FROM evidence.price_observations" 3

begin "Sleutel nergens in logs of webimage"
dc logs --no-color api web backup >"$out" 2>&1
docker logs "$fake_container" >>"$out" 2>&1
grep -qF -- "$fake_key" "$out" && fail "de sleutel staat in een containerlog"
grep -qF -- "$fake_key" "$log" && fail "de sleutel staat in het verify-log"
must dc exec -T web sh -c 'grep -rlF EODHD_API_KEY /app/.next /app/public 2>/dev/null | head -n 5; true'
[ ! -s "$out" ] || fail "EODHD_API_KEY komt voor in de webbuild"
# Alleen het aantal: de omgeving van api bevat andere geheimen.
api_env=$(docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' "$(container api)" | grep -c '^EODHD_')
[ "$api_env" = 0 ] || fail "de API-dienst heeft EODHD-variabelen in zijn omgeving"
found=$(key_in_database)
[ "$found" = 0 ] || fail "sleutel in de database"
say "Geen sleutel in logs, webbuild, database of de omgeving van de API-dienst"
docker rm -f "$fake_container" >/dev/null 2>&1

begin "Bronversie na de controles"
must git rev-parse HEAD
[ "$(cat "$out")" = "$source_sha" ] || fail "HEAD is tijdens de proef gewijzigd"
must git status --porcelain=v1
[ ! -s "$out" ] || fail "werkboom is tijdens de proef gewijzigd"
say 'F2.6 VERIFICATIE GESLAAGD'
