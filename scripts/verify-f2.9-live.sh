#!/bin/sh
# Live-proef F2.9 met bronregel esef-leidend-4 (eigenaartest van .ai/features/esef-leidend,
# .ai/features/bronregel-automatisch, .ai/features/kwartalen-automatisch en
# .ai/features/nulkwartalen),
# alleen op aanvraag, in een eigen wegwerpproject met de code van deze werkboom; nooit aimm-dev.
# Maakt Ahold Delhaize aan met de esef-identifier 724500C9GNBV20UYRX36 en de
# eodhd-identifier AD.AS op één notering, importeert ESEF-filing 23719 (openbaar register,
# gratis) en de EODHD-fundamentals (één betaalde data-request) en legt de boekjaren 2025 en
# 2024 vast, en via de API hun voorgestelde kwartalen. Daarna, vóór elke correctie, de
# telling (AC10), zonder kalendertekort over kwartalen: per status volgens de oude
# regel (herleid uit dezelfde lokale waarden, zonder oude code) en volgens de nieuwe regel,
# het aantal bruikbare combinaties en de ESEF-only combinaties over 2024. Dan de
# automatische opname zonder waarneming of keuze, de rekencontrole per boekjaar en een
# eerste snapshot. Daarna een documentafwijking: het officiële jaarverslag (gratis, SHA-256
# gecontroleerd) via de API, een waarneming van 2895000001 EUR voor resultaat vóór belasting
# 2025 als correctie op ESEF, het conflict, een gebonden keuze met reden (na een weigering
# van een andere dan de getoonde waarde), een snapshot met die keuze, een gratis herimport
# met hetzelfde snapshot-ID, en het intrekken van keuze en waarneming: ESEF telt weer
# automatisch en het eerdere snapshot behoudt zijn gekozen waarde. Een EODHD-jaarwaarde zonder
# ESEF en document (afschrijvingen 2024) telt automatisch (esef-leidend-2), en EODHD-kwartalen
# van netto-omzet die binnen de afrondingsmarge optellen tot het ESEF-jaar ook; die van de
# operationele kasstroom 2025 niet (esef-leidend-3); betaald dividend zonder Q1 en Q4 telt
# met afgeleide nullen (esef-leidend-4). Tot slot weigeringen
# zonder opslag (leidend, bevestigd, zonder reden) via CLI en API, en de snapshotroutes van
# het dossier: maken, lijst en detail gelijk aan de CLI, een peildatum in de toekomst en een
# onbekend ID.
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
#   post <pad> <json>                     POST onder het effect; drukt "HTTP <status>" en het antwoord af
#   overzicht                             GET /confirmation, samengevat per regel (zie beneden)
#   kies <begrip> <periode> <waarde> <reden>
#                                         POST /choices met oorsprong en bronpad van de documentwaarde
#                                         uit GET /confirmation en de gegeven waarde
#   telling                               AC10: oude regel (herleid), nieuwe regel en ESEF-only 2024
#   kwartalen                             bevestigt elk kwartaalvoorstel uit GET /fiscal-calendar
#                                         via POST /fiscal-calendar; per kwartaal "KWARTAAL <label>
#                                         <begin> <einde> HTTP <status>", daarna het aantal resterende
#                                         voorstellen
#   get <pad>                             GET onder het effect; drukt alleen "HTTP <status>" af
#   lijst                                 GET /snapshots: per snapshot "SNAPSHOT <id> <samenvatting>"
#   detail <snapshot-id>                  GET /snapshots/<id>: samenvatting, bronregel en waarden,
#                                         in de vorm van `aimm snapshot toon`
api_code='
import json, os, sys, urllib.error, urllib.request
from collections import Counter
from datetime import datetime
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
def show(status, body):
    print("HTTP", status)
    print(json.dumps(body, ensure_ascii=False))
def where(row):
    return row["period"]["label"] if row["period"] else row["on_date"]
