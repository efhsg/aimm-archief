# Verslag herstelronde R4 — rapporten zoeken nazorg

Basis: `24f6d08`. Gewijzigd: `frontend/src/components/security-documents.tsx` (`ReportSearchPanel`).

## Oorzaak

Starten, statuslezingen en automatisch verversen hadden geen gedeelde volgorde.

- **R4-F1:** een lezing die vóór of tijdens een start vertrok, mocht na de start nog `search`
  zetten. Een vertraagd antwoord "run A gereed" overschreef zo de net gestarte run B; de knop
  toonde "Rapporten zoeken" en startte zonder bevestiging.
- **R4-F2:** de pollingtimer hing af van `search` en `readError`. Een tweede leesfout met
  dezelfde melding veranderde geen van beide, dus werd er geen nieuwe timer gepland.

## Herstel

- Een ref `epoch` wordt verhoogd bij het begin én het einde van elke start. Elke lezing
  onthoudt het nummer bij vertrek en negeert haar antwoord (succes of fout) als het nummer
  intussen veranderde. Alleen een lezing die na afloop van de start vertrok, telt dus mee.
- Een teller `reads` loopt op bij elke afgeronde lezing, ook een mislukte. De pollingtimer
  hangt af van `search` en `reads` in plaats van `readError`; elke lezing plant zo de volgende.
- Ongewijzigd: de knop blijft uit tot de laatste zoekrun gelezen is (`readFor`), en een
  mislukte start zet `readFor` op `null` en dwingt een nieuwe lezing af (nu met het nieuwe
  epoch-nummer, dus nooit genegeerd).

## Antwoordvolgorden (doorgelopen tegen de code)

1. Poll A vertrekt (epoch 0) → klik start (epoch 1) → poll antwoordt "A gereed": genegeerd →
   start antwoordt B (epoch 2): `search` = B `bezig`, timer gepland → volgende klik vraagt
   bevestiging "Opnieuw zoeken".
2. Start loopt (epoch 1) → poll vertrekt (epoch 1) → start antwoordt B (epoch 2) → poll
   antwoordt met oude toestand: genegeerd; `search` blijft B.
3. Start mislukt of antwoord gaat verloren (epoch 2, `readFor` null, tick+1) → nieuwe lezing
   (epoch 2) wordt verwerkt → knop pas daarna actief, met de werkelijke run.
4. Run `bezig`, lezing faalt met melding X → `reads`+1, timer → faalt weer met X → `reads`+1,
   timer → lezing slaagt: `search` actueel, `readError` leeg.
5. Lezing 401: vergrendelen zoals voorheen; geen timer.

## Controles

- `pnpm exec eslint --fix src/components/security-documents.tsx`: exit 0 (formatter).
- `sh scripts/verify-select.sh 24f6d08`: selecteert alleen `sh scripts/check.sh`; die draait
  de server. Geen verify-scripts door de bouwer gedraaid.
- Geen nieuwe test: dit is presentatie-/pollinggedrag buiten de kernlijst van `testing.md`.

Zelfcontrole: geen nieuwe punten (Correct: volgorden 1–5; Compleet: `readError` alleen nog als
weergave en bij handmatig opnieuw proberen).

## Open

- Eigenaarstest met echte bronnen: acceptatiefase.

## Herstelronde na acceptatie (P1-F1)

Basis: `bcd1347`. Gewijzigd: `scripts/verify-rapporten-zoeken-live.sh` (volgorde van de
controles in stap 7).

### Oorzaak

De zoekrun, de extracties en de figure-runs werkten zoals de code en de bronregels
voorschrijven. De proef faalde door een kandidaat-URL van Codex die de website van Ahold
Delhaize doorstuurt naar een ander bericht.

- **Q2 ontbreekt.** Codex gaf voor 2025-Q2
  `https://www.aholddelhaize.com/media/rdfix25b/ahold-delhaize-q2-2025-interim-report.pdf`.
  Die URL stuurt door naar het Q3-bericht. `web-fetch` op 17 november 2026 gaf als eind-URL
  `https://media.aholddelhaize.com/media/szrclaso/interim-report-q3-2025.pdf`, met 630.759 bytes.
  Dat is dezelfde eind-URL en grootte als de Q3-kandidaat. AIMM haalde dus het Q3-bericht
  opnieuw op. Dezelfde sha256 geeft het bestaande document (`_store_document`), zodat de
  kandidaat terecht `al aanwezig` werd met het document-ID van Q3 (`cabaa4a1…`). De
  Q3-kandidaat kwam in de lijst vóór Q2 en was dus al toegevoegd. Het echte Q2-bericht
  bestaat: `https://media.aholddelhaize.com/media/lkjlmu5v/interim-report-q2-2025.pdf`
  (200, `application/pdf`, 590.951 bytes). Codex vond die URL in de eerste proef van run 166;
  in herstelronde 3 van run 166 en in deze live-proef gaf hij de doorgestuurde URL. Welke URL
  Codex noemt, wisselt dus per beurt.
