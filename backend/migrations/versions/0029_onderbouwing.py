"""Bewaar geciteerde passages in Evidence en de onderbouwing van een aanbeveling (R2).

`evidence.citations` legt per geciteerde pagina of passage de tekst, de vindplaats en de
extractierevisie (de run van de extractie) onveranderlijk vast; aimm_app leest en voegt toe.
De verwijzende sleutel naar het document heeft geen cascade: een geciteerd document wordt
ingetrokken in plaats van gewist. `evidence.delete_dossier` (migratie 0022) wist de citaten
van het effect vóór de passages; verder ongewijzigd.

`equity_intelligence.recommendations.onderbouwing` bewaart de velden van de onderbouwing met
tekst en bronnen (document, positie en citaat-ID); NULL is afwezig. Uitsluitend vooruit.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0029"
down_revision: str | Sequence[str] | None = "0028"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE evidence.citations (
            id uuid CONSTRAINT pk_citations PRIMARY KEY,
            document_id uuid NOT NULL CONSTRAINT fk_citations_document
                REFERENCES evidence.documents (id),
            position integer NOT NULL CONSTRAINT ck_citations_position CHECK (position >= 1),
            extraction_run uuid NOT NULL,
            location text NOT NULL CONSTRAINT ck_citations_location
                CHECK (length(location) BETWEEN 1 AND 50),
            text text NOT NULL,
            cited_at timestamptz NOT NULL
        )
        """
    )
    op.execute("CREATE INDEX ix_citations_document ON evidence.citations (document_id)")
    op.execute("GRANT SELECT, INSERT ON evidence.citations TO aimm_app")
    op.execute(
        "ALTER TABLE equity_intelligence.recommendations ADD COLUMN onderbouwing jsonb "
        "CONSTRAINT ck_recommendations_onderbouwing CHECK (jsonb_typeof(onderbouwing) = 'array')"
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
            DELETE FROM evidence.report_searches r WHERE r.security_id = p_security_id;
            DELETE FROM evidence.choice_withdrawals w
                USING evidence.choices c
                WHERE w.choice_id = c.id AND c.company_id = p_company_id;
            DELETE FROM evidence.choices c WHERE c.company_id = p_company_id;
            DELETE FROM evidence.snapshots s WHERE s.company_id = p_company_id;
            DELETE FROM evidence.fiscal_periods f WHERE f.company_id = p_company_id;

            DELETE FROM evidence.citations c
                USING evidence.documents d
                WHERE c.document_id = d.id AND d.security_id = p_security_id;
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
    raise NotImplementedError("0029 is alleen vooruit; herstel een passende back-up")
