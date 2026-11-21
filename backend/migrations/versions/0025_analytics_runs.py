"""Bewaar Analytics-runs onveranderlijk en wis ze alleen met het dossier."""

from collections.abc import Sequence

from alembic import op

revision: str = "0025"
down_revision: str | Sequence[str] | None = "0024"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA analytics")
    op.execute(
        """
        CREATE TABLE analytics.runs (
            id uuid PRIMARY KEY,
            security_id uuid NOT NULL REFERENCES securities.securities (id)
                DEFERRABLE INITIALLY DEFERRED,
            snapshot_id uuid NOT NULL,
            parent_id uuid REFERENCES analytics.runs (id),
            assumptions jsonb NOT NULL,
            resolved_input jsonb NOT NULL,
            output jsonb NOT NULL,
            calculation_version integer NOT NULL,
            contract_version text NOT NULL,
            input_hash text NOT NULL,
            recorded_at timestamptz NOT NULL,
            UNIQUE NULLS NOT DISTINCT (
                security_id, snapshot_id, parent_id, calculation_version, contract_version,
                input_hash
            )
        )
        """
    )
    op.execute("GRANT USAGE ON SCHEMA analytics TO aimm_app")
    op.execute("GRANT SELECT, INSERT ON analytics.runs TO aimm_app")
    op.execute(
        """
        CREATE FUNCTION securities.dossier_deletion_started(p_security_id uuid) RETURNS boolean
            LANGUAGE sql SET search_path = pg_catalog, pg_temp
        AS $$
            SELECT EXISTS (
                SELECT 1 FROM securities.dossier_deletions d WHERE d.security_id = p_security_id
            )
        $$
        """
    )
    op.execute("REVOKE ALL ON FUNCTION securities.dossier_deletion_started(uuid) FROM PUBLIC")
    op.execute(
        """
        CREATE FUNCTION analytics.delete_dossier(p_security_id uuid) RETURNS void
            LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp
        AS $$
        BEGIN
            -- Securities heeft dit effect in dezelfde transactie gewist.
            -- Evidence verbruikt de toestemming daarna.
            IF NOT securities.dossier_deletion_started(p_security_id) THEN
                RAISE EXCEPTION 'Alleen een heel dossier dat Securities in deze transactie wiste'
                    USING ERRCODE = 'insufficient_privilege';
            END IF;
            DELETE FROM analytics.runs r WHERE r.security_id = p_security_id;
        END
        $$
        """
    )
    op.execute("REVOKE ALL ON FUNCTION analytics.delete_dossier(uuid) FROM PUBLIC")
    op.execute("GRANT EXECUTE ON FUNCTION analytics.delete_dossier(uuid) TO aimm_app")


def downgrade() -> None:
    raise NotImplementedError("0025 is alleen vooruit; herstel een passende back-up")
