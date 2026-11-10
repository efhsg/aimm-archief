#!/bin/sh
# Live-proef F2.9 kalender, bevestiging, handmatige waarneming, keuze en snapshot
# (eigenaartests van de drie F2.9-specs), alleen op aanvraag, in een eigen wegwerpproject met de
# code van deze werkboom; nooit aimm-dev.
# Maakt Ahold Delhaize aan met de esef-identifier 724500C9GNBV20UYRX36 en de
# eodhd-identifier AD.AS op één notering, importeert ESEF-filing 23719 (openbaar register,
# gratis) en de EODHD-fundamentals (één betaalde data-request), legt de boekjaren 2025 en
# 2024 vast en controleert `kalender toon` en `bevestiging` met letterlijke regels. Daarna
# downloadt het het officiële Ahold-jaarverslag (gratis, SHA-256 gecontroleerd), voegt het
# via de API toe, legt twee waarnemingen met pagina 3 als vindplaats vast (één als correctie
# op EODHD via de CLI, één via de API), controleert de bevestiging met het document als derde
# bron, verwijdert het document (ingetrokken, niet gewist) en trekt de API-waarneming via de
# API in. Daarna: een keuze met alleen ESEF wordt geweigerd, de documentwaarde van
# netto_omzet 2024 wordt gekozen, een snapshot op 2026-03-31 bevat die keuze, na een gratis
# herimport van de ESEF-filing geeft hetzelfde snapshot-ID, en na intrekken van de keuze
# ontstaat een nieuw snapshot zonder die waarde terwijl het eerste ongewijzigd blijft. Tot
# slot de bevestiging en keuzes via de API van het dossier: het overzicht, vier weigeringen
# zonder opslag (ook een keuze met een andere dan de getoonde waarde), een gebonden keuze
# en haar intrekking.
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

pdf_url=https://media.aholddelhaize.com/media/xiknotj4/financial-statements-and-sustainability-notes.pdf
pdf_sha=b4f2e280c883925ef8f6650f40832d53bb51363a495fcc40198ffe5d90fdae91
pdf_name=financial-statements-and-sustainability-notes.pdf

# De API van het dossier, met de sleutel van de API-container. argv[1] is het effect-ID.
#   post <pad> <json>                     POST onder het effect; drukt "HTTP <status>" en het antwoord af
#   overzicht                             GET /confirmation, samengevat per regel (zie beneden)
#   kies <begrip> <periode> <waarde> <reden>
#                                         POST /choices met oorsprong en bronpad van de documentwaarde
#                                         uit GET /confirmation en de gegeven waarde
api_code='
import json, os, sys, urllib.error, urllib.request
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
def show(status, body):
    print("HTTP", status)
    print(json.dumps(body, ensure_ascii=False))
def where(row):
    return row["period"]["label"] if row["period"] else row["on_date"]
if command == "post":
    show(*call("POST", args[0], json.loads(args[1])))
elif command == "overzicht":
    status, body = call("GET", "/confirmation")
    print("HTTP", status)
    choices = 0
    for row in body["rows"]:
        name = row["concept"] + " " + where(row)
        print("REGEL", name, row["status"])
        for value in row["values"]:
            extra = ""
            if value["observation"]:
                extra = " positie %s document %s" % (value["observation"]["position"], value["observation"]["document_id"])
            print("WAARDE", name, value["source"], value["value"] + extra)
        for observation in row["withdrawn"]:
            print("INGETROKKEN WAARNEMING", name, observation["id"] + ":", observation["withdrawal_reason"])
        current = row["current_choice"]
        print("ACTUELE KEUZE", name, "geen" if current is None else current["id"] + " " + current["value"] + ": " + current["reason"])
        for choice in row["history"]:
            state = "ingetrokken: " + choice["withdrawal_reason"] if choice["withdrawn_at"] else "actief"
            print("GESCHIEDENIS", name, choice["id"], choice["reason"] + ";", state)
        choices += (current is not None) + len(row["history"])
    print("KEUZES", choices)
elif command == "kies":
    concept, period, value, reason = args
    status, body = call("GET", "/confirmation")
    row = next(r for r in body["rows"] if r["concept"] == concept and r["period_label"] == period)
    document = next(v for v in row["values"] if v["source"] == "document")
    show(*call("POST", "/choices", {"concept": concept, "period": period, "source": "document",
        "reason": reason, "origin": document["origin"], "source_path": document["source_path"],
        "value": value}))
