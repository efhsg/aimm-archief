"""Gerichte ketenfixture: volledig advies via de echte opslagroute, per runsnapshot gedekt.

Dit bestand gaat via stdin naar de proefcontainer en wordt niet door AIMM geïmporteerd.
Alleen als de proefrun geen actuele documenten heeft, vullen we synthetische proefbronnen.
"""

import sys
from datetime import UTC, date, datetime, timedelta
from uuid import UUID, uuid4

from aimm.application import use_cases
from aimm.application.analysis_decisions import aanbeveling_vastleggen
from aimm.application.aanbeveling_invoer import lees_aanbeveling
from aimm.application.aanbeveling_validatie import koersdatum
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.evidence.actualiteit import periods_until
from aimm.evidence.adapters.postgres import PostgresEvidenceStore
from aimm.evidence.contracts import DocumentUpload, FiscalPeriodInput, ReportCandidateResult, ReportSearch

runtime = Runtime(load_settings())
now = lambda: datetime.now(UTC)
try:
    with runtime.dossier() as dossier:
        run = dossier.analytics.toon(UUID(sys.argv[1]))
        security = dossier.securities.get_security(run.effect_id)
        peil = date.fromisoformat(str(run.opgeloste_invoer["snapshot_peildatum"]))
        current = dossier.evidence.document_actualiteit(security.id, peil)
        calendar = dossier.evidence.fiscal_calendar(security.company_id)
    if current.status != "actueel":
        if not calendar:
            year = peil.year - 1
            use_cases.record_fiscal_period(runtime.securities, runtime.evidence, security.id,
                FiscalPeriodInput("boekjaar", str(year), date(year, 1, 1), date(year, 12, 31),
                                  "Synthetische ketenproef"))
            with runtime.evidence() as evidence:
                calendar = evidence.fiscal_calendar(security.company_id)
        # Voorganger en nieuwste jaar, ook voor een proefdossier met alleen een jaarperiode.
        first = min(p.start for p in calendar)
        label = str(int(min(p.label[:4] for p in calendar)) - 1)
        use_cases.record_fiscal_period(runtime.securities, runtime.evidence, security.id,
            FiscalPeriodInput("boekjaar", label, first.replace(year=first.year - 1),
                              first - timedelta(days=1), "Synthetische voorganger"))
        document = use_cases.add_document(runtime.securities, runtime.evidence,
            runtime.document_storage, runtime.document_file_lock, security.id,
            DocumentUpload("proefadvies.txt", "text/plain",
                           ("Synthetische periodedekking; " + sys.argv[3]).encode(), "overig",
                           "Synthetische ketenproef voor adviesopslag"), now())
        extraction = use_cases.start_extraction(runtime.evidence, security.id, document.document.id, now())
        use_cases.run_extraction(runtime.evidence, runtime.document_reader, security.id,
                                 document.document.id, extraction.run_id, now)
        with runtime.evidence() as evidence:
            calendar = evidence.fiscal_calendar(security.company_id)
        periods = tuple(p for p in periods_until(calendar, peil) if p.end <= peil)
        search = ReportSearch(uuid4(), security.id, "gereed", now(), "codex", periods,
            finished_at=now(), candidates=tuple(ReportCandidateResult(
                "https://example.org/synthetisch", p.label, "al aanwezig",
                document_id=document.document.id) for p in periods))
        with runtime._sessions.begin() as session:
            PostgresEvidenceStore(session).start_report_search(search)
    with runtime.evidence() as evidence:
        passages = evidence.aanbevelingspassages(security.id, peil)
        current = evidence.document_actualiteit(security.id, peil)
    assert current.status == "actueel" and passages, current
    passage = next(p for p, r in passages if p.document_id == current.document_id)
    bron = {"document_id": str(passage.document_id), "positie": passage.position}
    deel = {"tekst": "Proef: modelaannames afzonderlijk van de bron beoordelen.", "bronnen": [bron]}
    raw = {"uitkomst": "HOUDEN", "these": "Proef: " + sys.argv[2],
           "dragende_aannames": [{"aanname": sys.argv[3], "anker": "Modeluitkomst van deze run",
                "bereik": "De modelhorizon", "tegenbewijs": sys.argv[4],
                "omslagvoorwaarde": "Het margepad wordt niet gehaald", "bronnen": [bron]}],
           "tegenbewijs": sys.argv[4], "auteur": "AIMM-ketenproef",
           "onderbouwing": {"kwaliteitsoordeel": deel, "kans": deel, "risico": deel,
                "afwijking": deel, "volgmoment": {**deel,
                    "datum": str(koersdatum(run) + timedelta(days=90)),
                    "drempel": {"begrip": "marge", "periode": "eerste modeljaar", "waarde": "3.4"}}}}
    advies = aanbeveling_vastleggen(runtime.dossier, run.id, lees_aanbeveling(raw))
    print("Aanbeveling", advies.id, "periodedekking", current.period.label, "op", peil)
finally:
    runtime.dispose()