def old_status(row):
    # De regel van vóór esef-leidend-1, alleen binnen deze proef: elk verschil is een conflict,
    # twee gelijke bronsoorten bevestigd, anders één bron; zonder waarde ontbrekend.
    values = row["values"]
    if not values:
        return "ontbrekend"
    if len({(Decimal(v["value"]), v["unit"], v["currency"]) for v in values}) > 1:
        return "conflict"
    return "bevestigd" if len({v["source"] for v in values}) > 1 else "één bron"
def summary(snapshot):
    # Zoals `_snapshot_summary` van de CLI, zodat de regels letterlijk te vergelijken zijn.
    return "peildatum %s, catalogusversie %s, %s, vastgelegd %s" % (snapshot["reference_date"],
        snapshot["catalog_version"], snapshot["outcome"],
        datetime.fromisoformat(snapshot["recorded_at"]).isoformat())
def plain(value):
    return format(Decimal(value).normalize(), "f")
if command == "post":
    show(*call("POST", args[0], json.loads(args[1])))
elif command == "get":
    print("HTTP", call("GET", args[0])[0])
elif command == "lijst":
    status, body = call("GET", "/snapshots")
    print("HTTP", status)
    for snapshot in body:
        print("SNAPSHOT", snapshot["id"] + ":", summary(snapshot))
elif command == "detail":
    status, body = call("GET", "/snapshots/" + args[0])
    print("HTTP", status)
    print("Snapshot %s: %s" % (body["id"], summary(body)))
    print("Volledigheid: %s; afwijkingen (%s):" % (body["outcome"], body["deviations"]))
    rule = body["source_rule"]
    if rule is not None:
        print("Bronregel %s; controles (%s):" % (rule["version"], len(rule["checks"])))
    for value in body["values"]:
        where = value["period"]["label"] if value["period"] else value["on_date"]
        print("WAARDE", value["concept"], where, plain(value["value"]), value["currency"] or value["unit"],
            "herkomst=" + value["origin"],
            "bronnen=" + ",".join(s["source"] for s in value["sources"]),
            "document=" + ("ja" if value["document_confirmed"] else "nee"),
            "reden=" + (value["choice_reason"] or "-"))
elif command == "overzicht":
    status, body = call("GET", "/confirmation")
    print("HTTP", status)
    choices = 0
    for row in body["rows"]:
        name = row["concept"] + " " + where(row)
        print("REGEL", name, row["status"], "bruikbaar" if row["usable"] else "niet-bruikbaar",
            "aandacht=" + (row["attention"] or "geen"))
        if row["notice"]:
            print("MELDING", name, row["notice"])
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
    print("WAARNEMINGEN", sum(len(r["withdrawn"]) + sum(v["observation"] is not None for v in r["values"]) for r in body["rows"]))
elif command == "kies":
    concept, period, value, reason = args
    status, body = call("GET", "/confirmation")
    row = next(r for r in body["rows"] if r["concept"] == concept and r["period_label"] == period)
    document = next(v for v in row["values"] if v["source"] == "document")
    show(*call("POST", "/choices", {"concept": concept, "period": period, "source": "document",
        "reason": reason, "origin": document["origin"], "source_path": document["source_path"],
        "value": value}))
elif command == "kwartalen":
    status, body = call("GET", "/fiscal-calendar")
    print("HTTP", status)
    for proposal in body["quarter_proposals"]:
        answer, _ = call("POST", "/fiscal-calendar", {"kind": "kwartaal", "label": proposal["label"],
            "start": proposal["start"], "end": proposal["end"]})
        print("KWARTAAL", proposal["label"], proposal["start"], proposal["end"], "HTTP", answer,
            "regel:", proposal["rule"])
    status, body = call("GET", "/fiscal-calendar")
    print("RESTEREND kwartaalvoorstellen", len(body["quarter_proposals"]))
