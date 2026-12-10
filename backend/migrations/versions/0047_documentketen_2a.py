"""Evidence: positie bij een herlevering en tekst van de laatste geslaagde uitleesronde
(documentketen 2a).

Een figure-run die een gelijke documentwaarde (zelfde document, begrip, periode, waarde en
valuta) op een andere plek vindt, legt bij de herlevering de nieuwe positie vast, bij een som
de cellen, met de toelichting van die levering (die noemt de celposities); de waarneming zelf
blijft append-only. Oudere herleveringen houden geen positie: de
waarneming houdt dan haar eigen positie.

Een uitleesronde laat bij start en mislukking passages, uitlezer, versie en aantallen van de
laatste geslaagde ronde staan; `text_run_id` noemt die ronde. `run_id`, status en reden blijven
van de laatste poging. Uitsluitend vooruit migreren.

Revision ID: 0047
Revises: 0046
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0047"
down_revision: str | Sequence[str] | None = "0046"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE evidence.figure_redeliveries
            ADD COLUMN position integer CONSTRAINT ck_figure_redeliveries_position
                CHECK (position >= 1),
            ADD COLUMN cells jsonb,
            ADD COLUMN reason text,
            ADD CONSTRAINT ck_figure_redeliveries_cells
                CHECK (cells IS NULL OR position IS NOT NULL),
            ADD CONSTRAINT ck_figure_redeliveries_reason
                CHECK ((reason IS NULL) = (position IS NULL))
        """
    )
    op.execute("ALTER TABLE evidence.document_extractions ADD COLUMN text_run_id uuid")
    op.execute(
        "UPDATE evidence.document_extractions SET text_run_id = run_id "
        "WHERE status IN ('gereed', 'geen_tekst')"
    )


def downgrade() -> None:
    raise NotImplementedError("0047 is alleen vooruit; herstel een passende back-up")
