# Identiteit zelf vaststellen

**Doel** — De belegger zoekt een aandeel één keer, bij **Nieuw aandeel**, en klikt na de keuze van een notering
één keer **Aandeel aanmaken**. AIMM stelt daarna zelf vast welke onderneming de jaarverslagen publiceert, of dat er
geen ESEF-jaarverslagen zijn, en start de import. Alleen als naam en ISIN geen eenduidig antwoord geven, kiest hij.
Elke stap zegt welke bron AIMM gebruikt.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes) en `coding-standards.md`: de bestaande
zoekroute (`find_reporting_identity`, `search_reporting_identity`) en bevestigroute (`confirm_reporting_identity`)
in plaats van een tweede; geen HTTP binnen een open transactie. Securities bezit beide nieuwe velden (met migratie),
Application de use-case; Evidence en de importgrenzen blijven gelijk. ARCHITECTURE.md en README volgen; de route
neemt SEC-2026-07 mee. Het
scherm volgt [ui.md](../../../.claude/rules/ui.md). Elk aandeel; ASML (`NL0010273215`) en Microsoft
(`US5949181045`) zijn proefgevallen. Bouwt op [spec 45](../.archive/45-notering-zonder-typen/spec.md). Ontwerp:
[design.md](design.md).

**Aanleiding** (Erwin, 5 december 2026). Na het aanmaken zoekt de belegger in Inrichten een tweede keer, zonder te
zien waarom of bij welke bron. **Besluit Erwin, 5 december 2026:** AIMM bevestigt zelf als de uitkomst eenduidig is.
Een bevestigde rapportage-identiteit is niet te wijzigen; herstel is **Aandeel verwijderen**. Dit vervangt uit
[spec 43](../.archive/43-inrichten-in-de-kaart/spec.md) de knop als enige start van het zoeken, "Doorgaan zonder
ESEF: nu niet", "zonder rapportage-identiteit blijft op stap 1" en "Te doen blijft gelijk"; uit
[spec 42](../.archive/42-notering-kiezen/spec.md) **Deze notering gebruiken** en "alleen de aandelenklasse ligt bij
hem" (de keuzelijst blijft in Gegevens). Specreview 293 review_1 verwerkt (F1, F3–F9; F2 niet: een verlopen LEI blijft dezelfde onderneming).

## Resultaat

1. **Vaststellen (backend).** Een use-case en de route `POST …/reporting-identity/establish` zoeken met de
   bedrijfsnaam en de ISIN via de bestaande zoekroute, buiten de transactie, en beslissen daarna in één transactie:
   - `preselected` én `preselected_listing_id`: bevestigen zoals `confirm_reporting_identity` → `confirmed`;
   - geen enkele kandidaat met `has_reports` (ook zonder treffer of zonder ISIN-koppeling): Securities legt bij het
     aandeel de datum "zonder ESEF" vast → `without_esef`;
   - anders niets opslaan → `choice`, met het zoekantwoord (kandidaten, `notices` letterlijk).

   Dezelfde rapporterende onderneming kan bij meerdere aandelen horen. Bij automatisch of handmatig bevestigen
   mag dezelfde ESEF-LEI daarom aan verschillende aandelen worden gekoppeld. Elk aandeel gebruikt zijn eigen
   gekozen notering voor koersimport.

   Zonder ISIN, met een ongeldige zoekterm of een onbereikbaar register: dezelfde fouten als zoeken. Heeft het aandeel
   al een rapportage-identiteit, dan 409 zonder request. Een tweede route `POST …/reporting-identity/without-esef`
   legt "zonder ESEF" vast zonder request (409 als er een identiteit is). Toegang en 404 als bevestigen.
   Frontendtypen via `api-types.sh`.
2. **Juridische naam.** Een ESEF-identifier slaat de juridische naam uit GLEIF op (nullable); vaststellen geeft die
   uit de kandidaat, bevestigen krijgt het optionele veld `legal_name`. Stap 1 en Gegevens tonen hem.
3. **Nieuw aandeel.** Volgens design.md: **Aandeel aanmaken** direct onder de keuzetabel; **Deze notering gebruiken**
   en de samenvatting vervallen; de aandelenklasse is Gewoon. Gegevens opent alleen na **Gegevens wijzigen**,
   **Gegevens zelf invullen** of als een verplicht veld ontbreekt. Bij een zoekfout met Gegevens dicht blijft
   de fouttekst staan en verwijst de invulinstructie bij de fout naar **Gegevens zelf invullen**. Na het aanmaken
   opent het dossier met `?inrichten=start`.
