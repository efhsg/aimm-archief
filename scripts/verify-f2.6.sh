#!/bin/sh
# EODHD-import en lokaal leespad (F2.6) met een synthetische nepleverancier
# (scripts/eodhd-fake.mjs) in een eigen wegwerpproject, nooit aimm-dev of de echte
# leverancier. Alleen wat de integratiesuite niet dekt: de vier datasets via de CLI in de
# echte image over het netwerk (endpoint, parameters, ruwe payload, feiten en herkomst),
# lezen via de API met een geblokkeerde leverancier en nul leveranciersrequests (teller
# van de nepleverancier), en geen sleutel in logs, webbuild, database of de omgeving van
# de API. De web-image is ook de Node-runtime van de hulpscripts. Herhaalde import, een
# ongeldige levering en lezen zonder requests op use-caseniveau dekt
# backend/tests/test_evidence_integration.py; herstel van een back-up scripts/verify-backup.sh.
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

# Node-script via stdin in een wegwerpcontainer van de web-image, met de sleutel in AIMM_KEY.
web_run() {
    { dc run --rm -T --no-deps -e AIMM_KEY web node --input-type=module - "$@" 2>&1
        echo $? >"$rc_file"; } | tee "$out" | stamp
    rc=$(cat "$rc_file")
}

api() {
    path=$1
    shift
    say "\$ api $path --auth bearer $*"
    web_run "$web$path" --auth bearer "$@" <"$root/scripts/http-check.mjs"
    [ "$rc" -eq 0 ] || fail "geen HTTP-antwoord voor $path"
}

fake() { must docker exec "$fake_container" node -e "fetch('http://127.0.0.1:8080$1', { method: '${2:-GET}' }).then((r) => r.text()).then(console.log)"; }

