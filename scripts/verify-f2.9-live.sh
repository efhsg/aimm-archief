#!/bin/sh
# Live-proef F2.9 met bronregel esef-leidend-4 op echte data, alleen op aanvraag, in een
# eigen wegwerpproject met de code van deze werkboom; nooit aimm-dev. Maakt Ahold Delhaize
# aan met de esef-identifier 724500C9GNBV20UYRX36 en de eodhd-identifier AD.AS op één
# notering, importeert ESEF-filing 23719 (openbaar register, gratis) en de
# EODHD-fundamentals (één betaalde data-request), legt de boekjaren 2025 en 2024 vast en
# bevestigt via de API hun voorgestelde kwartalen. Daarna, alles als JSON van de API:
# - de bronregel: ESEF telt automatisch en een afwijkende EODHD-waarde is informatief; een
#   EODHD-jaarwaarde zonder ESEF telt automatisch (esef-leidend-2); EODHD-kwartalen van
#   netto-omzet tellen via de jaarsom, die van de operationele kasstroom 2025 niet
#   (esef-leidend-3); betaald dividend zonder Q1 en Q4 telt met afgeleide nullen
#   (esef-leidend-4); de rekencontrole per boekjaar slaagt; afschrijvingen en netto inkoop
#   eigen aandelen 2025 uit ESEF zijn het jaaranker voor hun EODHD-kwartalen en
#   minderheidsbelangen 2025 komt uit ESEF (esef-toelichtingen);
# - een eerste snapshot met die waarden;
# - een documentafwijking: het officiële jaarverslag (gratis, SHA-256 gecontroleerd), een
#   waarneming van 2895000001 EUR voor resultaat vóór belasting 2025 als correctie op ESEF
#   (conflict, niet bruikbaar), een gebonden keuze (een andere dan de getoonde waarde
#   geweigerd, zonder opslag) en een snapshot met die keuze;
# - een gratis herimport van ESEF met hetzelfde snapshot-ID;
# - het intrekken van keuze en waarneming: ESEF telt weer automatisch en het snapshot met
#   de keuze is byte voor byte ongewijzigd;
# - een keuze bij een leidende ESEF-waarde wordt geweigerd, zonder opslag;
# - de sleutel staat in geen log.
# Weigert zonder EODHD_API_KEY in de omgeving. De sleutel gaat alleen via de omgeving naar
# de importcontainer (`-e EODHD_API_KEY`), nooit op een opdrachtregel, in het log of in
# artifacts/. Hebben ESEF of EODHD hun waarden gewijzigd, dan faalt de proef met de
# afwijkende regel in het log.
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

pdf_url=https://media.aholddelhaize.com/media/xiknotj4/financial-statements-and-sustainability-notes.pdf
pdf_sha=b4f2e280c883925ef8f6650f40832d53bb51363a495fcc40198ffe5d90fdae91
pdf_name=financial-statements-and-sustainability-notes.pdf

# De API van het dossier, met de sleutel van de API-container. argv[1] is het effect-ID.
# Elke uitvoerregel komt uit JSON-velden, met | tussen de velden.
#   post <pad> <json>        POST onder het effect: "HTTP|<status>" en "ID|<id of ->"
#   regels                   GET /confirmation: "REGEL|<begrip>|<periode>|<status>|<ja/nee
#                            bruikbaar>", "CONTROLE|<filing>|<begin>|<einde>|<uitkomst>",
#                            "KEUZES|<n>" (actueel en geschiedenis) en "WAARNEMINGEN|<n>"
#   kies <begrip> <periode> <waarde> <reden>
#                            POST /choices met oorsprong en bronpad van de documentwaarde uit
#                            GET /confirmation en de gegeven waarde; uitvoer als post
#   kwartalen                bevestigt elk kwartaalvoorstel uit GET /fiscal-calendar via POST
#                            /fiscal-calendar: "BEVESTIGD|<n met 200>|<n voorstellen>" en
#                            "RESTEREND|<n>"
#   snapshot <id>            GET /snapshots/<id>: "HTTP|<status>", "SHA|<sha256 van het
#                            antwoord>" en per waarde "WAARDE|<begrip>|<periode>|<waarde>|
#                            <herkomst>|<bronnen>|<reden of ->"
api_code='
import hashlib, json, os, sys, urllib.error, urllib.request
from decimal import Decimal
security_id, command, args = sys.argv[1], sys.argv[2], sys.argv[3:]
base = "http://127.0.0.1:8000/api/v1/securities/" + security_id
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
def call(method, path, body=None):
    request = urllib.request.Request(base + path, method=method, headers=headers
        | ({} if body is None else {"Content-Type": "application/json"}),
        data=None if body is None else json.dumps(body).encode())
    try:
        with urllib.request.urlopen(request, timeout=30) as answer:
            return answer.status, json.load(answer)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)
