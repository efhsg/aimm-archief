"""Opdrachtstatus in dezelfde transactie als de nieuwe analyserun."""

from dataclasses import asdict
from datetime import datetime
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from aimm.application.eerste_analyse_contracts import EersteAnalyseOpdracht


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
                    (effect_id, snapshot_id, id, gestart, status, reden, provider)
                VALUES (:effect_id, :snapshot_id, :id, :gestart, :status, :reden, :provider)
                ON CONFLICT (effect_id) DO UPDATE SET
                    snapshot_id = EXCLUDED.snapshot_id, id = EXCLUDED.id,
                    gestart = EXCLUDED.gestart, status = EXCLUDED.status, reden = NULL,
                    provider = EXCLUDED.provider, cli_versie = NULL, model = NULL, run_id = NULL
            """),
            asdict(opdracht),
        )

    def laatste(self, effect_id: UUID, *, lock: bool = False) -> EersteAnalyseOpdracht | None:
        sql = """
            SELECT effect_id, snapshot_id, id, gestart, status, reden, provider,
                cli_versie, model, run_id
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
