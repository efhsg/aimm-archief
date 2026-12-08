"""De zwaarste proef: actuele Ahold-passages naar een echte headless aanbeveling."""

import sys
import time
from datetime import UTC, date, datetime
from uuid import UUID

from aimm.analytics.runs import lees_document
from aimm.application import aanbevelingsopdracht, nieuwe_analyse, use_cases
from aimm.application.aanbeveling_validatie import geldigheid
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_ai_settings, load_settings
from aimm.equity_intelligence.contracts import AanbevelingInput, DragendeAanname

runtime = Runtime(load_settings(), ai=load_ai_settings())
security_id = UUID(sys.argv[1])
p = date(2026, 11, 28)
try:
    snapshot = use_cases.make_snapshot(
        runtime.securities, runtime.evidence, security_id, p, datetime.now(UTC)
    ).snapshot
    ouder = use_cases.analyse_run(
        runtime.dossier,
        lees_document(sys.stdin.read()),
        effect_id=security_id,
        snapshot_id=UUID(sys.argv[2]),
    )
    made, _samenvatting, opdracht = nieuwe_analyse.nieuwe_analyse(
        runtime.dossier, security_id, ouder.run.id, snapshot.id, runtime.adviesschrijver.provider
    )
    run = made.run
    if opdracht is None:
        # Claude en Codex toetsen dezelfde analysevariant met een eigen opdracht.
        opdracht = aanbevelingsopdracht.start(
            runtime.dossier, security_id, run.id, runtime.adviesschrijver.provider
        )
    assert run.opgeloste_invoer["snapshot_peildatum"] == str(p)
    with runtime.evidence() as evidence:
        current = evidence.document_actualiteit(security_id, p)
        passages = evidence.aanbevelingspassages(security_id, p)
    assert current.status == "actueel" and current.period is not None, current
    assert current.period.label == "2026-Q3" and current.document_id is not None, current
    nieuwste_tekst = " ".join(
        q.text for q, r in passages if q.document_id == current.document_id
    ).lower()
    assert "2026" in nieuwste_tekst and (
        "q3" in nieuwste_tekst or "third quarter" in nieuwste_tekst
    )

    t0 = time.monotonic()
    aanbevelingsopdracht.uitvoer(
        runtime.dossier, opdracht, runtime.adviesschrijver, lambda _extra: None
    )  # actualiteit is hierboven bewezen
    assert time.monotonic() - t0 <= 1800
    with runtime.dossier() as dossier:
        assert dossier.opdrachten is not None
        status = dossier.opdrachten.laatste(run.id)
        assert status is not None and status.id == opdracht.id and status.status == "gereed", status
        assert status.provider == runtime.adviesschrijver.provider, status
        advies = dossier.equity_intelligence.recommendations(run.id)[0]
        assert advies.id == status.aanbeveling_id
        print("AUTEUR", advies.auteur)
        print("ADVIES", advies.uitkomst, advies.these)
        # Dezelfde contractcontrole als bij opslaan; nu op de vastgelegde velden.
        delen = {
            r.veld: {
                "tekst": r.tekst,
                "bronnen": [
                    {"document_id": str(b.document_id), "positie": b.positie} for b in r.bronnen
                ],
            }
            for r in advies.onderbouwing
        }
        geldigheid(
            run,
            AanbevelingInput(
                advies.uitkomst,
                advies.these,
                advies.dragende_aannames,
                advies.tegenbewijs,
                advies.auteur,
                onderbouwing=delen,
            ),
        )
        bronnen = [
            b for a in advies.dragende_aannames if isinstance(a, DragendeAanname) for b in a.bronnen
        ]
        alle_bronnen = bronnen + [b for r in advies.onderbouwing for b in r.bronnen]
        assert any(b.document_id == current.document_id for b in alle_bronnen)
        document, _ = dossier.evidence.extraction_source(security_id, current.document_id)
        assert any(o.final_url and "2026" in o.final_url for o in document.origins), document
        passage_map = {(q.document_id, q.position): (q, r) for q, r in passages}
        b = bronnen[0]
        citaat = dossier.evidence.citations((b.citaat_id,))[b.citaat_id]
        q, revisie = passage_map[b.document_id, b.positie]
        assert citaat.text == q.text and citaat.extraction_run == revisie
        # De vindplaats komt van het document van dit citaat, niet noodzakelijk Q3.
        cited_document, _ = dossier.evidence.extraction_source(security_id, b.document_id)
        location = (
            f"pagina {q.position}"
            if cited_document.media_type == "application/pdf"
            else f"passage {q.position}"
        )
        assert citaat.location == location
        print("CITAAT", citaat.location, citaat.extraction_run, citaat.text[:600])
        for regel in advies.onderbouwing:
            print("OORDEEL", regel.veld, regel.tekst)
        print(
            "NIEUWSTE BRON",
            current.period.label,
            document.filename,
            [o.final_url for o in document.origins],
        )
    print("AANBEVELINGSRUN", run.id, "gereed binnen", round(time.monotonic() - t0), "seconden")
finally:
    runtime.dispose()
