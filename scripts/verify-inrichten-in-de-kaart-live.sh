#!/bin/sh
# Proef inrichten in de kaart (spec 43) met echte bronnen: EODHD op abonnement, GLEIF en het
# ESEF-register. Start vanuit de runworktree met
# sh scripts/verify-inrichten-in-de-kaart-live.sh [--keep | --acceptatie].
# Start een lege database met API (EODHD-sleutel) en web, maakt via de API het aandeel ASML
# Holding N.V. aan (ISIN NL0010273215, notering XAMS ASML in EUR, EODHD ASML.AS geldig vanaf
# vandaag) en zoekt via de API één keer bij het register op "ASML Holding N.V.". Eist als
# preselected de LEI 724500Y6DUVHQD6OXN27 met een voorgeselecteerde notering. Er wordt niets
# bevestigd: de eigenaar opent het dossier en richt het in vanuit de kaart Inrichten. Het log
# noemt de uitkomst en het adres van het dossier.
set -eu
acceptatie=
case "${1:-}" in
    "") mode=run ;;
    --keep) mode=keep; shift ;;
    --acceptatie) mode=keep; acceptatie=1; shift ;;
    *) exit 2 ;;
esac
[ "$#" -eq 0 ] || exit 2
# De acceptatiehook geeft de sleutel via de omgeving; anders komt hij uit de worktree-.env.
worktree_env=$(dirname "$0")/../.env
eodhd_key=${EODHD_API_KEY:-$(sed -n 's/^EODHD_API_KEY=//p' "$worktree_env" 2>/dev/null | tail -n 1)}
[ -n "$eodhd_key" ] || { echo "EODHD_API_KEY ontbreekt (omgeving of worktree-.env)." >&2; exit 2; }
verify_name=verify-inrichten-in-de-kaart-live
. "$(dirname "$0")/verify-live-lib.sh"
EODHD_API_KEY=$eodhd_key
export EODHD_API_KEY

lei=724500Y6DUVHQD6OXN27

# Maakt ASML aan en zoekt één keer bij het register; drukt het effect, de voorselectie en de
# voorgeselecteerde notering af. Bevestigt niets.
proef_code='
import json, os, sys, urllib.parse, urllib.request
from datetime import date
base = "http://127.0.0.1:8000/api/v1/securities"
auth = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
body = {"company_name": "ASML Holding N.V.", "name": "ASML", "isin": "NL0010273215",
    "share_class": "Gewoon", "listings": [{"exchange": "XAMS", "symbol": "ASML", "currency": "EUR",
    "quote_unit": "1", "provider_identifiers": [{"provider": "eodhd", "code": "ASML.AS",
    "valid_from": date.today().isoformat()}]}]}
request = urllib.request.Request(base, data=json.dumps(body).encode(), method="POST",
    headers={**auth, "Content-Type": "application/json"})
with urllib.request.urlopen(request, timeout=30) as answer:
    security = json.load(answer)
print("EFFECT", security["id"])
url = base + "/" + security["id"] + "/reporting-identity/search?" + urllib.parse.urlencode({"q": "ASML Holding N.V."})
with urllib.request.urlopen(urllib.request.Request(url, headers=auth), timeout=120) as answer:
    result = json.load(answer)
preselected = result["preselected"] or {}
listing = result["preselected_listing_id"]
names = {c["identifier"]["code"]: c["legal_name"] for c in result["candidates"]}
print("KANDIDATEN", len(result["candidates"]))
print("VOORSELECTIE", preselected.get("provider"), preselected.get("code"), names.get(preselected.get("code"), ""))
print("NOTERING", "ja" if listing == security["listings"][0]["id"] else "nee")
for notice in result["notices"]:
    print("MELDING", notice)
'

source_commit start
begin "Lege database met API (EODHD-sleutel) en web"
live_project
must dc build db api web
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api
must dc up -d --wait --no-deps web

begin "ASML aanmaken en één keer zoeken bij het register op \"ASML Holding N.V.\""
must dc exec -T api python -c "$proef_code"
security_id=$(sed -n 's/^EFFECT //p' "$out" | tail -n 1)
[ -n "$security_id" ] || fail "geen effect aangemaakt"
grep -q "^VOORSELECTIE esef $lei " "$out" || fail "niet voorgeselecteerd: esef $lei"
expect "NOTERING ja"
say "EIS voorselectie esef $lei met notering XAMS ASML: GESLAAGD"
grep -qF -- "$EODHD_API_KEY" "$log" && fail "de sleutel staat in het verify-log"

say "DOSSIER: $origin/aandelen/$security_id (Inrichten: Zoeken bij het register, Bevestigen)"
say "CONTROLE EIGENAAR: na Bevestigen loopt de import in stap 2; daarna staat stap 3 Waarden bevestigen op nu (badge nu), niet Snapshot maken"
if [ "$mode" = keep ]; then
    keep_project
fi
source_commit end
say "VERIFICATIE GESLAAGD"
