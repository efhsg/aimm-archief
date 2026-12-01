"""V8-referentie voor de rekentest van data-eisen-naar-gevoeligheid: omslagafstand per post.

Bisectie op Rasterinvoer (`backend/tests/fixtures/ahold-raster-invoer.json`, hash `907842b6…`):
per post en voor het bufferpad beide richtingen tot ±50%, de eerste waarde die de modelzone wijzigt.
Overige invoer blijft vast. Gebruikt de bestaande rekenkern en beslislogica; schrijft niets.

Draai vanuit de repository-root; het bestand gaat via stdin naar de backendomgeving:
    docker exec -i -u 1000 -w /projects/aim/aimm/backend pma_yii sh -c 'uv run --locked python -' \
        < scripts/omslagafstand-v8-proef.py
"""

import copy
from decimal import Decimal as D
from dataclasses import fields
from pathlib import Path
from aimm.analytics.runs import lees_document
from aimm.analytics._run_input import rekeninvoer
from aimm.analytics.api import bereken
from aimm.analytics.contracts import Invoer
from aimm.analytics.decision import beslis
base = lees_document(Path("tests/fixtures/ahold-raster-invoer.json").read_text())
names = {f.name for f in fields(Invoer)}
def zone(w):
    try:
        inv = rekeninvoer({k: v for k, v in w.items() if k in names}); u = bereken(inv)
        z = beslis(u.gewogen, inv.q, D(str(w["houdgrens"])))[2]
        return z.waarde or z.status
    except Exception as e: return "fout:" + str(e)[:40]
begin = zone(base); print("begin", begin)
def zet(w, pad, f):
    if pad == "buffer":
        for s in w["scenarios"]: s["bufferpad"] = [D(x)*f for x in s["bufferpad"]]
    else:
        a, b = pad.split("."); w[a][b] = D(w[a][b]) * f
posten = ["opening.cash","opening.bruto_schuld","opening.aandelen","opening.werkkapitaal","opening.omzet","ev_posten.kortlopende_beleggingen","buffer"]
for p in posten:
    best = None
    for richting in (D(-1), D(1)):
        def z(t):
            w = copy.deepcopy(base); zet(w, p, D(1) + richting*t); return zone(w)
        if z(D("0.5")) == begin: continue
        lo, hi = D(0), D("0.5")
        for _ in range(25):
            m = (lo+hi)/2
            if z(m) == begin: lo = m
            else: hi = m
        if best is None or hi < best[0]: best = (hi, richting, z(hi))
    print(f"{p:36}", "geen omslag binnen 50%" if best is None else f"{float(best[1]*best[0])*100:+.2f}% -> {best[2]}")
