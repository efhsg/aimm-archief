# Lokale toegang zonder sleutel

**Status:** open
**Doel:** Erwin en zijn agents openen een lokale AIMM-instantie (aimm-dev) direct in de browser, zonder eerst de
API-sleutel te plakken. Nu toont elke nieuwe browser of sessie eerst "Ontgrendelen". Een agent mag geen sleutel in
een formulier typen en kan de UI dus niet zelf bekijken; dat remt de ontwikkeling.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes); KISS en YAGNI. Eén instelling in de API
(`backend/src/aimm/application/config.py` en `http.py`), doorgegeven in `compose.yaml`; `scripts/deploy.sh` neemt
haar niet uit de shell over (bestaande `unset`-regel). Geen wijziging aan de web-app, geen nieuw scherm. De sleutel komt nooit in de browser. Werkt alleen voor requests van de eigen lokale
origin.
**Vastgelegd:** 8 december 2026, na de Apple-melding op aimm-dev (besluit Erwin: "2. Bugfix schrijven").
Herschreven na gestopte run 369: die liep vast op een geëxporteerde shellwaarde, nu aanvaard restrisico.

## Symptoom

`http://aimm-dev.localhost:8504/` toont bij een nieuwe browsersessie "Ontgrendelen" met een veld voor de API-sleutel.
De ingebouwde browser van een agent komt niet verder dan dat scherm.

## Oorzaak

