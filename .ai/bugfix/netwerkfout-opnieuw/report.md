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
