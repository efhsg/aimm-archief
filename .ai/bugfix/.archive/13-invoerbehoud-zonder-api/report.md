# Invoerbehoud start weer geen database en API

**Status:** open
**Vastgelegd:** 5 december 2026 (gevonden tijdens looprun 326, spec 42 `notering-kiezen`, gevolgd met `loop-monitor`)
**Herkomst:** `scripts/invoerbehoud.mjs`, `scripts/verify-invoerbehoud.sh` en `scripts/verify-select.sh` op `main`
(`b1434bae`); oorzaak in de speclus vastgelegd in PromptManager `.ai/bugfix/spec-review-dure-proefplek`.
**Git-basis bij onderzoek:** `b1434bae`
**Specreview:** 293 review_1 verwerkt (F1 tot en met F5); tweede review (R1 tot en met R3, Laag) verwerkt
**Besluit Erwin, 5 december 2026:** de eis uit spec 42 dat het dossier na aanmaken via de echte API wordt
teruggelezen, vervalt; de opgevangen aanmaakaanvraag bewijst de regel. Spec 42 is in dezelfde commit als dit
rapport aangepast.

Doel: `verify-invoerbehoud` bewijst weer met een nagebootste API dat invoer niet verloren gaat, ook bij **Nieuw
aandeel**, en dat de gekozen notering wordt verstuurd, zonder database, migratie of API te starten. Vereiste kwaliteit:
één manier van proeven in het script; alleen essentiële controles ([testing.md](../../../../.claude/rules/testing.md)).

## Symptoom

De speclus (run 325) voegde aan spec 42 de Meetbare acceptatie toe: "Kies in de browser een niet-primaire notering
uit synthetische zoekdata en maak het aandeel aan. Het teruggelezen dossier bevat alleen die notering met haar bij
aanmaken geldige EODHD-code" (`600b32ea`). Looprun 326 bouwde daarvoor proef 4 in `scripts/invoerbehoud.mjs`; het
herstel (`50820a7a`) laat die het aandeel via de echte API aanmaken en teruglezen. Sindsdien bouwt en start
`scripts/verify-invoerbehoud.sh` `db`, `api` en `migrate`, waar het eerst alleen `web` nodig had. Elke wijziging aan
een van de elf bestanden die `scripts/verify-select.sh` aan `verify-invoerbehoud` koppelt, betaalt die opbouw. Proef 4
controleert daarnaast schermgedrag (aantal rondjes, tekstknop, focus), wat `testing.md` niet vraagt.

## Oorzaak

De regel die bewijs vraagt, zit in wat het scherm verstuurt: alleen de gekozen notering krijgt de
leveranciersidentifier. Het opslaan achter `POST /api/v1/securities` veranderde in spec 42 niet (beschermde
invariant). Het teruglezen via de echte API bewijst dus niets extra's, maar maakt de proef zwaar. Proef 2 vangt een
verstuurde body al op met een nagebootste API (`waitForRequest`, `postDataJSON`).

## Gewenst gedrag

1. **Proef 4 bootst de API na, zoals proef 1 tot en met 3.** Alle `/api/v1/**`-verzoeken van proef 4 (ontgrendelen,
   toegangscontrole, zoeken, aanmaken) lopen via `page.route`; geen verzoek bereikt een echte API. Proef 4 bewijst
   precies twee dingen:
   - handmatige invoer (Onderneming, Ticker) staat er nog nadat het 502-antwoord op een zoekopdracht is verwerkt
     (wachten op de foutmelding of `waitForResponse`, dan de waarden controleren);
   - na de keuze van een niet-primaire notering verstuurt **Aandeel aanmaken** (`POST /api/v1/securities`, body
     opgevangen zoals in proef 2) precies één notering, met de MIC, ticker en valuta van die notering en één
     leveranciersidentifier `eodhd` met haar code, geldig vanaf vandaag (UTC). Na het opvangen volgt de proef het
     dossier niet.
   Controles op aantal rondjes, tekstknop, focus en aandelenklasse vervallen; klikken om er te komen blijft.
2. **`scripts/verify-invoerbehoud.sh`** bouwt en start weer alleen `web` en `e2e` (`--no-deps`), zoals vóór run 326;
   de kop noemt proef 4 en zegt weer dat de API is nagebootst. Ook de kop van `scripts/invoerbehoud.mjs` zegt weer
   dat alle proeven de API nabootsen.
