"""Importeer marktbronnen, maak een snapshot op vandaag en toets Eerste analyse."""

# ruff: noqa: S101, S310 — proefasserties, uitsluitend de vaste lokale API

import json
import os
import sys
import time
import urllib.request
from datetime import UTC, datetime
from decimal import Decimal
from typing import cast
from uuid import UUID

from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.evidence.api import is_market_concept
from aimm.evidence.catalog import MARKET_KEYS
from aimm.evidence.contracts import MarketConversion, MarketProof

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
    peildatum = datetime.now(UTC).date().isoformat()
    request("/marktimports", {})
    deadline = time.monotonic() + 1200
    while True:
        taak = request("/marktimports")["taak"]
        if taak["status"] != "bezig":
            break
        assert time.monotonic() < deadline, "Marktimport overschrijdt 1200 seconden"
        time.sleep(2)
    assert taak["status"] == "geslaagd", taak
    made = request("/snapshots", {"reference_date": peildatum})
    stand = request("/eerste-analyse")
    assert stand["snapshot_id"] == made["id"] and not request("/analyses"), stand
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
    assert snapshot_id == opdracht["snapshot_id"] and snapshot_id == stand["snapshot_id"]
    snapshot = request("/snapshots/" + snapshot_id)
    assert snapshot["reference_date"] == peildatum
    documenten = {d["id"]: d for d in request("/documents?snapshot_id=" + snapshot_id)}
    with runtime.dossier() as dossier:
        observed = [
            o for o in dossier.evidence.manual_observations(company) if is_market_concept(o.concept)
        ]
    assert len(observed) == len(MARKET_KEYS) and {o.concept for o in observed} == MARKET_KEYS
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
        bewijs = dict(line.split(": ", 1) for line in observation.reason.splitlines()[-4:])
        proof = MarketProof(
            bewijs["Brongetal"],
            bewijs["Broncontext"],
            bewijs["Kolom"] or None,
            cast(MarketConversion, bewijs["Omzetting"].replace(" ", "_")),
        )
        with runtime.evidence() as evidence:
            checked = evidence.market_source_passage(
                effect_id, observation.document_id, proof, str(observation.value)
            )
        assert checked.position == observation.position, observation.concept
        if observation.concept == "ongeleverde_sectorbeta":
            assert proof.context == "Retail (Grocery and Food)", proof
            assert proof.column == "Unlevered beta", proof
            assert passage["text"].strip(" |\n").startswith("Retail (Grocery and Food) |"), passage
        if observation.concept == "wettelijk_belastingtarief":
            assert observation.value == Decimal("0.258")
            assert proof.source_number.replace(",", ".").strip() == "25.8%", proof
            assert "2e schijf" in proof.context and "2026" in passage["text"]
            assert "200.000" in passage["text"] and "Tabel 26" in passage["text"]
            assert "/c3d48c04-1009-4ffe-a54b-cebf13427ab5/file" in url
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
