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

- `uv run --locked pytest tests/test_sensitivity.py tests/test_analytics.py tests/test_kasbrug.py -q`: exit 0, 94 geslaagd;
  `artifacts/gevoeligheidsraster-kern.log`.
- `uv run --locked pytest tests/test_rapport.py -q`: exit 0, 93 geslaagd;
  `artifacts/gevoeligheidsraster-rapport.log`.
- `docker compose run --rm test pytest tests/test_sensitivity_integration.py tests/test_runopslag_integration.py tests/test_nieuwe_analyse_integration.py -q -p no:cacheprovider`: exit 0, 27 geslaagd;
  `artifacts/gevoeligheidsraster-http.log`. EUR, USD, kasbuffervervolg, overloop, v6 en herhaling zijn hierin getoetst. Acht bestaande SQLAlchemy-deprecatiewaarschuwingen.
  Een eerdere herhaling werd onderbroken door de gelijktijdige herstart van de proefdatabase; de succesvolle herhaling draaide afzonderlijk.
- `uv run --locked lint-imports`: exit 0, 15 contracten intact;
  `artifacts/gevoeligheidsraster-imports.log`.
- `sh scripts/api-types.sh`: exit 0, OpenAPI en TypeScript opnieuw gegenereerd;
  `artifacts/gevoeligheidsraster-api-typen.log`.
- `uv run --locked mypy`: exit 0, 181 bestanden; `artifacts/gevoeligheidsraster-typen.log`.
- `uv run --locked ruff check .`: exit 0; `artifacts/gevoeligheidsraster-lint.log`.
- `uv run --locked ruff format --check .`: exit 0, 181 bestanden;
  `artifacts/gevoeligheidsraster-format.log`.
- `sh scripts/api-types.sh --check`: exit 0; `artifacts/gevoeligheidsraster-api-drift.log`.
- `pnpm exec tsc --noEmit`: exit 0; `artifacts/gevoeligheidsraster-frontend-typen.log`.
- `sh scripts/verify-select.sh --check`, `sh -n scripts/verify-ahold-keten-live.sh` en
  `git diff --check`: exit 0.
- `PROMPTMANAGER_TASK_PATH=.ai/features/gevoeligheidsraster sh scripts/verify-ahold-keten-live.sh --acceptatie`:
  exit 0, `artifacts/verify-ahold-keten-live-20261129T211206Z.log`.
  Broncode `ad186abcc35b651a179384868db950ce02662e2e`, schone werkboom aan begin en einde.
  De proef gebruikte een warme bronbasis en duurde 76,0 seconden. Twee eerdere pogingen
  legden fouten in de proefcode bloot: een lokaal gedefinieerde downloadfunctie en de
  afgesloten standaardinvoer van de testwrapper. Beide zijn in het bestaande script hersteld.
- Volgens `.claude/rules/testing.md` voert de server in deze lus `sh scripts/check.sh`
  en de volledige integratiesuite uit; die zijn in deze stap niet als geheel gedraaid.

## Waargenomen Ahold-uitvoer

De P/FCFE-run `b07b745e-54eb-49eb-948a-67971552a4dc` heeft H = 3 en N = 4.
`aimm analyse herhaal` geeft 0 verschillen. Alle 25 celteksten, alle vijf FCFE-rijwaarden,
de verkoopvergelijking en de rendementsregel staan op weergaveprecisie in de opgehaalde PDF.

| Onderdeel | Opgeslagen uitkomst | PDF |
|---|---|---|
| Middencel | IRR 0,037861235551333096941916548114232; VERKOPEN; FCFE J1 1.864.348.238,8 | 3,8%; VERKOPEN; €1,86 mrd |
| +1 pp en ×1,2 | IRR 0,227759644092182315720373471922449; KOPEN; FCFE J1 2.587.065.464,8 | 22,8%; KOPEN; €2,59 mrd |
| Omslaggewicht | 10,77650495231084171263852278244146 pp op Positief, naar HOUDEN | +10,78 pp op Positief |
| Basis op H | Gekozen verkoop tegenover economische P[H], opgeslagen referentiemultiple | verkoop €33,91 (P/FCFE 14,0×); economisch €55,92 |
| Omslag-kₑ | niet van toepassing; Geen k_e-zoekinterval opgegeven. | Dezelfde status en reden; aangeduid als economische verkoop bij K(q) = P0 |

[Run in de proefomgeving](http://pm36-wt274-f519ce.localhost:8505/aandelen/399ae9cd-07c4-4606-a3fa-f058cf1d66ef#analyse/b07b745e-54eb-49eb-948a-67971552a4dc).
De HTTP-proef toetst aanvullend een bronmarkering tot p. 5 en bedragen in USD.

## Beperkingen in de aangeleverde opdracht

`project/aimm_development_standards.md` bestaat niet in de worktree. De regels uit
`CLAUDE.md`, `.claude/rules/` en de bestaande implementaties zijn gevolgd.
De vastgelegde broncode begint op rekenversie 7. Er is geen feitelijke opgeslagen v6-run
uit de vroegere voorpaginaproef meegeleverd; de compatibiliteitsproef gebruikt een
historisch v6-proefrecord in de geïsoleerde testdatabase.
