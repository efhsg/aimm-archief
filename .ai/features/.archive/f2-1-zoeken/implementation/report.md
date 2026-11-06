# F2.1 zoeken — Uitvoering en overdracht

Bouw van [spec.md](../spec.md) volgens [plan.md](../plan.md), run #98, 6 november 2026, in
worktree `aimm-delivery-run-98-f2-1-zoeken` (Compose-project `pm36-wt139-d19632`; verify-runs
en de webproef in eigen wegwerpprojecten; niet tegen `aimm-dev`, geen echte EODHD-calls).
Alle leveranciersantwoorden zijn synthetisch.

**Uitkomst.** Alle meetbare acceptatiecriteria zijn aangetoond. Er is geen migratie en geen
nieuwe dependency. De bouw staat in `e7d7039`, het herstel van R1-F2 in `ab9f1fd` en dat van
R1-F1 in `e1f0e01` en dat van A1-F1 in `d8898c8`, op de branch; er is niets gepusht of
gemerged. Het enige beschermde pad dat wijzigt is `scripts/deploy.sh` (R1-F1), met expliciete toestemming van de eigenaar (zie
Herstelronde R2).

## Gewijzigde bestanden

- `backend/src/aimm/evidence/contracts.py`: `ListingProposal`, `InstrumentMatch`,
  `InvalidSearchQueryError`, `SearchFailedError` en de grenzen 2–100 tekens.
- `backend/src/aimm/evidence/api.py`: poort `SearchPort`, `search_query` en
  `search_instruments`. Ze filteren op `Common Stock` met ISIN, groeperen per ISIN in
  antwoordvolgorde (primair eerst) en vullen MIC alleen uit de vaste tabel (`US` niet). Valuta
  komt alleen als ISO 4217 mee, koerseenheid `1` alleen bij een bekende valuta. De
  leverancierscode is `{Code}.{Exchange}`.
- `backend/src/aimm/evidence/adapters/eodhd.py`: `search(query)` op `search/{query}` met
  `type=stock`, `limit=50`, `fmt=json`. `fetch` en `search` delen `_get`, met dezelfde vaste
  foutmeldingen en sleutelverwijdering.
- `backend/src/aimm/application/config.py`: `load_search_settings` (zonder of met lege sleutel
  `None`) en de docstring van `EodhdSettings`; `load_eodhd_settings` leest een lege basis-URL
  als standaard (Herstelronde A1).
- `backend/src/aimm/application/bootstrap.py`: `instrument_search` (zonder sleutel geen
  adapter) en `Runtime.search`.
- `backend/src/aimm/application/use_cases.py`: `search_securities` en `SearchUnavailableError`.
- `backend/src/aimm/application/http.py`: `GET /api/v1/securities/search?q=…` vóór
  `/{security_id}`, achter dezelfde toegang. 422 bij een ongeldige term, 503 zonder sleutel
  en 502 bij een leveranciersfout, elk met een vaste melding. `create_app` laadt de
  zoekinstellingen.
- `backend/src/aimm/application/cli.py`: docstring.
- `backend/tests/test_security_search.py` (nieuw) en één test in `test_evidence_integration.py`.
- `frontend/src/lib/api-client.ts`: `searchSecurities` met antwoordcontrole.
- `frontend/src/components/security-create.tsx`: zoekvak (eigen formulier, `role="search"`),
  resultaten per ISIN met een vinkje per notering (primair voorgeselecteerd) en
  **Formulier invullen**. Die knop bouwt het bestaande ongecontroleerde formulier opnieuw op
  met `key` en `defaultValue`. Handmatige invoer is ongewijzigd.
- `frontend/src/components/company-data.tsx`: opmerking. `frontend/src/generated/*`:
  gegenereerd met `sh scripts/api-types.sh`.
- `compose.yaml` en `docker/eodhd-search.env` (nieuw): de sleutel alleen voor `api`; zie
  Afwijking van het plan.
