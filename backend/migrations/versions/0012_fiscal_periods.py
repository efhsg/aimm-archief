"""Evidence: boekjaarkalender per onderneming (F2.9)

Eén rij per vastgelegde periode (boekjaar of kwartaal), met begin en einde inclusief, de
vindplaats als bron en optioneel de EODHD-sleutel die bij de periode hoort. De onderneming
is alleen een ID, zonder verwijzing naar een tabel van Securities. Actueel is per
onderneming, soort en label de laatst vastgelegde; een correctie voegt een rij toe en de
vorige blijft bewaard. De overige regels (duur, overlap, kwartaal binnen het boekjaar,
unieke sleutel) toetst Evidence onder een lock per onderneming. Zoals de rest van schema
`evidence`: aimm_app mag alleen lezen en toevoegen. Uitsluitend vooruit migreren.

Revision ID: 0012
Revises: 0011
Create Date: 2026-11-09
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0012"
down_revision: str | Sequence[str] | None = "0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE evidence.fiscal_periods (
            id uuid CONSTRAINT pk_fiscal_periods PRIMARY KEY,
            company_id uuid NOT NULL,
            kind text NOT NULL
                CONSTRAINT ck_fiscal_periods_kind CHECK (kind IN ('boekjaar', 'kwartaal')),
            label text NOT NULL,
            start_date date NOT NULL,
            end_date date NOT NULL,
            source text NOT NULL CONSTRAINT ck_fiscal_periods_source CHECK (btrim(source) <> ''),
            eodhd_key date,
            recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            CONSTRAINT ck_fiscal_periods_dates CHECK (start_date <= end_date)
        )
        """
    )
    op.execute(
        "CREATE INDEX ix_fiscal_periods_company ON evidence.fiscal_periods "
        "(company_id, kind, label, recorded_at)"
    )
    op.execute("GRANT SELECT, INSERT ON evidence.fiscal_periods TO aimm_app")


def downgrade() -> None:
    raise NotImplementedError("0012 is alleen vooruit; herstel een passende back-up")
