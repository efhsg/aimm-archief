#!/bin/sh
# Gerichte live-proef van de nazorg van rapporten zoeken (rapporten-zoeken-nazorg), alleen op
# aanvraag, in een eigen wegwerpproject met de code van deze werkboom; nooit aimm-dev. Eén echte
# zoekrun met Codex (extern volume `aimm-codex`, de device-login), zonder EODHD: het project krijgt
# geen EODHD-sleutel en ook geen Claude-token. De financiële controles staan los hiervan in
# scripts/verify-rapporten-zoeken-live.sh.
#
# 1. Maakt Ahold Delhaize aan (esef 724500C9GNBV20UYRX36), importeert ESEF-filing 23719 (gratis),
#    legt boekjaar 2025 vast en bevestigt zijn kwartalen.
# 2. Start "Rapporten zoeken" via de API en leest de laatste zoekrun elke halve seconde tot hij
#    niet meer `bezig` is (hoogstens een uur). Elke verandering komt als
#    "STAND|<status>|<kandidaten>|<wacht>|<started_at>" in het log. Controleert de gegevens
#    achter de voortgang in Documenten:
#    - zoekfase: `bezig` zonder kandidaten, met `started_at` (basis van de meelopende tijd);
#    - ophaalfase: `bezig` met kandidaten, waarvan ten minste één op `wacht` (balk en "wacht…");
#    - `started_at` blijft gelijk en het aantal verwerkte kandidaten daalt nooit;
#    - einde: `gereed`, ten minste één kandidaat en geen kandidaat meer op `wacht`.
# 3. Met --keep: start nog een zoekrun en herstart de API (uitval). Die zoekrun blijft `bezig`,
#    zodat het dossier "Opnieuw zoeken" met de bevestigingsvraag toont. Controleert dat web het
#    dossier serveert en dat het bewaarde env-bestand AIMM_API_KEY bevat; toont de dossier-URL en
#    het pad van het env-bestand, en laat het project draaien.
#
# Gebruik:
#   sh scripts/verify-rapporten-zoeken-nazorg-live.sh [--keep | --acceptatie]
#       Ruim na --keep op met sh scripts/verify-cleanup.sh --apply --max-age 0.
# Log: artifacts/verify-rapporten-zoeken-nazorg-live-<UTC>.log.
set -u
mode=proef
acceptatie=
[ $# -le 1 ] || { echo 'Gebruik: sh scripts/verify-rapporten-zoeken-nazorg-live.sh [--keep | --acceptatie]' >&2; exit 2; }
case ${1:-} in
    "") ;;
    --keep) mode=keep ;;
    --acceptatie) mode=keep; acceptatie=1 ;;
    *) echo 'Gebruik: sh scripts/verify-rapporten-zoeken-nazorg-live.sh [--keep | --acceptatie]' >&2; exit 2 ;;
esac
codex_volume=aimm-codex
if ! docker volume inspect "$codex_volume" >/dev/null 2>&1; then
    echo "Geweigerd: het volume $codex_volume ontbreekt; maak eerst de login met" \
        "sh scripts/verify-documentcijfers-live.sh --login." >&2
    exit 2
fi
verify_name=verify-rapporten-zoeken-nazorg-live
. "$(dirname "$0")/verify-live-lib.sh"
# verify-lib.sh wist de EODHD-variabelen; ook het Claude-token gaat niet naar het project.
unset CLAUDE_CODE_OAUTH_TOKEN AIMM_CLAUDE_MODEL AIMM_CODEX_VERSION AIMM_CLAUDE_VERSION
AIMM_CODEX_VOLUME=$codex_volume
AIMM_CODEX_EXTERNAL=true
AIMM_AI_PROVIDER=codex
export AIMM_CODEX_VOLUME AIMM_CODEX_EXTERNAL AIMM_AI_PROVIDER

codex_env="env -i PATH=/usr/local/bin:/usr/bin:/bin HOME=/data/codex CODEX_HOME=/data/codex"
lei=724500C9GNBV20UYRX36
filing=23719
body='{"company_name":"Koninklijke Ahold Delhaize N.V.","name":"Ahold Delhaize","isin":"NL0011794037","share_class":"Gewoon","listings":[{"exchange":"XAMS","symbol":"AD","currency":"EUR","quote_unit":"1","provider_identifiers":[{"provider":"esef","code":"'$lei'","valid_from":"2026-01-01"}]}]}'