# Teller van de nepleverancier; stil, zodat de functie in $(…) bruikbaar is.
requests() {
    docker exec "$fake_container" node -e "fetch('http://127.0.0.1:8080/__count').then((r) => r.json()).then((b) => console.log(b.requests))" 2>&1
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

# Leest de bedrijfsdata via de API (scripts/company-data-read.mjs).
read_data() {
    say "\$ dc run --rm -T --no-deps web node --input-type=module - $web $security_id < scripts/company-data-read.mjs"
    web_run "$web" "$security_id" <"$root/scripts/company-data-read.mjs"
    [ "$rc" -eq 0 ] || fail "lezen via de API mislukt (exit $rc)"
}

source_commit start

begin "Wegwerpproject, images, migratie en stack"
create_project
fake_container="$project-eodhd"
must dc build db api web
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api web

begin "Effect met een eodhd-identifier en de nepleverancier"
api /api/v1/securities --method POST --json '{"company_name":"Verzonnen Voorbeeld N.V.","name":"Verzonnen Voorbeeld","isin":"NL000VRZN004","share_class":"Gewoon","listings":[{"exchange":"XAMS","symbol":"VRZN","currency":"EUR","quote_unit":"1","provider_identifiers":[{"provider":"eodhd","code":"VRZN.AS","valid_from":"2026-01-01"}]}]}' --field id
expect_status 201
security_id=$(sed -n 's/^FIELD \([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$security_id" ] || fail "geen effect-ID"
FAKE_EODHD_KEY=$fake_key
export FAKE_EODHD_KEY
# cleanup in verify-lib.sh ruimt deze `run -d`-container op via het projectlabel.
must dc run -d --no-deps --name "$fake_container" \
    -e FAKE_EODHD_KEY -e FAKE_EODHD_SCRIPT web \
    sh -c 'exec node --input-type=module -e "$FAKE_EODHD_SCRIPT"'
deadline=$(($(date +%s) + 30))
until docker exec "$fake_container" node -e "fetch('http://127.0.0.1:8080/__count').then(() => process.exit(0), () => process.exit(1))" 2>/dev/null; do
    [ "$(date +%s)" -lt "$deadline" ] || fail "nepleverancier start niet"
    sleep 1
done
expect_requests 0

begin "1. Import van de vier datasets: ruwe payload, feiten en herkomst"
EODHD_API_KEY=$fake_key
EODHD_BASE_URL="http://$fake_container:8080/api"
export EODHD_API_KEY EODHD_BASE_URL
# Eén container voor de vier imports: elke `dc run` kost een containerstart.
must dc run --rm -T -e EODHD_API_KEY -e EODHD_BASE_URL api sh -c \
    'for dataset in eod div splits fundamentals; do aimm import eodhd "$1" --dataset "$dataset" || exit; done' \
    sh "$security_id"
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

begin "2. Leverancier geblokkeerd: lezen via de API zonder requests"
fake /__mode/blocked POST
blocked_from=$(requests)
say "Leveranciersrequests: $blocked_from"
read_data
expect "DATASET eod current prijzen 3 handelingen 0 laatste-slot 17.18"
expect "DATASET div current prijzen 0 handelingen 2 laatste-slot - eerste-bedrag 0.58"
expect_requests "$blocked_from"

begin "Historische EV/EBITDA blijft gebonden aan de P0-levering na een koerscorrectie"
must dc exec -T api aimm kalender vastleggen "$security_id" --soort boekjaar \
    --label 2026 --begin 2025-10-31 --einde 2026-10-29 --bron "Synthetisch boekjaar"
must dc exec -T api python -c '
import json, os, sys, time, urllib.error, urllib.request

base = "http://127.0.0.1:8000/api/v1/securities/" + sys.argv[1]
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
def request(path, data=None, content_type="application/json"):
    req = urllib.request.Request(base + path, data=data,
        headers=headers | {"Content-Type": content_type})
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        sys.exit(f"{path}: HTTP {error.code}: {error.read().decode()}")

doc = request("/documents?filename=ev.txt&source_type=statistiek",
              b"Synthetisch boekjaar: 10 aandelen, schuld 60, kas 10, beleggingen 5, "
              b"minderheidsbelangen 5, bedrijfsresultaat 30, afschrijvingen 10.",
              "text/plain")
for _ in range(30):
    stored = next(d for d in request("/documents") if d["id"] == doc["id"])
    if stored["extraction"]["status"] == "gereed":
        break
    time.sleep(1)
else:
    sys.exit("Geen passage voor de synthetische waarneming")
for concept, value in (
    ("aandelen_uitstaand", "10"), ("bruto_schuld_totaal", "60"),
    ("liquide_middelen", "10"), ("kortlopende_beleggingen", "5"),
    ("minderheidsbelangen", "5"), ("bedrijfsresultaat_ifrs", "30"),
    ("afschrijvingen_amortisatie", "10"),
):
    evidence = {"concept": concept, "period": "2026", "reason": "Synthetische EV/EBITDA"}
    request("/observations", json.dumps(evidence | {
        "value": value, "currency": None if concept == "aandelen_uitstaand" else "EUR",
        "document_id": doc["id"], "position": 1,
    }).encode())
    request("/choices", json.dumps(evidence | {"source": "document"}).encode())
snapshot = request("/snapshots", json.dumps({"reference_date": "2026-11-03"}).encode())
print(snapshot["id"])
' "$security_id"
snapshot_id=$(cat "$out")
analyse_run() {
    dc exec -T api python -c '
import json, sys
aannames = json.load(sys.stdin)
aannames["p0"] = {"snapshot": "slotkoers", "datum": "2026-11-03"}
json.dump(aannames, sys.stdout)
' < "$root/backend/tests/fixtures/analytics-aannamebestand.json" |
        dc exec -T api aimm analyse run --effect "$security_id" --snapshot "$snapshot_id"
}
must analyse_run
run_id=$(awk '/^Run / {print $2}' "$out")
must dc exec -T api aimm analyse toon "$run_id"
expect '"handelsdatum":"2026-10-29"'
expect '"status":"bruikbaar","waarde":5.5625'
multiples_voor=$(sed -n '/^Multiples boekjaar 2026 /p' "$out")
fake /__mode/corrected POST
must dc run --rm -T -e EODHD_API_KEY -e EODHD_BASE_URL api \
    aimm import eodhd "$security_id" --dataset eod --force
expect_requests "$((blocked_from + 1))"
sql_is "SELECT count(*) FROM evidence.price_observations WHERE trade_date = '2026-10-29' AND close = 18.25" 1
fake /__mode/blocked POST
must dc exec -T api aimm analyse toon "$run_id"
multiples_na=$(sed -n '/^Multiples boekjaar 2026 /p' "$out")
[ "$multiples_voor" = "$multiples_na" ] || fail "historische multiple wijzigde na koerscorrectie"
expect_requests "$((blocked_from + 1))"

begin "Sleutel nergens in logs of webimage"
dc logs --no-color api web >"$out" 2>&1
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

source_commit end
say 'F2.6 VERIFICATIE GESLAAGD'