- **Q1 is "één bron | nee", met het juiste bedrag.** Het log bevat
  `WAARDE|17d03dec…|77cc1f4d…|resultaat_voor_belasting|2025-Q1|723000000|EUR|p. 10`. Een
  kwartaalwaarde die alleen uit een document komt, is `één bron` en niet bruikbaar. Ze wordt
  pas `leidend` via de jaarsom (bronregel esef-leidend-5, `with_annual_sum` in
  `evidence/completeness.py`). Daarvoor moet elk kwartaal van het boekjaar een documentwaarde
  hebben; alleen een niet-negatief begrip mag een leeg kwartaal hebben. Resultaat vóór
  belasting kan negatief zijn. Zonder Q2 sluit de jaarsom dus niet, en blijven Q1, Q3
  (748 mln, p. 12) en Q4 (733 mln, p. 13) `één bron`. Voor 2024 waren alle vier de kwartalen
  er, en daar zijn ze `leidend|ja`. Dat bevestigt deze verklaring.
- **Misleidende melding.** Het script controleerde per kwartaal eerst het document en daarna
  meteen de bruikbaarheid. Daardoor stopte het bij Q1 ("niet bruikbaar") en kwam het niet
  aan Q2 toe ("geen kwartaalbericht toegevoegd voor 2025-Q2").

### Herstel

- `verify-rapporten-zoeken-live.sh`, stap 7: eerst per kwartaal document, figure-run, bedrag
  en pagina; daarna in een tweede lus de bruikbaarheid van Q1 tot en met Q4. Het script doet
  dezelfde controles met dezelfde verwachte waarden; alleen de volgorde verandert. Bij
  dezelfde invoer faalt het nu met "geen kwartaalbericht toegevoegd voor 2025-Q2".
- Geen wijziging in AIMM-code, domeinregels of spec. De afhandeling van de doorgestuurde URL
  is juist: het is dezelfde inhoud, dus "al aanwezig".

### Waarom dit de proef niet zeker groen maakt

De uitkomst van stap 1 hangt af van de URL die Codex per beurt kiest. Van de drie
waargenomen beurten gaf er één de juiste Q2-URL. Een deterministisch herstel binnen de
spec bestaat niet zonder een controle te verzwakken of het zoekgedrag te wijzigen. Het
zoekgedrag hoort bij run 166, niet bij deze spec. Een nieuwe live-proef vraagt bovendien
een nieuwe betaalde EODHD-request; de toestemming voor de ene request is verbruikt. Dit is
een scopebeslissing voor Erwin.

### Bereikbaarheid van het live-dossier

Het wegwerpproject publiceert web op `127.0.0.1:<poort>` van de Docker-daemon
(`unix:///run/pma-docker/docker.sock`), in een eigen netwerk `aimm-verify-…_default`. De
browser van de acceptatiefase draaide in het netwerk van de acceptatieomgeving
(`pm36-wt213-e84c3c_default`) en kan het bewaarde dossier daar niet bereiken. De API
controleert de Origin `http://aimm-verify-….localhost:<poort>`. Een browser moet die
hostnaam en poort dus gebruiken, op de host van de daemon. Of Erwins browser die host
bereikt, is niet nagegaan (onbekend). Het demo-dossier van de acceptatieomgeving heeft
geen zoekrun en bewijst stap 2 niet.

### Resterende acceptatiestappen

1. Stap 1 (live-proef met `--keep`): open. Hangt af van de keuze hieronder en van een
   nieuwe toestemming voor één EODHD-request.
2. Stap 2 (Erwin: ontgrendelen, "Opnieuw zoeken", bevestiging, fase en tijd): open. Dit kan
   pas na een geslaagde stap 1, in een browser op de host van de Docker-daemon.
3. Stap 3 (`verify-cleanup.sh --apply --max-age 0` ruimt het bewaarde project op): open. Dit
   kan pas na een geslaagde stap 1.

### Controles

- `sh -n scripts/verify-rapporten-zoeken-live.sh`: exit 0 (alleen syntaxis).
- `sh scripts/verify-select.sh bcd1347`: selecteert alleen `sh scripts/check.sh`; die draait
  de server. Een live-script wordt nooit geselecteerd en is niet gedraaid (geen live-proef
  door de bouwer).
- `web-fetch` op de drie Ahold-URL's (publiek, zonder kosten): eind-URL, status en grootte
  zoals hierboven.
- Geen nieuwe test: de wijziging raakt alleen de volgorde in een live-script.

Zelfcontrole: geen nieuwe punten (Correct: `$2` en `$3` worden alleen in de eerste lus
gebruikt; Consistent: de kopregel van het script (punt 4) blijft juist; Compleet: dezelfde
vier `expect_regex`-controles als voorheen).

## Herstelronde: scheiding van de acceptatie (R6-F1)

