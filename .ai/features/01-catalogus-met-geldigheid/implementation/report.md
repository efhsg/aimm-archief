# Implementatie — Catalogus met geldigheid

Deze stap voegt catalogusversie 16 en de vijf marktbegrippen toe aan de bestaande
waarnemingen, documenten, bevestiging en snapshots. Er is geen nieuwe opslagroute,
zoekactie of externe aanvraag in het productpad. De spec is ongewijzigd; haar SHA-256
is `55cc622325961d44ffc2ad0e9842e8e911e11763e927ab4a0a2dda5df6611b7f`.

## Eisen en bewijs

| Eis | Waarom de code haar uitvoert | Onderscheidende test |
|---|---|---|
| Geldigheid en marktbegrippen | Bestaande begrippen gelden standaard per onderneming. Rente, ERP en indexrendement gelden per valuta; tarief en sectorbèta per onderneming. Alle vijf zijn O, D/H, met fractie of verhouding en publicatiedag. | `test_oude_marktwaarde_telt_met_eigen_datum_zonder_verplichte_uitkomst_te_wijzigen` en de API-keten met alle vijf specwaarden. |
| Vastleggen en weigeren | De bestaande documentupload bewaart aangeleverde bytes met bron-URL. De bestaande waarnemingsroute bewaart waarde, positie, publicatiedag en reden. Dezelfde selectie van de slotkoersnotering als bij import bepaalt de valuta; de eerste notering is niet bepalend. Verkeerde geldigheid/valuta, absolute fractie ≥ 1 en een toekomstige datum schrijven geen waarneming. Zonder eenduidige notering blijven valutabegrippen leeg met reden. | `test_ongeldige_marktwaarneming_schrijft_niets`, `test_valutawaarneming_zonder_slotkoers_en_marktkeuze_schrijven_niets`, `test_valutainvoer_zonder_eenduidige_notering_schrijft_niets` en de API-keten met afwijkende eerste noteringsvaluta. |
| Automatisch snapshot en dekking | Selectie neemt per begrip de nieuwste niet-ingetrokken publicatie ≤ P, bij gelijke publicatiedag het laatste vastlegmoment. De dekking houdt de publicatiedag en kent geen maximale ouderdom. Marktbegrippen zijn niet handmatig te kiezen. Bestaande snapshot-JSON wordt niet herschreven. | `test_selectie_op_publicatiedag_dan_vastlegmoment_en_intrekking`, de oude-waarde-test en `test_catalogusmigratie_laat_bestaand_snapshot_en_volledigheid_ongewijzigd`. |
| Delen, toegang en behoud | Hetzelfde valutadocument is via het vragende dossier te lezen en openen. Een andere valuta en gewone documenten uit een ander dossier blijven afgeschermd. Een snapshot in een ander dossier blokkeert intrekken/verwijderen, ook via directe SQL. Dossierverwijdering slaat valutabronnen over, inclusief ongebruikte. Daarna werkt hun gewone verwijderpad via een overgebleven dossier. | `test_valutabron_gedeeld_beschermd_en_behouden_na_dossierverwijdering`: geblokkeerd netwerk, sleutel en sessie, twee EUR-dossiers en een USD-dossier, vijf waarden, bron-URL, bronpositie, directe SQL, bronbehoud en gewone verwijdering. |
| Ahold-proefstap | `marktbegrippen` is gekoppeld aan deze opdrachtmap. De proef legt de vijf aangeleverde bronnotities lokaal vast, maakt een snapshot op 28 november 2026 en controleert waarden (±0,5%), datums, URL en passage. De productcode bevat geen ondernemingsspecifieke tak. | Dezelfde vijf waarden worden in de API-keten uitgevoerd. De aparte Ahold-proefstap staat in `scripts/verify-ahold-keten-live.sh`; die live-keten is in deze bouwstap niet uitgevoerd. |

## Gewijzigde bestanden

- `backend/src/aimm/evidence/`: catalogus, contracten, marktselectie, bestaande API,
  volledigheidscontrole en PostgreSQL-adapter.
- `backend/migrations/versions/0034_catalog_validity.py`: geldigheid op bestaande rijen,
  bescherming van gebruikte valutabronnen en behoud bij dossierverwijdering. Alleen vooruit.
- `backend/src/aimm/application/{use_cases,http,cli,verwijderen}.py`: bestaande routes en
  CLI, noteringskeuze, documenttoegang en weigeringen binnen de bestaande transacties.
