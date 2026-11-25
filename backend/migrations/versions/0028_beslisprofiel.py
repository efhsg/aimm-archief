"""Bewaar de persoonlijke normen in Analytics."""

from alembic import op

revision = "0028"
down_revision = "0027"


def upgrade() -> None:
    op.execute("""
        CREATE TABLE analytics.beslisprofiel (
            singleton boolean PRIMARY KEY CHECK (singleton),
            q numeric NOT NULL DEFAULT 0.10 CHECK (q > 0 AND q <= 1),
            houdgrens numeric DEFAULT 0.05 CHECK (houdgrens > 0 AND houdgrens <= q),
            verliesbudget numeric NOT NULL DEFAULT 0.04
                CHECK (verliesbudget > 0 AND verliesbudget <= 1),
            concentratiegrens numeric NOT NULL DEFAULT 0.10
                CHECK (concentratiegrens > 0 AND concentratiegrens <= 1)
        )
        """)
    op.execute("INSERT INTO analytics.beslisprofiel (singleton) VALUES (true)")
    op.execute("GRANT SELECT, UPDATE ON analytics.beslisprofiel TO aimm_app")


def downgrade() -> None:
    op.execute("DROP TABLE analytics.beslisprofiel")
