# Bouwverslag — Marktgegevens bij importeren

Deze stap verplaatst de bestaande marktzoek-, ophaal- en bewijsroute uit Eerste analyse
naar een zesde importonderdeel. De spec is ongewijzigd.

| Eis | Wijziging en bewijs |
| --- | --- |
| 1 — Marktgegevens importeren | Alleen ontbrekende begrippen volgens de bestaande Evidence-selectie op vandaag. Dezelfde unieke EODHD-notering als snapshots; geen sleutel of fundamentals vereist. `test_import_vraagt_alleen_ontbrekende_begrippen_zonder_snapshot`, `test_zonder_geldige_identifier_geen_zoekbeurt` en de PostgreSQL-keten toetsen dit. |
| 2 — Achtergrondtaak | `POST /marktimports` antwoordt 202. Migratie 0037 bewaart taak en status; een atomische upsert voorkomt een tweede actieve taak. Opstartherstel sluit oude taken af met herstartreden. De browser leest de serverstatus opnieuw na herladen, wacht op de eindstatus en telt zes onderdelen. `test_taak_dubbele_start_herstart_en_toegang` en `scripts/invoerbehoud.mjs`. |
| 3 — Alleen startsnapshot | Evidence geeft ontbrekende marktbegrippen uit de opgeslagen snapshotwaarden. Eerste analyse faalt vóór een AI-beurt met korte namen en de vervolgstap, of maakt een run op precies het startsnapshot. Geen zoekadapter meer in haar uitvoerpad. `test_eerste_analyse_leest_alleen_startsnapshot`, `test_eerste_analyse_met_ontbrekend_begrip_geen_beurt` en de PostgreSQL-keten. |
| 4 — Snapshotdetail | Een eigen blok Marktgegevens met toepassingsvaluta/onderneming, publicatiedag, percentages/verhoudingen, passage en reden; ontbrekende waarden met badge, reden en link. Geen marktwaarden in de gewone waardentabel of de herkomstlijst. De browserproef opent de passage en haar bron-URL. |
| 5 — Eerste analysekaart | Leeg met snapshotknop of instructie; bezig zonder knop, met laadregels en tijdstip; mislukt met reden en bij ontbrekende marktgegevens de primaire link naar Bedrijfsdata. De browserproef doorloopt leeg en bezig; de foutreden is ook in de backendketen getoetst. |
| 6 — Ketenproef | De stappentabel koppelt 21 aan `marktaanvulling`. De proef importeert eerst marktwaarden, maakt expliciet een snapshot op vandaag en start daarop Eerste analyse. Alle vijf bronbewijzen, publicatiedagen en 0,258 blijven getoetst. Een basis wordt alleen hergebruikt met een vastgelegde bruikbare slotkoers van vandaag; anders koude opbouw. |

## Bestanden

- Application: `marktgegevens.py`, nieuwe taakcontracten en PostgreSQL-adapter; bedrading in
  `bootstrap.py`, `use_cases.py`, `http.py`; Eerste analyse zonder zoekpad.
- Evidence: publieke lezing van ontbrekende snapshotbegrippen. Bij meer passages met hetzelfde
  brongetal krijgt de opgegeven broncontext voorrang. De bestaande bewijscontrole en
  weigeringen blijven gelijk; het bestaande beta-fixture toetst de juiste sectorrij.
- Database: migratie `0037_marktimports.py`, nagelezen: taak per aandeel, statusconstraint,
  cascade bij dossierverwijdering en alleen SELECT/INSERT/UPDATE voor de applicatierol.
- Frontend: Bedrijfsdata, snapshotdetail, Eerste analysekaart, gedeelde API-client en
  via `scripts/api-types.sh` gegenereerde OpenAPI-typen.
- Proeven: marktgegevens- en Eerste analyse-tests, browserketen en live ketenproef.

## Uitvoering

Productcode vastgelegd in `ad714f8`; onderstaande controles zijn op die productcode
uitgevoerd. Alle genoemde eindcommando’s eindigden met exitstatus 0.

| Commando | Waargenomen resultaat en log |
| --- | --- |
| `uv run --locked --project backend pytest -q -m 'not integration' backend/tests/test_marktgegevens.py backend/tests/test_eerste_analyse.py` | 37 geslaagd; `artifacts/markt-unit.log`. |
| `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_marktgegevens_integration.py` | 7 geslaagd; `artifacts/markt-integratie.log`. Volledige bronimport → extractie → vijf waarnemingen → expliciet nieuw snapshot → analyserun op dat ID, met EUR/USD, drie gedeelde valutawaarden, bronweigering, dubbele start, herstart en toegang. Ook geslaagde import zonder sleutel of fundamentals. |
| `sh scripts/verify-invoerbehoud.sh` | Geslaagd, inclusief bestaande notitie-, bevestiging-, analyse- en verwijderflows. Marktimport start als laatste, telt van 5 naar 6 bij de eindstatus, blijft bezig na herladen, toont daarna 5 van 5. Ontbrekend snapshotbegrip, reden, passage en bron-URL getoetst. Geen pagina-overloop bij 375/1280 px, licht/donker voor de importrij. `artifacts/verify-invoerbehoud-20261202T024124Z.log`. |
| `sh scripts/verify-f2.6.sh` | Geslaagd: de vier bestaande EODHD-imports, payloads, feiten en herkomst, lokaal lezen met geblokkeerde leverancier en sleutelafscherming. `artifacts/verify-f2.6-20261202T024124Z.log`. |
| `cd backend && uv run --locked mypy` | Geslaagd, 210 bronbestanden; `artifacts/markt-mypy.log`. |
| `cd backend && uv run --locked lint-imports` | 15 contracten behouden; `artifacts/markt-importgrenzen.log`. |
| `cd frontend && pnpm exec tsc --noEmit` | Geslaagd; `artifacts/markt-types.log`. |
| `cd frontend && pnpm exec eslint src/components/company-data.tsx src/components/security-analyses.tsx src/components/security-snapshots.tsx src/lib/api-client.ts` | Geslaagd; `artifacts/markt-frontend-lint.log`. |
| Ruff formatcontrole en lint op gewijzigde Python-paden | Geslaagd; `artifacts/markt-lint.log`. |
| `sh scripts/api-types.sh --check` | OpenAPI-typen actueel; `artifacts/markt-api-drift.log`. Typen eerder gegenereerd met `sh scripts/api-types.sh`. |
| `sh -n scripts/verify-ahold-keten-live.sh`, `node --check scripts/invoerbehoud.mjs`, `git diff --check` | Geslaagd. |

`sh scripts/verify-select.sh eed92977c03e7da94c35b508f25c91a100c02778` selecteerde
laag 1, de integratiesuite, F2.6 en invoerbehoud (`artifacts/markt-selectie.log`).
De volledige laag 1 en integratiesuite zijn hier niet gedraaid; de bouwopdracht laat die
bij de server. De gerichte gedragsproeven en beide geselecteerde verify-scripts zijn wel uitgevoerd.

De opgegeven `project/aimm_development_standards.md` bestaat niet. De actuele regels uit
`CLAUDE.md`, `.claude/rules/`, projectconfiguratie en architectuur zijn gevolgd.
De live proef met echte leveranciers en de visuele beoordeling van alle kaarttoestanden
zijn hier niet uitgevoerd. De twee PostgreSQL-waarschuwingen betreffen bestaand gebruik
van SQLAlchemy `Result.tuples()` buiten deze wijziging.
