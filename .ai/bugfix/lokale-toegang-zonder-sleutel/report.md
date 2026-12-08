# Lokale toegang zonder sleutel

**Status:** open
**Doel:** Erwin en zijn agents openen een lokale AIMM-instantie (aimm-dev) direct in de browser, zonder eerst de
API-sleutel te plakken. Nu toont elke nieuwe browser of sessie eerst "Ontgrendelen". Een agent mag geen sleutel in
een formulier typen en kan de UI dus niet zelf bekijken; dat remt de ontwikkeling.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes); KISS en YAGNI. Eén instelling in de API
(`backend/src/aimm/application/config.py` en `http.py`), doorgegeven in `compose.yaml`. Geen wijziging aan de
web-app, geen nieuw scherm. De sleutel komt nooit in de browser. Werkt alleen voor requests van de eigen lokale
origin.
**Vastgelegd:** 8 december 2026, na de Apple-melding op aimm-dev (besluit Erwin: "2. Bugfix schrijven").

## Symptoom

`http://aimm-dev.localhost:8504/` toont bij een nieuwe browsersessie "Ontgrendelen" met een veld voor de API-sleutel.
De ingebouwde browser van een agent komt niet verder dan dat scherm.

## Oorzaak

De API eist voor elk browserrequest een sessiecookie uit `POST /api/v1/auth/unlock` ([implementatieplan §6](../../../project/aimm_implementation_plan.md#6-single-user-toegang-fase-1b)).
Er is geen uitzondering voor een instantie die alleen op 127.0.0.1 luistert. Daar voegt de sleutel weinig toe: wie
de machine gebruikt, kan `.env` lezen. Web bindt al alleen aan 127.0.0.1 (`compose.yaml`); de API heeft geen
hostpoort.

## Gewenst gedrag

1. **Instelling `AIMM_LOCAL_TRUST`** (standaard uit; leeg is uit), in `compose.yaml` doorgegeven aan de dienst
   `api`. Staat zij op `1`, dan geldt een request zonder bearer en zonder cookie als ontgrendeld, maar alleen als
   `X-Forwarded-Host` exact gelijk is aan host:poort van `AIMM_WEB_ORIGIN` én `Sec-Fetch-Site` `same-origin` is.
   Anders `401`, zoals nu. Zo kan een andere website (ook via DNS-rebinding of een `<img>`-request) niets lezen of
   starten. Bearer en cookie werken zoals nu; een onjuiste bearer of een vervalste cookie blijft `401`.
2. **Wijzigende requests blijven beschermd:** `check_mutation` (Origin gelijk aan `AIMM_WEB_ORIGIN`, juist
   mediatype) geldt ook zonder cookie.
3. **Alleen lokaal.** De API start niet met `AIMM_LOCAL_TRUST=1` als `AIMM_WEB_ORIGIN` geen `http`-origin op
   `localhost`, `*.localhost` of `127.0.0.1` is. De melding noemt beide namen.
4. **Waar aan:** alleen in de `.env` van de hoofdmap (aimm-dev); dat zet Claude Code na de release op besluit van
   Erwin. `docker/setup-env.sh`, `.env.example`, proefomgevingen en tests laten de instelling uit.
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
- Restrisico: een lokaal proces of container met toegang tot de webpoort kan headers zelf zetten en zonder sleutel
  lezen en wijzigen. Dat is aanvaard: zo'n proces kan `.env` ook lezen.
- Een ongeldige oude cookie (na sleutelrotatie) geeft nog `401` en het ontgrendelscherm; cookie wissen of herladen
  na vergrendelen lost dat op.
