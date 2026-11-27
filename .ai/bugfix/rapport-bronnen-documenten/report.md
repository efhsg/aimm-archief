# Rapport noemt ongebruikte snapshotbronnen

**Status:** open
**Vastgelegd:** 27 november 2026 (controle van [rapport-bronnenlijst](../.archive/rapport-bronnenlijst/report.md))
**Herkomst:** Ahold-run `3527a014` (nr. 13) op aimm-dev, op `0540ae4`; alleen-lezend gerenderd in de API-container.
**Git-basis bij onderzoek:** `80dea14875f0ec8fe0eeef2913e1fe1bf8870720`

## Symptoom

Het rapport van run 13 geeft nog steeds 409: ‘Verantwoording: tekst buiten pagina.’ P. 5 noemt 100 bronnen, waarvan
83 documentwaarnemingen. P. 1–4 gebruiken er 3.

## Oorzaak

In `backend/src/aimm/application/rapport_schema.py`:

1. `schema8` (regel 1605) roept `Bronnen.overige_herkomsten` (regel 204) aan. Die zet elke herkomst van het snapshot
   op p. 5, ook als het rapport haar niet gebruikt. Dat kwam voort uit een dubbelzinnige acceptatieregel in
   rapport-bronnenlijst. Zonder die aanroep heeft p. 5 20 bronnen en past het rapport van run 13; ik heb dat
   proefgerenderd.
2. `_jaarwaarden` (regel 443) registreert de bronnen van álle boekjaren, voordat p. 1, 2 en 4 kiezen welke jaren ze
   tonen. Een ouder boekjaar dat geen pagina toont, kan zo toch een bronregel op p. 5 geven.

## Gewenst gedrag

P. 5 noemt alleen de **F-snapshotbronnen** van waarden die p. 1–4 tonen. Daarvoor:

- verwijder `overige_herkomsten` en de aanroep ervan;
- registreer de bron van een boekjaarwaarde pas als een pagina die waarde toont.

Citaten en analistbronnen blijven zoals ze zijn, ook die alleen p. 5 zelf gebruikt (volgmoment, alternatieven).

## Acceptatie

- Eenheidstests, elk met een normaal geval en een faalgeval:
  - een snapshotwaarde die het rapport niet toont: haar bron staat niet op p. 5;
  - een ouder boekjaar met een eigen bron dat geen pagina toont: die bron staat niet op p. 5, terwijl de bron van een
    getoond jaar er wel staat.
  
  De bestaande test die een ongebruikte bron wél eist, vervalt.
- In `scripts/verify-ahold-keten-live.sh` (regel 1215) wordt de toets: elke markering van p. 1–4 staat op p. 5, en
  elke F-snapshotregel op p. 5 komt van een getoonde waarde. De bestaande toetsen op citaten en analistbronnen
  blijven.
- `sh scripts/check.sh` slaagt.

`sh scripts/verify-ahold-keten-live.sh --acceptatie` laat de Ahold-proef met alternatief klaarstaan. Erwin opent de
gemelde run-URL, klikt op **Rapport** en ziet p. 5 met alleen de gebruikte bronnen.
