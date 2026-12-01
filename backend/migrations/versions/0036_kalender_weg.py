"""Geen opgeslagen boekjaarkalender meer (kalender-weg).

Boekjaren komen uit de periodes van de ESEF-filings; kwartalen worden ter plekke berekend.
De dossierverwijdering wist de kalender daarom niet meer, en `evidence.fiscal_periods`
verdwijnt. Snapshots bewaren hun eigen periodes en blijven leesbaar. Uitsluitend vooruit.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0036"
down_revision: str | Sequence[str] | None = "0035"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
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
                    AND d.validity_currency IS NULL
                FOR UPDATE;
            PERFORM 1 FROM evidence.document_extractions e
                WHERE e.document_id IN (
                    SELECT d.id FROM evidence.documents d WHERE d.security_id = p_security_id
                    AND d.validity_currency IS NULL
                )
                FOR UPDATE;

            DELETE FROM evidence.observation_withdrawals w
                USING evidence.manual_observations o
                WHERE w.observation_id = o.id AND o.company_id = p_company_id
                    AND o.validity = 'onderneming';
            DELETE FROM evidence.manual_observations o WHERE o.company_id = p_company_id
                    AND o.validity = 'onderneming';
            DELETE FROM evidence.figure_runs f
                USING evidence.documents d
                WHERE f.document_id = d.id AND d.security_id = p_security_id
                    AND d.validity_currency IS NULL;
            DELETE FROM evidence.report_searches r WHERE r.security_id = p_security_id;
            DELETE FROM evidence.choice_withdrawals w
                USING evidence.choices c
                WHERE w.choice_id = c.id AND c.company_id = p_company_id;
            DELETE FROM evidence.choices c WHERE c.company_id = p_company_id;
            DELETE FROM evidence.snapshots s WHERE s.company_id = p_company_id;

            DELETE FROM evidence.citations c
                USING evidence.documents d
                WHERE c.document_id = d.id AND d.security_id = p_security_id
                    AND d.validity_currency IS NULL;
            DELETE FROM evidence.document_passages p
                USING evidence.documents d
                WHERE p.document_id = d.id AND d.security_id = p_security_id
                    AND d.validity_currency IS NULL;
            DELETE FROM evidence.document_extractions e
                USING evidence.documents d
                WHERE e.document_id = d.id AND d.security_id = p_security_id
                    AND d.validity_currency IS NULL;
            DELETE FROM evidence.document_origins g
                USING evidence.documents d
                WHERE g.document_id = d.id AND d.security_id = p_security_id
                    AND d.validity_currency IS NULL;
            DELETE FROM evidence.document_withdrawals w
                USING evidence.documents d
                WHERE w.document_id = d.id AND d.security_id = p_security_id
                    AND d.validity_currency IS NULL;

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
                    AND d.validity_currency IS NULL
                RETURNING d.sha256, d.storage_ref;
        END
        $$
        """)
    op.execute("DROP TABLE evidence.fiscal_periods")


def downgrade() -> None:
    raise NotImplementedError("0036 is alleen vooruit; herstel een passende back-up")
