"""Stappen van de eerste analyse en eindtijd en metingen van het advies, voor de voortgang."""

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
    # Elke afgeronde adviesopdracht blijft een meting, ook als Opnieuw opstellen haar rij
    # in aanbevelingsopdrachten vervangt; ze gaat alleen mee met haar run.
    op.execute("""
        CREATE TABLE application.adviesmetingen (
            opdracht_id uuid PRIMARY KEY,
            run_id uuid NOT NULL REFERENCES analytics.runs(id) ON DELETE CASCADE,
            gestart timestamptz NOT NULL,
            geeindigd timestamptz NOT NULL
        )
    """)
    op.execute("CREATE INDEX adviesmetingen_duren ON application.adviesmetingen (geeindigd DESC)")
    op.execute("GRANT SELECT, INSERT ON application.adviesmetingen TO aimm_app")


def downgrade() -> None:
    raise NotImplementedError("0039 is alleen vooruit; herstel een passende back-up")
