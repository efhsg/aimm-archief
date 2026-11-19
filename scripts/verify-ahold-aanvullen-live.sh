#!/bin/sh
# Proef voor catalogus 13 in een leeg wegwerpproject, met echte AD.AS-data en Claude.
# Start vanuit de runworktree met sh scripts/verify-ahold-aanvullen-live.sh.
set -eu
[ "$#" -eq 0 ] || exit 2
worktree_env=$(dirname "$0")/../.env
eodhd_key=$(sed -n 's/^EODHD_API_KEY=//p' "$worktree_env" | tail -n 1)
claude_token=$(sed -n 's/^CLAUDE_CODE_OAUTH_TOKEN=//p' "$worktree_env" | tail -n 1)
[ -n "$eodhd_key" ] && [ -n "$claude_token" ] || {
    echo "EODHD_API_KEY of CLAUDE_CODE_OAUTH_TOKEN ontbreekt in de worktree-.env." >&2
    exit 2
}
verify_name=verify-ahold-aanvullen-live
. "$(dirname "$0")/verify-live-lib.sh"
EODHD_API_KEY=$eodhd_key
CLAUDE_CODE_OAUTH_TOKEN=$claude_token
AIMM_AI_PROVIDER=claude
export EODHD_API_KEY CLAUDE_CODE_OAUTH_TOKEN AIMM_AI_PROVIDER

source_commit start
begin "Lege database en API"
create_project
must dc build db api
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api

api='
import json, os, sys, time, urllib.request
from decimal import Decimal

base = "http://127.0.0.1:8000/api/v1/securities"
def request(path="", data=None):
    headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(base + path, headers=headers,
        data=None if data is None else json.dumps(data).encode())
    with urllib.request.urlopen(req, timeout=180) as answer:
        return json.load(answer)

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
command = sys.argv[2]
if command == "kwartalen":
    proposals = request("/fiscal-calendar")["quarter_proposals"]
    assert len(proposals) == 24, len(proposals)
    for proposal in proposals:
        request("/fiscal-calendar", {"kind": "kwartaal",
            **{key: proposal[key] for key in ("label", "start", "end")}})
elif command == "document":
    url = sys.argv[3]
    document = request("/documents/url", {"url": url, "source_type": "kwartaalbericht"})
    deadline = time.monotonic() + 900
    while time.monotonic() < deadline:
        found = next(d for d in request("/documents") if d["id"] == document["id"])
        extraction, run = found["extraction"], found["figures"]
        if extraction and extraction["status"] not in ("bezig", "gereed"):
            sys.exit("Tekstextractie mislukt: " + url)
        if run and run["status"] != "bezig":
            print("DOCUMENT", url, found["id"], found["sha256"], flush=True)
            print("LEESRUN", run["status"], run["accepted"], run["rejected"],
                  run["reason"], flush=True)
            if run["status"] != "gereed":
                sys.exit("Documentlezing mislukt: " + url)
            break
        time.sleep(5)
    else:
        sys.exit("Documentlezing overschreed 900 seconden: " + url)