def line(*fields):
    print("|".join(str(f) for f in fields))
def posted(status, body):
    line("HTTP", status)
    line("ID", body.get("id", "-") if isinstance(body, dict) else "-")
def plain(value):
    return format(Decimal(value).normalize(), "f")
def where(row):
    return row["period"]["label"] if row["period"] else row["on_date"]
if command == "post":
    posted(*call("POST", args[0], json.loads(args[1])))
elif command == "regels":
    status, body = call("GET", "/confirmation")
    line("HTTP", status)
    for row in body["rows"]:
        line("REGEL", row["concept"], where(row), row["status"], "ja" if row["usable"] else "nee")
    for check in body["checks"]:
        line("CONTROLE", check["report_id"], check["start"], check["end"], check["outcome"])
    line("KEUZES", sum((r["current_choice"] is not None) + len(r["history"]) for r in body["rows"]))
    line("WAARNEMINGEN", sum(len(r["withdrawn"]) + sum(v["observation"] is not None for v in r["values"])
        for r in body["rows"]))
elif command == "kies":
    concept, period, value, reason = args
    status, body = call("GET", "/confirmation")
    row = next(r for r in body["rows"] if r["concept"] == concept and r["period_label"] == period)
    document = next(v for v in row["values"] if v["source"] == "document")
    posted(*call("POST", "/choices", {"concept": concept, "period": period, "source": "document",
        "reason": reason, "origin": document["origin"], "source_path": document["source_path"],
        "value": value}))
elif command == "kwartalen":
    status, body = call("GET", "/fiscal-calendar")
    proposals = body["quarter_proposals"]
    confirmed = 0
    for proposal in proposals:
        answer, _ = call("POST", "/fiscal-calendar", {"kind": "kwartaal", "label": proposal["label"],
            "start": proposal["start"], "end": proposal["end"]})
        line("KWARTAAL", proposal["label"], proposal["start"], proposal["end"], answer)
        confirmed += answer == 200
    line("BEVESTIGD", confirmed, len(proposals))
    status, body = call("GET", "/fiscal-calendar")
    line("RESTEREND", len(body["quarter_proposals"]))
elif command == "snapshot":
    status, body = call("GET", "/snapshots/" + args[0])
    line("HTTP", status)
    line("SHA", hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest())
    for value in body.get("values", []):
        line("WAARDE", value["concept"], where(value), plain(value["value"]), value["origin"],
            ",".join(s["source"] for s in value["sources"]), value["choice_reason"] or "-")
'
api() { run dc exec -T api python -c "$api_code" "$security_id" "$@" || fail "API-hulp $1 exit $rc"; }

# Waarde van veld $1 in de regel die begint met "$1|" (bijvoorbeeld ID of HTTP).
field() { sed -n "s/^$1|//p" "$out" | head -n 1; }

expect_line() { grep -qxF -- "$1" "$out" || fail "verwacht als regel in uitvoer: $1"; }

