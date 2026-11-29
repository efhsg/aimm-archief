# Uitvoering aanbevelingsopdracht

Gebouwd: een achtergrondopdracht na een nieuwe analyse (201), handmatig opnieuw
te starten met 202. Application bewaart de laatste opdracht; Equity Intelligence
bewaart het advies. Alleen de laatst gestarte opdracht kan haar advies schrijven.
De migratie 0030 voegt opslag toe zonder bestaande aanbevelingen te herschrijven.

## Resultaat per eis

| Eis | Waarom de eis nu geldt | Bewijs |
|---|---|---|
| 1 — Start, status en eigenaar | De bestaande analyseroute start alleen bij 201. De handmatige route controleert aandeel en run vóór het starten. Advies, citaten en gereed-status worden onder hetzelfde opdrachtslot opgeslagen. | `test_nieuwe_analyse_via_http` toetst automatisch starten en geen herstart bij 200. `test_api_202_404_en_rapport_na_mislukte_herpoging` toetst 202, 401 en 404 zonder opdracht bij een ander aandeel. `test_ingehaald_tijdens_beurt_schrijft_geen_advies` toetst de laatste schrijver. |
| 2 — Actualiteit op P | P komt uit de opgeslagen run. Bij ontbrekende actualiteit gebruikt de worker de bestaande zoekrun op P, extraheert nieuwe documenten en toetst opnieuw. Blijvende veroudering schrijft alleen een foutstatus met reden. | `test_veroudering_zoekt_en_toetst_opnieuw`, de faalgevallen in `test_mislukt_met_reden_en_zonder_advies` en ketenstap `actualiteit`. |
| 3 — Invoer | De beurt krijgt opgeslagen koersdatum en modeluitkomsten, plus passages met document-ID, positie en extractierevisie. Evidence beperkt de passages tot verwachte perioden in het venster, nieuwste eerst, maximaal 300.000 tekens. | `test_prompt_bevat_opgeslagen_model_en_passages`, `test_passages_nieuwste_eerst_alleen_verwacht_en_maximaal_300000_tekens` en de echte Ahold-beurt. |
| 4 — Uitvoer | De bestaande read-only CLI-startroute levert één JSON-beurt zonder tools. AIMM schrijft de auteur van de providerbeurt. Vier oordelen, volgdatum en numerieke drempel, volledige aannames en voorwaardelijke afwijking staan in het uitvoercontract. | `test_geslaagde_provider_auteur_citaten_en_status`, `test_numerieke_volgdrempel_blijft_leesbaar_bij_opslag` en de echte provideruitvoer. |
| 5 — Geldigheid en citaten | CLI en worker gebruiken dezelfde invoercontrole en `aanbeveling_vastleggen`. Alle bronregels, koppen, volgdatum, afwijking, nieuwste periode en q-toets worden vóór opslag gecontroleerd. Citaten moeten overeenkomen met de gebruikte tekst en revisie; fouten draaien de adviestransactie terug. | Normaal- en faalgevallen in `test_aanbevelingsopdracht.py`; API/CLI-integratie; bestaande R2-bronweigeringen; vergelijking van een echt Q3-aannamecitaat in de keten. |
| 6 — Analyse | De kaart toont opstellen/herhalen, starttijd en foutreden. Polls worden na mutaties vernieuwd zodat een ouder antwoord geen nieuwe opdrachtstatus terugzet. Oude tekstaannames en nieuwe gestructureerde aannames blijven leesbaar. | De echte Chromium-proef toetst starttijd, foutreden, beide aannameformaten en 375 px zonder horizontale paginascroll. Typen, lint en invoerbehoud slagen. |
| 7 — Rapport | Het rapport blijft de nieuwste opgeslagen aanbeveling lezen. Een mislukte herpoging schrijft geen nieuw advies en verdringt het bestaande advies dus niet. De bestaande terugval blijft aanwezig. Historische rapport- en back-upproeven vullen oude adviezen vooraf. | API-integratie bewijst hetzelfde advies en dezelfde PDF na mislukking. De browserproef toetst opnieuw PDF 200 na de handmatige herpoging; R2 en de terugvalproeven slagen. |

## Uitgevoerde controles

De productcode is gecontroleerd op `b52b2586e8265fbae79b78ba9af5acccbd3ff8ec`.
Alle onderstaande commando's eindigden met exitstatus 0.

| Commando | Uitkomst | Log onder `artifacts/` |
|---|---|---|
| `sh scripts/check.sh` | 752 eenheidstests; formattering, lint, mypy, importgrenzen, frontendtypen/lint en API-typendrift geslaagd | `aanbeveling-check.log` |
| `uv run --locked pytest tests/test_aanbevelingsopdracht.py -q` vanuit `backend` | 34 gerichte tests geslaagd; inbegrepen in laag 1 | `aanbeveling-gericht.log` |
| Gerichte PostgreSQL-opdracht hieronder | 32 tests geslaagd | `aanbeveling-integratie-eind.log` |
| `sh scripts/verify-test-databases.sh` | Database-afbakening en terugvalproeven geslaagd | `verify-test-databases-20261129T211909Z.log` |
| `sh scripts/verify-f2.6.sh` | Leveranciers- en historische bronproeven geslaagd | `verify-f2.6-20261129T211909Z.log` |
| `sh scripts/verify-invoerbehoud.sh` | Chromium-invoerbehoud geslaagd | `verify-invoerbehoud-20261129T213717Z.log` |
| `sh scripts/verify-backup.sh` | Back-up/herstel, inclusief historisch advies en beslissing, geslaagd | `verify-backup-20261129T213717Z.log` |
| `PROMPTMANAGER_TASK_PATH=.ai/features/aanbeveling-opdracht sh scripts/verify-ahold-keten-live.sh --acceptatie` | Alle geselecteerde ketenstappen geslaagd, inclusief `aanbeveling`, `advies`, `usdadvies`, `r2advies`, `tekstruimte` en `voorpagina` | `verify-ahold-keten-live-20261129T213717Z.log` |
| `docker compose run --rm -T --no-deps e2e node --input-type=module - <security_id> <run_id> < artifacts/aanbeveling-browser.mjs` | Echte API/browserketen, zonder nagebootste antwoorden; voortgang, foutreden, behoud en oude tekst gecontroleerd | `aanbeveling-browser.log` |
| `sh scripts/verify-select.sh --check`, `git diff --check` en shellsyntaxcontroles | Koppelingen en syntax geldig | Uitvoer in het runspoor |

