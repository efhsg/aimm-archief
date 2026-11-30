"""Application-opdrachtstatus en gestructureerde aannames; oude adviezen blijven intact."""

from alembic import op

revision = "0030"
down_revision = "0029"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA application")
    op.execute("GRANT USAGE ON SCHEMA application TO aimm_app")
    op.execute("""
        CREATE TABLE application.aanbevelingsopdrachten (
            run_id uuid PRIMARY KEY REFERENCES analytics.runs(id) ON DELETE CASCADE,
            id uuid NOT NULL,
            gestart timestamptz NOT NULL,
            status text NOT NULL CHECK (status IN ('bezig', 'gereed', 'mislukt')),
            reden text,
            provider text NOT NULL,
            cli_versie text,
            model text,
            aanbeveling_id uuid
        )
    """)
    op.execute("GRANT SELECT, INSERT, UPDATE ON application.aanbevelingsopdrachten TO aimm_app")
    op.execute("""
        ALTER TABLE equity_intelligence.recommendations ADD COLUMN aannames jsonb
            CHECK (jsonb_typeof(aannames) = 'array')
    """)


def downgrade() -> None:
    raise NotImplementedError("0030 is alleen vooruit; herstel een passende back-up")
