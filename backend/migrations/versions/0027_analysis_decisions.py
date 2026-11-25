"""Bewaar advies en beslissing per run, met toegang voor het hele dossier."""

from collections.abc import Sequence

from alembic import op

revision: str = "0027"
down_revision: str | Sequence[str] | None = "0026"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE equity_intelligence.recommendations (
            id uuid PRIMARY KEY,
            run_id uuid NOT NULL CONSTRAINT recommendation_run REFERENCES analytics.runs (id),
            sequence bigint GENERATED ALWAYS AS IDENTITY,
            tijdstip timestamptz NOT NULL,
            uitkomst text NOT NULL,
            these text NOT NULL,
            dragende_aannames text[] NOT NULL,
            tegenbewijs text NOT NULL,
            auteur text NOT NULL,
            UNIQUE (run_id, id)
        )
        """)
    op.execute("""
        CREATE TABLE equity_intelligence.decisions (
            id uuid PRIMARY KEY,
            run_id uuid NOT NULL CONSTRAINT decision_run REFERENCES analytics.runs (id),
            sequence bigint GENERATED ALWAYS AS IDENTITY,
            tijdstip timestamptz NOT NULL,
            keuze text NOT NULL,
            reden text NOT NULL,
            aanbeveling_id uuid,
            CONSTRAINT decision_recommendation FOREIGN KEY (run_id, aanbeveling_id)
                REFERENCES equity_intelligence.recommendations (run_id, id)
        )
        """)
    for name in ("recommendations", "decisions"):
        op.execute(f"CREATE INDEX ON equity_intelligence.{name} (run_id, sequence DESC)")
        op.execute(f"GRANT SELECT, INSERT ON equity_intelligence.{name} TO aimm_app")

    op.execute("""
        CREATE FUNCTION equity_intelligence.delete_analysis_records(p_security_id uuid)
            RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp
        AS $$
        BEGIN
            IF NOT securities.dossier_deletion_started(p_security_id) THEN
                RAISE EXCEPTION 'Alleen een heel dossier dat Securities in deze transactie wiste'
                    USING ERRCODE = 'insufficient_privilege';
            END IF;
            -- Serialiseer met de verwijzende sleutels van nieuwe vastleggingen.
            PERFORM r.id FROM analytics.runs r WHERE r.security_id = p_security_id FOR UPDATE;
            DELETE FROM equity_intelligence.decisions d USING analytics.runs r
                WHERE d.run_id = r.id AND r.security_id = p_security_id;
            DELETE FROM equity_intelligence.recommendations a USING analytics.runs r
                WHERE a.run_id = r.id AND r.security_id = p_security_id;
        END
        $$
        """)
    op.execute(
        "REVOKE ALL ON FUNCTION equity_intelligence.delete_analysis_records(uuid) FROM PUBLIC"
    )
    op.execute(
        "GRANT EXECUTE ON FUNCTION equity_intelligence.delete_analysis_records(uuid) TO aimm_app"
    )


def downgrade() -> None:
    raise NotImplementedError("0027 is alleen vooruit; herstel een passende back-up")
