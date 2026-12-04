"""Proef valuta als gegeven (spec 11) met echte Shell-data, in de API-container.

aanmaken: Shell (XAMS, EUR) met de EODHD-identifier en de rapportage-identiteit die de API op
naam en ISIN voorselecteert; drukt het effect-ID. markt <id>: de stap Marktgegevens met
wisselkoers. controle <id>: snapshot op vandaag; netto-omzet 2024 uit ESEF in USD, geen
valuta-afkeuring in Bevestiging, rekenvaluta USD en P0 met exact de opgeslagen
`EURUSD.FOREX`-close op de handelsdag van de slotkoers.
"""

# ruff: noqa: S101, S310 — proefasserties, uitsluitend de vaste lokale API

import json
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

API = "http://127.0.0.1:8000/api/v1/securities"
OMZET_2024 = Decimal(284312000000)  # Shell Annual Report 2024, Revenue, mln USD


def request(path: str, data: object = None) -> object:
    req = urllib.request.Request(
        API + path,
        headers={
            "Authorization": "Bearer " + os.environ["AIMM_API_KEY"],
            "Content-Type": "application/json",
        },
        data=None if data is None else json.dumps(data).encode(),
        method="GET" if data is None else "POST",
    )
    with urllib.request.urlopen(req, timeout=180) as answer:
        return json.load(answer)


def aanmaken() -> None:
    security = request(
        "",
        {
            "company_name": "Shell plc",
            "name": "Shell",
            "isin": "GB00BP6MXD84",
            "share_class": "Gewoon",
            "listings": [
                {
                    "exchange": "XAMS",
                    "symbol": "SHELL",
                    "currency": "EUR",
                    "quote_unit": "1",
                    "provider_identifiers": [
                        {"provider": "eodhd", "code": "SHELL.AS", "valid_from": "2020-01-01"}
                    ],
                }
            ],
        },
    )
    assert isinstance(security, dict)
    pad = f"/{security['id']}/reporting-identity"
    gevonden = request(pad + "/search?" + urllib.parse.urlencode({"q": "Shell plc"}))
    assert isinstance(gevonden, dict)
    keuze = gevonden["preselected"]
    assert keuze and keuze["provider"] == "esef", f"Geen voorselectie: {gevonden}"
    listing = security["listings"][0]["id"]
    request(pad, {"listing_id": listing, "provider": "esef", "code": keuze["code"]})
    print("RAPPORTAGE-IDENTITEIT", keuze["provider"], keuze["code"])
    print(security["id"])


def markt(effect: str) -> None:
    pad = f"/{effect}/marktimports"
    request(pad, {})
    deadline = time.monotonic() + 1200
    while True:
        taak = request(pad)["taak"]  # type: ignore[index]
        if taak["status"] != "bezig":
            break
        assert time.monotonic() < deadline, "Marktgegevens overschrijden 1200 seconden"
        time.sleep(3)
    print("MARKTGEGEVENS", taak["status"], taak.get("reden") or "")


def controle(effect: str) -> None:  # noqa: PLR0915 — één proefketen
    from sqlalchemy import create_engine, text  # noqa: PLC0415 — alleen in de container

    from aimm.application.bootstrap import Runtime  # noqa: PLC0415
    from aimm.application.config import load_settings  # noqa: PLC0415
    from aimm.application.use_cases import snapshot_invoer  # noqa: PLC0415

    rows = request(f"/{effect}/confirmation")["rows"]  # type: ignore[index]
    afgekeurd = [
        (r["concept"], r["period_label"] or r["on_date"], r["reason"], r["attention"])
        for r in rows
        if "rekenvaluta" in f"{r['reason']} {r['attention']} {r['notice']}"
    ]
    assert not afgekeurd, f"Valuta-afkeuringen in Bevestiging: {afgekeurd}"
    omzet = next(r for r in rows if r["concept"] == "netto_omzet" and r["period_label"] == "2024")
    esef = [v for v in omzet["values"] if v["source"] == "esef"]
    assert esef and omzet["usable"], omzet
    waarde = Decimal(esef[0]["value"])
    assert abs(waarde / OMZET_2024 - 1) <= Decimal("0.005"), waarde
    assert esef[0]["currency"] == "USD", esef[0]
    print("NETTO-OMZET 2024", waarde / 1000000, "mln", esef[0]["currency"], omzet["status"])

    peildatum = datetime.now(UTC).date().isoformat()
    made = request(f"/{effect}/snapshots", {"reference_date": peildatum})
    snapshot = request(f"/{effect}/snapshots/{made['id']}")  # type: ignore[index]
    assert isinstance(snapshot, dict)
    valuta = snapshot["calculation_currency"]
    print("REKENVALUTA", valuta)
    assert valuta["currency"] == "USD" and valuta["listing_currency"] == "EUR", valuta
    koers = next(
        v for v in snapshot["values"] if v["concept"] == "slotkoers" and v["on_date"] == peildatum
    )
    handelsdag = koers["sources"][0]["on_date"]
    fx = next(v for v in snapshot["values"] if v["concept"] == "wisselkoers")
    (bron,) = fx["sources"]
    assert bron["source_path"] == f"EURUSD.FOREX {handelsdag}.close", bron
    assert bron["on_date"] == handelsdag, (bron, handelsdag)

    settings = load_settings()
    engine = create_engine(settings.database_url)
    with engine.connect() as connection:
        payload = connection.execute(
            text("SELECT payload FROM evidence.deliveries WHERE id = :id"),
            {"id": UUID(bron["origin"])},
        ).scalar_one()
    engine.dispose()
    rij = next(r for r in payload if r["date"] == handelsdag)
    close = Decimal(str(rij["close"]))
    assert Decimal(fx["value"]) == close, (fx["value"], close)
    print("WISSELKOERS EUR → USD", close, "FX-datum", handelsdag, "levering", bron["origin"])

    runtime = Runtime(settings)
    try:
        with runtime.dossier() as dossier:
            company = dossier.securities.get_security(UUID(effect)).company_id
            opgeslagen = dossier.evidence.snapshot(company, UUID(snapshot["id"]))
            invoer = snapshot_invoer(dossier, opgeslagen)
    finally:
        runtime.dispose()
    (p0,) = invoer.zoek("slotkoers", datum=peildatum)
    assert p0.herkomst["valuta"] == "USD", p0.herkomst
    assert p0.waarde == Decimal(koers["value"]) * close, (p0.waarde, koers["value"], close)
    print("P0", p0.waarde, "USD =", koers["value"], "EUR maal", close, "op", handelsdag)
    print("SNAPSHOT", snapshot["id"], peildatum)
    print("VALUTA GETOETST")


if sys.argv[1] == "aanmaken":
    aanmaken()
elif sys.argv[1] == "markt":
    markt(sys.argv[2])
else:
    controle(sys.argv[2])
