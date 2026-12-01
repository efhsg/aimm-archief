"""Toets de live eerste analyse vanaf nul marktwaarnemingen, met opgehaalde bewijsbronnen."""

# ruff: noqa: S101, S310 — proefasserties, uitsluitend de vaste lokale API

import json
import os
import sys
import time
import urllib.request
from decimal import Decimal
from uuid import UUID

from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.evidence.api import is_market_concept
from aimm.evidence.catalog import MARKET_KEYS

effect_id = UUID(sys.argv[1])
base = "http://127.0.0.1:8000/api/v1/securities/" + str(effect_id)
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}


def request(path, data=None):
    req = urllib.request.Request(
        base + path,
        headers=headers | {"Content-Type": "application/json"},
        data=None if data is None else json.dumps(data).encode(),
        method="POST" if data is not None else "GET",
    )
    with urllib.request.urlopen(req, timeout=180) as response:
        return json.load(response)


runtime = Runtime(load_settings())
try:
    with runtime.dossier() as dossier:
        company = dossier.securities.get_security(effect_id).company_id
        assert not [
            o for o in dossier.evidence.manual_observations(company) if is_market_concept(o.concept)
        ], "Verwacht nul marktwaarnemingen bij aanvang"
    stand = request("/eerste-analyse")
    assert stand["snapshot_id"] and not request("/analyses"), stand
    peildatum = stand["peildatum"]
    request("/eerste-analyse", {})
    deadline = time.monotonic() + 1200
    while True:
        opdracht = request("/eerste-analyse")["opdracht"]
        if opdracht["status"] != "bezig":
            break
        assert time.monotonic() < deadline, "Eerste analyse overschrijdt 1200 seconden"
        time.sleep(2)
    assert opdracht["status"] == "gereed", opdracht
    run = request("/analyses/" + opdracht["run_id"])
    snapshot_id = run["snapshot_id"]
    assert snapshot_id == opdracht["snapshot_id"] and snapshot_id != stand["snapshot_id"]
    snapshot = request("/snapshots/" + snapshot_id)
    assert snapshot["reference_date"] == peildatum
    documenten = {d["id"]: d for d in request("/documents?snapshot_id=" + snapshot_id)}
    with runtime.dossier() as dossier:
        observed = [
            o for o in dossier.evidence.manual_observations(company) if is_market_concept(o.concept)
        ]
    assert len(observed) == 5 and {o.concept for o in observed} == MARKET_KEYS
    waarden = {v["concept"]: v for v in snapshot["values"] if v["concept"] in MARKET_KEYS}
    assert set(waarden) == MARKET_KEYS
    for observation in observed:
        value = waarden[observation.concept]
        assert Decimal(value["value"]) == observation.value
        source = value["sources"][0]
        assert source["document_id"] == str(observation.document_id)
        assert source["position"] == observation.position
        assert observation.period_end.isoformat() <= peildatum
        document = documenten[str(observation.document_id)]
        assert document["source_type"] == "statistiek"
        assert document["extraction"]["status"] == "gereed"
        url = document["origins"][0]["requested_url"]
        assert url.startswith("https://"), url
        passage = request(f"/documents/{document['id']}/passages/{observation.position}")
        brongetal = observation.reason.rsplit(" Brongetal: ", 1)[1].removesuffix(".")
        assert brongetal in passage["text"], (observation.concept, brongetal)
        print(
            "MARKTWAARDE",
            observation.concept,
            observation.value,
            observation.period_end.isoformat(),
            url,
            "passage",
            observation.position,
            flush=True,
        )
    assert Decimal(waarden["wettelijk_belastingtarief"]["value"]) == Decimal("0.258")
    print("MARKTAANVULLING GETOETST", snapshot_id, opdracht["run_id"], flush=True)
finally:
    runtime.dispose()
