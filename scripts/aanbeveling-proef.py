"""Gerichte ketenfixture: volledig advies via de echte opslagroute, per runsnapshot gedekt.

Dit bestand gaat via stdin naar de proefcontainer en wordt niet door AIMM geïmporteerd.
De bron is een snapshotpassage van de run (documentketen 4b), onder dezelfde bronregel als de
aanbevelingsopdracht. Heeft het snapshot geen vindbaar citaat, dan is er geen geldige bron: de
fixture meldt dat en legt niets vast (aparte afhandeling valt buiten 4b).
"""

import sys
from uuid import UUID

from aimm.application.analysis_decisions import aanbeveling_vastleggen
from aimm.application.aanbeveling_invoer import lees_aanbeveling
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings

runtime = Runtime(load_settings())
try:
    with runtime.dossier() as dossier:
        run = dossier.analytics.toon(UUID(sys.argv[1]))
        security = dossier.securities.get_security(run.effect_id)
        snapshot = dossier.evidence.snapshot(security.company_id, run.snapshot_id)
        passages = dossier.evidence.snapshot_passages(security.id, snapshot)
    if not passages:
        print("GEEN SNAPSHOTPASSAGE: run", run.id, "heeft geen vindbaar snapshotcitaat;",
              "geen advies vastgelegd")
        sys.exit()
    passage = passages[0].passage
    bron = {"document_id": str(passage.document_id), "positie": passage.position}
    deel = {"tekst": "Proef: modelaannames afzonderlijk van de bron beoordelen.", "bronnen": [bron]}
    raw = {"uitkomst": "HOUDEN", "these": "Proef: " + sys.argv[2],
           "dragende_aannames": [{"aanname": sys.argv[3], "anker": "Modeluitkomst van deze run",
                "bereik": "De modelhorizon", "tegenbewijs": sys.argv[4],
                "omslagvoorwaarde": "Het margepad wordt niet gehaald", "bronnen": [bron]}],
           "tegenbewijs": sys.argv[4], "auteur": "AIMM-ketenproef",
           "onderbouwing": {"kwaliteitsoordeel": deel, "kans": deel, "risico": deel,
                "afwijking": deel}}
    advies = aanbeveling_vastleggen(runtime.dossier, run.id, lees_aanbeveling(raw))
    print("Aanbeveling", advies.id, "bron snapshotpassage op", run.opgeloste_invoer["snapshot_peildatum"])
finally:
    runtime.dispose()
