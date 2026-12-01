# Herstelverslag — Boekjaar bij ontbrekende marktbron

Deze stap herstelt uitsluitend R1-F1, uitgevoerd op 1 december 2026.
De spec is niet gewijzigd; SHA-256:
`7e6ccc439edd4339bb4b40b3d1a086137d9ac64a4c52ccb7b1838b84a3393772`.

## Regel, herstel en bewijs

| Vereiste | Herstel en waargenomen bewijs |
|---|---|
| Resultaat 2: weigeren met begrip en boekjaar, zonder run | Bij ontbrekende `markt` controleert `los_op` nu eerst de bestaande marktbronselectie. Daardoor kan een ontbrekende snapshotkoers of aandelenstand niet eerder stranden bij `p0` of `opening.aandelen` met alleen een peildatum. De fout noemt nu het ontbrekende begrip en boekjaar 2025. De bestaande test `test_ontbrekend_begrip_noemt_begrip_en_boekjaar` loopt via `Runs.maak` voor alle acht begrippen, zowel met analistinvoer als met snapshotverwijzingen voor koers en aandelen, en controleert dat `RunStore.add` niet is aangeroepen. Vóór de codewijziging faalden precies de twee gevallen met ontbrekende koers/aandelen en snapshotverwijzingen; daarna slagen ze. |
| Relevante grenzen van resultaat 2 | `test_weigering_noemt_begrip_en_boekjaar` gebruikt nu eveneens snapshotverwijzingen en controleert aanvullend koers/aandelen op een andere datum. De bestaande gevallen voor negatieve schuld, niet-positieve beurswaarde, een oudere schuldstand en verschillende valuta blijven slagen, inclusief geen opslag. De testfixture draagt nu de juiste eenheden voor koers en aandelen om deze verwijzingen werkelijk te kunnen oplossen. |
| Resultaat 4 en beschermde invariant: expliciete markt en bestaande runs behouden | De volgordewijziging geldt voor automatische marktinvoer. De bestaande test `test_oplossen_vult_alleen_ontbrekende_markt_en_behoudt_aannames` slaagt. De vierjarige CLI-keten `test_cli_bewaart_markt_herhaalt_en_herlaadt_voor_opvolger` slaagt: snapshotkoers en aandelen, vier bronwaarden, HTTP-detail, eigen markt bij opvolgers, behoud van ouderrun en snapshot, gelijke invoerhash bij expliciete markt en nul verschillen bij herhaling. Ook de 24 bestaande opslagtests slagen. |

## Gewijzigde bestanden

- `backend/src/aimm/analytics/_run_input.py`: bestaande marktselectie vóór het oplossen van gewone snapshotverwijzingen uitvoeren als `markt` ontbreekt; daarna beide herkomsten samenvoegen.
- `backend/tests/test_marktinvoer.py`: bestaande bronregeltests via de runroute uitbreiden met snapshotverwijzingen en datumgrenzen; fixture-eenheden corrigeren.
- Dit verslag: uitsluitend uitvoering en bewijs van deze herstelstap.

## Uitgevoerde controles

De backendcommando's hieronder zijn vanuit `backend/` uitgevoerd. Alle logpaden zijn relatief aan de worktreeroot.

| Commando | Waargenomen resultaat | Log |
|---|---|---|
| `uv run --locked pytest tests/test_marktinvoer.py -q` vóór de codewijziging | Exit 1; 2 gefaald, 25 geslaagd. Beide fouten missen boekjaar 2025 bij ontbrekende koers/aandelen met snapshotverwijzingen. | `artifacts/r1-f1-unit-voor.log` |
| `uv run --locked pytest tests/test_marktinvoer.py tests/test_nieuwe_analyse.py tests/test_analytics.py -q` na de wijziging | Exit 0; 118 geslaagd. | `artifacts/r1-f1-unit.log` |
| `uv run --locked ruff format --check src/aimm/analytics/_run_input.py tests/test_marktinvoer.py` | Exit 0; beide bestanden correct geformatteerd. | `artifacts/r1-f1-format.log` |
| `uv run --locked ruff check src/aimm/analytics/_run_input.py tests/test_marktinvoer.py` | Exit 0; geen fouten. | `artifacts/r1-f1-ruff.log` |
| `uv run --locked mypy src/aimm/analytics/_run_input.py tests/test_marktinvoer.py` | Exit 0; geen fouten in twee bestanden. | `artifacts/r1-f1-mypy.log` |

Vanuit de worktreeroot:

| Commando | Waargenomen resultaat | Log |
|---|---|---|
| `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_marktinvoer_integration.py tests/test_runopslag_integration.py` | Exit 0; 25 geslaagd in 33,88 s. Acht SQLAlchemy-deprecatiewaarschuwingen over bestaande `Result.tuples()`-aanroepen in de Equity Intelligence-adapter. | `artifacts/r1-f1-integration.log` |
| `sh scripts/verify-select.sh` | Exit 0; selecteert laag 1 en de integratiesuite. Conform de Build-opdracht zijn alleen gerichte controles lokaal uitgevoerd. | Uitvoer in het runspoor. |
| `sh scripts/verify-select.sh --check` | Exit 0; koppeling van negen verify-scripts volledig. | `artifacts/r1-f1-select.log` |
| `git diff --check` | Exit 0; geen whitespacefouten. | Uitvoer in het runspoor. |

## Resterende punten

De volledige `sh scripts/check.sh`, volledige integratiesuite en live-Ahold-proef zijn in deze stap niet uitgevoerd.
De uitgevoerde ketenproef gebruikt synthetische leveranciersdata en aangeleverde marktbronnotities.
R1-F2 valt buiten deze herstelopdracht en is niet gewijzigd.
Het genoemde `project/aimm_development_standards.md` ontbreekt in deze worktree; de aanwezige coderegels en architectuur zijn gevolgd.
