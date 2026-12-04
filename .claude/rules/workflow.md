# Werkwijze

## Samenwerking

Neem technische keuzes zelf; leg Erwin alleen scope, risico of iets onomkeerbaars voor.
Bouw alleen wat de centrale vraag van het [MVP](../../project/aimm_mvp.md) blokkeert; een
ontbrekend gegeven wordt analistinvoer met reden en bron, door een agent geschreven. De todo
houdt één regel per item met een link naar het verslag.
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
review. Een spec past op één pagina, met doel en vereiste kwaliteit bovenaan en de koppen
Resultaat, Meetbare acceptatie, Beoordeelbare acceptatie, Beschermde invarianten en
Acceptatietest eigenaar. De servercontroles draaien de verify-scripts uit Meetbare acceptatie, de proef
alleen de Acceptatietest eigenaar: het script maakt de proefdata, de eigenaar opent en kijkt. Elk resultaat zegt
wat de eigenaar daarna ziet. Wijzigt een opdracht de UI, dan staat in dezelfde commit een `design.md` naast. Voor live-data begint precies één regel onder
Acceptatietest eigenaar (bij een bugfix onder Acceptatie) met
`` `sh scripts/verify-<naam>-live.sh --acceptatie` ``. De hook draait het script in de
acceptatieomgeving. De proef leest `artifacts/acceptatie/verify-<naam>-live.log`.
Gebruik hiervoor geen `--keep`. De ketenproef zet dan de basisimport terug uit een momentopname
en draait alleen de stappen die de opdrachtmap noemen, met hun afhankelijkheden; een opdracht die
haar uitbreidt, zet haar map bij haar stappen in de stappentabel.

Een spec bouwt voor elk aandeel (een concreet aandeel is proefgeval), gebruikt
bestaande mechanismen in plaats van een tweede route, en geeft een verwacht getal een
vindplaats en tolerantie; een eigen narekening is nooit een eis. Een nieuwe spec gaat vóór
de commit op `main` één keer door specreview 293 (modus Rapport), in een andere context dan de
auteur; alleen Hoog en Midden houden haar tegen.

Financiële waarden: begrip, periode,
[valuta](../../project/aimm_canonical_validatie.md#besluit-valuta-erwin-4-december-2026) en herkomst exact; tussen bronnen mag een waarde 0,5%
afwijken. Voor de aandelenstand op de peildatum geldt het
[besluit over de EODHD-kwartaalstand](../../project/aimm_canonical_validatie.md#datatypes-en-precisie).
Kies de eenvoudigste passende bron. Gestructureerde data gaat vóór documenten.

## Lus van PromptManager

De lus bouwt `.ai/features/<naam>/spec.md` of `.ai/bugfix/<naam>/report.md` op
`delivery/run-<n>-<naam>`: bouw, servercontroles, review, acceptatie door Erwin, `scripts/release.sh`.
Een fout in PromptManager zelf wordt een bugfixrapport in de PromptManager-repository.
