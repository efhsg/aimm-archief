# Broncontrole-opdracht

**Doel** — De bronpost die het oordeel het snelst doet omslaan, rust op sterk bewijs. Erwin kan een geschikte
[eerste bronpost](../data-eisen-naar-gevoeligheid/spec.md) met één bron in één klik laten nalezen in een extra
document. De waarde komt met citaat in Bevestiging en telt in volgende analyses volgens de bestaande bronregels.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes), [testing.md](../../../../.claude/rules/testing.md) en
de [documentketen](../../../../ARCHITECTURE.md#documentketen): verzamelen gebeurt vóór het snapshot, met de bestaande
cijferrun; geen tweede AI-route en geen variantpad. Ontwerp: [design.md](design.md).

**Aanleiding.** De verwijzing van een post noemt haar snapshotbegrip en periode (`analytics/_run_input.py:393`); de
zekerheid volgt uit haar herkomst (`analytics/broncontrole.py:41`). Een cijferrun vraagt alleen combinaties die nog niet
bruikbaar zijn (`open_requirements`, `evidence/api.py:4348`), dus een post met één bron wordt nooit opnieuw gelezen.

## Resultaat

1. **Knop.** In ‘Eerste broncontrole’ staat de primaire knop ‘Laat <post> controleren’ bij een eerste bronpost
   [binnen deze opdracht](#buiten-deze-opdracht) met snapshotverwijzing en zekerheid ‘één bron’, als het dossier
   voor die perioden een uitgelezen jaarverslag of kwartaalbericht bevat dat die post nog niet onderbouwt.
   Ontbreekt bij zo’n post een geschikt document, dan staat er
   ‘Geen extra jaarverslag of kwartaalbericht voor <periode> in het dossier.’ *Erwin ziet of hij de post kan laten nalezen.*
2. **Nalezen.** De knop start de bestaande cijferrun op die documenten. Die vraagt naast open combinaties de
   begrippen en kalenderperioden waaruit het snapshot de post opbouwt, ook als ze al bruikbaar zijn.
   De uitkomst volgt de bestaande route: een documentwaarde met citaat in Bevestiging, of een afwijzing
   met reden in Documenten. *Erwin ziet ‘Cijfers worden gelezen; de uitkomst verschijnt in Bevestiging’ met een link;
   een nieuwe analyse neemt de waarde mee volgens de bestaande bronregels.*

## Buiten deze opdracht

Rapporten zoeken voor een ontbrekend document, posten zonder snapshotverwijzing (analistinvoer, basislijn), posten
met zekerheid ‘keuze’ of ‘afgeleid’, TTM-omzet uit EODHD-kwartalen (open punt), meerdere posten tegelijk. De AI-beurt
en de variant uit de vorige versie van deze spec vervallen.

## Meetbare acceptatie

- Per regel één normaal en één faalgeval: de knop uit Resultaat 1 start de cijferrun met de extra vraag. Buiten de
  voorwaarden van Resultaat 1 verschijnt geen knop en weigert de start-API zonder run.
- Een cijferrun zonder extra vraag vraagt dezelfde combinaties als nu.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt. Frontendtypen uit OpenAPI.
- Ketenstap en map `02-broncontrole-opdracht`: bij Ahold boekjaaromzet als eerste bronpost met zekerheid ‘één bron’,
  zo nodig door de proef klaargezet, en een vaste lezer in plaats van het model. Het log meldt de gestarte cijferrun
  met de extra vraag, de documentwaarde met citaat in Bevestiging, en na een nieuwe analyse zekerheid ‘bevestigd’ voor die post.

## Beoordeelbare acceptatie

Erwin ziet hoe sterk de eerste bronpost is onderbouwd en, als nalezen kan, wat één klik doet.

## Beschermde invarianten

- Bestaande snapshots en runs blijven gelijk; de nieuwe waarde telt pas in een nieuwe analyse.
- Geen HTTP of LLM binnen een open transactie; het analysepad leest alleen het snapshot.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie`. Erwin opent de run uit het log, ziet de knop bij de eerste
broncontrole, daarna de documentwaarde met citaat in Bevestiging, en in de nieuwe analyse zekerheid ‘bevestigd’.
