"""Evidence: zoekruns van rapporten zoeken (rapporten-zoeken)

Een zoekrun zoekt met één headless modelbeurt (alleen de zoektool van de provider) de
rapporten van een effect: status (`bezig`, `gereed` of `mislukt` met reden), start, einde,
een optionele toelichting bij `gereed` (zoals "niets te zoeken"), provider, CLI-versie en
model, de gevraagde perioden en per kandidaat de URL, de periode en de uitkomst
(toegevoegd, al aanwezig, overgeslagen of grens bereikt, met reden). Alleen de laatst
gestarte zoekrun van een effect schrijft; een nieuwe start zet een lopende op `mislukt`.
`security_id` heeft, net als bij documenten, geen foreign key naar Securities. aimm_app mag
een zoekrun toevoegen en bijwerken; verwijderen gaat alleen met het hele dossier.

`evidence.delete_dossier` (migratie 0020) wist voortaan ook de zoekruns van het effect, na
de figure-runs; verder ongewijzigd. Uitsluitend vooruit migreren.

Revision ID: 0022
Revises: 0021
Create Date: 2026-11-17
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0022"
down_revision: str | Sequence[str] | None = "0021"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE evidence.report_searches (
            id uuid CONSTRAINT pk_report_searches PRIMARY KEY,
            security_id uuid NOT NULL,
            status text NOT NULL CONSTRAINT ck_report_searches_status
                CHECK (status IN ('bezig', 'gereed', 'mislukt')),
            started_at timestamptz NOT NULL,
            finished_at timestamptz,
            reason text CONSTRAINT ck_report_searches_reason
                CHECK (length(reason) BETWEEN 1 AND 200),
            provider text NOT NULL CONSTRAINT ck_report_searches_provider
                CHECK (provider IN ('codex', 'claude')),
            cli_version text,
            model text,
            periods jsonb NOT NULL DEFAULT '[]'::jsonb,
            candidates jsonb NOT NULL DEFAULT '[]'::jsonb,
            CONSTRAINT ck_report_searches_finished
                CHECK ((status = 'bezig') = (finished_at IS NULL)),
            CONSTRAINT ck_report_searches_failed
                CHECK (status <> 'mislukt' OR reason IS NOT NULL)
        )
        """
    )
    op.execute(
        "CREATE INDEX ix_report_searches_security ON evidence.report_searches "
        "(security_id, started_at)"
    )
    op.execute("GRANT SELECT, INSERT, UPDATE ON evidence.report_searches TO aimm_app")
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
            DELETE FROM evidence.report_searches r WHERE r.security_id = p_security_id;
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
    raise NotImplementedError("0022 is alleen vooruit; herstel een passende back-up")
