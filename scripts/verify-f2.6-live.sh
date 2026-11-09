#!/bin/sh
# Live-aansluiting EODHD (F2.6), alleen op aanvraag: importeert de vier datasets voor
# AD.AS (Ahold Delhaize, Amsterdam) in een eigen wegwerpproject, met vier data-requests
# (hoogstens vijf). Het gebruik in API-calls komt vóór en na uit /api/user (kost geen
# call). Weigert zonder EODHD_API_KEY in de omgeving. De sleutel gaat alleen via de
# omgeving naar de importcontainer (`-e EODHD_API_KEY`), nooit op een opdrachtregel, in
# het log of in artifacts/.
#
# Eerst gratis, dan betaald: dezelfde stappen draaien eerst droog tegen de
# nepleverancier (scripts/eodhd-fake.mjs, EODHD_BASE_URL naar die container, een
# synthetische sleutel, het verzonnen effect VRZN.AS) en raken zo alle SQL en controles
# van het script, met 0 EODHD-calls. Pas na een geslaagde droge run, in dezelfde
# aanroep, start de echte run op een lege database. Een fout in de droge run stopt dus
# vóór de eerste betaalde call.
#
# Ruwe antwoorden: artifacts/verify-f2.6-live-<UTC>/{droog,live}/.
# Log: artifacts/verify-f2.6-live-<UTC>.log.
# Gebruik:
#   EODHD_API_KEY=… sh scripts/verify-f2.6-live.sh   droge run, daarna de echte run
#   sh scripts/verify-f2.6-live.sh --dry-run          alleen de droge run; geen sleutel nodig
set -u
usage='Gebruik: EODHD_API_KEY=… sh scripts/verify-f2.6-live.sh [--dry-run]'
case ${1:-} in
    "") dry_only= ;;
    --dry-run) dry_only=1 ;;
    *) echo "$usage" >&2; exit 2 ;;
