# Bouwverslag gevoeligheidsraster

De stap bouwt rekenversie 8 met een opgeslagen 5 × 5-raster, omslaggewicht en een laatste
rapportpagina. De spec is ongewijzigd.

| Eis | Implementatie en bewijs |
|---|---|
| Volledige rasterberekening | `analytics/sensitivity.py` rekent elke marge/multiplecombinatie opnieuw via `bereken`. P/FCFE schaalt de vaste referentiemultiple. `test_sensitivity.py` bewijst de middencel, 7,6% / HOUDEN / FCFE 1, de P/FCFE-factor en onbruikbare multiple met reden. |
| Omslaggewicht | Genormaliseerde gewichten verschuiven naar beide uiterste scenario's; de overige gewichten dalen evenredig. De bestaande A.10-zonepoort beslist. De kerntest bewijst +15 pp op Positief, geen omslag en uitgeschakelde houdgrens. |
| Verkoop versus economische waarde | De rapportadapter leest Basis `gekozen_verkoop`, `waardering.p_h`, de gebruikte multiple, gewogen IRR en omslag-kₑ uit de opgeslagen run. De HTTP-proef vergelijkt de PDF met de opgeslagen waarden in EUR en USD, inclusief status en reden zonder kₑ-interval. |
| Rapportpagina | Na de bestaande pagina's en kasbuffervervolg; 25 cellen met zonekleur en label, middenomlijning en FCFE per margerij. Onbruikbare cellen verwijzen naar hun volledige reden op dezelfde pagina. De HTTP-proef toetst ook vervolgpagina's, bronmarkering naar p. 5 en 409 zonder PDF bij rasteroverloop. |
| Oude runs en herhaling | Geen migratie of wijziging van opgeslagen productieruns. De HTTP-proef controleert dat een v6-proefrecord leesbaar blijft zonder rasterpagina, herhaling beide versies noemt en leesacties de rij niet wijzigen; v8-herhaling geeft 0 verschillen. |
| Ahold | De bestaande ketenproef heeft stap `raster`, afhankelijk van `verkoop`, voor de P/FCFE-variant, CLI-herhaling en PDF-tekst tegenover de run. |

Gewijzigd: Analytics API/runuitvoer en nieuwe `sensitivity.py`; Application leesprojectie,
CLI en rapportadapter; rapportrenderer en nieuwe rasterpagina; gegenereerde API-typen;
versiegebonden tests, kerntests, HTTP/PDF-proef en Ahold-ketenproef.

## Uitvoering

- `uv run --locked pytest tests/test_sensitivity.py`: exit 0, 3 geslaagd.
- `uv run --locked pytest tests/test_rapport.py -q`: exit 0, 93 geslaagd;
  `artifacts/gevoeligheidsraster-rapport.log`.
- Eerste PostgreSQL/HTTP-proef: exit 0, EUR en USD beide geslaagd;
  `artifacts/gevoeligheidsraster-http.log`. Uitgebreide herhaling loopt nog.
- `uv run --locked lint-imports`: exit 0, 15 contracten intact;
  `artifacts/gevoeligheidsraster-imports.log`.
- `sh scripts/api-types.sh`: exit 0, OpenAPI en TypeScript opnieuw gegenereerd;
  `artifacts/gevoeligheidsraster-api-typen.log`.
- Overige gerichte controles en de live-proef worden hieronder aangevuld.
- Volgens `.claude/rules/testing.md` voert de server in deze lus `sh scripts/check.sh`
  en de volledige integratiesuite uit; die zijn in deze stap niet als geheel gedraaid.

## Beperkingen in de aangeleverde opdracht

`project/aimm_development_standards.md` bestaat niet in de worktree. De regels uit
`CLAUDE.md`, `.claude/rules/` en de bestaande implementaties zijn gevolgd.
De vastgelegde broncode begint op rekenversie 7. Er is geen feitelijke opgeslagen v6-run
uit de vroegere voorpaginaproef meegeleverd; de compatibiliteitsproef gebruikt een
historisch v6-proefrecord in de geïsoleerde testdatabase.
