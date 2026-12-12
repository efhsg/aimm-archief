# Private toegang vanaf andere apparaten

**Status:** accepted

**Doel** — Erwin opent aimm-dev op telefoon, tablet en andere computers in zijn tailnet, via HTTPS en met de sleutel.
Op de laptop blijft alles zoals nu.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en [testing.md](../../../../.claude/rules/testing.md).
Eén instelling in de API, doorgegeven in `compose.yaml`; geen wijziging aan de web-app. Geen Tailscale-naam of
-adres in code.

**Aanleiding.** De API accepteert één origin (`AIMM_WEB_ORIGIN`, `compose.yaml:75`); ontgrendelen en wijzigen vanaf
een andere origin geven 403 (`http.py:1254`).
[Lokaal vertrouwen](../../../bugfix/.archive/lokale-toegang-zonder-sleutel/report.md) rust op de aanname dat alleen
de eigen machine `web` bereikt; met een ingang klopt die niet meer.

## Resultaat

1. **Instelling `AIMM_PRIVATE_ORIGIN`** in de `.env`, optioneel. Alleen een `https`-origin, met dezelfde vormregels
   als `AIMM_WEB_ORIGIN`; anders start de API niet. Leeg of afwezig: het gedrag van nu.
2. **Twee origins.** Ontgrendelen en wijzigen slagen vanaf de lokale en de private origin; elke andere Origin geeft 403.
3. **Cookie.** Ontgrendelen via de private origin zet de sessiecookie met `Secure`; via de lokale origin zoals nu.
4. **Sleutel buiten de eigen machine.** Lokaal vertrouwen geldt alleen voor een request dat `web` rechtstreeks
   bereikt. Een request dat bij `web` binnenkomt met `X-Forwarded-For` kwam via een ingang en heeft bearer of cookie
   nodig, ook met de `Host` van de lokale origin.
5. **Alleen de `.env` bepaalt de waarde:** `scripts/deploy.sh` en `scripts/verify-lib.sh` nemen haar niet uit de
   shell over. `docker/setup-env.sh`, `.env.example` en proef-`.env`'s hebben de regel niet.
6. **Documenten.** README: "Toegang vanaf een ander apparaat" met de instelling, de herstart van `api` en
   `tailscale serve --bg --https=<poort> http://127.0.0.1:<AIMM_WEB_PORT>`; de variabelentabel en de 403-regel.
   [Implementatieplan §6](../../../../project/aimm_implementation_plan.md#6-single-user-toegang-fase-1b): één zin.
   De [techstack](../../../../project/aimm_techstack.md#bereikbaarheid-en-verplaatsbaarheid) noemt `tailscale serve` op de host als HTTPS-ingang.
7. **Wat Erwin daarna ziet:** de private URL toont op elk apparaat "Ontgrendelen" en na de sleutel de aandelenlijst.
   `http://aimm-dev.localhost:8504` opent op de laptop direct, zonder sleutel.

## Buiten deze opdracht

Een Tailscale-container, een eigen hostnaam voor AIMM en publieke toegang.

## Meetbare acceptatie

- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-1b.sh` slaagt en toont via `web`, met een private origin en lokaal vertrouwen in het wegwerpproject:
  - normaal: ontgrendelen vanaf de private origin geeft 204 met `Secure`, vanaf de lokale origin 204 zonder
    `Secure`; een GET zonder cookie met de lokale `Host` en `Sec-Fetch-Site: same-origin` geeft 200;
  - faalgeval: dezelfde GET met `X-Forwarded-For` geeft 401; ontgrendelen vanaf een vreemde Origin geeft 403.
- `backend/tests/test_config.py`: `AIMM_PRIVATE_ORIGIN=http://aimm.example.com` weigert de start; een `https`-origin laadt.

## Beoordeelbare acceptatie

Geen route geeft zonder sleutel toegang aan een request dat niet rechtstreeks van de eigen machine komt.

## Beschermde invarianten

- Zonder `AIMM_PRIVATE_ORIGIN` verandert niets: de lokale origin, lokaal vertrouwen en de cookie-attributen.
- `web` en `db` binden alleen aan 127.0.0.1; `api` heeft geen hostpoort. De sleutel bereikt `web` en de logs niet.
- De cookie blijft host-only, `HttpOnly`, `SameSite=Strict`, `Path=/api/v1`.

## Acceptatietest eigenaar

Na de release zet Claude Code op Erwins verzoek `AIMM_PRIVATE_ORIGIN=https://thinkpad-ubu.tail764e35.ts.net:8444`
in de `.env` van aimm-dev, herstart `api` en zet de serve-regel. Erwin opent die URL op zijn iPhone, ziet
"Ontgrendelen", vult de sleutel in, ziet de aandelenlijst en bewaart een notitie. Op de laptop opent
`http://aimm-dev.localhost:8504` in een nieuw privévenster direct de aandelenlijst.