- `frontend/src/components/{dossier-overview,security-confirmation,security-documents,security-snapshots}.tsx`
  en `frontend/src/lib/api-client.ts`: namen, percentages/verhoudingen, publicatiedag,
  bron-URL bij upload, documentlinks via het huidige dossier en foutredenen.
- `frontend/src/generated/{api.ts,openapi.json}`: gegenereerd met `sh scripts/api-types.sh`.
- `backend/tests/test_market.py`, `test_market_integration.py` en
  `backend/tests/fixtures/market-observations.json`: selectie, weigeringen en de keten.
- Bestaande tests: catalogusversie verhoogd; kalenderregels blijven voor de oorspronkelijke
  begrippen gelden; marktregels hebben geen boekjaarlabel. De oude-schema-test vult 0032
  via SQL, zodat zij vóór de upgrade geen adapter gebruikt die 0034 vereist. De controle
  op te weinig bevestigd verlies en onveranderde database blijft staan.
- `scripts/marktbegrippen-proef.py`, `scripts/verify-ahold-keten-live.sh` en de eigen
  voortgangsregel in `project/aimm_todo.md`.

## Uitvoering

- Eenheidstests: **91 geslaagd**, exit 0, `artifacts/market-unit.log`.
  Commando vanuit `backend`: `uv run --locked pytest -q -m 'not integration' tests/test_market.py tests/test_evidence_volledigheid.py tests/test_bevestiging.py tests/test_snapshot.py tests/test_document_rules.py tests/test_migrations.py`.
- PostgreSQL-integratietests: **69 geslaagd**, exit 0, `artifacts/market-integration-final.log`.
  Commando: `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_market_integration.py tests/test_keuze_snapshot_integration.py tests/test_snapshot_http_integration.py tests/test_waarneming_integration.py tests/test_security_delete_integration.py tests/test_document_volledig_verwijderen_integration.py tests/test_passage_search_integration.py tests/test_kalender_integration.py tests/test_bevestiging_http_integration.py`.
- Gerichte Ruff-controles: exit 0; `artifacts/backend-lint.log` en
  `artifacts/backend-format.log` (18 Pythonbestanden). De Python-proefhelper is ook
  met Ruff gecontroleerd en de ketenshell met `sh -n`.
- Gerichte mypy: **15 bestanden zonder fouten**, exit 0, `artifacts/backend-types.log`.
  Import-linter: **15 contracten behouden**, exit 0, `artifacts/imports.log`.
- `cd frontend && pnpm exec tsc --noEmit`: exit 0, `artifacts/frontend-types.log`.
  ESLint op de vijf gewijzigde frontendbronbestanden: exit 0, `artifacts/frontend-lint.log`.
- `sh scripts/api-types.sh --check`: exit 0, `artifacts/api-types-check.log`.
  `sh scripts/verify-select.sh --check`: exit 0, `artifacts/verify-mapping.log`.
- `sh scripts/verify-f2.6.sh`: **geslaagd**, exit 0,
  `artifacts/verify-f2.6-20261201T135521Z.log`. Vier datasets via de CLI, lokaal lezen
  met nul leveranciersrequests en de bestaande controle op geheimen zijn uitgevoerd.
- `sh scripts/verify-invoerbehoud.sh`: **geslaagd**, exit 0,
  `artifacts/verify-invoerbehoud-20261201T135522Z.log`.
- De verify-scripts weigerden aanvankelijk de ongecommitte werkboom in stap 0.
  Hun geslaagde uitvoering gebruikt codeversie `1d26017b0b9201ab4f0cb30fc9ad83c125359982`
  en rapporteert aan begin en eind een schone werkboom. Daarna is uitsluitend dit verslag
  bijgewerkt.
- `sh scripts/check.sh` en de volledige integratiesuite zijn niet lokaal gedraaid,
  overeenkomstig de instructie om de volledige runs aan de server te laten.

## Resterende aandachtspunten

- De spec noemt voor de sectorbèta alleen januari 2026 en voor het belastingtarief alleen
  2026. De proefinvoer gebruikt expliciet 1 januari voor deze maand-/jaarpublicaties.
  Dat is een invoerconventie, geen geverifieerde exacte publicatiedag. De aangeleverde
  bronnotities en redenen vermelden dit; de werkelijke publicatiedagen blijven onbekend.
- `project/aimm_development_standards.md` ontbreekt in deze worktree. De aanwezige regels
  onder `.claude/rules/` en het Securities-referentiepatroon zijn gevolgd.
