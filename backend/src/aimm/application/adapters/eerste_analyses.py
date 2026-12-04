"""Opdrachtstatus in dezelfde transactie als de nieuwe analyserun."""

import json
from dataclasses import asdict
from datetime import datetime, timedelta
from decimal import Decimal
from typing import cast
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from aimm.application.eerste_analyse_contracts import (
    Duursoort,
    EersteAnalyseOpdracht,
    EersteAnalyseStap,
    Kasbrugreden,
    Overigereden,
)


def _reden(waarde: dict[str, str] | None) -> Kasbrugreden | Overigereden | None:
    if waarde is None:
        return None
    if waarde["soort"] == "kasbrug":
        return Kasbrugreden(
            "kasbrug",
            waarde["boekjaar"],
            Decimal(waarde["gerealiseerd"]),
            Decimal(waarde["basis_j1"]),
            Decimal(waarde["afwijking"]),
            "hoger" if waarde["richting"] == "hoger" else "lager",
        )
    return Overigereden("overig", waarde["herstelreden"])


class PostgresEersteAnalyses:
    def __init__(self, session: Session) -> None:
        self._session = session

    def onderbreek(self, gestart_voor: datetime) -> int:
        return len(
            self._session.execute(
                text("""
                    UPDATE application.eerste_analyses
                    SET status = 'mislukt',
                        reden = 'Eerste analyse onderbroken door een herstart van de API. '
                                'Kies Opnieuw opstellen.'
                    WHERE status = 'bezig' AND gestart < :gestart_voor
                    RETURNING id
                """),
                {"gestart_voor": gestart_voor},
            ).all()
        )

    def start(self, opdracht: EersteAnalyseOpdracht) -> None:
        self._session.execute(
            text("""
                INSERT INTO application.eerste_analyses
                    (effect_id, snapshot_id, id, gestart, status, reden, provider, horizon)
                VALUES (:effect_id, :snapshot_id, :id, :gestart, :status, :reden, :provider,
                    :horizon)
                ON CONFLICT (effect_id) DO UPDATE SET
                    snapshot_id = EXCLUDED.snapshot_id, id = EXCLUDED.id,
                    gestart = EXCLUDED.gestart, status = EXCLUDED.status, reden = NULL,
                    provider = EXCLUDED.provider, cli_versie = NULL, model = NULL, run_id = NULL,
                    horizon = EXCLUDED.horizon
            """),
            asdict(opdracht),
        )

    def laatste(self, effect_id: UUID, *, lock: bool = False) -> EersteAnalyseOpdracht | None:
        sql = """
            SELECT effect_id, snapshot_id, id, gestart, status, reden, provider,
                cli_versie, model, run_id, horizon
            FROM application.eerste_analyses WHERE effect_id = :effect_id
        """
        if lock:
            sql += " FOR UPDATE"
        row = self._session.execute(
            text(sql),
            {"effect_id": effect_id},
        ).first()
        return None if row is None else EersteAnalyseOpdracht(*row)

    def bewaar(self, opdracht: EersteAnalyseOpdracht) -> None:
        self._session.execute(
            text("""
                UPDATE application.eerste_analyses SET snapshot_id = :snapshot_id,
                    status = :status, reden = :reden,
                    cli_versie = :cli_versie, model = :model, run_id = :run_id
                WHERE effect_id = :effect_id AND id = :id
            """),
            asdict(opdracht),
        )

    def bewaar_stap(self, stap: EersteAnalyseStap) -> None:
        waarden = asdict(stap)
        waarden["reden"] = (
            None if stap.reden is None else json.dumps(asdict(stap.reden), default=str)
        )
        self._session.execute(
            text("""
                INSERT INTO application.eerste_analysestappen
                    (opdracht_id, nummer, effect_id, soort, poging, begin, einde, uitkomst, reden)
                VALUES (:opdracht_id, :nummer, :effect_id, :soort, :poging, :begin, :einde,
                    :uitkomst, CAST(:reden AS jsonb))
                ON CONFLICT (opdracht_id, nummer) DO UPDATE SET
                    einde = EXCLUDED.einde, uitkomst = EXCLUDED.uitkomst, reden = EXCLUDED.reden
            """),
            waarden,
        )

    def stappen(self, opdracht_id: UUID) -> tuple[EersteAnalyseStap, ...]:
        rows = self._session.execute(
            text("""
                SELECT opdracht_id, nummer, effect_id, soort, poging, begin, einde, uitkomst, reden
                FROM application.eerste_analysestappen WHERE opdracht_id = :opdracht_id
                ORDER BY nummer
            """),
            {"opdracht_id": opdracht_id},
        ).all()
        return tuple(
            EersteAnalyseStap(
                row.opdracht_id,
                row.nummer,
                row.effect_id,
                row.soort,
                row.poging,
                row.begin,
                row.einde,
                row.uitkomst,
                _reden(row.reden),
            )
            for row in rows
        )

    def duren(self, aantal: int) -> dict[Duursoort, tuple[timedelta, ...]]:
        """De duren van de laatste `aantal` afgeronde stappen per soort, over alle aandelen.

        Afgerond is elke stap of adviesopdracht met een eindtijd, ook als die mislukte.
        """
        rows = self._session.execute(
            text("""
                SELECT soort, duur FROM (
                    SELECT soort, einde - begin AS duur,
                        row_number() OVER (PARTITION BY soort ORDER BY einde DESC) AS n
                    FROM application.eerste_analysestappen
                    WHERE einde IS NOT NULL AND soort <> 'snapshot'
                    UNION ALL
                    SELECT 'advies', geeindigd - gestart,
                        row_number() OVER (ORDER BY geeindigd DESC)
                    FROM application.adviesmetingen
                ) d WHERE n <= :aantal
            """),
            {"aantal": aantal},
        ).all()
        duren: dict[Duursoort, list[timedelta]] = {}
        for soort, duur in rows:
            duren.setdefault(cast(Duursoort, soort), []).append(duur)
        return {soort: tuple(waarden) for soort, waarden in duren.items()}