elif command == "snapshot":
    rows = request("/confirmation")["rows"]
    by_key = {(r["concept"], r["period_label"]): r["required"] for r in rows}
    assert by_key["netto_omzet", "2025"] is True
    assert by_key["netto_omzet", "2025-Q1"] is False
    assert by_key["leaseaflossingen", "2025"] is False
    assert all(r["concept"] != "capex_onderhoud_groei" for r in rows)
    pension = next(r for r in rows if r["concept"] == "pensioenverplichtingen"
                   and r["on_date"] == "2025-12-28")
    if pension["status"] == "ontbrekend":
        # Q4 2025 p. 15; Note 24 van het jaarverslag specificeert de balanspost.
        digest = "175a4dce4ebf29a5ad50467077cfa7bab53be47db1d31c6e36f431d93959abbd"
        report = next(d for d in request("/documents") if d["sha256"] == digest)
        request("/observations", {
            "concept": "pensioenverplichtingen", "period": "2025", "value": "504000000",
            "currency": "EUR", "document_id": report["id"], "position": 15,
            "reason": "Balanspost pensioenverplichtingen Q4 2025, toegelicht in Note 24 "
                      "van het jaarverslag 2025; automatisch niet overgenomen.",
        })
        print("WAARNEMING pensioenverplichtingen 2025 504000000, Q4 2025 p. 15")
    datasets = request("/company-data")["datasets"]
    eod = next(row for row in datasets if row["dataset"] == "eod")
    reference_date = eod["stored_until"]
    assert reference_date, "Geen opgeslagen koersdatum"
    snapshot = request("/snapshots", {"reference_date": reference_date})
    print("SNAPSHOT", snapshot["id"], reference_date,
          snapshot["catalog_version"], snapshot["outcome"], flush=True)
    def key(row):
        return row["concept"], row["period"]["label"] if row["period"] else row["on_date"]
    values = {key(v): v for v in snapshot["values"]}
    for row in snapshot["completeness"]:
        if row["obligation"] != "V":
            continue
        value = values.get(key(row), {})
        sources = ", ".join(
            "{source} {origin} {source_path}".format(**s)
            + (" op " + s["on_date"] if s.get("on_date") else "")
            for s in value.get("sources", [])
        )
        print("V", *key(row), row["status"], row["value"], sources or " / ".join(row["reasons"]))
    current_shares = values["aandelen_uitstaand", reference_date]
    [current_source] = current_shares["sources"]
    assert current_source["source"] == "eodhd", current_source
    assert current_source["source_path"].startswith("outstandingShares.quarterly."), current_source
    assert current_source["on_date"] == "2026-09-27", current_source
    year_end = "2025-12-31"
    year_snapshot = request("/snapshots", {"reference_date": year_end})
    [shares] = [v for v in year_snapshot["values"] if key(v) == ("aandelen_uitstaand", year_end)]
    [coverage] = [r for r in year_snapshot["completeness"] if key(r) == key(shares)]
    [share_source] = shares["sources"]
    assert coverage["status"] == "beschikbaar", coverage
    assert share_source["source"] == "eodhd", share_source
    assert share_source["source_path"].startswith("outstandingShares.quarterly."), share_source
    assert share_source["on_date"] == "2025-12-28", share_source
    # Eigenaarsbesluit: toets de EODHD-kwartaalbron en werkelijke datum. Meld het
    # verschil met Q4 2025 (toelichting 8) ter inzage; het is geen afwijzingsgrond.
    published = Decimal(886877259)
    difference = abs(Decimal(shares["value"]) - published) / published
    print("AANDELEN", year_end, share_source["on_date"], share_source["source"],
          share_source["origin"], share_source["source_path"], shares["value"], published,
          f"{difference:.4%}")
    assert snapshot["catalog_version"] == 13
    operating = values["underlying_bedrijfsresultaat", "2021"]
    assert Decimal(operating["value"]) == 3331000000 and operating["currency"] == "EUR"
    assert snapshot["outcome"] == "volledig"
'
call_api() { dc exec -T api python -c "$api" "$@"; }
must call_api
security_id=$(cat "$out")

begin "EODHD-koersen, fundamentals en vijf ESEF-boekjaren importeren"
for dataset in eod fundamentals; do
    must dc run --rm -T -e EODHD_API_KEY api aimm import eodhd "$security_id" --dataset "$dataset"
done
must dc run --rm -T api aimm import esef "$security_id"

begin "Boekjaarkalender 2020–2025"
while read -r year first last; do
    must dc exec -T api aimm kalender vastleggen "$security_id" --soort boekjaar         --label "$year" --begin "$first" --einde "$last" --eodhd "$year-12-31" --bron "Ahold Q4 $year"
done <<'CALENDAR'
2020 2019-12-30 2021-01-03
2021 2021-01-04 2022-01-02
2022 2022-01-03 2023-01-01
2023 2023-01-02 2023-12-31
2024 2024-01-01 2024-12-29
2025 2024-12-30 2025-12-28
CALENDAR
must call_api "$security_id" kwartalen
# Het Q3 2026-bericht (toelichting 7) dateert de meest recente aandelenstand.
must dc exec -T api aimm kalender vastleggen "$security_id" --soort kwartaal \
    --label 2026-Q3 --begin 2026-06-29 --einde 2026-09-27 --eodhd 2026-09-30 \
    --bron "Ahold Q3 2026 interim report, toelichting 7"

begin "Q4-berichten toevoegen en per document laten lezen"
while read -r url; do
    must call_api "$security_id" document "$url"
done <<'DOCUMENTS'
https://www.aholddelhaize.com/media/qkrfrcpb/ahold-delhaize-q4-2021-summary-report.pdf
https://media.aholddelhaize.com/media/witnloxp/interim-report-q4-2022.pdf
https://media.aholddelhaize.com/media/tbpm0n3o/interim-report-q4-2023.pdf
https://media.aholddelhaize.com/media/iyrlp2fe/interim-report-q4-2024.pdf
https://media.aholddelhaize.com/media/bdsnpbxm/ahold-delhaize-q4-2025-summary-report.pdf
DOCUMENTS

begin "Bevestiging, snapshot en aandelenstand met bron en werkelijke datum"
must call_api "$security_id" snapshot
source_commit end
say "VERIFICATIE GESLAAGD"
