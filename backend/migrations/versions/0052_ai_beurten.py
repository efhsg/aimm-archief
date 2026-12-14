"""Evidence: het verbruik van elke AI-beurt (bugfix ai-beurten-op-afroep-en-gemeten).

Eén regel per AI-beurt: tijdstip, soort, aandeel, provider, model, tokens en bij Claude de
kosten, letterlijk uit de CLI-uitvoer. Ontbreekt het verbruik, dan blijven die velden leeg.
Nooit een vraag, antwoord of documenttekst. Alleen toevoegen en lezen.

Uitsluitend vooruit migreren.

Revision ID: 0052
Revises: 0051
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0052"
down_revision: str | Sequence[str] | None = "0051"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE evidence.ai_turns (
            id bigint GENERATED ALWAYS AS IDENTITY CONSTRAINT pk_ai_turns PRIMARY KEY,
            at timestamptz NOT NULL,
            kind text NOT NULL CONSTRAINT ck_ai_turns_kind CHECK (kind IN (
                'cijfers lezen', 'rapporten zoeken', 'eerste analyse', 'aanbeveling',
                'marktgegevens'
            )),
            security_id uuid NOT NULL,
            provider text NOT NULL CONSTRAINT ck_ai_turns_provider
                CHECK (provider IN ('codex', 'claude')),
            model text,
            input_tokens bigint CONSTRAINT ck_ai_turns_input CHECK (input_tokens >= 0),
            cache_read_tokens bigint CONSTRAINT ck_ai_turns_cache_read
                CHECK (cache_read_tokens >= 0),
            cache_write_tokens bigint CONSTRAINT ck_ai_turns_cache_write
                CHECK (cache_write_tokens >= 0),
            output_tokens bigint CONSTRAINT ck_ai_turns_output CHECK (output_tokens >= 0),
            cost_usd numeric CONSTRAINT ck_ai_turns_cost CHECK (cost_usd >= 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_ai_turns_at ON evidence.ai_turns (at)")
    op.execute("GRANT SELECT, INSERT ON evidence.ai_turns TO aimm_app")


def downgrade() -> None:
    raise NotImplementedError("0052 is alleen vooruit; herstel een passende back-up")
