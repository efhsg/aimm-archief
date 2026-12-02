"""Behoud marktimporttaken zodat iedere starter zijn eigen eindstatus kan lezen."""

from alembic import op

revision = "0038"
down_revision = "0037"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE application.marktimports DROP CONSTRAINT marktimports_pkey")
    op.execute("ALTER TABLE application.marktimports ADD PRIMARY KEY (id)")
    op.execute("""
        CREATE UNIQUE INDEX marktimports_bezig ON application.marktimports (effect_id)
        WHERE status = 'bezig'
    """)
    op.execute("""
        CREATE INDEX marktimports_laatste ON application.marktimports
        (effect_id, (status = 'bezig') DESC, gestart DESC, id DESC)
    """)


def downgrade() -> None:
    raise NotImplementedError("0038 is alleen vooruit; herstel een passende back-up")
