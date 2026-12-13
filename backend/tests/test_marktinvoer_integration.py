"""CLI -> snapshot -> Analytics -> PostgreSQL -> runpagina, zonder leveranciersverkeer."""

import io
import json
import sys
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
from typing import cast
from uuid import UUID

import pytest
from test_bevestiging_http_integration import _block_network
from test_evidence_normalization import fundamentals_payload
from test_market_integration import NOW, P, base, runtime, security
from test_security_identity import AHOLD
from test_waarneming_integration import _HEADERS, _calendar, _cli, _client

from aimm.analytics.run_contracts import Document
from aimm.analytics.runs import json_tekst, lees_document
from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.evidence.adapters.eodhd import EodhdClient

__all__ = ("runtime",)
pytestmark = pytest.mark.integration


def test_cli_bewaart_markt_herhaalt_en_herlaadt_voor_opvolger(  # noqa: PLR0915 — één keten
    runtime: Runtime,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    effect = security(runtime, AHOLD, "MARKT", "EUR")
    _calendar(runtime, effect)
    gegevens = fundamentals_payload(["2025-12-31"], ["2026-09-30"])
    # AF-08: bij een kwartaalopening herlevert de bèta met de kwartaalschuld.
    balans = gegevens["Financials"]["Balance_Sheet"]
    for soort, dag in (("yearly", "2025-12-31"), ("quarterly", "2026-09-30")):
        balans[soort][dag]["shortLongTermDebtTotal"] = "8021000"
    for reeks in gegevens["outstandingShares"].values():
        for rij in reeks.values():
            rij["shares"] = 1000000
    payload = json.dumps(gegevens).encode()
    imported = use_cases.import_eodhd(
        runtime.securities,
        runtime.normalization,
        runtime.import_lock,
        EodhdClient("synthetisch", "http://eodhd.test/api", lambda _: (200, payload)),
        security_id=effect,
        dataset="fundamentals",
        force=True,
        now=NOW,
    )
    assert imported.record is not None and imported.record.outcome == "published"
    client = _client(runtime)
    calls = _block_network(monkeypatch)
    aannames = lees_document(
        (Path(__file__).parent / "fixtures/analytics-aannamebestand.json").read_text()
    )
    aannames["n"] = 4
    for scenario in cast(list[Document], aannames["scenarios"]):
        jaren = cast(list[Document], scenario["jaren"])
        jaren.append(deepcopy(jaren[-1]))
        buffer = cast(list[object], scenario["bufferpad"])
        buffer.append(buffer[-1])
    expliciet = deepcopy(aannames)
    aannames.pop("markt")
    aannames["p0"] = {"snapshot": "slotkoers", "datum": P.isoformat()}
    cast(Document, aannames["opening"])["aandelen"] = {
        "snapshot": "aandelen_uitstaand",
        "datum": P.isoformat(),
    }

    def cli(*args: str, data: Document = aannames) -> tuple[int, str, str]:
        monkeypatch.setattr(sys, "stdin", io.StringIO(json_tekst(data, behoud_schaal=True)))
        return _cli(runtime, capsys, "analyse", *args)

    oud = use_cases.make_snapshot(
        runtime.securities, runtime.normalization, effect, P, NOW
    ).snapshot
    status, uit, fout = cli("run", "--effect", str(effect), "--snapshot", str(oud.id))
    assert status == 0 and "Geen oordeel" in fout and "risicovrije_rente" in fout and "2025" in fout
    gedeeltelijk = UUID(uit.split()[1])
    with runtime.dossier() as dossier:
        bewaard = dossier.analytics.toon(gedeeltelijk)
        assert bewaard.geen_oordeel == fout.strip()
        assert cast(Document, bewaard.opgeloste_invoer["waarden"])["markt"] is None
        assert dossier.analytics.herhaal(gedeeltelijk) == ()
    geweigerd = client.post(
        base(effect) + f"/analyses/{gedeeltelijk}/aanbevelingsopdracht", headers=_HEADERS
    )
    assert geweigerd.status_code == 422 and geweigerd.json()["detail"] == bewaard.geen_oordeel
    bronnen = json.loads((Path(__file__).parent / "fixtures/market-observations.json").read_text())
    for bron in bronnen:
        doc = client.post(
            base(effect) + "/documents",
            params={
                "filename": bron["concept"] + ".txt",
                "source_type": "statistiek",
            },
            content=bron["text"].encode(),
            headers=_HEADERS | {"Content-Type": "text/plain"},
        )
        assert doc.status_code == 201, doc.text
        response = client.post(
            base(effect) + "/observations",
            headers=_HEADERS,
            json={k: bron[k] for k in ("concept", "period", "value", "reason")}
            | {"document_id": doc.json()["id"], "position": 1},
        )
        assert response.status_code == 201, response.text
    snapshot = use_cases.make_snapshot(
        runtime.securities, runtime.normalization, effect, P, NOW
    ).snapshot
    voor = deepcopy(snapshot)
    status, uit, fout = cli("run", "--effect", str(effect), "--snapshot", str(snapshot.id))
    assert status == 0, fout
    run_id = UUID(uit.split()[1])
    with runtime.dossier() as dossier:
        run = dossier.analytics.toon(run_id)
        markt = cast(Document, cast(Document, run.opgeloste_invoer["waarden"])["markt"])
        assert "markt" not in run.aannames
        assert cast(Document, markt["rf"])["waarde"] == Decimal("0.035014")
        for key in ("rf", "beta", "erp", "indexrendement"):
            assert "passage 1" in str(cast(Document, markt[key])["bron"])
        beta = Decimal(str(cast(Document, markt["beta"])["waarde"]))
        assert beta == Decimal("1.03761")
    status, uit, fout = cli("herhaal", str(run_id))
    assert status == 0 and "0 verschillen" in uit, fout
    detail = client.get(base(effect) + f"/analyses/{run_id}", headers=_HEADERS)
    assert detail.status_code == 200, detail.text
    shown = detail.json()["omgekeerde_toets"]["vaste_invoer"]["markt"]
    assert Decimal(shown["beta"]["waarde"]) == beta
    assert "wettelijk_belastingtarief" in shown["beta"]["bron"]
    for key in ("rf", "beta", "erp", "indexrendement"):
        delen = cast(Document, cast(Document, markt[key])["peildatum"])
        iso = f"{delen['jaar']:04}-{delen['maand']:02}-{delen['dag']:02}"
        assert shown[key]["peildatum"] == iso
    # Een ander snapshot met latere ERP en sectorbèta levert eigen marktinvoer.
    doc = client.post(
        base(effect) + "/documents",
        params={
            "filename": "nieuwe-erp.txt",
            "source_type": "statistiek",
        },
        content=b"Nieuwe ERP 5 procent; ongeleverde sectorbeta 0,8.",
        headers=_HEADERS | {"Content-Type": "text/plain"},
    )
    assert doc.status_code == 201, doc.text
    for begrip, waarde in (("erp", ".05"), ("ongeleverde_sectorbeta", ".8")):
        response = client.post(
            base(effect) + "/observations",
            headers=_HEADERS,
            json={
                "concept": begrip,
                "period": "2026-11-27",
                "value": waarde,
                "reason": "Nieuwe publicatie",
                "document_id": doc.json()["id"],
                "position": 1,
            },
        )
        assert response.status_code == 201, response.text
    nieuw = use_cases.make_snapshot(
        runtime.securities, runtime.normalization, effect, P, NOW
    ).snapshot
    opvolger = use_cases.analyse_run(
        runtime.dossier, aannames, ouder_id=run_id, snapshot_id=nieuw.id
    ).run
    nieuwe_markt = cast(Document, cast(Document, opvolger.opgeloste_invoer["waarden"])["markt"])
    assert cast(Document, nieuwe_markt["erp"])["waarde"] == Decimal(".05")
    assert cast(Document, nieuwe_markt["beta"])["waarde"] == Decimal("1.18584")
    with runtime.dossier() as dossier:
        assert dossier.analytics.toon(run_id) == run
        assert dossier.evidence.snapshot(snapshot.company_id, snapshot.id) == voor
        assert dossier.analytics.herhaal(opvolger.id) == ()
        automatisch = dossier.analytics.nieuwe_analyse(
            effect, use_cases.snapshot_invoer(dossier, nieuw), run
        ).run
        assert cast(Document, automatisch.opgeloste_invoer["waarden"])["markt"] == nieuwe_markt
    # Ook vanaf een expliciete ouder mag een opvolger automatisch haar eigen markt krijgen.
    expliciet["p0"] = aannames["p0"]
    cast(Document, expliciet["opening"])["aandelen"] = cast(Document, aannames["opening"])[
        "aandelen"
    ]
    eerste = use_cases.analyse_run(
        runtime.dossier, expliciet, effect_id=effect, snapshot_id=oud.id
    ).run
    tweede = use_cases.analyse_run(
        runtime.dossier, expliciet, effect_id=effect, snapshot_id=oud.id
    ).run
    assert eerste.invoerhash == tweede.invoerhash and eerste.id == tweede.id
    automatisch = use_cases.analyse_run(
        runtime.dossier, aannames, ouder_id=eerste.id, snapshot_id=nieuw.id
    ).run
    assert cast(Document, automatisch.opgeloste_invoer["waarden"])["markt"] == nieuwe_markt
    assert calls == []
