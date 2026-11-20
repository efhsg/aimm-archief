#!/bin/sh
# Ahold vanaf een lege stack, met de EODHD-sleutel uit de worktree-.env.
set -eu
[ "$#" -eq 0 ] || exit 2
verify_name=verify-esef-segmenten-live
. "$(dirname "$0")/verify-live-lib.sh"

EODHD_API_KEY=$(sed -n 's/^EODHD_API_KEY=//p' .env | tail -n 1)
[ -n "$EODHD_API_KEY" ] || fail_without_logs "EODHD_API_KEY ontbreekt in de worktree-.env"
export EODHD_API_KEY

source_commit start
begin "Lege database en API"
create_project
must dc build db api
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api

api='
import json, os, sys, urllib.request
from decimal import Decimal

base = "http://127.0.0.1:8000/api/v1/securities"
def request(path="", data=None):
    headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(base + path, headers=headers,
        data=None if data is None else json.dumps(data).encode())
    with urllib.request.urlopen(req, timeout=60) as answer:
        return json.load(answer)

# Kenmerken van het demo-aandeel van `aimm seed` (DEMO_SECURITY in use_cases.py).
DEMO = {"is_fictitious": True, "company_name": "AIMM Demo", "name": "AIMM Demo-aandeel",
        "symbol": "AIMM-DEMO", "exchange": "DEMO", "currency": "EUR"}
if sys.argv[1:] == ["controleer-start"]:
    securities = request()
    demo = [s for s in securities if all(s.get(k) == v for k, v in DEMO.items())]
    if not securities:
        print("STARTSITUATIE leeg", flush=True)
    elif len(securities) == 1 and demo:
        print("STARTSITUATIE alleen demo-aandeel", demo[0]["id"], flush=True)
    else:
        sys.exit("STARTSITUATIE ongeldig: %d aandelen, %d demo; alleen leeg of het "
                 "demo-aandeel is toegestaan" % (len(securities), len(demo)))
    sys.exit(0)

if len(sys.argv) == 1:
    security = request(data={
        "company_name": "Koninklijke Ahold Delhaize N.V.", "name": "Ahold Delhaize",
        "isin": "NL0011794037", "share_class": "Gewoon", "listings": [{
            "exchange": "XAMS", "symbol": "AD", "currency": "EUR", "quote_unit": "1",
            "provider_identifiers": [
                {"provider": "esef", "code": "724500C9GNBV20UYRX36", "valid_from": "2020-01-01"},
                {"provider": "eodhd", "code": "AD.AS", "valid_from": "2020-01-01"}],
        }],
    })
    print(security["id"])
    sys.exit(0)

base += "/" + sys.argv[1]
concept = "underlying_bedrijfsresultaat"
rows = {r["period_label"]: r for r in request("/confirmation")["rows"] if r["concept"] == concept}
for year, millions in (("2021", 3331), ("2022", 3728)):
    row = rows[year]
    assert row["usable"] and row["automatic"], row
    sources = [s for s in row["values"] if s["source"] == "esef"]
    assert sources, row
    assert Decimal(sources[0]["value"]) == millions * 1000000, sources[0]
    for source in sources:
        assert source["currency"] == "EUR", source
        assert "DisclosureOfEntitysReportableSegmentsExplanatory" in source["source_path"], source
        assert " tabel " in source["source_path"], source
        print("BEVESTIGING", year, Decimal(source["value"]) / 1000000, "mln EUR",
              "ESEF", "filing", source["origin"], source["source_path"])
assert request("/documents") == []

eod = next(row for row in request("/company-data")["datasets"] if row["dataset"] == "eod")
snapshot = request("/snapshots", {"reference_date": eod["stored_until"]})
[value] = [v for v in snapshot["values"] if v["concept"] == concept
           and v["period"] and v["period"]["label"] == "2021"]
assert Decimal(value["value"]) == 3331000000 and value["currency"] == "EUR", value
assert any(s["source"] == "esef" for s in value["sources"]), value
print("SNAPSHOT", snapshot["id"], concept, "2021", value["value"], "EUR")
'
must dc exec -T api python -c "$api" controleer-start
must dc exec -T api python -c "$api"
security_id=$(cat "$out")

begin "EODHD en ESEF importeren"
for dataset in eod fundamentals; do
    run dc run --rm -T -e EODHD_API_KEY api aimm import eodhd "$security_id" --dataset "$dataset" ||
        fail_without_logs "EODHD-import $dataset exit $rc"
done
must dc run --rm -T api aimm import esef "$security_id"

begin "Boekjaarkalender 2020–2025 bevestigen"
while read -r year first last; do
    must dc exec -T api aimm kalender vastleggen "$security_id" --soort boekjaar \
        --label "$year" --begin "$first" --einde "$last" --eodhd "$year-12-31" --bron "Ahold Q4 $year"
done <<'CALENDAR'
2020 2019-12-30 2021-01-03
2021 2021-01-04 2022-01-02
2022 2022-01-03 2023-01-01
2023 2023-01-02 2023-12-31
2024 2024-01-01 2024-12-29
2025 2024-12-30 2025-12-28
CALENDAR

begin "Bevestiging en snapshot zonder document"
must dc exec -T api python -c "$api" "$security_id"
source_commit end
say "VERIFICATIE GESLAAGD"