De gerichte PostgreSQL-opdracht was:

```sh
docker compose run --build --rm test uv run --locked pytest \
  tests/test_aanbevelingsopdracht_integration.py \
  tests/test_nieuwe_analyse_integration.py \
  tests/test_runopslag_integration.py \
  tests/test_onderbouwing_integration.py \
  tests/test_rapport_integration.py -q
```

## Zwaarste praktijkproef

Ahold-run `9f8f16c0-d407-4b35-9066-199c784fd736` heeft snapshotpeildatum
28 november 2026. De opdracht werd **gereed in 28 seconden**, met auteur
`AIMM · claude claude-sonnet-5-5 · 2026-11-29`.
De broncontrole omvat het echte [Q3-bericht van 2026](https://media.aholddelhaize.com/media/voehurnq/ahold-delhaize-q3-2026-interim-report.pdf).
Van een dragende aanname zijn tekst, pagina 2 en extractierevisie
`c3592280-e853-4497-9358-4ff386676eb3` vergeleken met de gebruikte passage.
PDF-pagina 1 bevat `ADVIES · O` en alle vier opgeslagen onderbouwingskoppen.

De daaropvolgende browserproef startte handmatig een herpoging in de API zonder
AI-login. De kaart toonde ‘Wordt opgesteld’ met lokale starttijd, daarna ‘mislukt’
met de concrete loginreden. Het eerdere advies bleef identiek, gestructureerde
aannames bleven zichtbaar en de rapportaanvraag gaf 200. Ook een vooraf gevuld
advies met oude tekstaannames was in Analyse leesbaar. Voor de eerste GET na de
POST gebruikte de proef één seconde netwerklatentie, zonder responsinhoud te
vervangen. De proef leest paginatekst en gebruikt geen screenshots.

## Aandachtspunten

- De zoekprovider kan een gevraagd bericht weglaten: één eerdere zoekbeurt miste Q3.
  De opdracht weigert bij blijvende ontbrekende actualiteit een advies op te slaan.
- Het in de rol genoemde `project/aimm_development_standards.md` bestaat niet in
  deze bronversie. De aanwezige `.claude/rules/coding-standards.md`, projectconfiguratie
  en het Securities-patroon zijn gevolgd.
- De spec is ongewijzigd; SHA-256 blijft
  `38ce00dff2f18d80c45901cc53d5715516cd9e0c0bca1cde4a7fb5deda21e68c`.

## Gewijzigde bestanden

- `.ai/features/aanbeveling-opdracht/implementation/report.md`
- `ARCHITECTURE.md`
- `backend/migrations/versions/0030_aanbevelingsopdrachten.py`
- `backend/src/aimm/application/aanbeveling_contracts.py`
- `backend/src/aimm/application/aanbeveling_invoer.py`
- `backend/src/aimm/application/aanbeveling_prompt.py`
- `backend/src/aimm/application/aanbeveling_validatie.py`
- `backend/src/aimm/application/aanbevelingsopdracht.py`
- `backend/src/aimm/application/adapters/aanbevelingen.py`
- `backend/src/aimm/application/analysis_decisions.py`
- `backend/src/aimm/application/analysis_read.py`
- `backend/src/aimm/application/bootstrap.py`
- `backend/src/aimm/application/cli.py`
- `backend/src/aimm/application/http.py`
- `backend/src/aimm/application/use_cases.py`
- `backend/src/aimm/equity_intelligence/adapters/postgres.py`
- `backend/src/aimm/equity_intelligence/api.py`
- `backend/src/aimm/equity_intelligence/contracts.py`
- `backend/src/aimm/evidence/actualiteit.py`
- `backend/src/aimm/evidence/adapters/claude.py`
- `backend/src/aimm/evidence/adapters/codex.py`
- `backend/src/aimm/evidence/api.py`
- `backend/src/aimm/evidence/contracts.py`
- `backend/tests/conftest.py`
- `backend/tests/legacy_advies_fixture.py`
- `backend/tests/test_aanbevelingsopdracht.py`
- `backend/tests/test_aanbevelingsopdracht_integration.py`
- `backend/tests/test_nieuwe_analyse_integration.py`
- `backend/tests/test_onderbouwing_integration.py`
- `backend/tests/test_rapport_integration.py`
- `backend/tests/test_runopslag_integration.py`
- `frontend/src/components/security-analyses.tsx`
- `frontend/src/generated/api.ts`
- `frontend/src/generated/openapi.json`
- `frontend/src/lib/api-client.ts`
- `project/aimm_todo.md`
- `scripts/aanbeveling-live-proef.py`
- `scripts/aanbeveling-proef.py`
- `scripts/verify-ahold-keten-live.sh`
- `scripts/verify-backup.sh`
