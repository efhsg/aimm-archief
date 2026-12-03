# Herstelverslag R3 — Opening op de peildatum

Herstel van R3-F1 t/m R3-F5 op de samengevoegde versie (na de merge van main, `abacd4e`). Tests zijn niet lokaal
gedraaid; de servercontroles draaien ze. Tests staan in `backend/tests/test_opening_peildatum.py`.

| Bevinding | Invoergeval | Herstel | Verwachte uitkomst (test) |
|---|---|---|---|
| R3-F1 | Boekjaareinde 28-12-2025, peildatum 05-01-2026, vijf geldige posten op EODHD-sleutel 31-12-2025 | `opening_values` gebruikt boekjaareinde < sleutel ≤ peildatum (geen `EODHD_KEY_DAYS`-marge meer). Eerst de nieuwste sleutel, dan de vijf posten. De jaaruitlijning (`_eodhd_links`) is ongewijzigd | Opening op 31-12-2025 met vijf waarden als één bron; een sleutel óp het boekjaareinde telt niet (`test_q4_sleutel_na_een_boekjaareinde_op_28_december_is_de_opening`) |
| R3-F2 | Ouder verwijst voor werkkapitaal naar voorraden 28-12-2025; het nieuwe snapshot valt terug op boekjaareinde 27-12-2026 zonder leveranciersschulden | `_herlaad_opening`: is het werkkapitaal op de nieuwe openingsdatum onberekenbaar, dan blijft de bestaande verwijzing staan. `los_op` lost haar op met haar herkomst; `_terugvalvoorbehoud` vermeldt het behoud. Bij berekenbaar werkkapitaal gaat de openingsdatum voor | Nieuwe analyse slaagt: werkkapitaal 4.794.000.000 met verwijzing voorraden 2025, voorbehoud ‘… behoudt de verwijzing … voorraden …’. Zonder die voorraden blijft de fout ‘opening.werkkapitaal: … ontbreekt in het snapshot’ (`test_nieuwe_analyse_bij_terugval_behoudt_geldige_werkkapitaalverwijzing`). Voorrang voor de nieuwe openingsdatum: `test_nieuwe_analyse_verwijst_naar_de_nieuwe_openingsdatum` |
| R3-F3 | `operationeel`, ouder verwijst naar `bruto_schuld_zonder_leases` op 28-12-2025, nieuw snapshot heeft die post op 27-12-2026 | Een schuldverwijzing op datum gaat naar dezelfde post op het nieuwe boekjaareinde, als die daar als bedrag bestaat. Agentgetallen blijven; AIMM vult deze schuld nooit uit de kwartaalschuld inclusief leases | Variant verwijst naar 27-12-2026 met reden; schuld 17.000.000.000 (zelfde test, `[operationeel]`) |
| R3-F4 | Ahold-snapshot met jaaromzet; `opening.omzet` is `null`, `{"waarde": null, "reden": …}` of een verwijzing naar 2026 | De omzetinvoer doorloopt eerst de bestaande eisen: reden bij een getal, geldige verwijzing, eindig getal (`_decimaal`). Pas daarna vervangt de jaaromzet haar | Drie keer een ValueError vóór opslag (`test_opening_omzet_is_het_laatste_boekjaar`) |
| R3-F5 | Verwijzing naar omzet 2024 met reden ‘ESEF 2024, € 89,354 mrd’ | De reden blijft alleen als de verwijzing al naar de gekozen waarneming wees. Bij een bronwissel geldt alleen de herkomst van de jaaromzet 2025 | Omzet 92.352.000.000 met periode 2025 en zonder reden (zelfde test) |

## Bestanden

`backend/src/aimm/evidence/completeness.py`, `backend/src/aimm/analytics/{_run_input,snapshotvariant}.py`,
`backend/tests/test_opening_peildatum.py`.

## Uitgevoerd bewijs

| Commando | Exit |
|---|---|
| `uv run --locked ruff format .`, `uv run --locked ruff check .` (backend) | 0 |
| `uv run --locked mypy` (218 bestanden) | 0 |

Niet gedraaid: pytest, `check.sh`, de integratiesuite en `verify-invoerbehoud.sh`.
