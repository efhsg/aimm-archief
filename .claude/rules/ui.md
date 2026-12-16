---
paths:
  - "frontend/**"
---

# Schermen en huisstijl

Eigenaar van de UI-regels voor elk scherm. Een `design.md` beschrijft één scherm en verwijst
hiernaar; een regel voor alle schermen komt hier. De techniek (gewone CSS, tokens, lettertypen)
staat in de [README → Huisstijl](../../README.md#huisstijl).

- **Tokens en klassen** uit `frontend/src/app/globals.css`; een nieuwe alleen als geen bestaande
  past. Geen inline `style`, behalve voor dynamische waarden.
- **Lettergrootte** alleen via `--fs-1` … `--fs-6`.
- **Componenten** uit `frontend/src/components/ui.tsx`; een element dat een regel uit dit bestand
  uitvoert (status, bedrag, datum, foutmelding, bevestiging) staat daar vanaf het eerste gebruik.
  Geen externe componentbibliotheek.
- **Badges alleen voor status**, in kleine letters; de tekst draagt de betekenis, niet alleen de
  kleur. `badge-ok` gereed, `badge-info` bezig, `badge-neutral` informatief, `badge-warn` vraagt
  aandacht, `badge-err` ontbreekt of mislukt. Aantallen, bron, valuta en notering zijn gewone tekst.
- **Mono** (`tabular-nums`) alleen voor getallen, identifiers en uitgelezen tekst.
- **Datum, tijd, periode, percentage en multiple** via de `format…`-functies uit `ui.tsx`, in
  lokale tijd. Schaal alleen voor weergave; een verschil tussen percentages staat in procentpunt.
- **Knoppen**: één primaire knop per onderdeel. Een destructieve knop is nooit gevuld en staat
  apart; in `ConfirmBlock` staat de veilige knop eerst en noemt de tekst wat verdwijnt.
- **Tabellen**: de eenheid één keer in de kop; cijfers rechts in mono.
- **Grafiek**: staven beginnen bij nul; een toegankelijke naam met de waarden; kleur draagt geen
  betekenis zonder tekst. Het scherm tekent alleen waarden die de API levert.
- **Geen ruwe API-waarden**: geen ISO-tijdstempels, Engelse statuswaarden of UUID's in de gewone
  weergave; een technisch ID hoort alleen in het onderdeel Gegevens van het dossier.
- **Begripsnamen** uit `frontend/src/generated/begrippen.json`, anders via `conceptName`; een
  onbekende sleutel blijft zichtbaar als sleutel.
- **Eén Nederlands woord per begrip**; menunaam en paginatitel gelijk. Bestaande meldingen blijven
  letterlijk, omdat tests en scripts erop steunen.

  | Term | Betekenis | Niet |
  |---|---|---|
  | aandeel | het effect dat Erwin volgt | effect |
  | notering | aandeel op één beurs, met ticker en valuta | listing |
  | dossier | alles over één aandeel, in tabbladen | aandeelpagina |
  | rapportage-identiteit | de ESEF-identifier (LEI) van de onderneming | ESEF-identiteit |
  | bevestigen | vaststellen welke waarde telt | goedkeuren, accepteren |
  | waarneming | een handmatig vastgelegde waarde met vindplaats | invoer, observatie |
  | keuze | de gekozen bron voor één combinatie | selectie |
  | snapshot | een onveranderlijke vastlegging van gekozen waarden | momentopname, versie |
  | verloop | de waarden van één begrip over de boekjaren | trend, historie |
  | dekking | per begrip en boekjaar of de waarde bruikbaar is | volledigheid |
  | peildatum | de datum waarop een snapshot betrekking heeft | referentiedatum |
  | bedrijfsdata | geïmporteerde koersen, dividenden, splitsingen, fundamentals en jaarverslagen | marktdata, brondata |
  | importeren | bedrijfsdata bij een leverancier ophalen en opslaan | synchroniseren, verversen |
  | intrekken | buiten werking zetten; blijft zichtbaar | verwijderen |
  | verwijderen | definitief weghalen, na bevestiging | wissen |

- **Ingeklapt**: een sectie die niet het antwoord is, staat dicht met kop, één titelregel en een
  pijltje; ze opent vanzelf als ze aandacht vraagt.
- **Toestanden**: laden als `role="status"`; een fout als `alert` binnen alleen het onderdeel, met
  **Opnieuw proberen**; een lege lijst met kop, één zin en zo nodig één knop. De uitkomst van een
  handeling is één `StatusLine` met tijdstip.
- **Breedte en bediening**: elk scherm werkt op 375 en 1280 px, licht en donker, zonder horizontaal
  scrollen van de pagina; tabellen scrollen in `table-box`. Klikdoelen minstens 44 px (in een rij
  32 px), een zichtbare focusring en tekstcontrast 4,5:1.
- **Taakgericht**: een onderdeel dat een volgende stap blokkeert, zegt welke stap en waar die
  begint; een melding noemt de oorzaak, niet alleen het gevolg.

## Inrichten

Zonder snapshot loopt de route in Overzicht van **Onderneming herkennen** via
**Bedrijfsdata importeren** tot **Eerste analyse opstellen**. De kop noemt het stapnummer en wie
aan zet is. Stap 2 omvat de marktgegevens en biedt bij een tekort herstel en **Toch verder**.
Bij ontbrekende waarden staan begrip, periode en een link naar **Documenten**, waar zoeken en
lezen plaatsvinden. Stap 3 toont de opgeslagen waarden met datum, bron en beperkingen vóór
de horizon, koopnorm en startknop. Vermeld dat AIMM bij de start verlopen gegevens kan verversen.
Alleen de startknop maakt achtereenvolgens het snapshot van vandaag en de analyse daarop. Te doen en de
tabbladtellers laten weg wat Inrichten nog regelt.