# De API van het dossier, met de sleutel van de API-container. argv[1] is het effect-ID of
# "nieuw" (dan argv[3] de body), argv[2] het commando. Uitvoer per regel, velden met |:
#   effect     "EFFECT|<id>"
#   kwartalen  bevestigt elk kwartaalvoorstel: "BEVESTIGD|<n met 200>|<n voorstellen>"
#   volgen     start een zoekrun en leest de laatste zoekrun tot hij niet meer `bezig` is:
#              per verandering "STAND|<status>|<kandidaten>|<wacht>|<started_at>", per
#              afwijking "AFWIJKING|<reden>", dan "ZOEKRUN|<status>|<provider>|<cli-versie>|
#              <model>|<reden>", "GEVRAAGD|<perioden>" en per kandidaat
#              "KANDIDAAT|<periode>|<uitkomst>|<url>|<reden>"
#   starten    start een zoekrun zonder te wachten: "GESTART|<status>|<zoekrun-id>"
#   laatste    "LAATSTE|<status>|<zoekrun-id>"
api_code='
import json, os, sys, time, urllib.error, urllib.request
security_id, command = sys.argv[1], sys.argv[2]
root = "http://127.0.0.1:8000/api/v1/securities"
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
def call(method, path, body=None):
    request = urllib.request.Request(root + path, method=method, headers=headers
        | ({} if body is None else {"Content-Type": "application/json"}),
        data=None if body is None else json.dumps(body).encode())
    try:
        with urllib.request.urlopen(request, timeout=60) as answer:
            return answer.status, json.load(answer)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)
def line(*fields):
    print("|".join("-" if f is None else str(f) for f in fields), flush=True)
def start():
    status, search = call("POST", "/" + security_id + "/report-searches")
    if status != 202:
        sys.exit("zoeken niet gestart: HTTP " + str(status) + " " + json.dumps(search))
    return search
if command == "effect":
    status, body = call("POST", "", json.loads(sys.argv[3]))
    line("EFFECT", body["id"] if status == 201 else "-")
elif command == "kwartalen":
    _, body = call("GET", "/" + security_id + "/fiscal-calendar")
    proposals = body["quarter_proposals"]
    confirmed = sum(call("POST", "/" + security_id + "/fiscal-calendar", {"kind": "kwartaal",
        "label": p["label"], "start": p["start"], "end": p["end"]})[0] == 200 for p in proposals)
    line("BEVESTIGD", confirmed, len(proposals))
elif command == "volgen":
    run_id = start()["id"]
    deadline = time.monotonic() + 3600
    last, started, done = None, None, 0
    while True:
        status, search = call("GET", "/" + security_id + "/report-searches/latest")
        if status != 200 or search["id"] != run_id:
            line("AFWIJKING", "laatste zoekrun onleesbaar of een andere: HTTP " + str(status))
            break
        outcomes = [c["outcome"] for c in search["candidates"]]
        waiting = outcomes.count("wacht")
        state = (search["status"], len(outcomes), waiting, search["started_at"])
        if state != last:
            line("STAND", *state)
            last = state
        if started not in (None, search["started_at"]):
            line("AFWIJKING", "started_at veranderde")
        started = search["started_at"]
        if len(outcomes) - waiting < done:
            line("AFWIJKING", "verwerkte kandidaten daalden")
        done = len(outcomes) - waiting
        if search["status"] != "bezig" or time.monotonic() > deadline:
            break
        time.sleep(0.5)
    line("ZOEKRUN", search["status"], search["provider"], search["cli_version"], search["model"],
        search["reason"])
    line("GEVRAAGD", ",".join(p["label"] for p in search["periods"]))
    for c in search["candidates"]:
        line("KANDIDAAT", c["period"], c["outcome"], c["url"], c["reason"])
elif command == "starten":
    search = start()
    line("GESTART", search["status"], search["id"])
elif command == "laatste":
    _, search = call("GET", "/" + security_id + "/report-searches/latest")
    line("LAATSTE", search["status"], search["id"])
'
api() { run dc exec -T api python -c "$api_code" "$@" || fail "API-hulp $2 exit $rc"; }

expect_line() { grep -qxF -- "$1" "$out" || fail "verwacht als regel in uitvoer: $1"; }

source_commit start

begin "Wegwerpproject en images"
live_project
must dc build db api
[ "$mode" != keep ] || must dc build web

