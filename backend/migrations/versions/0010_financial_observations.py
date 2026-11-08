"""Evidence: financiële waarnemingen uit `fundamentals` (F2.7)

Eén rij per begrip en leveranciersperiode van een levering en normalisatieversie, zoals
de andere feiten. `provider_key` is de datum waaronder de leverancier de rij levert (een
kalenderlabel, geen einddatum van de periode); `position` bewaart de volgorde van de
normalisatie. Valuta is leeg alleen bij de eenheid `aantal`. Zoals de rest van schema
`evidence`: aimm_app mag alleen lezen en toevoegen. Uitsluitend vooruit migreren.

Revision ID: 0010
Revises: 0009
Create Date: 2026-11-08
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0010"
down_revision: str | Sequence[str] | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE evidence.financial_observations (
            delivery_id uuid NOT NULL CONSTRAINT fk_financial_observations_delivery_id_deliveries
                REFERENCES evidence.deliveries,
            normalization_version smallint NOT NULL,
            position integer NOT NULL,
            listing_id uuid NOT NULL,
            concept text NOT NULL,
            period_kind text NOT NULL CONSTRAINT ck_financial_observations_period_kind
                CHECK (period_kind IN ('boekjaar', 'kwartaal')),
            provider_key date NOT NULL,
            value numeric NOT NULL,
            unit text NOT NULL
                CONSTRAINT ck_financial_observations_unit CHECK (unit IN ('bedrag', 'aantal')),
            currency text
                CONSTRAINT ck_financial_observations_currency CHECK (currency ~ '^[A-Z]{3}$'),
            source_path text NOT NULL,
            CONSTRAINT ck_financial_observations_currency_required
                CHECK (currency IS NOT NULL OR unit = 'aantal'),
            CONSTRAINT pk_financial_observations PRIMARY KEY
                (delivery_id, normalization_version, concept, period_kind, provider_key),
            CONSTRAINT uq_financial_observations_position
                UNIQUE (delivery_id, normalization_version, position)
        )
        """
    )
    op.execute("GRANT SELECT, INSERT ON evidence.financial_observations TO aimm_app")


def downgrade() -> None:
    raise NotImplementedError("0010 is alleen vooruit; herstel een passende back-up")
