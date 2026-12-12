# Opening op de nieuwste bruikbare kwartaalbalans

**Status:** open
**Methode met bron:** Een waardering rekent met de laatst gepubliceerde bruikbare balans op de peildatum
(point-in-time; McKinsey *Valuation*, Koller e.a., H. 18; Damodaran, *Investment Valuation*, H. 7). Een balans die de
bron nog niet volledig levert, maakt een eerdere volledige balans niet ongeldig.
**Doel:** Op elk moment geeft een snapshot een geldige opening met de data die er dan is (besluit Erwin, 12 december
2026). Een onvolledige nieuwste kwartaalbalans laat het snapshot openen op de nieuwste bruikbare kwartaalbalans, niet
op het boekjaareinde. Dat geldt voor elk aandeel.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes), [codestandaard](../../../.claude/rules/coding-standards.md)
en [testing.md](../../../.claude/rules/testing.md); het bestaande mechanisme hergebruiken (`opening_values` en
`_opening_balance` in `evidence/completeness.py`, met de bestaande aanvulling uit document en jaarbalans per sleutel;
`ttm_values` volgt de openingssleutel al); geen nieuwe bron, geen nieuw begrip, geen UI-wijziging.
**Vastgelegd:** 12 december 2026, bij een nieuwe analyse van Lululemon na run 485 (snapshot `83b3ca69`).

## Symptoom

Na run 485 importeert "Snapshot maken" eerst verouderde fundamentals. Bij Lululemon leverde EODHD op 12 december het
kwartaal van 31 oktober 2026 (`filing_date` 2026-12-08) met kas $1.159,9 mln, voorraad $1.994,1 mln en schuld inclusief
leases $2.177,5 mln, maar zonder `currency_symbol` in die rijen en met `netReceivables` 239.036 en `accountsPayable`
335.646 (vermoedelijk duizendtallen). AIMM weigert die posten (geen rijvaluta, spec 50). Snapshot `83b3ca69` opent
daardoor op het boekjaareinde van 1 februari 2026, zonder TTM: "de EODHD-kwartaalbalans van 2026-10-31 is niet
bruikbaar (liquide_middelen ontbreekt; …)". Het snapshot van 01:32 opende nog op 31 juli 2026 met TTM; die balans is
er nog steeds en is volledig.

## Oorzaak

`_opening_balance` kiest eerst de nieuwste kwartaalsleutel en pas daarna de posten daarop ("een onvolledige laatste
balans valt terug, ook als een eerder kwartaal compleet is", spec 33). Is die nieuwste balans onbruikbaar, dan valt
`opening_values` terug op het boekjaareinde. Vóór run 485 kwam een verse, onvolledige kwartaalrij zelden in een
snapshot; nu na elk kwartaalbericht, tot de leverancier de rij aanvult.

## Gewenst gedrag

1. **Nieuwste bruikbare kwartaalbalans.** `opening_values` probeert de toegestane kwartaalsleutels van nieuw naar oud,
   elk met de bestaande regels (posten van die balans, aanvulling uit een actieve documentwaarde, terugval van een
   werkkapitaalpost op de jaarbalans). De eerste sleutel met een volledige opening wordt de openingsdatum. Pas zonder
   zo'n sleutel blijft het laatste boekjaareinde, zoals nu.
2. **Melding.** Slaat de opening een nieuwere kwartaalbalans over, dan noemt het snapshot die sleutel en de reden bij
   de openingswaarden (`notice`), bijvoorbeeld "kwartaalbalans 2026-10-31 niet bruikbaar (liquide_middelen ontbreekt;
   …); opening op 2026-07-31".
3. **Geen onzekere data.** Een post zonder bruikbare rijvaluta of met een ongeldige waarde blijft geweigerd, zoals nu.

*Erwin ziet bij een nieuw snapshot van Lululemon de opening op 31 juli 2026 met de twaalf maanden tot en met die datum
en een melding over het kwartaal van 31 oktober, in plaats van een opening op 1 februari 2026.*

## Acceptatie

- `backend/tests/test_opening_peildatum.py`, door bestaande tests aan te passen of aan te vullen, per regel één
  normaal en één faalgeval: een onbruikbare nieuwste kwartaalbalans met een volledige eerdere geeft de opening op die
  eerdere sleutel met melding en TTM op dezelfde sleutel; een volledige nieuwste balans geeft de opening daarop zonder
  melding; zonder enige bruikbare kwartaalbalans blijft het boekjaareinde.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Bestaande snapshots en analyses veranderen niet.
- Een volledige nieuwste kwartaalbalans geeft exact dezelfde opening en TTM als nu.
- De weigering van posten zonder rijvaluta (spec 50) en van ongeldige waarden blijft.

## Buiten deze opdracht

- Een kwartaalrij zonder `currency_symbol` alsnog gebruiken (bijvoorbeeld met de valuta van de levering).
- De vraag aan de lezer voor ontbrekende posten (`opening_gaps`), die naar de nieuwste balans blijft kijken.
- Schaalfouten in verse EODHD-rijen.

## Reparatie

**Oorzaak.** `_opening_balance` in `evidence/completeness.py` gaf alleen de nieuwste toegestane kwartaalsleutel terug;
`opening_values` vulde die aan (document, jaarbalans) en viel bij een onvolledige balans direct terug op het
boekjaareinde, ook als een eerdere sleutel volledig was.

**Wijziging.** `_opening_balances` geeft alle toegestane sleutels van nieuw naar oud, elk met dezelfde postregels
(`_balance_at`, de oude kern ongewijzigd). `opening_values` past per sleutel de bestaande aanvulling uit document en
jaarbalans toe en opent op de eerste volledige sleutel. Is een nieuwere sleutel overgeslagen, dan krijgt elke
openingswaarde de `notice` "kwartaalbalans <sleutel> niet bruikbaar (<reden>); opening op <sleutel>". Zonder volledige
sleutel blijft de uitspraak `ontbrekend` met de reden van de nieuwste sleutel, zoals voorheen. `ttm_values` volgt de
openingssleutel al; `opening_gaps` kijkt nog naar de nieuwste balans. Posten zonder rijvaluta of met een ongeldige
waarde blijven geweigerd.

**Bewijs.** `backend/tests/test_opening_peildatum.py`: `test_bronregel_kwartaalbalans_of_terugval` (volledige nieuwste:
opening daarop zonder melding; geweigerde leveranciersnul op 30 september met volledige 30 juni: opening op 30 juni met
melding; geen bruikbare kwartaalbalans: boekjaareinde), `test_onbruikbare_laatste_kwartaalbalans_in_de_levering_slaat_over`
(levering met complete juni-balans opent op juni, zonder die op het boekjaareinde) en de nieuwe
`test_ttm_volgt_de_nieuwste_bruikbare_kwartaalbalans` (zonder kas op 30 september: opening en TTM op 30 juni met
melding; volledige balans: 30 september zonder melding). `backend/tests/test_kwartaalopening_document.py` verwacht bij
de twee terugvalgevallen nu de opening op het complete eerdere kwartaal met de reden in de melding. Zonder de wijziging
in `completeness.py` falen vier van deze gevallen; met de wijziging slagen de 66 niet-integratietests in de bestanden
die `opening_values` of `opening_gaps` gebruiken, en `sh scripts/check.sh` (exit 0, LAAG 1 GESLAAGD). De
integratietests uit `sh scripts/verify-select.sh main` heb ik niet zelf gedraaid.
