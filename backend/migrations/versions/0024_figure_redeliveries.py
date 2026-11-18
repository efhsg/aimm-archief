"""Evidence: een identieke waarde die een latere figure-run opnieuw levert (lease-definitie)

Een figure-run die een identieke actieve automatische waarneming opnieuw levert, laat haar
staan en legt alleen vast dat hij haar leverde. Zo telt de waarneming als gelezen onder de
catalogusversie van die run, zonder dat waarneming, keuze of snapshot verandert. Een run onder
dezelfde versie trekt haar daarna niet meer in zonder vervanging. Het verwijderen van een
waarneming of run (dossier of document verwijderen) neemt de vastlegging mee; de rol van de
API mag haar alleen lezen en toevoegen. Uitsluitend vooruit migreren.

Revision ID: 0024
Revises: 0023
Create Date: 2026-11-18
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0024"
down_revision: str | Sequence[str] | None = "0023"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE evidence.figure_redeliveries (
            observation_id uuid NOT NULL CONSTRAINT fk_figure_redeliveries_observation
                REFERENCES evidence.manual_observations (id) ON DELETE CASCADE,
            run_id uuid NOT NULL CONSTRAINT fk_figure_redeliveries_run
                REFERENCES evidence.figure_runs (id) ON DELETE CASCADE,
            CONSTRAINT pk_figure_redeliveries PRIMARY KEY (observation_id, run_id)
        )
        """
    )
    op.execute("CREATE INDEX ix_figure_redeliveries_run ON evidence.figure_redeliveries (run_id)")
    op.execute("GRANT SELECT, INSERT ON evidence.figure_redeliveries TO aimm_app")


def downgrade() -> None:
    raise NotImplementedError("0024 is alleen vooruit; herstel een passende back-up")
