# Evaluatie fase 2 — Codekwaliteit en refactoring

Onderdeel 3 van de [opdracht](../../opdrachten/evaluatie-fase-2.md).

- **Getoetste versie:** `main` op `1a1c6841392bfa7278e5c16251c7a43c699cb76d`, werkboom schoon
  (`git status --short` leeg). Afwijking: `origin/main` staat op `12ac8f9`; het verschil is
  alleen Markdown (`project/aimm_todo.md`, `project/opdrachten/evaluatie-fase-2.md`), de code
  is gelijk.
- **Beoordelaar:** Claude Code (Anthropic, Claude Opus 5.5), 13 november 2026.
- **Methode:** alleen statisch (`wc`, `grep`, `git log`, `git diff`, lezen). Geen tests,
  verify-scripts of controles gedraaid; niets tegen `aimm-dev`.
- **Hergebruikt:** de moduleverslagen in [`project/onderhoud/`](../../onderhoud/) (bronversie
  `733acf1`). Nieuw beoordeeld: de importknop (run 132, merge `b6b5cc3`; `git diff 733acf1
  1a1c684` raakt 33 niet-Markdownbestanden) en wat de moduleverslagen niet behandelen:
  omvang, opbouw, duplicatie en leesbaarheid.

## Conclusie

De grenzen houden: geen SQL buiten het eigen schema, import-linter-contracten in
`backend/pyproject.toml:77-160`, elke `noqa` met reden. Securities, Backups en Equity
Intelligence zijn klein en overzichtelijk. Het onderhoud zit in twee grote bestanden van
Application en Evidence, in herhaalde foutvertaling, en in één API-antwoord van de importknop
dat de frontend laat raden. De releasescripts zijn het meest gewijzigde stuk code.

Twee voorbehouden bij "past in de refactorloop":

- De [refactorloop](../../../.ai/features/.archive/99-refactor-loop/spec.md) is nog een ontwerp, niet
  gebouwd. Zo'n kandidaat kan nu ook als gewone loopspec voor die ene module.
- Volgens die spec volstaat "stijlvoorkeur of bestandsgrootte" niet als
  vereenvoudigingsvoorstel. Een bestand opsplitsen is daarom een eigen opdracht.

## Omvang

| Deel | Regels | Grootste bestanden |
|---|---|---|
| Backend `src/aimm` | 15.103 | `application/http.py` 2.238, `evidence/api.py` 2.064, `evidence/adapters/postgres.py` 1.634, `evidence/contracts.py` 1.370, `evidence/completeness.py` 1.158, `application/use_cases.py` 1.126 |
| waarvan Evidence | 8.775 (58 %) | |
| Securities / Backups / Equity Intelligence | 716 / 180 / 749 | geen bestand boven 310 |
| Backendtests | 11.576 | |
| Frontend `src` (zonder `generated/`) | 5.115 | `lib/api-client.ts` 1.145, `security-documents.tsx` 549, `security-confirmation.tsx` 457, `security-notes.tsx` 446 |
| `scripts/` | 5.546 | `verify-release.sh` 509, `verify-backup.sh` 495, `verify-f2.9-live.sh` 488, `verify-1b.sh` 473 |

## Bevindingen

Soort: **refactorloop** (één module tegen haar spec), **opdracht** (eigen spec),
**todo-regel** (bij de volgende wijziging) of **besluit** (Erwin kiest).