Basis: `3876c2c`. Erwin keurde de scheiding van de acceptatie goed; het budget is zes
herstelrondes.

### Oorzaak

R6-F1 (= P1-F1): de eigenaarstest hing aan de financiële live-proef. Die faalt als Codex voor
2025-Q2 een doorgestuurde URL noemt (zie hierboven), dus vóór `keep_project`. Het bewijs voor de
nazorg (voortgang, "Opnieuw zoeken", `--keep`, opruimen) kwam daardoor nooit. Bovendien kostte
elke poging een betaalde EODHD-request, en bereikte de browser van de acceptatiefase het
wegwerpproject niet.

### Herstel

- Nieuw: `scripts/verify-rapporten-zoeken-nazorg-live.sh [--keep]`. Eén echte zoekrun met Codex
  (volume `aimm-codex`) voor Ahold Delhaize: ESEF-filing 23719 (gratis), boekjaar 2025 en zijn
  vier kwartalen. Het project krijgt geen EODHD-sleutel en geen Claude-token; het script
  controleert dat in de API-container. Een EODHD-request is daarmee onmogelijk.
- Het script leest de laatste zoekrun elke halve seconde en logt elke verandering als
  `STAND|<status>|<kandidaten>|<wacht>|<started_at>`. Het eist: zoekfase (`bezig`, 0 kandidaten,
  `started_at`), ophaalfase (`bezig` met kandidaten op `wacht`), einde (`gereed`, geen `wacht`,
  elke uitkomst geldig), een vaste `started_at` en een niet-dalend aantal verwerkte kandidaten.
- Met `--keep`: nog een zoekrun starten, de API herstarten (die zoekrun blijft `bezig`), controleren
  dat web het dossier serveert en dat het `.env`-bestand `AIMM_API_KEY` bevat; dossier-URL en pad
  tonen; `keep_project`.
- `scripts/verify-rapporten-zoeken-live.sh`: alle financiële controles ongewijzigd. `--keep` laat
  alleen project en `.env`-bestand staan (`keep_project`); de lopende zoekrun en de API-hulpen
  `starten` en `laatste` zijn naar de gerichte proef verhuisd.
- Spec: Status (scheiding goedgekeurd), Resultaat (gerichte proef, financiële proef apart),
  Meetbare acceptatie 2 noemt de gerichte proef, nieuwe Meetbare acceptatie 3 (verloop van de
  echte zoekrun), Acceptatietest eigenaar in vier concrete stappen, Budget 6. Beschermde
  invarianten en Meetbare acceptatie 1 (ongeldige URL) ongewijzigd.
- README: de gerichte proef en de browserroute.

### Netwerkblokkade

De browser van de acceptatiefase draait in het netwerk van de acceptatieomgeving en bereikt
`127.0.0.1:<poort>` van de Docker-host niet. De gerichte proef lost dat in haar eigen project op:
het script controleert in het project dat web het dossier serveert, en de eigenaarstest laat Erwin
het dossier openen in een browser op de host van de Docker-daemon. Dat is dezelfde route als
aimm-dev: `docker ps` toont `aimm-dev-web-1` op `127.0.0.1:8504` van dezelfde daemon
(`unix:///run/pma-docker/docker.sock`). Of Erwins browser die host bereikt, is een afleiding uit
zijn gebruik van aimm-dev, niet waargenomen.

### Voorbereid tegenover geleverd bewijs

- Voorbereid (deze ronde): het script, de spec en de README. Waargenomen: `sh -n` op beide
  live-scripts exit 0; de ingebedde Python van beide scripts parst (`ast.parse`);
  `sh scripts/verify-select.sh --check` exit 0 ("Koppeling volledig: 7 verify-scripts").
- Niet geleverd: geen run van de gerichte proef, geen `--keep`-run, geen opruimrun en geen
  browsercontrole. Een live-script draait de bouwer niet; dat doet de acceptatiefase met de
  stappen 1–4 van de Acceptatietest eigenaar. Meetbare acceptatie 2 en 3 en de Beoordeelbare
  acceptatie zijn dus nog open.

### Controles

- `sh scripts/verify-select.sh 3876c2c`: selecteert alleen `sh scripts/check.sh`; die draait de
  server. Live-scripts worden nooit geselecteerd.
- Geen nieuwe test: de wijziging raakt alleen live-proeven en documentatie.

Zelfcontrole: 1 punt hersteld (Correct: de bereikbaarheidscontrole eiste eerst HTTP 2xx; een
vergrendeld dossier kan anders antwoorden, nu `status < 500`). Compleet: `starten` en `laatste`
komen in het financiële script niet meer voor.

### Open

- Acceptatiefase: stappen 1–4 van de Acceptatietest eigenaar (Codex-credits, geen EODHD).
- Herstel van verkeerde zoekresultaten (doorgestuurde Q2-URL) blijft buiten deze lus.
