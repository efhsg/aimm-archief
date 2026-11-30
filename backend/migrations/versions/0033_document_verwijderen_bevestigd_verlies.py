"""Documentverwijdering toetst ook het bevestigde verlies.

`evidence.delete_document(aandeel, document)` uit 0032 maakt plaats voor
`evidence.delete_document(aandeel, document, waarnemingen, keuzes)`. Die vergrendelt en toetst de
tegenhouders als in 0032, geeft daarna niets terug en wist niets als meer waarnemingen of keuzes
zouden verdwijnen dan de aanroeper bevestigde, en wist anders hetzelfde als in 0032. aimm_app
houdt alleen `EXECUTE`. Uitsluitend vooruit.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0033"
down_revision: str | Sequence[str] | None = "0032"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("DROP FUNCTION evidence.delete_document(uuid, uuid)")
    op.execute(
        """
        CREATE FUNCTION evidence.delete_document(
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
    function = "evidence.delete_document(uuid, uuid, bigint, bigint)"
    op.execute(f"REVOKE ALL ON FUNCTION {function} FROM PUBLIC")
    op.execute(f"GRANT EXECUTE ON FUNCTION {function} TO aimm_app")


def downgrade() -> None:
    raise NotImplementedError("0033 is alleen vooruit; herstel een passende back-up")
