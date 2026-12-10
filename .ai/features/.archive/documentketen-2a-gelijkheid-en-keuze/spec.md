# Documentketen 2a — gelijkheid en keuze

**Doel** — Opnieuw uitlezen van een document laat keuzes, documentwaarden en tekst staan. Stap 2a van de
[documentketen](../../../../ARCHITECTURE.md#documentketen) (B2, B3.1–2); stap 3 leest straks elk document
opnieuw uit en mag dan niets laten vervallen.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en [testing.md](../../../../.claude/rules/testing.md).
Waarnemingen blijven append-only; bestaande mechanismen in plaats van een tweede route; geen nieuwe weigering.

**Aanleiding.** Een figure-run vindt een waarde gelijk aan de actieve als waarde, valuta, periode **en positie**
gelijk zijn (`_same_figure`, `evidence/api.py:1158`). Schuift de regel van passage 40 naar 12, dan wordt de oude
waarneming ingetrokken als "vervangen" (`api.py:4275`) en vervalt de keuze erop (`completeness.py:968`). Een
documentkeuze hangt al aan het waarneming-ID (`origin`, `completeness.py:527`); een keuze hoeft dus niet om.
Het snapshot vergelijkt een gekozen documentbron ook op het bronpad (`completeness.py:1744`). De start van een
uitleesronde wist status, uitlezer, versie en aantal (`adapters/postgres.py:1866`); een mislukte ronde wist alle
passages (`postgres.py:1901`, via `api.py:4054`).

## Resultaat

1. **Gelijkheid zonder positie.** Een documentwaarde is dezelfde bij gelijk document, begrip, periode, waarde en
   valuta. Dan blijft de waarneming met haar ID actief en legt de herlevering (`evidence.figure_redeliveries`) de
   nieuwe positie vast, bij een som die van elke cel. Waar de vindplaats van een documentwaarde verschijnt
   (bronpad, link in Bevestiging, snapshotbron), geldt de laatst geleverde positie. *Erwin ziet na opnieuw
   uitlezen dezelfde keuze in Bevestiging; de link opent de regel op haar nieuwe plek.*
2. **Eén documentbron in het snapshot.** Een gekozen documentwaarde en dezelfde documentwaarde in de
   bevestiging zijn één bron als het waarneming-ID gelijk is, ook bij een ander bronpad. *Een nieuw snapshot
   noemt die documentbron één keer.*
3. **Vorige tekst blijft tot de nieuwe slaagt.** Start en mislukking van een ronde laten de passages en de
   uitkomst van de laatste geslaagde ronde (uitlezer, versie, aantal) staan; alleen een geslaagde ronde vervangt
   tekst en uitkomst in één transactie. De status en reden van de lopende of mislukte poging staan apart. *Het
   scherm Documenten toont zoals nu de status van de laatste poging; zoeken en links blijven werken na een
   mislukte poging.*

## Buiten deze opdracht

Tekst en anker per regel, notities, controle van links en de uitleesronde van een cijferrun (stap 2b);
voorbewerking en opnieuw uitlezen van bestaande documenten (stap 3).

## Meetbare acceptatie

- Een herlevering met verschoven positie houdt waarneming-ID en keuze; een andere waarde trekt de oude
  waarneming nog steeds in als "vervangen".
- Een mislukte ronde laat passages, uitlezer, versie en aantal van de vorige geslaagde ronde ongewijzigd.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- Ketenstap en map `documentketen-2a-gelijkheid-en-keuze`, naar het patroon van stap `documentverwijderen`: bij
  Ahold een synthetisch jaarverslag (tekst) met een afwijkende netto-omzet, een figure-run met een vaste lezer in
  plaats van het model, en een keuze op die documentwaarde. Dan opnieuw uitlezen met één passage extra vooraan
  en dezelfde figure-run één passage verder. Het log meldt: keuze-ID en waarneming-ID gelijk, positie +1, één
  documentbron in een nieuw snapshot. Daarna een uitleesronde die faalt; het log meldt dat aantal en passages
  gelijk bleven.

## Beoordeelbare acceptatie

Wie de vindplaats van een documentwaarde zoekt, vindt één plek die de laatste positie levert.

## Beschermde invarianten

- Geen UPDATE of DELETE op waarnemingen; oude snapshots houden inhoud en vingerafdruk.
- Alleen de laatst gestarte uitleesronde schrijft, zoals nu. Geen HTTP of LLM binnen een open transactie.
- Het scherm verandert niet, behalve dat de leesweergave de bewaarde tekst ook tijdens en na een mislukte poging
  toont, zodat links blijven werken.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie`. Erwin opent Bevestiging van Ahold en ziet de keuze uit het
log ongewijzigd; de link opent de gekozen regel.
