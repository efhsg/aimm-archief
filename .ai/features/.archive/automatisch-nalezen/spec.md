# Automatisch nalezen

**Doel** — Elke analyse begint met waarden die een document bevestigt, zonder klik. De cijferrun leest in elk
jaarverslag of kwartaalbericht ook vereiste waarden die op een gestructureerde bron rusten.
Een documentwaarde binnen 0,5% bevestigt de bronwaarde.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en [testing.md](../../../../.claude/rules/testing.md).
Verzamelen gebeurt vóór het snapshot ([documentketen](../../../../ARCHITECTURE.md#documentketen)); de bestaande cijferrun
en haar extra vraag uit [02](../02-broncontrole-opdracht/spec.md), geen tweede route. Bronregel: tussen bronnen
mag een waarde 0,5% afwijken ([werkwijze](../../../../.claude/rules/workflow.md#ontwikkelcyclus),
[canonieke validatie](../../../../project/aimm_canonical_validatie.md#datatypes-en-precisie)).

**Aanleiding.** ASML, 10 december 2026: de omzet 2025 rustte op EODHD alleen (`€32.667,3 mln`, status `leidend`),
terwijl het jaarverslag 2025 al in het dossier zat. De cijferrun vraagt alleen combinaties die niet bruikbaar zijn
(`open_requirements`, `evidence/completeness.py:1958`), dus pas de knop uit 02 liet het jaarverslag lezen. Dat vond
`€32.667,251 mln` (p. 130) en het persbericht `€32.667 mln`. De bronregel vergelijkt exact (`_key`,
`completeness.py`), dus deze drie waarden maken samen een conflict; de 0,5% geldt nu alleen voor schuld
(`_within_debt_tolerance`).

## Resultaat

1. **Ook één bron lezen.** Naast open combinaties vraagt de cijferrun vereiste combinaties met status
   `leidend` of `één bron` die op leverancier, SEC of ESEF rusten, voor de documentperioden volgens
   `source_check_target`. Begrippen met bron E en standen op een datum blijven buiten de vraag, zoals nu.
   *Na het toevoegen of opnieuw lezen van een jaarverslag staat in Bevestiging bij zo’n combinatie een
   documentwaarde met citaat.*
2. **Gelijk binnen 0,5%.** Een documentwaarde die hooguit 0,5% afwijkt van de waarde die de combinatie draagt
   (leverancier, SEC of ESEF), bevestigt haar: status `bevestigd`, en de waarde die telt blijft dezelfde. Een
   grotere afwijking blijft een conflict, zoals nu. Een actuele keuze maakt een combinatie niet opnieuw een
   conflict zolang de bronwaarden hooguit 0,5% van de gekozen waarde afwijken: de keuze telt, ook in een nieuw
   snapshot, en documentwaarden binnen die 0,5% bevestigen haar. Wijkt een bronwaarde meer af, dan is het een
   conflict zoals nu. Een conflict tussen de bronwaarden zelf blijft een conflict, ook met een keuze, zoals nu.
   *Erwin ziet bij de ASML-omzet 2025 ‘bevestigd’ in plaats van een conflict; een nieuwe analyse toont de omzet
   als bevestigd.*

## Buiten deze opdracht

Het terugkoppelingsontwerp voor de knop uit 02 (vervalt); het schrappen van die knop; zoeken naar ontbrekende
documenten; standen op een datum en TTM-omzet; andere toleranties per begrip.

## Meetbare acceptatie

- Per regel één normaal en één faalgeval: een `leidend` combinatie uit resultaat 1 komt in de extra vraag.
  Combinaties van een andere periode, met bron E of alleen uit een ander document vallen erbuiten.
  Een documentwaarde op 0,4% geeft `bevestigd` met de oorspronkelijke waarde, op 0,6% een conflict.
  Met een actuele keuze geeft een documentwaarde op 0,4% van de gekozen waarde geen conflict, en telt de keuze
  in een nieuw snapshot met die documentwaarde als bevestiging; op 0,6% is het een conflict.
- Een cijferrun op een document zonder zulke combinaties vraagt dezelfde combinaties als nu.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- Ketenstap en map `automatisch-nalezen`, naar het patroon van de ketenstap van 02 maar zonder knop: bij Ahold een
  omzet die alleen op EODHD rust, een synthetisch jaarverslag (tekst) met die omzet 0,3% lager, en een vaste lezer.
  Het log meldt de extra vraag in de gewone cijferrun, de documentwaarde met citaat en status `bevestigd`.

## Beoordeelbare acceptatie

Erwin hoeft voor een gewone afrondingsverschil tussen jaarverslag en leverancier niets te kiezen.

## Beschermde invarianten

- Bestaande snapshots en runs blijven gelijk; een nieuwe status telt pas in een nieuw snapshot.
- De schuldtolerantie blijft werken zoals nu; geen HTTP of LLM binnen een open transactie.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie`. Erwin opent Bevestiging van Ahold uit het log en ziet de omzet
met documentwaarde, citaat en ‘bevestigd’.
