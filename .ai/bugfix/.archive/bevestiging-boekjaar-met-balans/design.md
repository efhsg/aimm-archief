# Design Bevestiging: een boekjaar met zijn balans

**Ontwerp:** dit bestand; het [rapport](report.md) wint. Stijl, tokens en badges:
[ui.md](../../../../.claude/rules/ui.md). Geen artboard: alleen welke regels een bestaand filter toont, en de datum
achter een stand onder een boekjaarfilter.

## Wat de belegger hier wil

Per boekjaar in één blik zien wat AIMM heeft: wat er in het jaar gebeurde (stromen) en hoe de balans er aan het
einde voor stond (standen).

## Toon

De keuzes blijven: "Boekjaar {label}" per boekjaar (nieuwste eerst, standaard het nieuwste), "Aandacht nodig" en
"Alles".

| Filter | Toont |
|---|---|
| Boekjaar {label} | stromen over dat boekjaar en standen op de einddatum ervan |
| Aandacht nodig | ongewijzigd |
| Alles | ongewijzigd |

## In de tabel

Geen nieuwe kolom, badge of tekst. Een stand staat met zijn bestaande regel in de tabel, ook onder een
boekjaarfilter met "op {datum}" achter het begrip (`formatDate`); een stroom blijft daar zonder jaar. De volgorde
blijft die van de API. "Geen combinaties bij dit filter." blijft de lege tekst.

## Telefoon

Op 375 px is de tabel gestapeld zoals nu (`table-stack`); de pagina scrollt niet horizontaal.
