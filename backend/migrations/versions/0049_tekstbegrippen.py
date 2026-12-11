"""Evidence: een automatische documentwaarde met eenheid tekst (documentketen 4a).

Een tekstbegrip (`guidance`, `kapitaalbeleid`, `hoofdrisicos`) wordt een waarneming met
eenheid `tekst`: de citaten staan in `figure_line` en `figure_cells`, de waarde is hun aantal.
Bestaande rijen blijven ongewijzigd.

Uitsluitend vooruit migreren.

Revision ID: 0049
Revises: 0048
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0049"
down_revision: str | Sequence[str] | None = "0048"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE evidence.manual_observations
            DROP CONSTRAINT ck_manual_observations_unit,
            ADD CONSTRAINT ck_manual_observations_unit
                CHECK (unit IN ('bedrag', 'aantal', 'fractie', 'verhouding', 'tekst'));
    """)


def downgrade() -> None:
    raise NotImplementedError("0049 is alleen vooruit; herstel een passende back-up")
