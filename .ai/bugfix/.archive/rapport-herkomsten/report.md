# Rapport weigert elke Ahold-run door ongebruikte herkomsten op p. 5

**Status:** opgelost in `dce6d44` (27 november 2026)
**Vastgelegd:** 27 november 2026 (verzoek Erwin: herstel en deploy)
**Herkomst:** aimm-dev op `0540ae4`, na [rapport-bronnenlijst](../rapport-bronnenlijst/report.md).

## Symptoom

Alle vijf Ahold-runs met rekenversie 5 geven 409 ‘Het rapport past niet: Verantwoording: tekst buiten
pagina.’, ook run 10 (`519e64a2`) die vóór `0540ae4` paste. P. 5 van run 13 (`3527a014`) telt 95
bronregels.

## Oorzaak

`Bronnen.overige_herkomsten` in `backend/src/aimm/application/rapport_schema.py` zet elke herkomst van
het runsnapshot op p. 5, ook als p. 1–4 haar niet gebruiken. Het snapshot van run 13 heeft 90
herkomsten, waarvan 83 documentwaarnemingen. De acceptatieregel ‘gelijk aan het aantal herkomsten
van de run’ in rapport-bronnenlijst bedoelde de herkomsten die het rapport gebruikt. Daarnaast
registreert `_jaarwaarden` de bronnen van álle boekjaren, ook van een ouder jaar dat geen pagina toont
(bij Ahold ESEF-filing 2778, boekjaar 2020).

## Gewenst gedrag

P. 5 noemt alleen de F-snapshotherkomsten die p. 1–4 gebruiken, elk één keer; citaten en
analistbronnen blijven. De rest van rapport-bronnenlijst
blijft: één regel per herkomst, geen XBRL-concepten of EODHD-veldpaden, markeringen per waarde.

## Acceptatie

- Het rapport van run 13 en run 10 op aimm-dev geeft HTTP 200 met vijf pagina’s.
- Elke markering op p. 1–4 staat op p. 5; p. 5 bevat geen F-snapshotmarkering die p. 1–4 niet
  gebruiken, ook niet van een ouder, ongetoond boekjaar.
- `sh scripts/check.sh` slaagt.
