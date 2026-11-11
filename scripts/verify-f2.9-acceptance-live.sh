#!/bin/sh
# Inrichting voor de browsercontrole van F2.9 snapshot (spec f2-9-dossier-snapshot,
# Acceptatietest eigenaar stap 2.1), alleen op aanvraag. Richt in de acceptatieomgeving
# van deze werkboom (het Compose-project uit .env, gestart met
# .promptmanager/acceptance-start.sh) het dossier van Ahold Delhaize in met echte data
# uit gratis openbare bronnen: het effect via de API, de LEI via het zoeken en bevestigen
# van de rapportage-identiteit (GLEIF), ESEF-filing 23719 uit filings.xbrl.org, de
# boekjaren 2025 en 2024 en het jaarverslag vanaf de URL van Ahold Delhaize. Geen
# sleutel en geen betaalde request; EODHD wordt niet aangeroepen.
# Waarneming, keuze en snapshots blijven voor de browserstappen 2.2 tot en met 2.8: het
# script controleert aan het eind dat er nog geen snapshot is.
# Weigert in de hoofdmap, voor aimm-dev of het project van de hoofdmap, zonder draaiende
# api en als het effect (ISIN NL0011794037) al bestaat. Laat de omgeving na afloop staan.
# Log: artifacts/verify-f2.9-acceptance-live-<UTC>.log. Bij succes staat in uitvoer en log:
#   DOSSIER=<ACCEPTANCE_URL>/aandelen/<effect-id>
# Gebruik: sh scripts/verify-f2.9-acceptance-live.sh
set -u
[ $# -eq 0 ] || { echo 'Gebruik: sh scripts/verify-f2.9-acceptance-live.sh' >&2; exit 2; }
verify_name=verify-f2.9-acceptance-live
. "$(dirname "$0")/verify-lib.sh"

isin=NL0011794037
lei=724500C9GNBV20UYRX36
filing=23719
pdf_url=https://media.aholddelhaize.com/media/xiknotj4/financial-statements-and-sustainability-notes.pdf
pdf_sha=b4f2e280c883925ef8f6650f40832d53bb51363a495fcc40198ffe5d90fdae91
body='{"company_name":"Koninklijke Ahold Delhaize N.V.","name":"Ahold Delhaize","isin":"'$isin'","share_class":"Gewoon","listings":[{"exchange":"XAMS","symbol":"AD","currency":"EUR","quote_unit":"1","provider_identifiers":[]}]}'

# Doelproject: de acceptatieomgeving van deze werkboom, niet een wegwerpproject.
target_value() { sed -n "s/^$1=//p" "$root/.env" 2>/dev/null | tail -n 1; }
dc() { docker compose -p "$target" --env-file "$root/.env" "$@"; }

# Gedeelde hulp voor de API-aanroepen in de api-container (Bearer, zonder Origin).
api_lib='
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
BASE = "http://127.0.0.1:8000/api/v1/securities"
HEADERS = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
def call(method, path, payload=None, timeout=30):
    headers = dict(HEADERS)
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as answer:
            return answer.status, json.load(answer)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)
'

# argv: ISIN. Drukt af of een effect met deze ISIN al bestaat.
exists_code=$api_lib'
status, securities = call("GET", "")
print("STATUS", status)
print("BESTAAND", sum(1 for s in securities if s.get("isin") == sys.argv[1]))
'

# argv: JSON van het effect, LEI. Maakt het effect, zoekt de rapportage-identiteit bij het
# register en bevestigt de LEI op de notering, zoals het dossier dat doet.
identity_code=$api_lib'
body, lei = sys.argv[1:3]
status, security = call("POST", "", json.loads(body))
print("AANMAKEN", status)
if status != 201:
    print("MELDING", security.get("detail")); sys.exit(1)
security_id = security["id"]
print("EFFECT", security_id)
query = urllib.parse.urlencode({"q": "Ahold Delhaize"})
status, search = call("GET", "/" + security_id + "/reporting-identity/search?" + query, timeout=60)
print("ZOEKEN", status)
if status != 200:
    print("MELDING", search.get("detail")); sys.exit(1)
match = [c for c in search["candidates"] if c["identifier"]["code"] == lei]
print("KANDIDAAT", lei, "gevonden" if match else "ontbreekt",
    *(c["legal_name"] + " " + c["status"] for c in match))
print("VOORSELECTIE", (search["preselected"] or {}).get("code"))
if not match:
    sys.exit(1)
listing_id = search["preselected_listing_id"] or security["listings"][0]["id"]
status, confirmed = call("POST", "/" + security_id + "/reporting-identity",
    {"listing_id": listing_id, "provider": match[0]["identifier"]["provider"], "code": lei})
print("BEVESTIGEN", status)
if status != 200:
    print("MELDING", confirmed.get("detail")); sys.exit(1)
for listing in confirmed["listings"]:
    for identifier in listing["provider_identifiers"]:
        print("IDENTIFIER", listing["exchange"], listing["symbol"], identifier["provider"], identifier["code"])