De API eist voor elk browserrequest een sessiecookie uit `POST /api/v1/auth/unlock` ([implementatieplan §6](../../../../project/aimm_implementation_plan.md#6-single-user-toegang-fase-1b)).
Er is geen uitzondering voor een instantie die alleen op 127.0.0.1 luistert. Daar voegt de sleutel weinig toe: wie
de machine gebruikt, kan `.env` lezen. Web bindt al alleen aan 127.0.0.1 (`compose.yaml`); de API heeft geen
hostpoort.

## Gewenst gedrag

1. **Instelling `AIMM_LOCAL_TRUST`** (standaard uit; leeg is uit), in `compose.yaml` als
   `AIMM_LOCAL_TRUST: ${AIMM_LOCAL_TRUST:-}` doorgegeven aan de dienst `api`. Staat zij op `1`, dan geldt een request zonder bearer en zonder cookie als ontgrendeld, maar alleen als
   `X-Forwarded-Host` exact gelijk is aan host:poort van `AIMM_WEB_ORIGIN` én `Sec-Fetch-Site` `same-origin` is.
   Anders `401`, zoals nu. Zo kan een andere website (ook via DNS-rebinding of een `<img>`-request) niets lezen of
   starten. Bearer en cookie werken zoals nu; een onjuiste bearer of een vervalste cookie blijft `401`.
2. **Wijzigende requests blijven beschermd:** `check_mutation` (Origin gelijk aan `AIMM_WEB_ORIGIN`, juist
   mediatype) geldt ook zonder cookie.
3. **Alleen lokaal.** De API start niet met `AIMM_LOCAL_TRUST=1` als `AIMM_WEB_ORIGIN` geen `http`-origin op
   `localhost`, `*.localhost` of `127.0.0.1` is. De melding noemt beide namen.
4. **Waar aan:** via de `.env` van het project. Alleen de `.env` van de hoofdmap (aimm-dev) krijgt de regel, na de
   release door Claude Code op besluit van Erwin; daarna volstaat een herstart van de API. `scripts/deploy.sh` zet
   `AIMM_LOCAL_TRUST` in zijn bestaande `unset`-regel, zodat de release de waarde uit de `.env` leest.
   `docker/setup-env.sh`, `.env.example` en proef-`.env`'s hebben de regel niet.
5. **Vergrendelen** blijft bestaan; met lokale toegang is de pagina na herladen weer open.
6. Implementatieplan §6 krijgt één zin over `AIMM_LOCAL_TRUST`.
7. **Wat Erwin daarna ziet:** `http://aimm-dev.localhost:8504/` opent direct de aandelenlijst, zonder
   "Ontgrendelen". Een agent opent dezelfde pagina in zijn browser zonder sleutel.

## Acceptatie

- Eén test in `backend/tests/test_http.py`, naast `test_every_route_needs_access_and_every_mutation_the_origin_and_media_type`:
  - normaal geval: met lokale toegang geeft een GET zonder cookie, met de eigen `X-Forwarded-Host` en
    `Sec-Fetch-Site: same-origin`, `200`, en een POST zo met de web-origin en JSON slaagt;
  - faalgeval: met lokale toegang geeft een GET met een andere `X-Forwarded-Host` of met `Sec-Fetch-Site:
    cross-site` `401`, en een POST met een andere Origin `403`; zonder lokale toegang geeft een GET zonder cookie
    `401`.
- Eén test in `backend/tests/test_config.py`: `AIMM_LOCAL_TRUST=1` met `AIMM_WEB_ORIGIN=https://aimm.example.com`
  weigert de start; met `http://aimm-dev.localhost:8504` laadt hij.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- Eigenaar, na de release en het zetten van de instelling: `http://aimm-dev.localhost:8504/` in een nieuw
  privévenster opent de aandelenlijst zonder "Ontgrendelen".

## Beschermde invarianten

- Zonder `AIMM_LOCAL_TRUST` verandert er niets aan de toegang.
- De sleutel komt niet in de browser, logs of traces.
- Health-routes blijven alleen intern bereikbaar.

## Buiten deze opdracht

- Toegang op afstand of via HTTPS: daar blijft de sleutel verplicht.
- De Apple-melding zelf (rente 2026 ontbreekt): eigen onderzoek na deze bugfix.
- Een in de shell geëxporteerde `AIMM_LOCAL_TRUST` gaat bij een directe `docker compose`-aanroep voor op de `.env`
  en kan zo ook een proefomgeving openen. Aanvaard restrisico; geen extra controle (besluit Erwin, 8 december).
- Restrisico: een lokaal proces of container met toegang tot de webpoort kan headers zelf zetten en zonder sleutel
  lezen en wijzigen. Dat is aanvaard: zo'n proces kan `.env` ook lezen.
- Een ongeldige oude cookie (na sleutelrotatie) geeft nog `401` en het ontgrendelscherm; cookie wissen of herladen
  na vergrendelen lost dat op.

## Reparatie

De toegangscontrole vereiste een geldige bearer of sessiecookie, ook voor de eerste aanvraag van de
aandelenlijst op aimm-dev. Met `AIMM_LOCAL_TRUST=1` volstaan de exacte doorgestuurde host en poort en
`Sec-Fetch-Site: same-origin` als de bearer en sessiecookie ontbreken. Dezelfde controle op Origin
en mediatype blijft gelden. De API valideert bij start dat de instelling alleen op een lokale HTTP-origin aanstaat.
Compose geeft de instelling door aan de API en `scripts/deploy.sh` wist een eventueel geëxporteerde waarde.
§6 van het implementatieplan beschrijft de instelling.

`test_local_browser_access_requires_its_own_host_and_fetch_site` toetst de GET en JSON-POST op de
aandelenroute en de weigeringen bij afwijkende headers, ongeldige inloggegevens en uitgeschakelde
lokale toegang. `test_local_trust_requires_a_local_http_origin` toetst lokale HTTP-origins, weigering
van externe origins en HTTPS, en de lege instelling. De tests zijn toegevoegd en in deze stap niet uitgevoerd.

<!-- promptmanager-loop-run-trace run=370 -->
### Runspoor looprun #370

Dit runspoor vat het opgeslagen bewijs van looprun #370 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 370
- Keten: `Bugfixlus`
- Branch: `delivery/run-370-lokale-toegang-zonder-sleutel` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `e0aebae51bb1`, spec `89f54ea6f8d7`

#### Release

- Releasecommit: `8ef28e52c84b`
- Mergecommit: `2453573599bf`
- Gedeployde commit: `2453573599bf`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `docker compose run --build --rm test`, `sh scripts/verify-1b.sh`, `sh scripts/verify-test-databases.sh`, `sh scripts/verify-deploy.sh`, `sh scripts/verify-release.sh`
- Opdracht `sh scripts/check.sh 14cec808f59a7a0b5d3cae1819c9d0f4ad481259`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e0aebae51bb1`, spec `89f54ea6f8d7`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e0aebae51bb1`, spec `89f54ea6f8d7`
- Opdracht `sh scripts/verify-1b.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e0aebae51bb1`, spec `89f54ea6f8d7`
- Opdracht `sh scripts/verify-test-databases.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e0aebae51bb1`, spec `89f54ea6f8d7`
- Opdracht `sh scripts/verify-deploy.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e0aebae51bb1`, spec `89f54ea6f8d7`
- Opdracht `sh scripts/verify-release.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e0aebae51bb1`, spec `89f54ea6f8d7`
- Eerdere controlerondes: 0

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `e0aebae51bb1`, spec `89f54ea6f8d7`, bevindingen: 1
  - laag: De gevraagde privévensterproef moet aantonen dat de aandelenlijst op aimm-dev zonder sleutel opent na activering, maar de acceptatiehook draait op een aparte worktree-origin en weigert de hoofdmap (.promptmanager/acceptance-start.sh:54 en :220), waardoor deze proef pas na release door de eigenaar k…
  - Tegelijk met de controles (item #6946): controles green in 235 s, review in 149 s

#### Acceptatieproeven

- Versie `8ef28e52c84b`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-12-08 18:25:44: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
