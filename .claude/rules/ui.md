---
paths:
  - "frontend/**"
---

# Schermen en huisstijl

Eigenaar van de UI-regels. Een spec die een scherm wijzigt, verwijst hiernaar en kopieert
niets; een nieuwe regel komt hier. De techniek (gewone CSS, tokens, lettertypen) staat in de
[README → Huisstijl](../../README.md#huisstijl). Het ontwerp staat in het canvas "AIMM schermen"
(<https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr>); bij verschil gelden deze regels. De
oorspronkelijke uitwerking staat in de gearchiveerde
[UI-spec](../../.ai/features/.archive/ui-huisstijl/spec.md).

- **Tokens en klassen.** Gebruik de tokens en klassen uit `frontend/src/app/globals.css`; voeg
  alleen een token of klasse toe als geen bestaande past. Geen inline `style`, behalve voor
  dynamische waarden. Kleuren staan alleen in de tokenblokken.
- **Lettergrootte** alleen via `--fs-1` … `--fs-6` (12, 13, 14, 16, 20 en 26 px).
- **Kader**: hoofdmenu Aandelen en Beheer; Vergrendelen in de kop. Vóór het ontgrendelen geen
  menu en geen paginakop: alleen de kaart Ontgrendelen.
- **Componenten.** Gebruik de componenten uit `frontend/src/components/ui.tsx` (zoals `Badge`,
  `Loading` en `Empty`); maak een nieuwe pas als geen bestaande past, en zet die daar zodra
  een tweede scherm hem nodig heeft. Een element dat een regel uit dit bestand uitvoert
  (status, bedrag, datum, foutmelding, destructieve bevestiging), staat al bij het eerste
  gebruik in `ui.tsx`. Geen externe componentbibliotheek.
- **Badges alleen voor status**, in kleine letters; de tekst draagt de betekenis, niet alleen
  de kleur. Aantallen, brontype, valuta, notering, "actueel" en "gepubliceerd" zijn gewone tekst.

  | Badge | Teksten |
  |---|---|
  | `badge-ok` | bevestigd, extractie gereed, rapportage-identiteit bevestigd, klaar, q gehaald |
  | `badge-info` | leidend, extractie bezig, wordt gelezen, nu, wordt opgesteld, stap 2 van 4 |
  | `badge-neutral` | één bron, Fictief, niet van toepassing |
  | `badge-warn` | laatste poging, keuze nodig, conflict, geen tekst, verouderd, ingetrokken, onvolledig, geblokkeerd, q niet gehaald, conditioneel, geen oplossing in het interval, kasbrug wijkt af |
  | `badge-err` | ontbrekend, ongeldig, mislukt, ontbreekt |

  “niet in deze versie” is gewone tekst.

- **Mono** (IBM Plex Mono, `tabular-nums`) alleen voor getallen, identifiers (ISIN, LEI,
  ticker, bestandsnaam van een back-up) en uitgelezen tekst; niet voor labels of zinnen.
- **Datum en tijd** via `formatDateTime` ("13 nov 2026, 15:01") en `formatDate`
  ("13 nov 2026") uit `ui.tsx`, in lokale tijd; een tijdstip van vandaag via `formatTime` ("22:53"). Een **periode** via `formatPeriod`
  ("30 dec 2024 – 28 dec 2025").
- **Percentages en multiples** via `formatPercent` en `formatMultiple` uit `ui.tsx`.
  Schaal alleen voor weergave. Een verschil tussen percentages staat in procentpunt (pp).
- **Knoppen**: één primaire knop per onderdeel. Een destructieve knop is nooit gevuld en staat
  apart; in een bevestigingsblok (`ConfirmBlock`) staat de veilige knop eerst en noemt de tekst
  wat verdwijnt.
- **Tabellen**: regel van ongeveer 38 px; de eenheid één keer in de kop; cijfers rechts in mono.
- **Grafiek**: staven beginnen bij nul; een grafiek heeft een toegankelijke naam met de waarden;
  kleur draagt geen betekenis zonder teken of tekst. Het scherm tekent alleen waarden die de API
  levert en rekent geen nieuwe waarden uit.
- **Geen ruwe API-waarden op het scherm**: geen ISO-tijdstempels, Engelse statuswaarden
  (`published`) of UUID's in de gewone weergave. Vertaal ze naar Nederlandse tekst; een
  technisch ID hoort alleen bij Gegevens.
- **Begripsnamen in het Nederlands** komen voor catalogusbegrippen uit de Evidence-catalogus,
  via `frontend/src/generated/begrippen.json`. Voor andere termen levert `conceptName` in
  `frontend/src/components/dossier-overview.tsx` de naam. Een onbekende sleutel blijft zichtbaar als sleutel.
- **Nederlandse termen, één woord per begrip**: menunaam en paginatitel gelijk; bestaande
  meldingen blijven letterlijk, omdat tests en scripts erop steunen. Nieuwe teksten volgen de
  woordenlijst hieronder; een bestaande afwijking verandert alleen binnen een opdracht die dat
  scherm raakt.

  | Term op het scherm | Betekenis | Niet |
  |---|---|---|
  | aandeel | het effect dat Erwin volgt | effect (behalve het veld in Nieuw aandeel) |
  | notering | aandeel op één beurs, met ticker en valuta | listing |
  | dossier | alles over één aandeel, in tabbladen | aandeelpagina |
  | inrichten | een dossier brengen tot het eerste snapshot | — |
  | rapportage-identiteit | de ESEF-identifier (LEI) van de onderneming | ESEF-identiteit; ESEF-identifier in nieuwe tekst |
  | boekjaren | de boekjaren uit ESEF en aanvullende jaarrijen uit EODHD met hun label | boekjaarkalender, kalender |
  | bevestiging, bevestigen | vaststellen welke waarde telt | goedkeuren, accepteren |
  | waarneming | een handmatig vastgelegde waarde met vindplaats | invoer, observatie |
  | keuze | de gekozen bron voor één combinatie | selectie |
  | snapshot | een onveranderlijke vastlegging van gekozen waarden | momentopname, versie |
  | analyse | een opgeslagen run | — |
  | variant | een analyse afgeleid van een andere, met gewijzigde invoer en reden | — |
  | verloop | de waarden van één begrip over de boekjaren | trend, historie |
  | dekking | per begrip en boekjaar of de waarde bruikbaar is | volledigheid (van de gegevens) |
  | telt, telt niet | of een waarde in een nieuw snapshot komt | — |
  | peildatum | de datum waarop een snapshot betrekking heeft | referentiedatum |
  | Titel | de naam van een notitie | Onderzoeksvraag |
  | bedrijfsdata | geïmporteerde koersen, dividenden, splitsingen, fundamentals en ESEF | marktdata, brondata |
  | importeren | bedrijfsdata bij een leverancier ophalen en opslaan | synchroniseren, verversen |
  | toevoegen, ophalen | een document uploaden, of van een URL halen | importeren (voor documenten) |
  | intrekken | een waarneming of keuze buiten werking zetten; blijft zichtbaar | verwijderen |
  | verwijderen | definitief weghalen, na bevestiging | wissen |
  | Gegevens | alleen het dossieronderdeel met aandeel en rapportage-identiteit | voor bruikbaarheid of controle (zeg "bruikbaar" of "Bevestiging") |
- **Tabbladen in het dossier**: één onderdeel in beeld; alle onderdelen blijven geladen, de
  andere staan verborgen. Het adres is de hash (`/aandelen/<id>#bevestiging`). Op een telefoon
  is het één rij die zelf horizontaal schuift.
- **Ingeklapte secties**: een sectie die niet het antwoord is, staat dicht met een titelbalk:
  kop, één titelregel uit opgeslagen waarden (afgekapt met ‘…’, op een telefoon onder de kop) en
  een pijltje; klikdoel minstens 56 px. Ze opent vanzelf als ze aandacht vraagt, met haar
  statusbadge vooraan de titelregel. Wat Erwin klapt, blijft tot hij het tabblad verlaat.
  Een keuzetabel met meer dan één rij per groep toont eerst de eerste primaire rij; de rest
  staat achter de tekstknop ‘{n} andere … tonen’ met `aria-expanded`; een gekozen rij blijft
  zichtbaar.
- **Toestanden**: laden als `role="status"` met grijze regels; een fout als `alert` binnen
  alleen het onderdeel, met **Opnieuw proberen**; een lege lijst als blok met kop, één zin en
  zo nodig één knop. De uitkomst van een handeling is één statusregel met tijdstip
  (`StatusLine`); een oudere uitkomst alleen met haar tijdstip.
- **Breedte en bediening**: elk scherm werkt op 375 en 1280 px, licht en donker, zonder
  horizontaal scrollen van de pagina; tabellen scrollen in hun eigen `table-box`. Klikdoelen
  minstens 44 px (kleine knoppen in een rij 32 px), een zichtbare focusring op elk bedienbaar
  element, en tekst haalt 4,5:1 contrast.
- **Taakgericht**: een onderdeel dat een volgende stap blokkeert, zegt welke stap dat is en
  waar die begint; een melding noemt de oorzaak, niet alleen het gevolg.