- `scripts/eodhd-fake.mjs`: zoekeindpunt met verzonnen treffers. Het wordt geteld door de
  bestaande teller; modus `invalid` geeft geen JSON en `blocked` geeft 403.
- Afspraak bijgewerkt: `.env.example`, `README.md` (nieuwe sectie *Aandeel zoeken bij het
  aanmaken (F2.1)*, variabelentabel, `docker/`-regel), `.claude/rules/coding-standards.md`
  (Leespad) en `ARCHITECTURE.md` (Application en Evidence).
- `project/aimm_todo.md`: statusverwijzing. `plan.md`: uitwerking van de keuze "Lege sleutel".
- `.ai/features/.archive/f2-1-zoeken/implementation/web-proof.sh` en `search-web.mjs` (nieuw): de
  webproef. Ze staan bij de feature en niet onder `scripts/verify-*`, omdat die paden
  beschermd zijn. `verify-lib.sh` wordt ongewijzigd ingelezen. Zo ook `cli-proof.sh` (nieuw,
  Herstelronde A1) voor het CLI-importpad met een lege basis-URL.
- `scripts/deploy.sh` (beschermd, met toestemming van de eigenaar): `EODHD_API_KEY` en
  `EODHD_BASE_URL` in de bestaande `unset` (Herstelronde R2).

## Afwijking van het plan: de sleutel in Compose

Het plan noemde `${EODHD_API_KEY:-}`. De spec stelt dat de bestaande verify-scripts de
sleutel in `api` niet controleren, maar dat klopt niet. `verify-f2.6.sh` (beschermd) eist in
zijn laatste stap dat de `api`-container geen enkele `EODHD_`-regel heeft. Zijn
wegwerpproject start `api` zonder sleutel.

- Bij `${EODHD_API_KEY:-}` staat er een lege regel `EODHD_API_KEY=` in de container.
- Bij een doorgifte zonder waarde bewaart Docker de regel `EODHD_API_KEY` (zonder `=`). De
  eerste run van `verify-f2.6.sh` faalde daarop (`artifacts/verify-f2.6-20261106T143754Z.log`).

Daarom leest `api` het bestand `docker/eodhd-search.env` als optioneel `env_file`, met pad
`${EODHD_API_KEY:+docker/eodhd-search.env}`:

- Met een sleutel in `.env` of de shell krijgt `api` precies `EODHD_API_KEY` en
  `EODHD_BASE_URL`.
- Zonder sleutel krijgt `api` geen enkele `EODHD_`-regel.

Dit is met `docker compose config` en een proefcontainer nagegaan, en in de webproef en
`verify-f2.6.sh` aangetoond. Het bestand bevat geen waarden en zit niet in de buildcontext.
`env_file` met `required: false` vraagt Compose 2.24 of nieuwer; hier draait v5.6.1.

## Commando's en uitkomst

Laag 2 controleert alleen een gecommitte HEAD; alle onderstaande laag-2-runs draaiden op
`e7d7039`. Daarna kwam alleen dit verslag erbij.

| Commando | Exit | Log |
|---|---|---|
| `sh scripts/check.sh` | 0, `LAAG 1 GESLAAGD` | `artifacts/check-run98-3.log` |
| `docker compose run --build --rm test` | 0, 15 passed (integratie) | `artifacts/test-run98-3.log` |
| `sh -c '. .ai/features/.archive/f2-1-zoeken/implementation/web-proof.sh' scripts/web-proof` | 0, `F2.1 ZOEKEN WEBPROEF GESLAAGD` | `artifacts/web-proof-f2.1-zoeken-20261106T144520Z.log` |
| `sh scripts/verify-f2.6.sh` | 0, `F2.6 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.6-20261106T144523Z.log` |
| `sh scripts/verify-f2.1.sh` | 0, `F2.1 VERIFICATIE GESLAAGD` | `artifacts/verify-f2.1-20261106T144923Z.log` |
| `sh scripts/verify-1b.sh` | 0, `ALLE CONTROLES GESLAAGD` | `artifacts/verify-1b-20261106T144920Z.log` |
| `sh scripts/verify-deploy.sh` | 0, `ALLE CONTROLES GESLAAGD` | `artifacts/verify-deploy-20261106T145408Z.log` |

