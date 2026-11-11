"""Evidence: zoeken in de uitgelezen tekst van documenten (F2.8 zoeken)

`search_vector` is een gegenereerde kolom van elke passage: de Engelse en de Nederlandse
tekstzoekconfiguratie samen, over precies de eerste 100.000 tekens van de passage (tekens,
geen bytes; de hele passage als die korter is). Tekst na die grens blijft leesbaar, maar is
niet doorzoekbaar; zo blijft de vector ruim onder de grens van PostgreSQL voor één
`tsvector`. Een nieuwe extractie schrijft passages, en daarmee de kolom, in dezelfde
transactie; er is geen aparte herbouw. De GIN-index maakt zoeken per effect snel.

Beide talen gebruiken dezelfde tekstparser en dus dezelfde woordposities. De vector zet de
Engelse en de Nederlandse vorm van elk woord op de echte positie van dat woord, zodat een
woordgroep alleen treft waar de woorden in de tekst echt naast elkaar staan. Samenvoegen met
`||` verschuift de tweede taal tot achter de eerste: dan vond `"tax income"` het Engelse `tax`
aan het eind van "Income taxes." direct gevolgd door het Nederlandse `incom` van het begin, en
in een lange passage ook na een tussenruimte, omdat posities boven 16.383 samenvallen.

PostgreSQL-beperking: posities boven 16.383 vallen samen. Daarom staat elke positie boven
15.383 op 16.383. Twee woorden in die zone hebben afstand 0 en vormen nooit een woordgroep;
de afstand tot een woord ervoor is minstens 1.000, meer dan een zoekterm van hoogstens 200
tekens kan vragen. Een woordgroep voorbij positie 15.383 wordt zo gemist, maar nooit ten
onrechte gevonden; losse woorden blijven vindbaar.

De migratie verandert geen bestaande tekst; de rechten van aimm_app blijven die van 0008
(uitvoeren van een functie mag iedereen). Uitsluitend vooruit migreren.

Revision ID: 0016
Revises: 0015
Create Date: 2026-11-11
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0016"
down_revision: str | Sequence[str] | None = "0015"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # De vector in tekstvorm: per woordvorm, tussen aanhalingstekens met `\` en `'`
    # verdubbeld, de posities van die vorm in beide talen samen.
    op.execute(
        r"""
        CREATE FUNCTION evidence.passage_search_vector(passage text) RETURNS tsvector
            LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE
        RETURN (
            SELECT coalesce(string_agg(entry, ' '), '')::tsvector
            FROM (
                SELECT '''' || replace(replace(v.lexeme, '\', '\\'), '''', '''''') || ''''
                    || ':' || string_agg(
                        DISTINCT (CASE WHEN p > 15383 THEN 16383 ELSE p END)::text, ','
                    ) AS entry
                FROM (
                    SELECT lexeme, positions
                    FROM unnest(to_tsvector('english'::regconfig, left(passage, 100000)))
                    UNION ALL
                    SELECT lexeme, positions
                    FROM unnest(to_tsvector('dutch'::regconfig, left(passage, 100000)))
                ) v CROSS JOIN unnest(v.positions) p
                GROUP BY v.lexeme
            ) entries
        )
        """
    )
    op.execute(
        "ALTER TABLE evidence.document_passages ADD COLUMN search_vector tsvector "
        "GENERATED ALWAYS AS (evidence.passage_search_vector(text)) STORED"
    )
    op.execute(
        "CREATE INDEX ix_document_passages_search "
        "ON evidence.document_passages USING gin (search_vector)"
    )


def downgrade() -> None:
    raise NotImplementedError("0016 is alleen vooruit; herstel een passende back-up")
