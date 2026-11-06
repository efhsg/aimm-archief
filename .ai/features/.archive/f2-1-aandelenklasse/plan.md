# F2.1 aandelenklasse — Plan

Uitwerking van [spec.md](spec.md); de spec blijft leidend. Gelezen op `main` @ `afd63a1`,
6 november 2026; controleer de regelnummers.

## Server

- `securities/contracts.py`: voeg de vijf waarden toe als `SHARE_CLASSES`.
- `securities/api.py` r225: de aanroep `_text(request.share_class, "Aandelenklasse")` wordt een
  controle op die lijst. Een andere waarde geeft `InvalidIdentityError`, zoals de andere velden
  daar; zo blijft de foutafhandeling gelijk. Controleer op exacte waarden, na het weghalen van
  spaties aan de randen.
- `application/http.py` r141: `share_class` blijft `StrictStr`. `securities/api.py` is de enige
  plek die de waarde beoordeelt, en de API-typen hoeven dan niet te veranderen.
- `securities/contracts.py` r73 en `application/http.py` r111 blijven `str | None`: oude waarden
  moeten leesbaar blijven.
- De tweede `share_class`-parameter (`securities/api.py` r64) krijgt geen controle: alleen de
  aanmaakroute valideert.

## Formulier

- `frontend/src/components/security-create.tsx` r82: vervang de `input` door een `select` met
  `name="share_class"`, `required`, een lege eerste optie `Kies een aandelenklasse` en de vijf
  keuzes. Geen `defaultValue` uit de zoekresultaten.
- r83: pas de melding aan: de eigenaar kiest zelf, omdat de leverancier dit niet betrouwbaar levert.
- De frontend heeft de lijst ook nodig. Zet die als constante in dit component, met een korte
  verwijzing naar `SHARE_CLASSES`. Een aparte route voor vijf vaste waarden is niet de moeite waard;
  loopt de lijst uiteen, dan weigert de server de waarde.

## Tests en scripts

- `scripts/identity-dossier.mjs` r43 gebruikt `.fill('Gewoon')` op dit veld. Maak daarvan
  `.selectOption('Gewoon')`. Dit script valt niet onder `scripts/verify-*` en is dus niet beschermd.
- Alle bestaande tests, scripts en verify-scripts gebruiken `Gewoon`; de API-aanroepen veranderen
  dus niet. Controleer dit met `git grep share_class` en `git grep Aandelenklasse`.
- Breid `backend/tests/test_security_identity.py` uit: elke keuze slaagt; `Gewone aandelen`, `gewoon`
  en een lege waarde worden geweigerd en slaan niets op; een aandeel met een oude waarde blijft leesbaar.
- `verify-select.sh` koppelt `backend/src/aimm/securities/*` en `frontend/src/components/security-*`
  al aan `verify-f2.1`; draai die zelf en leg commando, exitstatus en log vast in het verslag.

## Documentatie

- `README.md` r305 en r348: beschrijf de vaste keuzes; "de aandelenklasse altijd" blijft kloppen
  voor "vul je zelf in", maar wordt een keuze.
- `project/aimm_todo.md`: alleen als een bestaande regel hierdoor niet meer klopt.

## Waarom niet vooraf invullen

Het zoekfilter (`evidence/api.py` r186) laat alleen resultaten met het type `Common Stock` door.
Elke voorinvulling zou dus `Gewoon` worden. Een controle op de echte zoekroute op 6 november 2026
liet zien dat ook preferente aandelen en ADR's dat type kunnen hebben. Neem geen echte antwoorden
op in Git; gebruik `scripts/eodhd-fake.mjs` als er een voorbeeld nodig is.
