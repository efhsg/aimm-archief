# Eén geldige identifier per leverancier per effect

**Sluit:** geen acceptatie-ID. Herstel van bevinding SEC-2026-01 uit het
[moduleverslag Securities](../../../project/onderhoud/securities.md).
**Status:** keuzes akkoord door Erwin (12 november 2026). Klaar voor de lus van PromptManager;
na de release volgt de [gegevenscontrole](#na-de-release-gegevenscontrole-erwin).
**Besluit:** Erwin, 12 november 2026: een effect heeft per leverancier hooguit één geldige
identifier, en Securities dwingt dat af. Dit vervangt de regel "één per notering" uit de
[rapportage-identiteit](../.archive/rapportage-identiteit/spec.md) (Eén per notering).
**Bronnen:** [README → Echte aandelen en identiteit](../../../README.md#echte-aandelen-en-identiteit-basis-f21),
[F2.1 zoeken](../.archive/f2-1-zoeken/spec.md) (Kiezen),
[codestandaard → Referentiepatroon](../../../.claude/rules/coding-standards.md#referentiepatroon-securities).
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Aanleiding

De EODHD-import, de ESEF-import en de controle van de notering per bron eisen elk precies
één op vandaag geldige identifier van hun leverancier per effect (`import_target` in
`application/use_cases.py`). Securities bewaakt die regel niet:

- Zoeken bij aanmaken vult op elke gekozen notering een `eodhd`-identifier in. Met twee
  gekozen noteringen ontstaat een effect waarvan elke import faalt.
- Aanmaken via de API staat twee identifiers van één leverancier op dezelfde of op
  verschillende noteringen toe.
- Toevoegen controleert alleen de doelnotering. Een `esef`-identifier op een tweede
  notering blokkeert daarna de ESEF-import.

Er is geen operatie om een identifier te beëindigen of te verwijderen. Herstel kan dan
alleen met SQL.

## Keuzes

Akkoord Erwin, 12 november 2026: alle drie zoals hieronder beschreven.

1. **Welke notering na zoeken de identifier krijgt.** De eerste gekozen notering in de
   volgorde van het zoekresultaat. De primaire notering staat bovenaan, dus is ze gekozen,
   dan krijgt zij hem. De andere gekozen noteringen krijgen geen identifier; de eigenaar kan
   dat in het formulier nog wijzigen.
2. **Status bij een conflict binnen één aanvraag.** `409` met `DuplicateIdentityError`,
   zoals nu al bij dubbele beurs en ticker of dubbele leverancier en code in één aanvraag.
3. **Rapportage-identiteit.** Geen schermwijziging. Heeft een andere notering al een geldige
   identifier van de bron, dan weigert de server bevestigen met `409` en toont het scherm die
   melding. De voorselectie kiest al de notering met de geldige `eodhd`-identifier.

## Resultaat

1. **Regel in Securities.** Binnen één effect overlappen de geldigheidsperioden van twee
   identifiers van dezelfde leverancier nooit. Een periode zonder einddatum loopt door.
   Securities kent hierbij geen leveranciersnamen; de regel geldt voor elke leverancier.
2. **Aanmaken** weigert een aanvraag met overlappende identifiers van één leverancier, op
   dezelfde of op verschillende noteringen, vóór de eerste write (`409`). Twee identifiers
   van één leverancier met aansluitende, niet-overlappende perioden blijven toegestaan.
3. **Toevoegen** past de bestaande regel toe op alle noteringen van het effect in plaats
   van alleen op de doelnotering. Dezelfde geldige code op dezelfde notering voegt nog
   steeds niets toe. Een geldige identifier van de leverancier op een andere notering geeft
   `409` met een melding die zegt dat het effect al zo'n identifier heeft. Gelijktijdig
   toevoegen op twee noteringen van één effect laat er één slagen; de vergrendeling ligt
   daarvoor op het effect.
4. **Zoeken bij aanmaken** vult de identifier alleen in volgens keuze 1.
5. **Documentatie.** README (basis F2.1, zoeken en rapportage-identiteit) en ARCHITECTURE →
   Securities noemen de regel per effect. De zin "De API ondersteunt meerdere identifiers per
   notering" verdwijnt of krijgt deze grens.

## Budget

Herstelrondes: 2

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0; `docker compose run --build --rm test` eindigt met
   exit 0.
2. Een test bewijst dat aanmaken zonder opslagaanroep wordt geweigerd bij twee geldige
   identifiers van één leverancier op twee noteringen, en bij twee op één notering. Een
   aanvraag met twee aansluitende perioden van één leverancier slaagt.
3. Een integratietest bewijst dat toevoegen op notering B wordt geweigerd (`409`, niets
   opgeslagen) als notering A een geldige identifier van die leverancier heeft. Bij
   gelijktijdig toevoegen op A en B blijft er één over; de andere aanvraag krijgt `409`.
4. Een test bewijst dat zoeken met twee gekozen noteringen het formulier vult met een
   identifier op alleen de eerste gekozen notering.

## Beoordeelbare acceptatie

- De overlapregel staat op één plek in `securities/api.py` en wordt door aanmaken en
  toevoegen gebruikt.
- Geen nieuwe abstractie, geen databaseconstraint en geen migratie.
- De meldingen zeggen of de botsing in de aanvraag zit of bij een bestaande identifier.

## Beschermde invarianten

- Geen migratie. Bestaande gegevens blijven ongewijzigd en leesbaar, ook als ze de regel
  schenden.
- Leverancier plus code blijft uniek, ook bij een beëindigde geldigheid.
- `import_target`, de EODHD-import, de ESEF-import en de controle van de notering per bron
  wijzigen niet.
- Zoeken doet geen extra request en slaat niets op.
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd. Niet testen tegen `aimm-dev`.

## Na de release: gegevenscontrole (Erwin)

Deze controle toetst de gegevens op `aimm-dev`, niet de code; ze houdt de bouw niet tegen.
Vanaf de release voorkomt de code nieuwe schendingen.

- **Criterium:** op `aimm-dev` heeft geen effect per leverancier meer dan één op vandaag
  geldige identifier.
- **Toets:** deze alleen-lezen query, direct na de release, door Erwin.
- **Beslisregel:** geen rijen: voldaan. Wel rijen: elke rij noemt het effect, de leverancier
  en het aantal. Die effecten blijven leesbaar maar niet te importeren; hun herstel wordt een
  aparte todo-regel, buiten deze opdracht.

```sql
SELECT l.security_id, p.provider, count(*) AS geldig
FROM securities.provider_identifiers p
JOIN securities.listings l ON l.id = p.listing_id
WHERE p.valid_from <= current_date
  AND (p.valid_until IS NULL OR p.valid_until >= current_date)
GROUP BY l.security_id, p.provider
HAVING count(*) > 1;
```

## Acceptatietest eigenaar

Browsercontrole in de acceptatieomgeving van de branch (`ACCEPTANCE_URL`), op 1280 px breed.
Stap 1 en 2 vragen `EODHD_API_KEY` in de omgeving; zoeken doet één request.

1. Draai in de worktree van de branch `docker compose up -d --force-recreate api`, met
   `EODHD_API_KEY` in de omgeving. Verwacht: exit 0.
2. Open **Nieuw aandeel**, zoek `Ahold` en kies de noteringen op Euronext Amsterdam en
   Euronext Brussel. Verwacht: alleen de eerste gekozen notering heeft een ingevulde
   leveranciersidentifier (`eodhd`); bij de tweede is die leeg.
3. Vul bij de tweede notering leverancier `eodhd`, code `AD.BR` en geldig vanaf vandaag in.
   Kies aandelenklasse Gewoon en klik **Aandeel aanmaken**. Verwacht: een melding over een
   dubbele identifier van die leverancier; er is geen aandeel aangemaakt.
4. Maak de velden van de tweede notering weer leeg en klik **Aandeel aanmaken**. Verwacht:
   het dossier met twee noteringen en één identifier `AD.AS`.

Akkoord als elke stap de verwachte uitkomst heeft.

## Buiten deze opdracht

- Een operatie om een identifier te beëindigen of te verwijderen.
- Herstel van bestaande gegevens op `aimm-dev` die de regel schenden.
- Een hoofdnotering of een keuze van de notering bij het importeren.
- Dubbele invoer binnen één aanvraag als `422` in plaats van `409`.
