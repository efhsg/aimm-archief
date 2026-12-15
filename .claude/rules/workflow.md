# Werkwijze

## Samenwerking

Neem technische keuzes zelf; leg Erwin alleen scope, risico of iets onomkeerbaars voor.
Bouw alleen wat de centrale vraag van het MVP blokkeert. De agent
[verantwoordt elk gevraagd tekort](../../project/aimm_mvp.md#minimale-datadekking-en-handmatige-aanvullingen). De todo
houdt één regel per item, met link naar het verslag.
Een nieuwe regel vervangt een oude; `CLAUDE.md` en de regels zonder `ui.md` blijven samen
onder 8.000 tekens.

## Branches en worktrees

Alle agents werken de hele specificatiefase op `main`, ook voor bugfixrapporten,
specreview en verwerking van feedback. Controleer vooraf werkmap en branch, ook in PromptManager.
Maak alleen bij de start van een implementatie een worktree met eigen branch.
Gebruik PromptManager voor aanmaken en verwijderen. Meld bij aanmaak of wissel doel, pad
en branch. Meld bij oplevering waar Erwin kan reviewen en of de wijziging op `main` staat.

Alleen `*.md` direct op `main`. Erwin commit code op `main` met `AIMM_OWNER=1`. Een agent zet die
marker alleen op zijn letterlijke verzoek. Push alleen `main`.

## Ontwikkelcyclus

Bouwen in een worktree, review door een andere sessie (`/review-changes`), herstel, en
`/merge-deploy` na Erwins akkoord. De opdracht staat gecommit op `main` vóór de bouw. Een
review zonder bevindingen gaat direct naar `/finalize-changes`; na herstel volgt geen tweede
review. Een spec past op één pagina, met doel, vereiste kwaliteit en bij rekenwerk de methode met bron bovenaan en de koppen
Resultaat, Meetbare acceptatie, Beoordeelbare acceptatie, Beschermde invarianten en
Acceptatietest eigenaar. De servercontroles draaien de verify-scripts uit Meetbare acceptatie;
de eigenaar opent en kijkt. Elk resultaat zegt wat de eigenaar
daarna ziet. Een UI-wijziging krijgt in dezelfde commit `design.md`.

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