4. **Inrichten, stap 1.** Alleen met `?inrichten=start` (daarna direct uit het adres) of na een klik op **Zoeken
   bij het register** of **Opnieuw proberen** roept het dossier vaststellen aan; de bestaande blokkade zonder
   EODHD-identifier gaat voor en dan stelt het niets vast. Bij `confirmed` of `without_esef` start dezelfde import als
   na bevestigen, ook na **Geen van deze: verder zonder ESEF**. Stap 1 is klaar met een rapportage-identiteit of met "zonder ESEF"; een identiteit gaat voor. Bij
   een ISIN uit de EU of de EER krijgt "zonder ESEF" de badge `onvolledig`. Bij `choice`: badge `keuze nodig`,
   `notices` als gewone tekst, de bestaande kandidatentabel en de tekstknop **Geen van deze: verder zonder ESEF**.
   Bij 503 een `alert` met **Opnieuw proberen** en **Zoeken op naam** (het bestaande zoekveld); bij 422 de bestaande
   melding met het zoekveld; bij 409 en 401 zoals bevestigen. Teksten in design.md.
5. **Stap 2 en Te doen.** Met "zonder ESEF" telt ESEF niet mee in stap 2. Stap 2 noemt de bronnen tot hij klaar is.
   Te doen toont `gegevens|esef` en `bedrijfsdata|datasets` niet zolang de Inrichten-stap die ze toont niet klaar is,
   en `gegevens|esef` niet bij "zonder ESEF"; de telbadges volgen.
6. **Wat Erwin ziet.** Na zoeken op "ASML", Euronext Amsterdam en **Aandeel aanmaken** opent het dossier; stap 1 meldt
   kort dat AIMM zoekt en staat daarna op klaar met "ASML Holding N.V. · LEI `724500Y6DUVHQD6OXN27` · op ASML XAMS",
   de import loopt en stap 3 is aan de beurt. Bij Microsoft staat stap 1 op klaar met "Zonder ESEF". Nergens typt
   of zoekt hij opnieuw.

## Meetbare acceptatie

- `backend/tests/test_reporting_identity_integration.py`: per uitkomst één normaal geval (voorgeselecteerd →
  opgeslagen identiteit met juridische naam; geen kandidaat met rapportages → opgeslagen "zonder ESEF") en één
  faalgeval (een kandidaat met rapportages zonder voorselectie → `choice`, niets opgeslagen; identiteit aanwezig →
  409 zonder request). Voor `without-esef` één normaal geval (opgeslagen) en één faalgeval (identiteit aanwezig →
  409).
- `sh scripts/verify-invoerbehoud.sh`: proef 4 volgt het nieuwe verloop (kiezen, direct **Aandeel aanmaken**).
- `sh scripts/check.sh` slaagt, met migratie en controle op frontendtypen.

## Beoordeelbare acceptatie

Op 375 en 1280 px, licht en donker: Nieuw aandeel en stap 1 en 2 volgen design.md. De review leest in de code dat
alleen `?inrichten=start` en een klik vaststellen aanroepen.

## Beschermde invarianten

- Een bezoek aan het dossier zonder `?inrichten=start` doet geen request naar het register.
- Een bevestigde identiteit blijft onvervangbaar. Bevestigen en zijn 409's blijven gelijk, met alleen het optionele
  `legal_name` en de uitzondering uit resultaat 1 voor een ESEF-LEI die al aan een ander aandeel is gekoppeld.
- Zoeken bij EODHD blijft één request; `POST /api/v1/securities` en spec 45 blijven gelijk.
- Bestaande meldingen blijven letterlijk, behalve de invulinstructie bij een zoekfout met Gegevens dicht
  (resultaat 3). Import, normalisatie, snapshot en analyse veranderen niet.

## Buiten deze opdracht

Een aandeel zonder ISIN (bestaande melding), een route om een identiteit te wijzigen, vastleggen wie bevestigde,
importeren vóór stap 1 klaar is en het laatste ESEF-boekjaar bij een kandidaat.

## Acceptatietest eigenaar

`sh scripts/verify-identiteit-zelf-live.sh --acceptatie`
Het script start een lege database met API (EODHD-sleutel) en web, maakt via de API ASML (`NL0010273215`, `ASML.AS`)
en Microsoft (`US5949181045`, `MSFT.US`) aan, roept voor beide vaststellen aan en eist bij ASML `confirmed` met LEI
`724500Y6DUVHQD6OXN27` en juridische naam "ASML Holding N.V." (GLEIF, 5 december 2026) en bij Microsoft
`without_esef`. Daarna verwijdert het beide via de API. Het log noemt per eis de uitkomst. Erwin opent **Aandelen →
Nieuw aandeel**, maakt ASML (Euronext Amsterdam) en Microsoft aan en ziet resultaat 6.
