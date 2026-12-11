"""Evidence: geen keuzes meer (bronvolgorde zonder keuzes, besluit D2).

Een snapshot neemt per begrip en periode de eerste geldige bron volgens een vaste
bronvolgorde; Erwin maakt geen keuzes meer. Daarom verdwijnen `evidence.choices` en
`evidence.choice_withdrawals` met hun trigger, en het keuzedeel uit dossier- en
documentverwijdering:

- `evidence.delete_dossier` (0036) wist geen keuzes meer.
- `evidence.document_blockers` (0048) kent geen soort `keuze` meer; een snapshot met een
  waarneming op het document als bron blijft tegenhouder.
- `evidence.delete_document(aandeel, document, waarnemingen)` vervangt de versie met een
  aantal keuzes; aimm_app houdt alleen `EXECUTE`.
- `evidence.require_document_source` (0034) toetst alleen nog snapshots.
- Een correctie mag ook een SEC-waarde betwisten (`ck_manual_observations_disputed_source`).

Opgeslagen snapshots blijven ongewijzigd: hun `choice_id` en `choice_reason` per waarde
blijven leesbaar. Uitsluitend vooruit migreren.

Revision ID: 0050
Revises: 0049
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0050"
down_revision: str | Sequence[str] | None = "0049"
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
    # Een oud snapshot met een keuzewaarde op een documentwaarneming noemt die waarneming ook
    # bij zijn bronnen; de bronnentoets vindt het dus zonder keuzetabel.
    op.execute("""
        CREATE OR REPLACE FUNCTION evidence.document_blockers(p_document_id uuid)
            RETURNS TABLE (kind text, id uuid)
            LANGUAGE sql STABLE SET search_path = pg_catalog, pg_temp
        AS $$
            WITH waarnemingen AS (
                SELECT o.id::text AS id
                FROM evidence.manual_observations o WHERE o.document_id = p_document_id
            )
            SELECT 'snapshot', s.id FROM evidence.snapshots s
            WHERE EXISTS (
                    SELECT 1 FROM jsonb_array_elements(s.snapshot_values) v,
                        jsonb_array_elements(coalesce(v -> 'sources', '[]')) b
                    WHERE b ->> 'source' = 'document'
                        AND b ->> 'origin' IN (SELECT w.id FROM waarnemingen w)
                )
            UNION ALL
            SELECT 'citaat', c.id FROM evidence.citations c
            WHERE c.document_id = p_document_id AND c.id IN (
                SELECT x.id FROM equity_intelligence.recommendations a,
                    equity_intelligence.citation_ids(a.onderbouwing, a.aannames) AS x(id)
            )
            UNION ALL
            SELECT DISTINCT 'notitie', n.note_id FROM equity_intelligence.note_citations n
            WHERE n.document_id = p_document_id AND n.citation_id IS NOT NULL
        $$
        """)
    op.execute("DROP FUNCTION evidence.delete_document(uuid, uuid, bigint, bigint)")
    op.execute("""
        CREATE FUNCTION evidence.delete_document(
            p_security_id uuid, p_document_id uuid, p_observations bigint
        )
            RETURNS TABLE (file_sha256 text, file_storage_ref text)
            LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp
        AS $$
        BEGIN
            -- Eerst het document, dan zijn extractie: een lopende extractie of cijferrun
            -- schrijft eerst af; een latere vindt geen document meer.
            PERFORM 1 FROM evidence.documents d
                WHERE d.id = p_document_id AND d.security_id = p_security_id FOR UPDATE;
            IF NOT FOUND THEN
                RETURN;
            END IF;
            PERFORM 1 FROM evidence.document_extractions e
                WHERE e.document_id = p_document_id FOR UPDATE;
            IF EXISTS (SELECT 1 FROM evidence.document_blockers(p_document_id)) THEN
                RAISE EXCEPTION 'Het document wordt nog gebruikt; trek het in'
                    USING ERRCODE = 'insufficient_privilege';
            END IF;
            -- Wat hierna verdwijnt, is precies wat de aanroeper bevestigde: een nieuwe
            -- waarneming wacht op de documentlock.
            IF (SELECT count(*) FROM evidence.manual_observations o
                    WHERE o.document_id = p_document_id) > p_observations
            THEN
                RETURN;
            END IF;
            DELETE FROM evidence.observation_withdrawals w USING evidence.manual_observations o
                WHERE w.observation_id = o.id AND o.document_id = p_document_id;
            DELETE FROM evidence.manual_observations o WHERE o.document_id = p_document_id;
            -- Geen aanbeveling of notitie citeert het document nog (de toets hierboven): de
            -- citaten van zijn waarnemingen gaan mee, net als een citaat dat geen notitie meer
            -- gebruikt (documentketen 2b).
            DELETE FROM evidence.citations c WHERE c.document_id = p_document_id;
            DELETE FROM evidence.figure_runs f WHERE f.document_id = p_document_id;
            DELETE FROM evidence.document_passages p WHERE p.document_id = p_document_id;
            DELETE FROM evidence.document_extractions e WHERE e.document_id = p_document_id;
            DELETE FROM evidence.document_origins g WHERE g.document_id = p_document_id;
            DELETE FROM evidence.document_withdrawals w WHERE w.document_id = p_document_id;
            RETURN QUERY
                DELETE FROM evidence.documents d WHERE d.id = p_document_id
                RETURNING d.sha256, d.storage_ref;
        END
        $$
        """)
    function = "evidence.delete_document(uuid, uuid, bigint)"
    op.execute(f"REVOKE ALL ON FUNCTION {function} FROM PUBLIC")
    op.execute(f"GRANT EXECUTE ON FUNCTION {function} TO aimm_app")
    op.execute("""
        CREATE OR REPLACE FUNCTION evidence.require_document_source() RETURNS trigger
            LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp
        AS $$
        DECLARE
            v_ids text[];
            v_found integer;
        BEGIN
            SELECT coalesce(array_agg(DISTINCT b ->> 'origin'), '{}') INTO v_ids
            FROM jsonb_array_elements(NEW.snapshot_values) v,
                jsonb_array_elements(coalesce(v -> 'sources', '[]')) b
            WHERE b ->> 'source' = 'document';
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
    op.execute("DROP TRIGGER document_source ON evidence.choices")
    op.execute("DROP TABLE evidence.choice_withdrawals")
    op.execute("DROP TABLE evidence.choices")
    op.execute("""
        ALTER TABLE evidence.manual_observations
            DROP CONSTRAINT ck_manual_observations_disputed_source,
            ADD CONSTRAINT ck_manual_observations_disputed_source
                CHECK (disputed_source IN ('esef', 'sec', 'eodhd'));
    """)


def downgrade() -> None:
    raise NotImplementedError("0050 is alleen vooruit; herstel een passende back-up")