'

# argv: effect-ID, URL. Voegt het jaarverslag toe en wacht tot de extractie klaar is.
document_code=$api_lib'
security_id, url = sys.argv[1:3]
path = "/" + security_id + "/documents"
status, document = call("POST", path + "/url", {"url": url, "source_type": "jaarverslag"}, timeout=180)
print("STATUS", status)
if status not in (200, 201):
    print("MELDING", document.get("detail")); sys.exit(1)
print("DOCUMENT", document["id"], document["media_type"])
print("SHA256", document["sha256"])
deadline = time.monotonic() + 300
while True:
    status, documents = call("GET", path)
    extraction = next(d for d in documents if d["id"] == document["id"])["extraction"]
    if extraction["status"] != "bezig" or time.monotonic() > deadline:
        break
    time.sleep(2)
print("EXTRACTIE", extraction["status"], extraction["item_count"])
'

# argv: effect-ID. Eindtoestand die de browserstappen verwachten.
state_code=$api_lib'
security_id = sys.argv[1]
status, snapshots = call("GET", "/" + security_id + "/snapshots")
print("SNAPSHOTS", status, len(snapshots))
status, documents = call("GET", "/" + security_id + "/documents")
print("DOCUMENTEN", status, len(documents))
'

source_commit start

begin "Doelproject: acceptatieomgeving van deze werkboom"
git_dir=$(git rev-parse --path-format=absolute --git-dir)
common_dir=$(git rev-parse --path-format=absolute --git-common-dir)
[ "$git_dir" != "$common_dir" ] || fail "geweigerd: $root is de hoofdmap (daar draait aimm-dev)"
[ -f "$root/.env" ] || fail "geen .env in $root; draai eerst .promptmanager/compose-setup.sh en acceptance-start.sh"
target=$(target_value COMPOSE_PROJECT_NAME)
main_project=$(sed -n 's/^COMPOSE_PROJECT_NAME=//p' "$(dirname "$common_dir")/.env" 2>/dev/null | tail -n 1)
say "Doelproject $target; project van de hoofdmap: ${main_project:-geen}"
[ -n "$target" ] || fail "geen COMPOSE_PROJECT_NAME in .env"
case $target in aimm-dev | aimm-verify-*) fail "geweigerd: $target is geen acceptatieomgeving van een werkboom" ;; esac
[ "$target" != "$main_project" ] || fail "geweigerd: $target is het project van de hoofdmap"
[ "$(target_value AIMM_HOSTNAME)" = "$target.localhost" ] || fail "AIMM_HOSTNAME in .env hoort niet bij $target"
acceptance_url="http://$(target_value AIMM_HOSTNAME):$(target_value AIMM_WEB_PORT)"
[ -n "$(dc ps -q --status running api)" ] || fail "api van $target draait niet; start eerst .promptmanager/acceptance-start.sh $target"
say "Acceptatieomgeving $acceptance_url"

begin "Het effect bestaat nog niet"
run dc exec -T api python -c "$exists_code" "$isin" || fail "lezen exit $rc"
expect "STATUS 200"
expect "BESTAAND 0"

begin "Effect Ahold Delhaize en LEI $lei via de rapportage-identiteit"
run dc exec -T api python -c "$identity_code" "$body" "$lei" || fail "identiteit exit $rc"
security_id=$(sed -n 's/^EFFECT \([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$security_id" ] || fail "geen effect-ID"
expect "KANDIDAAT $lei gevonden"
expect "IDENTIFIER XAMS AD esef $lei"

begin "Import van ESEF-filing $filing uit het openbare register"
run dc exec -T api aimm import esef "$security_id" --filing "$filing" || fail "import exit $rc"
expect "Import esef filing $filing (boekjaar tot 2025-12-28): gepubliceerd"

begin "Boekjaren 2025 en 2024"
must dc exec -T api aimm kalender vastleggen "$security_id" --soort boekjaar --label 2025 \
    --begin 2024-12-30 --einde 2025-12-28 --bron "ESEF filing $filing"
must dc exec -T api aimm kalender vastleggen "$security_id" --soort boekjaar --label 2024 \
    --begin 2024-01-01 --einde 2024-12-29 --bron "ESEF filing $filing"

begin "Jaarverslag vanaf de URL van Ahold Delhaize"
run dc exec -T api python -c "$document_code" "$security_id" "$pdf_url" || fail "document exit $rc"
expect "STATUS 201"
expect "SHA256 $pdf_sha"
expect "EXTRACTIE gereed 111"

begin "Eindtoestand voor de browserstappen 2.2 tot en met 2.8"
run dc exec -T api python -c "$state_code" "$security_id" || fail "lezen exit $rc"
expect "SNAPSHOTS 200 0"
expect "DOCUMENTEN 200 1"

source_commit end
say "INRICHTING GESLAAGD: effect $security_id in $target; ga verder met stap 2.2 in de browser"
say "DOSSIER=$acceptance_url/aandelen/$security_id"
