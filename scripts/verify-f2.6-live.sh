#!/bin/sh
# Live-aansluiting EODHD (F2.6), alleen op aanvraag: importeert de vier datasets voor
# AD.AS (Ahold Delhaize, Amsterdam) in een eigen wegwerpproject, met vier data-requests
# (hoogstens vijf). Het gebruik in API-calls komt vóór en na uit /api/user (kost geen
# call). Weigert zonder EODHD_API_KEY in de omgeving. De sleutel gaat alleen via de
# omgeving naar de importcontainer (`-e EODHD_API_KEY`), nooit op een opdrachtregel, in
# het log of in artifacts/. Ruwe antwoorden: artifacts/verify-f2.6-live-<UTC>/.
# Log: artifacts/verify-f2.6-live-<UTC>.log.
# Gebruik: EODHD_API_KEY=… sh scripts/verify-f2.6-live.sh
set -u
[ $# -eq 0 ] || { echo 'Gebruik: EODHD_API_KEY=… sh scripts/verify-f2.6-live.sh' >&2; exit 2; }
live_key=${EODHD_API_KEY:-}
if [ -z "$live_key" ]; then
    echo "Geweigerd: EODHD_API_KEY ontbreekt in de omgeving; er is niets gestart." >&2
    exit 2
fi
verify_name=verify-f2.6-live
. "$(dirname "$0")/verify-lib.sh"
# verify-lib.sh wist geërfde variabelen; alleen de sleutel komt terug, voor `-e`.
EODHD_API_KEY=$live_key
export EODHD_API_KEY
raw_dir="$root/artifacts/verify-f2.6-live-$started"

# Gebruiksteller zonder naam, e-mail of sleutel; een fout toont alleen de soort.
usage_code='
import json, os, urllib.parse, urllib.request
query = urllib.parse.urlencode({"api_token": os.environ["EODHD_API_KEY"], "fmt": "json"})
try:
    with urllib.request.urlopen("https://eodhd.com/api/user?" + query, timeout=30) as answer:
        user = json.load(answer)
except Exception as error:
    raise SystemExit(f"gebruik niet leesbaar ({type(error).__name__})") from None
print("CALLS", user["apiRequests"], "datum", user["apiRequestsDate"], "daglimiet", user["dailyRateLimit"])
'

create_code='
import json, os, urllib.request
body = {"company_name": "Koninklijke Ahold Delhaize N.V.", "name": "Ahold Delhaize",
    "isin": "NL0011794037", "share_class": "Gewoon", "listings": [{"exchange": "XAMS",
    "symbol": "AD", "currency": "EUR", "quote_unit": "1", "provider_identifiers": [
    {"provider": "eodhd", "code": "AD.AS", "valid_from": "2026-01-01"}]}]}
request = urllib.request.Request("http://127.0.0.1:8000/api/v1/securities",
    data=json.dumps(body).encode(), method="POST", headers={"Content-Type": "application/json",
    "Authorization": "Bearer " + os.environ["AIMM_API_KEY"]})
with urllib.request.urlopen(request, timeout=10) as answer:
    print("EFFECT", json.load(answer)["id"])
'

calls() {
    run dc run --rm -T --no-deps -e EODHD_API_KEY api python -c "$usage_code" || fail "gebruik niet leesbaar"
    calls_now=$(sed -n 's/^CALLS \([0-9]*\) .*/\1/p' "$out")
    calls_date=$(sed -n 's/^CALLS [0-9]* datum \([0-9-]*\) .*/\1/p' "$out")
    [ -n "$calls_now" ] && [ -n "$calls_date" ] || fail "geen aantal calls of datum"
}

db_sql() { must dc exec -T db sh -c 'psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "$1"' sh "$1"; }

begin "Gecommitte bronversie vastleggen"
must git rev-parse HEAD
source_sha=$(cat "$out")
must git status --porcelain=v1
[ ! -s "$out" ] || fail "commit eerst de werkboom; deze proef vereist een schone bronversie"

begin "Wegwerpproject, images, migratie en API"
create_project
must dc build db api
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api
run dc exec -T api python -c "$create_code" || fail "effect AD.AS niet aangemaakt"
security_id=$(sed -n 's/^EFFECT \([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$security_id" ] || fail "geen effect-ID"

begin "Gebruik vóór de import (/api/user, 0 calls)"
calls
calls_before=$calls_now
date_before=$calls_date

begin "Import van de vier datasets voor AD.AS"
for dataset in eod div splits fundamentals; do
    run dc run --rm -T -e EODHD_API_KEY api aimm import eodhd "$security_id" --dataset "$dataset" ||
        fail "import $dataset exit $rc"
    expect "Import $dataset AD.AS: gepubliceerd"
done
db_sql "SELECT sum(request_count) FROM evidence.imports"
data_requests=$(tr -d '\r\n' <"$out")
[ "$data_requests" -le 5 ] || fail "$data_requests data-requests; hoogstens 5 toegestaan"

begin "Gebruik na de import"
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

begin "Ruwe antwoorden naar $raw_dir, feiten en herkomst"
mkdir -p "$raw_dir" || fail "kan $raw_dir niet maken"
for dataset in eod div splits fundamentals; do
    dc exec -T db sh -c 'psql -X -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "SELECT payload::text FROM evidence.deliveries WHERE dataset = '"'$dataset'"'"' \
        >"$raw_dir/$dataset-AD.AS.json" || fail "export $dataset mislukt"
    say "$raw_dir/$dataset-AD.AS.json: $(wc -c <"$raw_dir/$dataset-AD.AS.json") bytes"
done
db_sql "SELECT i.dataset, i.outcome, i.http_status, i.request_count, i.fact_count, i.fetched_at, d.content_hash FROM evidence.imports i JOIN evidence.deliveries d ON d.id = i.delivery_id ORDER BY i.dataset"
db_sql "SELECT count(*), min(trade_date), max(trade_date), (array_agg(close ORDER BY trade_date DESC))[1] FROM evidence.price_observations"
db_sql "SELECT kind, count(*), min(ex_date), max(ex_date) FROM evidence.capital_actions GROUP BY kind ORDER BY kind"
db_sql "SELECT payload #>> '{General,ISIN}', payload #>> '{General,PrimaryTicker}', payload #>> '{General,CurrencyCode}' FROM evidence.deliveries WHERE dataset = 'fundamentals'"
expect "NL0011794037|AD.AS|EUR"

begin "Sleutel nergens in log, containerlogs of ruwe antwoorden"
dc logs --no-color api db >"$out" 2>&1
grep -qF -- "$EODHD_API_KEY" "$out" && fail "de sleutel staat in een containerlog"
grep -rqF -- "$EODHD_API_KEY" "$raw_dir" && fail "de sleutel staat in de ruwe antwoorden"
grep -qF -- "$EODHD_API_KEY" "$log" && fail "de sleutel staat in het verify-log"
say "Sleutel niet gevonden"

begin "Bronversie na de controles"
must git rev-parse HEAD
[ "$(cat "$out")" = "$source_sha" ] || fail "HEAD is tijdens de proef gewijzigd"
must git status --porcelain=v1
[ ! -s "$out" ] || fail "werkboom is tijdens de proef gewijzigd"
say "F2.6 LIVE GESLAAGD: $data_requests data-requests, $used"