`sh scripts/verify-select.sh` selecteerde precies deze controles (zonder de webproef).
`verify-f2.6-live.sh` is niet gedraaid: die kost EODHD-calls en de opdracht vroeg er niet om.
Van de pytest-run zonder database telt `check.sh` 98 tests, waarvan 13 nieuw in
`test_security_search.py`.

Eerdere, mislukte runs tijdens de bouw:

- Webproef `…T142948Z` en `…T143146Z`: fouten in de proef zelf. De API sorteert noteringen
  op beurs, en een verzonnen ISIN had een ongeldig controlecijfer. De code was niet fout.
- `verify-f2.6-20261106T143754Z`: de Compose-kwestie hierboven.

## Acceptatiebewijs

Uit het webproeflog, via de web-ingang (`web:3000`, Chromium) met de nepleverancier en zijn
requestteller:

- **Requestaantallen.** Formulier openen en typen: 0. Enter: 1. Klik op **Zoeken**: 1.
  Kiezen: 0. Aanmaken: 0. Dossier, bedrijfsdata (overzicht en dataset) en document
  toevoegen en lijsten: 0. Zoeken op ISIN: 1. Ongeldige termen (`""`, twee spaties, `a`,
  ` a `, 101 tekens): 422 en 0 requests. Zonder sessie: 401 en 0. Teller in totaal: 5.
- **Groepen.** `NL000VRZN004` staat met `VRZN (primair) AS · XAMS EUR` bovenaan,
  voorgeselecteerd. Daarna volgen `0VRZ LSE · XLON onbekend` (GBX) en
  `VRZ XYZ · MIC onbekend`. De ADR `US000VRZN009` is een eigen groep (`US · MIC onbekend`);
  de ETF ontbreekt.
- **Invulling** (AS + LSE gekozen):
  - XAMS/VRZN/EUR/1/eodhd/`VRZN.AS`/vandaag (UTC).
  - XLON/0VRZ met lege valuta en koerseenheid, en `0VRZ.LSE`.
  - De aandelenklasse is leeg.
  - Na eigen aanvulling (Gewoon, GBP, 0.01) maakt de bestaande route het aandeel aan.
  - Opnieuw aanmaken geeft de bestaande weigering: "Er bestaat al een effect met deze ISIN".
- **Geen opslag.** De database bevat daarna 1 aandeel, 0 imports, 0 leveringen en 1 document.
  Kiezen veranderde de lijst met aandelen niet.
- **Fouten.** Bij een antwoord zonder JSON verschijnt: "Zoeken bij de leverancier mislukt:
  onleesbaar antwoord van de leverancier. (HTTP 502, request-ID …) Vul het formulier
  hieronder handmatig in." Bij 403 eindigt de melding op "de leverancier gaf HTTP 403".
  Er verschijnt geen stacktrace en het formulier blijft bruikbaar.
- **Zonder sleutel.** Na herstart heeft `api` 0 `EODHD_`-regels. Het zoekvak meldt "geen
  leverancierssleutel … handmatig" (503, 0 requests) en handmatig aanmaken werkt.
- **Sleutel en omgeving.** `api` heeft 2 `EODHD_`-regels met een sleutel; `web`, `db` en
  `backup` hebben er 0. De sleutel en de variabelenaam staan niet in de webbuild. De sleutel
  staat niet in de 27 + 7 API-antwoorden die de browser zag, en niet in browseropslag, cookies of pagina, en niet in de logs van
  `api`, `web`, `backup`, `db` en de nepleverancier of in het proeflog.

