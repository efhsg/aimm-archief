# Opdracht — Redesign van de schermen

**Sluit:** geen acceptatie-ID; ontwerp na de [evaluatie van fase 2](../evaluaties/fase-2/ux-ui.md).
**Status:** ontwerp opgesteld op 13 november 2026 en door Erwin beoordeeld; bouwvolgorde herzien
op 14 november. Dit document
is geen bouwopdracht: de bouw volgt in de kleine opdrachten van [Bouwvolgorde](#bouwvolgorde),
elk met een eigen spec.
**Ontwerp:** canvas "AIMM schermen" (<https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr>).
De elf oorspronkelijke artboards staan er ongewijzigd als de huidige stand; het redesign
staat op 34 artboards met het achtervoegsel "– nieuw", in vijf rijen eronder.
**Bronnen:** [UX-evaluatie](../evaluaties/fase-2/ux-ui.md) (bevindingen B1–B13),
[functionele evaluatie](../evaluaties/fase-2/functionaliteit.md) (F1–F7),
[UI-regels](../../.claude/rules/ui.md), de gearchiveerde
[UI-spec](../../.ai/features/.archive/ui-huisstijl/spec.md) en de componenten in
`frontend/src/components/`.

**Beperkingen van dit ontwerp:**

- `aimm-dev` is alleen lezend bekeken: de aandelenlijst en het dossier van Ahold op 1280 px
  licht, het dossier van Adyen op 375 px donker. De toestand was gelijk aan de evaluatie.
- De nieuwe artboards zijn nagelopen in een lokale voorvertoning in headless Chrome (dezelfde
  opmaak en stijl, zonder de canvasomgeving): geen horizontale overloop op 1280 en 375 px, en
  de hoogtes zijn gemeten. Het canvas zelf is niet gerenderd bekeken. Screenshots staan in
  `artifacts/redesign-ui/` (buiten Git).
- Cijfers op de artboards zijn voorbeelden, behalve netto-omzet (92.352 en 89.356 mln EUR)
  en nettowinst (2.264 en 1.764 mln EUR) voor 2025 en 2024. Koerslijn, dividend en de
  tekst van het jaarverslag zijn verzonnen voorbeelddata.
- Contrast is berekend voor de tokenparen, niet gemeten op een gerenderd scherm.

## Analyse

De vijf grootste problemen in de kerntaken:

1. **Het dossier zegt niet wat de eerste stap is** (B5, `07-dossier-ahold-1280-licht.jpg`).
   Ahold heeft data maar geen boekjaarkalender. Te doen meldt toch "Niets vraagt nu een
   handeling" en de tegel toont `bruikbaar 0 / 0`.
2. **De pagina staat in omgekeerde volgorde van het inrichten** (waargenomen op `aimm-dev`).
   De eerste stap, de rapportage-identiteit, staat onderaan in Gegevens. Bevestiging staat
   boven Bedrijfsdata, terwijl importeren eerst moet. Bij Ahold is de pagina 4.014 px hoog
   op 1280 px.
3. **Te doen noemt het gevolg en niet de oorzaak** (B6, `14-te-doen-asml-1280-donker.jpg`).
   Adyen toont vier keer "Importeer de bedrijfsdata" en één punt voor de rapportage-
   identiteit: vijf punten voor twee handelingen.
4. **Bedrijfsdata is niet te vertrouwen bij het lezen** (B8, `08-bedrijfsdata-1280-licht.jpg`).
   Een import van vandaag staat naast "niet uitgevoerd", met ISO-tijden tot op de
   microseconde en `published`.
5. **Lezen en citeren krijgt te weinig ruimte** (B9 en B4,
   `10-lezer-pagina3-afgesneden-1280-licht.jpg`, `11-dossier-top-375-donker.jpg`). De lezer
   is ongeveer 580 px breed en snijdt regels af. Op 375 px bedekt de vaste navigatie 165 px.

## Informatiearchitectuur

**Hoofdmenu.** Twee plekken: Aandelen en Beheer. Aandelen is ook actief binnen een dossier.
"Nieuw aandeel" is de primaire knop op de aandelenlijst. Vergrendelen staat rechts in de kop.

**Dossier.** Een vaste kop (naam, één regel identiteit) met zeven tabbladen: Overzicht,
Documenten, Notities, Bevestiging, Snapshots, Bedrijfsdata, Gegevens. Eén onderdeel is
tegelijk in beeld en heeft een eigen adres. Alle onderdelen blijven geladen, zodat een
onopgeslagen notitie blijft staan bij het wisselen. Een tabblad met open punten toont het
aantal. Dit vervangt keuze 5 van de UI-spec (één pagina met ankers); Erwin koos hiervoor op
13 november 2026.

**Overzicht.** Zonder snapshot is het blok Inrichten het hoofdpunt. Met een snapshot is
Kerncijfers het hoofdpunt, met daaronder Koers en Dividend. Rechts staan Te doen, Laatste
notitie en Dekking van de gegevens. Op een telefoon is de volgorde: Te doen, Kerncijfers,
Koers, Dividend, Laatste notitie, Dekking.

**Inrichtingsstroom.** Vijf stappen, elk met de status klaar, nu of wacht. Alleen de
huidige stap heeft een primaire knop. De stand volgt uit gegevens die het dossier al laadt.

| # | Stap | Klaar als | Knop gaat naar |
|---|---|---|---|
| 1 | Identiteit bevestigen | EODHD-identifier aanwezig en rapportage-identiteit bevestigd | Gegevens |
| 2 | Bedrijfsdata importeren | elke dataset en ESEF heeft een geslaagde import | Bedrijfsdata |
| 3 | Boekjaarkalender bevestigen | minstens de twee laatste boekjaren zijn bevestigd | Bevestiging |
| 4 | Waarden bevestigen | geen combinatie vraagt nog aandacht | Bevestiging |
| 5 | Snapshot maken | er is een snapshot; daarna verdwijnt het blok | Snapshots |

Stap 4 blokkeert stap 5 niet hard: een onvolledig snapshot blijft mogelijk, zoals nu. Een
document toevoegen is geen stap; het staat als hint bij een ontbrekende waarde.

## Wijzigingen per scherm

| Scherm (artboard "– nieuw") | Wijziging ten opzichte van nu | Lost op |
|---|---|---|
| Kader | Menu met Aandelen en Beheer; Aandelen actief binnen een dossier; Vergrendelen in de kop, op een telefoon als slotje met toegankelijke naam | B2, B3 |
| Ontgrendelen | Geen menu en geen paginakop vóór het ontgrendelen; tekst "…van deze installatie" | B1 |
| Aandelen | Eén tabel (aandeel, notering, ISIN, valuta); de naam opent het dossier; paneel Details vervalt; "Nieuw aandeel" als enige primaire knop | B3 |
| Nieuw aandeel | Kop gelijk aan de knop; zoekresultaat en formulier in dezelfde twee stappen; de leveranciersidentifier als één leesbare regel; na aanmaken opent het dossier bij Inrichten | B4a, B5 |
| Dossier: overzicht | Tabbladen; tegels weg; Kerncijfers met eenheid één keer in de kop en een kolom Verloop; Te doen per oorzaak met Nederlandse begripsnamen; Laatste notitie; Dekking als raster; Koers en Dividend | B4, B5, B6, B7, B7a, F1 |
| Dossier: overzicht, nog niet ingericht | Blok Inrichten in plaats van Kerncijfers; geen "0 van 0" | B5, F2 |
| Bevestiging | Tabel per boekjaar: begrip, status, ESEF, EODHD, document, telt in snapshot; kiezen in één blok met beide waarden en de reden; kalender als één tabel met voorgevulde labels | B11a, F2 |
| Documenten met lezer | Lijst 360 px, lezer de rest; tekst breekt af in plaats van weg te lopen; vaste hoogte met eigen scroll; toevoegen achter de knop "Document toevoegen"; acties alleen bij het geopende document | B9, B10 |
| Notities | Veld heet "Titel"; Opslaan, "Niet opgeslagen" en Verwijderen in één voetregel, Verwijderen apart rechts | B11 |
| Bedrijfsdata | Kolommen: dataset, opgeslagen bereik, laatste import, feiten, actueel tot; lokale tijd; geen `published`; ESEF als één regel; de uitkomst van een handeling als statusregel met tijdstip, alleen na een import in deze sessie | B8, B8a |
| Snapshots | Peildatum en knop op één regel met één zin uitleg; lijst met datums in gewone notatie; detail als tabel; geen UUID in de gewone weergave | Snapshots (evaluatie), ui.md |
| Gegevens | Aandeel en rapportage-identiteit naast elkaar; EODHD-identifier als gewoon gegeven; UUID's ingeklapt onder "Technische ID's" | B3 |
| Beheer | Laatste back-up met tijdstip en soort als statusregel; kolom Soort; bevestigingsblok dat noemt wat verdwijnt; geen overloop op 375 px | B12, B13 |
| Toestanden | Leeg, laden, fout, bezig en "nog niet ingericht" per onderdeel; de inrichtingsstroom als reeks van zes standen plus de blokkade zonder EODHD-identifier | B5, B6 |

Wat bewust gelijk blijft: de functies, de API, de betekenis van statussen en de bestaande
meldingen waarop tests steunen.

## Voorgestelde wijzigingen aan ui.md

Dit zijn voorstellen; `ui.md` is niet gewijzigd.

### Tokens

| Token | Voorstel | Reden | Contrast |
|---|---|---|---|
| `--fs-1` … `--fs-6` | 12, 13, 14, 16, 20, 26 px | Een vaste schaal; `globals.css` gebruikt nu acht groottes. Tekst en tabellen gaan van 15 naar 14 px voor dichtere tabellen; leestekst van notitie en lezer blijft ruim | n.v.t. |
| `--border-strong` | `#748e98`, donker `#5f808b` | Rand van veld en lichte knop; `--border` haalt 1,4:1 op wit | 3,5:1 op wit, 3,1:1 op de paginakleur; donker 3,8:1 |
| `--warn-line`, `--err-line` | `#c9a94e` en `#d9a5a1`; donker `#7a6630` en `#6b3a37` | De rand van een aandachts- of foutblok was een losse kleur buiten de tokens | decoratief |
| `--brand` en `--on-brand` in donker | `#8fd0e2` met `#0d1a1f` | De primaire knop viel in donker weg tegen het vlak (1,7:1) | tekst op knop 10,4:1; knop op vlak 9,4:1 |

Palet, Inter, IBM Plex Mono, radius, ruimte en schaduw blijven gelijk. De bestaande
tekstparen halen 4,5:1; het laagste is `--ok` op `--ok-bg` met 4,65:1.

### Regels

- **Tabbladen in het dossier**: één onderdeel in beeld, alle onderdelen geladen, een eigen
  adres per onderdeel. Op een telefoon één horizontaal schuivende rij.
- **Eén primaire knop per onderdeel.** Een destructieve knop is nooit gevuld en staat apart;
  in een bevestigingsblok staat de veilige knop eerst en noemt de tekst wat verdwijnt.
- **Tabellen**: regel van ongeveer 38 px; de eenheid één keer in de kop van de kaart of de
  kolom; cijfers rechts in mono.
- **Periode in gewone notatie** ("30 dec 2024 – 28 dec 2025"). Dit vervangt de zin dat een
  periode of peildatum ISO mag blijven.
- **Begripsnamen in het Nederlands** in Te doen, Bevestiging en Snapshots ("Resultaat voor
  belasting"), niet de technische naam (`resultaat_voor_belasting`).
- **Grafiek**: staven beginnen bij nul; een grafiek heeft een toegankelijke naam met de
  waarden; kleur draagt geen betekenis zonder teken of tekst. Het scherm tekent alleen
  waarden die de API levert en rekent niets.
- **Uitkomst van een handeling**: één statusregel met tijdstip, alleen na een handeling in
  deze sessie.

### Componenten voor `ui.tsx`

Bevestigingsblok, statusregel met tijdstip, één hulpfunctie voor datum en tijd, tabbladen,
het blok Inrichten, verloopstaafjes en het dekkingsraster.

### Badges en woordenlijst

- Nieuwe badgeteksten: "klaar" (`badge-ok`), "nu" (`badge-info`), "geblokkeerd" (`badge-warn`).
- Nieuwe termen: **inrichten** (een dossier brengen tot het eerste snapshot), **verloop**
  (de waarden van één begrip over de boekjaren), **dekking** (per begrip en boekjaar of de
  waarde bruikbaar is), **slotkoers**, **telt / telt niet** (of een waarde in een nieuw
  snapshot komt), **Titel** (van een notitie; niet "Onderzoeksvraag").

## Bouwvolgorde

Kleine opdrachten, elk los te bouwen en te accepteren, één tegelijk. Volgorde herzien door
Erwin op 14 november 2026, na opdracht 1: eerst de zichtbare basis (tokens, kader en
aandelenlijst), daarna het dossier per onderdeel; de oude opdrachten 3 en 8 zijn gesplitst.

| # | Opdracht | Inhoud | Bevinding | Open vraag |
|---|---|---|---|---|
| 1 | Inrichten | Blok Inrichten in het overzicht; Te doen per oorzaak; geen "0 van 0"; kalender als één tabel met voorgevuld label. Gereleased in run 136 ([spec](../../.ai/features/.archive/redesign-1-inrichten/spec.md)) | B5, B6, B11a, F2 | 2–5 |
| 2 | Tokens en basis | Schaal, `--border-strong`, lijntokens, donkere primaire knop; één datumfunctie; `position: relative` op `.table-box` | B8a, B12 | 10 |
| 3 | Kader en aandelenlijst | Menu Aandelen en Beheer, Vergrendelen in de kop; aandelenlijst als één tabel met "Nieuw aandeel" als primaire knop, zonder paneel Details | B2, B3 | 9 |
| 4 | Dossier als tabbladen | Zeven tabbladen met adres per onderdeel, alle onderdelen geladen, telefoonrij | B4, B7a | — |
| 5 | Overzicht | Kerncijfers met verloop, dekking, Laatste notitie; tegels weg | B7 | 6, 11 |
| 6 | Bedrijfsdata | Nieuwe kolommen, lokale tijd, Nederlandse tekst, statusregel | B8 | — |
| 7 | Documenten en lezer | Breedte, afbreken, eigen scroll, toevoegen achter een knop | B9, B10 | — |
| 8 | Bevestiging | Tabel per boekjaar en het keuzeblok; een rustiger variant voor "Waarneming vastleggen" | — | — |
| 9 | Kleine schermen | Nieuw aandeel, Ontgrendelen, Gegevens, Notities, Snapshots | B1, B4a, B11 | 8 |
| 10 | Beheer | Statusregel, kolom Soort, bevestigingsblok | B13 | 7 |
| 11 | Koers en dividend | Leesroute op de lokale koersen en dividenden, met het dividend per jaar uit de backend; daarna de twee kaarten in het overzicht | F1 | 1 |

- Opdracht 2 gaat vóór de rest: elk later scherm gebruikt de tokens en de datumfunctie.
- Opdracht 4 raakt de tests die alle onderdelen tegelijk in beeld verwachten; de spec
  inventariseert die. De dossieronderdelen (5–8) komen daarna in hun eigen tabblad.
- Opdracht 11 is de enige met backendwerk en een nieuwe functie. Moet hij eerder klaar zijn
  (open vraag 1), dan kan hij direct na opdracht 5.
- Een regel die voor meerdere bronnen of onderdelen geldt, staat in de spec als één regel
  voor alle bronnen; run 136 had drie herstelrondes nodig voor de laadstand van Inrichten.

## Open vragen

1. **Koers en dividend zijn een nieuwe functie.** De oorspronkelijke ontwerpgrens was "geen
   nieuwe functies"; Erwin koos op 13 november 2026 voor A en B. Aanbeveling: als eigen
   opdracht 11 bouwen, vóór opdracht 8 van de todo (Ahold doorrekenen), en het dividend per
   jaar in de backend optellen.
2. **Boekjaarlabel voorvullen.** De evaluatie stelt het jaar van de einddatum voor. Dat is
   fout voor Ahold: 4 jan 2021 – 2 jan 2022 zou "2022" krijgen. Aanbeveling: het jaar waarin
   de meeste dagen van de periode vallen, bewerkbaar.
3. **Alle boekjaren in één keer bevestigen.** Het ontwerp toont één knop voor alle
   voorgestelde perioden; nu is er een knop per periode. Aanbeveling: één knop die de
   bestaande bevestiging per periode na elkaar aanroept en per regel de uitkomst toont.
4. **Verloop vraagt vijf bevestigde boekjaren.** Met twee bevestigde jaren toont het twee
   staafjes. Aanbeveling: stap 3 biedt alle ESEF-jaren aan; "klaar" blijft bij de twee laatste.
5. **Een ontbrekende EODHD-identifier is in de app niet te herstellen** (ASML). Aanbeveling:
   stap 1 noemt de oorzaak zonder knop; een formulier daarvoor is een eigen todo-regel.
6. **Laatste notitie in het overzicht** stond in de UI-spec maar is niet gebouwd.
   Aanbeveling: opnemen in opdracht 5, uit de lijst die Notities al laadt.
7. **Soort back-up** (dagelijks of handmatig) blijkt nu alleen uit de bestandsnaam.
   Aanbeveling: in opdracht 10 uit de bestandsnaam afleiden; een eigen veld in de API alleen
   als de naamgeving wijzigt.
8. **"Onderzoeksvraag" wordt "Titel".** Aanbeveling: wijzigen; het label stuurt nu naar één
   soort notitie.
9. **Inrichtingsstand per aandeel in de aandelenlijst.** Dat vraagt per aandeel extra
   leesrequests. Aanbeveling: nu niet.
10. **Tekst en tabellen naar 14 px.** Aanbeveling: doen, en na opdracht 2 op de laptop
    beoordelen of lezen prettig blijft; terug naar 15 px is één token.
11. **Kwaliteit van het aandeel** (marge, groei, rendement, schuld) is niet ontworpen: dat
    vraagt de rekenkern van fase 3. Het overzicht is in vakken ingedeeld, zodat kengetallen
    een eigen rij onder Kerncijfers kunnen krijgen.
