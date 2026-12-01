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

## Herstel R2-F1 — Eigen peildatum per marktwaarde

Uitgevoerd op 1 december 2026. Deze vervolgopdracht herstelt uitsluitend de
datumweergave in `MarketInputs`. De geaccepteerde spec is ongewijzigd; de
waargenomen SHA-256 blijft
`7e6ccc439edd4339bb4b40b3d1a086137d9ac64a4c52ccb7b1838b84a3393772`.

### Vereiste en bewijs

| Vereiste | Waarom die nu geldt en welk bewijs dit toont |
|---|---|
| Resultaat 3: rente, bèta, ERP en indexrendement tonen elk hun eigen peildatum | `MarketInputs` accepteert `jaar`, `maand` en `dag` als getallen of numerieke strings. De bestaande opbouw van de datum en `formatDate` blijven in gebruik. Een representatief, synthetisch fragment van de detailrespons onder `omgekeerde_toets.vaste_invoer.markt` bevat vier verschillende datums. De echte React-component en de echte formatter zijn als tekst gerenderd: rente 2 jan 2026, bèta 28 nov 2026, ERP 7 sep 2026 en indexrendement 31 dec 2025. De proef controleert per rij precies één eigen peildatum en behoud van de brontekst, met strings, getallen en gemengde datumdelen. Maand en dag met één cijfer worden meegenomen. |
| Regressiebewijs voor R2-F1 | Dezelfde renderproef faalt vóór de wijziging met `strings: Risicovrije rente mist eigen peildatum 2 jan 2026` (exit 1). Na de wijziging slagen alle twaalf rijcontroles (exit 0). |
| Beschermde invarianten | Alleen de typecontrole in de weergave verandert. Snapshot, runopslag, berekening en invoerhash worden niet gewijzigd. De renderproef gebruikt geen database, leverancier of LLM en bewijst geen live-Ahold-keten. |

De proef staat uitsluitend onder het genegeerde `artifacts/`; er is geen permanente
presentatietest of nieuwe afhankelijkheid toegevoegd.

### Bestanden in deze herstelstap

- `frontend/src/components/security-analyses.tsx`: datumdelen als getal of numerieke string accepteren.
- `.ai/features/02a-marktinvoer-uit-snapshot/implementation/report.md`: dit uitvoeringsbewijs en de open overdracht.
- `project/aimm_todo.md`: de bestaande taakregel verwijst ook naar dit verslag; de taak blijft open voor acceptatie.

### Uitgevoerde gerichte controles

Alle commando's zijn vanuit de worktreeroot uitgevoerd, behalve de twee
frontendcommando's, die vanuit `frontend/` zijn uitgevoerd.

| Commando | Waargenomen resultaat | Log/bewijs |
|---|---|---|
| `node artifacts/r2-f1-render.cjs` vóór herstel | Exit 1; ontbrekende peildatum bij datumdelen als strings. | `artifacts/r2-f1-render-voor.log` |
| `node artifacts/r2-f1-render.cjs` na herstel | Exit 0; vier eigen datums en bronteksten behouden bij alle drie de representaties. | `artifacts/r2-f1-render.log`; invoer: `artifacts/r2-f1-detail.json`; gerenderde tekst: `artifacts/r2-f1-strings.html`, `artifacts/r2-f1-numbers.html`, `artifacts/r2-f1-mixed.html` |
| `pnpm exec tsc --noEmit` | Exit 0. | `artifacts/r2-f1-typecheck.log` |
| `pnpm exec eslint src/components/security-analyses.tsx` | Exit 0. | `artifacts/r2-f1-eslint.log` |
| `git diff --check` vóór verslagaanvulling | Exit 0. | Runspoor. |
| `sh scripts/verify-select.sh` | Exit 0; selecteert laag 1 en integratiesuite voor de totale branch. | Runspoor; volledige runs blijven conform Build-opdracht bij de server. |
| `sha256sum .ai/features/02a-marktinvoer-uit-snapshot/spec.md` | Geaccepteerde hash ongewijzigd. | Runspoor. |

### Open overdracht: serverchecks, review en Ahold

Voor deze herstelde versie zijn groene serverchecks en een onafhankelijke Review
PASS nog niet waargenomen. De bouwer claimt geen reviewoordeel. Laat na de
serverchecks een andere sessie `/review-changes` uitvoeren. Daarna moet de server
de reeds gevraagde `sh scripts/verify-ahold-keten-live.sh --acceptatie` op deze
herstelde versie draaien, met `PROMPTMANAGER_TASK_PATH` gericht op
`.ai/features/02a-marktinvoer-uit-snapshot`. De bestaande momentopnameroute van
het script is intact; er is geen alternatieve import- of acceptatieroute gebouwd.

De eerdere, door de server gemelde Ahold-poging strandde op HTTP 429 bij alle vijf
ESEF-pakketten (1 december 2026, 17:50:44 UTC), zoals ook zichtbaar in het bestaande
`artifacts/acceptatie/verify-ahold-keten-live.log`. Deze herstelstap heeft geen nieuwe
live-poging gedaan: eerst moeten de gevraagde serverchecks en Review PASS volgen.
Een run-URL, vier live-vindplaatsen, live-bètaberekening en nul verschillen bij
herhaling op deze versie zijn daarom nog niet bewezen.

Als die acceptatie koud moet opbouwen en opnieuw HTTP 429 krijgt: respecteer
`Retry-After` als die beschikbaar is en doe hooguit één herpoging na een pauze.
Een aanhoudende 429 is een externe blokkade voor het acceptatiebewijs, geen PASS.
