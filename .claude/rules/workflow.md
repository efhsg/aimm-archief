# Werkwijze

## Samenwerking

Neem technische keuzes zelf; leg Erwin alleen scope, risico of iets onomkeerbaars voor.
De todo houdt één regel per item, met link naar het verslag.
Een nieuwe regel vervangt een oude; `CLAUDE.md` en de regels zonder `ui.md` blijven samen
onder 8.000 tekens.

## Branches en worktrees

Specs, bugfixrapporten en hun review staan op `main`; pas de bouw krijgt een worktree met eigen
branch, via PromptManager. Controleer vooraf werkmap en branch. Meld bij oplevering waar Erwin kan
reviewen en of de wijziging op `main` staat.

Alleen `*.md` direct op `main`. Erwin commit code op `main` met `AIMM_OWNER=1`. Een agent zet die
marker alleen op zijn letterlijke verzoek. Push alleen `main`.

## Ontwikkelcyclus

Bouwen in een worktree, review door een andere sessie (`/review-changes`), herstel, en
`/merge-deploy` na Erwins akkoord. De opdracht staat gecommit op `main` vóór de bouw. Een
review zonder bevindingen gaat direct naar `/finalize-changes`; na herstel volgt geen tweede
review. Een spec past op één pagina, met doel, vereiste kwaliteit en bij rekenwerk de methode met
bron bovenaan en de koppen Resultaat, Meetbare acceptatie, Beoordeelbare acceptatie, Beschermde
invarianten en Acceptatietest eigenaar. Elk resultaat zegt wat de eigenaar daarna ziet. Een
UI-wijziging krijgt in dezelfde commit `design.md`.

Een spec gebruikt bestaande mechanismen in plaats van een tweede route en geeft een verwacht
getal een vindplaats en tolerantie; een eigen narekening is nooit een eis. Een nieuwe spec gaat
één keer door de specreviewlus (`/start-loop spec <map>`); de lus commit en pusht de spec zelf. Alleen Hoog en Midden houden haar tegen.

Financiële waarden: begrip, periode,
[valuta](../../project/aimm_canonical_validatie.md#besluit-valuta-erwin-4-december-2026) en herkomst exact; tussen bronnen mag een waarde 0,5%
afwijken. Voor de aandelenstand op de peildatum geldt het
[besluit over de EODHD-kwartaalstand](../../project/aimm_canonical_validatie.md#datatypes-en-precisie).
Bij verschil beslist de bronvolgorde ESEF > SEC > document > EODHD (besluit D2); het verschil is een melding.

Een fout in PromptManager wordt een bugfixrapport in diens repository.
