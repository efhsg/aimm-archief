# Bouwverslag — Analyse altijd bruikbaar

## Uitgevoerd

1. **Voorbehouden blokkeren niet.** Rekenversie 10 bepaalt de blokkade van een
   koopgrens uit de rekenstatus van de onderliggende maten, niet uit de aanwezigheid
   van redenen. Lacunes blijven redenen bij de grens, modelzone, q-toets, houdprijs
   en afgeleide maten. Het rapport vermeldt ze onder Voorbehouden. De afzonderlijke
   lacuneblokkadecontrole vervalt; financierings- en bufferberekeningen blijven gelijk.
   MVP A.10/A.13 en de bijbehorende overzichtsregels zijn bijgewerkt.
   Bewijs: `test_beslissende_lacune_is_toelichting_bij_bruikbare_koopgrens`,
   `test_statusvoorrang` en de omslaggewichttest in `test_sensitivity.py`.
2. **De agent hoort zijn uitkomst.** Na opslag krijgt een onbruikbare modelzone met
   haar opgeslagen redenen de bestaande gerichte herstelbeurt. De totale limiet blijft
   drie beurten. Tijdens herstel blijft de opdracht bezig. Na uitgeput of ongeldig
   herstel blijft de laatste opgeslagen run gekoppeld. De provider wordt buiten de
   transactie aangeroepen; er is geen nieuwe gegevens- of netwerkroute.
   Bewijs: `test_onbruikbare_modelzone_gaat_naar_bestaande_herstelbeurt` (herstel en
   uitblijvend herstel) en `test_ongeldig_herstel_behoudt_laatste_opgeslagen_run`.
3. **Rapporttekst wordt ingekort.** De gedeelde tekstweergave kort overloop met een
   ellips in. Samengestelde bewijs-, bron-, volg- en broncontrolevakken verdelen hun
   beschikbare ruimte over de teksten. Geblokkeerde maten tonen in de korte vorm
   alleen hun status; volledige redenen blijven in de opgeslagen run en verdieping.
   Bewijs: de twee lange-lacunescenario's en de vier samengestelde overloopgevallen
   in `test_rapport.py`; ook de bestaande deterministische vijfpaginaproef slaagt.

De rekenversie is verhoogd van 9 naar 10. Bestaande runs worden niet gewijzigd;
de bestaande versiecontrole voorkomt stilzwijgende herberekening met andere regels.
De Ahold-proefstappentabel koppelt dit dossier nu aan `eersteanalyse`.

## Uitvoeringsbewijs

Alle onderstaande uitgevoerde controles eindigden met exitstatus 0, behalve de
bewust vooraf uitgevoerde regressieproeven die het oude probleem aantonen.
Logpaden staan onder `artifacts/24-analyse-altijd-bruikbaar/` in deze worktree.

| Controle | Commando | Waargenomen resultaat en log |
|---|---|---|
| Betrokken gedrag | `uv run --locked --project backend pytest -m 'not integration' backend/tests/test_analytics.py backend/tests/test_eerste_analyse.py backend/tests/test_rapport.py backend/tests/test_kasbrug.py backend/tests/test_rekenregels_v4.py backend/tests/test_sensitivity.py --basetemp=artifacts/24-analyse-altijd-bruikbaar/gedrag` | **87 geslaagd**, 24,40 s; `gedrag.log` |
| Ahold-replay #4635 | Test `test_replay_4635_met_dividend_en_bufferherstel_tot_rapport`, onderdeel van de gedragstest | Drie providerbeurten: dividendcorrectie, daarna bufferherstel. Twee opgeslagen runs; de laatste geeft **VERKOPEN**, K(q) **27,79945136545033**, vier voorbehouden en een PDF. Herhaling geeft nul verschillen. Afzonderlijke uitvoering ook geslaagd: `ahold-replay.log` |
| PDF lezen | `docker compose run --rm -T --no-deps --entrypoint pdftotext test -layout - - < artifacts/24-analyse-altijd-bruikbaar/gedrag/test_replay_4635_met_dividend_0/ahold-rapport.pdf` | Tekst gecontroleerd op VERKOPEN, €27,80 en alle vier voorbehouden; `ahold-rapport.txt`, `pdftekst.log` |
| Ruff | `uv run --locked --project backend ruff check <gewijzigde Python-bestanden>` | Geslaagd; `ruff.log` |
| Formatteringscontrole | `uv run --locked --project backend ruff format --check <gewijzigde Python-bestanden>` | Geslaagd, 20 bestanden; `format.log` |
| Typen | `cd backend && uv run --locked mypy` | Geen fouten in 212 bestanden; `mypy.log` |
| Importgrenzen | `cd backend && uv run --locked lint-imports` | 15 behouden, 0 gebroken; `importgrenzen.log` |
| Verify-koppeling | `sh scripts/verify-select.sh --check` | Volledige koppeling van 9 scripts; `verify-koppeling.log` |
| Shellsyntaxis | `sh -n scripts/verify-ahold-keten-live.sh` | Geslaagd |
| Diff | `git diff --check` | Geslaagd |

De vijf eerste regressiegevallen faalden vóór de wijzigingen
(`voor-wijziging.log`, exit 1). De vier samengestelde overloopgevallen faalden vóór
hun herstel (`overloop-voor-herstel.log`, exit 1). Ze slagen in de laatste gedragstest.

## Gewijzigde bestanden

- Rekenen: `backend/src/aimm/analytics/api.py`, `returns.py`, `decision.py`.
- Eerste analyse en rapportvertaling: `backend/src/aimm/application/eerste_analyse.py`,
  `eerste_analyse_prompt.py`, `rapport_schema.py`.
- PDF: `backend/src/aimm/report/canvas.py`, `cover.py`, `price_quality.py`, `audit.py`,
  `valuation.py`, `source_check.py`.
- Tests onder `backend/tests/`: `test_analytics.py`, `test_eerste_analyse.py`,
  `test_eerste_analyse_integration.py`, `test_rapport.py`, `test_rekenregels_v4.py`,
  `test_sensitivity.py`, `test_sensitivity_integration.py`, `test_kasbrug.py`.
- Documentatie en proefkoppeling: `project/aimm_mvp.md`, `project/aimm_todo.md`,
  `scripts/verify-ahold-keten-live.sh` en dit verslag.

## Grenzen van het bewijs

De replay gebruikt opgeslagen echte snapshotwaarden en aannames, met een gesimuleerde
provider en opslag. De dividendvloer wordt gecorrigeerd naar €1,20; de gemotiveerde
buffer loopt van €3,5 miljard naar €0,6 miljard. Dit verklaart de replay-uitkomst;
het is geen claim over een nieuwe live-provideruitvoering of het voorbeeldbedrag
€24,84 uit de spec.

De volledige `sh scripts/check.sh`, PostgreSQL-integratiesuite en live-proef zijn in
deze bouwstap niet uitgevoerd, conform de opdracht om volledige runs over te laten.
De gewijzigde integratietests zijn wel meegenomen in Ruff, formattering en mypy.
Het genoemde `project/aimm_development_standards.md` bestaat niet; de door CLAUDE.md
aangewezen codestandaard en modulegrenzen zijn gevolgd.

De spec is ongewijzigd: SHA-256
`6b73fc77745a649400b4ce987d574aeab98599318679a612920d187357a769dd`.
