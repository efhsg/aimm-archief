"""Stappen van de eerste analyse en de eindtijd van de adviesopdracht, voor voortgang en duren."""

from alembic import op

revision = "0039"
down_revision = "0038"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Geen sleutel naar eerste_analyses: een nieuwe opdracht vervangt die rij, en de stappen
    # van eerdere opdrachten blijven de gemeten duren.
    op.execute("""
        CREATE TABLE application.eerste_analysestappen (
            opdracht_id uuid NOT NULL,
            nummer integer NOT NULL,
            effect_id uuid NOT NULL REFERENCES securities.securities(id) ON DELETE CASCADE,
            soort text NOT NULL
                CHECK (soort IN ('snapshot', 'aannames', 'controle', 'bijstellen')),
            poging integer NOT NULL,
            begin timestamptz NOT NULL,
            einde timestamptz,
            uitkomst text CHECK (uitkomst IN ('klaar', 'bijstellen', 'mislukt')),
            reden jsonb,
            PRIMARY KEY (opdracht_id, nummer)
        )
    """)
    op.execute("""
        CREATE INDEX eerste_analysestappen_duren ON application.eerste_analysestappen
        (soort, einde DESC) WHERE einde IS NOT NULL
    """)
    op.execute("GRANT SELECT, INSERT, UPDATE ON application.eerste_analysestappen TO aimm_app")
    op.execute("ALTER TABLE application.aanbevelingsopdrachten ADD COLUMN geeindigd timestamptz")


def downgrade() -> None:
    raise NotImplementedError("0039 is alleen vooruit; herstel een passende back-up")
