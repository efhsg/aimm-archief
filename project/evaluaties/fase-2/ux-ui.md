# Evaluatie fase 2 — UX/UI van de schermen

Onderdeel 2 van de [evaluatie van fase 2](../../opdrachten/evaluatie-fase-2.md).

**Beoordelaar:** Claude Code (Anthropic, Claude Opus 5.5, `claude-opus-5-5`), 13 november 2026.

**Getoetste versie:** `main` op `1a1c6841392bfa7278e5c16251c7a43c699cb76d`; `git status --short`
leeg bij de start. `origin/main` staat op `12ac8f9`; `1a1c684` voegt alleen de opdracht van deze
evaluatie en de todo toe (`*.md`). `aimm-dev` draait op `bfa31ff`; daarna kwam alleen Markdown.
De schermen op `aimm-dev` zijn dus dezelfde code als de getoetste versie.

**Werkwijze:** `aimm-dev` (<http://aimm-dev.localhost:8504>) in de ingebouwde browser, alleen
lezend: navigeren, openen, lezen, een notitie openen en de lezer bladeren. Erwin ontgrendelde zelf.
Elk scherm op 1280 en 375 px, licht en donker (emulatie van `prefers-color-scheme`). Maten en
overloop gemeten met JavaScript in de pagina; daarnaast de componenten in `frontend/src` en de
[UI-spec](../../../.ai/features/.archive/ui-huisstijl/spec.md) met haar
[verslag](../../../.ai/features/.archive/ui-huisstijl/implementation/report.md).
Screenshots staan in `artifacts/evaluatie-fase-2/` (buiten Git; 800 px brede opnamen van een
1280 px viewport).

**Beperkingen:**

- Geen eigen acceptatieomgeving. Schrijvende stromen (aandeel aanmaken, kalender bevestigen,
  waarneming of keuze vastleggen, snapshot maken, notitie opslaan, back-up en herstel) zijn niet
  uitgevoerd. Ze zijn beoordeeld uit de code en de vastgelegde browseruitvoer in het verslag van
  de UI-huisstijl. Een acceptatieomgeving via `worktree/create` is niet gestart: dat verplaatst de
  chat en voegt voor een leesbeoordeling weinig toe.
- Op `aimm-dev` heeft geen enkel aandeel een snapshot of een boekjaarkalender (zes keer
  `GET …/snapshots` → `[]`). Kerncijfers met waarden, de snapshotdetails en Bevestiging met
  combinaties, conflicten en keuzes zijn daarom niet in de browser gezien.
- Het canvas "AIMM schermen" is niet geopend; de vergelijking volgt de tekst van de UI-spec.
- Een foute sleutel op het ontgrendelscherm is niet geprobeerd; de melding komt uit de code.

## Conclusie

De huisstijl staat: tokens, kaarten, badges, typografie en de donkere modus zijn rustig en
consistent, en de meeste schermen volgen de spec. Het zwakke punt is taakgerichtheid. Een
dossier op `aimm-dev` laat niet zien wat Erwin als eerste moet doen. Bedrijfsdata toont
machine-uitvoer en een tegenstrijdige uitkomst. Daarnaast loopt Beheer op een telefoon
horizontaal over. Op 1280 px is de lezer te smal voor de tekst van een jaarverslag.

### De vijf belangrijkste bevindingen

1. **Dossier wijst de eerste stap niet aan** (B5, hoog): Ahold heeft data maar geen kalender;
   Te doen zegt "Niets vraagt nu een handeling" en de tegel toont `bruikbaar 0 / 0`.
2. **Bedrijfsdata spreekt zichzelf tegen en toont ruwe waarden** (B8, hoog): een import van
   vandaag staat naast de uitkomst "niet uitgevoerd", met ISO-tijden tot op de microseconde en
   het Engelse `published`.
3. **Te doen noemt een gevolg in plaats van de oorzaak** (B6, middel): bij ASML vier keer
   "Importeer de bedrijfsdata", terwijl de import geblokkeerd is door een ontbrekende
   EODHD-identifier.
4. **Beheer loopt over op een telefoon** (B12, middel): een verborgen kolomkop ontsnapt uit het
   tabelvak; de pagina wordt 510 px breed bij een viewport van 375 px.
5. **Lezer te smal en de vaste sectienavigatie te hoog op een telefoon** (B9 en B4, middel):
   regels van het jaarverslag worden afgesneden; op 375 px bedekt de navigatie 165 px.

## Bevindingen per scherm

Ernst: **hoog** = Erwin loopt vast of trekt een verkeerde conclusie; **middel** = werkt, maar
kost merkbaar tijd of verwart; **laag** = afwerking.

### Kader en ontgrendelen

**B1 — Ontgrendeltekst noemt een worktree** (laag).
Vindplaats: `frontend/src/components/unlock-form.tsx:42`. Screenshot:
`01-ontgrendelen-1280-licht.jpg`, `02-ontgrendelen-375-donker.jpg`.
Op `aimm-dev` staat "De sleutel staat als AIMM_API_KEY in de .env van deze worktree." `aimm-dev`
is de hoofdmap, geen worktree. Daarboven staat al de paginakop "AIMM / Aandelen en hun
identiteit.", terwijl de lijst nog niet zichtbaar is.
Gevolg: kleine verwarring bij elke nieuwe sessie. Voorstel: "De sleutel staat als `AIMM_API_KEY`
in de `.env` van deze installatie." en de paginakop pas na ontgrendelen tonen.

**B2 — Menu markeert geen pagina binnen een dossier** (laag).
Vindplaats: `frontend/src/components/site-header.tsx:31` (`pathname === item.href`).
Screenshot: `07-dossier-ahold-1280-licht.jpg`.
Op `/aandelen/<id>` is geen menu-item actief; het dossier hoort bij Aandelen.
Gevolg: geen plaatsbepaling in het menu; het kruimelpad vangt dit deels op. Voorstel: Aandelen
actief voor `/aandelen/*` behalve `/aandelen/nieuw`.

Goed: logo, kop en menu volgen de spec, ook in donker (logo en links in de infokleur). De
focusring is zichtbaar. Geen voettekst.

### Aandelenlijst

**B3 — Dubbele knoppen en technische ID's** (middel).
Vindplaats: `frontend/src/components/securities-view.tsx:126-133`,
`frontend/src/components/security-detail.tsx:91-103`. Screenshot: `03-aandelen-1280-licht.jpg`,
`04-aandelen-375-licht.jpg`.
De paginakop herhaalt Nieuw aandeel en Beheer uit het menu. Op 375 px staan die met Vergrendelen
als drie knoppen over de volle breedte bovenaan; de lijst begint pas op 380 px. Details toont
`ID`, `Onderneming-ID` en `Notering-ID` als UUID's, terwijl kerninformatie zoals de rapportage-
identiteit of het aantal documenten ontbreekt. Ook het proefaandeel "Overlevingsproef
20261101T000133Z" (Fictief) staat tussen de echte aandelen.
Gevolg: op een telefoon eerst scrollen; Details helpt niet bij het kiezen van een aandeel.
Voorstel: in de paginakop alleen Vergrendelen (klein); UUID's naar het onderdeel Gegevens in het
dossier of inklapbaar; het proefaandeel van `aimm-dev` verwijderen (aparte, bewuste handeling van
Erwin).

Goed: lijst en Details naast elkaar op 1280 px en onder elkaar op 375 px, zonder overloop; de
link "Dossier <naam>" opent het dossier direct.

### Nieuw aandeel

**B4a — Menunaam en paginatitel verschillen** (laag).
Vindplaats: menu "Nieuw aandeel", kop "Aandeel aanmaken". Screenshot:
`05-nieuw-aandeel-375-licht.jpg`, `06-nieuw-aandeel-1280-donker.jpg`.
Gevolg: gering. Voorstel: één term, bijvoorbeeld "Nieuw aandeel" ook als kop.

Goed: de twee genummerde kaarten "1 Zoeken" en "2 Gegevens" volgen de spec; de hulptekst bij
Koerseenheid legt pence uit. Zoeken is niet uitgevoerd, omdat het de leverancier aanroept.

### Dossieroverzicht

**B4 — Vaste sectienavigatie bedekt op een telefoon een vijfde van het scherm** (middel).
Vindplaats: `frontend/src/app/globals.css:921` (`.section-nav`, `position: sticky`).
Screenshot: `11-dossier-top-375-donker.jpg`.
Op 375 px lopen de zeven pillen terug over drie regels; de navigatie blijft 165 px hoog in beeld
(gemeten in het verslag van de UI-huisstijl; hier visueel bevestigd). De dossierpagina is 8.516 px lang.
Gevolg: bij elk onderdeel minder leesruimte, juist bij lezer en editor. Voorstel: op een telefoon
één horizontaal scrollende rij pillen, of de navigatie daar niet vast.

**B5 — Het dossier wijst de eerste stap niet aan** (hoog).
Vindplaats: `frontend/src/components/dossier-overview.tsx:199` en `:284`,
`frontend/src/components/security-confirmation.tsx:82`. Screenshot:
`07-dossier-ahold-1280-licht.jpg`, `12-dossier-1280-donker.jpg`.
Ahold Delhaize heeft vandaag geïmporteerde ESEF- en EODHD-data, maar geen boekjaarkalender. Te
doen zegt: "Niets vraagt nu een handeling. Dat zegt niets over volledigheid: 0 van 0 combinaties
hebben nog geen bruikbare waarde." De tegels tonen `—`, `—`, `bruikbaar 0 / 0` en Te doen `0`.
De ontbrekende kalender blokkeert alles, maar is geen punt in Te doen. Zonder kalender zijn er
geen combinaties, dus meldt de telling "0 van 0".
Gevolg: Erwin ziet een leeg dossier zonder aanwijzing. Hij moet zelf weten dat de volgorde
kalender → bevestiging → snapshot is. Dit is de belangrijkste reden dat de kerncijfers op
`aimm-dev` nog nergens gevuld zijn.
Voorstel: een ontbrekende boekjaarkalender als punt in Te doen, met de actie "Naar
Bevestiging". Bij nul combinaties geen telling, maar "Bevestig eerst de boekjaarkalender". Dit
raakt de regel van de spec dat Te doen alleen punten van de onderdelen toont; Bevestiging moet
het punt dus zelf doorgeven.

**B6 — Te doen noemt het gevolg in plaats van de oorzaak** (middel).
Vindplaats: `frontend/src/components/company-data.tsx:79`. Screenshot:
`14-te-doen-asml-1280-donker.jpg`.
Bij ASML staan vier punten "Importeer de bedrijfsdata vanuit dit dossier." (Koersen, Dividenden,
Splitsingen, Fundamentals) en één punt voor de rapportage-identiteit. Importeren kan niet:
Bedrijfsdata meldt per regel "geblokkeerd — Geen geldige EODHD-identifier". De ontbrekende
EODHD-identifier is zelf geen punt.
Gevolg: Erwin volgt de actie, komt bij een geblokkeerde knop en moet de echte oorzaak zelf
zoeken. Voorstel: bij een geblokkeerde dataset de blokkade als reden doorgeven en de vier
datasets samenvoegen tot één punt; de ontbrekende EODHD-identifier als eigen punt met "Naar
Gegevens".

**B7 — Tegel Gegevens zet het woord in mono** (laag).
Vindplaats: `frontend/src/components/dossier-overview.tsx:284` (`tile-value mono`).
De spec vraagt mono voor getallen; nu staat ook "bruikbaar" groot in Plex Mono. Voorstel: label
in gewone tekst, alleen `0 / 0` in mono.

**B7a — Actieve sectie loopt achter bij scrollen** (laag).
Screenshot: `09-documenten-lezer-1280-licht.jpg` (Bevestiging actief terwijl Documenten in beeld
is), `13-notitie-editor-1280-donker.jpg` (Documenten actief bij Notities).
Na een ankerklik klopt de markering (verslag UI-huisstijl); bij gewoon scrollen niet. Gevolg:
gering. Voorstel: de sectie markeren waarvan de kop als laatste onder de navigatie doorging.

### Bedrijfsdata en import

**B8 — Uitkomst spreekt de import tegen; ruwe machinewaarden** (hoog).
Vindplaats: `frontend/src/components/company-data.tsx:202-217`. Screenshot:
`08-bedrijfsdata-1280-licht.jpg`.
Bij Ahold staat per dataset bijvoorbeeld "2026-11-13T14:01:47.627085Z · published · 1280 feiten ·
actueel 2026-11-14T14:01:47.627085Z · opgeslagen bereik 2021-11-15 – 2026-11-12", met in de
kolom Uitkomst "niet uitgevoerd". Die uitkomst betekent "in deze paginasessie niet gestart"; de
import van 14:01 is wel geslaagd. Verder: Engelse `published`, tijden in UTC tot op de
microseconde, "actueel" gevolgd door een tijdstip (bedoeld is "actueel tot"), en bij ESEF vijf
regels met dezelfde opbouw.
Gevolg: Erwin leest dat de import niet is uitgevoerd, of kan de stand niet snel lezen. Dat
ondermijnt het vertrouwen in de lokale data, de kern van fase 2.
Voorstel: Uitkomst leeg laten tot er in deze sessie een import is; "Laatste import" als
`13 nov 2026, 15:01` (lokale tijd, zoals bij documenten en notities); `published` weglaten of als
"gepubliceerd" (spec: gewone tekst); "actueel tot 14 nov 2026"; ESEF-rapportages als compacte
lijst "boekjaar 2025 · 39 feiten".

**B8a — Drie datumnotaties** (laag).
Vindplaats: `backups-view.tsx:167` (`13-11-2026, 04:05:43`), `security-notes.tsx:37` en
`security-documents.tsx:104` (`12 nov 2026, 14:06`), `company-data.tsx:202` (ISO). Screenshot:
`08-bedrijfsdata-1280-licht.jpg`, `15-beheer-1280-donker.jpg`.
Voorstel: één hulpfunctie met `dateStyle: "medium", timeStyle: "short"` voor alle schermen.

### Documenten en lezer

**B9 — Lezer te smal; regels van een jaarverslag afgesneden** (middel).
Vindplaats: `frontend/src/app/globals.css:1180` (`.reader-pdf { white-space: pre }`) in de
rechterkolom van de documentenlijst. Screenshot: `09-documenten-lezer-1280-licht.jpg`,
`10-lezer-pagina3-afgesneden-1280-licht.jpg`.
Op 1280 px krijgt de lezer de helft van de kaart (ongeveer 580 px), met 13 px mono. Pagina 3 van
het Ahold-jaarverslag heeft twee kolommen tekst; elke regel loopt rechts buiten beeld en vraagt
horizontaal scrollen. De linkerkolom met één document blijft grotendeels leeg.
Gevolg: lezen en citeren uit het jaarverslag, de kern van het dossier, is moeizaam.
Voorstel: bij een open lezer de lijst smaller maken (bijvoorbeeld 1/3 – 2/3) of de lezer over
de volle breedte onder de lijst plaatsen; een vaste hoogte met eigen verticale scroll, zodat de
paginabalk in beeld blijft.

**B10 — Toevoegformulieren nemen veel ruimte en tonen browsertekst** (laag).
Screenshot: `09-documenten-lezer-1280-licht.jpg`, `13-notitie-editor-1280-donker.jpg`.
De twee formulieren staan, zoals de spec vraagt, altijd open onder de lijst. Het native
bestandsveld toont de taal van de browser ("Choose File / No file chosen" in deze Chromium).
Voorstel: geen wijziging nodig voor de spec; bij een volgende aanpassing de formulieren achter
een knop "Document toevoegen".

Goed: lijst als `ul` met brontype als tekst en de badge "extractie gereed"; Verwijderen vraagt
een bevestiging met "kan niet ongedaan worden gemaakt"; lezer met Vorige, paginaveld, totaal en
"Fysieke pagina in de PDF".

### Notities

Goed: zoekveld, Nieuwe notitie, lijst links en editor rechts; werkbalk, "Bron invoegen" en de
bronverwijzing als link naar het document en de pagina volgen de spec, ook in donker.
Screenshot: `13-notitie-editor-1280-donker.jpg`.

**B11 — Titelveld heet "Onderzoeksvraag"** (laag).
Vindplaats: `frontend/src/components/note-editor.tsx`. De lijst toont hetzelfde veld als titel.
Gevolg: gering; het label stuurt wel naar één soort notitie. Voorstel: "Titel" of
"Onderzoeksvraag (titel)"; besluit van Erwin.

Niet beoordeeld in de browser: opslaan, het conflict en "Niet opgeslagen" (schrijvend).

### Bevestiging en kalender

**B11a — Kalender vraagt per periode een zelf getypt label** (middel).
Vindplaats: `frontend/src/components/fiscal-calendar.tsx:54`. Screenshot:
`07-dossier-ahold-1280-licht.jpg`, `11-dossier-top-375-donker.jpg`.
Ahold toont zes ESEF-jaarperioden, elk met een leeg veld "Bijvoorbeeld 2025" en een knop "Periode
bevestigen". De eerste periode is 2019-12-30 tot en met 2021-01-03 (een jaar van 53 weken). De
placeholder is bij elke regel gelijk en het label moet zes keer worden getypt. Op 375 px vult
dit ruim een schermhoogte.
Gevolg: veel handwerk vóór het eerste snapshot, met kans op een verkeerd label.
Voorstel: het jaar van de einddatum als voorgevuld voorstel (bewerkbaar), en zichtbaar welk
boekjaar de kerncijfers nodig hebben (de twee laatste).

Niet in de browser gezien: combinaties met status, bronwaarden, conflict, waarneming en keuze. De
teksten in de code zijn begrijpelijk ("Een gekozen EODHD-waarde telt in een snapshot alleen als
een documentwaarde gelijk is."); "Kalendertekorten" en "combinaties" blijven vaktaal.

### Snapshots

Op `aimm-dev` alleen de lege toestand: Peildatum, **Snapshot maken**, de uitleg over de
peildatum en "Nog geen snapshots." Die uitleg ("Het snapshot gebruikt de huidige bevestiging en
keuzes, ook bij een eerdere peildatum.") is juist maar abstract.
Gevolg: Erwin weet niet welke peildatum hij moet kiezen. Voorstel: de peildatum standaard op
vandaag zetten en de uitleg verkorten tot wat de keuze verandert.
De gevulde weergave (Kerncijfers, tegels, opgenomen waarden) is alleen bekend uit de
browseruitvoer van de UI-huisstijl: "92.352 mln EUR · ESEF" en de tegels gelijk aan de tabel.
Dat volgt de spec.

### Back-ups (Beheer)

**B12 — Pagina loopt horizontaal over op een telefoon** (middel).
Vindplaats: `frontend/src/app/globals.css:193` (`.visually-hidden { position: absolute }`) en
`:726` (`.table-box` zonder `position: relative`); de verborgen kop "Actie" in
`frontend/src/components/backups-view.tsx:157`. Screenshot: `16-beheer-375-licht-overloop.jpg`.
Gemeten op 375 px: `scrollWidth` 510, `innerWidth` 510. De verborgen tekst ontsnapt uit het
scrollende tabelvak, zodat de hele pagina breder wordt en de browser uitzoomt. Het dossier heeft
dit niet (`scrollWidth` 375). De acceptatieproef van de UI-huisstijl mat alleen het dossier op
overloop.
Gevolg: op een telefoon is Beheer verkleind en schuift de pagina zijwaarts. Voorstel:
`position: relative` op `.table-box` (één regel CSS); controleer daarna alle tabellen op 375 px.

**B13 — Oude taakstatus oogt als nieuwe melding; herstelhorizon is vier dagen** (middel).
Vindplaats: `frontend/src/components/backups-view.tsx:134` en de tabel. Screenshot:
`15-beheer-1280-donker.jpg`.
Bij het openen staat "Back-up (aimm-20261113T030543Z-manual.dump) gereed.", een taak van vannacht
04:05. De tabel heeft 30 regels, waarvan 26 handmatig en 4 dagelijks; de oudste is van 9
november. Handmatig of dagelijks blijkt alleen uit de bestandsnaam. De uitleg belooft "de
database en de documenten", maar de tabel toont alleen databasedumps.
Gevolg: Erwin denkt dat er net iets is gebeurd. Hij ziet ook niet dat handmatige back-ups de
dagelijkse verdringen: terugzetten kan nu maar vier dagen terug. Dat laatste is ook een
functionele vraag voor `functionaliteit.md` en de samenvatting.
Voorstel: taakstatus met tijdstip ("Laatste taak: back-up gereed om 04:05") of alleen tonen na
een eigen actie; een kolom Soort (dagelijks/handmatig); bewaarregel per soort laten beoordelen
(besluit); in de uitleg zeggen waar de documentback-up staat.

Goed: herstel vraagt een omkaderde bevestiging met **Bevestig herstel** in foutkleur (uit de
code en eerdere proeven); Back-up maken staat in de kop van de kaart.

## Wat goed is

- De huisstijl is consistent over alle schermen: tokens, kaarten, badges in kleine letters,
  Inter met Plex Mono voor identifiers. Licht en donker zijn beide rustig en goed leesbaar;
  het verslag van de UI-huisstijl toont 4,5:1 voor alle tekstparen.
- Lege toestanden en laadtoestanden volgen het patroon van de spec (kop, één zin, grijze regels).
- Geen horizontale overloop op ontgrendelen, aandelenlijst, nieuw aandeel en dossier op 375 px.
- Destructieve acties (document verwijderen, herstel) vragen een bevestiging met gevolg.

## Voorstellen, geordend

| # | Voorstel | Bevinding | Soort | Vóór opdracht 5? |
|---|---|---|---|---|
| 1 | Eerste stap zichtbaar maken: kalender als Te doen-punt, geen "0 van 0", oorzaak vóór gevolg | B5, B6 | opdracht (klein, frontend) | ja: zonder dit blijft het dossier leeg in gebruik |
| 2 | Bedrijfsdata leesbaar maken: uitkomst, lokale tijd, Nederlandse termen, compacte ESEF-regels | B8, B8a | opdracht of todo-regel | ja |
| 3 | `position: relative` op `.table-box`; alle tabellen op 375 px nalopen | B12 | todo-regel | nee, wel snel |
| 4 | Lezer breder en met eigen verticale scroll | B9 | todo-regel | bij voorkeur, voor het documentwerk van opdracht 5 |
| 5 | Sectienavigatie op een telefoon één rij of niet vast | B4 | todo-regel | nee |
| 6 | Kalenderlabel voorvullen met het jaar van de einddatum | B11a | todo-regel | nee |
| 7 | Back-ups: taakstatus met tijd, kolom Soort, bewaarregel | B13 | besluit + todo-regel | bewaarregel: besluit van Erwin |
| 8 | Kleine teksten: ontgrendeltekst, menunaam, "Onderzoeksvraag", mono-label, actief menu, dubbele knoppen, UUID's in Details | B1–B3, B4a, B7, B11 | todo-regel (verzamel) | nee |