3. **Blijft:** proef 1 tot en met 3, de koppeling van `security-create.tsx` in `verify-select.sh` (proef 4 beschermt
   invoer), `security-create.tsx`, `scripts/verify-notering-kiezen-live.sh` en `scripts/notering-kiezen-proef.py`.
4. **Wat Erwin ziet.** In de app verandert niets. In de servercontroles van een volgende lus draait
   `verify-invoerbehoud` weer zonder database en API, en het log noemt "GESLAAGD nieuw aandeel".

## Acceptatie

- `sh scripts/verify-invoerbehoud.sh` slaagt; het log heeft vier regels `GESLAAGD <proef>`, waaronder
  `GESLAAGD nieuw aandeel: invoer overleeft 502; aanmaakaanvraag bevat alleen de gekozen notering`, en eindigt met
  `INVOERBEHOUD VERIFICATIE GESLAAGD`.
- `scripts/verify-invoerbehoud.sh` bouwt en start alleen `web` en `e2e`; geen `dc`-regel noemt `db`, `api` of
  `migrate`.
- Geen live-proef: er verandert geen productgedrag en geen live-data.

## Buiten deze opdracht

De speclus en implementatielus van PromptManager, het gedrag van **Nieuw aandeel**, en de liveproef van spec 42.

## Reparatie

- **Oorzaak.** Proef 4 in `scripts/invoerbehoud.mjs` ontgrendelde met de echte sleutel, maakte het aandeel via de
  echte API aan en las het dossier terug; daarom bouwde en startte `scripts/verify-invoerbehoud.sh` `db`, `migrate`
  en `api`.
- **Wijziging.** Proef 4 bootst alle `/api/v1/**`-verzoeken na met `page.route`: `GET /api/v1/securities` (toegang)
  geeft `[]`, de eerste zoekopdracht 502, de tweede de synthetische treffers, `POST /api/v1/securities` 201. De proef
  controleert dat Onderneming en Ticker na de 502-melding hun waarden houden, en vangt de aanmaakbody op met
  `waitForRequest`/`postDataJSON`: precies één notering `XFRA`/`VBH`/`EUR` met één identifier `eodhd` `VBH.F`, geldig
  vanaf vandaag (UTC). Controles op rondjes, tekstknop, focus en aandelenklasse en het teruglezen zijn weg. Het
  shellscript bouwt weer alleen `web e2e` en start `web` met `--no-deps`; beide koppen zeggen weer dat de API is
  nagebootst. De GESLAAGD-regel luidt `GESLAAGD nieuw aandeel: invoer overleeft 502; aanmaakaanvraag bevat alleen de
  gekozen notering`.
- **Bewijs.** `sh scripts/verify-invoerbehoud.sh` (door `verify-select.sh` geselecteerd, naast `scripts/check.sh`);
  zonder de wijziging start het script `db`, `api` en `migrate` en noemt het log de oude regel. Lokaal alleen
  `sh -n` en `node --check` gedraaid (exit 0); de proef zelf draait in de servercontroles.

### Herstelronde R1

- **R1-F1 (ontgrendelen niet nagebootst).** Geschonden regel: Gewenst gedrag 1, ontgrendelen loopt via `page.route`.
  De nabootsing geeft nu elk verzoek vóór ontgrendelen 401; de proef vult een fixture-sleutel in, klikt
  **Ontgrendelen**, wacht tot de kaart weg is en eist precies één `POST /api/v1/auth/unlock`.
- **R1-F2 (dossier na aanmaken buiten de nabootsing).** Geschonden regel: geen verzoek bereikt een echte API. Proef 4
  is de laatste proef en verwijdert haar route niet meer; het geopende dossier krijgt tot het sluiten van de browser
  de nagebootste 404.
- **R1-F3 (ticker en valuta niet onderscheidend).** De gekozen Frankfurter notering heeft nu ticker `VBF` en valuta
  `USD` (code `VBF.F`), anders dan de primaire `VBH`/`EUR`; de aanvraagcontrole eist `XFRA`/`VBF`/`USD` en `VBF.F`.