elif command == "telling":
    status, body = call("GET", "/confirmation")
    print("HTTP", status)
    rows = body["rows"]
    before = Counter(old_status(r) for r in rows)
    print("TELLING VOOR (oude regel, herleid)")
    for name in ("bevestigd", "conflict", "één bron", "ontbrekend"):
        print("  VOOR", name, before[name])
    print("  VOOR bruikbaar", before["bevestigd"], "van", len(rows))
    after = Counter(r["status"] for r in rows)
    usable = sum(r["usable"] for r in rows)
    print("TELLING NA")
    for name in ("leidend", "bevestigd", "conflict", "één bron", "ontbrekend"):
        print("  NA", name, after[name])
    print("  NA bruikbaar", usable, "van", len(rows))
    print("  NA aandacht nodig", sum(r["attention"] is not None for r in rows))
    only = [r for r in rows if r["period_label"] == "2024" and r["values"]
        and all(v["source"] == "esef" for v in r["values"])]
    print("WAARDEWINST ESEF-only 2024")
    for row in only:
        print("  ESEF-ONLY", row["concept"], where(row), row["values"][0]["value"], row["status"],
            "bruikbaar" if row["usable"] else "NIET-BRUIKBAAR " + (row["attention"] or ""))
    print("  ESEF-ONLY aantal", len(only), "(referentie historische notitie: 18)")
    gain = usable - before["bevestigd"]
    print("  NETTO WINST", gain, "bruikbare combinaties zonder overtypen")
    missing = [r["concept"] + " " + where(r) for r in rows if r["status"] == "ontbrekend"]
    print("  RESTEREND ontbrekend", len(missing) , ":", ", ".join(missing))
    print("  RESTEREND kalendertekorten:", "; ".join(g["reason"] for g in body["gaps"]) or "geen")
    print("TELLING-UITKOMST", "alle-esef-only-bruikbaar" if only and all(r["usable"] for r in only)
        else "niet-alle-esef-only-bruikbaar", "winst-positief" if gain > 0 else "winst-niet-positief")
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

# De ingesprongen regels direct onder de regel die begint met $1, in $out.
below() { awk -v head="$1" 'index($0, head) == 1 { found = 1; next } found && !/^  / { found = 0 } found' "$out"; }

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
# 2024 zonder --eodhd: de bevestiging koppelt EODHD 2024-12-31 op het einde (eodhd-koppeling).
run dc exec -T api aimm kalender vastleggen "$security_id" --soort boekjaar --label 2025 \
    --begin 2024-12-30 --einde 2025-12-28 --eodhd 2025-12-31 --bron "ESEF filing $filing" ||
    fail "vastleggen 2025 exit $rc"
run dc exec -T api aimm kalender vastleggen "$security_id" --soort boekjaar --label 2024 \
    --begin 2024-01-01 --einde 2024-12-29 --bron "ESEF filing $filing" ||
    fail "vastleggen 2024 exit $rc"
run dc exec -T api aimm kalender toon "$security_id" || fail "kalender toon exit $rc"

begin "Kalender: kwartaalvoorstellen van 2024 en 2025 bevestigen via de API"
api kwartalen || fail "kwartalen exit $rc"
expect "HTTP 200"
expect "KWARTAAL 2024-Q1 2024-01-01 2024-03-31 HTTP 200"
expect "KWARTAAL 2024-Q4 2024-09-30 2024-12-29 HTTP 200"
expect "KWARTAAL 2025-Q1 2024-12-30 2025-03-30 HTTP 200"
expect "KWARTAAL 2025-Q2 2025-03-31 2025-06-29 HTTP 200"
expect "KWARTAAL 2025-Q3 2025-06-30 2025-09-28 HTTP 200"
expect "KWARTAAL 2025-Q4 2025-09-29 2025-12-28 HTTP 200"
expect "RESTEREND kwartaalvoorstellen 0"
[ "$(grep -c '^KWARTAAL .* HTTP 200 ' "$out")" = 8 ] || fail "verwacht 8 bevestigde kwartalen"
run dc exec -T api aimm kalender toon "$security_id" || fail "kalender toon exit $rc"

begin "AC10: telling vóór en na op dezelfde lokale waarden, zonder correcties of keuzes"
api telling || fail "telling exit $rc"
expect "HTTP 200"
expect "TELLING VOOR (oude regel, herleid)"
expect "TELLING NA"
expect "WAARDEWINST ESEF-only 2024"
expect "TELLING-UITKOMST alle-esef-only-bruikbaar winst-positief"
gaps_line=$(grep -F -- "  RESTEREND kalendertekorten:" "$out")
[ -n "$gaps_line" ] || fail "geen regel RESTEREND kalendertekorten"
case $gaps_line in
    *kwarta*) fail "kalendertekort over kwartalen:$gaps_line" ;;
