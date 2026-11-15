"""Een heel dossier verwijderen: één databasefunctie in Evidence en één in Securities

De enige uitzondering op blijvend bronbehoud. aimm_app krijgt geen DELETE-recht op
leveringen, waarnemingen, keuzes, snapshots of de Securities-tabellen; een losse rij blijft
dus onverwijderbaar. Elke functie wist alleen alle rijen van één dossier in haar eigen schema
en draait als eigenaar (`SECURITY DEFINER`, vaste `search_path`); aimm_app krijgt alleen
`EXECUTE`. De functies verwijderen expliciet in volgorde, zonder ON DELETE CASCADE.

`securities.delete_security` draait eerst. `evidence.delete_dossier` weigert daarna zolang
het aandeel, de onderneming of een van de noteringen in Securities nog bestaat: zo verdwijnen
waarnemingen, keuzes en snapshots alleen samen met het hele dossier in dezelfde transactie,
ook als aimm_app de functie zelf met een andere combinatie aanroept. Die controle leest alleen
of de identiteit nog bestaat; ze wijzigt niets in Securities.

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
        CREATE FUNCTION evidence.delete_dossier(
            p_company_id uuid, p_security_id uuid, p_listing_ids uuid[]
        ) RETURNS TABLE (file_sha256 text, file_storage_ref text)
            LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp
        AS $$
        BEGIN
            IF EXISTS (SELECT 1 FROM securities.securities s WHERE s.id = p_security_id)
                OR EXISTS (SELECT 1 FROM securities.companies c WHERE c.id = p_company_id)
                OR EXISTS (
                    SELECT 1 FROM securities.listings l WHERE l.id = ANY (p_listing_ids)
                )
            THEN
                RAISE EXCEPTION 'Alleen een dossier waarvan Securities het aandeel al wiste'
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
        BEGIN
            DELETE FROM securities.provider_identifiers i
                USING securities.listings l
                WHERE i.listing_id = l.id AND l.security_id = p_security_id;
            DELETE FROM securities.listings l WHERE l.security_id = p_security_id;
            DELETE FROM securities.securities s WHERE s.id = p_security_id
                RETURNING s.company_id INTO v_company_id;
            IF v_company_id IS NULL THEN
                RETURN false;
            END IF;
            DELETE FROM securities.companies c WHERE c.id = v_company_id;
            RETURN true;
        END
        $$
        """
    )
    for function in (
        "evidence.delete_dossier(uuid, uuid, uuid[])",
        "securities.delete_security(uuid)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION {function} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION {function} TO aimm_app")


def downgrade() -> None:
    raise NotImplementedError("0019 is alleen vooruit; herstel een passende back-up")
