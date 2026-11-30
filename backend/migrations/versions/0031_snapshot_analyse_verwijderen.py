"""Een snapshot of analyse verwijderen: één databasefunctie per module, alleen samen compleet.

Equity Intelligence, Analytics en Evidence wissen elk de rijen voor gekozen ID's van één aandeel
via een eigen functie (`SECURITY DEFINER`, vaste `search_path`); aimm_app krijgt alleen
`EXECUTE` en geen `DELETE`-recht op runs, aanbevelingen, beslissingen, citaten of snapshots.

- `equity_intelligence.delete_analyses(aandeel, runs[])` vergrendelt de runs, wist hun
  beslissingen en aanbevelingen en geeft de citaat-ID's uit onderbouwing en aannames terug.
- `analytics.delete_runs(aandeel, runs[])` wist de runs; de aanbevelingsopdrachten gaan mee via
  de cascade uit 0030.
- `evidence.delete_citations(aandeel, citaten[])` wist citaten van documenten van het aandeel,
  maar weigert een citaat waar nog een aanbeveling naar verwijst.
- `evidence.delete_snapshot(onderneming, snapshot)` wist het snapshot.

Geen onvolledige verwijdering kan committen, ook niet bij rechtstreekse aanroepen:
- een run verwijst nu naar haar snapshot (`run_snapshot`); de bestaande sleutels naar de ouder
  en van aanbevelingen en beslissingen naar de run houden afstammelingen en adviezen vast;
- een uitgestelde trigger op aanbevelingen en beslissingen laat de commit falen zolang hun run
  of de citaten van een gewiste aanbeveling nog bestaan.
De sleutel `run_snapshot` laat ook een run maken op een intussen gewist snapshot falen; een
gelijktijdige aanmaak wacht op de rijvergrendeling van het snapshot. Uitsluitend vooruit.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0031"
down_revision: str | Sequence[str] | None = "0030"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# De citaat-ID's van één aanbeveling, uit de bronnen van onderbouwing en aannames.
_CITATEN = """
    SELECT (b ->> 'citaat_id')::uuid
    FROM jsonb_array_elements(coalesce(p_onderbouwing, '[]') || coalesce(p_aannames, '[]')) e,
        jsonb_array_elements(coalesce(e -> 'bronnen', '[]')) b
    WHERE b ? 'citaat_id'
