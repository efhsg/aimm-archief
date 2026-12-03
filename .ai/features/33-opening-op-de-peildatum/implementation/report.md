# Bouwverslag — Opening op de peildatum

## Wat nog niet vaststaat

- **Tests niet gedraaid.** Volgens de opdracht zijn alleen lint, typen, import-grenzen en API-typen gedraaid.
  De drie nieuwe tests en de bijgewerkte bestaande tests zijn dus nog niet uitgevoerd; dat doen de servercontroles.
- **Veldnaam.** De spec noemt het analyseveld `opening`. `Analyse.opening` bestaat al en bevat de openingswaarden,
  die het scherm per veld toont. Het nieuwe veld heet daarom `Analyse.openingsdatum`; in de opgeloste invoer van de
  run heet het sinds R1 ook `openingsdatum` (speccorrectie #26).
- **Voorbehoud bij terugval.** Sinds R2 staat bij elke opening op een bekend boekjaareinde precies één
  voorbehoud vooraan, ook als de peildatum het boekjaareinde is of de agent alle drie de posten zelf invult
  ([herstelverslag R1](repair-r1.md), [R2](repair-r2.md)).

## Wijzigingen per resultaat

| Resultaat | Uitvoering | Bewijs (test) |
|---|---|---|
| 1. Openingsdatum | `completeness.opening_values` neemt de nieuwste EODHD-kwartaalsleutel na het laatste boekjaareinde en uiterlijk op de peildatum. Sinds R3 telt elke sleutel strikt na het boekjaareinde, ook de Q4-sleutel 31 december na een einde op 28 december. Voor de vijf posten gelden dezelfde regels als in de volledigheidscontrole (`_problems`: teken, leveranciersnul, eenheid, valuta). Zijn alle vijf geldig, dan zet `make_snapshot` ze op de peildatum, met de kwartaaldatum in de bron en als `bevestigd` met alleen EODHD (één bron, zoals de aandelenstand). Anders krijgt elke post de uitspraak `ontbrekend` met de oorzaak. Catalogus 18: de vijf posten vragen ook de peildatum, als gewenste combinatie (`O`). | `test_opening_peildatum.py::test_bronregel_kwartaalbalans_of_terugval[True/False]` |
| 2. Normalisatie | `_YEARLY_ONLY` is weg en `bruto_schuld_totaal` komt ook uit `quarterly`; `NORMALIZATION_VERSION = 4`. Een kwartaalsleutel koppelt nooit aan een boekjaar (`_eodhd_links` gebruikt alleen boekjaren), dus jaareinden, R4 en `with_gross_debt` blijven gelijk. | `test_evidence_normalization.py::test_normalisatie_fundamentals_…` (verwachting: nu ook de kwartaalrij) |
| 3. Terugval | `basislijn.openingsdatum` valt terug op het laatste boekjaareinde. De oorzaak komt uit de volledigheidscontrole van het snapshot (`SnapshotInvoer.opening_reden`); een ouder snapshot krijgt een vaste oorzaak. `_terugvalvoorbehoud` zet één item `{tekst, bron}` vooraan `beslissende_lacunes`. | dezelfde test, tak `False` |
| 4. Opening | `_vul_opening_in` vult weggelaten `cash`, `bruto_schuld` (niet bij `operationeel`) en `werkkapitaal` (voorraden + handelsvorderingen − leveranciers, als afgeleide waarde met bronvindplaatsen). Een eigen waarde wint. De omzet is `netto_omzet` van het laatste boekjaar, ook tegenover een agentgetal (R2); aandelen zijn ongewijzigd. De basislijn toont `opening.cash`, `opening.bruto_schuld` en `opening.werkkapitaal` met `openingsdatum` en rekent in de prompt de rentevoeten tegen die opening; verhoudingen en de kasbrug blijven op het boekjaar. In de aannamevorm zijn `cash` en `bruto_schuld` niet meer verplicht; de prompt zegt dat ze weg mogen blijven. | `test_opening_vult_weggelaten_posten_en_agentwaarde_wint` (Ahold Q3: kas 3,559, schuld 19,747, werkkapitaal −1,049 mrd; agentkas blijft; `operationeel` weigert zonder schuld) |
| 5. Nieuwe analyse | `snapshotvariant` zet elke verwijzing van kas, schuld of werkkapitaal om naar `{"snapshot": "openingsdatum"}` van het nieuwe snapshot, met de reden ‘Nieuwe analyse op snapshot …’, net als P0 (R1, R2). Sinds R3 blijft een geldige werkkapitaalverwijzing staan als het werkkapitaal op het nieuwe boekjaareinde onberekenbaar is (vermeld in het voorbehoud), en gaat bij `operationeel` een schuldverwijzing op datum naar het nieuwe boekjaareinde. Bij `operationeel` blijft de schuld staan. Een weggelaten post vult `los_op` opnieuw. Verwijderen kon niet: `_valideer_variant` vraagt dan een reden. | `test_nieuwe_analyse_verwijst_naar_de_nieuwe_openingsdatum` |
| 6. Zichtbaar | De opgeloste invoer krijgt `openingsdatum: {datum, soort, posten}`; `posten` bevat alleen de paden die AIMM vulde (R1). `Analyse.openingsdatum` levert dat veld. In de broncontrole en in Openingswaarden staat ‘per {datum}’ als tweede regel onder elke gevulde post (`.analysis-post-date`, 13 px, tekst 2), met ‘, laatste boekjaareinde’ bij een terugval; de kop Openingswaarden heeft geen datum (R1). In het rapport staat ‘ · per {datum}’ in de kolom Herkomst. `broncontrole.py` en de uitvoer zijn niet gewijzigd. | `scripts/invoerbehoud.mjs` kent `openingsdatum` (fixture met kwartaal en `null`) |
| 7. Wat Erwin ziet | Ketenregistratie: `33-opening-op-de-peildatum` bij `eersteanalyse` in `scripts/verify-ahold-keten-live.sh`. | — |

## Bestanden

- Evidence: `backend/src/aimm/evidence/{catalog,completeness,api,contracts,normalization}.py`.
- Analytics: `backend/src/aimm/analytics/{basislijn,_run_input,run_contracts,snapshotvariant}.py`.
- Application: `backend/src/aimm/application/{use_cases,analysis_read,eerste_analyse_prompt,rapport_schema}.py`.
- Frontend: `frontend/src/components/security-analyses.tsx`, `frontend/src/app/globals.css`, `frontend/src/generated/{api.ts,openapi.json}`.
- Tests: `backend/tests/test_opening_peildatum.py` (nieuw), `test_basislijn.py` en `test_evidence_normalization.py` (verwachting volgt de spec).
- Scripts: `scripts/invoerbehoud.mjs`, `scripts/verify-ahold-keten-live.sh`.

## Uitgevoerd bewijs

| Commando | Exit |
|---|---|
| `uv run --locked ruff format --check .` en `uv run --locked ruff check .` (backend) | 0 |
| `uv run --locked mypy` (backend, 218 bestanden) | 0 |
| `uv run --locked lint-imports` (15 contracten behouden) | 0 |
| `pnpm exec tsc --noEmit`, `pnpm exec eslint src` (frontend) | 0 |
| `sh scripts/api-types.sh` en daarna `sh scripts/api-types.sh --check` | 0 |

Niet gedraaid: pytest, `check.sh`, de integratiesuite en `verify-invoerbehoud.sh`.

## Aandachtspunten

- Catalogus 18 maakt figure-runs onder catalogus 17 verouderd, zoals bij elke catalogusversie.
- Een snapshot zonder kwartaalbalans na het boekjaar toont voortaan vijf gewenste combinaties `ontbrekend` op de
  peildatum, met de oorzaak.
