# Herstelverslag R4 — Opening op de peildatum

Herstel van R4-F1 en R4-F2 uit review #5415 in de omzetroute (`_kies_jaaromzet` in
`backend/src/aimm/analytics/_run_input.py`). Tests zijn niet lokaal gedraaid; de servercontroles draaien ze. Test:
`backend/tests/test_opening_peildatum.py::test_opening_omzet_is_het_laatste_boekjaar`.

| Bevinding | Invoergeval | Herstel | Verwachte testuitkomst |
|---|---|---|---|
| R4-F1 | Ahold-invoer met jaaromzet en `opening.omzet` 0 of −5 met reden; ook `null` en een verwijzing naar 2026 | Na het oplossen van een eventuele verwijzing en vóór de jaaromzet de invoer vervangt, toetst AIMM de oorspronkelijke waarde: eindig (`_decimaal`) en strikt positief (‘opening.omzet moet positief zijn’, dezelfde tekst als de rekenvalidatie in `analytics/api.py`). De rekenvalidatie op de uiteindelijke invoer blijft | ValueError vóór opslag voor 0, −5, `null`, `{"waarde": null}` en 2026 |
| R4-F2 | Verwijzing naar `bedrijfsresultaat_ifrs` 2025 met reden ‘Bedrijfsresultaat 2025, € 3,542 mrd’; verwijzing naar `netto_omzet` 2024; verwijzing naar dezelfde `netto_omzet` 2025 | `_vul_in` bewaart de door `_vind` opgeloste waarneming. De reden blijft alleen als die waarneming gelijk is aan de gekozen jaaromzet | 92.352.000.000 met periode 2025 en zonder reden bij bedrijfsresultaat 2025 en netto-omzet 2024; met reden ‘ESEF 2025, € 92,352 mrd’ bij dezelfde waarneming |

## Uitgevoerd bewijs

| Commando | Exit |
|---|---|
| `uv run --locked ruff format`, `uv run --locked ruff check .` (backend) | 0 |
| `uv run --locked mypy` (218 bestanden) | 0 |

Niet gedraaid: pytest, `check.sh`, de integratiesuite.
