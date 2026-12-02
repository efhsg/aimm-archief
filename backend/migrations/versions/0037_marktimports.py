"""Bewaar de laatste marktimporttaak per aandeel."""

from alembic import op

revision = "0037"
down_revision = "0036"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE application.marktimports (
            effect_id uuid PRIMARY KEY REFERENCES securities.securities(id) ON DELETE CASCADE,
            id uuid NOT NULL,
            gestart timestamptz NOT NULL,
            peildatum date NOT NULL,
            status text NOT NULL CHECK
                (status IN ('bezig', 'actueel', 'geslaagd', 'deels mislukt', 'mislukt')),
            reden text
        )
    """)
    op.execute("GRANT SELECT, INSERT, UPDATE ON application.marktimports TO aimm_app")


def downgrade() -> None:
    raise NotImplementedError("0037 is alleen vooruit; herstel een passende back-up")
