# Overzicht: geen schijnalarm tijdens en na het inrichten

**Status:** open
**Doel:** het overzicht van een dossier toont alleen wat de belegger nu moet weten of doen. Nu toont het tijdens de
import al "ontbrekend" voor waarden die nog binnenkomen, kleurt het een fout zonder gevolg voor de analyse rood, en
staat Activiteit onder de vouw terwijl er iets loopt of misging.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes); KISS. Eén regel vervangt losse uitzonderingen;
geen nieuwe opslag. Het scherm volgt [ui.md](../../../.claude/rules/ui.md). Elk aandeel; Novo Nordisk B
(`DK0062498333`) is proefgeval. Bouwt op [spec 52](../../features/.archive/52-volgen-wat-aimm-doet/spec.md).
Ontwerp: [design.md](design.md).
**Vastgelegd:** 8 december 2026, na de live-test van Erwin op aimm-dev en de acceptatieproef van run 364 (besluit
Erwin: "Bugfix schrijven met alle drie de punten"). Specreview 293 review_1 verwerkt (F1–F3, L1–L5).

## Symptoom

1. **Te doen tijdens het inrichten.** Novo Nordisk op aimm-dev, Inrichten stap 2 `bezig`: Te doen toont acht punten
   uit Bevestiging, zoals "Afschrijvingen en amortisatie 2025 ontbrekend", voor waarden die de import nog levert.
2. **Rood zonder gevolg.** In de proef van run 364 staat Bedrijfsdata importeren op `mislukt`, rood, als eerste punt in
   Te doen met de primaire knop en in de lijst Aandelen, terwijl alleen de ESEF-rapportage van 2026-09-30 faalde en
   de jaarcijfers 2025 uit ESEF komen.
3. **Activiteit uit beeld.** Met vijf of meer punten in Te doen staat Activiteit op 1280 px onder de vouw; elk mislukt
   punt in Te doen zegt alleen "Naar Activiteit".

## Oorzaak

1. `security-dossier.tsx` verbergt tijdens het inrichten alleen de punten `bedrijfsdata|datasets` en `gegevens|esef`
   (spec 46). Punten uit Bevestiging vallen buiten die uitzondering, terwijl Inrichten stap 3 ze al dekt.
2. `_imports` in `activiteit.py` maakt de taak `mislukt` zodra één groep een mislukte laatste poging heeft, ongeacht
   of de analyse een bruikbare stand heeft.
3. Spec 52 zette Activiteit onder Te doen en maakte elke mislukte taak ook een punt in Te doen.

## Gewenst gedrag

1. **Eén regel voor Te doen tijdens het inrichten.** Zolang er geen snapshot is, toont Te doen geen punten van het
   tabblad van een stap van Inrichten die nog niet klaar is (Gegevens, Bedrijfsdata, Bevestiging, Snapshots). Deze
   regel vervangt de Inrichten-voorwaarden van spec 46; bij "zonder ESEF" blijft `gegevens|esef` altijd verborgen.
   Is niets te tonen, dan blijft de bestaande tekst "Niets vraagt nu een handeling."