esac
say "KALENDERTEKORT zonder kwartalen:${gaps_line#  RESTEREND kalendertekorten:}"

begin "Bevestiging: ESEF leidend, EODHD informatief, controles per boekjaar"
run dc exec -T api aimm bevestiging "$security_id" || fail "bevestiging exit $rc"
expect "Bronregel esef-leidend-4; controles ("
expect "netto_omzet boekjaar 2025: bevestigd"
expect "afschrijvingen_amortisatie boekjaar 2024: leidend — EODHD telt automatisch, zonder keuze"
expect "netto_omzet boekjaar 2024: leidend — ESEF telt automatisch, zonder keuze"
below "netto_omzet boekjaar 2024: leidend" | grep -qF -- "  EODHD wijkt af, informatief: boekjaar 89357000000.00 EUR; ESEF 89356000000.0 EUR telt" ||
    fail "verwacht onder netto_omzet boekjaar 2024: het EODHD-verschil als informatief"
below "netto_omzet boekjaar 2024: leidend" | grep -qF -- "  toepassing: telt in een nieuw snapshot" ||
    fail "verwacht onder netto_omzet boekjaar 2024: telt in een nieuw snapshot"
expect "resultaat_voor_belasting boekjaar 2025: leidend — ESEF telt automatisch, zonder keuze"
below "resultaat_voor_belasting boekjaar 2025: leidend" | grep -qF -- "  esef 2895000000.0 EUR — filing $filing" ||
    fail "verwacht onder resultaat_voor_belasting boekjaar 2025: esef 2895000000.0 EUR — filing $filing"
below "resultaat_voor_belasting boekjaar 2025: leidend" | grep -qF -- "  toepassing: telt in een nieuw snapshot" ||
    fail "verwacht onder resultaat_voor_belasting boekjaar 2025: telt in een nieuw snapshot"
for year in 2024 2025; do
    case $year in
        2024) span="2024-01-01 t/m 2024-12-29" ;;
        2025) span="2024-12-30 t/m 2025-12-28" ;;
    esac
    check_line=$(grep -F -- "  controle omzet_kostprijs_brutomarge filing $filing $span: " "$out" | head -n 1)
    [ -n "$check_line" ] || fail "geen controle voor boekjaar $year in filing $filing"
    say "Controle $year (filing, verschil, tolerantie):$check_line"
    case $check_line in
        *": geslaagd — "*) ;;
        *) fail "controle boekjaar $year niet geslaagd:$check_line" ;;
    esac
done
api overzicht || fail "overzicht exit $rc"
expect "REGEL resultaat_voor_belasting 2025 leidend bruikbaar aandacht=geen"
expect "ACTUELE KEUZE resultaat_voor_belasting 2025 geen"
expect "REGEL netto_omzet 2024 leidend bruikbaar aandacht=geen"
# Esef-leidend-3: de EODHD-kwartalen van netto-omzet tellen via de jaarsom (MA3), die van de
# operationele kasstroom 2025 niet: ze tellen 4 mln te laag op (MA4).
for quarter in 1 2 3 4; do
    for year in 2024 2025; do
        expect "REGEL netto_omzet $year-Q$quarter leidend bruikbaar aandacht=geen"
        expect_regex "^MELDING netto_omzet $year-Q$quarter jaarsom: .* de jaarsom bewijst het totaal"
    done
    expect "REGEL operationele_kasstroom 2025-Q$quarter één bron "
