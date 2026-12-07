#!/bin/sh
# Live-proef van bugfix rekenvaluta-uit-jaarfiling, alleen op aanvraag of bij de acceptatie,
# met de code van deze werkboom; nooit aimm-dev. Geen EODHD en geen modelbeurt: alleen gratis
# ESEF-filings uit filings.xbrl.org.
#
# Novo Nordisk (esef 549300DAQ1CVT6CXN342) rapporteert ook tussentijds in ESEF. Na de
# ESEF-import (een filing die het register met fouten meldt, blijft geweigerd) en een snapshot
# op vandaag eist de proef: de rekenvaluta is DKK met als jaar het label van het laatste
# boekjaar uit de kalender, en geen combinatie heeft de reden "rekenvaluta onbekend". Het log
# vermeldt het periode-einde van de nieuwste ESEF-filing en of die tussentijds is (na het
# laatste boekjaar); dat is geen eis, want het verandert met het register.
# Met --acceptatie (of --keep) blijft de omgeving draaien voor de eigenaar: Novo Nordisk →
# Snapshots.
#
# Gebruik: sh scripts/verify-rekenvaluta-uit-jaarfiling-live.sh [--keep | --acceptatie]
# Log: artifacts/verify-rekenvaluta-uit-jaarfiling-live-<UTC>.log.
set -u
usage() {
    echo 'Gebruik: sh scripts/verify-rekenvaluta-uit-jaarfiling-live.sh [--keep | --acceptatie]' >&2
    exit 2
}
mode=proef
acceptatie=
[ $# -le 1 ] || usage
case ${1:-} in
    "") ;;
    --keep) mode=keep ;;
    --acceptatie) mode=keep; acceptatie=1 ;;
    *) usage ;;
esac
verify_name=verify-rekenvaluta-uit-jaarfiling-live
. "$(dirname "$0")/verify-live-lib.sh"

novo='{"company_name":"Novo Nordisk A/S","name":"Novo Nordisk","isin":"DK0062498333","share_class":"Klasse B","listings":[{"exchange":"XCSE","symbol":"NOVO-B","currency":"DKK","quote_unit":"1","provider_identifiers":[{"provider":"esef","code":"549300DAQ1CVT6CXN342","valid_from":"2020-01-01"}]}]}'

# De API van het dossier, met de sleutel van de API-container. argv[1] is het effect-ID of
# "nieuw" (dan argv[3] de body), argv[2] het commando. Uitvoer per regel, velden met |:
#   effect     "EFFECT|<id>"
#   novo       "BOEKJAAR|<label>|<einde>", "FILING|<nieuwste periode-einde>|<tussentijds ja/nee>",
#              "SNAPSHOT|<id>|<peildatum>|<valuta>|<jaar>|<bron>", "ONBEKEND|<n>";
#              exit 1 bij een afwijking
api_code='
import json, os, sys, urllib.error, urllib.request
from datetime import date
security_id, command, args = sys.argv[1], sys.argv[2], sys.argv[3:]
root = "http://127.0.0.1:8000/api/v1/securities"
base = root + "/" + security_id
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
def call(method, url, body=None):
    request = urllib.request.Request(url, method=method, headers=headers
        | ({} if body is None else {"Content-Type": "application/json"}),
        data=None if body is None else json.dumps(body).encode())
    try:
        with urllib.request.urlopen(request, timeout=300) as answer:
            return answer.status, json.load(answer)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)
def line(*fields):
    print("|".join("-" if f is None else str(f) for f in fields), flush=True)
if command == "effect":
    status, security = call("POST", root, json.loads(args[0]))
    if status not in (200, 201):
        sys.exit("effect niet aangemaakt: HTTP " + str(status))
    line("EFFECT", security["id"])
elif command == "novo":
    status, reports = call("GET", base + "/reports")
    if status != 200 or not reports["imports"]:
        sys.exit("geen ESEF-filings: HTTP " + str(status))
    newest = max(r["report"]["period_end"] for r in reports["imports"])
    status, snapshot = call("POST", base + "/snapshots", {"reference_date": date.today().isoformat()})
    if status not in (200, 201):
        sys.exit("snapshot niet gemaakt: HTTP " + str(status) + " " + json.dumps(snapshot))
    years = {c["period"]["end"]: c["period"]["label"] for c in snapshot["completeness"]
        if c["period"] and c["period"]["kind"] == "boekjaar"}
    if not years:
        sys.exit("geen boekjaar in het snapshot")
    end = max(years)
    line("BOEKJAAR", years[end], end)
    line("FILING", newest, "tussentijds ja" if newest > end else "tussentijds nee")
    currency = snapshot["calculation_currency"] or {}
    line("SNAPSHOT", snapshot["id"], snapshot["reference_date"], currency.get("currency"),
        currency.get("year"), currency.get("source"))
    unknown = [c for c in snapshot["completeness"]
        if any("rekenvaluta onbekend" in r for r in c["reasons"])]
    line("ONBEKEND", len(unknown))
    errors = []
    if currency.get("currency") != "DKK" or currency.get("year") != years[end]:
        errors.append("rekenvaluta " + str(currency.get("currency")) + " boekjaar "
            + str(currency.get("year")) + ", verwacht DKK boekjaar " + years[end])
    if unknown:
        errors.append(str(len(unknown)) + " combinaties met rekenvaluta onbekend")
    if errors:
        sys.exit("; ".join(errors))
'
api() { run dc exec -T api python -c "$api_code" "$@" || fail "API-hulp $2 exit $rc"; }
effect_id() { sed -n 's/^EFFECT|\([0-9a-f-]\{36\}\)$/\1/p' "$out"; }

source_commit start

begin "Project, images, database en API (geen EODHD, geen model)"
live_project
must dc build db api
[ "$mode" != keep ] || must dc build web
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api

begin "Novo Nordisk aanmaken en ESEF-filings importeren (gratis)"
api nieuw effect "$novo"
novo_id=$(effect_id)
[ -n "$novo_id" ] || fail "geen effect-ID voor Novo Nordisk"
# Een filing met fouten volgens het register weigert de import (exit 1); dat is bedoeld en
# telt hier niet. Elke andere mislukte filing laat de proef falen.
if ! run dc run --rm -T api aimm import esef "$novo_id"; then
    [ "$rc" = 1 ] && grep -q 'mislukt' "$out" && ! grep 'mislukt' "$out" | grep -qv 'het register meldt' ||
        fail "import esef Novo Nordisk exit $rc"
    say "Import esef: alleen filings met registerfouten geweigerd"
fi

begin "Novo Nordisk: rekenvaluta DKK uit de jaarfiling"
api "$novo_id" novo
grep -E '^(FILING|BOEKJAAR|SNAPSHOT|ONBEKEND)\|' "$out" | stamp
say "VERMELDING nieuwste ESEF-filing: $(sed -n 's/^FILING|\(.*\)|\(.*\)$/\1, \2/p' "$out")"
say "EIS rekenvaluta DKK met het label van het laatste boekjaar: GESLAAGD"
say "EIS geen combinatie met rekenvaluta onbekend: GESLAAGD"

source_commit end
say "VERIFICATIE GESLAAGD: Novo Nordisk (esef 549300DAQ1CVT6CXN342)"
if [ "$mode" = keep ]; then
    must dc up -d --wait web
    say "Dossier Novo Nordisk: $origin/aandelen/$novo_id (Snapshots)"
    keep_project
fi