De pytest-tests dekken dezelfde regels zonder database: groeperen, filteren, MIC, GBX, een
onbekende beurs en `US`; ongeldige termen zonder request; één request per zoekopdracht; 401
zonder sessie; 503 zonder sleutel. Bij een HTTP-fout, geen JSON, geen lijst en een
`URLError` met de sleutel in de tekst volgt 502 zonder sleutel of traceback in antwoord en
log. De route slaagt met een onbereikbare database en raakt die dus niet. De
integratietest toont dat met de zoekadapter in de API lezen, dossier en documenten 0
requests doen, en dat een zoekopdracht niets opslaat.

## Zelfcontrole

Eén punt hersteld (Correct): de Compose-doorgifte. Verder geen.

- **Correct.** Normaal pad en faalpaden nagelopen: geen sleutel, ongeldige term,
  leveranciersfout, geen sessie en een bestaand aandeel. Bij een fout blijft alleen een
  melding over; er is geen opslag om op te ruimen.
- **Consistent.** De afspraak staat nu gelijk in `.env.example`, README, codestandaard,
  `ARCHITECTURE.md`, de docstrings van `EodhdSettings` en `cli.py`, de opmerking in
  `company-data.tsx` en de commentaren in `compose.yaml`.
- **Compleet.** `grep` op "geen dienst krijgt", "kent hem niet" en "enige pad met
  leverancierssleutel": geen verouderde vermelding meer buiten historische opdrachten en
  verslagen.
- **DRY.** `fetch` en `search` delen `_get`. De webproef gebruikt `verify-lib.sh` en de
  bestaande nepleverancier.
- **YAGNI en KISS.** Geen opslag, cache of suggesties tijdens het typen. Het formulier
  blijft ongecontroleerd.

## Herstelronde R1

Na de review (R1-F1, R1-F2). Geen echte leverancierscalls, niet tegen `aimm-dev`, geen
release.

### Uitgevoerd: R1-F2, dubbele treffers ontdubbeld

- `backend/src/aimm/evidence/api.py`, `search_instruments`: per ISIN staat elke
  leverancierscode (`{Code}.{Exchange}`) nog maar één keer. Bij een dubbele treffer blijft de
  primaire, anders de eerste. De volgorde (primair eerst) is ongewijzigd. Frontend en
  aanmaakpad zijn niet gewijzigd.
- `backend/tests/test_security_search.py`: het synthetische antwoord krijgt een
  niet-primaire tweede `VBD`/`AS` met afwijkende valuta (`USD`), vóór de primaire. De
  bestaande test eist nu precies drie noteringen, met `VBD.AS` als de primaire in `EUR`.
- **Waarom dit de weigering voorkomt.** Het formulier selecteert op `provider_code`
  (`security-create.tsx`, `filter` op de gekozen codes). Met unieke codes per groep vult één
  vinkje precies één notering in. Daarmee bereikt het formulier de controle
  "Dezelfde beurs en ticker staan twee keer in de invoer" (`securities/api.py`) niet meer
  door een dubbele treffer. Ook de React-`key` per rij is weer uniek.

| Commando | Exit | Log |
|---|---|---|
| `uv run pytest -q tests/test_security_search.py` (in `backend/`), test vóór de fix | 1, `ValueError` bij het uitpakken van vier noteringen | niet bewaard (terminaluitvoer) |
| idem, na de fix | 0, 13 passed | niet bewaard (terminaluitvoer) |
| `sh scripts/check.sh` | 0, `LAAG 1 GESLAAGD` | `artifacts/r1-check.log` |

Laag 2 is in deze ronde niet opnieuw gedraaid. De wijziging zit alleen in de zoeklogica
zonder database, die de pytest-test hierboven dekt. `verify-f2.1.sh` toetst identiteit en
dossier, niet zoeken. De laag-2-controles uit `.ai/loop.json` meet de server.

### Voorgesteld: R1-F1, deploy wist de zoekvariabelen niet

`scripts/deploy.sh` belooft dat alleen de `.env` van de map de Compose-variabelen bepaalt
en wist daarom elke variabele die Compose invult. Deze branch voegt er twee toe
(`EODHD_API_KEY` en `EODHD_BASE_URL`, via `compose.yaml` en `docker/eodhd-search.env`).
Daardoor kan een geërfde lege sleutel zoeken op `aimm-dev` stil uitschakelen, en kan een
geërfde URL de echte sleutel naar een andere host sturen.

