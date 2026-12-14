#!/bin/sh
# Live-proef van bugfix html-tabelcijfers, alleen op aanvraag of bij de acceptatie, met de
# code van deze werkboom; nooit aimm-dev. Geen EODHD; Claude leest met
# CLAUDE_CODE_OAUTH_TOKEN uit de omgeving (het token gaat alleen naar de dienst api).
#
# Stopt met exit 2 en een reden als CLAUDE_CODE_OAUTH_TOKEN ontbreekt of de api geen
# niet-lege AIMM_CONTACT krijgt (met --acceptatie uit de .env van de worktree). Het script
# zet geen van beide waarden in de uitvoer.
#
# 1. Maakt ASML aan met ESEF-identifier 724500Y6DUVHQD6OXN27 en importeert ESEF-filing 17166
#    (gratis, boekjaren 2022 tot en met 2024).
# 2. Voegt via de URL-route de 20-F 2022 van sec.gov toe als jaarverslag en wacht op de
#    figure-run. Eis: de run eindigt `gereed` met minstens één aangenomen waarde. Staat
#    leaseverplichtingen 31-12-2022 erbij, dan is die 199,1 mln EUR (tolerantie 0,5%). Het log
#    noemt elke aangenomen waarde met begrip, periode en positie.
# Met --acceptatie (of --keep) blijft de omgeving draaien voor de eigenaar: ASML → Bevestiging.
#
# Gebruik:
#   CLAUDE_CODE_OAUTH_TOKEN=… [AIMM_CONTACT=…] sh scripts/verify-html-tabelcijfers-live.sh
#       [--keep | --acceptatie]
# Log: artifacts/verify-html-tabelcijfers-live-<UTC>.log.
set -u
usage() {
    echo 'Gebruik: sh scripts/verify-html-tabelcijfers-live.sh [--keep | --acceptatie]' >&2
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
. "$(dirname "$0")/live-sleutel.sh"
live_token=${CLAUDE_CODE_OAUTH_TOKEN:-$(live_sleutel CLAUDE_CODE_OAUTH_TOKEN)}
if [ -z "$live_token" ]; then
    echo "Geweigerd: CLAUDE_CODE_OAUTH_TOKEN ontbreekt in de omgeving; er is niets gestart." >&2
    exit 2
fi
verify_name=verify-html-tabelcijfers-live
. "$(dirname "$0")/verify-live-lib.sh"
# verify-lib.sh wist de EODHD-variabelen: deze proef haalt niets bij EODHD.
CLAUDE_CODE_OAUTH_TOKEN=$live_token
AIMM_AI_PROVIDER=claude
export CLAUDE_CODE_OAUTH_TOKEN AIMM_AI_PROVIDER
unset AIMM_CLAUDE_MODEL AIMM_CODEX_VERSION AIMM_CLAUDE_VERSION AIMM_CODEX_VOLUME AIMM_CODEX_EXTERNAL

lei=724500Y6DUVHQD6OXN27
filing=17166
body='{"company_name":"ASML Holding N.V.","name":"ASML","isin":"NL0010273215","share_class":"Gewoon","listings":[{"exchange":"XAMS","symbol":"ASML","currency":"EUR","quote_unit":"1","provider_identifiers":[{"provider":"esef","code":"'$lei'","valid_from":"2020-01-01"}]}]}'
url=https://www.sec.gov/Archives/edgar/data/937966/000093796623000014/asml-20221231.htm

# De API van het dossier, met de sleutel van de API-container. argv[1] is het effect-ID of
# "nieuw" (dan argv[3] de body), argv[2] het commando. Uitvoer per regel, velden met |:
#   effect             "EFFECT|<id>"
#   document <url>     voegt de URL toe als jaarverslag: "DOCUMENT|<id>"; wacht tot extractie en
#                      figure-run klaar zijn (hoogstens twee uur): "EXTRACTIE|<status>|<passages>",
#                      "RUN|<id>|<status>|<aangenomen>|<afgewezen>|<reden>" en per afwijzing
#                      "AFGEWEZEN|<begrip>|<periode>|<positie>|<reden>"
#   waarden <doc-id>   per aangenomen waarde uit dat document
#                      "WAARDE|<begrip>|<periode>|<waarde>|<valuta>|p. <positie>"; exit 1 als
#                      leaseverplichtingen 31-12-2022 meer dan 0,5% van 199,1 mln EUR afwijkt
api_code='
import json, os, sys, time, urllib.error, urllib.request
from decimal import Decimal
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
def plain(value):
    return format(Decimal(value).normalize(), "f")
if command == "effect":
    status, security = call("POST", root, json.loads(args[0]))
    if status not in (200, 201):
        sys.exit("effect niet aangemaakt: HTTP " + str(status))
    line("EFFECT", security["id"])
elif command == "document":
    (url,) = args
    status, document = call("POST", base + "/documents/url", {"url": url, "source_type": "jaarverslag"})
    if status not in (200, 201):
        sys.exit("document niet toegevoegd: HTTP " + str(status) + " " + json.dumps(document))
    line("DOCUMENT", document["id"])
    deadline = time.monotonic() + 7200
    while True:
        status, documents = call("GET", base + "/documents")
        found = next(d for d in documents if d["id"] == document["id"])
        extraction, run = found["extraction"], found["figures"]
        done = extraction is not None and extraction["status"] != "bezig" and (
            extraction["status"] != "gereed" or (run is not None and run["status"] != "bezig"))
        if done or time.monotonic() > deadline:
            break
        time.sleep(15)
    line("EXTRACTIE", extraction and extraction["status"], extraction and extraction["item_count"])
    if run is None:
        sys.exit("geen figure-run")
    line("RUN", run["id"], run["status"], run["accepted"], run["rejected"], run["reason"])
    for item in run["rejections"]:
        line("AFGEWEZEN", item["concept"], item["period"], item["position"], item["reason"])
elif command == "waarden":
    (document_id,) = args
    status, body = call("GET", base + "/confirmation")
    if status != 200:
        sys.exit("bevestiging niet te lezen: HTTP " + str(status))
    failed = []
    for row in body["rows"]:
        when = row["period"]["label"] if row["period"] else row["on_date"]
        for value in row["values"]:
            observation = value["observation"]
            if not (observation and observation["document_id"] == document_id
                    and observation["figure"] and observation["withdrawn_at"] is None):
                continue
            line("WAARDE", row["concept"], when, plain(observation["value"]),
                observation["currency"], "p. " + str(observation["position"]))
            if row["concept"] == "leaseverplichtingen" and when == "2022-12-31":
                expected = Decimal("199.1") * 1000000
                deviation = abs(Decimal(observation["value"]) - expected) / expected
                if observation["currency"] != "EUR" or deviation > Decimal("0.005"):
                    failed.append("leaseverplichtingen 2022-12-31: " + plain(observation["value"])
                        + " " + str(observation["currency"]) + ", verwacht 199,1 mln EUR")
    if failed:
        sys.exit("; ".join(failed))
'
api() { run dc exec -T api python -c "$api_code" "$@" || fail "API-hulp $2 exit $rc"; }

source_commit start

begin "Project, images, database en API (Claude leest, geen EODHD)"
live_project
must dc build db api
[ "$mode" != keep ] || must dc build web
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api

begin "De api krijgt een niet-lege AIMM_CONTACT"
# Alleen de exitstatus; de waarde blijft in de container.
if ! dc exec -T api sh -c 'test -n "${AIMM_CONTACT:-}"' >/dev/null 2>&1; then
    failure="AFWIJKING in stap $step: AIMM_CONTACT ontbreekt"
    say "$failure"
    exit 2
fi
say "AIMM_CONTACT is gezet"

begin "ASML aanmaken (esef $lei) en ESEF-filing $filing importeren (gratis)"
api nieuw effect "$body"
security_id=$(sed -n 's/^EFFECT|\([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$security_id" ] || fail "geen effect-ID"
run dc run --rm -T api aimm import esef "$security_id" --filing "$filing" || fail "import esef exit $rc"

begin "20-F 2022 van sec.gov via de URL-route: figure-run gereed met een aangenomen waarde"
api "$security_id" document "$url"
grep -E '^(EXTRACTIE|RUN|AFGEWEZEN)\|' "$out" | stamp
expect_regex '^EXTRACTIE\|gereed\|[0-9]+$'
expect_regex '^RUN\|[0-9a-f-]{36}\|gereed\|[1-9][0-9]*\|[0-9]+\|-$'
document_id=$(sed -n 's/^DOCUMENT|\([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$document_id" ] || fail "geen document-ID"

begin "Aangenomen waarden uit de 20-F 2022 (leaseverplichtingen 31-12-2022: 199,1 mln EUR)"
api "$security_id" waarden "$document_id"
grep '^WAARDE|' "$out" | stamp
grep -q '^WAARDE|' "$out" || fail "geen aangenomen waarde in Bevestiging"

begin "Token nergens in log of containerlogs"
dc logs --no-color api db >"$out" 2>&1 || fail_without_logs "containerlogs niet leesbaar"
grep -qF -- "$CLAUDE_CODE_OAUTH_TOKEN" "$out" && fail_without_logs "het token staat in een containerlog"
grep -qF -- "$CLAUDE_CODE_OAUTH_TOKEN" "$log" && fail_without_logs "het token staat in het verify-log"
say "Token niet gevonden"

source_commit end
say "VERIFICATIE GESLAAGD: ASML uit ESEF-filing $filing en de 20-F 2022 van sec.gov met aangenomen tabelcijfers"
if [ "$mode" = keep ]; then
    must dc up -d --wait web
    say "Dossier: $origin/aandelen/$security_id (Bevestiging)"
    keep_project
fi
