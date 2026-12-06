# Design één bron voor begrippen

Bij een verschil wint de [spec](spec.md); [ui.md](../../../../.claude/rules/ui.md) wint voor tokens, componenten en
tekst.

Geen schermwijziging. Elk scherm dat een begrip toont (Te doen, Bevestiging, Snapshots, Analyse, Documenten,
Document verwijderen), blijft er hetzelfde uitzien. `ConceptLabel` en `conceptName` houden hun gedrag: de
Nederlandse naam, of de sleutel in mono als de naam onbekend is. Alleen de herkomst van de naam van een
catalogusbegrip verandert: die komt uit `frontend/src/generated/begrippen.json`.

De enige zichtbare tekstwijzigingen zijn de twee bestaande meldingen over marktgegevens (spec, resultaat 4): de
weigering van de eerste analyse en de reden van de marktimporttaak. Die gebruiken de schermnamen van de marktbegrippen
uit de catalogus, zoals "Aandelenrisicopremie" in plaats van "ERP".
