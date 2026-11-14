# Redesign D — Koers en dividend

**Sluit:** geen acceptatie-ID; bundel D uit de
[bouwvolgorde van het redesign](../../../project/opdrachten/redesign-ui.md#bouwvolgorde).
Bevinding F1 uit de [functionele evaluatie](../../../project/evaluaties/fase-2/functionaliteit.md).
**Volgt op:** [B2](../.archive/redesign-b2-overzicht/spec.md) (indeling van het Overzicht) en
[C1](../.archive/redesign-c1-onderdelen/spec.md) (`formatPeriod`, de laadregel).
**Status:** opgesteld op 14 november 2026 en dezelfde dag door Erwin goedgekeurd, met de
aanbevelingen bij de keuzes.
**Ontwerp:** de kaarten Koers en Dividend op de artboards Dossier-nieuw, Dossier-nieuw-donker,
Telefoon-Dossier-nieuw (en -donker). Koerslijn en dividendbedragen op de artboards zijn
verzonnen voorbeelddata. Screenshots buiten Git in `/opt/dev/aim/aimm/artifacts/redesign-ui/`;
de bouwer kopieert ze bij de start naar `artifacts/redesign-ui/` in de worktree. UI-regels:
[ui.md](../../../.claude/rules/ui.md).
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Open vragen uit redesign-ui.md

Open vraag 1 is beslist: D is een eigen opdracht, vóór opdracht 8 van de todo, en het dividend
per jaar telt de backend op.

## Keuzes (goedgekeurd)

1. **De kaarten staan er ook zonder snapshot.** Koers en Dividend staan onder het hoofdblok,
   zowel onder Inrichten als onder Kerncijfers. Zonder geïmporteerde koersen of dividenden
   toont de kaart een lege stand met "Naar Bedrijfsdata". Zo is de slotkoers te zien zodra hij
   lokaal staat, ook vóór de eerste snapshot (F1). Alternatief: de kaarten pas tonen met een
   snapshot, zoals de IA in redesign-ui.md beschrijft; dan is de koers bij Ahold nu niet te
   zien. Aanbeveling: altijd tonen.
2. **De koerslijn gebruikt de slotkoers zoals verhandeld (`close`).** Dat is hetzelfde getal als
   de grote slotkoers boven de lijn, en het verandert niet bij een volgende import. Een
   splitsing binnen de vijf jaar geeft dan een sprong in de lijn. Alternatief:
   `adjusted_close` voor de lijn; die past de leverancier bij elke import opnieuw aan, en
   dan wijkt het laatste punt af van de getoonde slotkoers. Aanbeveling: `close`.
3. **Het dividendjaar is het kalenderjaar van de ex-datum.** De kaart toont de vijf laatste
   volledige kalenderjaren vóór vandaag, met per jaar de som van de bedragen per aandeel zoals
   geleverd, zonder correctie voor splitsingen. Alternatief: het jaar van de betaaldatum of
   het boekjaar uit `dividend_period`; die ontbreken bij EODHD vaak. Aanbeveling: ex-datum.
4. **"Laatste uitkering" wordt "Laatste dividend".** De voetregel toont "Laatste dividend:
   ex-datum *datum* · *bedrag* *valuta*". De ex-datum is altijd aanwezig, de betaaldatum niet;
   zo heeft de kaart één regel en één datumsoort. Aanbeveling: ex-datum.

## Resultaat

### 1. API

- Nieuwe route `GET /api/v1/securities/{security_id}/listings/{listing_id}/market-summary`,
  alleen uit lokale gegevens, zonder leveranciersaanroep. De route zit naast de bestaande
  datasetroute, met dezelfde fouten: een onbekend effect of een onbekende notering is `404`.
- Antwoord:
  - `prices`: de `DatasetStatus` van `eod`; `last` met `trade_date`, `close` en `currency` van
    de laatste koers met een slotkoers, of `null`; `closes` met `trade_date` en `close` voor
    alle koersen van de vijf jaar tot en met `last.trade_date`, oplopend op datum.
  - `dividends`: de `DatasetStatus` van `div`; `years` met `year`, `currency` en `amount` per
    kalenderjaar van de ex-datum en per valuta, oplopend op jaar (keuze 3); `latest` met
    `ex_date`, `amount` en `currency` van het dividend met de laatste ex-datum, of `null`.
- Het optellen per jaar is een pure functie in Evidence, zonder infrastructuur. Alleen
  dividenden tellen; splitsingen niet. Een dividend zonder bedrag of zonder valuta maakt het
  bedrag van dat jaar `null` (onbekend), in plaats van een te lage som.
- Een jaar zonder dividend komt niet in `years`. Het lopende jaar komt er niet in; "vandaag"
  is de datum in Europe/Amsterdam.
- De frontendtypen komen uit OpenAPI.

### 2. Kaart Koers

- Kop "Koers" met rechts "*symbool* *beurs* · *valuta*" van de notering.
- De slotkoers groot in mono, met twee decimalen in Nederlandse notatie, en daarnaast
  "slotkoers *datum*".
- Een lijn van `closes` in SVG, zonder library. De y-as heeft drie afgeronde waarden, de x-as
  de jaren.
- Voetregel "Lokale koersen, geïmporteerd *datum en tijd*", met "Naar Bedrijfsdata". Is de
  dataset verouderd, dan staat er de badge die Bedrijfsdata voor die stand gebruikt.
- De notering is die met de EODHD-identifier, zoals in Bedrijfsdata
  (`company-data.tsx`).

### 3. Kaart Dividend

- Kop "Dividend" met rechts "*valuta* per aandeel" als alle jaren één valuta hebben.
- Per jaar een regel met het jaar, een horizontale balk naar verhouding van het hoogste bedrag
  en het bedrag in mono. Het laatste jaar krijgt de donkere balk, zoals op het artboard. Een
  onbekend bedrag toont "—" zonder balk. Een jaar met twee valuta krijgt twee regels, met de
  valuta erbij.
- Voetregel "Laatste dividend: ex-datum *datum* · *bedrag* *valuta*" (keuze 4).

### 4. Plaats en toestanden

- Desktop: Koers en Dividend naast elkaar onder het hoofdblok, links van Te doen, Laatste
  notitie en Dekking, zoals op Dossier-nieuw. Telefoon: Te doen, het hoofdblok, Koers,
  Dividend, Laatste notitie, Dekking.
- Zonder koersen: "Nog geen koersen geïmporteerd." met "Naar Bedrijfsdata". Zonder
  dividenden: "Nog geen dividenden geïmporteerd." met dezelfde link. Een notering zonder
  EODHD-identifier geeft dezelfde lege stand.
- **Laadregel, één regel voor beide kaarten:** een kaart toont nooit een stand uit een lezing
  die nog loopt of opnieuw loopt. Tijdens het laden staat er "Koers laden…" of "Dividend
  laden…". Na een leesfout staat het foutblok met "Opnieuw proberen", zoals in de andere
  kaarten (`SourceGate`).
- Na een geslaagde import van koersen of dividenden in Bedrijfsdata toont het Overzicht de
  nieuwe stand, zonder de pagina te herladen, zoals Inrichten.

### 5. Tests en scripts

- Pytest zonder database voor de optelling per jaar: een ex-datum op 31 december en op 1
  januari, twee valuta in één jaar, een dividend zonder bedrag, een splitsing die niet telt,
  en het lopende jaar dat wegvalt.
- `test_reading_company_data_makes_no_provider_requests` leest ook de nieuwe route, met een
  verouderde dataset, en het aantal leveranciersrequests blijft gelijk.
- `frontend/tests/overview.ts` bootst de nieuwe route na en controleert: de slotkoers met
  datum, de dividendregels met de laatste balk, de lege stand, en `scrollWidth` gelijk aan
  `innerWidth` op 375 px.
- Komt er een nieuw pad bij dat geen controle selecteert, dan krijgt `scripts/verify-select.sh`
  een regel.

## Meetbare acceptatie

1. De nieuwe route geeft voor een notering met koersen en dividenden de laatste slotkoers en
   per kalenderjaar van de ex-datum de som van de dividenden, zonder leveranciersrequest.
2. Een dividend zonder bedrag of valuta maakt het bedrag van zijn jaar `null`; de kaart toont
   daar "—".
3. Het Overzicht toont Koers en Dividend onder Inrichten zonder snapshot, en onder Kerncijfers
   met een snapshot (keuze 1).
4. Zonder geïmporteerde koersen of dividenden toont de kaart de lege stand met "Naar
   Bedrijfsdata".
5. Tijdens een (her)lezing toont een kaart "laden…" en geen oude stand; na een leesfout het
   foutblok met "Opnieuw proberen".
6. Na een import van koersen in Bedrijfsdata toont Koers de nieuwe slotkoers, zonder dat de
   pagina herlaadt.
7. Op 375 px is `scrollWidth` gelijk aan `innerWidth` op het Overzicht.
8. `sh scripts/check.sh` is groen, en de verify-scripts uit `verify-select.sh` zijn geslaagd.

## Beoordeelbare acceptatie

- Koers en Dividend lijken op hun kaarten in Dossier-nieuw en Telefoon-Dossier-nieuw, licht en
  donker; het verslag noemt wat afwijkt en waarom.
- De koerslijn is zonder uitleg te lezen: de jaren en drie waarden op de as volstaan.

## Beschermde invarianten

- Geen leveranciersaanroep buiten het importpad
  ([leespad voor bedrijfsdata](../../../.claude/rules/coding-standards.md#leespad-voor-bedrijfsdata)).
- Het scherm rekent niets aan dividenden: de som per jaar en de laatste uitkering komen uit de
  API. Schaal, balklengte en asverdeling zijn weergave.
- Geen databasewijziging en geen migratie; de bestaande datasetroute blijft gelijk.
- Bestaande kaarten, meldingen en toegankelijke namen van het Overzicht blijven.
- Geen nieuwe dependency.

## Acceptatietest eigenaar

Draai in de acceptatieomgeving (`ACCEPTANCE_URL`) van de branch, met de EODHD-sleutel uit de
`.env` van de werkboom. De stappen kosten één zoekrequest en twee datarequests.

1. Open "Nieuw aandeel", zoek "Ahold Delhaize" en maak het aandeel aan met de notering `AD.AS`.
   Verwacht: het dossier opent; het Overzicht toont Inrichten met daaronder Koers en Dividend in
   de lege stand.
2. Klik in Bedrijfsdata "Importeren" bij Koersen en daarna bij Dividenden. Verwacht: beide
   regels zijn actueel.
3. Open het Overzicht zonder de pagina te herladen. Lees in dezelfde browser de datasets `eod`
   en `div` van de notering `AD.AS` via de bestaande datasetroute; het effect staat in de
   adresbalk, de notering in het antwoord van `GET /api/v1/securities/{security_id}`.
   Verwacht:
   - Koers toont de `close` en datum van de laatste koers uit `eod`.
   - Dividend toont per jaar de som van `amount` per ex-datumjaar uit `div`, voor de vijf
     volledige kalenderjaren vóór 2026.
   - De voetregel noemt de laatste ex-datum.
4. Maak screenshots van het Overzicht op 1280 en 375 px, licht en donker, en meet op 375 px
   `scrollWidth` tegen `innerWidth`. Vergelijk met Dossier-nieuw en Telefoon-Dossier-nieuw (en
   -donker). Verwacht: geen overloop; de afwijkingen benoemd.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- Valutaconversie en correctie van dividenden voor splitsingen.
- Een koersgrafiek met een andere periode dan vijf jaar, of met zoomen.
- Splitsingen tonen.
- Koers of dividend als invoer van een berekening (fase 3).