2. **Ernst volgt het gevolg.** Bedrijfsdata importeren is `mislukt` alleen als een dataset (ESEF als geheel
   meegeteld) nog nooit een geslaagde levering had. Heeft die dataset een eerdere of andere geslaagde levering, dan is
   de taak `onvolledig`, met reden en het gevolg per periode of dataset ("{periode} telt niet mee" of "de analyse
   gebruikt de stand van {datum}"). `onvolledig` staat niet in Te doen en niet in de lijst Aandelen, en klapt
   Activiteit niet open.
3. **Activiteit eerst bij aandacht.** Is een taak `bezig` of `mislukt`, dan staat Activiteit boven Te doen, ook op een
   telefoon. Mislukte taken zijn geen punt meer in Te doen; de telling op hun tabblad blijft. Het punt
   "Snapshot · verouderd" blijft in Te doen.
4. **Wat Erwin daarna ziet:** tijdens de import van een nieuw aandeel staat Te doen leeg ("Niets buiten Inrichten.")
   en Activiteit bovenaan met de import `bezig`. Bij Novo op aimm-dev, met één mislukte ESEF-rapportage naast geslaagde,
   staat Bedrijfsdata importeren geel `onvolledig` met het gevolg, en de lijst Aandelen toont bij Novo niets of
   `verouderd`.

## Acceptatie

- `backend/tests/test_activiteit.py`: een mislukte ESEF-rapportage naast een geslaagde, en een mislukte EODHD-dataset
  met een eerdere geslaagde levering, geven `onvolledig`; een dataset zonder enige geslaagde levering geeft `mislukt`.
  Pas bestaande gevallen aan; geen nieuwe testmodule.
- `sh scripts/check.sh` slaagt.

`sh scripts/verify-activiteit-live.sh --acceptatie`
Het script eist daarnaast dat de status van Bedrijfsdata importeren volgt uit de gelogde uitkomsten volgens gewenst
gedrag 2 (`klaar`, `onvolledig` of `mislukt`); de lijst toont bij Novo `mislukt` door de onderbroken marktimport.
Erwin maakt in de acceptatieomgeving zelf een aandeel aan in de UI en ziet tijdens de import resultaat 4; daarna opent
hij Novo Nordisk B en ziet Activiteit boven Te doen.

## Beschermde invarianten

- Routes, velden en herstelredenen van spec 52 blijven; alleen de waarde van `status` voor een import verandert.
- Bevestiging, Snapshots en hun eigen tabbladen tonen hun punten zoals nu.

## Buiten deze opdracht

- Waarom de ESEF-rapportage van Novo van 30-09-2026 faalt.
- De ontbrekende nettowinst voor gewone aandeelhouders bij Novo (eigen onderzoek).
- Kopenhagen in de keuzelijst Beurs.

## Reparatie

- Te doen gebruikte twee uitzonderingen op puntniveau. Het overzicht gebruikt nu dezelfde stappen als Inrichten
  en verbergt vóór het eerste snapshot de punten van de huidige en volgende stappen. Bij Zonder ESEF blijft
  `gegevens|esef` verborgen. Voor de lege kaart geldt de tekst uit gedragsregel 1 en het ontwerp,
  “Niets vraagt nu een handeling.”
- Een mislukte laatste poging maakte de hele bedrijfsimport rood. De taak is nu `onvolledig` als elke dataset
  met een mislukte poging al eens een geslaagde levering had. Voor ESEF telt die historie over de rapportages
  heen. De melding benoemt de uitgesloten periode of de eerder geleverde stand.
- Activiteit staat bij een lopende of mislukte taak vóór Te doen, ook op een telefoon. Mislukte taken tellen
  nog op hun tabblad. Het verouderde snapshot blijft in Te doen. Een onvolledige import toont in Activiteit
  de reden, het gevolg en Opnieuw proberen.
- De bestaande gevallen in `backend/tests/test_activiteit.py` leggen vast dat een gemengde ESEF-import en een
  mislukte EODHD-herimport met eerdere levering `onvolledig` zijn. De bestaande ESEF-proef zonder geslaagde
  levering verwacht `mislukt`. Het live-proefscript vergelijkt de importstatus met de gelogde uitkomsten.
- Ruff, mypy, ESLint, TypeScript en de syntaxiscontroles van het proefscript slaagden. Deze stap draaide
  geen gedragstests.

### Gericht herstel

- Een achtergebleven mobiele CSS-regel zette Activiteit altijd bovenaan. De kaartvolgorde
  volgt nu ook op een telefoon de taakstatus uit het overzicht.
- Bevestiging kon tijdens de eerste import nog de ontbrekende rapportage-identiteit uit de
  vorige lezing melden terwijl Gegevens al klaar was. Te doen gebruikt tijdens Inrichten de
  geldige ESEF-identifier van het aandeel om die achterhaalde melding weg te laten.
- De bestaande browserproef houdt de herlezing van Bevestiging en de eerste importaanvraag
  tijdelijk tegen. Daarmee controleert hij de lege kaart tijdens de overgang naar stap 2
  en op 375 px de kaartvolgorde tijdens en na de import. De proef verwacht de nog te nemen
  stappen voor rapportage-identiteit en EODHD-identifier in Inrichten.
- ESLint, TypeScript, de JavaScript-syntaxiscontrole en `git diff --check` slaagden.
  Deze stap draaide geen gedragstests.

- De browserproef controleerde bij een handmatig dossier zonder EODHD-identifier alleen
  de badge `geblokkeerd`. De bestaande proef controleert in de actieve stap van Inrichten
  nu ook dat de gebruiker ziet wat ontbreekt en waar de identifier kan worden vastgelegd.
  De proef verwacht daarnaast nog steeds een lege kaart Te doen.
- De JavaScript-syntaxiscontrole, ESLint, de frontend-typecontrole en `git diff --check`
  eindigden met exitcode 0. Deze stap draaide geen gedragstests.
