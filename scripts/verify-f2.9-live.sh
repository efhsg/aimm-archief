#!/bin/sh
# Live-proef F2.9 kalender en bevestiging (eigenaartest van F2.9 bevestiging), alleen op
# aanvraag, in een eigen wegwerpproject met de code van deze werkboom; nooit aimm-dev.
# Maakt Ahold Delhaize aan met de esef-identifier 724500C9GNBV20UYRX36 en de
# eodhd-identifier AD.AS op één notering, importeert ESEF-filing 23719 (openbaar register,
# gratis) en de EODHD-fundamentals (één betaalde data-request), legt de boekjaren 2025 en
# 2024 vast en controleert `kalender toon` en `bevestiging` met letterlijke regels.
# Weigert zonder EODHD_API_KEY in de omgeving. De sleutel gaat alleen via de omgeving naar
# de importcontainer (`-e EODHD_API_KEY`), nooit op een opdrachtregel, in het log of in
# artifacts/. Heeft EODHD zijn waarden gewijzigd, dan faalt de proef met de afwijkende
# regel in het log.
# Log: artifacts/verify-f2.9-live-<UTC>.log. Gebruik: EODHD_API_KEY=… sh scripts/verify-f2.9-live.sh
set -u
[ $# -eq 0 ] || { echo 'Gebruik: EODHD_API_KEY=… sh scripts/verify-f2.9-live.sh' >&2; exit 2; }
live_key=${EODHD_API_KEY:-}
if [ -z "$live_key" ]; then
    echo "Geweigerd: EODHD_API_KEY ontbreekt in de omgeving; er is niets gestart." >&2
    exit 2
fi
verify_name=verify-f2.9-live
. "$(dirname "$0")/verify-lib.sh"
# verify-lib.sh wist geërfde variabelen; de sleutel gaat alleen via `-e` naar de import.
EODHD_API_KEY=$live_key
export EODHD_API_KEY

lei=724500C9GNBV20UYRX36
code=AD.AS
filing=23719
body='{"company_name":"Koninklijke Ahold Delhaize N.V.","name":"Ahold Delhaize","isin":"NL0011794037","share_class":"Gewoon","listings":[{"exchange":"XAMS","symbol":"AD","currency":"EUR","quote_unit":"1","provider_identifiers":[{"provider":"esef","code":"'$lei'","valid_from":"2026-01-01"},{"provider":"eodhd","code":"'$code'","valid_from":"2026-01-01"}]}]}'

# Maakt het effect uit de JSON in argv[1] aan.
create_code='
import json, os, sys, urllib.request
request = urllib.request.Request("http://127.0.0.1:8000/api/v1/securities",
    data=sys.argv[1].encode(), method="POST", headers={"Content-Type": "application/json",
    "Authorization": "Bearer " + os.environ["AIMM_API_KEY"]})
with urllib.request.urlopen(request, timeout=10) as answer:
    print("EFFECT", json.load(answer)["id"])
'

source_commit start

begin "Wegwerpproject en images"
create_project
must dc build db api

begin "Database, migratie, API en effect $code met esef-identifier $lei"
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api
run dc exec -T api python -c "$create_code" "$body" || fail "effect niet aangemaakt"
security_id=$(sed -n 's/^EFFECT \([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$security_id" ] || fail "geen effect-ID"

begin "Import van ESEF-filing $filing (gratis) en EODHD-fundamentals (één data-request)"
run dc run --rm -T api aimm import esef "$security_id" --filing "$filing" || fail "import esef exit $rc"
expect "Import esef filing $filing (boekjaar tot 2025-12-28): gepubliceerd"
run dc run --rm -T -e EODHD_API_KEY api aimm import eodhd "$security_id" --dataset fundamentals ||
    fail "import fundamentals exit $rc"
expect "Import fundamentals $code: gepubliceerd"

begin "Kalender: voorstel uit de ESEF-selectie"
run dc exec -T api aimm kalender toon "$security_id" || fail "kalender toon exit $rc"
expect "boekjaar 2024-01-01 t/m 2024-12-29 (364 dagen), filing $filing"
expect "boekjaar 2024-12-30 t/m 2025-12-28 (364 dagen), filing $filing"

begin "Kalender: boekjaren 2025 en 2024 vastleggen"
run dc exec -T api aimm kalender vastleggen "$security_id" --soort boekjaar --label 2025 \
    --begin 2024-12-30 --einde 2025-12-28 --eodhd 2025-12-31 --bron "ESEF filing $filing" ||
    fail "vastleggen 2025 exit $rc"
run dc exec -T api aimm kalender vastleggen "$security_id" --soort boekjaar --label 2024 \
    --begin 2024-01-01 --einde 2024-12-29 --eodhd 2024-12-31 --bron "ESEF filing $filing" ||
    fail "vastleggen 2024 exit $rc"
run dc exec -T api aimm kalender toon "$security_id" || fail "kalender toon exit $rc"

begin "Bevestiging"
run dc exec -T api aimm bevestiging "$security_id" || fail "bevestiging exit $rc"
expect "netto_omzet boekjaar 2025: bevestigd"
expect "liquide_middelen op 2025-12-28: bevestigd"
expect "netto_omzet boekjaar 2024: conflict — esef 89356000000.0, eodhd 89357000000.00"
expect "liquide_middelen op 2024-12-29: conflict — esef 6157000000.0, eodhd 6169000000.00"
expect "kortlopende_beleggingen op 2024-12-29: conflict — esef 323000000.0, eodhd 40000000.00"
expect "handelsvorderingen op 2024-12-29: conflict — esef 2721000000.0, eodhd 2946000000.00"
expect "resultaat_voor_belasting boekjaar 2025: één bron"
# De bronregel staat direct onder de regel van het begrip.
sed -n '/^resultaat_voor_belasting boekjaar 2025: één bron$/{n;p;}' "$out" |
    grep -qF -- "  esef 2895000000.0 EUR — filing $filing" ||
    fail "verwacht onder resultaat_voor_belasting boekjaar 2025: esef 2895000000.0 EUR — filing $filing"

begin "Sleutel nergens in log of containerlogs"
dc logs --no-color api db >"$out" 2>&1 || fail_without_logs "containerlogs niet leesbaar"
grep -qF -- "$EODHD_API_KEY" "$out" && fail_without_logs "de sleutel staat in een containerlog"
grep -qF -- "$EODHD_API_KEY" "$log" && fail_without_logs "de sleutel staat in het verify-log"
say "Sleutel niet gevonden"

source_commit end
say "VERIFICATIE GESLAAGD: kalender en bevestiging met filing $filing en EODHD-fundamentals $code"