`scripts/deploy.sh` staat in `protected_paths` (`.ai/loop.json`). De spec houdt die paden
ongewijzigd. In ronde R1 **niet toegepast**: die ronde bevatte geen toestemming van de eigenaar. Er is
ook geen omweg gebruikt. De voorgestelde, minimale wijziging is één `unset`-uitbreiding,
zonder ander gedrag:

```diff
--- a/scripts/deploy.sh
+++ b/scripts/deploy.sh
@@ unset COMPOSE_PROJECT_NAME COMPOSE_FILE COMPOSE_PROFILES COMPOSE_ENV_FILES \
     AIMM_WEB_PORT AIMM_DB_PORT AIMM_HOSTNAME AIMM_API_URL AIMM_API_KEY AIMM_SESSION_DAYS \
     AIMM_DB_APP_PASSWORD AIMM_DB_TEST_PASSWORD POSTGRES_USER POSTGRES_PASSWORD \
-    POSTGRES_DB LOG_LEVEL AIMM_BACKUP_DIR
+    POSTGRES_DB LOG_LEVEL AIMM_BACKUP_DIR EODHD_API_KEY EODHD_BASE_URL
```

Na toestemming: toepassen, `sh scripts/check.sh` en `sh scripts/verify-deploy.sh` en
`sh scripts/verify-release.sh` draaien (die selecteert `verify-select.sh` bij een wijziging
aan `deploy.sh`). Het alternatief is
voorrang van de shell aanvaarden; dan moeten het commentaar in `deploy.sh` (ook beschermd)
en de README dat zeggen. Aanbevolen is de `unset`.

## Herstelronde R2

Toepassing van R1-F1. Geen echte leverancierscalls, niet tegen `aimm-dev`, geen merge of
release.

**Toestemming eigenaar.** De opdracht van deze ronde staat uitsluitend toe dat
`EODHD_API_KEY` en `EODHD_BASE_URL` worden toegevoegd aan de bestaande `unset` in
`scripts/deploy.sh`, zoals voorgesteld onder Herstelronde R1. Er is geen ander beschermd pad
gewijzigd en de spec is ongewijzigd.

**Wijziging.** Precies de voorgestelde regel uit Herstelronde R1, in commit `e1f0e01`. Het
herstel van R1-F2 (`ab9f1fd`) is behouden.

**Proef met synthetische configuratie.** Doelomgeving vooraf gecontroleerd: een tijdelijke map
onder `/tmp` met een kopie van `compose.yaml` en `docker/eodhd-search.env` en een synthetische
`.env` (project `r2-proof-synthetic`, sleutel `synthetic-dotenv-key`, URL
`http://dotenv.invalid/api`). De proef draait alleen `docker compose config`: geen containers,
geen netwerk naar de leverancier, `aimm-dev` niet geraakt. De `unset`-regel komt letterlijk uit
`deploy.sh` op `main` en op de branch, met geërfd `EODHD_API_KEY=` (leeg) en
`EODHD_BASE_URL=http://shell.invalid/api`.

| `unset` uit | Geërfd | `EODHD_API_KEY` in `api` | `EODHD_BASE_URL` in `api` |
|---|---|---|---|
| `main` | lege sleutel + shell-URL | afwezig (zoeken stil uit) | afwezig |
| `main` | alleen shell-URL | n.v.t. (sleutel uit `.env`) | `http://shell.invalid/api` |
| branch | lege sleutel + shell-URL | synthetische `.env`-sleutel | `http://dotenv.invalid/api` |
| branch | alleen shell-URL | n.v.t. (sleutel uit `.env`) | `http://dotenv.invalid/api` |

Op `main` schakelt een geërfde lege sleutel zoeken uit en stuurt een geërfde URL de sleutel
naar een andere host; met de wijziging bepaalt alleen `.env` beide waarden.