- **Bewijs.** `sh scripts/verify-invoerbehoud.sh`: zonder deze wijziging komt er geen unlock-verzoek (`unlocks` 0) en
  slaagt de aanvraagcontrole ook met ticker of valuta van de primaire notering. Lokaal alleen `node --check` (exit 0).

### Herstelronde R2

- **R2-F1 (ontgrendelen telde elke methode).** Geschonden regel: Gewenst gedrag 1, ontgrendelen wordt nagebootst
  zoals de echte API het aanbiedt, en die registreert alleen `POST /api/v1/auth/unlock`. De nabootsing geeft nu alleen
  bij `POST` een 204 en telt alleen die mee; een andere methode krijgt vóór ontgrendelen 401 (de kaart blijft staan)
  en daarna de nagebootste 404.
- **Bewijs.** `sh scripts/verify-invoerbehoud.sh`: verstuurt het scherm een andere methode dan `POST`, dan blijft de
  kaart **Ontgrendelen** staan en faalt `expect(unlocks).toBe(1)`. Lokaal alleen `node --check` (exit 0).

<!-- promptmanager-loop-run-trace run=327 -->
### Runspoor looprun #327

Dit runspoor vat het opgeslagen bewijs van looprun #327 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 327
- Keten: `Bugfixlus`
- Branch: `delivery/run-327-13-invoerbehoud-zonder-api` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `6cf1d5aa4427`, spec `c3299c6b910b`

#### Release

- Releasecommit: `a97116b9bd43`
- Mergecommit: `6fad8d0d838a`
- Gedeployde commit: `6fad8d0d838a`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `sh scripts/verify-invoerbehoud.sh`
- Testdienst hergebruikt van item #6053 (basis `eb80956ad550`): geen
- Opdracht `sh scripts/check.sh eb80956ad55051144145b739d7e5c900cf4dc87f`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `6cf1d5aa4427`, spec `c3299c6b910b`
- Opdracht `sh scripts/verify-invoerbehoud.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `6cf1d5aa4427`, spec `c3299c6b910b`
- Eerdere controlerondes: 2

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `5afd97274da0`, spec `c3299c6b910b`, bevindingen: 4
  - hoog: Proef 4 slaat bij Nieuw aandeel de vereiste nagebootste ontgrendeling over doordat de eerste toegangscontrole direct 200 geeft en de proef geen POST naar \[pad weggelaten\] uitvoert, waardoor een defect in die stap onopgemerkt blijft.
  - hoog: De 201 op regel 325 laat Nieuw aandeel het dossier openen, terwijl de proef de API-route vóór het sluiten van de browser verwijdert, waardoor de automatische dossierlezing uit security-dossier.tsx:149 buiten de verplichte nabootsing om via de Next-proxy kan gaan.
  - middel: De primaire Amsterdamse notering en de gekozen Frankfurter notering leveren beide VBH en EUR, waardoor de aanmaakcontrole op regels 353–355 ook slaagt als ticker of valuta van de primaire notering komt en dus niet bewijst dat beide velden de keuze volgen.
  - laag: Het acceptatielog moet eindigen met 'INVOERBEHOUD VERIFICATIE GESLAAGD', maar de 'EXIT'-trap in scripts/verify-lib.sh:187–206 schrijft daarna de opruimregels en 'Log:' naar hetzelfde bestand.
  - Tegelijk met de controles (item #6046): controles green in 44 s, review in 99 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `8e4d07f407a1`, spec `c3299c6b910b`, bevindingen: 1
  - hoog: De reparatie geeft bij Nieuw aandeel ook een PUT naar '\[pad weggelaten\]' status 204 en laat die meetellen als de vereiste ontgrendeling, zodat proef 4 groen kan blijven bij een verzoek dat de echte API weigert omdat die alleen POST registreert ('backend/src/aimm/application/http.py:1498').
  - Tegelijk met de controles (item #6053): controles green in 43 s, review in 74 s
- Reviewronde 3: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `6cf1d5aa4427`, spec `c3299c6b910b`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #6060): controles green in 44 s, review in 49 s

#### Acceptatieproeven

- Versie `a97116b9bd43`: AKKOORD

#### Eigenaarsbesluiten

- 2026-12-05 17:06:21: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