done
expect_regex "^MELDING netto_omzet 2024-Q1 jaarsom: .*verschil 1000000(\.0+)?, marge 2500000;"
say "$(grep -F -- "MELDING netto_omzet 2025-Q1 " "$out")"
# Esef-leidend-4 (nulkwartalen): Ahold betaalt dividend in Q2 en Q3; EODHD geeft voor Q1 en
# Q4 geen waarde. Die zijn een afgeleide nul, Q2 en Q3 tellen via de jaarsom; alle acht
# kwartalen van betaald_dividend zijn bruikbaar.
for year in 2024 2025; do
    for quarter in 1 2 3 4; do
        expect_regex "^REGEL betaald_dividend $year-Q$quarter (leidend|afgeleid) bruikbaar aandacht=geen$"
    done
done
for quarter in 1 4; do
    expect "REGEL betaald_dividend 2025-Q$quarter afgeleid bruikbaar aandacht=geen"
done
for quarter in 2 3; do
    expect "REGEL betaald_dividend 2025-Q$quarter leidend bruikbaar aandacht=geen"
done
expect_regex "^MELDING betaald_dividend 2025-Q1 nulkwartalen: .*daaruit volgt nul voor de ontbrekende kwartalen"
say "$(grep -F -- "MELDING betaald_dividend 2025-Q1 " "$out")"
expect "KEUZES 0"
expect "WAARNEMINGEN 0"
say "AUTO resultaat_voor_belasting 2025: 2895000000 EUR; geen waarneming of keuze"
say "AUTO netto_omzet 2024: 89356000000 EUR; EODHD-verschil informatief"
say "JAARSOM netto_omzet 2024-Q1 t/m 2025-Q4: leidend en bruikbaar; operationele_kasstroom 2025-Q1 t/m Q4: één bron"
say "NULKWARTALEN betaald_dividend 2024-Q1 t/m 2025-Q4: bruikbaar; 2025-Q1 en Q4 afgeleid, Q2 en Q3 leidend"
say "CONTROLE omzet_kostprijs_brutomarge 2024: geslaagd"
say "CONTROLE omzet_kostprijs_brutomarge 2025: geslaagd"

begin "Snapshot met peildatum 2026-03-31, vóór de correctie"
run dc exec -T api aimm snapshot maken "$security_id" --peildatum 2026-03-31 ||
    fail "snapshot maken exit $rc"
first_snapshot_id=$(sed -n 's/^Snapshot \([0-9a-f-]\{36\}\) (nieuw): .*/\1/p' "$out")
[ -n "$first_snapshot_id" ] || fail "geen snapshot-ID"
run dc exec -T api aimm snapshot toon "$security_id" "$first_snapshot_id" || fail "snapshot toon exit $rc"
expect "  resultaat_voor_belasting boekjaar 2025: 2895000000.0 EUR — bevestigd: esef 2895000000.0 (filing $filing, "
expect "  netto_omzet boekjaar 2024: 89356000000.0 EUR — bevestigd: esef 89356000000.0 (filing $filing, "
# De afwijkende EODHD-waarde draagt de opgenomen omzet niet.
case $(grep -F -- "  netto_omzet boekjaar 2024: " "$out") in
    *eodhd*) fail "netto_omzet boekjaar 2024 noemt een EODHD-bron in het snapshot" ;;
esac
expect "Bronregel esef-leidend-4; controles ("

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

begin "Documentafwijking: waarneming van 2895000001 EUR als correctie op ESEF, via de API"
api post /observations '{"concept":"resultaat_voor_belasting","period":"2025","value":"2895000001","currency":"EUR","document_id":"'"$document_id"'","position":3,"reason":"Proef: afwijkende documentwaarde","corrects":"esef"}' ||
    fail "vastleggen resultaat_voor_belasting via de API exit $rc"
