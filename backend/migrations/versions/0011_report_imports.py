"""Evidence: gedeponeerde rapportages (ESEF) als leverancier en dataset `esef`

De controles op de dataset van leveringen en imports staan nu ook `esef` toe; bestaande
rijen veranderen niet. Een financiële waarneming krijgt de inclusieve begindatum van de
periode (leeg bij EODHD en bij een stand) en het bron-ID van haar rapportage (leeg bij
EODHD). Eén levering kan feiten van meer rapportages bevatten: hetzelfde begrip over
dezelfde periode uit twee rapportages zijn twee waarnemingen. De sleutel van een
waarneming telt daarom de rapportage mee; een lege rapportage telt als één waarde, zodat
de sleutel voor EODHD gelijk blijft. Een levering van een rapportage draagt het bron-ID
van die rapportage: een gelijke inhoud van een andere rapportage is een eigen levering. De
unieke inhoudssleutel telt de rapportage daarom mee, met leeg als één waarde, zodat die
voor EODHD gelijk blijft. Uitsluitend vooruit migreren.

Revision ID: 0011
Revises: 0010
Create Date: 2026-11-08
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0011"
down_revision: str | Sequence[str] | None = "0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_DATASET = "CHECK (dataset IN ('eod', 'div', 'splits', 'fundamentals', 'esef'))"


def upgrade() -> None:
    for table in ("deliveries", "imports"):
        op.execute(
            f"ALTER TABLE evidence.{table} DROP CONSTRAINT ck_{table}_dataset, "
            f"ADD CONSTRAINT ck_{table}_dataset {_DATASET}"
        )
    op.execute(
        """
        ALTER TABLE evidence.deliveries
            ADD COLUMN report_id text,
            DROP CONSTRAINT uq_deliveries_content,
            ADD CONSTRAINT uq_deliveries_content UNIQUE NULLS NOT DISTINCT
                (provider, listing_id, dataset, report_id, content_hash)
        """
    )
    op.execute(
        """
        ALTER TABLE evidence.financial_observations
            ADD COLUMN period_start date,
            ADD COLUMN report_id text,
            ADD CONSTRAINT ck_financial_observations_period
                CHECK (period_start IS NULL OR period_start <= provider_key),
            DROP CONSTRAINT pk_financial_observations,
            ADD CONSTRAINT uq_financial_observations_observation UNIQUE NULLS NOT DISTINCT
                (delivery_id, normalization_version, report_id, concept, period_kind,
                 provider_key)
        """
    )


def downgrade() -> None:
    raise NotImplementedError("0011 is alleen vooruit; herstel een passende back-up")
