# ESEF-toelichtingen — herstel ronde 4

Startcommit: `116794e`. De geaccepteerde spec is ongewijzigd, SHA-256
`7a17d9fc810c7403702ed1694e2e438489fe2a6f68ec925d413bef3a8847f63a`
(met de koppelingsregel uit `b8df0d5` en `c999e90`).

## Herstel (R4-F1, R4-F2)

- `backend/src/aimm/evidence/normalization.py`: de jaarkoppeling (`_year_header`,
  `_label_periods`, begin- of eindjaar, aansluitende reeks) is volledig vervangen door de
  regel uit Resultaat. Een bedragcel in de rij afschrijvingen hoort bij boekjaar P als een
  cel erboven, die haar kolommen overlapt (colspan en rowspan via het bestaande
  HTML-model), de einddatum van P noemt. Of, alleen als P eindigt tussen 24 december en
  7 januari, precies het label van P. Cellen zonder jaartal of datum (Notes) tellen niet
  mee. Is er niet precies één cel voor P, dan geen waarde.
- Eén extra veilige uitgang: hoort de ene cel ook bij een ander boekjaar (bijvoorbeeld
  label 2025 met datum 29 December 2024), dan geen waarde. Zonder die regel zou één bedrag
  aan twee boekjaren komen. De invariant staat "geen waarde" als uitgang toe.
- De eenheid komt uit alle cellen boven de rij; precies één eenheid, anders geen waarde.
- Het boekjaarlabel komt uit `year_label` (het kalenderjaar met de meeste dagen), naar
  `normalization.py` verplaatst uit `api.py`; `propose_fiscal_years` gebruikt dezelfde
  functie. Geen dubbele regel.
- `backend/tests/test_esef_toelichtingen.py`: kernregressies voor R4-F1 (augustus, alleen
  jaarlabels: geen waarde), R4-F2 (alleen einddatums: 400/300), Meetbare acceptatie 6
  (datarij 2024/2023 boven de rij: geen waarde voor de betrokken jaren; Notes-kolom),
  label bij jaarwisseling (boekjaar tot 5 januari 2025), augustus met einddatums,
  ambigue datum en het HTML-kolommodel. Vervallen: tests die de oude begin-/eindjaarregel
  vastlegden (januari-31-boekjaar met jaarlabels, kostenrij met "Current year").
  Behouden: Ahold via de adapter, getagde voorrang, twijfelgevallen, vorig jaar zonder
  jaarduur, minderheidsbelangen en netto inkoop.

## Uitgevoerd bewijs

| Commando | Exit | Log en beslissende uitvoer |
|---|---|---|
| `cd backend && uv run --locked pytest tests/test_esef_toelichtingen.py -q`, nieuwe tests op de oude code | 1, verwacht | `artifacts/esef-toelichtingen-herstel4-red.log`: 3 failed (R4-F2, R4-F1, MA6), 20 passed |
| Zelfde opdracht na herstel | 0 | `artifacts/esef-toelichtingen-herstel4-green.log`: 23 passed in 0.24s |
| `uv run --locked ruff format` en `ruff check --fix` op de drie gewijzigde bestanden | 0 | console; één importvolgorde hersteld, geen resterende meldingen |
| `sh scripts/verify-select.sh 116794e` | 0 | `artifacts/esef-toelichtingen-herstel4-select.log`: check.sh, integratiesuite, verify-f2.6.sh |
| `sh scripts/verify-f2.6.sh` op codecommit `22bf36c` | 0 | `artifacts/verify-f2.6-20261116T133324Z.log` (ook `artifacts/verify-f2.6-herstel4.log`): `F2.6 VERIFICATIE GESLAAGD`; bronversie en schone werkboom bevestigd; wegwerpproject opgeruimd |

Zelfcontrole op de herstel-diff: 1 punt hersteld (Correct: de rijlabelcel van de
afschrijvingen telt niet als kolom, anders maakt een datum in de eerste kolom twee
kandidaten). Compleet: geen verwijzing naar `_year_header`, `_label_periods`,
`_YEAR_LABEL`, `_REFERENCE_HEADER` of `_year_label` over. Geen wijziging aan publieke
contracten, importgrenzen, transacties, snapshots, dependencies of migraties.

## Open punten

- "Het label van P uit de bevestigde kalender": de normalisatie is een pure functie van
  de filing en kent de kalender niet. Ze gebruikt het voorgestelde label (`year_label`).
  Kiest de eigenaar bij het bevestigen een ander label, dan volgt de koppeling dat niet.
  Binnen het venster van 24 december tot 7 januari is het voorstel eenduidig.
- Letterlijk volgens de regel: staat boven een kolom zonder jaarkop een datarij met een
  bedrag dat als jaartal leest (bijvoorbeeld "2024"), dan hoort die kolom bij dat jaar.
- Conform het bouwbeleid voert de server `check.sh`, de integratiesuite en de
  live-acceptatie (`verify-f2.9-live.sh`) uit; niet lokaal gedraaid.