expect "HTTP 201"
expect "\"location\": \"$pdf_name p. 3\""
pretax_id=$(sed -n 's/^{"id": "\([0-9a-f-]\{36\}\)".*/\1/p' "$out")
[ -n "$pretax_id" ] || fail "geen waarneming-ID voor resultaat_voor_belasting"
run dc exec -T api aimm bevestiging "$security_id" || fail "bevestiging exit $rc"
expect "resultaat_voor_belasting boekjaar 2025: conflict — esef 2895000000.0, document 2895000001"
expect "  document 2895000001 EUR — waarneming $pretax_id, $pdf_name p. 3; corrigeert esef 2895000000.0 — filing $filing"
expect "netto_omzet boekjaar 2024: leidend — ESEF telt automatisch, zonder keuze"
api overzicht || fail "overzicht exit $rc"
expect "REGEL resultaat_voor_belasting 2025 conflict niet-bruikbaar aandacht=onopgelost conflict"
expect "REGEL netto_omzet 2024 leidend bruikbaar aandacht=geen"
expect "REGEL netto_omzet 2025 bevestigd bruikbaar aandacht=geen"
say "BLOKKADE resultaat_voor_belasting 2025: documentconflict"

begin "Gebonden keuze via de API: een andere dan de getoonde waarde wordt geweigerd, de getoonde gekozen"
api overzicht || fail "overzicht exit $rc"
choices_before=$(sed -n 's/^KEUZES \([0-9]*\)$/\1/p' "$out")
[ "$choices_before" = 0 ] || fail "verwacht nog geen keuzes, gevonden: $choices_before"
api kies resultaat_voor_belasting 2025 2895000002 "Proef: andere waarde" || fail "keuze exit $rc"
expect "HTTP 422"
expect "gewijzigd sinds het laden"
api overzicht || fail "overzicht exit $rc"
expect "KEUZES 0"
api kies resultaat_voor_belasting 2025 2895000001 "Proef: documentcorrectie" || fail "keuze exit $rc"
expect "HTTP 201"
expect "\"value\": \"2895000001\""
expect "\"source\": \"document\""
choice_id=$(sed -n 's/^{"id": "\([0-9a-f-]\{36\}\)".*/\1/p' "$out")
[ -n "$choice_id" ] || fail "geen keuze-ID van de API"
api overzicht || fail "overzicht exit $rc"
expect "ACTUELE KEUZE resultaat_voor_belasting 2025 $choice_id 2895000001: Proef: documentcorrectie"
expect "REGEL resultaat_voor_belasting 2025 conflict bruikbaar aandacht=geen"

begin "Snapshot met de keuze; andere waarden blijven beschikbaar"
run dc exec -T api aimm snapshot maken "$security_id" --peildatum 2026-03-31 ||
    fail "snapshot maken exit $rc"
snapshot_id=$(sed -n 's/^Snapshot \([0-9a-f-]\{36\}\) (nieuw): .*/\1/p' "$out")
[ -n "$snapshot_id" ] && [ "$snapshot_id" != "$first_snapshot_id" ] ||
    fail "verwacht een nieuw snapshot-ID met de keuze"
run dc exec -T api aimm snapshot toon "$security_id" "$snapshot_id" || fail "snapshot toon exit $rc"
expect "  resultaat_voor_belasting boekjaar 2025: 2895000001 EUR — keuze $choice_id: Proef: documentcorrectie (document 2895000001 (waarneming $pretax_id, $pdf_name p. 3))"
expect "  netto_omzet boekjaar 2024: 89356000000.0 EUR — bevestigd: esef 89356000000.0 (filing $filing, "
# De CLI noemt alleen afwijkingen; een beschikbare combinatie staat er niet tussen.
expect_not "resultaat_voor_belasting (V) boekjaar 2025: "
expect_not "netto_omzet (V) boekjaar 2024: "
chosen_line=$(grep -F -- "  resultaat_voor_belasting boekjaar 2025: " "$out")
say "KEUZE resultaat_voor_belasting 2025: 2895000001 EUR; document; Proef: documentcorrectie"

begin "Herimport van ESEF-filing $filing (gratis) en hetzelfde snapshot"
run dc run --rm -T api aimm import esef "$security_id" --filing "$filing" --force ||
    fail "herimport esef exit $rc"
expect "Import esef filing $filing (boekjaar tot 2025-12-28): "
run dc exec -T api aimm snapshot maken "$security_id" --peildatum 2026-03-31 ||
    fail "snapshot maken exit $rc"
expect "Snapshot $snapshot_id (bestaand): peildatum 2026-03-31"
api overzicht || fail "overzicht exit $rc"
expect "ACTUELE KEUZE resultaat_voor_belasting 2025 $choice_id 2895000001: Proef: documentcorrectie"
say "HERIMPORT: zelfde snapshot-ID"

