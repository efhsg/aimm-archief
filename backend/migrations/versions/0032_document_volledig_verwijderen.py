"""Een document volledig verwijderen: één Evidence-functie toetst tegenhouders en wist.

`evidence.document_blockers(document)` geeft de tegenhouders: een niet-ingetrokken keuze op een
waarneming van het document, een snapshot met zo'n waarneming als bron (ook via een keuze) en
een citaat naar het document.

`evidence.delete_document(aandeel, document, waarnemingen, keuzes)` (`SECURITY DEFINER`, vaste
`search_path`) vergrendelt het document en zijn extractie, weigert bij een tegenhouder, geeft
niets terug en wist niets als meer waarnemingen of keuzes zouden verdwijnen dan bevestigd, en
wist anders in één opdracht het document met herkomst, extractie, passages, intrekking,
cijferruns (de herleveringen gaan mee via hun cascade), alle waarnemingen op het document met
hun intrekkingen en de (dan alle ingetrokken) keuzes erop. Ze geeft inhoudshash en
opslagverwijzing, zodat Application na de commit het bestand kan opruimen. aimm_app krijgt
alleen `EXECUTE`; het `DELETE`-recht op documenten, herkomst en cijferruns uit 0009, 0014 en
0020 vervalt.

Volgorde: een keuze op een documentwaarneming en een snapshot met zo'n bron vergrendelen bij
het vastleggen het document gedeeld (trigger `document_source`), zoals een waarneming en een
citaat dat via hun verwijzende sleutel doen. Wie eerst vastlegt, is daarna een tegenhouder;
na het verwijderen faalt het vastleggen. Uitsluitend vooruit.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0032"
down_revision: str | Sequence[str] | None = "0031"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TABLES = (
    "documents",
    "document_origins",
    "document_withdrawals",
    "figure_runs",
    "manual_observations",
    "observation_withdrawals",
    "choices",
    "choice_withdrawals",
)


def upgrade() -> None:
    op.execute(
        """
        CREATE FUNCTION evidence.document_blockers(p_document_id uuid)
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
            WHERE s.company_id IN (SELECT w.company_id FROM waarnemingen w)
                AND EXISTS (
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
        """
    )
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
    op.execute(
        """
        CREATE FUNCTION evidence.require_document_source() RETURNS trigger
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
            IF v_found < cardinality(v_ids) THEN
                RAISE EXCEPTION 'De documentbron is verwijderd'
                    USING ERRCODE = 'foreign_key_violation', CONSTRAINT = 'document_source';
            END IF;
            RETURN NEW;
        END
        $$
        """
    )
    for table in ("choices", "snapshots"):
        op.execute(
            f"""
            CREATE TRIGGER document_source BEFORE INSERT ON evidence.{table}
                FOR EACH ROW EXECUTE FUNCTION evidence.require_document_source()
            """
        )
    op.execute("REVOKE ALL ON FUNCTION evidence.require_document_source() FROM PUBLIC")
    for function in (
        "evidence.document_blockers(uuid)",
        "evidence.delete_document(uuid, uuid, bigint, bigint)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION {function} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION {function} TO aimm_app")
    op.execute("REVOKE DELETE ON " + ", ".join(f"evidence.{t}" for t in _TABLES) + " FROM aimm_app")


def downgrade() -> None:
    raise NotImplementedError("0032 is alleen vooruit; herstel een passende back-up")
