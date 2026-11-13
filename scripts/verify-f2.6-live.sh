#!/bin/sh
# Browserimport en kalenderbevestiging: droog tegen nepleveranciers, daarna live.
# Hoogstens vijf EODHD-datarequests; quotum via /api/user afzonderlijk. Alleen de
# API krijgt de leverancierssleutel. Logs, lokale toestanden en screenshots onder artifacts/.
# Gebruik: sh scripts/verify-f2.6-live.sh [--dry-run] (live vereist EODHD_API_KEY).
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
IMPORT_BROWSER_SCRIPT=$(cat "$root/scripts/import-dossier.mjs")
FIXTURE_API_SCRIPT=$(cat "$root/scripts/import-fixture-api.py")
export IMPORT_BROWSER_SCRIPT FIXTURE_API_SCRIPT

# Gebruiksteller zonder naam, e-mail of sleutel; een fout toont alleen de soort.
# Live zet docker/eodhd-search.env een lege EODHD_BASE_URL; leeg betekent de standaard.
usage_code='
import json, os, urllib.parse, urllib.request
base = os.environ.get("EODHD_BASE_URL") or "https://eodhd.com/api"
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

browser_import() {
    IMPORT_SECURITY_ID=$security_id
    export IMPORT_SECURITY_ID
    browser_flags="--imports --unlock"
    [ "$mode" != droog ] || browser_flags="$browser_flags --dry"
    [ -z "$1" ] || browser_flags="$browser_flags --reload"
    browser_output="$raw_dir/browser-output${1:+-reload}.txt"
    # shellcheck disable=SC2086 # vaste flags, geen gebruikersinvoer
    dc run --rm -T --no-deps -e IMPORT_SECURITY_ID -e IMPORT_BROWSER_SCRIPT e2e \
        node --input-type=module - "Aandelendossier" $browser_flags \
        <"$root/scripts/browser-state.mjs" >"$browser_output" 2>&1
    browser_rc=$?
    # PNG-data alleen naar bestanden; leesbare status en lokale toestanden in het log.
    python3 - "$raw_dir" "$browser_output" >"$raw_dir/browser-summary.txt" <<'PYBROWSER'
import base64, pathlib, sys
directory = pathlib.Path(sys.argv[1])
for line in pathlib.Path(sys.argv[2]).read_text().splitlines():
    if line.startswith("SCREENSHOT "):
        _, label, data = line.split(" ", 2)
        (directory / (label + ".png")).write_bytes(base64.b64decode(data))
        print("SCREENSHOT", directory / (label + ".png"))
    elif line.startswith("PNG "):
        (directory / "laatste.png").write_bytes(base64.b64decode(line[4:]))
    else:
        print(line)
        if line.startswith("LOCAL "):
            _, label, data = line.split(" ", 2)
            (directory / (label + ".json")).write_text(data + "\n")
PYBROWSER
    [ "$?" -eq 0 ] || fail "browserbewijzen niet leesbaar"
    stamp <"$raw_dir/browser-summary.txt"
    [ "$browser_rc" -eq 0 ] || fail "browserimport exit $browser_rc"
}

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
    mkdir -p "$raw_dir" || fail "kan $raw_dir niet maken"
    if [ "$mode" = droog ]; then
        start_fake
        must docker exec "$fake_container" node -e "fetch('http://127.0.0.1:8080/__mode/browser',{method:'POST'}).then(r=>r.text()).then(console.log)"
        # Alleen dit geïsoleerde proces krijgt de fixtures, via Runtime-injectie.
        DATABASE_URL="postgresql+psycopg://aimm_app:$(env_value AIMM_DB_APP_PASSWORD)@db:5432/$(env_value POSTGRES_DB)"
        AIMM_API_KEY=$(env_value AIMM_API_KEY)
        AIMM_WEB_ORIGIN="http://$host:$port"
        export DATABASE_URL AIMM_API_KEY AIMM_WEB_ORIGIN
        api_container="$project-fixture-api"
        must dc run -d --no-deps --name "$api_container" -e DATABASE_URL -e AIMM_API_KEY -e AIMM_WEB_ORIGIN \
            -e EODHD_API_KEY -e EODHD_BASE_URL -e FIXTURE_API_SCRIPT test \
            sh -c 'exec python -c "$FIXTURE_API_SCRIPT"'
        must docker network disconnect "${project}_default" "$api_container"
        must docker network connect --alias api "${project}_default" "$api_container"
        unset DATABASE_URL AIMM_API_KEY AIMM_WEB_ORIGIN
        say "Droog: alleen nepleveranciers; geen echte EODHD- of ESEF-request"
    else
        must dc up -d --wait api
        api_container=$(dc ps -q api)
    fi
    must dc up -d --no-deps --wait web
    deadline=$(($(date +%s) + 60))
    until docker exec "$api_container" python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/live')" >/dev/null 2>&1; do
        [ "$(date +%s)" -lt "$deadline" ] || fail "API start niet"
        sleep 1
    done
    run docker exec "$api_container" python -c "$create_code" "$body" || fail "effect $code niet aangemaakt"
    security_id=$(sed -n 's/^EFFECT \([0-9a-f-]\{36\}\)$/\1/p' "$out")
    [ -n "$security_id" ] || fail "geen effect-ID"

    begin "$label: gebruik vóór de import (/api/user, 0 calls)"
    calls
    calls_before=$calls_now
    date_before=$calls_date

    begin "$label: voorbereiding, vijfdelige browserimport, kalender en herstel"
    browser_import ""
    db_sql "SELECT sum(request_count) FROM evidence.imports WHERE provider = 'eodhd'"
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

    begin "$label: herstart leest lokaal zonder nieuwe import"
    db_sql "SELECT count(*) FROM evidence.imports"
    imports_before=$(tr -d '\r\n' <"$out")
    must docker restart "$api_container"
    must dc restart web
    must dc up -d --no-deps --wait web
    deadline=$(($(date +%s) + 60))
    until docker exec "$api_container" python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/ready')" >/dev/null 2>&1; do
        [ "$(date +%s)" -lt "$deadline" ] || fail "API herstart niet"
        sleep 1
    done
    browser_import "reload"
    db_sql "SELECT count(*) FROM evidence.imports"
    [ "$(tr -d '\r\n' <"$out")" = "$imports_before" ] || fail "herstart importeerde opnieuw"
    if [ "$mode" = droog ]; then
        docker logs "$api_container" >"$raw_dir/esef-fixture.log" 2>&1 || fail_without_logs "fixturelog niet leesbaar"
        say "ESEF-fixturetellers:"
        sed -n '/ESEF fixture requests=/p' "$raw_dir/esef-fixture.log" | stamp
    fi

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
must dc --profile tools build db api web e2e test

pass droog
dry_result="$data_requests data-requests, $used"
say "DROGE RUN GESLAAGD: $dry_result, alle tegen de nepleverancier"

if [ -n "$dry_only" ]; then
    source_commit end
    say "F2.6 LIVE DROGE RUN GESLAAGD (--dry-run, geen echte run): $dry_result"
    exit 0
fi

begin "Lege database voor de echte run"
# Compose down slaat one-offcontainers over. Verwijder ook de fixture-API met
# alias api vóórdat de echte API hetzelfde netwerk gebruikt; bij falen stopt de proef.
must docker rm -f "$api_container" "$fake_container"
must dc down --volumes
pass live

source_commit end
say "F2.6 LIVE GESLAAGD: droog $dry_result; live $data_requests data-requests, $used"