'
api() { run dc exec -T api python -c "$api_code" "$security_id" "$@"; }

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

begin "Jaarverslag 2025 downloaden (gratis), hash controleren en via de API toevoegen"
# argv: URL, verwachte SHA-256, effect-ID, bestandsnaam. Wacht tot de extractie klaar is.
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
print("EXTRACTIE", extraction["status"], extraction["item_count"], "pagina\x27s")
sys.exit(0 if extraction["status"] == "gereed" else 1)
'
run dc exec -T api python -c "$add_pdf_code" "$pdf_url" "$pdf_sha" "$security_id" "$pdf_name" ||
    fail "jaarverslag niet toegevoegd of niet uitgelezen (exit $rc)"
expect "PDF-HASH $pdf_sha"
expect "EXTRACTIE gereed"
document_id=$(sed -n 's/^DOCUMENT \([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$document_id" ] || fail "geen document-ID"

begin "Waarnemingen vastleggen met fysieke pagina 3 (resultatenrekening) als vindplaats, via de CLI en de API"
run dc exec -T api aimm waarneming vastleggen "$security_id" --begrip netto_omzet --periode 2024 \
    --waarde 89356000000 --valuta EUR --document "$document_id" --positie 3 \
    --reden "Resultatenrekening jaarverslag 2025, vergelijkende cijfers 2024" --corrigeert eodhd ||
    fail "vastleggen netto_omzet exit $rc"
expect "netto_omzet boekjaar 2024 (2024-01-01 t/m 2024-12-29) 89356000000 EUR — $pdf_name p. 3"
expect "; corrigeert eodhd 89357000000.00 — levering "
revenue_id=$(sed -n 's/^Vastgelegd: waarneming \([0-9a-f-]\{36\}\): .*/\1/p' "$out")
[ -n "$revenue_id" ] || fail "geen waarneming-ID voor netto_omzet"
api post /observations '{"concept":"resultaat_voor_belasting","period":"2025","value":"2895000000","currency":"EUR","document_id":"'"$document_id"'","position":3,"reason":"Resultatenrekening jaarverslag 2025"}' ||
    fail "vastleggen resultaat_voor_belasting via de API exit $rc"
expect "HTTP 201"
expect "\"location\": \"$pdf_name p. 3\""
pretax_id=$(sed -n 's/^{"id": "\([0-9a-f-]\{36\}\)".*/\1/p' "$out")
[ -n "$pretax_id" ] || fail "geen waarneming-ID voor resultaat_voor_belasting"

begin "Bevestiging met het document als derde bron"
run dc exec -T api aimm bevestiging "$security_id" || fail "bevestiging exit $rc"
expect "netto_omzet boekjaar 2024: conflict — esef 89356000000.0, eodhd 89357000000.00, document 89356000000"
expect "  document 89356000000 EUR — waarneming $revenue_id, $pdf_name p. 3; corrigeert eodhd 89357000000.00 — levering "
expect "resultaat_voor_belasting boekjaar 2025: bevestigd"
expect "  document 2895000000 EUR — waarneming $pretax_id, $pdf_name p. 3"
expect "netto_omzet boekjaar 2025: bevestigd"
expect "liquide_middelen op 2025-12-28: bevestigd"
expect "liquide_middelen op 2024-12-29: conflict — esef 6157000000.0, eodhd 6169000000.00"
expect "kortlopende_beleggingen op 2024-12-29: conflict — esef 323000000.0, eodhd 40000000.00"
expect "handelsvorderingen op 2024-12-29: conflict — esef 2721000000.0, eodhd 2946000000.00"

begin "Document verwijderen via de API: ingetrokken, niet gewist"
# argv: effect-ID, document-ID. Verwijdert en toont daarna de documentlijst.
delete_code='
import json, os, sys, urllib.request
base = "http://127.0.0.1:8000/api/v1/securities/" + sys.argv[1] + "/documents"
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
request = urllib.request.Request(base + "/" + sys.argv[2], method="DELETE", headers=headers)
with urllib.request.urlopen(request, timeout=30) as answer:
    body = answer.read()
    print("DELETE", answer.status, json.loads(body)["withdrawn_at"] if body else "-")
with urllib.request.urlopen(urllib.request.Request(base, headers=headers), timeout=30) as answer:
    for document in json.load(answer):
        print("LIJST", document["id"], document["filename"], "ingetrokken", document["withdrawn_at"])
'
run dc exec -T api python -c "$delete_code" "$security_id" "$document_id" ||
    fail "verwijderen exit $rc"
expect_regex "^DELETE 200 [0-9]{4}-"
expect_regex "^LIJST $document_id $pdf_name ingetrokken [0-9]{4}-"

begin "Waarneming van resultaat_voor_belasting intrekken via de API"
api post "/observations/$pretax_id/withdrawal" '{"reason":"Proef: intrekken na een tikfout"}' ||
    fail "intrekken via de API exit $rc"
expect "HTTP 200"
expect "\"withdrawal_reason\": \"Proef: intrekken na een tikfout\""
run dc exec -T api aimm bevestiging "$security_id" || fail "bevestiging exit $rc"
expect "resultaat_voor_belasting boekjaar 2025: één bron"
expect "netto_omzet boekjaar 2024: conflict — esef 89356000000.0, eodhd 89357000000.00, document 89356000000"

begin "Keuze: een waarde van alleen ESEF is niet te kiezen"
if run dc exec -T api aimm keuze vastleggen "$security_id" --begrip resultaat_voor_belasting \
    --periode 2025 --bron esef --reden "Proef: alleen ESEF"; then
    fail "keuze met alleen ESEF had moeten falen"
fi
expect "Een waarde van alleen ESEF is niet te kiezen"

begin "Keuze: de documentwaarde van netto_omzet 2024"
run dc exec -T api aimm keuze vastleggen "$security_id" --begrip netto_omzet --periode 2024 \
    --bron document --reden "jaarverslag p. 3" || fail "keuze vastleggen exit $rc"
expect "netto_omzet boekjaar 2024 (2024-01-01 t/m 2024-12-29) document 89356000000 EUR — waarneming $revenue_id"
choice_id=$(sed -n 's/^Vastgelegd: keuze \([0-9a-f-]\{36\}\): .*/\1/p' "$out")
[ -n "$choice_id" ] || fail "geen keuze-ID"
run dc exec -T api aimm bevestiging "$security_id" || fail "bevestiging exit $rc"
expect "netto_omzet boekjaar 2024: conflict"
# De keuzeregel staat onder de regel van het begrip, vóór het volgende begrip.
awk '/^netto_omzet boekjaar 2024: conflict/ { found = 1; next } found && !/^  / { found = 0 } found' "$out" |
    grep -qF -- "  gekozen: document 89356000000 EUR — keuze $choice_id: jaarverslag p. 3" ||
    fail "verwacht onder netto_omzet boekjaar 2024: gekozen: document 89356000000 EUR — keuze $choice_id"

begin "Snapshot met peildatum 2026-03-31"
run dc exec -T api aimm snapshot maken "$security_id" --peildatum 2026-03-31 ||
    fail "snapshot maken exit $rc"
expect_regex "^Snapshot [0-9a-f-]{36} \(nieuw\): peildatum 2026-03-31, catalogusversie 5, "
snapshot_id=$(sed -n 's/^Snapshot \([0-9a-f-]\{36\}\) (nieuw): .*/\1/p' "$out")
[ -n "$snapshot_id" ] || fail "geen snapshot-ID"
run dc exec -T api aimm snapshot toon "$security_id" "$snapshot_id" || fail "snapshot toon exit $rc"
expect "  netto_omzet boekjaar 2024: 89356000000 EUR — keuze $choice_id: jaarverslag p. 3"
revenue_line=$(grep -F -- "  netto_omzet boekjaar 2024: " "$out")

begin "Herimport van ESEF-filing $filing (gratis) en hetzelfde snapshot"
run dc run --rm -T api aimm import esef "$security_id" --filing "$filing" --force ||
    fail "herimport esef exit $rc"
expect "Import esef filing $filing (boekjaar tot 2025-12-28): "
run dc exec -T api aimm snapshot maken "$security_id" --peildatum 2026-03-31 ||
    fail "snapshot maken exit $rc"
expect "Snapshot $snapshot_id (bestaand): peildatum 2026-03-31"

begin "Keuze intrekken: een nieuw snapshot zonder netto_omzet 2024, het eerste ongewijzigd"
run dc exec -T api aimm keuze intrekken "$security_id" "$choice_id" \
    --reden "Proef: keuze intrekken" || fail "keuze intrekken exit $rc"
expect "Ingetrokken: keuze $choice_id: netto_omzet boekjaar 2024"
run dc exec -T api aimm snapshot maken "$security_id" --peildatum 2026-03-31 ||
    fail "snapshot maken exit $rc"
new_snapshot_id=$(sed -n 's/^Snapshot \([0-9a-f-]\{36\}\) (nieuw): .*/\1/p' "$out")
[ -n "$new_snapshot_id" ] && [ "$new_snapshot_id" != "$snapshot_id" ] ||
    fail "verwacht een nieuw snapshot-ID na het intrekken"
run dc exec -T api aimm snapshot toon "$security_id" "$new_snapshot_id" ||
    fail "snapshot toon exit $rc"
expect_not "netto_omzet boekjaar 2024:"
run dc exec -T api aimm snapshot toon "$security_id" "$snapshot_id" || fail "snapshot toon exit $rc"
expect "$revenue_line"

begin "API van het dossier: het overzicht na de stappen hierboven"
api overzicht || fail "overzicht exit $rc"
expect "HTTP 200"
expect "REGEL netto_omzet 2024 conflict"
expect "WAARDE netto_omzet 2024 document 89356000000 positie 3 document $document_id"
expect "GESCHIEDENIS netto_omzet 2024 $choice_id jaarverslag p. 3; ingetrokken: Proef: keuze intrekken"
expect "ACTUELE KEUZE netto_omzet 2024 geen"
expect "REGEL resultaat_voor_belasting 2025 één bron"
expect "INGETROKKEN WAARNEMING resultaat_voor_belasting 2025 $pretax_id: Proef: intrekken na een tikfout"
choices_before=$(sed -n 's/^KEUZES \([0-9]*\)$/\1/p' "$out")
[ -n "$choices_before" ] || fail "geen aantal keuzes"

begin "API van het dossier: vier weigeringen zonder opslag"
api post /choices '{"concept":"resultaat_voor_belasting","period":"2025","source":"esef","reason":"Proef: alleen ESEF"}' ||
    fail "keuze exit $rc"
expect "HTTP 422"
expect "Een waarde van alleen ESEF is niet te kiezen"
api post /choices '{"concept":"netto_omzet","period":"2025","source":"esef","reason":"Proef: bevestigd"}' ||
    fail "keuze exit $rc"
expect "HTTP 422"
expect "bevestigd; geen keuze nodig"
api post /choices '{"concept":"netto_omzet","period":"2024","source":"document","reason":""}' ||
    fail "keuze exit $rc"
expect "HTTP 422"
expect "Reden is verplicht"
api kies netto_omzet 2024 89357000000 "Proef: andere waarde" || fail "keuze exit $rc"
expect "HTTP 422"
expect "gewijzigd sinds het laden"
api overzicht || fail "overzicht exit $rc"
expect "KEUZES $choices_before"

begin "API van het dossier: een gebonden keuze en haar intrekking"
api kies netto_omzet 2024 89356000000 "API-proef" || fail "keuze exit $rc"
expect "HTTP 201"
expect "\"value\": \"89356000000\""
api_choice_id=$(sed -n 's/^{"id": "\([0-9a-f-]\{36\}\)".*/\1/p' "$out")
[ -n "$api_choice_id" ] || fail "geen keuze-ID van de API"
api overzicht || fail "overzicht exit $rc"
expect "ACTUELE KEUZE netto_omzet 2024 $api_choice_id 89356000000: API-proef"
expect "GESCHIEDENIS netto_omzet 2024 $choice_id jaarverslag p. 3; ingetrokken: Proef: keuze intrekken"
api post "/choices/$api_choice_id/withdrawal" '{"reason":"Proef: API-keuze intrekken"}' ||
    fail "keuze intrekken exit $rc"
expect "HTTP 200"
api overzicht || fail "overzicht exit $rc"
expect "ACTUELE KEUZE netto_omzet 2024 geen"
expect "GESCHIEDENIS netto_omzet 2024 $api_choice_id API-proef; ingetrokken: Proef: API-keuze intrekken"

begin "Sleutel nergens in log of containerlogs"
dc logs --no-color api db >"$out" 2>&1 || fail_without_logs "containerlogs niet leesbaar"
grep -qF -- "$EODHD_API_KEY" "$out" && fail_without_logs "de sleutel staat in een containerlog"
grep -qF -- "$EODHD_API_KEY" "$log" && fail_without_logs "de sleutel staat in het verify-log"
say "Sleutel niet gevonden"

source_commit end
say "VERIFICATIE GESLAAGD: kalender, bevestiging, waarnemingen, keuze, snapshots en de API van het dossier met filing $filing, EODHD-fundamentals $code en het jaarverslag (SHA-256 $pdf_sha)"
