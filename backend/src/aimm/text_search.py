"""Zoeken in tekst met de zoekvector van PostgreSQL: querybouw en fragment, gedeeld door de
opslagadapters van Evidence (passages, migratie 0016) en Equity Intelligence (notities).

Puur: alleen SQL-tekst als constante en tekstbewerking, zonder SQLAlchemy, FastAPI of module
van AIMM. De adapter voert de SQL zelf uit, binnen zijn eigen sessie.

De zoekvector bevat elk woord in beide taalvormen, op de echte positie van het woord. Een
woord telt als het in minstens één taal iets betekent: een stopwoord van alleen het Engels
("before") blijft dus een zoekwoord, ook in `before OR tax` of `-before`.
Twee aparte taalqueries kunnen dat niet: elke taal laat haar eigen stopwoorden weg en
verandert zo de betekenis van de hele query. Daarom één query in drie stappen:
1. `TERM_STRUCTURE` (`websearch_to_tsquery('simple')`) geeft de structuur met elk woord,
   zonder stopwoorden;
2. `with_placeholders` maakt van een woord met een vorm in een van beide talen (`TERM_FORMS`)
   een plaatshouder; een stopwoord van beide talen blijft staan en `TERM_REDUCED`
   (`to_tsquery('english')`) laat alleen dat weg, met de juiste afstand in een woordgroep;
3. elke plaatshouder wordt de OF van de vormen van dat woord in beide talen.
Een term zonder woord met een vorm vindt niets.
De vormen komen van de woorden in de structuur zelf, niet van de ruwe term: de zoekterm
deelt de tekst anders op dan de tekstparser (`https://example.com/x.pdf` wordt `https` en
`/example.com/x.pdf`). Elk woord gaat opnieuw door de parser; een woord dat daar niet als
één geheel terugkomt, houdt zijn eigen vorm en is dus nooit een stopwoord.
"""

import re
from collections.abc import Sequence

TERM_STRUCTURE = "SELECT websearch_to_tsquery('simple'::regconfig, :term)::text"
TERM_FORMS = (
    "SELECT w.word, CASE WHEN bool_or(s.lexemes = ARRAY[w.word]) "
    "THEN coalesce(array_agg(f.form) FILTER (WHERE s.lexemes = ARRAY[w.word] "
    "AND f.form IS NOT NULL), '{}') ELSE ARRAY[w.word] END AS forms "
    "FROM unnest(tsvector_to_array(CAST(:words AS tsvector))) w(word) "
    "LEFT JOIN LATERAL (SELECT s.lexemes, e.lexemes || n.lexemes AS forms "
    "FROM ts_debug('simple'::regconfig, w.word) WITH ORDINALITY s "
    "JOIN ts_debug('english'::regconfig, w.word) WITH ORDINALITY e USING (ordinality) "
    "JOIN ts_debug('dutch'::regconfig, w.word) WITH ORDINALITY n USING (ordinality)) s "
    "ON true LEFT JOIN LATERAL unnest(s.forms) f(form) ON true GROUP BY w.word"
)
TERM_REDUCED = "SELECT to_tsquery('english'::regconfig, :structure)::text"
# Een woordvorm in de tekstvorm van een `tsquery`: tussen enkele aanhalingstekens, met een
# aanhalingsteken verdubbeld en een backslash verdubbeld. `tsvector` leest dezelfde vorm.
QUERY_LEXEME = re.compile(r"'(?:[^']|'')*'")
# Een plaatshouder is een woord met een cijfer; beide talen laten dat ongewijzigd.
_PLACEHOLDER = "'aimm{}'"
# Een woord zonder vorm in beide talen wordt een vast Engels stopwoord, dat stap 2 weglaat.
_STOPWORD = "'the'"


def _quoted(lexeme: str) -> str:
    return "'" + lexeme.replace("\\", "\\\\").replace("'", "''") + "'"


def with_placeholders(
    structure: str, words: Sequence[tuple[str, list[str]]]
) -> tuple[str, dict[str, str]]:
    """`structure` met elk woord dat in een van beide talen een vorm heeft als plaatshouder,
    en per plaatshouder de OF van die vormen."""
    forms = {_quoted(word): {_quoted(form) for form in options} for word, options in words}
    placeholders: dict[str, str] = {}
    names: dict[str, str] = {}

    def placeholder(match: re.Match[str]) -> str:
        options = sorted(forms[match[0]])
        if not options:
            return _STOPWORD
        if match[0] not in names:
            names[match[0]] = _PLACEHOLDER.format(len(names))
            placeholders[names[match[0]]] = (
                options[0] if len(options) == 1 else f"({' | '.join(options)})"
            )
        return names[match[0]]

    return QUERY_LEXEME.sub(placeholder, structure), placeholders


# `ts_headline` laat HTML-tags weg en kent geen escaping. Daarom: de stuurtekens van de
# markering worden spaties en `<` tijdelijk `\x03`, over hetzelfde deel als de zoekvector.
# Zo blijft letterlijke tekst als `<b>x</b>` tekst en zijn alleen eigen markeringen treffers.
_HIT_START, _HIT_STOP, _LESS_THAN = "\x01", "\x02", "\x03"
HEADLINE_OPTIONS = (
    "StartSel=\x01, StopSel=\x02, HighlightAll=false, MaxFragments=1, MaxWords=30, MinWords=10"
)


def headline_text(expression: str) -> str:
    """De SQL-tekst voor `ts_headline` over `expression`, een vaste SQL-expressie."""
    return (
        f"replace(translate(left({expression}, 100000), E'\\x01\\x02\\x03', '   '), '<', E'\\x03')"
    )


def fragment(headline: str) -> tuple[tuple[str, bool], ...]:
    """De delen van een `ts_headline` met de markeringen van `HEADLINE_OPTIONS`, als tekst en
    of het deel een treffer is."""
    parts: list[tuple[str, bool]] = []
    for index, piece in enumerate(headline.split(_HIT_START)):
        hit, _, rest = piece.partition(_HIT_STOP) if index else ("", "", piece)
        for value, is_hit in ((hit, True), (rest, False)):
            if value:
                parts.append((value.replace(_LESS_THAN, "<"), is_hit))
    return tuple(parts)
