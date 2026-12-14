# AIMM — Implementatieverslag

Een korte sectie per handmatige release (`merge-deploy`, `finalize-changes`). Taakstatus staat in de
[todo](aimm_todo.md). Eerdere secties: [fase 1](aimm_implementation_report_phase1.md) en
[fase 2 tot en met 2 december 2026](aimm_implementation_report_phase2.md).

## Merge en deploy refactor/pdftekst-tests-weg (3 december 2026)

Vijf PDF-teksttests (13 gevallen) die in geen enkele controle draaiden, zijn weg; laag 1 draait
zonder `pdftotext` en de integratiesuite alleen `-m integration`. Review R1-F1 behield de bronregel
voor dividend na de koersdatum als test zonder PDF-tekst. Laag 1 na de merge met `main`: 16 geslaagd,
0 overgeslagen.

Merge-commit `7311c1d`, `artifacts/release-20261203T201014Z.log`.

DEPLOY GESLAAGD: aimm-dev op 7311c1d.


## Broncontrole na Loop 552 (14 december 2026)

Branch `codex/broncontrole-onderbouwing`, gebouwd boven op het overgenomen werk van
Loop 552. Opdracht en herstel staan in het
[bugfixrapport](../.ai/bugfix/.archive/ontbrekende-invoer-verantwoorden/report.md).
De broncontrole gebruikt een gestructureerde snapshotverwijzing of een bestaande
getoonde documentcel; waarde, eenheid, valuta en bronperiode tellen mee. Het
gecontroleerde citaat en de uitleesrevisie blijven bij de aanname staan. De
leesbare brontekst bepaalt geen toelating. De twee oorspronkelijke regressies,
een verkeerd bedrag/boekjaar en marktpercentages/basispunten zijn vastgelegd.

### Onafhankelijke review, letterlijk

### Review codex/broncontrole-onderbouwing (Codex)

**FAIL** (t/m `0feab727`; scope `f7a5fedb87d1b9c0fb2b0d656e41eb93dc1da1a4..0feab7270913d53876d640a7bc0ab4a99700b576`).

**Bevindingen**

- [supplements.py:43](/opt/dev/aim/aimm-codex-broncontrole-onderbouwing/backend/src/aimm/evidence/supplements.py:43) — **hoog** — De documentroute controleert de gevraagde verslagperiode niet. `_celbewijs` schrijft de doeldatum in `proposal.period`, maar `check_figure` leest die niet. Een pagina met `2024`, `Minderheidsbelangen 12` en de juiste valuta/schaal wordt daardoor ook goedgekeurd voor een tekort over 2025. De snapshotroute vergelijkt evenmin de bronperiode met het doel. Herstel: controleer de bronperiode of balansdatum daadwerkelijk vóór toelating en leg bron- en doelperiode vast. `[ZEKER]`

- [eerste_analyse_prompt.py:98](/opt/dev/aim/aimm-codex-broncontrole-onderbouwing/backend/src/aimm/application/eerste_analyse_prompt.py:98) — **hoog** — Geldige marktpercentages zijn niet als celbewijs aan te leveren. Bij ERP `4,63%` en gevraagde waarde `0.0463` accepteert `shown_number` geen procentteken. Zonder teken levert schaal 1 de waarde `4.63`; schaal `0.01` is uitgesloten. De nieuwe ERP-proef vermijdt dit met de kunstmatige bronnotatie `0,0463`. Herstel: hergebruik de bestaande procent-/basispuntomzetting uit `evidence.market.market_source_value`, gekoppeld aan het werkelijk getoonde brongetal. `[ZEKER]`

**Open vóór merge**

- Integratiebewijs ontbreekt nog.
- Laag 1 is geslaagd volgens het gelezen log `artifacts/broncontrole-laag1.log`.
- De afgesproken live-acceptatie en eigenaarscontrole zijn nog niet aangetoond.

Geen bestanden gewijzigd en geen controles uitgevoerd.

### Verwerking van het oordeel

Beide hoge bevindingen zijn hersteld in `4a78cfb4`; `d299e1d1` bewaakt ook een leeg
marktbronlabel en herstelt een typeconflict in de integratieproef. Er is volgens de
repositoryroute geen tweede review uitgevoerd. Dit is geen nieuw PASS-oordeel.

### Controlebewijs

Alle commando's zijn uitgevoerd vanuit de werkboom in de PromptManager-runner;
Compose via de rootless agent-Engine. De integraties gebruiken alleen `aimm_test`
en de vier werkerdatabases in project `aimm-broncontrole-490`.

