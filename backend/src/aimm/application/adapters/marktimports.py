"""Marktimportstatus, één actieve taak per aandeel."""

from dataclasses import asdict
from datetime import datetime
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from aimm.application.marktimport_contracts import MarktImportTaak


class PostgresMarktImports:
    def __init__(self, session: Session) -> None:
        self._session = session

    def start(self, taak: MarktImportTaak) -> bool:
        return (
            self._session.execute(
                text("""
                INSERT INTO application.marktimports
                    (effect_id, id, gestart, peildatum, status, reden)
                VALUES (:effect_id, :id, :gestart, :peildatum, :status, :reden)
                ON CONFLICT (effect_id) DO UPDATE SET
                    id = EXCLUDED.id, gestart = EXCLUDED.gestart,
                    peildatum = EXCLUDED.peildatum, status = EXCLUDED.status, reden = EXCLUDED.reden
                WHERE application.marktimports.status != 'bezig'
                RETURNING id
            """),
                asdict(taak),
            ).first()
            is not None
        )

    def laatste(self, effect_id: UUID) -> MarktImportTaak | None:
        row = self._session.execute(
            text("""SELECT effect_id, id, gestart, peildatum, status, reden
                FROM application.marktimports WHERE effect_id = :effect_id"""),
            {"effect_id": effect_id},
        ).first()
        return None if row is None else MarktImportTaak(*row)

    def bewaar(self, taak: MarktImportTaak) -> None:
        self._session.execute(
            text("""UPDATE application.marktimports SET status = :status, reden = :reden
                WHERE effect_id = :effect_id AND id = :id AND status = 'bezig'"""),
            asdict(taak),
        )

    def onderbreek(self, gestart_voor: datetime) -> int:
        return len(
            self._session.execute(
                text("""UPDATE application.marktimports SET status = 'mislukt',
                reden = 'Marktimport onderbroken door een herstart van de API. Probeer opnieuw.'
                WHERE status = 'bezig' AND gestart < :gestart_voor RETURNING id"""),
                {"gestart_voor": gestart_voor},
            ).all()
        )