# Maakt een snapshot op peildatum 2026-03-31; zet $snapshot op het ID en controleert de status.
snapshot() { # verwachte HTTP-status(sen), als patroon
    api post /snapshots '{"reference_date":"2026-03-31"}'
    # shellcheck disable=SC2254 # het patroon is bewust ongequote
    case $(field HTTP) in $1) ;; *) fail "snapshot: HTTP $(field HTTP), verwacht $1" ;; esac
    snapshot=$(field ID)
    say "Snapshot $snapshot"
}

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
run dc run --rm -T -e EODHD_API_KEY api aimm import eodhd "$security_id" --dataset fundamentals ||
    fail "import fundamentals exit $rc"

begin "Kalender: boekjaren 2025 en 2024 vastleggen, kwartaalvoorstellen bevestigen via de API"
# 2024 zonder --eodhd: de bevestiging koppelt EODHD 2024-12-31 op het einde (eodhd-koppeling).
run dc exec -T api aimm kalender vastleggen "$security_id" --soort boekjaar --label 2025 \
    --begin 2024-12-30 --einde 2025-12-28 --eodhd 2025-12-31 --bron "ESEF filing $filing" ||
    fail "vastleggen 2025 exit $rc"
run dc exec -T api aimm kalender vastleggen "$security_id" --soort boekjaar --label 2024 \
    --begin 2024-01-01 --einde 2024-12-29 --bron "ESEF filing $filing" ||
    fail "vastleggen 2024 exit $rc"
api kwartalen
expect_line "BEVESTIGD|8|8"
expect_line "RESTEREND|0"

begin "Bronregel esef-leidend-4 op dezelfde lokale waarden, zonder correcties of keuzes"
api regels
expect_line "HTTP|200"
expect_line "REGEL|resultaat_voor_belasting|2025|leidend|ja"
# EODHD wijkt af voor netto-omzet 2024; ESEF telt, EODHD is informatief.
expect_line "REGEL|netto_omzet|2024|leidend|ja"
expect_line "REGEL|netto_omzet|2025|bevestigd|ja"
# Esef-leidend-2: EODHD zonder ESEF en document telt automatisch; ESEF mapt de
# leaseverplichtingen niet.
expect_line "REGEL|leaseverplichtingen|2024-12-29|leidend|ja"
# Afschrijvingen 2024 uit de toelichting kosten naar aard (3.477 mln); EODHD wijkt af (3.478).
expect_line "REGEL|afschrijvingen_amortisatie|2024|leidend|ja"
# Esef-leidend-3: de EODHD-kwartalen van netto-omzet tellen via de jaarsom, die van de
# operationele kasstroom 2025 niet: ze tellen 4 mln te laag op.
for year in 2024 2025; do
    for quarter in 1 2 3 4; do
        expect_line "REGEL|netto_omzet|$year-Q$quarter|leidend|ja"
    done
done
for quarter in 1 2 3 4; do
    expect "REGEL|operationele_kasstroom|2025-Q$quarter|één bron|"
done
# Mutatie werkkapitaal: ESEF geeft het jaaranker als verschil van twee tags (2025: 163 mln,
# EODHD 164), zodat de EODHD-kwartalen via de jaarsom tellen.
for quarter in 1 2 3 4; do
    expect_line "REGEL|mutatie_werkkapitaal|2025-Q$quarter|leidend|ja"
done
# Esef-toelichtingen: afschrijvingen (toelichting kosten naar aard, 3.586 mln) en netto
# inkoop eigen aandelen (1.008 mln, geen getagde uitgifte) geven het jaaranker 2025, zodat de
# EODHD-kwartalen via de jaarsom tellen; minderheidsbelangen 2025 is het restant van de
# balans (0).
for concept in afschrijvingen_amortisatie inkoop_eigen_aandelen; do
    for quarter in 1 2 3 4; do
        expect_line "REGEL|$concept|2025-Q$quarter|leidend|ja"
    done
