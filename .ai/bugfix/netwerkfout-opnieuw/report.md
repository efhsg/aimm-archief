# Tijdelijke netwerkfout bij een bron

**Status:** open
**Doel:** één netwerkhapering laat een import van EODHD, SEC of ESEF niet meer mislukken. Elk aandeel komt zonder
handwerk tot de analyse ([automatisch tot analyse](../../../project/aimm_mvp.md#lokale-bedrijfsdata-als-analysebron));
de knop "opnieuw proberen" is alleen nog nodig bij een echte storing. GOOGL is proefgeval.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes); permanent, generiek (elke bron) en robuust, licht:
geen extra aanroep zolang de eerste slaagt. Bestaande mechanismen: de transportgrens van de adapters,
`urllib_transport` (`evidence/adapters/eodhd.py`, ook gebruikt door ESEF) en `_sec_json` (`evidence/adapters/sec.py`,
Company Facts en de rapportzoeker), en hun bestaande foutmeldingen. Geen nieuwe status, geen UI-wijziging.
**Vastgelegd:** 9 december 2026, na het opnieuw aanmaken van GOOGL op aimm-dev (besluit Erwin: "Rapport schrijven").

## Symptoom

GOOGL (`94386eb1`), 9 december 2026 03:32:34 UTC: EODHD-koersen, dividend, splitsingen en fundamentals slaagden;
`POST …/imports/sec` gaf na 4 s 503 met "SEC niet bereikbaar (URLError)". Inrichten stap 2 staat op "onvolledig",
Bevestiging vraagt 5 waarden (resultaat voor belasting, leasebetalingen, minderheidsbelangen en twee andere SEC-posten)
in plaats van 0. Direct daarna gaf dezelfde Company Facts-aanvraag vanuit dezelfde container 200 in 0,4 s; ook
PromptManager had die nacht een tijdelijke DNS-fout ("Temporary failure in name resolution").

## Oorzaak

1. **Geen herhaling.** `urllib_transport` en `_sec_json` doen precies één poging. De adapters zetten elke `URLError`,
   `OSError` of `HTTPException` direct om in een mislukte levering (`eodhd.py:82`, `esef.py:164` en `:210`,
   `sec.py:75`).
2. **Oorzaak onzichtbaar.** De melding noemt alleen de klasse ("URLError"), bewust zonder fouttekst omdat die de
   request-URL met de EODHD-sleutel kan bevatten (`eodhd.py:81`). Of het een naamopzoeking, time-out of verbroken
   verbinding was, is achteraf niet te zien.

## Gewenst gedrag

1. **Eén herhaling op de transportgrens.** `urllib_transport` en `_sec_json` herhalen na 2 s bij een transportfout
   vóór het antwoord of bij aantoonbare afbreking na een successtatus. HTTP-foutstatus, overschreden groottelimiet
   en volledig ontvangen ongeldige inhoud sluiten herhaling uit. Bij twee EODHD-time-outs toont Inrichten binnen
   120 s de foutmelding. SEC en ESEF houden hun time-outs. Geen achtergrondthreads of deadlines binnen een
   poging. `request_count` telt elke poging.
2. **Melding met de soort oorzaak.** Bij definitief falen noemt de bestaande melding de foutsoort (zoals
   `URLError: gaierror`, `TimeoutError`, `ConnectionResetError`) zonder ruwe fouttekst. Ook de bestaande 503-route
   voor het ESEF-register geeft die door aan Inrichten.
3. **Wat Erwin daarna ziet:** een import bij een kortstondige hapering slaagt zonder melding. Bij een echte storing
   noemt Inrichten de soort oorzaak naast de knop "opnieuw proberen".

## Acceptatie

- Transportproef met vervangen `urlopen` en `opener.open`. `request_count` in de importregistratie, ook bij
  ESEF-downloads: volledige HTTP 200 of 503 → 1. `URLError(gaierror)` gevolgd door HTTP 200 → 2.
  Tweemaal `TimeoutError` → mislukt met 2 en bij SEC en EODHD "niet bereikbaar (TimeoutError)" zonder URL of sleutel.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-sec-feiten-live.sh --acceptatie` slaagt met GOOGL en accepteert `request_count` 1 of 2 bij
  geslaagde SEC-import. Erwin opent **GOOGL → Overzicht** en ziet bij Inrichten stap 2 "klaar".

## Beschermde invarianten

- Geen sleutels in meldingen, logs of opslag. Foutdetails daarin bevatten geen URL. Bronverwijzingen blijven behouden.
- Opgeslagen leveringen, snapshots en runs veranderen niet.

## Buiten deze opdracht

- Documenten ophalen via `web.py` (rapportzoeker en URL-toevoeging): daar slaat een mislukte kandidaat al door naar
  de volgende bron.
- Herhalen bij een HTTP-foutstatus (429, 5xx) van een bron.
- Het dossier `94386eb1` herstellen: na de release volstaat **SEC-feiten opnieuw proberen**.

## Reparatie

**Oorzaak.** Bevestigd: `EodhdClient._get`, `EsefSource._download` en `_get` en `SecCompanyFacts.fetch` en
`SecReportFinder._get` doen één poging en zetten elke transportfout direct om in een mislukte levering; de melding
noemt alleen de klasse.

**Wijziging.**
- `evidence/adapters/eodhd.py`: `Attempts` naast `urllib_transport` voert één request uit met hooguit één herhaling
  na 2 s, alleen bij `OSError` of `HTTPException` (vóór het antwoord of tijdens het lezen); `HTTPError`,
  `ResponseTooLargeError` en ongeldige inhoud (`ValueError`) gaan niet opnieuw. `count` telt elke poging.
  `error_kind` geeft de foutsoort zonder tekst (`URLError: gaierror`). EODHD-time-out 60 → 55 s
  (2 × 55 + 2 < 120 s); ESEF geeft zijn 60 s nu expliciet door via `timeout`, SEC houdt `TIMEOUT_SECONDS`.
- De herhaling staat rond de transportaanroep in de adapter (`attempts(lambda: self._transport(url))`,
  `attempts(lambda: _sec_json(...))`) en niet ín `urllib_transport`/`_sec_json`: alleen zo komt het aantal pogingen
  bij `request_count` zonder het `Transport`-type `(url) -> (status, inhoud)` en alle nep-transports te wijzigen.
  Met vervangen `urlopen`/`opener.open` loopt elke aanroep er gewoon doorheen.
- ESEF-download: `fetch_report` zet het aantal pogingen in `ReportDelivery.request_count` en bij een fout op de
  nieuwe optionele `request_count` van `ReportingSourceUnavailableError` en `InvalidDeliveryError`
  (`evidence/contracts.py`); `import_reports` (`application/use_cases.py`) neemt die over in de importregel.
- Meldingen van EODHD, SEC en ESEF gebruiken `error_kind`; de 503-route van de rapportage-import
  (`application/http.py`) geeft de registermelding door: `Leveranciersfout: het register niet bereikbaar (…)`.
- `scripts/verify-sec-feiten-live.sh` accepteert `request_count` 1 of 2 bij een geslaagde SEC-import.
- `tests/test_security_search.py`: een `URLError` bij zoeken telt nu 2 requests.

**Bewijs.** `backend/tests/test_netwerkfout_opnieuw.py` vervangt `urlopen` en `opener.open` voor EODHD, SEC en
ESEF: HTTP 200 → 1, HTTP 503 → 1, `URLError(gaierror)` + 200 → 2; tweemaal `TimeoutError` of `gaierror` →
mislukt met 2 en melding `(TimeoutError)` / `(URLError: gaierror)` zonder URL of sleutel. Zonder de wijziging
falen alle 15 gevallen; met de wijziging slagen ze. Ruff, mypy, lint-imports en de 475 unit-tests die
`scripts/relevante-tests.py unit main` kiest slagen; de integratietests heb ik niet gedraaid.

### Herstel R1-F1, R1-F2 (en R1-F4)

- **R1-F1** (regel: herhalen bij aantoonbare afbreking na een successtatus). Oorzaak: `HTTPResponse.read(n)` van
  http.client geeft bij een verbinding die vóór de Content-Length sluit stil een kort antwoord terug, zonder
  `IncompleteRead`; alleen `length` (de nog verwachte bytes) blijft groter dan 0. Wijziging: `raise_if_cut_off` in
  `eodhd.py` geeft dan `IncompleteRead` (een `HTTPException`, dus één herhaling via `Attempts`); `urllib_transport`
  (EODHD, ESEF) en `_sec_json` (SEC) roepen het aan na het lezen van een succesantwoord binnen de groottelimiet.
- **R1-F2** (regel: een HTTP-foutstatus sluit herhaling uit). Oorzaak: een fout tijdens het lezen van de foutinhoud
  van een `HTTPError` ging als transportfout naar `Attempts`. Wijziging: `urllib_transport` geeft dan de foutstatus
  met lege inhoud terug; een te grote foutinhoud blijft `ResponseTooLargeError`. SEC leest geen foutinhoud.
- **R1-F4** (regel: melding zonder ruwe fouttekst). `SecReportFinder.find` noemt bij `OSError` of `HTTPException`
  alleen `error_kind`; ongeldige inhoud (`ValueError`) houdt haar melding. `HTTPException` (nu ook `IncompleteRead`)
  wordt daar nu gevangen in plaats van door te lopen.

**Bewijs.** `backend/tests/test_netwerkfout_opnieuw.py` levert 200-antwoorden nu via de echte `HTTPResponse` over
vaste bytes. Nieuw: afgebroken 200 gevolgd door 200 → 2 (EODHD, SEC, ESEF); 503 met vastlopende foutinhoud gevolgd
door 200 → 1 (alle drie); twee DNS-fouten bij de SEC-rapportzoeker → "SEC-index niet gelezen (URLError: gaierror)".
Zonder deze herstelronde falen precies die zes gevallen (de 503-zaak bij SEC slaagde al); met de wijziging slagen
alle 22. Ruff, mypy, lint-imports en de 482 geraakte unit-tests slagen; integratietests niet gedraaid.
