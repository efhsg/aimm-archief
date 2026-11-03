"""Evidence: leveranciersimport, ruwe leveringen en genormaliseerde feiten

Alles in schema `evidence` is alleen toevoegen: aimm_app mag lezen en toevoegen, niet
wijzigen of verwijderen. Een levering is uniek per notering, dataset en inhoudshash,
zodat een gelijke payload geen nieuwe levering of feiten maakt. Feiten horen bij één
levering en normalisatieversie. Noteringen worden bewust niet met een foreign key aan
schema `securities` gekoppeld: modules lezen elkaars tabellen niet. Uitsluitend
vooruit migreren.

Revision ID: 0005
Revises: 0004
Create Date: 2026-11-03
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0005"
down_revision: str | Sequence[str] | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_DATASET = "CHECK (dataset IN ('eod', 'div', 'splits', 'fundamentals'))"


def upgrade() -> None:
    op.execute("CREATE SCHEMA evidence")
    op.execute(
        f"""
        CREATE TABLE evidence.deliveries (
            id uuid CONSTRAINT pk_deliveries PRIMARY KEY,
            provider text NOT NULL,
            listing_id uuid NOT NULL,
            provider_code text NOT NULL,
            dataset text NOT NULL CONSTRAINT ck_deliveries_dataset {_DATASET},
            content_hash text NOT NULL
                CONSTRAINT ck_deliveries_content_hash CHECK (content_hash ~ '^[0-9a-f]{{64}}$'),
            payload jsonb NOT NULL,
            fetched_at timestamptz NOT NULL,
            CONSTRAINT uq_deliveries_content UNIQUE (provider, listing_id, dataset, content_hash)
        )
        """
    )
    op.execute(
        f"""
        CREATE TABLE evidence.imports (
            id uuid CONSTRAINT pk_imports PRIMARY KEY,
            provider text NOT NULL,
            listing_id uuid NOT NULL,
            provider_code text NOT NULL,
            dataset text NOT NULL CONSTRAINT ck_imports_dataset {_DATASET},
            endpoint text NOT NULL,
            endpoint_version text,
            parameters jsonb NOT NULL,
            period_from date,
            period_to date,
            fetched_at timestamptz NOT NULL,
            http_status integer,
            request_count integer NOT NULL
                CONSTRAINT ck_imports_request_count CHECK (request_count >= 0),
            outcome text NOT NULL CONSTRAINT ck_imports_outcome
                CHECK (outcome IN ('published', 'unchanged', 'failed')),
            error text,
            delivery_id uuid CONSTRAINT fk_imports_delivery_id_deliveries
                REFERENCES evidence.deliveries,
            fact_count integer NOT NULL CONSTRAINT ck_imports_fact_count CHECK (fact_count >= 0),
            normalization_version smallint,
            recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            CONSTRAINT ck_imports_success CHECK (
                outcome = 'failed'
                OR (delivery_id IS NOT NULL AND normalization_version IS NOT NULL AND error IS NULL)
            ),
            CONSTRAINT ck_imports_failure CHECK (outcome <> 'failed' OR error IS NOT NULL),
            CONSTRAINT ck_imports_no_secret CHECK (NOT parameters ? 'api_token')
        )
        """
    )
    op.execute(
        "CREATE INDEX ix_imports_listing_dataset "
        "ON evidence.imports (listing_id, dataset, fetched_at DESC)"
    )
    op.execute("CREATE INDEX ix_imports_delivery_id ON evidence.imports (delivery_id)")
    op.execute(
        """
        CREATE TABLE evidence.price_observations (
            delivery_id uuid NOT NULL CONSTRAINT fk_price_observations_delivery_id_deliveries
                REFERENCES evidence.deliveries,
            normalization_version smallint NOT NULL,
            listing_id uuid NOT NULL,
            trade_date date NOT NULL,
            open numeric,
            high numeric,
            low numeric,
            close numeric,
            adjusted_close numeric,
            volume numeric,
            currency text NOT NULL
                CONSTRAINT ck_price_observations_currency CHECK (currency ~ '^[A-Z]{3}$'),
            CONSTRAINT pk_price_observations
                PRIMARY KEY (delivery_id, normalization_version, trade_date)
        )
        """
    )
    op.execute(
        """
        CREATE TABLE evidence.capital_actions (
            delivery_id uuid NOT NULL CONSTRAINT fk_capital_actions_delivery_id_deliveries
                REFERENCES evidence.deliveries,
            normalization_version smallint NOT NULL,
            position integer NOT NULL,
            listing_id uuid NOT NULL,
            kind text NOT NULL
                CONSTRAINT ck_capital_actions_kind CHECK (kind IN ('dividend', 'split')),
            ex_date date NOT NULL,
            declaration_date date,
            record_date date,
            payment_date date,
            dividend_period text,
            amount numeric,
            currency text CONSTRAINT ck_capital_actions_currency CHECK (currency ~ '^[A-Z]{3}$'),
            numerator numeric,
            denominator numeric,
            CONSTRAINT ck_capital_actions_shape CHECK (
                (kind = 'dividend' AND currency IS NOT NULL
                    AND numerator IS NULL AND denominator IS NULL)
                OR (kind = 'split' AND numerator > 0 AND denominator > 0
                    AND amount IS NULL AND currency IS NULL)
            ),
            CONSTRAINT pk_capital_actions
                PRIMARY KEY (delivery_id, normalization_version, position)
        )
        """
    )
    op.execute("GRANT USAGE ON SCHEMA evidence TO aimm_app")
    op.execute("GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA evidence TO aimm_app")


def downgrade() -> None:
    raise NotImplementedError("0005 is alleen vooruit; herstel een passende back-up")
