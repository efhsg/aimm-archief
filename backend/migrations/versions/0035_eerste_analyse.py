"""Application bewaart de eerste analyseopdracht per aandeel."""

from alembic import op

revision = "0035"
down_revision = "0034"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE application.eerste_analyses (
            effect_id uuid PRIMARY KEY REFERENCES securities.securities(id) ON DELETE CASCADE,
            snapshot_id uuid NOT NULL REFERENCES evidence.snapshots(id) ON DELETE CASCADE,
            id uuid NOT NULL,
            gestart timestamptz NOT NULL,
            status text NOT NULL CHECK (status IN ('bezig', 'gereed', 'mislukt')),
            reden text,
            provider text NOT NULL,
            cli_versie text,
            model text,
            run_id uuid REFERENCES analytics.runs(id) ON DELETE CASCADE
        )
    """)
    op.execute("GRANT SELECT, INSERT, UPDATE ON application.eerste_analyses TO aimm_app")


def downgrade() -> None:
    raise NotImplementedError("0035 is alleen vooruit; herstel een passende back-up")