done
expect_regex "^REGEL\|minderheidsbelangen\|2025-12-28\|[^|]+\|ja$"
# Esef-leidend-4: Ahold betaalt dividend in Q2 en Q3; EODHD geeft voor Q1 en Q4 geen
# waarde. Die zijn een afgeleide nul; alle acht kwartalen van betaald_dividend zijn bruikbaar.
for year in 2024 2025; do
    for quarter in 1 2 3 4; do
        expect_regex "^REGEL\|betaald_dividend\|$year-Q$quarter\|(leidend|afgeleid)\|ja$"
    done
done
for quarter in 1 4; do
    expect_line "REGEL|betaald_dividend|2025-Q$quarter|afgeleid|ja"
done
for quarter in 2 3; do
    expect_line "REGEL|betaald_dividend|2025-Q$quarter|leidend|ja"
done
# De rekencontrole omzet - kostprijs = brutomarge per boekjaar van de filing.
expect_line "CONTROLE|$filing|2024-01-01|2024-12-29|geslaagd"
expect_line "CONTROLE|$filing|2024-12-30|2025-12-28|geslaagd"
expect_line "KEUZES|0"
expect_line "WAARNEMINGEN|0"

begin "Snapshot met peildatum 2026-03-31, vóór de correctie"
snapshot 201
first_snapshot_id=$snapshot
api snapshot "$first_snapshot_id"
expect_line "WAARDE|resultaat_voor_belasting|2025|2895000000|bevestigd|esef|-"
# De afwijkende EODHD-waarde draagt de opgenomen omzet niet.
expect_line "WAARDE|netto_omzet|2024|89356000000|bevestigd|esef|-"
expect_regex "^WAARDE\|leaseverplichtingen\|2024-12-29\|[^|]+\|bevestigd\|eodhd\|-$"
expect_line "WAARDE|afschrijvingen_amortisatie|2024|3477000000|bevestigd|esef|-"

begin "Jaarverslag 2025 downloaden (gratis), hash controleren en via de API toevoegen"
# argv: URL, verwachte SHA-256, effect-ID, bestandsnaam. Wacht tot de extractie klaar is;
# exit 1 bij een andere hash of een mislukte extractie.
add_pdf_code='
import hashlib, json, os, sys, time, urllib.parse, urllib.request
url, expected, security_id, name = sys.argv[1:5]
with urllib.request.urlopen(url, timeout=120) as answer:
    content = answer.read()
digest = hashlib.sha256(content).hexdigest()
print("PDF-HASH", digest, len(content), "bytes")
if digest != expected:
    sys.exit("hash wijkt af, verwacht " + expected)
base = "http://127.0.0.1:8000/api/v1/securities/" + security_id + "/documents"
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
query = urllib.parse.urlencode({"filename": name, "source_type": "jaarverslag"})
request = urllib.request.Request(base + "?" + query, data=content, method="POST",
    headers=headers | {"Content-Type": "application/pdf"})
with urllib.request.urlopen(request, timeout=120) as answer:
    document_id = json.load(answer)["id"]
print("DOCUMENT", document_id)
deadline = time.monotonic() + 300
while True:
    with urllib.request.urlopen(urllib.request.Request(base, headers=headers), timeout=30) as answer:
        extraction = next(d for d in json.load(answer) if d["id"] == document_id)["extraction"]
    if extraction["status"] != "bezig" or time.monotonic() > deadline:
        break
    time.sleep(2)
print("EXTRACTIE", extraction["status"], extraction["item_count"])
sys.exit(0 if extraction["status"] == "gereed" else 1)
'
run dc exec -T api python -c "$add_pdf_code" "$pdf_url" "$pdf_sha" "$security_id" "$pdf_name" ||
    fail "jaarverslag niet toegevoegd of niet uitgelezen (exit $rc)"
