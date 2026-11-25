"""Vul de acceptatieomgeving vanuit de beveiligde Compose-acceptatiestart."""

import sys
from datetime import UTC, date, datetime
from typing import cast

from aimm.analytics.run_contracts import Document, Json
from aimm.analytics.runs import lees_document
from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings


def main() -> None:
    if sys.argv[1:] != ["--acceptatie"]:
        sys.exit("Gebruik de acceptatiestart van deze worktree.")

    aannames = lees_document(sys.stdin.read())
    opening = cast("Document", aannames["opening"])
    cast("Document", opening["cash"])["waarde"] = 25
    scenarios = cast("list[Document]", aannames["scenarios"])
    basis = next(scenario for scenario in scenarios if scenario["rol"] == "basis")
    bufferpad = cast("list[Json]", basis["bufferpad"])

    runtime = Runtime(load_settings())
    try:
        effect = use_cases.seed_demo_security(runtime.securities)
        snapshot = use_cases.make_snapshot(
            runtime.securities, runtime.evidence, effect.id, date(2026, 11, 21), datetime.now(UTC)
        ).snapshot
        ouder = use_cases.analyse_run(
            runtime.dossier, aannames, effect_id=effect.id, snapshot_id=snapshot.id
        ).run
        print(f"Ouderanalyse: /aandelen/{effect.id}#analyse/{ouder.id}")
        for buffer in (5, 30):
            bufferpad[0] = {"waarde": buffer, "reden": f"Openingsbuffer Basis naar {buffer}"}
            variant = use_cases.analyse_run(runtime.dossier, aannames, ouder_id=ouder.id).run
            print(f"Openingsbuffer {buffer}: /aandelen/{effect.id}#analyse/{variant.id}")
    finally:
        runtime.dispose()


if __name__ == "__main__":
    main()
