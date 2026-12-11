# Werkkapitaalpost uit de jaarbalans

**Doel** — Een analyse opent op het laatste afgesloten kwartaal, ook als een werkkapitaalpost per kwartaal
nergens te vinden is: niet bij EODHD en niet in het kwartaalbericht. Die ene post komt dan uit de laatste jaarbalans,
met die datum zichtbaar in de herkomst. Kas en schuld, die direct in de waarde per aandeel tellen, komen altijd uit het
kwartaal. Goed genoeg voor het prijsoordeel: een werkkapitaalpost van een eerder balansmoment weegt minder zwaar dan een
opening die negen maanden achterloopt op aandelen en koers.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes) en [testing.md](../../../.claude/rules/testing.md).
Bouwt op [kwartaalopening uit het kwartaalbericht](../.archive/kwartaalopening-uit-kwartaalbericht/spec.md):
`opening_values` en `_opening_balance` (`evidence/completeness.py`), `openingsdatum` (`analytics/basislijn.py:64`) en de
herkomst van het werkkapitaal (`analytics/_run_input.py:489`). De Provenance in Openingswaarden toont een `voorbehoud`
altijd, zoals bij de omzet; een `reden` verbergt de pagina als het werkkapitaal de basislijn volgt
(`application/analysis_read.py:689`).

**Aanleiding.** ASML, proef van run 450: EODHD levert per 30 september 2026 vier van de vijf openingsposten, maar geen
schulden aan leveranciers. Het kwartaalbericht Q3 2026 noemt die post ook niet; ASML publiceert haar alleen per jaar. De
analyse opent daardoor op 31 december 2025, met kas €12,92 mrd, terwijl EODHD per 30 september 2026 €8,03 mrd geeft.
Aandelen (30 september 2026) en koers (10 december 2026) zijn wel actueel.

## Resultaat

1. **Terugval per werkkapitaalpost.** Ontbreekt na EODHD en kwartaalbericht nog een van voorraden, handelsvorderingen of
   schulden aan leveranciers, terwijl kas en bruto schuld er per kwartaal wel zijn, dan neemt de opening die post van
   het laatste boekjaareinde, met de waarde die een opening op dat boekjaareinde nu zou gebruiken. Valt schulden aan
   leveranciers terug, dan komt ook de aftrek voor kortlopende contractverplichtingen (`CONTRACTREGEL`) van dat
   boekjaareinde: het werkkapitaal volgt dan niet de basislijn. Komen de schulden aan leveranciers wel uit het kwartaal,
   dan volgt het werkkapitaal bij die aftrek de basislijn zoals nu, ook als voorraden of handelsvorderingen terugvallen;
   er telt dan geen jaarpost mee en de herkomst noemt er geen. De opening blijft op
   de kwartaalsleutel, en de TTM-omzet volgt die sleutel zoals nu. Ontbreken kas of schuld, of heeft het boekjaareinde de
   post niet, dan opent de analyse op het boekjaareinde zoals nu. *Een nieuw snapshot en een nieuwe analyse van ASML
   openen op 30 september 2026, met de TTM-omzet en kas en schuld van dat kwartaal.*
2. **Zichtbare herkomst.** De herkomst van het werkkapitaal in Openingswaarden noemt per teruggevallen post het
   boekjaareinde en de reden, bijvoorbeeld ‘schulden aan leveranciers per 31-12-2025 uit de jaarbalans; geen
   kwartaalwaarde bij EODHD of in het kwartaalbericht’. *Erwin ziet bij werkkapitaal welke post van de jaarbalans komt.*

## Buiten deze opdracht

Een terugval voor kas, schuld of kortlopende beleggingen; een reden van de lezer bij nul voorstellen; een schatting van
de post per kwartaal.

## Meetbare acceptatie

- Per regel één normaal en één faalgeval: een kwartaal zonder schulden aan leveranciers, zonder documentwaarde en met
  die post op het boekjaareinde opent op de kwartaalsleutel met de jaarwaarde; een kwartaal zonder liquide middelen
  opent op het boekjaareinde. Een documentwaarde binnen 31 dagen gaat vóór de jaarwaarde.
- Een snapshot met een volledige EODHD-kwartaalbalans en de bestaande analyses blijven gelijk.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `verify-kwartaalopening-uit-kwartaalbericht-live.sh` (ASML, echte bronnen) verwacht nu bij nul voorstellen van de
  lezer de opening op 2026-09-30, met kas 8.030,9 mln (EODHD-kwartaalbalans 2026-09-30, 0,5%), schulden aan leveranciers
  3.521,8 mln per 2025-12-31 (jaarbalans, 0,5%) en een TTM-omzet. Daarna start het een eerste analyse op dat snapshot,
  langs de route van de stap `eersteanalyse` in `verify-ahold-keten-live.sh`, en logt de link. Levert EODHD de post
  inmiddels, dan meldt het log dat de bron veranderde.

## Beoordeelbare acceptatie

Erwin ziet in een analyse dat opening en aandelen bij hetzelfde kwartaal horen, de koers van daarna is, en welke
werkkapitaalpost van de jaarbalans komt.

## Beschermde invarianten

- Bestaande snapshots en runs blijven gelijk; een opening zonder ontbrekende post werkt zoals nu.
- Kas en schuld komen nooit van een ander balansmoment dan de opening.
- Geen HTTP of LLM binnen een open transactie.

## Acceptatietest eigenaar

`sh scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh --acceptatie`. Erwin opent de analyse van ASML uit het
log en ziet de opening per 30 september 2026, met bij werkkapitaal schulden aan leveranciers per 31 december 2025 uit
de jaarbalans.
