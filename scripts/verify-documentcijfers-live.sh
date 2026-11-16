#!/bin/sh
# Live-proef cijfers uit documenten (documentcijfers), alleen op aanvraag, in een eigen
# wegwerpproject met de code van deze werkboom en het externe volume `aimm-codex` met de
# Codex-login; nooit aimm-dev. Maakt Ahold Delhaize aan met de esef-identifier
# 724500C9GNBV20UYRX36 en de eodhd-identifier AD.AS, importeert ESEF-filing 23719 (gratis) en
# de EODHD-fundamentals (één betaalde data-request), legt de boekjaren 2025 en 2024 vast en
# bevestigt hun kwartalen zoals verify-f2.9-live.sh. Daarna voegt het via de API het
# Q4 2025-rapport van Ahold Delhaize toe vanaf de vaste URL hieronder (brontype
# kwartaalbericht), controleert de SHA-256 en wacht op tekstextractie en figure-run (één
# beurt van de Codex CLI). Het toont en controleert:
# - de geaccepteerde waarden van Meetbare acceptatie 7 met hun pagina; een andere waarde,
#   periode of pagina laat de proef falen;
# - dat underlying_bedrijfsresultaat 2025 bruikbaar is;
# - dat de JSON-uitvoer van de CLI alleen een antwoord, redenering of melding bevat, geen
#   toolaanroep;
# - dat geen sleutel in een log staat.
# Weigert zonder EODHD_API_KEY in de omgeving of zonder het volume aimm-codex. De sleutel gaat
# alleen via de omgeving naar de importcontainer (`-e EODHD_API_KEY`).
#
# Gebruik:
#   sh scripts/verify-documentcijfers-live.sh --login
#       bouwt de image en draait alleen `codex login --device-auth` interactief, met het
#       volume aimm-codex (eenmalig; maakt het volume aan als het ontbreekt)
#   EODHD_API_KEY=… sh scripts/verify-documentcijfers-live.sh [--keep]
#       de proef; met --keep blijft het wegwerpproject draaien en toont het script de URL
#       van het dossier. Ruim daarna op met sh scripts/verify-cleanup.sh --apply --max-age 0.
# Log: artifacts/verify-documentcijfers-live-<UTC>.log.
set -u
mode=proef
case ${1:-} in
    "") ;;
    --keep) mode=keep ;;
    --login) mode=login ;;
    *) echo 'Gebruik: sh scripts/verify-documentcijfers-live.sh [--keep | --login]' >&2; exit 2 ;;
