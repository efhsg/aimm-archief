# Bouwverslag — Typeherstel van de overlaptest

## Wijziging

De rode typecontrole wees op de overlaptest voor R1-F2. Deze las
`eerste_analyse.start_in_dossier`, terwijl `eerste_analyse` die geïmporteerde functie
niet expliciet exporteert. De test importeert `start_in_dossier` nu rechtstreeks uit
`aimm.application.aanbevelingsopdracht`, de eigenaar van de bestaande functie.
De spy blijft de aanroep binnen `eerste_analyse` volgen en roept dezelfde echte
opslagfunctie aan. Alle verwachtingen over status, run-ID en aantallen blijven staan.

De eerdere productwijzigingen voor R1-F1 en R1-F2 zijn in deze stap behouden:
de afronding kiest de nieuwste opgeslagen run en alleen de vergrendelde actieve
opdracht mag naar `gereed` overgaan en één aanbevelingsopdracht starten.
Deze stap wijzigt de testimport en de administratie.

## Bestanden

- `backend/tests/test_eerste_analyse_integration.py`: directe import bij de eigenaar; de lokale verwijzing via een impliciete export vervalt.
- `project/aimm_todo.md` en dit verslag: het resultaat van deze typeherstelstap.

## Uitvoering en bewijs

Logs staan onder [`artifacts/25-typeherstel/`](../../../../artifacts/25-typeherstel/).
De Pythoncontroles zijn vanuit `backend` uitgevoerd, zodat de strikte configuratie
uit `backend/pyproject.toml` wordt toegepast. `src` is expliciet als invoer meegenomen.
De eerdere gerichte aanroep vanuit de worktree-root gebruikte die configuratie niet.

| Controle | Commando | Waargenomen resultaat |
|---|---|---|
| Eerste typeaanroep | `uv run --locked mypy tests/test_eerste_analyse_integration.py` | Exit 1: 128 meldingen doordat de bronroot niet als invoer was opgenomen en geïnstalleerde modules als ongetypeerd werden behandeld. Opnieuw uitgevoerd met `src`; `types-voor.log`. |
| Reproductie van de gemelde fout | `uv run --locked mypy src tests/test_eerste_analyse_integration.py` vóór de importwijziging | Exit 1: exact de gemelde `attr-defined`-fout voor `eerste_analyse.start_in_dossier`, 97 bronbestanden; `types-bron-voor.log`. |
| Strikte typen na herstel | `uv run --locked mypy src tests/test_eerste_analyse_integration.py` | Exit 0: **97 bronbestanden zonder typefouten**; `types.log`. |
| Formatter | `uv run --locked ruff format --check tests/test_eerste_analyse_integration.py` | Exit 0: één bestand correct geformatteerd; `format.log`. |
| Lint | `uv run --locked ruff check tests/test_eerste_analyse_integration.py` | Exit 0; `lint.log`. |
| Beide overlapvolgordes, vanuit worktree-root | `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_eerste_analyse_integration.py -k overlappende_posts -rP` | Exit 0: **2 geslaagd**. Beide loggen vóór gereed nul starts en bij gereed precies één; `overlap.log`. |
| Administratie, vanuit worktree-root | `git diff --check`; `sha256sum .ai/features/25-aanbeveling-na-eerste-analyse/spec.md` | Exit 0; spec-SHA blijft `6ef9f53cba5d27adf9b5a2ccac8206afd37eac11b11f912c66ea4d03f270764d`; `administratie.log`. |

## Resterend bewijs

De volledige `sh scripts/check.sh`, de volledige integratiesuite en live-bronnen zijn
in deze stap niet uitgevoerd. De twee opnieuw uitgevoerde PostgreSQL-gevallen toetsen
het gedrag van overlappende POST-aanvragen; de productcode is in deze stap niet gewijzigd.
