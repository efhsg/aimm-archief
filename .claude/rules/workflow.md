# Werkwijze

## Samenwerking

Neem technische keuzes zelf; leg Erwin alleen scope, risico of iets onomkeerbaars voor.
Bouw alleen wat de centrale vraag van het [MVP](../../project/aimm_mvp.md) blokkeert; een
ontbrekend gegeven wordt analistinvoer met reden en bron, door een agent geschreven. De todo
houdt één regel per item, met link naar het verslag.
Een nieuwe regel vervangt een oude; `CLAUDE.md` en de regels zonder `ui.md` blijven samen
onder 8.000 tekens.

## Branches en worktrees

Code via een branch in een worktree die je met de PromptManager-tool maakt en verwijdert;
alleen `*.md` direct op `main`. Erwin commit code op `main` met `AIMM_OWNER=1`. Een agent zet die
marker alleen op zijn letterlijke verzoek. Push alleen `main`.

## Ontwikkelcyclus

Bouwen in een worktree, review door een andere sessie (`/review-changes`), herstel, en
`/merge-deploy` na Erwins akkoord. De opdracht staat gecommit op `main` vóór de bouw. Een
review zonder bevindingen gaat direct naar `/finalize-changes`; na herstel volgt geen tweede
review. Een spec past op één pagina, met doel, vereiste kwaliteit en bij rekenwerk de methode met bron bovenaan en de koppen
Resultaat, Meetbare acceptatie, Beoordeelbare acceptatie, Beschermde invarianten en
Acceptatietest eigenaar. De servercontroles draaien de verify-scripts uit Meetbare acceptatie;
de proef wacht op de proefdata, de eigenaar opent en kijkt. Elk resultaat zegt wat de eigenaar
daarna ziet. Een UI-wijziging krijgt in dezelfde commit `design.md`. Voor live-data begint
precies één regel onder Acceptatietest eigenaar (bij een bugfix onder Acceptatie) met
`` `sh scripts/verify-<naam>-live.sh --acceptatie` ``, zonder `--keep`. Voor live-data draait de
proef het script niet zelf; zij wacht op de regel PROEF EINDE in
`artifacts/acceptatie/verify-<naam>-live.log`, hooguit 55 minuten, en meldt anders 'proef niet
afgerond' met de laatste logregel. Een opdracht die de ketenproef uitbreidt, zet
haar map in de stappentabel van dat script.

Een spec gebruikt bestaande mechanismen in plaats van een tweede route en geeft een verwacht
getal een vindplaats en tolerantie; een eigen narekening is nooit een eis. Een nieuwe spec gaat
één keer door de specreviewlus (specreview 293, `/start-loop spec <map>`), nooit door een losse
review; de lus commit en pusht de spec zelf. Alleen Hoog en Midden houden haar tegen.

Financiële waarden: begrip, periode,
[valuta](../../project/aimm_canonical_validatie.md#besluit-valuta-erwin-4-december-2026) en herkomst exact; tussen bronnen mag een waarde 0,5%
afwijken. Voor de aandelenstand op de peildatum geldt het
[besluit over de EODHD-kwartaalstand](../../project/aimm_canonical_validatie.md#datatypes-en-precisie).
Bij verschil beslist de bronvolgorde ESEF > SEC > document > EODHD (besluit D2); het verschil is een melding.

## Lus van PromptManager

De lus bouwt `.ai/features/<naam>/spec.md` of `.ai/bugfix/<naam>/report.md` op
`delivery/run-<n>-<naam>` tot en met `scripts/release.sh`.
Een fout in PromptManager wordt een bugfixrapport in diens repository.
