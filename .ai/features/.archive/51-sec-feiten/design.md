# Design SEC-feiten

Bij een verschil wint de [spec](spec.md); [ui.md](../../../../.claude/rules/ui.md) wint voor tokens, componenten en
tekst. Geen nieuw element.

## Bevestiging

De tabel heeft nu de kolommen ESEF, EODHD en Document (`SOURCES`, `COLUMN` in `security-confirmation.tsx`). Er komt
een kolom "SEC" tussen ESEF en EODHD, alleen als het effect SEC-waarden heeft; anders blijft de tabel zoals nu. De
bronnaam bij een waarde en in een melding is "SEC". Een bewezen 0 toont als gewone waarde 0; de vindplaats noemt de
10-K (accession).

## Dossier

De importstappen van de dossierknop en hun voortgang noemen na de EODHD-datasets "SEC-feiten" met dezelfde opmaak als
de andere stappen. Een overgeslagen stap toont haar reden ("geen CIK" of "geen 10-K") als gewone tekst, zoals een
overgeslagen EODHD-dataset nu.
