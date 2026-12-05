# Inrichten in de kaart

**Doel** — Na **Aandeel aanmaken** richt de belegger het dossier in vanuit het overzicht. Hij bevestigt de
rapportage-identiteit in de kaart Inrichten; AIMM haalt daarna zelf de bedrijfsdata op. Zonder van tabblad te
wisselen komt hij bij het eerste werk dat zijn oordeel vraagt: **Waarden bevestigen**.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes): geen tweede route. Inrichten hergebruikt het
blok rapportage-identiteit (`reporting-identity.tsx`) en de import van Bedrijfsdata (`company-data.tsx`, **Alle
bedrijfsdata importeren**); de backend verandert niet. Zoeken bij het register gebeurt alleen op een klik en slaat
niets op. Het scherm volgt [ui.md](../../../../.claude/rules/ui.md). Ontwerp: [design.md](design.md).

**Aanleiding** (Erwin, 5 december 2026). Na het aanmaken van ASML stuurt Inrichten naar Gegevens. Daar zoekt Erwin,
leest een tabel van zeven kolommen en bevestigt; daarna terug, naar Bedrijfsdata, importeren en weer terug: ongeveer
acht klikken over drie tabbladen. De API kiest bij één passende kandidaat al voor. Een mislukt importonderdeel houdt
stap 2 vast, omdat die stap van elk onderdeel een geslaagde import eist.

## Resultaat

1. **Stap 1 in de kaart.** Staptitel **Rapportage-identiteit bevestigen**. Is stap 1 aan de beurt, dan toont Inrichten
   het blok rapportage-identiteit zelf, met de knop **Zoeken bij het register** (zoekterm: de bedrijfsnaam). Valt de
   bedrijfsnaam buiten de geldige zoeklengte, dan kan de belegger in hetzelfde blok de zoekterm aanpassen en met een
   klik zoeken. Zonder ISIN toont het blok zijn bestaande melding. De knop **Naar Gegevens** bij stap 1 vervalt.
   Gegevens toont hetzelfde blok op zijn huidige plek.
2. **Voorstel.** Levert de API `preselected` en `preselected_listing_id`,
   dan toont het blok die kandidaat als voorstel: juridische naam, LEI, land, **Waarom deze** (ISIN-koppeling,
   rapportages, registratie) en **Koppelen aan**, met **Bevestigen** en de tekstknop **Andere kandidaat kiezen**.
   Anders, of na die knop, de kandidatentabel. `notices` blijven letterlijk.
3. **Kandidatentabel**, in Inrichten en Gegevens: drie kolommen **Kies** · **Onderneming** (naam; LEI · land) ·
   **Controle** (ISIN-koppeling; rapportages; waarschuwing bij een niet-actieve registratie). De keuze van de
   doelnotering blijft.
4. **Import start vanzelf.** Na een geslaagde bevestiging in Inrichten start dezelfde import als **Alle
   bedrijfsdata importeren**. Stap 2 toont per onderdeel dat telt (Koersen, Dividenden, Splitsingen, Fundamentals,
   ESEF) wacht, bezig, klaar of mislukt: geslaagd en actueel tellen als klaar, deels mislukt, geblokkeerd en
   onbekend als mislukt. Marktgegevens loopt mee maar staat niet in stap 2. De focus gaat naar de kop van stap 2. Bevestigen in Gegevens start geen import.
5. **Stap 2 blokkeert niet.** Stap 2 is klaar zodra elke dataset van de bronnotering een geslaagde of mislukte
   poging heeft en ESEF minstens één importpoging, geslaagd of mislukt. Is er een mislukte, dan krijgt stap 2 de badge `onvolledig`, een
   `alert` met de laatste fout uit de API en de knop **{onderdeel} opnieuw proberen**, die alleen dat onderdeel
   opnieuw importeert; stap 3 is aan de beurt. Ontbreekt een poging en loopt er geen import, dan toont stap 2 de
   primaire knop **Bedrijfsdata importeren**, die dezelfde import start. Na herladen volgt de kaart de opgeslagen
   importstand van de API. Alleen zolang het dossier open is telt ook een ontvangen ESEF-uitkomst die de API niet opslaat.
6. **Wat Erwin ziet.** In het nieuwe dossier ASML staat in Inrichten **Zoeken bij het register**; na die klik het
   voorstel ASML Holding N.V. met LEI `724500Y6DUVHQD6OXN27`; na **Bevestigen** de voortgang van de import en daarna
   stap 3 **Waarden bevestigen** aan de beurt, allemaal op het tabblad Overzicht.

## Meetbare acceptatie

- `sh scripts/check.sh` slaagt.
- De bestaande controles die `sh scripts/verify-select.sh` voor de gewijzigde paden noemt, slagen.

## Beoordeelbare acceptatie

Op 375 en 1280 px, licht en donker: stap 1 tot en met stap 3 zonder tabbladwissel; voorstel, tabel, meldingen en
voortgang binnen de kaart Inrichten; teksten volgen design.md. De review leest in de code dat een mislukte poging stap 2 klaar maakt met de badge
`onvolledig`.

## Beschermde invarianten

- De API's voor aanmaken, zoeken, bevestigen en importeren blijven gelijk; de backend verandert niet.
- Een bezoek aan het overzicht doet geen request naar het register; alleen **Zoeken bij het register** zoekt.
- Bestaande meldingen blijven letterlijk. Te doen, Koers, Dividend, Laatste notitie en Dekking blijven gelijk.
- Een dossier zonder bevestigde rapportage-identiteit blijft op stap 1. Inrichten en Gegevens houden de bestaande
  regels voor het bevestigen van kandidaten, ook voor een kandidaat zonder gevonden ESEF-rapportages.

## Buiten deze opdracht

Doorgaan zonder ESEF (besluit Erwin, 5 december 2026: nu niet), automatisch zoeken na het aanmaken, het laatste
ESEF-boekjaar bij een kandidaat, een dekkingsregel in stap 2, werk per soort in stap 3, Te doen of telbadges
verbergen tijdens het inrichten, en een import die doorloopt na het verlaten van de pagina.

## Acceptatietest eigenaar

`sh scripts/verify-inrichten-in-de-kaart-live.sh --acceptatie`
Het script start een lege database met API (EODHD-sleutel) en web, maakt via de API het aandeel ASML Holding N.V.
aan (ISIN `NL0010273215`, notering XAMS ASML in EUR, EODHD `ASML.AS` geldig vanaf vandaag) en zoekt via de API één
keer bij het register op "ASML Holding N.V.". Het eist als `preselected` de LEI `724500Y6DUVHQD6OXN27` (GLEIF bij
`NL0010273215`, 5 december 2026). Het log noemt de uitkomst en het adres van het dossier; er wordt niets bevestigd. Erwin opent dat dossier, klikt in Inrichten
**Zoeken bij het register**, ziet het voorstel en klikt **Bevestigen**; de import loopt in stap 2 en daarna is stap 3
**Waarden bevestigen** aan de beurt, zonder van tabblad te wisselen.