# F2.6 importknop — Bedrijfsdata importeren vanuit het dossier

**Sluit:** het doel van fase 2 ("lokale bedrijfsdata van de leverancier") in gebruik; voorwaarde
voor opdracht 4 (afsluiting fase 2) in de [todo](../../../project/aimm_todo.md).
**Status:** keuzes akkoord door Erwin (13 november 2026); klaar voor de lus van PromptManager.
**Besluit:** Erwin, 13 november 2026: eerst een importknop, dan de afsluiting van fase 2. Dit
herziet het besluit "Geen importknop in de UI" uit de
[F2.6-opdracht](../../../project/opdrachten/f2.6-eodhd-import.md) (Scope 7).
**Bronnen:** [README → Bedrijfsdata](../../../README.md), [techstack → Leveranciersimport en lokale
opslag](../../../project/aimm_techstack.md#leveranciersimport-en-lokale-opslag),
[ARCHITECTURE → Bedrijfsdata](../../../ARCHITECTURE.md#bedrijfsdata-importeren-en-lokaal-analyseren).
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Aanleiding

Fase 2 belooft lokale bedrijfsdata van de leverancier in het aandelendossier. Importeren kan
alleen via de CLI (`aimm import eodhd`, `aimm import esef`); de acceptatie gebeurde in
wegwerpprojecten. Op `aimm-dev` heeft het echte Ahold-dossier daardoor geen bedrijfsdata, en de
eigenaar kan die vanuit het dossier niet ophalen. De sectie **Bedrijfsdata** toont per dataset
alleen "Nog niet geïmporteerd".

## Keuzes

Akkoord Erwin, 13 november 2026: alle vier zoals hieronder beschreven.

1. **Welke imports.** Een knop per EODHD-dataset (`eod`, `div`, `splits`, `fundamentals`) en een
   knop voor de ESEF-rapportages. Beide paden bestaan al in de CLI; hun regels blijven gelijk.
2. **Sleutel.** De API gebruikt de EODHD-sleutel die hij al heeft voor zoeken bij het aanmaken
   (F2.1) ook voor deze import. Geen nieuwe dienst krijgt de sleutel; hij komt nooit in de browser,
   logs of antwoorden. Zonder sleutel is de EODHD-knop uitgeschakeld met de reden; ESEF heeft geen
   sleutel nodig.
3. **Synchroon.** Het verzoek wacht op de import (enkele requests, seconden). De bestaande lock
   houdt overlappende imports tegen; een tweede import tegelijk geeft `409` met "Er loopt al een
   import". Geen achtergrondtaak.
4. **Geen geforceerde import in de UI.** De knop volgt de actualiteitsregel: een actuele dataset
   haalt niets op en meldt dat. Geforceerd opnieuw ophalen blijft de CLI (`--force`).

## Resultaat

1. **API.** Twee wijzigende routes onder het effect: import van één EODHD-dataset en import van
   de ESEF-rapportages. Ze roepen dezelfde use-cases aan als de CLI (`import_eodhd`,
   `import_reports`), met dezelfde lock, actualiteitsregel en foutvertaling: geen geldige
   identifier van de bron `422` met de reden, lopende import `409`, onbereikbare leverancier `503`
   zonder sleutel of payload, onbekend effect `404`. Het antwoord is de nieuwe status van de
   dataset. De routes volgen het toegangscontract (ontgrendeld, Origin, JSON).
2. **Dossier.** In de sectie Bedrijfsdata een knop **Importeren** per dataset en voor ESEF.
   Tijdens de import is de knop uitgeschakeld; daarna toont de rij de nieuwe status
   (ophaaltijd, uitkomst, aantal feiten, actualiteit) of de foutmelding. Een `401` herstelt de
   knop en vraagt opnieuw ontgrendelen.
3. **Gedrag blijft.** Lezen blijft lokaal en start nooit een import. De CLI blijft werken zoals nu.
4. **Documentatie.** README (Bedrijfsdata, ESEF-import), ARCHITECTURE (Bedrijfsdata) en de
   toelichting bij de sleutel in `compose.yaml` noemen de importknop. Zoek met `grep` andere
   plekken die "alleen via de CLI" of "geen importknop" zeggen en werk ze bij.

## Budget

Herstelrondes: 2

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0; `docker compose run --build --rm test` eindigt met
   exit 0.
2. Een integratietest met de bestaande nepleverancier bewijst via HTTP: een import van `eod`
   slaat feiten op en geeft de nieuwe status; een tweede aanroep op een actuele dataset haalt
   niets op; een import tijdens een lopende import geeft `409`; een effect zonder geldige
   `eodhd`-identifier geeft `422` zonder request; zonder sleutel geeft de EODHD-route een fout
   met reden en geen request. Een ESEF-import via HTTP met de bestaande nepbron van de
   rapportagebron slaat de selectie op en geeft de nieuwe status.
3. Een test bewijst dat geen antwoord, log of foutmelding de sleutel bevat.

## Beoordeelbare acceptatie

- Routes alleen transport; de importregels staan op één plek, gedeeld met de CLI.
- Geen achtergrondtaak, geen nieuwe dependency, geen migratie.

## Beschermde invarianten

- Een gewone leesactie roept de leverancier nooit aan.
- Eén import tegelijk; de lock en de actualiteitsregel blijven gelijk.
- De sleutel staat alleen in de omgeving van de API, nooit in web, browserbundel, logs of payload.
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd. Niet testen tegen `aimm-dev`.

## Acceptatietest eigenaar

In de acceptatieomgeving van de branch (`ACCEPTANCE_URL`), met `EODHD_API_KEY` in de omgeving.
De stappen doen samen hooguit zes betaalde EODHD-requests.

1. Draai in de worktree `docker compose up -d --force-recreate api`, met `EODHD_API_KEY` in de
   omgeving. Verwacht: exit 0.
2. Maak via **Nieuw aandeel** Ahold aan zoals in F2.1: zoek `Ahold`, kies alleen de notering op
   Euronext Amsterdam, kies Gewoon. Verwacht: het dossier met `eodhd: AD.AS`.
3. Klik in **Bedrijfsdata** bij `eod` op **Importeren**. Verwacht: de rij toont een geslaagde
   import met ophaaltijd en een aantal feiten groter dan nul.
4. Klik direct nog eens op **Importeren** bij `eod`. Verwacht: een melding dat de dataset actueel
   is; het aantal imports in de rij blijft gelijk.
5. Importeer `div`, `splits` en `fundamentals`. Verwacht: drie geslaagde rijen.
6. Herstart `api` en `web` en open het dossier opnieuw. Verwacht: dezelfde vier rijen, zonder
   nieuwe import.

Akkoord als elke stap de verwachte uitkomst heeft.

## Buiten deze opdracht

- Geforceerd opnieuw importeren en aanvullende datasets (fase 4).
- Een importknop voor fictieve effecten zonder leveranciersidentifier.
- Het importeren van het echte Ahold-dossier op `aimm-dev`: dat doet Erwin na de release met de
  knop; zie de todo.
