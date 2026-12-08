"""Opdrachtstatus in Application, binnen de transactie van de use-case."""

from dataclasses import asdict
from datetime import datetime
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from aimm.application.aanbeveling_contracts import Aanbevelingsopdracht


class PostgresOpdrachten:
    def __init__(self, session: Session) -> None:
        self._session = session

    def start(self, opdracht: Aanbevelingsopdracht) -> None:
        self._session.execute(
            text("""
            INSERT INTO application.aanbevelingsopdrachten
                (run_id, id, gestart, status, reden, provider)
            VALUES (:run_id, :id, :gestart, :status, :reden, :provider)
            ON CONFLICT (run_id) DO UPDATE SET
                id = EXCLUDED.id, gestart = EXCLUDED.gestart, status = EXCLUDED.status,
                reden = NULL, provider = EXCLUDED.provider, cli_versie = NULL,
                model = NULL, aanbeveling_id = NULL, geeindigd = NULL
        """),
            asdict(opdracht),
        )

    def laatste(self, run_id: UUID, *, lock: bool = False) -> Aanbevelingsopdracht | None:
        sql = """
            SELECT run_id, id, gestart, status, reden, provider, cli_versie, model,
                aanbeveling_id
            FROM application.aanbevelingsopdrachten WHERE run_id = :run_id
        """
        if lock:
            sql += " FOR UPDATE"
        row = self._session.execute(text(sql), {"run_id": run_id}).first()
        return None if row is None else Aanbevelingsopdracht(*row)

    def eindtijd(self, run_id: UUID, opdracht_id: UUID) -> datetime | None:
        gevonden: datetime | None = self._session.execute(
            text("""
                SELECT geeindigd FROM application.aanbevelingsopdrachten
                WHERE run_id = :run_id AND id = :id
            """),
            {"run_id": run_id, "id": opdracht_id},
        ).scalar_one_or_none()
        return gevonden

    def bewaar(self, opdracht: Aanbevelingsopdracht) -> None:
        """Een afgeronde opdracht krijgt haar eindtijd en blijft als meting bewaard."""
        self._session.execute(
            text("""
            WITH bijgewerkt AS (
                UPDATE application.aanbevelingsopdrachten SET status = :status, reden = :reden,
                    cli_versie = :cli_versie, model = :model, aanbeveling_id = :aanbeveling_id,
                    geeindigd = CASE WHEN :status = 'bezig' THEN NULL
                        ELSE COALESCE(geeindigd, clock_timestamp()) END
                WHERE run_id = :run_id AND id = :id
                RETURNING id, run_id, gestart, geeindigd
            )
            INSERT INTO application.adviesmetingen (opdracht_id, run_id, gestart, geeindigd)
            SELECT id, run_id, gestart, geeindigd FROM bijgewerkt WHERE geeindigd IS NOT NULL
            ON CONFLICT (opdracht_id) DO NOTHING
        """),
            asdict(opdracht),
        )

    def onderbreek(self, gestart_voor: datetime, now: datetime) -> int:
        return len(
            self._session.execute(
                text("""
                    UPDATE application.aanbevelingsopdrachten SET status = 'mislukt',
                        reden = 'onderbroken door een herstart', geeindigd = :now
                    WHERE status = 'bezig' AND gestart < :before RETURNING id
                """),
                {"now": now, "before": gestart_voor},
            ).all()
        )
