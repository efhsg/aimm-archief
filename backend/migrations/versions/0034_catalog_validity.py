"""Geldigheid per onderneming of valuta op de bestaande waarnemingen en documenten.

Valutabronnen blijven bij dossierverwijdering behouden. De documentlock serialiseert
snapshots en intrekkingen; de database weigert intrekking van gebruikte valutabronnen.
Bestaande rijen en snapshot-JSON blijven ongewijzigd. Uitsluitend vooruit.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0034"
down_revision: str | Sequence[str] | None = "0033"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE evidence.documents ADD COLUMN validity_currency text
            CHECK (validity_currency ~ '^[A-Z]{3}$');
        ALTER TABLE evidence.manual_observations
            ADD COLUMN validity text NOT NULL DEFAULT 'onderneming'
                CHECK (validity IN ('onderneming', 'valuta')),
            DROP CONSTRAINT ck_manual_observations_unit,
            DROP CONSTRAINT ck_manual_observations_currency_unit,
            ADD CONSTRAINT ck_manual_observations_unit
                CHECK (unit IN ('bedrag', 'aantal', 'fractie', 'verhouding')),
            ADD CONSTRAINT ck_manual_observations_currency_unit
                CHECK ((unit = 'bedrag' OR validity = 'valuta') = (currency IS NOT NULL));
        CREATE INDEX ix_manual_observations_currency
            ON evidence.manual_observations(currency) WHERE validity = 'valuta';
        GRANT UPDATE (validity_currency) ON evidence.documents TO aimm_app;
    """)
    op.execute("""
        CREATE OR REPLACE FUNCTION evidence.document_blockers(p_document_id uuid)
            RETURNS TABLE (kind text, id uuid)
            LANGUAGE sql STABLE SET search_path = pg_catalog, pg_temp
        AS $$
            WITH waarnemingen AS (
                SELECT o.id::text AS id, o.company_id
                FROM evidence.manual_observations o WHERE o.document_id = p_document_id
            ), keuzes AS (
                SELECT c.id, c.id::text AS tekst,
                    EXISTS (SELECT 1 FROM evidence.choice_withdrawals w WHERE w.choice_id = c.id)
                        AS ingetrokken
                FROM evidence.choices c
                WHERE c.source = 'document' AND c.origin IN (SELECT w.id FROM waarnemingen w)
            )
            SELECT 'keuze', k.id FROM keuzes k WHERE NOT k.ingetrokken
            UNION ALL
            SELECT 'snapshot', s.id FROM evidence.snapshots s
            WHERE EXISTS (
                    SELECT 1 FROM jsonb_array_elements(s.snapshot_values) v
                    WHERE v ->> 'choice_id' IN (SELECT k.tekst FROM keuzes k)
                        OR EXISTS (
                            SELECT 1 FROM jsonb_array_elements(coalesce(v -> 'sources', '[]')) b
                            WHERE b ->> 'source' = 'document'
                                AND b ->> 'origin' IN (SELECT w.id FROM waarnemingen w)
                        )
                )
            UNION ALL
            SELECT 'citaat', c.id FROM evidence.citations c WHERE c.document_id = p_document_id
        $$
        """)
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
            DELETE FROM evidence.fiscal_periods f WHERE f.company_id = p_company_id;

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
    op.execute("""
        CREATE FUNCTION evidence.protect_currency_source() RETURNS trigger
            LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp
        AS $$
        DECLARE
            v_document uuid;
            v_currency text;
            v_observation uuid;
        BEGIN
            IF TG_TABLE_NAME = 'observation_withdrawals' THEN
                v_observation := NEW.observation_id;
                SELECT o.document_id INTO v_document FROM evidence.manual_observations o
                    WHERE o.id = NEW.observation_id AND o.validity = 'valuta';
            ELSE
                v_document := NEW.document_id;
            END IF;
            SELECT d.validity_currency INTO v_currency FROM evidence.documents d
                WHERE d.id = v_document FOR UPDATE;
            IF v_currency IS NOT NULL AND EXISTS (
                SELECT 1 FROM evidence.document_blockers(v_document) WHERE kind = 'snapshot'
            ) AND (v_observation IS NULL OR EXISTS (
                SELECT 1 FROM evidence.snapshots s,
                    jsonb_array_elements(s.snapshot_values) v,
                    jsonb_array_elements(coalesce(v->'sources', '[]')) b
                WHERE b->>'source' = 'document' AND b->>'origin' = v_observation::text
            )) THEN
                RAISE EXCEPTION 'Een snapshot gebruikt deze valutabron; niets gewijzigd'
                    USING ERRCODE = 'check_violation', CONSTRAINT = 'currency_source_in_use';
            END IF;
            RETURN NEW;
        END
        $$;
        REVOKE ALL ON FUNCTION evidence.protect_currency_source() FROM PUBLIC;
        CREATE TRIGGER protect_currency_source BEFORE INSERT ON evidence.document_withdrawals
            FOR EACH ROW EXECUTE FUNCTION evidence.protect_currency_source();
        CREATE TRIGGER protect_currency_source BEFORE INSERT ON evidence.observation_withdrawals
            FOR EACH ROW EXECUTE FUNCTION evidence.protect_currency_source();
    """)

    op.execute("""
        CREATE OR REPLACE FUNCTION evidence.require_document_source() RETURNS trigger
            LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp
        AS $$
        DECLARE
            v_ids text[];
            v_found integer;
        BEGIN
            IF TG_TABLE_NAME = 'choices' THEN
                IF NEW.source <> 'document' THEN
                    RETURN NEW;
                END IF;
                v_ids := ARRAY[NEW.origin];
            ELSE
                SELECT coalesce(array_agg(DISTINCT b ->> 'origin'), '{}') INTO v_ids
                FROM jsonb_array_elements(NEW.snapshot_values) v,
                    jsonb_array_elements(coalesce(v -> 'sources', '[]')) b
                WHERE b ->> 'source' = 'document';
            END IF;
            IF cardinality(v_ids) = 0 THEN
                RETURN NEW;
            END IF;
            -- Gedeeld vergrendelen: een verwijdering die eerst kwam, is daarna zichtbaar.
            PERFORM 1 FROM evidence.documents d
                WHERE d.id IN (
                    SELECT o.document_id FROM evidence.manual_observations o
                    WHERE o.id::text = ANY (v_ids)
                )
                ORDER BY d.id FOR SHARE;
            SELECT count(*) INTO v_found
                FROM evidence.manual_observations o
                JOIN evidence.documents d ON d.id = o.document_id
                WHERE o.id::text = ANY (v_ids);
            IF EXISTS (
                SELECT 1 FROM evidence.manual_observations o
                JOIN evidence.documents d ON d.id = o.document_id
                WHERE o.id::text = ANY(v_ids) AND o.validity = 'valuta'
                    AND (EXISTS (SELECT 1 FROM evidence.observation_withdrawals w
                                 WHERE w.observation_id = o.id)
                         OR EXISTS (SELECT 1 FROM evidence.document_withdrawals w
                                    WHERE w.document_id = d.id))
            ) THEN
                RAISE EXCEPTION 'De valutabron is intussen ingetrokken'
                    USING ERRCODE = 'foreign_key_violation', CONSTRAINT = 'document_source';
            END IF;
            IF v_found < cardinality(v_ids) THEN
                RAISE EXCEPTION 'De documentbron is verwijderd'
                    USING ERRCODE = 'foreign_key_violation', CONSTRAINT = 'document_source';
            END IF;
            RETURN NEW;
        END
        $$
        """)


def downgrade() -> None:
    raise NotImplementedError("0034 is alleen vooruit; herstel een passende back-up")
