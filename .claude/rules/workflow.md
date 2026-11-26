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
alleen `*.md` direct op `main`. De pre-commit-hook bewaakt dat; omzeil hem niet. Erwin
commit code op `main` met `AIMM_OWNER=1`; een agent zet die marker alleen op zijn letterlijke
verzoek. Push alleen `main`.

## Ontwikkelcyclus

Bouwen in een worktree, review door een andere sessie (`/review-changes`), herstel, en
`/merge-deploy` na Erwins akkoord. De opdracht staat gecommit op `main` vóór de bouw. Een
review zonder bevindingen gaat direct naar `/finalize-changes`; na herstel volgt geen tweede
review. Een spec past op één pagina, met doel en vereiste kwaliteit bovenaan en de koppen
Resultaat, Meetbare acceptatie, Beoordeelbare acceptatie, Beschermde invarianten en
Acceptatietest eigenaar. Die acceptatietest draait elk verify-script dat Meetbare acceptatie
noemt; proefdata en voorbereiding maakt dat script, de eigenaar opent en kijkt alleen. Data
voor de eigenaar maakt een live-script met `--acceptatie` in de acceptatieomgeving van de
lus, niet met `--keep` in een wegwerpproject dat de lus niet kent. Begint daar een regel met
`` `sh scripts/verify-<naam>-live.sh --acceptatie` ``, dan draait de hook het script en leest
de acceptatieproef het log `artifacts/acceptatie/verify-<naam>-live.log`. Een
spec bouwt voor elk aandeel (een concreet aandeel is proefgeval), gebruikt
bestaande mechanismen in plaats van een tweede route, en geeft een verwacht getal een
vindplaats en tolerantie; een eigen narekening is nooit een eis. Een nieuwe spec gaat vóór
de commit op `main` één keer door specreview 293 (modus Rapport), in een andere context dan de
auteur; alleen Hoog en Midden houden haar tegen.

Financiële waarden: begrip, periode en herkomst exact; tussen bronnen mag een waarde 0,5%
afwijken. Kies de eenvoudigste bron die dat haalt; gestructureerde data gaat vóór documenten.

## Lus van PromptManager

De lus bouwt `.ai/features/<feature>/spec.md` op `delivery/run-<n>-<feature>`: bouw,
servercontroles, review, acceptatie door Erwin, `scripts/release.sh`.