esac
[ $# -le 1 ] || { echo 'Gebruik: sh scripts/verify-documentcijfers-live.sh [--keep | --login]' >&2; exit 2; }
codex_volume=aimm-codex
live_key=${EODHD_API_KEY:-}
if [ "$mode" != login ]; then
    if [ -z "$live_key" ]; then
        echo "Geweigerd: EODHD_API_KEY ontbreekt in de omgeving; er is niets gestart." >&2
        exit 2
    fi
    if ! docker volume inspect "$codex_volume" >/dev/null 2>&1; then
        echo "Geweigerd: het volume $codex_volume ontbreekt; maak eerst de login met" \
            "sh scripts/verify-documentcijfers-live.sh --login." >&2
        exit 2
    fi
fi
verify_name=verify-documentcijfers-live
. "$(dirname "$0")/verify-lib.sh"
# verify-lib.sh wist geërfde variabelen; de sleutel gaat alleen via `-e` naar de import.
EODHD_API_KEY=$live_key
export EODHD_API_KEY
# Het externe loginvolume in plaats van het lege volume van het project (compose.yaml).
AIMM_CODEX_VOLUME=$codex_volume
AIMM_CODEX_EXTERNAL=true
export AIMM_CODEX_VOLUME AIMM_CODEX_EXTERNAL

if [ "$mode" = login ]; then
    source_commit start
    begin "Image bouwen en Codex-login in volume $codex_volume"
    create_project
    docker volume inspect "$codex_volume" >/dev/null 2>&1 ||
        must docker volume create "$codex_volume"
    must dc build api
    say "Volg de aanwijzingen van de CLI; de code en de inlog-URL staan hieronder."
    dc run --rm --no-deps -it -e HOME=/data/codex -e CODEX_HOME=/data/codex api \
        codex login --device-auth || fail "codex login exit $?"
    dc run --rm --no-deps -T -e HOME=/data/codex -e CODEX_HOME=/data/codex api \
        codex login status 2>&1 | stamp
    source_commit end
    say "LOGIN KLAAR: volume $codex_volume"
    exit 0
fi

lei=724500C9GNBV20UYRX36
code=AD.AS
filing=23719
body='{"company_name":"Koninklijke Ahold Delhaize N.V.","name":"Ahold Delhaize","isin":"NL0011794037","share_class":"Gewoon","listings":[{"exchange":"XAMS","symbol":"AD","currency":"EUR","quote_unit":"1","provider_identifiers":[{"provider":"esef","code":"'$lei'","valid_from":"2026-01-01"},{"provider":"eodhd","code":"'$code'","valid_from":"2026-01-01"}]}]}'

report_url=https://www.vfb.be/Media/Default/pdf/aholddelhaizeq42025summaryreport.pdf
report_sha=175a4dce4ebf29a5ad50467077cfa7bab53be47db1d31c6e36f431d93959abbd

# De API van het dossier, met de sleutel van de API-container. argv[1] is het effect-ID.
# Elke uitvoerregel komt uit JSON-velden, met | tussen de velden.
#   kwartalen         bevestigt elk kwartaalvoorstel: "BEVESTIGD|<n met 200>|<n voorstellen>"
#   document <url> <sha256>
#                     voegt de URL toe als kwartaalbericht: "DOCUMENT|<id>" en
#                     "SHA|<sha256 van het document>"; exit 1 als die afwijkt. Wacht daarna
#                     tot extractie en figure-run klaar zijn (hoogstens 30 minuten):
#                     "EXTRACTIE|<status>|<pagina's>" en
#                     "RUN|<status>|<geaccepteerd>|<afgewezen>|<cli-versie>|<model>|<reden>",
#                     "ITEMS|<soorten uitvoer, gesorteerd>" en per afgewezen waarde
#                     "AFGEWEZEN|<begrip>|<periode>|<positie>|<reden>"
#   waarden <document-id>
#                     per actieve automatische waarde van dat document
#                     "WAARDE|<begrip>|<periode>|<waarde>|<valuta>|p. <positie>" en per regel
#                     "REGEL|<begrip>|<periode>|<status>|<ja/nee bruikbaar>"
api_code='
import json, os, sys, time, urllib.error, urllib.request
from decimal import Decimal
security_id, command, args = sys.argv[1], sys.argv[2], sys.argv[3:]
base = "http://127.0.0.1:8000/api/v1/securities/" + security_id
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
def call(method, path, body=None):
    request = urllib.request.Request(base + path, method=method, headers=headers
        | ({} if body is None else {"Content-Type": "application/json"}),
        data=None if body is None else json.dumps(body).encode())
    try:
        with urllib.request.urlopen(request, timeout=180) as answer:
            return answer.status, json.load(answer)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)
def line(*fields):
    print("|".join("-" if f is None else str(f) for f in fields), flush=True)
def plain(value):
    return format(Decimal(value).normalize(), "f")
if command == "kwartalen":
    status, body = call("GET", "/fiscal-calendar")
    proposals = body["quarter_proposals"]
    confirmed = 0
    for proposal in proposals:
        answer, _ = call("POST", "/fiscal-calendar", {"kind": "kwartaal", "label": proposal["label"],
            "start": proposal["start"], "end": proposal["end"]})
        confirmed += answer == 200
    line("BEVESTIGD", confirmed, len(proposals))
elif command == "document":
    url, expected = args
    status, document = call("POST", "/documents/url", {"url": url, "source_type": "kwartaalbericht"})
    if status not in (200, 201):
        sys.exit("document niet toegevoegd: HTTP " + str(status) + " " + json.dumps(document))
    line("DOCUMENT", document["id"])
    line("SHA", document["sha256"])
    if document["sha256"] != expected:
        sys.exit("SHA-256 wijkt af: " + document["sha256"] + ", verwacht " + expected)
    deadline = time.monotonic() + 1800
    while True:
        status, documents = call("GET", "/documents")
        found = next(d for d in documents if d["id"] == document["id"])
        extraction, run = found["extraction"], found["figures"]
        done = extraction is not None and extraction["status"] != "bezig" and (
            extraction["status"] != "gereed" or (run is not None and run["status"] != "bezig"))
        if done or time.monotonic() > deadline:
            break
        time.sleep(10)
    line("EXTRACTIE", extraction and extraction["status"], extraction and extraction["item_count"])
    if run is None:
        sys.exit("geen figure-run")
    line("RUN", run["status"], run["accepted"], run["rejected"], run["cli_version"], run["model"],
        run["reason"])
    line("ITEMS", ",".join(sorted(run["items"])))
    for item in run["rejections"]:
        line("AFGEWEZEN", item["concept"], item["period"], item["position"], item["reason"])
elif command == "waarden":
    (document_id,) = args
    status, body = call("GET", "/confirmation")
    for row in body["rows"]:
        period = row["period"]["label"] if row["period"] else row["on_date"]
        line("REGEL", row["concept"], period, row["status"], "ja" if row["usable"] else "nee")
        for value in row["values"]:
            observation = value["observation"]
            if observation and observation["figure"] and observation["document_id"] == document_id:
                line("WAARDE", observation["concept"], observation["period_label"],
                    plain(observation["value"]), observation["currency"], "p. " + str(observation["position"]))