begin "Keuze en afwijkende waarneming intrekken: ESEF telt weer automatisch"
run dc exec -T api aimm keuze intrekken "$security_id" "$choice_id" \
    --reden "Proef: keuze intrekken" || fail "keuze intrekken exit $rc"
expect "Ingetrokken: keuze $choice_id: resultaat_voor_belasting boekjaar 2025"
api post "/observations/$pretax_id/withdrawal" '{"reason":"Proef: afwijkende waarneming intrekken"}' ||
    fail "intrekken via de API exit $rc"
expect "HTTP 200"
run dc exec -T api aimm bevestiging "$security_id" || fail "bevestiging exit $rc"
expect "resultaat_voor_belasting boekjaar 2025: leidend — ESEF telt automatisch, zonder keuze"
run dc exec -T api aimm snapshot maken "$security_id" --peildatum 2026-03-31 ||
    fail "snapshot maken exit $rc"
restored_id=$(sed -n 's/^Snapshot \([0-9a-f-]\{36\}\) (\(nieuw\|bestaand\)): .*/\1/p' "$out")
[ -n "$restored_id" ] && [ "$restored_id" != "$snapshot_id" ] ||
    fail "verwacht een ander snapshot-ID na het intrekken"
run dc exec -T api aimm snapshot toon "$security_id" "$restored_id" || fail "snapshot toon exit $rc"
expect "  resultaat_voor_belasting boekjaar 2025: 2895000000.0 EUR — bevestigd: esef 2895000000.0 (filing $filing, "
expect "  netto_omzet boekjaar 2024: 89356000000.0 EUR — bevestigd: esef 89356000000.0 (filing $filing, "
say "HERSTEL resultaat_voor_belasting 2025: 2895000000 EUR; ESEF automatisch"
run dc exec -T api aimm snapshot toon "$security_id" "$snapshot_id" || fail "snapshot toon exit $rc"
expect "$chosen_line"
say "HISTORIE: eerder snapshot ongewijzigd"

begin "Weigeringen zonder opslag: leidend, bevestigd en zonder reden, via CLI en API"
api overzicht || fail "overzicht exit $rc"
choices_before=$(sed -n 's/^KEUZES \([0-9]*\)$/\1/p' "$out")
[ -n "$choices_before" ] || fail "geen aantal keuzes"
if run dc exec -T api aimm keuze vastleggen "$security_id" --begrip resultaat_voor_belasting \
    --periode 2025 --bron esef --reden "Proef: leidend"; then
    fail "keuze bij leidend had moeten falen"
fi
expect "is leidend: de ESEF-waarde telt automatisch; geen keuze nodig"
api post /choices '{"concept":"resultaat_voor_belasting","period":"2025","source":"esef","reason":"Proef: leidend"}' ||
    fail "keuze exit $rc"
expect "HTTP 422"
expect "geen keuze nodig"
api post /choices '{"concept":"netto_omzet","period":"2025","source":"esef","reason":"Proef: bevestigd"}' ||
    fail "keuze exit $rc"
expect "HTTP 422"
expect "bevestigd; geen keuze nodig"
api post /choices '{"concept":"netto_omzet","period":"2024","source":"esef","reason":""}' ||
    fail "keuze exit $rc"
expect "HTTP 422"
expect "Reden is verplicht"
api overzicht || fail "overzicht exit $rc"
expect "KEUZES $choices_before"
say "WEIGERING leidend: geen keuze nodig; niets opgeslagen"

begin "Snapshots via de API: maken, lijst en detail gelijk aan de CLI"
api post /snapshots '{"reference_date":"2026-03-31"}' || fail "snapshot via de API exit $rc"
expect "HTTP 200"
api_snapshot_id=$(sed -n 's/^{"id": "\([0-9a-f-]\{36\}\)".*/\1/p' "$out")
[ "$api_snapshot_id" = "$restored_id" ] ||
    fail "verwacht het ID van het laatste CLI-snapshot $restored_id, kreeg: $api_snapshot_id"
