"""Evidence: keuzes, intrekkingen van keuzes en onveranderlijke snapshots (F2.9)

Een keuze hoort bij een onderneming (alleen een ID) en bewaart de gekozen waarde zelf: begrip,
periode zoals in de kalender bij het kiezen (begin alleen bij een stroom), waarde, eenheid,
valuta, bronsoort, oorsprong (filing-, leverings- of waarneming-ID), bronpad en reden. Een
herimport verandert haar dus niet. Intrekken wist niets: een eigen rij met reden en moment.

Een snapshot bewaart de opgenomen waarden met herkomst en de uitkomst van de
volledigheidscontrole met de catalogusversie, als JSON; zo blijft het leesbaar als een bron
later verandert. `fingerprint` is de SHA-256 van opgenomen waarden, peildatum en
catalogusversie: dezelfde inhoud geeft per onderneming het bestaande snapshot.

Zoals de rest van schema `evidence`: aimm_app mag hier alleen lezen en toevoegen.
Uitsluitend vooruit migreren.

Revision ID: 0015
Revises: 0014
Create Date: 2026-11-10
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0015"
down_revision: str | Sequence[str] | None = "0014"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE evidence.choices (
            id uuid CONSTRAINT pk_choices PRIMARY KEY,
            company_id uuid NOT NULL,
            concept text NOT NULL,
            period_kind text NOT NULL CONSTRAINT ck_choices_period_kind
                CHECK (period_kind IN ('boekjaar', 'kwartaal')),
            period_label text NOT NULL,
            period_start date,
            period_end date NOT NULL,
            value numeric NOT NULL,
            unit text NOT NULL CONSTRAINT ck_choices_unit CHECK (unit IN ('bedrag', 'aantal')),
            currency text CONSTRAINT ck_choices_currency CHECK (currency ~ '^[A-Z]{3}$'),
            source text NOT NULL
                CONSTRAINT ck_choices_source CHECK (source IN ('esef', 'eodhd', 'document')),
            origin text NOT NULL,
            source_path text NOT NULL,
            reason text NOT NULL CONSTRAINT ck_choices_reason CHECK (btrim(reason) <> ''),
            recorded_at timestamptz NOT NULL,
            CONSTRAINT ck_choices_currency_unit CHECK ((unit = 'bedrag') = (currency IS NOT NULL)),
            CONSTRAINT ck_choices_period CHECK (period_start IS NULL OR period_start <= period_end)
        )
        """
    )
    op.execute("CREATE INDEX ix_choices_company ON evidence.choices (company_id, recorded_at)")
    op.execute(
        """
        CREATE TABLE evidence.choice_withdrawals (
            choice_id uuid CONSTRAINT pk_choice_withdrawals PRIMARY KEY
                CONSTRAINT fk_choice_withdrawals_choice REFERENCES evidence.choices (id),
            reason text NOT NULL
                CONSTRAINT ck_choice_withdrawals_reason CHECK (btrim(reason) <> ''),
            withdrawn_at timestamptz NOT NULL DEFAULT clock_timestamp()
        )
        """
    )
    op.execute(
        """
        CREATE TABLE evidence.snapshots (
            id uuid CONSTRAINT pk_snapshots PRIMARY KEY,
            company_id uuid NOT NULL,
            reference_date date NOT NULL,
            catalog_version integer NOT NULL,
            outcome text NOT NULL
                CONSTRAINT ck_snapshots_outcome CHECK (outcome IN ('volledig', 'onvolledig')),
            fingerprint text NOT NULL,
            snapshot_values jsonb NOT NULL,
            completeness jsonb NOT NULL,
            recorded_at timestamptz NOT NULL,
            CONSTRAINT uq_snapshots_content UNIQUE (company_id, fingerprint)
        )
        """
    )
    op.execute(
        "GRANT SELECT, INSERT ON evidence.choices, evidence.choice_withdrawals, "
        "evidence.snapshots TO aimm_app"
    )


def downgrade() -> None:
    raise NotImplementedError("0015 is alleen vooruit; herstel een passende back-up")
