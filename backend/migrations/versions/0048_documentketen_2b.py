"""Evidence en Equity Intelligence: de tekst waarop een documentwaarde of notitiebron rust, en
de uitleesronde van een cijferrun (documentketen 2b).

- Een nieuwe handmatige waarneming verwijst naar haar citaat (`citation_id`); een herlevering
  legt ook haar regel vast (`line`). Oudere rijen blijven zonder. `before_2b` is waar voor elke
  waarneming van vóór deze migratie (de standaardwaarde bij het toevoegen, zonder UPDATE) en
  onwaar voor elke nieuwe: alleen een oude waarneming zonder tekst houdt bij een PDF haar
  paginalink.
- Een cijferrun legt vast welke uitleesronde hij las (`text_run_id`); oudere runs zonder.
- `equity_intelligence.note_citations` legt per bronverwijzing van een notitie haar citaat
  vast, leeg als er geen tekst stond; een bronverwijzing zonder rij is van vóór 2b. De rij
  verdwijnt met de notitie of met de bronverwijzing.
- Een citaat van een aanbeveling en een geciteerde bronverwijzing van een notitie houden een
  document tegen (soort `notitie`, met het notitie-ID); `delete_document` wist de citaten van
  zijn waarnemingen mee.

Uitsluitend vooruit migreren.

Revision ID: 0048
Revises: 0047
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0048"
down_revision: str | Sequence[str] | None = "0047"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE evidence.manual_observations ADD COLUMN citation_id uuid "
        "CONSTRAINT fk_manual_observations_citation REFERENCES evidence.citations (id)"
    )
    op.execute(
        "ALTER TABLE evidence.manual_observations "
        "ADD COLUMN before_2b boolean NOT NULL DEFAULT true"
    )
    op.execute("ALTER TABLE evidence.manual_observations ALTER COLUMN before_2b SET DEFAULT false")
    op.execute("ALTER TABLE evidence.figure_redeliveries ADD COLUMN line text")
    op.execute("ALTER TABLE evidence.figure_runs ADD COLUMN text_run_id uuid")
    op.execute(
        """
        CREATE TABLE equity_intelligence.note_citations (
            note_id uuid NOT NULL CONSTRAINT fk_note_citations_note
                REFERENCES equity_intelligence.notes (id) ON DELETE CASCADE,
            document_id uuid NOT NULL,
            position integer NOT NULL CONSTRAINT ck_note_citations_position
                CHECK (position >= 1),
            citation_id uuid,
            CONSTRAINT pk_note_citations PRIMARY KEY (note_id, document_id, position)
        )
        """
    )
    op.execute(
        "GRANT SELECT, INSERT, UPDATE, DELETE ON equity_intelligence.note_citations TO aimm_app"
    )
    op.execute(
        """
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
            SELECT 'citaat', c.id FROM evidence.citations c
            WHERE c.document_id = p_document_id AND c.id IN (
                SELECT x.id FROM equity_intelligence.recommendations a,
                    equity_intelligence.citation_ids(a.onderbouwing, a.aannames) AS x(id)
            )
            UNION ALL
            SELECT DISTINCT 'notitie', n.note_id FROM equity_intelligence.note_citations n
            WHERE n.document_id = p_document_id AND n.citation_id IS NOT NULL
        $$
        """
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION evidence.delete_document(
            p_security_id uuid, p_document_id uuid, p_observations bigint, p_choices bigint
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
            -- Na de toets zijn alle keuzes erop ingetrokken; een keuze die tussen de telling
            -- van de aanroeper en deze toets werd ingetrokken, telt hier mee. Wat hierna
            -- verdwijnt, is precies wat hier geteld is: een nieuwe waarneming of keuze wacht
            -- op de documentlock.
            IF (SELECT count(*) FROM evidence.manual_observations o
                    WHERE o.document_id = p_document_id) > p_observations
                OR (SELECT count(*) FROM evidence.choices c
                    JOIN evidence.manual_observations o ON c.origin = o.id::text
                    WHERE c.source = 'document' AND o.document_id = p_document_id) > p_choices
            THEN
                RETURN;
            END IF;
            DELETE FROM evidence.choice_withdrawals w
                USING evidence.choices c, evidence.manual_observations o
                WHERE w.choice_id = c.id AND c.source = 'document' AND c.origin = o.id::text
                    AND o.document_id = p_document_id;
            DELETE FROM evidence.choices c USING evidence.manual_observations o
                WHERE c.source = 'document' AND c.origin = o.id::text
                    AND o.document_id = p_document_id;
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
        """
    )


def downgrade() -> None:
    raise NotImplementedError("0048 is alleen vooruit; herstel een passende back-up")