run dc exec -T api aimm snapshot toon "$security_id" || fail "snapshot toon exit $rc"
# De CLI geeft oudste eerst; de API nieuwste eerst.
cli_list=$(sed -n 's/^  \([0-9a-f-]\{36\}: .*\)/\1/p' "$out" | awk '{ line[NR] = $0 } END { for (i = NR; i > 0; i--) print line[i] }')
[ -n "$cli_list" ] || fail "geen snapshots in de CLI-lijst"
api lijst || fail "lijst exit $rc"
expect "HTTP 200"
api_list=$(sed -n 's/^SNAPSHOT //p' "$out")
[ "$api_list" = "$cli_list" ] || fail "de API-lijst wijkt af van de CLI-lijst (nieuwste eerst)"
say "LIJST: $(printf '%s\n' "$api_list" | wc -l | tr -d ' ') snapshots, nieuwste eerst, gelijk aan de CLI"
for id in "$restored_id" "$snapshot_id"; do
    run dc exec -T api aimm snapshot toon "$security_id" "$id" || fail "snapshot toon exit $rc"
    cli_head=$(grep -E '^(Snapshot |Volledigheid: |Bronregel )' "$out")
    api detail "$id" || fail "detail exit $rc"
    expect "HTTP 200"
    api_head=$(grep -E '^(Snapshot |Volledigheid: |Bronregel )' "$out")
    [ "$api_head" = "$cli_head" ] || fail "uitkomst of metadata van $id wijkt af van de CLI"
    expect "Volledigheid: onvolledig; afwijkingen ("
    case $id in
        "$restored_id")
            expect "WAARDE netto_omzet 2024 89356000000 EUR herkomst=bevestigd bronnen=esef document=nee reden=-"
            expect "WAARDE resultaat_voor_belasting 2025 2895000000 EUR herkomst=bevestigd bronnen=esef document=nee reden=-"
            expect_regex "^WAARDE afschrijvingen_amortisatie 2024 .* herkomst=bevestigd bronnen=eodhd document=nee reden=-$"
            ;;
        *)
            expect "WAARDE resultaat_voor_belasting 2025 2895000001 EUR herkomst=keuze bronnen=document document=ja reden=Proef: documentcorrectie"
            ;;
    esac
done
say "API-DETAIL netto_omzet 2024: 89356000000 EUR, bevestigd, ESEF dragend, geen documentkeuze"
say "API-DETAIL afschrijvingen_amortisatie 2024: EODHD alleen, automatisch (esef-leidend-2)"
say "API-DETAIL correctiesnapshot: resultaat_voor_belasting 2025 2895000001 EUR, keuze, Proef: documentcorrectie"
api post /snapshots '{"reference_date":"2999-12-31"}' || fail "snapshot via de API exit $rc"
expect "HTTP 422"
expect "ligt in de toekomst"
api lijst || fail "lijst exit $rc"
[ "$(sed -n 's/^SNAPSHOT //p' "$out")" = "$api_list" ] || fail "de lijst veranderde na een weigering"
api get "/snapshots/00000000-0000-0000-0000-000000000009" || fail "detail exit $rc"
expect "HTTP 404"
say "WEIGERING peildatum in de toekomst: 422, lijst ongewijzigd; onbekend ID: 404"

begin "Sleutel nergens in log of containerlogs"
dc logs --no-color api db >"$out" 2>&1 || fail_without_logs "containerlogs niet leesbaar"
grep -qF -- "$EODHD_API_KEY" "$out" && fail_without_logs "de sleutel staat in een containerlog"
grep -qF -- "$EODHD_API_KEY" "$log" && fail_without_logs "de sleutel staat in het verify-log"
say "Sleutel niet gevonden"

source_commit end
say "VERIFICATIE GESLAAGD: bronregel esef-leidend-4 met filing $filing, EODHD-fundamentals $code, telling, controles, documentconflict, keuze, herstel en onveranderlijke snapshots via CLI en API (jaarverslag SHA-256 $pdf_sha)"
