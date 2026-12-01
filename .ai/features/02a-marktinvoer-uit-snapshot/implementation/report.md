# Bouwverslag — Marktinvoer uit het snapshot

Gebouwd op 1 december 2026 volgens [de vastgezette spec](../spec.md).
De SHA-256 van de spec is ongewijzigd:
`a99ce4ed1de57c1eae84caa579cfe82e664e7113f898c21a241c42f15374aa02`.

## Gedrag en bewijs per vereiste

| Vereiste | Wijziging en waargenomen bewijs |
|---|---|
| Herleveren | `analytics.api.herlever_beta` rekent met vijf eindige Decimal-waarden in een eigen decimale context. De normale proef geeft 1,03761 bij 0,70, tarief 0,258 en D/E 0,65; dit valt binnen de opgegeven tolerantie rond 1,0367. `test_bma01_en_decimale_context` en de vierjarige integratieproef bewijzen dit. |
| Weigeren zonder run | De bronselectie eist de schuldstand van het laatste afgesloten boekjaar, slotkoers en aandelen op de snapshotpeildatum, gelijke schuld- en koersvaluta en alle acht benodigde begrippen. Negatieve D/E en een niet-positieve beurswaarde weigeren. De fout noemt begrip en boekjaar. `test_weigering_noemt_begrip_en_boekjaar` controleert ook dat de opslag niet is aangeroepen. De ontbrekende begrippen en doorgeschoven oudere schuld hebben eigen proeven. De CLI-keten controleert met PostgreSQL dat na een ontbrekende rente geen run bestaat. |
| Vier bronwaarden | `markt_uit_snapshot` levert de bestaande `Markt`-vorm. De bronvelden bevatten de vindplaatsen en datums. De bètabron en haar opgeslagen reden bevatten de formule, vijf waarden en hun vindplaatsen. Haar peildatum is de nieuwste werkelijke invoerdatum; de weekendproef verwacht vrijdag 27 november bij een snapshot op zaterdag 28 november. `test_vier_bronwaarden_en_vijf_traceerbare_beta_invoeren` bewijst dit. |
| Bestaande runroute en opvolgers | Het oplossen van de runinvoer vult uitsluitend een weggelaten `markt` aan. Het aannamebestand zelf blijft ongewijzigd, zodat een opvolger opnieuw uit haar eigen snapshot leest. Dit werkt via `analyse_run`, CLI en `Runs.nieuwe_analyse`. De vierjarige integratieproef bewaart eerst bèta 1,03761 en daarna 1,18584 met een nieuwe sectorbèta, plus een nieuwe ERP. De ouderrun en het oude snapshot blijven gelijk. |
| Expliciete markt en herhaling | Expliciete marktinvoer doorloopt dezelfde bestaande oplossing en hashberekening. De unitproef vergelijkt de rekeninvoer met en zonder aanwezige snapshotbronnen. De integratieproef controleert dezelfde run-ID en invoerhash bij herhaalde expliciete invoer. CLI-herhaling en herhaling van opvolgers leveren nul verschillen. De 24 bestaande runopslagtests slagen eveneens. |
| Zichtbare onderbouwing | Het analysescherm heeft onder ‘Waarom deze uitkomst’ een blok Marktinvoer met rente, bèta, ERP, indexrendement, bron en geformatteerde peildatum. De berekening gebruikt Nederlandse termen. De integratieproef leest de vier waarden en de bètabron terug via de bestaande analyse-detailroute. TypeScript en ESLint slagen; de browser is niet lokaal geopend. |
| Ahold-ketenstap | `marktinvoer` staat na `ouderrun` in de stappentabel, met afhankelijkheden `marktbegrippen,ouderrun` en opdrachtmap `02a-marktinvoer-uit-snapshot`. De proef maakt één snapshot op 28 november, verwijdert `markt` uit de ouderinvoer, verwijst koers en aandelen naar dat snapshot en draait de CLI. Ze rapporteert vier bronnen, berekening en run-URL en controleert herhaling. Deze live-proef is in deze bouwstap niet uitgevoerd. |
| Geen IO in Analytics | De formule en bronselectie gebruiken alleen doorgegeven waarden. De integratieproef blokkeert leveranciersnetwerkverkeer en constateert nul aanroepen. De 15 bestaande importcontracten slagen. |

## Gewijzigde bestanden

