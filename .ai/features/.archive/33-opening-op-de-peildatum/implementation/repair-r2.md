# Herstelverslag R2 — Opening op de peildatum

Herstel van review #5359 (R2-F1 t/m R2-F6) en de rode test uit #5357. Tests zijn niet lokaal gedraaid; de
servercontroles draaien ze. Tests staan in `backend/tests/test_opening_peildatum.py`, tenzij anders vermeld.

| Bevinding | Invoergeval | Herstel | Verwacht resultaat (test) |
|---|---|---|---|
| #5357 | `test_marktinvoer`: snapshot zonder marktwaarden, waaruit ook het boekjaareinde was gehaald | De fixture haalt alleen de waarden weg; het boekjaareinde blijft, dus beide oplossingen openen gelijk | Gelijke opgeloste invoer, aannames ongewijzigd (`test_marktinvoer.py::test_oplossen_vult_alleen_ontbrekende_markt_en_behoudt_aannames`) |
| R2-F1 | Complete balans van 30 juni, balans van 30 september met alleen `totalAssets` | `quarter_balance_keys` leest de kwartaalsleutels van `Balance_Sheet.quarterly` uit de opgeslagen levering, ook van rijen zonder genormaliseerde post. `make_snapshot` geeft ze aan `opening_values`; de nieuwste toegestane sleutel bepaalt de beoordeling | Geen openingswaarden, vijf uitspraken ‘2026-09-30 is niet bruikbaar’, jaaromzet blijft (`test_onbruikbare_laatste_kwartaalbalans_in_de_levering_valt_terug[alleen_totaal]`) |
| R2-F2 | Jaaromzet plus kwartaalbalans met alleen `shortLongTermDebtTotal: 100`, zonder `Balance_Sheet.currency_symbol` | `_amount`: een kwartaalschuld zonder leesbaar getal of bruikbare sectievaluta geeft geen waarneming. De levering blijft geldig; jaarvalidatie en R4 zijn ongewijzigd | Levering geldig, jaaromzet aanwezig, terugval op 30 september (`…[schuld_zonder_valuta]`, ook `…[schuld_na]` voor "N/A") |
| R2-F3 | Ouder verwijst voor werkkapitaal naar voorraden 2025; het nieuwe snapshot valt terug zonder leveranciersschulden | `snapshotvariant` zet kas, schuld (niet bij `operationeel`) en werkkapitaal met een snapshotverwijzing altijd om naar `{"snapshot": "openingsdatum"}`, ongeacht wat het nieuwe snapshot heeft. Kan `los_op` het werkkapitaal niet vullen, dan ontbreekt de post, zoals een weggelaten werkkapitaal | Variant verwijst naar de openingsdatum; oplossen faalt met ‘opening.werkkapitaal ontbreekt’ (`test_nieuwe_analyse_verwijst_naar_de_nieuwe_openingsdatum`). `test_nieuwe_analyse.py`: een kasverwijzing naar het oude snapshot wordt nu de openingsverwijzing |
| R2-F4 | Snapshot met peildatum op het boekjaareinde 28 december 2025 | `openingsdatum` geeft bij elk bekend boekjaareinde een reden; op het boekjaareinde zelf ‘de peildatum is het boekjaareinde’ | Eén voorbehoud vooraan met die reden, soort `boekjaareinde` (`test_bronregel_kwartaalbalans_of_terugval`, alle drie gevallen) |
| R2-F5 | Ahold-snapshot met € 92,352 mrd (ESEF 2025) en een agentgetal van € 89,354 mrd met reden, of een verwijzing naar 2024 | `_kies_jaaromzet` kiest na de validatie de jaaromzet van het laatste boekjaar, met haar eigen herkomst (verwijzing naar periode 2025). De reden van het agentgetal vervalt. Zonder jaaromzet blijft het agentgetal staan | Omzet 92.352.000.000 met periode 2025 en zonder reden; zonder jaaromzet 89.354.000.000 met de eigen reden (`test_opening_omzet_is_het_laatste_boekjaar`) |
| R2-F6 | Omzetverwijzing naar `netto_omzet` 2026 (ketenproef `stap_ontbrekend`) | De verwijzing wordt niet meer vooraf herschreven. `_vind` valideert haar eerst, en een fout op `opening.omzet` blokkeert de jaaromzet | ValueError ‘opening.omzet: … 2026 … ontbreekt’ vóór opslag (`test_opening_omzet_is_het_laatste_boekjaar`) |

## Bestanden

`backend/src/aimm/evidence/{normalization,completeness,api}.py`, `backend/src/aimm/analytics/{_run_input,basislijn,snapshotvariant}.py`,
`backend/tests/{test_opening_peildatum,test_marktinvoer,test_nieuwe_analyse}.py`.

## Uitgevoerd bewijs

| Commando | Exit |
|---|---|
| `uv run --locked ruff format .`, `uv run --locked ruff check .` (backend) | 0 |
| `uv run --locked mypy` (218 bestanden), `uv run --locked lint-imports` (15 contracten behouden) | 0 |
| `sh scripts/api-types.sh --check` | 0 |

Niet gedraaid: pytest, `check.sh`, de integratiesuite en `verify-invoerbehoud.sh`.