"""


def upgrade() -> None:
    op.execute(
        "ALTER TABLE analytics.runs ADD CONSTRAINT run_snapshot "
        "FOREIGN KEY (snapshot_id) REFERENCES evidence.snapshots (id)"
    )
    op.execute("CREATE INDEX ix_runs_snapshot ON analytics.runs (snapshot_id)")
    op.execute("CREATE INDEX ix_runs_parent ON analytics.runs (parent_id)")
    op.execute(
        f"""
        CREATE FUNCTION equity_intelligence.citation_ids(p_onderbouwing jsonb, p_aannames jsonb)
            RETURNS SETOF uuid LANGUAGE sql IMMUTABLE SET search_path = pg_catalog, pg_temp
        AS $$ {_CITATEN} $$
        """
    )
    op.execute(
        """
        CREATE FUNCTION equity_intelligence.delete_analyses(p_security_id uuid, p_run_ids uuid[])
            RETURNS SETOF uuid
            LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp
        AS $$
        BEGIN
            -- Serialiseer met de verwijzende sleutels van nieuwe adviezen en varianten.
            PERFORM 1 FROM analytics.runs r
                WHERE r.security_id = p_security_id AND r.id = ANY (p_run_ids)
                ORDER BY r.id FOR UPDATE;
            DELETE FROM equity_intelligence.decisions d USING analytics.runs r
                WHERE d.run_id = r.id AND r.security_id = p_security_id
                    AND r.id = ANY (p_run_ids);
            RETURN QUERY
                WITH gewist AS (
                    DELETE FROM equity_intelligence.recommendations a USING analytics.runs r
                        WHERE a.run_id = r.id AND r.security_id = p_security_id
                            AND r.id = ANY (p_run_ids)
                        RETURNING a.onderbouwing, a.aannames
                )
                SELECT DISTINCT c.id
                FROM gewist g,
                    equity_intelligence.citation_ids(g.onderbouwing, g.aannames) AS c(id);
        END
        $$
        """
    )
    op.execute(
        """
        CREATE FUNCTION analytics.delete_runs(p_security_id uuid, p_run_ids uuid[])
            RETURNS void
            LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp
        AS $$
        BEGIN
            DELETE FROM analytics.runs r
                WHERE r.security_id = p_security_id AND r.id = ANY (p_run_ids);
        END
        $$
        """
    )
    op.execute(
        """
        CREATE FUNCTION evidence.delete_citations(p_security_id uuid, p_citation_ids uuid[])
            RETURNS void
            LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp
        AS $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM equity_intelligence.recommendations a,
                    equity_intelligence.citation_ids(a.onderbouwing, a.aannames) AS c(id)
                WHERE c.id = ANY (p_citation_ids)
            ) THEN
                RAISE EXCEPTION 'Alleen een hele analyse: een aanbeveling citeert dit nog'
                    USING ERRCODE = 'insufficient_privilege';
            END IF;
            DELETE FROM evidence.citations c USING evidence.documents d
                WHERE c.document_id = d.id AND d.security_id = p_security_id
                    AND c.id = ANY (p_citation_ids);
        END
        $$
        """
    )
    op.execute(
        """
        CREATE FUNCTION evidence.delete_snapshot(p_company_id uuid, p_snapshot_id uuid)
            RETURNS boolean
            LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp
        AS $$
        BEGIN
            DELETE FROM evidence.snapshots s
                WHERE s.id = p_snapshot_id AND s.company_id = p_company_id;
            RETURN FOUND;
        END
        $$
        """
    )
    op.execute(
        """
        CREATE FUNCTION equity_intelligence.require_whole_analysis() RETURNS trigger
            LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp
        AS $$
        BEGIN
            IF EXISTS (SELECT 1 FROM analytics.runs r WHERE r.id = OLD.run_id) THEN
                RAISE EXCEPTION 'Alleen een hele analyse: de run bestaat nog'
                    USING ERRCODE = 'insufficient_privilege';
            END IF;
            -- Een beslissing heeft geen onderbouwing; los nesten, want OLD kent die velden niet.
            IF TG_TABLE_NAME = 'recommendations' THEN
                IF EXISTS (
                    SELECT 1 FROM evidence.citations c
                    WHERE c.id IN (
                        SELECT x.id FROM equity_intelligence.citation_ids(
                            OLD.onderbouwing, OLD.aannames
                        ) AS x(id)
                    )
                ) THEN
                    RAISE EXCEPTION 'Alleen een hele analyse: haar citaten bestaan nog'
                        USING ERRCODE = 'insufficient_privilege';
                END IF;
            END IF;
            RETURN NULL;
        END
        $$
        """
    )
    for table in ("recommendations", "decisions"):
        op.execute(
            f"""
            CREATE CONSTRAINT TRIGGER whole_analysis
                AFTER DELETE ON equity_intelligence.{table}
                DEFERRABLE INITIALLY DEFERRED
                FOR EACH ROW EXECUTE FUNCTION equity_intelligence.require_whole_analysis()
            """
        )
    op.execute("REVOKE ALL ON FUNCTION equity_intelligence.require_whole_analysis() FROM PUBLIC")
    for function in (
        "equity_intelligence.delete_analyses(uuid, uuid[])",
        "analytics.delete_runs(uuid, uuid[])",
        "evidence.delete_citations(uuid, uuid[])",
        "evidence.delete_snapshot(uuid, uuid)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION {function} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION {function} TO aimm_app")


def downgrade() -> None:
    raise NotImplementedError("0031 is alleen vooruit; herstel een passende back-up")
