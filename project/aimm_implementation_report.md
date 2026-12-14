# AIMM — Implementatieverslag

Een korte sectie per handmatige release (`merge-deploy`, `finalize-changes`). Taakstatus staat in de
[todo](aimm_todo.md). Eerdere secties: [fase 1](aimm_implementation_report_phase1.md) en
[fase 2 tot en met 2 december 2026](aimm_implementation_report_phase2.md).

## Merge en deploy codex/beleggingen-en-leases (14 december 2026)

Onbekende SEC-beleggingen blijven open; aparte leases tellen één keer mee in de bruto schuld. Review OpenAI GPT-6:
FAIL op `fd1c34b7`, hersteld in `d7c58045` en `15b8e28f`. Na de deploy startte geen cijferrun en geen AI-proces.

Merge-commit `7e794112`, `artifacts/release-20261214T221353Z.log`.

DEPLOY GESLAAGD: aimm-dev op 7e794112.

## Merge en deploy chore/live-proeven-weg (14 december 2026)

Ketenproef en live-proeven zijn weg; de acceptatiehook start met testdata en weigert `aimm-dev`. Na de deploy
startte geen cijferrun en geen AI-proces.

Merge-commit `83de2840`, `artifacts/release-20261214T215639Z.log`.

DEPLOY GESLAAGD: aimm-dev op 83de2840.

## Finalize chore/live-proeven-weg (14 december 2026)

Ketenproef en alle live-proeven zijn weg (specs ketenproef-verwijderen en live-proeven-verwijderen); de
acceptatiehook start altijd met testdata en weigert `aimm-dev`. Review anthropic/claude-opus-5-5: PASS t/m
`4c5c57a3`; triage in [het verslag](../.ai/features/.archive/live-proeven-verwijderen/implementation/report.md), herstel `76e0531b`.

| Controle op `a6521918` | Exit | Log |
|---|---|---|
| `sh scripts/check.sh` (op `76e0531b`; daarna alleen documentatie) | 0 | `artifacts/triage-check.out` (worktree) |
| `sh scripts/verify-acceptance-start.sh` (op `76e0531b`) | 0 | `artifacts/verify-acceptance-start-20261214T213119Z.log` (worktree) |
| `sh scripts/verify-compose-setup.sh` | 0 | `artifacts/verify-compose-setup-20261214T213535Z.log` (worktree) |
| `docker compose run --build --rm test` (project `aimm-live-weg-test`) | 0, 138 geslaagd | `artifacts/finalize-test.log` (worktree) |

Open na de merge: de zin over scripts en hooklogs uit PromptManager-templates 294 en 316 (MCP);
`docs/techdoc/worktree-details.md:86` in PromptManager noemt nog proefdata.

## Merge en deploy triage van run 552 (14 december 2026)

