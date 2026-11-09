"""Evidence: handmatige waarnemingen met documentvindplaats, en intrekkingen (F2.9)

Een handmatige waarneming hoort bij een onderneming (alleen een ID, zonder verwijzing naar
Securities) en heeft een vindplaats in een document: de verwijzende sleutel naar
`evidence.documents` heeft geen cascade, zodat de database het wissen van zo'n document
weigert. De periode is het label uit de kalender bij het vastleggen, met begin (alleen bij
een stroom) en einde. Bij een correctie staat de betwiste waarde erbij, met bronsoort,
filing- of leverings-ID en bronpad.

Intrekken wist niets: een ingetrokken waarneming en een ingetrokken document krijgen elk een
rij in een eigen tabel, met moment (en bij een waarneming de reden). Zoals de rest van
schema `evidence`: aimm_app mag hier alleen lezen en toevoegen. Uitsluitend vooruit migreren.

Revision ID: 0013
Revises: 0012
Create Date: 2026-11-09
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0013"
down_revision: str | Sequence[str] | None = "0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE evidence.manual_observations (
            id uuid CONSTRAINT pk_manual_observations PRIMARY KEY,
            company_id uuid NOT NULL,
            concept text NOT NULL,
            period_kind text NOT NULL CONSTRAINT ck_manual_observations_period_kind
                CHECK (period_kind IN ('boekjaar', 'kwartaal')),
            period_label text NOT NULL,
            period_start date,
            period_end date NOT NULL,
            value numeric NOT NULL,
            unit text NOT NULL
                CONSTRAINT ck_manual_observations_unit CHECK (unit IN ('bedrag', 'aantal')),
            currency text
                CONSTRAINT ck_manual_observations_currency CHECK (currency ~ '^[A-Z]{3}$'),
            document_id uuid NOT NULL CONSTRAINT fk_manual_observations_document
                REFERENCES evidence.documents (id),
            position integer NOT NULL
                CONSTRAINT ck_manual_observations_position CHECK (position >= 1),
            reason text NOT NULL
                CONSTRAINT ck_manual_observations_reason CHECK (btrim(reason) <> ''),
            disputed_source text CONSTRAINT ck_manual_observations_disputed_source
                CHECK (disputed_source IN ('esef', 'eodhd')),
            disputed_origin text,
            disputed_path text,
            disputed_value numeric,
            recorded_at timestamptz NOT NULL,
            CONSTRAINT ck_manual_observations_currency_unit
                CHECK ((unit = 'bedrag') = (currency IS NOT NULL)),
            CONSTRAINT ck_manual_observations_period
                CHECK (period_start IS NULL OR period_start <= period_end),
            CONSTRAINT ck_manual_observations_disputed CHECK (
                (disputed_source IS NULL) = (disputed_origin IS NULL)
                AND (disputed_source IS NULL) = (disputed_path IS NULL)
                AND (disputed_source IS NULL) = (disputed_value IS NULL)
            )
        )
        """
    )
    op.execute(
        "CREATE INDEX ix_manual_observations_company ON evidence.manual_observations "
        "(company_id, recorded_at)"
    )
    op.execute(
        "CREATE INDEX ix_manual_observations_document ON evidence.manual_observations (document_id)"
    )
    op.execute(
        """
        CREATE TABLE evidence.observation_withdrawals (
            observation_id uuid CONSTRAINT pk_observation_withdrawals PRIMARY KEY
                CONSTRAINT fk_observation_withdrawals_observation
                REFERENCES evidence.manual_observations (id),
            reason text NOT NULL
                CONSTRAINT ck_observation_withdrawals_reason CHECK (btrim(reason) <> ''),
            withdrawn_at timestamptz NOT NULL DEFAULT clock_timestamp()
        )
        """
    )
    op.execute(
        """
        CREATE TABLE evidence.document_withdrawals (
            document_id uuid CONSTRAINT pk_document_withdrawals PRIMARY KEY
                CONSTRAINT fk_document_withdrawals_document REFERENCES evidence.documents (id),
            withdrawn_at timestamptz NOT NULL DEFAULT clock_timestamp()
        )
        """
    )
    op.execute(
        "GRANT SELECT, INSERT ON evidence.manual_observations, "
        "evidence.observation_withdrawals, evidence.document_withdrawals TO aimm_app"
    )


def downgrade() -> None:
    raise NotImplementedError("0013 is alleen vooruit; herstel een passende back-up")
