"""Ahold-ketenstap marktinvoer: één snapshot, de ouderinvoer zonder markt, CLI en runpagina."""

# ruff: noqa: S101, S310, S603, S607 — proef, lokale API en vaste CLI met UUID-argumenten

import json
import os
import subprocess
import sys
import urllib.request
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID

from aimm.analytics.runs import json_tekst, lees_document
from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings

effect = UUID(sys.argv[1])
aannames = lees_document(sys.stdin.read())
aannames.pop("markt")
runtime = Runtime(load_settings())
try:
    snapshot = use_cases.make_snapshot(
        runtime.securities, runtime.evidence, effect, date(2026, 11, 28), datetime.now(UTC)
    ).snapshot
    dag = snapshot.reference_date.isoformat()
    aannames["p0"] = {"snapshot": "slotkoers", "datum": dag}
    aannames["opening"]["aandelen"] = {"snapshot": "aandelen_uitstaand", "datum": dag}
    opdracht = subprocess.run(
        ["aimm", "analyse", "run", "--effect", str(effect), "--snapshot", str(snapshot.id)],
        input=json_tekst(aannames, behoud_schaal=True),
        text=True,
        capture_output=True,
        check=True,
    )
    print(opdracht.stdout, end="", flush=True)
    run_id = UUID(opdracht.stdout.split()[1])
    with runtime.dossier() as dossier:
        run = dossier.analytics.toon(run_id)
        assert "markt" not in run.aannames
        markt = run.opgeloste_invoer["waarden"]["markt"]
        assert dossier.evidence.snapshot(snapshot.company_id, snapshot.id) == snapshot
        assert dossier.analytics.herhaal(run_id) == ()
    for veld in ("rf", "beta", "erp", "indexrendement"):
        bron = markt[veld]
        assert bron["bron"] and bron["peildatum"], (veld, bron)
        print("MARKTINVOER", veld, json_tekst(bron), flush=True)
    schuld = next(
        v
        for v in snapshot.values
        if v.concept == "bruto_schuld_totaal" and v.on_date == date(2025, 12, 28)
    )
    koers = next(
        v
        for v in snapshot.values
        if v.concept == "slotkoers" and v.on_date == snapshot.reference_date
    )
    aandelen = next(
        v
        for v in snapshot.values
        if v.concept == "aandelen_uitstaand" and v.on_date == snapshot.reference_date
    )
    ongeleverd = next(v for v in snapshot.values if v.concept == "ongeleverde_sectorbeta")
    tarief = next(v for v in snapshot.values if v.concept == "wettelijk_belastingtarief")
    verwacht = ongeleverd.value * (
        1 + (1 - tarief.value) * schuld.value / (koers.value * aandelen.value)
    )
    assert abs(markt["beta"]["waarde"] / verwacht - 1) <= Decimal(".005")
    print("BETABEREKENING", markt["beta"]["bron"], flush=True)
    request = urllib.request.Request(
        f"http://127.0.0.1:8000/api/v1/securities/{effect}/analyses/{run_id}",
        headers={"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]},
    )
    with urllib.request.urlopen(request, timeout=180) as response:
        detail = json.load(response)
    getoond = detail["omgekeerde_toets"]["vaste_invoer"]["markt"]
    for veld in ("rf", "beta", "erp", "indexrendement"):
        assert Decimal(getoond[veld]["waarde"]) == markt[veld]["waarde"]
        assert getoond[veld]["bron"] == markt[veld]["bron"]
    print("MARKTINVOERRUN", run_id, flush=True)
finally:
    runtime.dispose()