De gevolgregel noemt de eigenvermogenskosten alleen nog bij hun zeven invoerbegrippen (`KOSTENINVOER`).
De branch volgde eerst `main`, dat de code van run 552 al had overgenomen. Controles op `661f9c93`:
`check.sh` exit 0 en de integratietests exit 0 (138 geslaagd). Triage:
[verslag](../.ai/bugfix/.archive/ontbrekende-invoer-verantwoorden/report.md#triage-code-review-na-archivering).

Merge-commit `98caada1`, `artifacts/release-20261214T205619Z.log`.

DEPLOY GESLAAGD: aimm-dev op 98caada1.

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


## Schatting uit bestaande bron (14 december 2026)

De [Diageo-reparatie](../.ai/bugfix/.archive/schatting-uit-bestaande-bron/report.md) laat de
agent een bestaande snapshotwaarde uit een ander jaar gemotiveerd overnemen als
schatting. Bronwaarde, eenheid en valuta blijven gecontroleerd; bron en doel blijven
apart opgeslagen. De bestaande analyseverantwoording en rapportnoten tonen beide
datums en de motivering. Er is geen extra controlelaag of bronophaling toegevoegd.
Dit dekt de exacte overname; vrije berekeningen met meerdere bronnen blijven buiten scope.

### Uitvoeringsbewijs

Broncommit `cfc5b8d8`, vanuit de eigen werkboom in de PromptManager-runner:

| Controle | Uitkomst | Log |
|---|---|---|
| `sh scripts/check.sh main` | exit 0; 439 unitgevallen, formattering, lint, mypy (268 bestanden), importgrenzen en API-typen geslaagd | `artifacts/diageo-laag1-definitief.log` |
| `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider <selectie>` | exit 0; 130 geslaagd, zes bestaande SQLAlchemy-waarschuwingen | `artifacts/diageo-integratie.log` |
| Acht gerichte brongevallen in `tests/test_eerste_analyse.py` | exit 0 | `artifacts/diageo-na.log` |

`<selectie>` komt uit `uv run --quiet --locked --project backend python -I scripts/relevante-tests.py integratie main`;
hetzelfde resultaat als `sh scripts/verify-select.sh main`. Compose gebruikt expliciet
`COMPOSE_PROJECT_NAME=aimm-schatting-491`, alleen eigen testdatabases. De automatische
setup miste de Engine-socket; `.promptmanager/compose-setup.sh aimm-schatting-491`
is daarna via de runner geslaagd. Er is niet tegen `aimm-dev` getest.

Het primaire jaarverslag bevestigt USD 2.088 miljoen per 30 juni 2025 (p. 150).
De vaste proef neemt die waarde gemotiveerd over voor 30 juni 2026; een afwijkend
getal faalt. Het rapport is tevens als PDF gemaakt uit die proef. `pdftotext` (exit 0)
toont in de volledige noot de schatting, beide datums en EABL-onzekerheid:
`artifacts/diageo-schatting.pdf`, `artifacts/diageo-schatting.txt`,
`artifacts/diageo-rapportnoot.txt`. De overige proefcijfers zijn synthetisch; er is
geen volledige live Diageo-analyse herhaald en geen bruikbaar live oordeel geclaimd.
De aanvankelijke proef had foutieve synthetische balans- en omzetdatums; die zijn
vóór het definitieve bewijs gecorrigeerd. De eerste laag 1 vond twee lintmeldingen;
beide zijn hersteld vóór de geslaagde definitieve run.

### Onafhankelijke review, letterlijk

### Review codex/schatting-bronovername (Codex/GPT-6)

**PASS** (t/m `cfc5b8d8`; scope `1e764f079b4752ce29cde55b812268bb1ad86bf6..cfc5b8d8464dfe2517a750d67cf6778afe3150db`).

Geen bevindingen. De bestaande broncontrole blijft het brongetal, de eenheid en valuta toetsen. De overname naar een andere doelperiode blijft een aanname; bronperiode, doelperiode en motivering worden opgeslagen en via dezelfde verantwoording in analyse en rapport getoond.

Controlebewijs gelezen: laag 1 geslaagd met 439 unitgevallen; 130 integratiegevallen geslaagd, zes bestaande waarschuwingen. De rapportnoot bevat de exacte USD-waarde, beide datums en de EABL-kanttekening. Geen controles uitgevoerd of bestanden gewijzigd.

**Open vóór merge**

- Eigenaarsacceptatie en opdracht `/merge-deploy`.
- Er is geen nieuwe live Diageo-analyse uitgevoerd; het bewijs betreft de vaste regressieproef met gecontroleerde Diageo-bronstand en overige synthetische rapportinvoer.


## Merge en deploy bronovername (14 december 2026)

Merge-commit `c0aa032c`, gepusht naar `main`. Release geslaagd om 17.50 uur
Nederlandse tijd; log `artifacts/release-20261214T164953Z.log` (exit 0).

DEPLOY GESLAAGD: aimm-dev op c0aa032c.

Alle containers gezond; readiness HTTP 200. Vooraf is back-up
`/srv/aimm-backups/aimm-20261214T165006Z-manual.dump` gemaakt. De eigenaar gaf
met `/merge-deploy codex/schatting-bronovername` opdracht tot samenvoegen en uitrollen.
De bugfixopdracht is gearchiveerd. De bovenstaande bouwlogs en proef-PDF zijn vóór
opruiming bewaard in `artifacts/schatting-491/`; de oorspronkelijke logpaden verwijzen
naar de bouwwerkboom. De proef blijft een vaste regressie met overige synthetische
cijfers; de release betekent geen nieuwe live Diageo-analyse.

## Beleggingen en leases (14 december 2026)

[Opdracht](../.ai/bugfix/.archive/beleggingen-en-leases/report.md). SEC geeft bij een ontbrekende beleggingstag geen waarneming. De bestaande bronvolgorde blijft gelden. Normalisatieversie 8 telt positieve leases mee als het positieve EODHD-totaal exact de som van beide leningdelen is. De vindplaats bevat die bedragen. Geen wijziging van bestaande snapshots of de rekenkern.

### Onafhankelijke review en herstel

### Review codex/beleggingen-en-leases (OpenAI GPT-6)

**FAIL** (t/m `fd1c34b7`, scope `1e46b8350d1ab2abbe65de6b9d1f580616a3dd72..fd1c34b73da7960c09cea42ffd0c53a651a29531`).

**Bevindingen**

- [normalization.py:392](../backend/src/aimm/evidence/normalization.py#L392) — Hoog `[ZEKER]`. Bij een EODHD-totaal van 0, twee leningdelen van 0 en leases van 7 maakt `_amount` van het totaal 7. Zo accepteert de bestaande volledigheidscontrole een schuld gebaseerd op onbevestigde leveranciersnullen. Dat strijdt met [D2 en de geldigheidsregel](aimm_canonical_validatie.md#L643). Beperk de bijtelling tot een positief totaal en neem dit geval mee in de bestaande test.

**Open vóór merge**

- De bouwer verzamelt het bewijs van laag 1, de geselecteerde integratietests en de volledige proefset. Ik heb geen controles gedraaid of bestanden gewijzigd.

### Controle na herstel

- `d7c58045` herstelt de bevinding met de test voor een nul. `15b8e28f` geeft de bestaande volledige SEC-integratieproef de expliciete nul die zij verwacht.
- `sh scripts/check.sh main` exit 0, 659 unittests, `artifacts/lease-complete-check.log`. De door `sh scripts/verify-select.sh main` gekozen Compose-integratietests in een afzonderlijk project met dynamische databasepoort, exit 0, 136 geslaagd, `artifacts/lease-final-integration.log`. Gedraaid in een export van d7c58045 met de aangepaste fixture, via cmp gelijk aan de test in 15b8e28f.
- `sh scripts/verify-proefset-live.sh` op d7c58045, exit 1 na exit 137 van de proef met 15 eindstanden, `artifacts/lease-final-live.log`. Twee herhalingen voor de overige twee aandelen stuitten op verbindingsfouten. Daarna `docker compose exec -T api python -` met scripts/proefset-proef.py, de proefset, O.US,JPM.US, 2026-12-14, d7c58045 en parallellisme 2 in aimm-lease-342. Exit 0, beide rapporten gereed, `artifacts/lease-rest3-live.log`. Totaal 17 eindstanden, 16 snapshots, 15 analyses, 12 PDF’s. Uitval bij Siemens (register), Alphabet (aandelenverwijzing), Apple en Rivian (advies) en Starbucks (grafiek).
- Herberekening van 16 dossiers uit de eerdere audit met dezelfde aannames, exit 0, `artifacts/lease-before-replay.log` en `artifacts/lease-final-replay.log`. Nvidia 51.951 miljoen USD beleggingen. Realty Income 31.964,157 miljoen USD schuld inclusief 575,281 miljoen USD leases. Bij Realty Income en Lululemon volstaan de oude aannames niet meer. In de verse proef motiveren beide agents de schatting in het rapport. Het nieuwe advies volgt uit nieuwe aannames.

## AI-beurten op afroep en gemeten (14 december 2026)

[Opdracht en bewijs](../.ai/bugfix/.archive/ai-beurten-op-afroep-en-gemeten/report.md). Een release start
geen `aimm cijfers bijwerken` meer en noemt alleen het aantal verouderde documenten. Activiteit toont
dat aantal; een mislukt document blokkeert de volgende niet. Elke AI-beurt legt haar verbruik vast in
`evidence.ai_turns` (migratie 0052); `aimm verbruik` toont het per dag, soort en provider.

- Review: specreview 557 (Codex), 2 bevindingen, nagebouwd in `a0721b37`. Geen aparte codereview.
- Laag 1 exit 0, 839 unit-tests, `artifacts/check-ai-beurten.log`. Integratietests in project
  `aimm-ai-beurten` exit 0, 140 geslaagd, `artifacts/integratie-ai-beurten.log`. `verify-release.sh` en
  `verify-f2.6.sh` exit 0 (logs in het rapport).

### Merge en deploy

- Merge-commit `8240d0a1`; release-log `artifacts/release-20261214T224911Z.log`, deploylog
  `artifacts/deploy-20261214T224920Z.log`: `DEPLOY GESLAAGD: aimm-dev op 8240d0a1`, migratie 0052.
- Deze release draaide nog het oude `release.sh` uit `main` van vóór de merge en startte daarom
  eenmalig `aimm cijfers bijwerken`. Er waren 0 verouderde documenten: er begon geen beurt. Daarna
  bleef `evidence.figure_runs` op 292 rijen (laatste 13 december 23:00 UTC), `evidence.ai_turns`
  leeg, en draaide geen `codex`- of `claude -p`-proces in `aimm-dev` of op de host.
- In `aimm-dev`: `aimm cijfers verouderd` gaf `Verouderde documenten: 0; …`; `aimm verbruik`, exit 0,
  gaf `Geen AI-beurten vastgelegd`. Het `release.sh` op `main` start `cijfers bijwerken` niet meer.