- `backend/src/aimm/analytics/api.py`: pure herlevering.
- `backend/src/aimm/analytics/marktinvoer.py`: snapshotselectie, bronbeschrijving en marktconstructie.
- `backend/src/aimm/analytics/_run_input.py`: ontbrekende markt aanvullen.
- `backend/src/aimm/analytics/runs.py`: automatisch samengestelde markt bij een opvolger toestaan, ook vanaf een expliciete ouder.
- `backend/tests/test_marktinvoer.py`: reken- en bronregels, weigeringen en expliciete invoer.
- `backend/tests/test_marktinvoer_integration.py`: vier scenario's, vier modeljaren, documenten, snapshot, CLI, opslag, HTTP-detail, opvolgers en herhaling.
- `frontend/src/components/security-analyses.tsx`: zichtbaar marktinvoerblok via de bestaande API-gegevens.
- `scripts/verify-ahold-keten-live.sh` en `scripts/marktinvoer-proef.py`: de gevraagde ketenstap.
- Dit bouwverslag. De todo is volgens de lusafspraak niet gewijzigd.

## Uitgevoerde controles

Commando's hieronder zijn vanuit de worktreeroot uitgevoerd, tenzij anders vermeld.
Logs staan onder `artifacts/` en bevatten geen leverancierssleutels.

| Controle | Resultaat | Log |
|---|---|---|
| Vanuit `backend`: `uv run --locked pytest tests/test_marktinvoer.py tests/test_nieuwe_analyse.py tests/test_analytics.py -q` | Exit 0; 108 geslaagd. | `artifacts/marktinvoer-unit.log` |
| Vanuit `backend`: `uv run --locked pytest tests/test_marktinvoer.py -q` na de laatste bronbeschrijving | Exit 0; 17 geslaagd. | `artifacts/marktinvoer-unit-kern.log` |
| `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_marktinvoer_integration.py tests/test_runopslag_integration.py` | Eerste ronde exit 1: de nieuwe test verwachtte meer rentedecimalen dan de bestaande fixture bevat; 24 bestaande tests slaagden. Alleen de onjuiste nieuwe testverwachting is gecorrigeerd naar fixturewaarde 0,035014. | `artifacts/marktinvoer-integration.log` |
| `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_marktinvoer_integration.py` na de laatste wijziging | Exit 0; vierjarige ketenproef geslaagd in 5,17 s. | `artifacts/marktinvoer-integration-vierjaar.log` |
| Gerichte Ruff-format- en lintcontroles op alle gewijzigde Pythonbestanden, inclusief het proefscript | Beide exit 0. | `artifacts/marktinvoer-format.log`, `artifacts/marktinvoer-ruff.log` |
| Gerichte mypy-controle, commando hieronder | Exit 0; geen fouten in zes geselecteerde bestanden. | `artifacts/marktinvoer-mypy.log` |
| Vanuit `backend`: `uv run --locked lint-imports` | Exit 0; 15 contracten behouden. | `artifacts/marktinvoer-imports.log` |
| Vanuit `frontend`: `pnpm exec tsc --noEmit` en `pnpm exec eslint src/components/security-analyses.tsx` | Beide exit 0. | `artifacts/marktinvoer-tsc.log`, `artifacts/marktinvoer-eslint.log` |
| `sh -n scripts/verify-ahold-keten-live.sh`, `sh scripts/verify-select.sh --check` en `git diff --check` | Exit 0; script syntactisch geldig, verify-koppeling volledig en geen whitespacefouten. | `artifacts/marktinvoer-select.log`; overige uitvoer in het runspoor. |

De gerichte Pythoncommando's, vanuit `backend`:

```sh
uv run --locked ruff format --check src/aimm/analytics/api.py src/aimm/analytics/_run_input.py src/aimm/analytics/marktinvoer.py src/aimm/analytics/runs.py tests/test_marktinvoer.py tests/test_marktinvoer_integration.py ../scripts/marktinvoer-proef.py
uv run --locked ruff check src/aimm/analytics/api.py src/aimm/analytics/marktinvoer.py src/aimm/analytics/_run_input.py src/aimm/analytics/runs.py tests/test_marktinvoer.py tests/test_marktinvoer_integration.py ../scripts/marktinvoer-proef.py
uv run --locked mypy src/aimm/analytics/api.py src/aimm/analytics/_run_input.py src/aimm/analytics/runs.py src/aimm/analytics/marktinvoer.py tests/test_marktinvoer.py tests/test_marktinvoer_integration.py
```

## Resterend bewijs

`sh scripts/check.sh` en de volledige integratiesuite zijn niet lokaal gedraaid, conform de Build-opdracht.
De uitgevoerde ketenproef gebruikt synthetische leveranciersdata en aangeleverde marktbronnotities.
De live-Ahold-keten en de browserweergave zijn niet lokaal uitgevoerd; dit verslag bevat daarom geen live run-URL.