'
api() { run dc exec -T api python -c "$api_code" "$security_id" "$@" || fail "API-hulp $1 exit $rc"; }

expect_line() { grep -qxF -- "$1" "$out" || fail "verwacht als regel in uitvoer: $1"; }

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
[ "$mode" != keep ] || must dc build web

begin "Database, migratie, API (met volume $codex_volume) en effect $code met esef-identifier $lei"
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api
run dc exec -T api python -c "$create_code" "$body" || fail "effect niet aangemaakt"
security_id=$(sed -n 's/^EFFECT \([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$security_id" ] || fail "geen effect-ID"

begin "Import van ESEF-filing $filing (gratis) en EODHD-fundamentals (één data-request)"
run dc run --rm -T api aimm import esef "$security_id" --filing "$filing" || fail "import esef exit $rc"
run dc run --rm -T -e EODHD_API_KEY api aimm import eodhd "$security_id" --dataset fundamentals ||
    fail "import fundamentals exit $rc"

begin "Kalender: boekjaren 2025 en 2024 vastleggen, kwartaalvoorstellen bevestigen via de API"
run dc exec -T api aimm kalender vastleggen "$security_id" --soort boekjaar --label 2025 \
    --begin 2024-12-30 --einde 2025-12-28 --eodhd 2025-12-31 --bron "ESEF filing $filing" ||
    fail "vastleggen 2025 exit $rc"
run dc exec -T api aimm kalender vastleggen "$security_id" --soort boekjaar --label 2024 \
    --begin 2024-01-01 --einde 2024-12-29 --bron "ESEF filing $filing" ||
    fail "vastleggen 2024 exit $rc"
api kwartalen
expect_line "BEVESTIGD|8|8"

begin "Q4 2025-rapport toevoegen vanaf de vaste URL (kwartaalbericht), extractie en figure-run"
api document "$report_url" "$report_sha"
document_id=$(sed -n 's/^DOCUMENT|\([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$document_id" ] || fail "geen document-ID"
expect_line "SHA|$report_sha"
expect_regex "^EXTRACTIE\|gereed\|36$"
expect_regex "^RUN\|gereed\|[0-9]+\|[0-9]+\|"

begin "De JSON-uitvoer van de CLI bevat geen toolaanroep"
items=$(sed -n 's/^ITEMS|//p' "$out")
[ -n "$items" ] || fail "geen soorten uitvoer van de CLI"
for item in $(printf '%s' "$items" | tr ',' ' '); do
    case $item in
        agent_message | reasoning | error) ;;
        *) fail "toolaanroep of onbekende uitvoer in de CLI-uitvoer: $item" ;;
    esac
done
say "Soorten uitvoer: $items"

begin "Geaccepteerde waarden met hun pagina (Meetbare acceptatie 7)"
api waarden "$document_id"
grep '^WAARDE|' "$out" | stamp
expect_line "WAARDE|underlying_bedrijfsresultaat|2025-Q4|994000000|EUR|p. 6"
expect_line "WAARDE|underlying_bedrijfsresultaat|2025|3734000000|EUR|p. 6"
expect_line "WAARDE|resultaat_voor_belasting|2025-Q4|733000000|EUR|p. 13"
expect_line "WAARDE|operationele_kasstroom|2025-Q4|2701000000|EUR|p. 17"
# Per document, begrip en periode is er hooguit één actieve automatische waarde: een andere
# waarde, periode of pagina laat een van de regels hierboven falen.
expect_regex "^REGEL\|underlying_bedrijfsresultaat\|2025\|[^|]+\|ja$"

begin "Sleutel nergens in log of containerlogs"
dc logs --no-color api db >"$out" 2>&1 || fail_without_logs "containerlogs niet leesbaar"
grep -qF -- "$EODHD_API_KEY" "$out" && fail_without_logs "de sleutel staat in een containerlog"
grep -qF -- "$EODHD_API_KEY" "$log" && fail_without_logs "de sleutel staat in het verify-log"
say "Sleutel niet gevonden"

source_commit end
say "VERIFICATIE GESLAAGD: cijfers uit het Q4 2025-rapport van Ahold Delhaize (SHA-256 $report_sha) met de Codex CLI, zonder toolaanroep"
if [ "$mode" = keep ]; then
    must dc up -d --wait web
    # Het project blijft staan: cleanup ruimt alleen op wat `owned` is.
    owned=
    say "Wegwerpproject $project blijft draaien. Dossier: $origin/aandelen/$security_id#documenten"
    say "Opruimen: sh scripts/verify-cleanup.sh --apply --max-age 0"
fi
