"""Een heel dossier verwijderen: één databasefunctie in Evidence en één in Securities

De enige uitzondering op blijvend bronbehoud. aimm_app krijgt geen DELETE-recht op
leveringen, waarnemingen, keuzes, snapshots of de Securities-tabellen; een losse rij blijft
dus onverwijderbaar. Elke functie wist alleen alle rijen van één dossier in haar eigen schema
en draait als eigenaar (`SECURITY DEFINER`, vaste `search_path`); aimm_app krijgt alleen
`EXECUTE`. De functies verwijderen expliciet in volgorde, zonder ON DELETE CASCADE.

De twee functies slagen alleen samen, in één transactie en voor precies hetzelfde dossier.
`securities.delete_security` draait eerst en legt de scope die ze wiste (aandeel, onderneming,
alle noteringen) vast als toestemming in `securities.dossier_deletions`. Een uitgestelde
constraint-trigger laat de commit falen zolang die toestemming er nog staat. Alleen Securities
controleert en verbruikt die toestemming, met `securities.consume_dossier_deletion`: die slaagt
alleen bij precies die scope en als de identiteit niet opnieuw bestaat. `evidence.delete_dossier`
roept die functie aan en weigert zonder passende toestemming in de eigen transactie; Evidence
raakt zelf geen Securities-tabel. Zo verdwijnen waarnemingen, keuzes en snapshots alleen met het
hele dossier, en verdwijnt het aandeel niet zonder zijn Evidence-rijen. De tabel is na elke
commit leeg; aimm_app heeft er geen recht op en mag de verbruiksfunctie niet uitvoeren.
Securities verwijst nergens naar Evidence; Evidence kent al de identiteiten uit Securities.

`evidence.delete_dossier` wist van de onderneming boekjaren, handmatige waarnemingen, keuzes
en snapshots met hun intrekkingen, van het aandeel de documenten met extractie, passages,
herkomst en intrekking, en van de noteringen imports, leveringen en alle feiten. Ze geeft
inhoudshash en opslagverwijzing van elk verwijderd document, zodat Application daarna het
bestand kan opruimen. Documenten en extracties worden eerst vergrendeld, zoals bij het
verwijderen van één document: een lopende extractie of waarneming schrijft eerst af.

`securities.delete_security` wist identifiers, noteringen, het aandeel en zijn onderneming.
Heeft de onderneming nog een ander aandeel, dan faalt de verwijzende sleutel en draait de
transactie terug; Securities controleert dat vooraf zelf. Uitsluitend vooruit migreren.

Revision ID: 0019
Revises: 0018
Create Date: 2026-11-15
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0019"
down_revision: str | Sequence[str] | None = "0018"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE securities.dossier_deletions (
            security_id uuid PRIMARY KEY,
            company_id uuid NOT NULL,
            listing_ids uuid[] NOT NULL
        )
        """
    )
    # Ook de standaardrechten uit 0002 eraf: een zelf ingevoegde toestemming zou de controle
    # omzeilen.
    op.execute("REVOKE ALL ON securities.dossier_deletions FROM PUBLIC, aimm_app")
    op.execute(
        """
        CREATE FUNCTION securities.require_whole_dossier() RETURNS trigger
            LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp
        AS $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM securities.dossier_deletions d
                WHERE d.security_id = NEW.security_id
            ) THEN
                RAISE EXCEPTION 'Alleen een heel dossier: Evidence wiste het niet mee'
                    USING ERRCODE = 'insufficient_privilege';
            END IF;
            RETURN NULL;
        END
        $$
        """
    )
    op.execute(
        """
        CREATE CONSTRAINT TRIGGER whole_dossier AFTER INSERT ON securities.dossier_deletions
            DEFERRABLE INITIALLY DEFERRED
            FOR EACH ROW EXECUTE FUNCTION securities.require_whole_dossier()
        """
    )
    op.execute(
        """
        CREATE FUNCTION securities.consume_dossier_deletion(
            p_company_id uuid, p_security_id uuid, p_listing_ids uuid[]
        ) RETURNS boolean
            LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp
        AS $$
        BEGIN
            DELETE FROM securities.dossier_deletions d
                WHERE d.security_id = p_security_id
                    AND d.company_id = p_company_id
                    AND d.listing_ids @> p_listing_ids
                    AND d.listing_ids <@ p_listing_ids;
            RETURN FOUND
                AND NOT EXISTS (SELECT 1 FROM securities.securities s WHERE s.id = p_security_id)
                AND NOT EXISTS (SELECT 1 FROM securities.companies c WHERE c.id = p_company_id)
                AND NOT EXISTS (
                    SELECT 1 FROM securities.listings l WHERE l.id = ANY (p_listing_ids)
                );
        END
        $$
        """
    )
    op.execute(
        """
        CREATE FUNCTION evidence.delete_dossier(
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
    op.execute(
        """
        CREATE FUNCTION securities.delete_security(p_security_id uuid) RETURNS boolean
            LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp
        AS $$
        DECLARE
            v_company_id uuid;
            v_listing_ids uuid[];
        BEGIN
            DELETE FROM securities.provider_identifiers i
                USING securities.listings l
                WHERE i.listing_id = l.id AND l.security_id = p_security_id;
            WITH deleted AS (
                DELETE FROM securities.listings l WHERE l.security_id = p_security_id
                    RETURNING l.id
            )
            SELECT coalesce(array_agg(deleted.id), '{}') INTO v_listing_ids FROM deleted;
            DELETE FROM securities.securities s WHERE s.id = p_security_id
                RETURNING s.company_id INTO v_company_id;
            IF v_company_id IS NULL THEN
                RETURN false;
            END IF;
            DELETE FROM securities.companies c WHERE c.id = v_company_id;
            INSERT INTO securities.dossier_deletions (security_id, company_id, listing_ids)
                VALUES (p_security_id, v_company_id, v_listing_ids);
            RETURN true;
        END
        $$
        """
    )
    # Alleen de eigenaar, dus `evidence.delete_dossier`, voert deze twee uit; aimm_app niet.
    op.execute("REVOKE ALL ON FUNCTION securities.require_whole_dossier() FROM PUBLIC")
    op.execute(
        "REVOKE ALL ON FUNCTION securities.consume_dossier_deletion(uuid, uuid, uuid[]) FROM PUBLIC"
    )
    for function in (
        "evidence.delete_dossier(uuid, uuid, uuid[])",
        "securities.delete_security(uuid)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION {function} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION {function} TO aimm_app")


def downgrade() -> None:
    raise NotImplementedError("0019 is alleen vooruit; herstel een passende back-up")
