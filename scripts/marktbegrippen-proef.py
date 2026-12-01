"""Leg aangeleverde marktbronnotities lokaal vast en volg ze via het snapshot naar de tekst."""

# ruff: noqa: S101, S310 — proefasserties, uitsluitend de vaste lokale API

import json
import os
import sys
import time
import urllib.parse
import urllib.request
from decimal import Decimal

base = "http://127.0.0.1:8000/api/v1/securities/" + sys.argv[1]
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}


def request(path, data=None, *, content=None):
    body = content if content is not None else None if data is None else json.dumps(data).encode()
    media = "text/plain" if content is not None else "application/json"
    req = urllib.request.Request(base + path, data=body, headers=headers | {"Content-Type": media})
    with urllib.request.urlopen(req, timeout=180) as response:
        return json.load(response)


PUBLICATIEDAGEN = {
    "risicovrije_rente": "2026-11-19",
    "erp": "2026-11-01",
    "ongeleverde_sectorbeta": "2026-01-09",
    "wettelijk_belastingtarief": "2025-12-17",
    "impliciet_indexrendement": "2026-03-10",
}

sources = json.loads(sys.argv[2])
for source in sources:
    query = urllib.parse.urlencode(
        {
            "filename": source["concept"] + ".txt",
            "source_type": "statistiek",
            "source_url": source["source_url"],
        }
    )
    added = request("/documents?" + query, content=source["text"].encode())
    deadline = time.monotonic() + 60
    while True:
        document = next(d for d in request("/documents") if d["id"] == added["id"])
        extraction = document["extraction"]
        if extraction and extraction["status"] == "gereed":
            break
        if time.monotonic() >= deadline or (extraction and extraction["status"] != "bezig"):
            sys.exit("Marktbron niet uitgelezen: " + source["concept"])
        time.sleep(0.25)
    observed = request(
        "/observations",
        {key: source[key] for key in ("concept", "period", "value", "reason")}
        | {"document_id": document["id"], "position": 1},
    )
    assert observed["document_id"] == document["id"]

snapshot = request("/snapshots", {"reference_date": "2026-11-28"})
snapshot = request("/snapshots/" + snapshot["id"])
for source in sources:
    value = next(v for v in snapshot["values"] if v["concept"] == source["concept"])
    assert abs(Decimal(value["value"]) / Decimal(source["value"]) - 1) <= Decimal("0.005"), value
    assert value["on_date"] == PUBLICATIEDAGEN[source["concept"]], value
    row = next(r for r in snapshot["completeness"] if r["concept"] == source["concept"])
    assert (row["status"], row["on_date"]) == ("beschikbaar", PUBLICATIEDAGEN[source["concept"]]), (
        row
    )
    evidence = value["sources"][0]
    document = next(d for d in request("/documents") if d["id"] == evidence["document_id"])
    assert document["origins"][0]["requested_url"] == source["source_url"]
    passage = request(f"/documents/{document['id']}/passages/{evidence['position']}")
    assert passage["text"] == source["text"]
    print(
        "MARKTBEGRIP",
        source["concept"],
        value["value"],
        value["on_date"],
        document["filename"],
        "passage",
        evidence["position"],
        flush=True,
    )
print("MARKTBEGRIPPEN GETOETST", snapshot["id"], flush=True)