| Commando | Exit | Log |
|---|---|---|
| synthetische `docker compose config`-proef (hierboven) | 0 | `artifacts/r2-deploy-env-proof.log` |
| `sh scripts/check.sh` | 0, `LAAG 1 GESLAAGD` | `artifacts/r2-check.log` |
| `sh scripts/verify-deploy.sh` (bron `e1f0e01`) | 0, `ALLE CONTROLES GESLAAGD` | `artifacts/verify-deploy-20261106T151239Z.log` |
| `sh scripts/verify-release.sh` (bron `e1f0e01`) | 0, `ALLE CONTROLES GESLAAGD` | `artifacts/verify-release-20261106T151440Z.log` |

Beide verify-scripts draaiden in een eigen wegwerpproject en ruimden dat op; `docker compose ls`
toont daarna alleen `aimm-dev` en het project van deze worktree, ongewijzigd. De overige
regels uit `verify-select.sh` (`verify-1b.sh`, `verify-f2.1.sh`, `verify-f2.6.sh`, de
integratiesuite) zijn in deze ronde niet opnieuw gedraaid: ze volgen uit de eerdere wijzigingen
van de branch, niet uit `deploy.sh`, en de server meet ze.

**Zelfcontrole:** geen punten. Correct: normaal geval (geërfde waarden genegeerd) en
faalgeval op `main` doorlopen. Consistent: het commentaar boven de `unset` ("alleen de `.env`
van deze map") klopt nu ook voor de EODHD-variabelen, net als `verify-lib.sh`, dat dezelfde
twee variabelen al wiste. Compleet, DRY, YAGNI, KISS: één regel, geen ander gedrag.

## Herstelronde A1 (A1-F1, afwijzing eigenaar)

Geen echte leverancierscalls, niet tegen `aimm-dev`, geen merge of release, geen beschermd
pad gewijzigd.

**Oorzaak.** Met een sleutel en zonder `EODHD_BASE_URL` zet `docker/eodhd-search.env` een
lege `EODHD_BASE_URL` in de dienst `api` (ook bij `docker compose run … api`). Alleen
`load_search_settings` behandelde leeg als afwezig; `load_eodhd_settings` (CLI-import) gaf
de lege waarde aan de URL-validatie, zodat het README-commando `aimm import eodhd` met
exit 2 stopte. `verify-f2.6.sh` zag dit niet, omdat het altijd een expliciete basis-URL
meegeeft.

**Herstel** (commit `d8898c8`). `load_eodhd_settings` laat een lege `EODHD_BASE_URL` weg,
zodat de standaard uit `EodhdSettings` geldt (één plek). `load_search_settings` controleert
alleen nog de sleutel en roept daarna `load_eodhd_settings` aan. Een expliciete URL blijft
gevalideerd; zonder sleutel weigert de CLI nog steeds. Zoekgedrag en de herstelpunten
R1-F1 en R1-F2 zijn ongewijzigd.

**Regressietest.** `test_import_settings_treat_empty_base_url_as_default` in
`backend/tests/test_security_search.py`: sleutel + lege basis-URL geeft de standaard,
een expliciete URL blijft, zonder sleutel `ConfigurationError`. Vóór het herstel gezien
falen (`ConfigurationError` op `config.py:108`), daarna groen.

**CLI-proef** (`.ai/features/.archive/f2-1-zoeken/implementation/cli-proof.sh`, nieuw), in een
wegwerpproject met de nepleverancier:

1. Sleutel gezet, `EODHD_BASE_URL` niet: `api` heeft één lege `EODHD_BASE_URL`-regel;
   `load_eodhd_settings()` in de container geeft `https://eodhd.com/api`. Het
   README-commando `dc run --rm -T -e EODHD_API_KEY api aimm import eodhd <id> --dataset eod`
   komt voorbij de configuratie (geen "Ongeldige configuratie"). `HTTPS_PROXY` naar een
   gesloten lokale poort houdt het request in de container: import `mislukt` (URLError),
   exit 1, nul requests bij EODHD.
2. Hetzelfde commando met `-e EODHD_BASE_URL` naar de nepleverancier: `gepubliceerd`,
   3 feiten, 1 geteld request.
3. Zonder sleutel: exit 2 met `EODHD_API_KEY`.
4. Sleutel in geen enkel container- of proeflog.

| Commando | Exit | Log |
|---|---|---|
| `uv run pytest -q tests/test_security_search.py -k empty_base_url` (vóór herstel) | 1, verwacht | (terminal) |
| `sh scripts/check.sh` | 0, `LAAG 1 GESLAAGD` | `artifacts/f2-1-a1/check.log` |
| `sh -c '. .ai/features/.archive/f2-1-zoeken/implementation/cli-proof.sh' scripts/cli-proof` (bron `d8898c8`) | 0, `F2.1 CLI-IMPORTPROEF GESLAAGD` | `artifacts/cli-proof-f2.1-zoeken-20261106T161413Z.log` |
| `sh scripts/verify-select.sh main` | 0; `check.sh` en de integratiesuite | — |
| `docker compose run --build --rm test` | 0, 15 passed (bron `d8898c8`) | `artifacts/f2-1-a1/test.log` |
| `sh scripts/verify-f2.1.sh` | 0, `F2.1 VERIFICATIE GESLAAGD` (bron `f248a54`) | `artifacts/verify-f2.1-20261106T161753Z.log` |
| `sh scripts/verify-f2.6.sh` | 0, `F2.6 VERIFICATIE GESLAAGD` (bron `f248a54`) | `artifacts/verify-f2.6-20261106T161922Z.log` |

Een eerste run van beide verify-scripts faalde (exit 1) omdat ik `report.md` tijdens de run
bewerkte: `verify-f2.1.sh` stap 4 "werkboom is tijdens de proef gewijzigd" (stappen 0–3
geslaagd), `verify-f2.6.sh` stap 0 "commit eerst de werkboom"
(`artifacts/verify-f2.1-20261106T161622Z.log`, `artifacts/verify-f2.6-20261106T161742Z.log`).
Na het committen van het verslag zijn beide opnieuw gedraaid, zonder tussentijdse wijziging.

**Zelfcontrole:** geen punten. Correct: normaal geval (lege URL → standaard, import loopt)
en faalgevallen (geen sleutel, ongeldige expliciete URL blijft gevalideerd) doorlopen.
Consistent: README (`leeg of afwezig is https://eodhd.com/api`) en het commentaar in
`docker/eodhd-search.env` kloppen nu voor beide paden. Compleet: `grep` op
`EODHD_BASE_URL` in `backend/`; geen andere lezer. DRY: de lege-URL-regel staat op één plek.
YAGNI/KISS: één verplaatste regel en één test.

## Open punten

- **Nieuwe onafhankelijke review** na herstelronde A1 (A1-F1 hersteld in `d8898c8`).

- **Bevestiging door de eigenaar.** De spec beweert dat de verify-scripts de sleutel in
  `api` niet controleren; `verify-f2.6.sh` doet dat wel. De conditionele `env_file` lost dit
  op zonder het beschermde script te wijzigen. Op `aimm-dev` krijgt `api` de sleutel uit
  `.env` na `deploy.sh` (dat `api` opnieuw start).
- **Time-out.** De adapter wacht net als bij de import tot 60 s op de leverancier. De browser
  geeft na 10 s "De API reageerde niet op tijd". Een hangende leverancier houdt dan een
  API-worker langer bezet dan de gebruiker wacht. Niet aangepast; de opdracht vraagt er niet om.
- **Kleine randgevallen, bewust niet gebouwd.**
  - Een groep zonder primaire notering heeft niets voorgeselecteerd; **Formulier invullen**
  vraagt dan om minstens één keuze.
- **Webproef.** Die staat bij de feature, niet in `verify-select.sh`. Een blijvende
  controle vraagt een wijziging aan beschermde paden.
- De acceptatietest van de eigenaar op `aimm-dev` volgt na de release.