esac
[ $# -le 1 ] || { echo "$usage" >&2; exit 2; }
live_key=${EODHD_API_KEY:-}
if [ -z "$dry_only" ] && [ -z "$live_key" ]; then
    echo "Geweigerd: EODHD_API_KEY ontbreekt in de omgeving; er is niets gestart." >&2
    exit 2
fi
verify_name=verify-f2.6-live
. "$(dirname "$0")/verify-lib.sh"
# verify-lib.sh wist geërfde variabelen; de sleutel van de run gaat per run via `-e`.
raw_base="$root/artifacts/verify-f2.6-live-$started"
# Synthetisch, alleen voor de nepleverancier; nooit een echte waarde.
fake_key=synthetisch-$(od -An -N8 -tx1 /dev/urandom | tr -d ' \n')
FAKE_EODHD_SCRIPT=$(cat "$root/scripts/eodhd-fake.mjs")
export FAKE_EODHD_SCRIPT

# Gebruiksteller zonder naam, e-mail of sleutel; een fout toont alleen de soort.
usage_code='
import json, os, urllib.parse, urllib.request
base = os.environ.get("EODHD_BASE_URL", "https://eodhd.com/api")
query = urllib.parse.urlencode({"api_token": os.environ["EODHD_API_KEY"], "fmt": "json"})
try:
    with urllib.request.urlopen(base + "/user?" + query, timeout=30) as answer:
        user = json.load(answer)
except Exception as error:
    raise SystemExit(f"gebruik niet leesbaar ({type(error).__name__})") from None
print("CALLS", user["apiRequests"], "datum", user["apiRequestsDate"], "daglimiet", user["dailyRateLimit"])
'

# Maakt het effect uit de JSON in argv[1] aan.
create_code='
import json, os, sys, urllib.request
request = urllib.request.Request("http://127.0.0.1:8000/api/v1/securities",
    data=sys.argv[1].encode(), method="POST", headers={"Content-Type": "application/json",
    "Authorization": "Bearer " + os.environ["AIMM_API_KEY"]})
with urllib.request.urlopen(request, timeout=10) as answer:
    print("EFFECT", json.load(answer)["id"])
'

calls() {
    # shellcheck disable=SC2086 # $base_env is leeg of één `-e`-optie
    run dc run --rm -T --no-deps -e EODHD_API_KEY $base_env api python -c "$usage_code" || fail "gebruik niet leesbaar"
    calls_now=$(sed -n 's/^CALLS \([0-9]*\) .*/\1/p' "$out")
    calls_date=$(sed -n 's/^CALLS [0-9]* datum \([0-9-]*\) .*/\1/p' "$out")
    [ -n "$calls_now" ] && [ -n "$calls_date" ] || fail "geen aantal calls of datum"
}

db_sql() { must dc exec -T db sh -c 'psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "$1"' sh "$1"; }

# Teller van de nepleverancier (/__count); stil, zodat de functie in $(…) bruikbaar is.
fake_requests() {
    docker exec "$fake_container" node -e "fetch('http://127.0.0.1:8080/__count').then((r) => r.text()).then(console.log)" 2>&1 |
        sed -n 's/.*"requests":\([0-9]*\).*/\1/p'
}

start_fake() {
    FAKE_EODHD_KEY=$fake_key
    export FAKE_EODHD_KEY
    # cleanup in verify-lib.sh ruimt deze `run -d`-container op via het projectlabel.
    must dc run -d --no-deps --name "$fake_container" -e FAKE_EODHD_KEY -e FAKE_EODHD_SCRIPT e2e \
        sh -c 'exec node --input-type=module -e "$FAKE_EODHD_SCRIPT"'
    deadline=$(($(date +%s) + 30))
    until docker exec "$fake_container" node -e "fetch('http://127.0.0.1:8080/__count').then(() => process.exit(0), () => process.exit(1))" 2>/dev/null; do
        [ "$(date +%s)" -lt "$deadline" ] || fail "nepleverancier start niet"
        sleep 1
    done
    say "Nepleverancier $fake_container: /__count $(fake_requests)"
}

# Eén doorloop: droog (nepleverancier) of live (EODHD). Beide raken dezelfde stappen.
pass() {
    mode=$1
    raw_dir="$raw_base/$mode"
    if [ "$mode" = droog ]; then
        label=Droog
        code=VRZN.AS
        isin=NL000VRZN004
        body='{"company_name":"Verzonnen Voorbeeld N.V.","name":"Verzonnen Voorbeeld","isin":"NL000VRZN004","share_class":"Gewoon","listings":[{"exchange":"XAMS","symbol":"VRZN","currency":"EUR","quote_unit":"1","provider_identifiers":[{"provider":"eodhd","code":"VRZN.AS","valid_from":"2026-01-01"}]}]}'
        EODHD_API_KEY=$fake_key
        EODHD_BASE_URL="http://$fake_container:8080/api"
        export EODHD_BASE_URL
        base_env="-e EODHD_BASE_URL"
    else
        label=Live
        code=AD.AS
        isin=NL0011794037
        body='{"company_name":"Koninklijke Ahold Delhaize N.V.","name":"Ahold Delhaize","isin":"NL0011794037","share_class":"Gewoon","listings":[{"exchange":"XAMS","symbol":"AD","currency":"EUR","quote_unit":"1","provider_identifiers":[{"provider":"eodhd","code":"AD.AS","valid_from":"2026-01-01"}]}]}'
        EODHD_API_KEY=$live_key
        unset EODHD_BASE_URL
        base_env=
    fi
    export EODHD_API_KEY

    begin "$label: database, migratie, API en effect $code"
    must dc up -d --wait db
    must dc run --rm -T migrate
    must dc up -d --wait api
    run dc exec -T api python -c "$create_code" "$body" || fail "effect $code niet aangemaakt"
    security_id=$(sed -n 's/^EFFECT \([0-9a-f-]\{36\}\)$/\1/p' "$out")
    [ -n "$security_id" ] || fail "geen effect-ID"
    if [ "$mode" = droog ]; then
        start_fake
        say "Droog: EODHD_BASE_URL=$EODHD_BASE_URL, synthetische sleutel; geen request naar EODHD"
    fi

    begin "$label: gebruik vóór de import (/api/user, 0 calls)"
    calls
    calls_before=$calls_now
    date_before=$calls_date

    begin "$label: import van de vier datasets voor $code"
    for dataset in eod div splits fundamentals; do
        # shellcheck disable=SC2086 # $base_env is leeg of één `-e`-optie
        run dc run --rm -T -e EODHD_API_KEY $base_env api aimm import eodhd "$security_id" --dataset "$dataset" ||
            fail "import $dataset exit $rc"
        expect "Import $dataset $code: gepubliceerd"
    done
    db_sql "SELECT sum(request_count) FROM evidence.imports"
    data_requests=$(tr -d '\r\n' <"$out")
    [ "$data_requests" -le 5 ] || fail "$data_requests data-requests; hoogstens 5 toegestaan"

    begin "$label: gebruik na de import"
    calls
    calls_after=$calls_now
    # De teller geldt per dag (apiRequestsDate). Bij een andere datum is er geen
    # betrouwbaar verschil; dan meldt de proef alleen beide standen.
    if [ "$calls_date" = "$date_before" ]; then
        used="$((calls_after - calls_before)) API-calls"
    else
        used="geen verschil (dagwissel): vóór $calls_before op $date_before, na $calls_after op $calls_date"
    fi
    say "API-calls: vóór $calls_before ($date_before), na $calls_after ($calls_date); $used voor $data_requests data-requests"
    if [ "$mode" = droog ]; then
        counted=$(fake_requests)
        say "Nepleverancier /__count: $counted requests"
        # Elke data-request van de import is bij de nepleverancier geteld: geen enkele
        # ging naar EODHD.
        [ "$counted" = "$data_requests" ] || fail "nepleverancier telde $counted requests, de import $data_requests"
        [ "$used" = "$data_requests API-calls" ] || fail "gebruik volgens /api/user ($used) past niet bij $data_requests data-requests"
    fi

    begin "$label: ruwe antwoorden naar $raw_dir, feiten en herkomst"
    mkdir -p "$raw_dir" || fail "kan $raw_dir niet maken"
    for dataset in eod div splits fundamentals; do
        dc exec -T db sh -c 'psql -X -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "SELECT payload::text FROM evidence.deliveries WHERE dataset = '"'$dataset'"'"' \
            >"$raw_dir/$dataset-$code.json" || fail "export $dataset mislukt"
        say "$raw_dir/$dataset-$code.json: $(wc -c <"$raw_dir/$dataset-$code.json") bytes"
    done
    db_sql "SELECT i.dataset, i.outcome, i.http_status, i.request_count, i.fact_count, i.fetched_at, d.content_hash FROM evidence.imports i JOIN evidence.deliveries d ON d.id = i.delivery_id ORDER BY i.dataset"
    db_sql "SELECT count(*), min(trade_date), max(trade_date), (array_agg(close ORDER BY trade_date DESC))[1] FROM evidence.price_observations"
    db_sql "SELECT kind, count(*), min(ex_date), max(ex_date) FROM evidence.capital_actions GROUP BY kind ORDER BY kind"
    db_sql "SELECT payload #>> '{General,ISIN}', payload #>> '{General,PrimaryTicker}', payload #>> '{General,CurrencyCode}' FROM evidence.deliveries WHERE dataset = 'fundamentals'"
    expect "$isin|$code|EUR"

    begin "$label: sleutel nergens in log, containerlogs of ruwe antwoorden"
    dc logs --no-color api db >"$out" 2>&1 || fail_without_logs "containerlogs niet leesbaar"
    if [ "$mode" = droog ]; then
        docker logs "$fake_container" >>"$out" 2>&1 || fail_without_logs "containerlogs niet leesbaar"
    fi
    grep -qF -- "$EODHD_API_KEY" "$out" && fail_without_logs "de sleutel staat in een containerlog"
    grep -rqF -- "$EODHD_API_KEY" "$raw_dir" && fail_without_logs "de sleutel staat in de ruwe antwoorden"
    grep -qF -- "$EODHD_API_KEY" "$log" && fail_without_logs "de sleutel staat in het verify-log"
    say "Sleutel niet gevonden"
}

source_commit start

begin "Wegwerpproject en images"
create_project
fake_container="$project-eodhd"
must dc --profile tools build db api e2e

pass droog
dry_result="$data_requests data-requests, $used"
say "DROGE RUN GESLAAGD: $dry_result, alle tegen de nepleverancier"

if [ -n "$dry_only" ]; then
    source_commit end
    say "F2.6 LIVE DROGE RUN GESLAAGD (--dry-run, geen echte run): $dry_result"
    exit 0
fi

begin "Lege database voor de echte run"
docker rm -f "$fake_container" >/dev/null 2>&1
must dc down --volumes
pass live

source_commit end
say "F2.6 LIVE GESLAAGD: droog $dry_result; live $data_requests data-requests, $used"