document_id=$(sed -n 's/^DOCUMENT \([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$document_id" ] || fail "geen document-ID"

begin "Documentafwijking: waarneming van 2895000001 EUR als correctie op ESEF, via de API"
api post /observations '{"concept":"resultaat_voor_belasting","period":"2025","value":"2895000001","currency":"EUR","document_id":"'"$document_id"'","position":3,"reason":"Proef: afwijkende documentwaarde","corrects":"esef"}'
expect_line "HTTP|201"
pretax_id=$(field ID)
api regels
expect_line "REGEL|resultaat_voor_belasting|2025|conflict|nee"
expect_line "REGEL|netto_omzet|2024|leidend|ja"

begin "Gebonden keuze via de API: een andere dan de getoonde waarde wordt geweigerd, de getoonde gekozen"
api kies resultaat_voor_belasting 2025 2895000002 "Proef: andere waarde"
expect_line "HTTP|422"
api regels
expect_line "KEUZES|0"
api kies resultaat_voor_belasting 2025 2895000001 "Proef: documentcorrectie"
expect_line "HTTP|201"
choice_id=$(field ID)
api regels
expect_line "REGEL|resultaat_voor_belasting|2025|conflict|ja"

begin "Snapshot met de keuze"
snapshot 201
chosen_snapshot_id=$snapshot
[ "$chosen_snapshot_id" != "$first_snapshot_id" ] || fail "verwacht een nieuw snapshot-ID met de keuze"
api snapshot "$chosen_snapshot_id"
expect_line "WAARDE|resultaat_voor_belasting|2025|2895000001|keuze|document|Proef: documentcorrectie"
expect_line "WAARDE|netto_omzet|2024|89356000000|bevestigd|esef|-"
chosen_sha=$(field SHA)

begin "Herimport van ESEF-filing $filing (gratis): hetzelfde snapshot"
run dc run --rm -T api aimm import esef "$security_id" --filing "$filing" --force ||
    fail "herimport esef exit $rc"
snapshot 200
[ "$snapshot" = "$chosen_snapshot_id" ] || fail "herimport gaf een ander snapshot-ID: $snapshot"

begin "Keuze en afwijkende waarneming intrekken: ESEF telt weer automatisch, het eerdere snapshot blijft"
api post "/choices/$choice_id/withdrawal" '{"reason":"Proef: keuze intrekken"}'
expect_line "HTTP|200"
api post "/observations/$pretax_id/withdrawal" '{"reason":"Proef: afwijkende waarneming intrekken"}'
expect_line "HTTP|200"
api regels
expect_line "REGEL|resultaat_voor_belasting|2025|leidend|ja"
snapshot '20[01]'
[ "$snapshot" != "$chosen_snapshot_id" ] || fail "verwacht een ander snapshot-ID na het intrekken"
api snapshot "$snapshot"
expect_line "WAARDE|resultaat_voor_belasting|2025|2895000000|bevestigd|esef|-"
api snapshot "$chosen_snapshot_id"
[ "$(field SHA)" = "$chosen_sha" ] || fail "het snapshot met de keuze is veranderd"

begin "Een keuze bij een leidende ESEF-waarde wordt geweigerd, zonder opslag"
api regels
choices_before=$(field KEUZES)
api post /choices '{"concept":"resultaat_voor_belasting","period":"2025","source":"esef","reason":"Proef: leidend"}'
expect_line "HTTP|422"
api regels
expect_line "KEUZES|$choices_before"

begin "Sleutel nergens in log of containerlogs"
dc logs --no-color api db >"$out" 2>&1 || fail_without_logs "containerlogs niet leesbaar"
grep -qF -- "$EODHD_API_KEY" "$out" && fail_without_logs "de sleutel staat in een containerlog"
grep -qF -- "$EODHD_API_KEY" "$log" && fail_without_logs "de sleutel staat in het verify-log"
say "Sleutel niet gevonden"

source_commit end
say "VERIFICATIE GESLAAGD: bronregel esef-leidend-4 met filing $filing en EODHD-fundamentals $code, documentconflict, gebonden keuze, herstel en onveranderlijke snapshots via de API (jaarverslag SHA-256 $pdf_sha)"