| ID | Vindplaats | Wat | Gevolg voor Erwin | Voorstel | Soort | Prioriteit |
|---|---|---|---|---|---|---|
| CQ-01 | `backend/src/aimm/application/http.py:170-860` (schema's), `:861-1099` (toegang, app, fouten), `:1100-2238` (15 routers) | Eén bestand bevat alle transportschema's en alle routes van vier modules. Per route is het netjes, maar het geheel is 2.238 regels. | Elke feature raakt dit bestand. Agents lezen veel context; mergeconflicten tussen lussen worden waarschijnlijker. | Splits in een pakket `application/http/` met per domein schema's en router (securities, evidence-import, documenten, bevestiging, notities, back-ups). Gedrag en OpenAPI blijven gelijk: de driftcontrole van `api-types.sh` bewijst dat. Na CQ-02. | opdracht | middel; vóór fase 3 nieuwe routes toevoegt |
| CQ-02 | `application/http.py`: 26 keer `except SecurityNotFoundError` → `404 "Effect niet gevonden"` (bijvoorbeeld `:1359`, `:1376`, `:1400`, `:1573`); handlers op `:1075-1098` | Dezelfde foutvertaling staat in bijna elke route. | Ruim 50 regels herhaling. Een nieuwe route kan de vertaling vergeten; dan wordt het een 500. | Eén `exception_handler` voor `SecurityNotFoundError` in `_add_error_handlers`, met dezelfde status en `detail`. De `responses`-declaraties voor OpenAPI blijven. Overweeg hetzelfde voor `ListingNotFoundError` en `MissingProviderIdentifierError`. | refactorloop (Application) | middel |
| CQ-03 | `backend/src/aimm/evidence/api.py`: import en rapportages `:484-680`, `:1781-2064`; documenten `:1004-1233`, `:1256-1360`, `:1682-1742`; kalender `:682-759`, `:1743-1780`; bevestiging en snapshots `:760-972`, `:1363-1680`; opslagprotocol `:251-453` | Eén publieke klasse `Evidence` met vijf deelgebieden. ARCHITECTURE besteedt er 150 regels aan (`ARCHITECTURE.md:180-327`). | Wie aan documenten werkt, leest ook import en bevestiging. Lussen raken hetzelfde bestand; `verify-select.sh` selecteert bij elke wijziging `verify-f2.6`. | Splits binnen de module in bestanden per deelgebied. `api.py` blijft de publieke ingang, zodat de importgrenzen gelijk blijven. Een echte modulesplitsing (bijvoorbeeld Documents los van Evidence) is een later besluit; nu YAGNI. | opdracht (splitsen); besluit (modulesplitsing, later) | middel |
| CQ-04 | `application/http.py:1363-1386` geeft alleen `result.status` terug; `use_cases.py:306-339` en `evidence/contracts.py:201-205` kennen `ImportResult.record` met de uitkomst; `frontend/src/components/company-data.tsx:131-137` | Importknop (run 132). De EODHD-route laat de uitkomst (`published`, `unchanged`, `failed`) weg. De frontend reconstrueert "actueel", "geslaagd" of "mislukt" door ID's van vóór en na de import te vergelijken. De ESEF-route (`http.py:1389-1415`) geeft wel uitkomsten. | De schermmelding hangt af van een afleiding in de UI. Een gelijktijdige import of leesfout kan een verkeerde melding geven. Twee routes van dezelfde knop werken verschillend. | Geef de uitkomst van het record additief mee in het antwoord; laat de frontend die tonen en de vergelijking schrappen. Neem CQ-06 mee. | opdracht (klein; Application en frontend) | middel |
| CQ-05 | `company-data.tsx:105-163` (`run`, met geneste ternaries op `:126-129` en `:136-137`); 55 regels langer dan 120 tekens in `frontend/src/components/` (13 in `security-create.tsx`, 11 in `security-confirmation.tsx`) | De backend heeft `ruff format` met regellengte 100 (`backend/pyproject.toml:33`). De frontend heeft geen formatter: `scripts/check.sh:26-31` draait alleen `tsc` en `eslint`. | Dichte regels in de nieuwste componenten zijn lastig te reviewen voor Erwin en voor de reviewer van de lus. | Kies: (a) Prettier in `check.sh`, met één eenmalige formatteercommit; of (b) geen formatter, en de uitkomstlogica van `run` naar een pure functie bij CQ-04. Aanbeveling: (b); (a) alleen als dichte code terugkomt. | besluit | laag |
| CQ-06 | `frontend/src/lib/api-client.ts:495` (`getCompanyData`) en `:1077` (`getImportAvailability`); `company-data.tsx:50-52` | Beide functies halen tegelijk `GET /company-data` op; de ene gebruikt `datasets`, de andere `import_available`. | Twee requests per laad- en herleesbeurt waar één volstaat. | Eén functie die beide velden teruggeeft. | todo-regel (of mee in CQ-04) | laag |
| CQ-07 | `api-client.ts:171-500` (inline `typeof`-ketens, bijvoorbeeld `parseSecurity` `:171-194`) tegenover `:697-720` (`pick`, `text`, `list`, `record`) | Ongeveer 45 handgeschreven parsers in twee stijlen. | Twee manieren om hetzelfde te doen. Een nieuwe parser kopieert de stijl van zijn buurman. | Zet een parser bij de volgende wijziging om naar de helpers. Geen generator of schemabibliotheek (YAGNI). | todo-regel | laag |
| CQ-08 | `evidence/completeness.py:111` (`expand`), `evidence/contracts.py:298` (`ReportingPeriod.weeks`), `:440` (`blocked_calculations`) | Alleen gebruikt in `backend/tests/test_evidence_volledigheid.py`, niet in productiecode. Het veld `blocked_calculation` per begrip wordt wel gebruikt (`adapters/postgres.py:422`). | Code die gedrag lijkt te dragen, maar alleen tests bedient. | Verplaats naar de test of verwijder; de test toetst dan `_expand` of het resultaat. | refactorloop (Evidence) | laag |
| CQ-09 | `evidence/api.py:1747-1753` (`record_fiscal_period`, CLI) tegenover `:1755-1779` (`confirm_fiscal_year`, UI van de importknop); regel "hetzelfde label vervangt" op `:688` | Twee schrijfpaden voor de boekjaarkalender. Via de CLI vervangt hetzelfde label een bestaand boekjaar; de UI vervangt nooit en eist een voorstel. | Een boekjaar dat in de UI is bevestigd, kan via de CLI stil worden vervangen. Of dat bedoeld is, staat niet in de gelezen bronnen. [TE VERIFIËREN] | Laat de volgende Evidence-ronde beide schrijfpaden vergelijken met de spec van `f2-6-importknop` en de kalenderspec. | refactorloop (Evidence, scan) | laag |
| CQ-10 | `scripts/release.sh` 354, `deploy.sh` 282, `verify-release.sh` 509, `verify-deploy.sh` 352 regels; `git log --since=2026-10-01` op `release.sh` en `deploy.sh`: 13 commits, waarvan 8 `FIX:` (laatst runs 133 en 134) | De release- en deploytooling is samen bijna 1.500 regels en het meest gewijzigde deel. Elke herstelronde voegt controles toe aan `verify-release.sh` (+226 regels sinds `733acf1`). | Elke nieuwe fout hier kost een lusronde en maakt de proef groter. Dat staat haaks op KISS voor één ontwikkelaar. | Besluit: geen nieuwe controles in release en deploy zonder concrete fout op `main`. Bij de volgende fout eerst een vereenvoudiging overwegen, niet een extra controle. | besluit | middel |
| CQ-11 | 14 componenten met samen 34 aanroepen van `isUnauthorized(`, elk met een eigen `AbortController`-laadpatroon (bijvoorbeeld `security-notes.tsx`, `company-data.tsx:56-72`) | Herhaald laad- en foutpatroon, maar elk kort en leesbaar. | Weinig; een nieuwe component kopieert het patroon. | Geen actie nu. Een kleine hook pas als fase 3 meerdere nieuwe schermen toevoegt. | geen actie | laag |

## Open punten uit de moduleverslagen

Niet opnieuw beoordeeld. Ze blijven de invoer van een refactorronde per module, met hun
triggers en todo-regels:

- **Securities:** SEC-2026-03 tot en met -07 ([verslag](../../onderhoud/securities.md)).
  SEC-2026-04, -05 en -06 (normalisatie en validatie in `securities/api.py`) vormen samen een
  kleine, duidelijke ronde.
- **Evidence:** EVI-2026-02 (NUL-teken geeft 500), -03 (vindplaats bij herextractie) en -04
  (ARCHITECTURE) ([verslag](../../onderhoud/evidence.md)). Samen met CQ-08 en CQ-09 is dat
  de inhoud voor een Evidence-ronde.
- **Backups:** BAK-2026-02 en -03, alleen documentatie ([verslag](../../onderhoud/backups.md)).
- **Equity Intelligence:** EI-2026-01 en -02 ([verslag](../../onderhoud/equity_intelligence.md)).

Importknop: de wijziging aan `evidence/api.py` (+47 regels) voegt `confirm_fiscal_year` toe
en raakt geen contractzin uit de Evidence-scan. Daardoor ontstaat CQ-09, maar geen nieuwe
grensschending.

## Wat goed is

- Modulegrenzen: SQL met `FROM`, `JOIN`, `INTO` of `UPDATE` staat alleen in de adapter van
  de eigen module (`evidence/adapters/postgres.py`, `equity_intelligence/adapters/postgres.py`
  en de andere adapters). `text_search.py` is puur en gedeeld zonder databasekoppeling.
- Use-cases houden externe aanroepen buiten transacties, zichtbaar in `use_cases.py:322-339`.
- Lintuitzonderingen zijn lokaal en hebben een reden; er is geen algemene uitsluiting.
- Verify-scripts delen de wegwerpprojectlogica via `verify-lib.sh`. Kleine herhaalde helpers
  (`db_sql` in `verify-backup.sh:57` en `verify-f2.6-live.sh:97`; `expect_line` in
  `verify-f2.8-live.sh:27` en `verify-document-url-live.sh:24`) volgen de regel "deel alleen
  de wegwerpprojectlogica" uit `testing.md`. Geen actie.

## Niet onderzocht

- Inhoudelijke juistheid van rekenkern, normalisatie en volledigheid (`evidence/normalization.py`,
  `completeness.py`); die horen bij de modulerondes.
- Testkwaliteit en -dekking van `backend/tests` en `frontend/tests`.
- Migraties (19 bestanden) en de Docker-bestanden.
- Of CQ-04 in de praktijk een verkeerde melding gaf; niet uitgevoerd.
