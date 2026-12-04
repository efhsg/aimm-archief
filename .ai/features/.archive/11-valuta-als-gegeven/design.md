# Design Valuta als gegeven

Bij een verschil wint de [spec](spec.md); [ui.md](../../../../.claude/rules/ui.md) wint voor tokens, kaarten en tekst.
Geen nieuw scherm en geen nieuwe component.

- **Snapshot.** `conceptName` krijgt "Wisselkoers"; in Snapshots staat zij tussen de overige waarden, zoals de
  slotkoers, met valutapaar ("EUR → USD") en FX-datum als gewone tekst en de koers mono. De rekenvaluta is geen
  begrip: zij staat als gewone tekst bij het snapshot, met jaar en bron ("Rekenvaluta USD · boekjaar 2025 · ESEF").
- **Bevestiging.** "valuta EUR, rekenvaluta USD" en "rekenvaluta onbekend" komen van de API in de bestaande
  aandachtskolom; de status blijft de bestaande badge. Geen eigen opmaak.
- **Analyse en rapport.** P0, slotkoersen per boekjaar en koersbereik tonen de bestaande waarden in de rekenvaluta.
  De herkomst noemt oorspronkelijke koers, koerseenheid, valutapaar, koersdatum en FX-datum als gewone tekst,
  getallen in mono. "niet beschikbaar" met reden volgt de bestaande weergave van een ontbrekende multiple.
- **Eerste analyse mislukt.** "Wisselkoers ontbreekt…" volgt de bestaande mislukt-toestand: de link
  **Naar Bedrijfsdata** is primair, zoals bij "Marktgegevens ontbreken".
