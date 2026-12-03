# Herstelverslag R1 — Opening op de peildatum

Herstel van review #5350 en de rode controles uit #5348. Tests zijn niet lokaal gedraaid; die draaien de
servercontroles.

| Bevinding | Herstel | Test |
|---|---|---|
| Rode check: periode-uitvouwing | Verwachting volgt catalogus 18: `voorraden` vraagt de vijf jaarultimo's en de peildatum. Vereist blijven alleen de vijf jaarultimo's. | `test_evidence_volledigheid.py::test_volledigheid_periodeuitvouwing_vijf_afgesloten_boekjaren` |
| R1-F1 | De fixture geeft 48 waarnemingen; beide tests eisen nu dat de kwartaalschuld erbij staat. De controles op eenmalige opslag en op hernormalisatie zonder leveranciersrequest blijven staan. | `test_evidence_integration.py::test_fundamentals_import_bewaart_financiele_waarnemingen_eenmalig`, `::test_versieovergang_zonder_force_normaliseert_zonder_request` |
| R1-F2 | `opening_values` kiest eerst de nieuwste sleutel van de hele kwartaalbalans (`Financials.Balance_Sheet.quarterly.`) binnen de peildatumgrenzen en toetst daarna de vijf posten op die sleutel. Is die balans onvolledig, dan volgt de terugval, ook als een eerder kwartaal compleet is. | `test_opening_peildatum.py::test_bronregel_kwartaalbalans_of_terugval[laatste_onvolledig]` |
| R1-F3 | Een onleesbare kwartaalwaarde van `bruto_schuld_totaal` (zoals "N/A") ontbreekt in de normalisatie, maar wijst de levering niet af. De jaarsectie blijft streng. Op die sleutel volgt dan de terugval. | `::test_onleesbare_kwartaalschuld_laat_de_levering_geldig`; terugval via R1-F2 |
| R1-F4 | `snapshotvariant` vervangt een verwijzing van kas, bruto schuld of werkkapitaal door `{"snapshot": "openingsdatum"}`, met de reden van de nieuwe analyse. `los_op` vult die post daarna uit de openingsdatum van het nieuwe snapshot, net als een weggelaten post. Dit geldt ook voor een oude werkkapitaalverwijzing. Getallen van de agent en de schuld bij operationele leases blijven staan. | `::test_nieuwe_analyse_verwijst_naar_de_nieuwe_openingsdatum[financiering/operationeel]` |
| R1-F5 | Bij een terugval na het boekjaareinde staat altijd precies één voorbehoud vooraan, met de reden. Het noemt alleen de posten die AIMM vulde; zonder gevulde posten zegt het dat de opening de eigen waarden volgt. `posten` bevat alleen echt gevulde posten, geen agentverwijzingen. | `::test_bronregel_kwartaalbalans_of_terugval` (ook drie eigen agentwaarden) |
| R1-F6 | Een verwijzing van `opening.omzet` naar `netto_omzet` lost op naar het laatste afgesloten boekjaar. | `::test_opening_omzet_is_het_laatste_boekjaar` |
| R1-F7 | Volgt speccorrectie #26: `Analyse.opening` houdt de openingswaarden en `Analyse.openingsdatum` levert datum, soort en posten. De opgeloste invoer bewaart het veld nu ook als `openingsdatum`. | — |
| R1-F8 | De gedateerde kop boven Openingswaarden is weg. ‘per {datum}’ staat alleen onder de afzonderlijke posten die AIMM vulde, in Openingswaarden en in de broncontrole, met ‘, laatste boekjaareinde’ bij een terugval. Het rapport doet hetzelfde in de kolom Herkomst. | — (weergave) |

## Bestanden

`backend/src/aimm/evidence/{completeness,normalization}.py`, `backend/src/aimm/analytics/{_run_input,snapshotvariant}.py`,
`backend/src/aimm/application/{analysis_read,rapport_schema}.py`, `frontend/src/components/security-analyses.tsx`,
`backend/tests/{test_opening_peildatum,test_evidence_integration,test_evidence_volledigheid}.py`.

## Uitgevoerd bewijs

| Commando | Exit |
|---|---|
| `uv run --locked ruff check .`, `uv run --locked ruff format --check .` (backend) | 0 |
| `uv run --locked mypy` (218 bestanden), `uv run --locked lint-imports` (15 contracten behouden) | 0 |
| `pnpm exec tsc --noEmit`, `pnpm exec eslint src` | 0 |
| `sh scripts/api-types.sh --check` | 0 |
