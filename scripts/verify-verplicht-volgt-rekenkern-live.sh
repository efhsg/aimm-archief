#!/bin/sh
# Live-proef van verplicht-volgt-rekenkern (spec 41), alleen op aanvraag of bij de acceptatie,
# met de code van deze werkboom; nooit aimm-dev. Geen EODHD en geen modelbeurt: alleen gratis
# ESEF-filings uit filings.xbrl.org.
#
# 1. ASML (esef 724500Y6DUVHQD6OXN27, filing 23718): via Bevestiging betaalde_rente_buiten_cfo
#    uit ESEF 2023 137,8, 2024 160,0 en 2025 114,5 mln EUR (tolerantie 0,5%), `required` waar
#    alleen voor 2025; elke rij met `required` waar is een combinatie uit resultaat 3 (dus geen
#    optioneel begrip en geen boekjaar vóór 2025). Daarna een snapshot op vandaag: de
#    verzameling (begrip, periode) met verplichting V is precies die uit resultaat 3.
# 2. Heineken (esef 724500K5PTPSST86UQ23, filing 23635): betaalde_rente_buiten_cfo 2025 is 0
#    uit ESEF.
# Met --acceptatie (of --keep) blijft de omgeving draaien voor de eigenaar: ASML en Heineken →
# Bevestiging.
#
# Gebruik: sh scripts/verify-verplicht-volgt-rekenkern-live.sh [--keep | --acceptatie]
# Log: artifacts/verify-verplicht-volgt-rekenkern-live-<UTC>.log.
set -u
usage() {
    echo 'Gebruik: sh scripts/verify-verplicht-volgt-rekenkern-live.sh [--keep | --acceptatie]' >&2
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
verify_name=verify-verplicht-volgt-rekenkern-live
. "$(dirname "$0")/verify-live-lib.sh"

asml='{"company_name":"ASML Holding N.V.","name":"ASML","isin":"NL0010273215","share_class":"Gewoon","listings":[{"exchange":"XAMS","symbol":"ASML","currency":"EUR","quote_unit":"1","provider_identifiers":[{"provider":"esef","code":"724500Y6DUVHQD6OXN27","valid_from":"2020-01-01"}]}]}'
heineken='{"company_name":"Heineken N.V.","name":"Heineken","isin":"NL0000009165","share_class":"Gewoon","listings":[{"exchange":"XAMS","symbol":"HEIA","currency":"EUR","quote_unit":"1","provider_identifiers":[{"provider":"esef","code":"724500K5PTPSST86UQ23","valid_from":"2020-01-01"}]}]}'

# De API van het dossier, met de sleutel van de API-container. argv[1] is het effect-ID of
# "nieuw" (dan argv[3] de body), argv[2] het commando. Uitvoer per regel, velden met |:
#   effect     "EFFECT|<id>"
#   asml       per rentejaar "RENTE|<jaar>|<mln>|<required>|<bronpad>", "VERPLICHT-RIJEN|<n>";
#              daarna "SNAPSHOT|<id>|<peildatum>|<aantal V>"; exit 1 bij een afwijking
#   heineken   "RENTE|2025|<mln>|<required>|<bronpad>"; exit 1 als die geen 0 uit ESEF is
api_code='
import json, os, sys, urllib.error, urllib.request
from datetime import date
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
def rows():
    status, body = call("GET", base + "/confirmation")
    if status != 200:
        sys.exit("bevestiging niet te lezen: HTTP " + str(status))
    return body["rows"]
def label(row):
    return row["period"]["label"] if row["period"] else row["on_date"]
def interest(found, year, millions):
    row = next((r for r in found if r["concept"] == "betaalde_rente_buiten_cfo"
        and label(r) == year), None)
    values = [] if row is None else [v for v in row["values"] if v["source"] == "esef"]
    for value in values:
        line("RENTE", year, Decimal(value["value"]) / 1000000, row["required"], value["source_path"])
    if not values:
        return [year + ": geen ESEF-waarde voor betaalde_rente_buiten_cfo"]
    errors = []
    expected = millions * 1000000
    for value in values:
        amount = Decimal(value["value"])
        off = amount != 0 if expected == 0 else abs(amount - expected) / expected > Decimal("0.005")
        if off or value["currency"] != "EUR":
            errors.append(year + ": " + value["value"] + " " + value["currency"]
                + ", verwacht " + str(millions) + " mln EUR")
    return errors
# Resultaat 3: per periodesoort de verplichte begrippen.
YEAR = ("netto_omzet bedrijfsresultaat_ifrs afschrijvingen_amortisatie aandelengebaseerde_beloning "
    "rentelasten_totaal rentebaten resultaat_voor_belasting belastinglast "
    "nettowinst_gewone_aandeelhouders betaalde_rente_buiten_cfo operationele_kasstroom capex_totaal "
    "leasebetalingen mutatie_werkkapitaal").split()
END = ("liquide_middelen voorraden handelsvorderingen schulden_aan_leveranciers bruto_schuld_totaal "
    "minderheidsbelangen kortlopende_beleggingen").split()
REFERENCE = ["aandelen_uitstaand", "slotkoers"]
def expected(reference_date):
    return ({(c, "2025") for c in YEAR} | {(c, "2025-12-31") for c in END}
        | {(c, reference_date) for c in REFERENCE})
if command == "effect":
    status, security = call("POST", root, json.loads(args[0]))
    if status not in (200, 201):
        sys.exit("effect niet aangemaakt: HTTP " + str(status))
    line("EFFECT", security["id"])
elif command == "asml":
    found = rows()
    errors = []
    for year, millions in (("2023", Decimal("137.8")), ("2024", Decimal("160.0")),
            ("2025", Decimal("114.5"))):
        errors += interest(found, year, millions)
    # Bevestiging toont op vandaag: alleen combinaties uit resultaat 3 zijn vereist.
    allowed = expected(date.today().isoformat())
    required = {(r["concept"], label(r)) for r in found if r["required"]}
    line("VERPLICHT-RIJEN", len(required))
    errors += ["required waar buiten resultaat 3: %s %s" % key for key in sorted(required - allowed)]
    rente = {label(r): r["required"] for r in found if r["concept"] == "betaalde_rente_buiten_cfo"}
    if rente.get("2025") is not True:
        errors.append("betaalde_rente_buiten_cfo 2025 is niet required")
    status, snapshot = call("POST", base + "/snapshots", {"reference_date": date.today().isoformat()})
    if status not in (200, 201):
        sys.exit("snapshot niet gemaakt: HTTP " + str(status) + " " + json.dumps(snapshot))
    combinations = {(c["concept"], c["period"]["label"] if c["period"] else c["on_date"])
        for c in snapshot["completeness"] if c["obligation"] == "V"}
    line("SNAPSHOT", snapshot["id"], snapshot["reference_date"], len(combinations))
    want = expected(snapshot["reference_date"])
    errors += ["V buiten resultaat 3: %s %s" % key for key in sorted(combinations - want, key=str)]
    errors += ["V ontbreekt: %s %s" % key for key in sorted(want - combinations, key=str)]
    if errors:
        sys.exit("; ".join(errors))
elif command == "heineken":
    errors = interest(rows(), "2025", Decimal(0))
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

begin "ASML aanmaken en ESEF-filing 23718 importeren (gratis)"
api nieuw effect "$asml"
asml_id=$(effect_id)
[ -n "$asml_id" ] || fail "geen effect-ID voor ASML"
run dc run --rm -T api aimm import esef "$asml_id" --filing 23718 || fail "import esef ASML exit $rc"

begin "ASML: rente uit ESEF, required alleen voor resultaat 3, snapshot met precies resultaat 3 als V"
api "$asml_id" asml
grep -E '^(RENTE|VERPLICHT-RIJEN|SNAPSHOT)\|' "$out" | stamp
say "EIS ASML betaalde rente 2023-2025 uit ESEF, required alleen 2025: GESLAAGD"
say "EIS ASML-snapshot V precies resultaat 3: GESLAAGD"

begin "Heineken aanmaken en ESEF-filing 23635 importeren (gratis)"
api nieuw effect "$heineken"
heineken_id=$(effect_id)
[ -n "$heineken_id" ] || fail "geen effect-ID voor Heineken"
run dc run --rm -T api aimm import esef "$heineken_id" --filing 23635 || fail "import esef Heineken exit $rc"

begin "Heineken: betaalde rente buiten CFO 2025 is 0 uit ESEF"
api "$heineken_id" heineken
grep -E '^RENTE\|' "$out" | stamp
say "EIS Heineken betaalde rente 2025 0 uit ESEF: GESLAAGD"

source_commit end
say "VERIFICATIE GESLAAGD: ASML (filing 23718) en Heineken (filing 23635)"
if [ "$mode" = keep ]; then
    must dc up -d --wait web
    say "Dossier ASML: $origin/aandelen/$asml_id (Bevestiging)"
    say "Dossier Heineken: $origin/aandelen/$heineken_id (Bevestiging)"
    keep_project
fi
