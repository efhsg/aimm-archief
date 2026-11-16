"""Evidence: figure-runs en het bewijs van automatische documentwaarden (documentcijfers)

Een figure-run leest met één headless modelbeurt tabelwaarden uit een document: status
(`bezig`, `gereed` of `mislukt` met reden), start, einde, CLI-versie, model, de aantallen
geaccepteerde en afgewezen waarden, per afgewezen waarde de reden, en de soorten uitvoer van
de CLI (zonder inhoud). Alleen de laatst gestarte run van een document schrijft; een nieuwe
start zet een lopende run op `mislukt`. aimm_app mag een run toevoegen, bijwerken en (met het
document) verwijderen.

Een handmatige waarneming krijgt optioneel het bewijs van een automatische waarde: de run,
de tekstregel waarop regellabel en getal staan, de kolomkop, de getoonde tekst en de schaal.
Alles of niets; de verwijzende sleutel naar de run heeft geen cascade, zodat een run met
waarnemingen blijft staan. Het bewijs staat in de waarneming zelf en blijft dus staan als de
tekst opnieuw wordt geëxtraheerd.

`evidence.delete_dossier` (migratie 0019) wist voortaan ook de figure-runs van de documenten
van het aandeel, na de waarnemingen en vóór de documenten; verder ongewijzigd. Uitsluitend
vooruit migreren.

Revision ID: 0020
Revises: 0019
Create Date: 2026-11-16
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0020"
down_revision: str | Sequence[str] | None = "0019"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE evidence.figure_runs (
            id uuid CONSTRAINT pk_figure_runs PRIMARY KEY,
            document_id uuid NOT NULL CONSTRAINT fk_figure_runs_document
                REFERENCES evidence.documents (id),
            status text NOT NULL CONSTRAINT ck_figure_runs_status
                CHECK (status IN ('bezig', 'gereed', 'mislukt')),
            started_at timestamptz NOT NULL,
            finished_at timestamptz,
            reason text CONSTRAINT ck_figure_runs_reason CHECK (length(reason) BETWEEN 1 AND 200),
            cli_version text,
            model text,
            accepted integer CONSTRAINT ck_figure_runs_accepted CHECK (accepted >= 0),
            rejected integer CONSTRAINT ck_figure_runs_rejected CHECK (rejected >= 0),
            rejections jsonb NOT NULL DEFAULT '[]'::jsonb,
            items text[] NOT NULL DEFAULT '{}',
            CONSTRAINT ck_figure_runs_finished CHECK ((status = 'bezig') = (finished_at IS NULL)),
            CONSTRAINT ck_figure_runs_failed CHECK ((status = 'mislukt') = (reason IS NOT NULL))
        )
        """
    )
    op.execute(
        "CREATE INDEX ix_figure_runs_document ON evidence.figure_runs (document_id, started_at)"
    )
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON evidence.figure_runs TO aimm_app")
    op.execute(
        """
        ALTER TABLE evidence.manual_observations
            ADD COLUMN figure_run_id uuid CONSTRAINT fk_manual_observations_figure_run
                REFERENCES evidence.figure_runs (id),
            ADD COLUMN figure_line text,
            ADD COLUMN figure_column text,
            ADD COLUMN figure_shown text,
            ADD COLUMN figure_scale bigint CONSTRAINT ck_manual_observations_figure_scale
                CHECK (figure_scale IN (1, 1000, 1000000, 1000000000)),
            ADD CONSTRAINT ck_manual_observations_figure CHECK (
                (figure_run_id IS NULL) = (figure_line IS NULL)
                AND (figure_run_id IS NULL) = (figure_column IS NULL)
                AND (figure_run_id IS NULL) = (figure_shown IS NULL)
                AND (figure_run_id IS NULL) = (figure_scale IS NULL)
            )
        """
    )
    op.execute(
        "CREATE INDEX ix_manual_observations_figure_run ON evidence.manual_observations "
        "(figure_run_id)"
    )
    # Zelfde handtekening en teruggavetype: rechten en eigenaar uit 0019 blijven.
    op.execute(
        """
        CREATE OR REPLACE FUNCTION evidence.delete_dossier(
            p_company_id uuid, p_security_id uuid, p_listing_ids uuid[]
        ) RETURNS TABLE (file_sha256 text, file_storage_ref text)
            LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp
        AS $$
        BEGIN
            IF NOT coalesce(
                securities.consume_dossier_deletion(p_company_id, p_security_id, p_listing_ids),
                false
            ) THEN
                RAISE EXCEPTION 'Alleen een heel dossier dat Securities in deze transactie wiste'
                    USING ERRCODE = 'insufficient_privilege';
            END IF;

            PERFORM 1 FROM evidence.documents d WHERE d.security_id = p_security_id
                FOR UPDATE;
            PERFORM 1 FROM evidence.document_extractions e
                WHERE e.document_id IN (
                    SELECT d.id FROM evidence.documents d WHERE d.security_id = p_security_id
                )
                FOR UPDATE;

            DELETE FROM evidence.observation_withdrawals w
                USING evidence.manual_observations o
                WHERE w.observation_id = o.id AND o.company_id = p_company_id;
            DELETE FROM evidence.manual_observations o WHERE o.company_id = p_company_id;
            DELETE FROM evidence.figure_runs f
                USING evidence.documents d
                WHERE f.document_id = d.id AND d.security_id = p_security_id;
            DELETE FROM evidence.choice_withdrawals w
                USING evidence.choices c
                WHERE w.choice_id = c.id AND c.company_id = p_company_id;
            DELETE FROM evidence.choices c WHERE c.company_id = p_company_id;
            DELETE FROM evidence.snapshots s WHERE s.company_id = p_company_id;
            DELETE FROM evidence.fiscal_periods f WHERE f.company_id = p_company_id;

            DELETE FROM evidence.document_passages p
                USING evidence.documents d
                WHERE p.document_id = d.id AND d.security_id = p_security_id;
            DELETE FROM evidence.document_extractions e
                USING evidence.documents d
                WHERE e.document_id = d.id AND d.security_id = p_security_id;
            DELETE FROM evidence.document_origins g
                USING evidence.documents d
                WHERE g.document_id = d.id AND d.security_id = p_security_id;
            DELETE FROM evidence.document_withdrawals w
                USING evidence.documents d
                WHERE w.document_id = d.id AND d.security_id = p_security_id;

            DELETE FROM evidence.price_observations x
                USING evidence.deliveries v
                WHERE x.delivery_id = v.id AND v.listing_id = ANY (p_listing_ids);
            DELETE FROM evidence.capital_actions x
                USING evidence.deliveries v
                WHERE x.delivery_id = v.id AND v.listing_id = ANY (p_listing_ids);
            DELETE FROM evidence.financial_observations x
                USING evidence.deliveries v
                WHERE x.delivery_id = v.id AND v.listing_id = ANY (p_listing_ids);
            DELETE FROM evidence.imports i WHERE i.listing_id = ANY (p_listing_ids);
            DELETE FROM evidence.deliveries v WHERE v.listing_id = ANY (p_listing_ids);

            RETURN QUERY
                DELETE FROM evidence.documents d WHERE d.security_id = p_security_id
                RETURNING d.sha256, d.storage_ref;
        END
        $$
        """
    )


def downgrade() -> None:
    raise NotImplementedError("0020 is alleen vooruit; herstel een passende back-up")