begin "Codex-login met de image van deze werkboom"
run dc run --rm --no-deps -T api $codex_env codex login status || fail "Codex-login ongeldig: codex login status exit $rc"
grep -qF 'Logged in using ChatGPT' "$out" || fail "Codex-login ongeldig: verwacht 'Logged in using ChatGPT'"

begin "Database, migratie, API zonder EODHD-sleutel en effect met esef-identifier $lei"
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api
run dc exec -T api sh -c 'test -z "${EODHD_API_KEY:-}${CLAUDE_CODE_OAUTH_TOKEN:-}"' ||
    fail "de API heeft een EODHD-sleutel of Claude-token"
say "API zonder EODHD-sleutel en zonder Claude-token: geen betaalde EODHD-request mogelijk"
api nieuw effect "$body"
security_id=$(sed -n 's/^EFFECT|\([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$security_id" ] || fail "geen effect-ID"

begin "Import van ESEF-filing $filing (gratis); boekjaar 2025 en zijn kwartalen"
run dc run --rm -T api aimm import esef "$security_id" --filing "$filing" || fail "import esef exit $rc"
run dc exec -T api aimm kalender vastleggen "$security_id" --soort boekjaar --label 2025 \
    --begin 2024-12-30 --einde 2025-12-28 --bron "ESEF filing $filing" ||
    fail "vastleggen 2025 exit $rc"
api "$security_id" kwartalen
expect_line "BEVESTIGD|4|4"

begin "Echte zoekrun met Codex, gevolgd tot het einde"
api "$security_id" volgen
grep -E '^(STAND|AFWIJKING|ZOEKRUN|GEVRAAGD|KANDIDAAT)\|' "$out" | stamp
if grep -q '^AFWIJKING|' "$out"; then fail "afwijking in het verloop: $(grep '^AFWIJKING|' "$out" | head -n 1)"; fi
expect_regex '^STAND\|bezig\|0\|0\|[0-9]{4}-'
say "Zoekfase waargenomen: bezig zonder kandidaten, met started_at"
expect_regex '^STAND\|bezig\|[1-9][0-9]*\|[1-9][0-9]*\|'
say "Ophaalfase waargenomen: bezig met kandidaten op wacht"
expect_regex '^ZOEKRUN\|gereed\|codex\|[^|-][^|]*\|[^|-][^|]*\|-$'
expect_regex '^KANDIDAAT\|'
if grep -qE '^KANDIDAAT\|[^|]*\|wacht\|' "$out"; then fail "kandidaat op wacht na het einde"; fi
if grep -E '^KANDIDAAT\|' "$out" | grep -qvE '^KANDIDAAT\|[^|]*\|(toegevoegd|al aanwezig|overgeslagen|grens bereikt)\|'; then
    fail "kandidaat zonder geldige uitkomst"
fi
say "Einde: gereed, elke kandidaat met een uitkomst, geen kandidaat op wacht"

source_commit end
say "VERIFICATIE GESLAAGD: voortgang van een echte zoekrun (zoekfase, ophaalfase, einde)"
if [ "$mode" = keep ]; then
    begin "Lopende zoekrun voor de eigenaarstest: starten en de API herstarten (uitval)"
    api "$security_id" starten
    running_id=$(sed -n 's/^GESTART|bezig|\([0-9a-f-]\{36\}\)$/\1/p' "$out")
    [ -n "$running_id" ] || fail "nieuwe zoekrun niet bezig: $(cat "$out")"
    must dc restart api
    must dc up -d --wait api web
    api "$security_id" laatste
    expect_line "LAATSTE|bezig|$running_id"
    say "Zoekrun $running_id blijft bezig; het dossier toont \"Opnieuw zoeken\""
    run dc exec -T web node -e "fetch('http://127.0.0.1:3000/aandelen/$security_id').then((r) => process.exit(r.status < 500 ? 0 : 1), () => process.exit(1))" ||
        fail "web serveert het dossier niet"
    grep -q '^AIMM_API_KEY=..*' "$env_file" || fail "env-bestand zonder AIMM_API_KEY"
    say "Web serveert het dossier; env-bestand $env_file bevat AIMM_API_KEY"
    say "Wegwerpproject $project blijft draaien. Dossier: $origin/aandelen/$security_id#documenten"
    say "Bereikbaar met een browser op de host van de Docker-daemon (127.0.0.1:$port, zoals aimm-dev)"
    keep_project
fi
