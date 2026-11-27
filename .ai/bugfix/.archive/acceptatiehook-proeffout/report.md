# Acceptatiehook meldt een falende proef als omgevingsfout

**Status:** opgelost in `b9e1cc1` (27 november 2026)
**Vastgelegd:** 27 november 2026 (verzoek Erwin)
**Herkomst:** loop-runs 216 en 221; PromptManager-spec `loop-acceptatiefout` (exit 3 in het hookcontract).

## Symptoom

Run 216 en run 221 stopten met ‘the hook .promptmanager/acceptance-start.sh exited with 1’, terwijl de stack
draaide. De oorzaak zat in het verify-script van de opdracht: stap 21 (de bug zelf) en stap 22 (proefinvoer van 225
tekens). PromptManager toonde een omgevingsfout zonder stap of foutregels.

## Oorzaak

`.promptmanager/acceptance-start.sh` geeft bij elk falen van het verify-script exit 1 zonder URL-regel, dezelfde
uitkomst als een omgeving die niet opkomt.

## Gewenst gedrag

- Faalt het verify-script nadat de stack draait, dan eindigt de hook met exit 3. Vóór de laatste regel staan de
  mislukte stap, de laatste foutregels en het logpad; de laatste regel blijft `ACCEPTANCE_URL=…`.
- Een time-out, een geslaagd script zonder regel `ACCEPTATIEOMGEVING` of een mislukte redactie bij exit 0 blijft exit 1.
- De uitvoer en het log bevatten geen EODHD-sleutel, Claude-login of `AIMM_API_KEY`.

## Acceptatie

- `sh scripts/verify-acceptance-start.sh` slaagt, met de proef ‘Scriptfalen met diagnostiek: exit 3, stap en URL,
  geen geheimen’.
- `sh scripts/check.sh` slaagt.