| Bronversie | Commando | Uitkomst | Log |
|---|---|---|---|
| `0feab727` | `sh scripts/check.sh main` | exit 0; 561 unitgevallen, frontend, typen en API-typen geslaagd | `artifacts/broncontrole-laag1.log` |
| `4a78cfb4` | `sh scripts/check.sh 0feab727` | exit 0; 438 geselecteerde unitgevallen en overige geselecteerde controles geslaagd | `artifacts/broncontrole-laag1-herstel.log` |
| `d299e1d1` | `sh scripts/check.sh e1a6a5f1` | exit 0; 440 geselecteerde unitgevallen, mypy (268 bestanden), importgrenzen en API-typen geslaagd | `artifacts/broncontrole-laag1-definitief.log` |
| `d299e1d1` | `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider <selectie>` | exit 0; alle 134 gevallen uit de 34 geselecteerde integratiebestanden geslaagd; zes bestaande SQLAlchemy-waarschuwingen | `artifacts/broncontrole-integratie-definitief.log` |
| `e1a6a5f1` | `sh scripts/verify-proefset-live.sh --acceptatie --alleen NN.AS,DGE.LSE` | exit 0; precies de gevraagde twee aandelen, beide met opgeslagen analyse en PDF | `artifacts/broncontrole-ketenproef.log`; `artifacts/verify-proefset-live-20261214T155937Z.log` |

`<selectie>` komt uit `uv run --locked --project backend python -I scripts/relevante-tests.py integratie main`.
Voor Compose is `COMPOSE_PROJECT_NAME=aimm-broncontrole-490` expliciet gezet.
De eerste integratierun gebruikte onbedoeld de geërfde naam `promptmanager` in de
agent-Engine. De nieuw aangemaakte testcontainer, het testvolume en het netwerk
zijn verwijderd; de definitieve run gebruikte de expliciete eigen projectnaam.
Er is niet tegen `aimm-dev` getest.

De automatische worktree-setup meldde een ontbrekende Docker-socket. Het bestaande
`.promptmanager/compose-setup.sh aimm-broncontrole-490` is daarna via de werkende
agent-Engine uitgevoerd, exit 0. De PromptManager-registratie kan nog de eerdere
setupfout tonen; de feitelijke test- en acceptatiestack werkt.

### Beoordeling van de ketenproef

[dekking.md](../artifacts/broncontrole-490/proefset/2026-12-14/dekking.md) bevat NN.AS en DGE.LSE,
geen andere aandelen. Beide rapporten tonen GEEN OORDEEL. NN is een verzekeraar
buiten de modelvorm en mist onder andere ERP en risicovrije rente. DGE mist vijf
verplichte posten en heeft een verouderde opening. De agent motiveert open posten;
AIMM meldt waarom onbruikbare aanvullingen niet meetellen en wat het gevolg is.

Dit bewijst uitvoering en verantwoording, geen bruikbaar prijsoordeel. De
gecontroleerde vaste proef bewijst de geldige aanvulling van € 12.000. Een vrij
berekende schatting zonder één verifieerbaar brongetal en een overname uit een
ander boekjaar tellen in deze versie niet mee. De inhoudelijke betekenis van een
gekozen regellabel of proxy blijft een oordeel van de analyseagent.

De ketenproef draaide op `e1a6a5f1`. De latere codewijziging bewaakt uitsluitend
het lege marktbronlabel; daarnaast veranderden schema-opbouw (dezelfde bestaande
schaal- en omzettingskeuzes) en testtypen. Die wijzigingen zijn met de definitieve
unit- en integratiecontroles getoetst; de ketenproef is niet opnieuw gestart.

Bij afronding van de bouw bereikte de browser het ontgrendelscherm van de
acceptatieomgeving; er is geen visuele eigenaarsacceptatie geclaimd. Erwin gaf
daarna met `/merge-deploy` opdracht tot samenvoegen en uitrollen.


## Merge en deploy broncontrole (14 december 2026)

Merge-commit `5480ec93`, gepusht naar `main`. Release geslaagd om 17.31 uur
Nederlandse tijd; log `artifacts/release-20261214T163041Z.log`.

DEPLOY GESLAAGD: aimm-dev op 5480ec93.

Alle containers zijn gezond; de readinesscontrole geeft HTTP 200. Vooraf is
back-up `/srv/aimm-backups/aimm-20261214T163053Z-manual.dump` gemaakt.
De bouw- en proeflogs zijn vóór opruiming bewaard in `artifacts/broncontrole-490/`;
de logpaden in de bovenstaande bewijstabel verwijzen oorspronkelijk naar de werkboom.
De opdracht is al gearchiveerd. De beperkingen van de broncontrole blijven zoals
hierboven beschreven.
