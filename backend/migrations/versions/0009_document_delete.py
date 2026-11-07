"""Evidence: een document verwijderen (F2.4)

Alleen een recht, geen wijziging van een tabel of constraint: aimm_app mag een document
verwijderen. Passages en extractie mocht aimm_app al verwijderen (0008); de applicatie
verwijdert ze expliciet in dezelfde transactie, zonder ON DELETE CASCADE. Wijzigen van
bestand, hash, naam, grootte en datum blijft geweigerd. Uitsluitend vooruit migreren.

Revision ID: 0009
Revises: 0008
Create Date: 2026-11-07
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0009"
down_revision: str | Sequence[str] | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("GRANT DELETE ON evidence.documents TO aimm_app")


def downgrade() -> None:
    raise NotImplementedError("0009 is alleen vooruit; herstel een passende back-up")
