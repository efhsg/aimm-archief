"""Cellen van een som bij een automatische documentwaarde (esef-tags-en-grote-jaarverslagen)."""

from alembic import op

revision = "0040"
down_revision = "0039"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Een lijst van cellen (positie, regel, kolomkop, getoonde tekst, schaal); alleen bij een
    # som, en alleen bij een automatische waarde.
    op.execute("""
        ALTER TABLE evidence.manual_observations
            ADD COLUMN figure_cells jsonb,
            ADD CONSTRAINT ck_manual_observations_figure_cells
                CHECK (figure_cells IS NULL OR figure_run_id IS NOT NULL)
    """)


def downgrade() -> None:
    raise NotImplementedError("0040 is alleen vooruit; herstel een passende back-up")
