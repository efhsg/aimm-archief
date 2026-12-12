"""Gerichte ketenfixture: volledig advies via de echte opslagroute, per runsnapshot gedekt.

Dit bestand gaat via stdin naar de proefcontainer en wordt niet door AIMM geïmporteerd.
De bron is een snapshotpassage van de run (documentketen 4b). Alleen als het snapshot geen
vindbaar citaat heeft (een synthetische run), legt de fixture een eigen proefbron vast en geeft
die expliciet als gelezen passage door.
"""

import sys
from datetime import UTC, datetime
from uuid import UUID

from aimm.application import use_cases
from aimm.application.analysis_decisions import aanbeveling_vastleggen
from aimm.application.aanbeveling_invoer import lees_aanbeveling
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.evidence.contracts import DocumentUpload, SnapshotPassage

runtime = Runtime(load_settings())
now = lambda: datetime.now(UTC)
try:
    with runtime.dossier() as dossier:
        run = dossier.analytics.toon(UUID(sys.argv[1]))
        security = dossier.securities.get_security(run.effect_id)
        snapshot = dossier.evidence.snapshot(security.company_id, run.snapshot_id)
        passages = dossier.evidence.snapshot_passages(security.id, snapshot)
    gelezen = None
    if not passages:
        document = use_cases.add_document(runtime.securities, runtime.evidence,
            runtime.document_storage, runtime.document_file_lock, security.id,
            DocumentUpload("proefadvies.txt", "text/plain",
                           ("Synthetische proefbron; " + sys.argv[3]).encode(), "overig",
                           "Synthetische ketenproef voor adviesopslag"), now())
        extraction = use_cases.start_extraction(runtime.evidence, security.id, document.document.id, now())
        use_cases.run_extraction(runtime.evidence, runtime.document_reader, security.id,
                                 document.document.id, extraction.run_id, now)
        with runtime.evidence() as evidence:
            passage = evidence.passage(security.id, document.document.id, 1)
            gelezen_document, _ = evidence.extraction_source(security.id, document.document.id)
        assert gelezen_document.extraction is not None
        revisie = gelezen_document.extraction.text_run_id
        assert revisie is not None
        passages = (SnapshotPassage(passage, revisie, ()),)
        gelezen = {(passage.document_id, passage.position): passages[0]}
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
    advies = aanbeveling_vastleggen(runtime.dossier, run.id, lees_aanbeveling(raw), passages=gelezen)
    print("Aanbeveling", advies.id, "bron", "snapshotpassage" if gelezen is None else "proefbron",
          "op", run.opgeloste_invoer["snapshot_peildatum"])
finally:
    runtime.dispose()
