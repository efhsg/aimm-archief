# Deploy blijft hangen op de status van de back-up

**Status:** open
**Doel:** Een deploy die de status van haar back-up niet kan lezen, stopt binnen de bestaande deadline met een
fout in plaats van stil te blijven hangen. Dan ziet de release een mislukte deploy met reden, en hoeft niemand op een
reboot of de time-out van de queue (65 minuten) te wachten.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes) en [testing.md](../../../.claude/rules/testing.md);
de bestaande statuslus en deadline in `scripts/deploy.sh` hergebruiken; geen nieuwe stap of instelling.
**Vastgelegd:** 11 december 2026, uit de release van run 456.

## Symptoom

Run 456, release om 11:49:59. Het deploylog `artifacts/deploy-20261211T105007Z.log` stopt na ‘Back-up aangevraagd
(backup.jobs 323)’. Job 323 staat in aimm-dev op `succeeded` (10:50:08 → 10:50:15 UTC), maar ‘Back-up gemaakt’
verschijnt nooit. Tien minuten later brak een reboot de deploy af. Er was niet gebouwd of gemigreerd; aimm-dev draaide
daarna de vorige versie. Herstel kostte een handmatige deploy en twee keer Retry.

## Oorzaak

De statuslus (`scripts/deploy.sh:241-255`) vraagt elke 2 s de status op met `sql` (`deploy.sh:209`: `dc exec -T db
psql …`). Die aanroep heeft geen time-out. Blijft één aanroep hangen, dan komt de lus nooit bij haar deadline van
600 s. Waarom de aanroep op 11 december bleef hangen, is onbekend.

## Gewenst gedrag

1. Elke statusvraag in de lus heeft een eigen time-out van enkele seconden. Een vraag die niet op tijd antwoordt,
   telt als ‘nog niet klaar’; de lus probeert opnieuw tot de bestaande deadline.
2. Na de deadline stopt de deploy zoals nu met ‘back-up niet klaar binnen 600 s’ en de bestaande opruiming van een
   open aanvraag.

## Acceptatie

- Een statusvraag die blijft hangen, laat de deploy binnen de deadline plus één time-out stoppen met de bestaande
  foutmelding; een normale back-up geeft zoals nu ‘Back-up gemaakt’.
- `sh scripts/check.sh` slaagt, net als wat `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Een deploy met een geslaagde back-up verloopt en logt zoals nu.
- De deploy weigert zoals nu buiten de hoofdmap, buiten main of met lokale wijzigingen.

## Buiten deze opdracht

De oorzaak van het hangen zelf; time-outs op de andere stappen van de deploy; de releaseroute in PromptManager.

## Reparatie

**Oorzaak.** Zoals vastgelegd: `sql` in de statuslus (`scripts/deploy.sh`) had geen time-out, dus één hangende
`dc exec … psql` hield de lus vast vóór de deadlinecontrole.

**Wijziging.** `dc` krijgt een optioneel voorvoegsel `dc_limit`. De statusvraag draait met `dc_limit="timeout 5"`;
exit 124 (time-out) telt als ‘nog niet klaar’, elke andere fout stopt zoals nu met ‘status van de back-up niet
leesbaar’. De opruimende `UPDATE` na de deadline krijgt dezelfde time-out, anders blijft juist die hangen als de
database niet antwoordt. Andere stappen, de deadline van 600 s en de meldingen zijn ongewijzigd. In het
slechtste geval stopt de deploy dus na 600 s plus twee time-outs (laatste statusvraag en opruiming, samen 10 s),
niet plus één; de opruiming zonder time-out zou het doel van dit rapport ondermijnen.

**Bewijs.** `scripts/verify-deploy.sh` laat bij de tweede deploy via een `docker`-shim op `PATH` de eerste
statusvraag 60 s hangen en daarna falen, en eist exit 0, ‘Back-up gemaakt’ in het deploylog en dat de vraag echt
hing. Met de wijziging: `sh scripts/verify-deploy.sh` exit 0 (`artifacts/verify-deploy-20261211T113339Z.log`).
Met de oude `deploy.sh`: exit 1, ‘DEPLOY MISLUKT in stap 1: status van de back-up niet leesbaar’ na 60 s
(`artifacts/verify-deploy-20261211T113518Z.log`). Het pad na de deadline van 600 s is niet apart beproefd.
