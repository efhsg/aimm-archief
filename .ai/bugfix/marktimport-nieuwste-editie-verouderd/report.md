# Nieuwste editie is geen mislukte marktimport

**Status:** open
**Doel:** heeft de marktimport de nieuwste gevonden editie, dan is zij klaar, ook als die editie ouder is dan haar
grens. Erwin ziet dan een verouderde waarde met datum en grens, geen mislukking. Zoekbeurten zonder kans op een
andere uitkomst vervallen. Ahold is proefgeval; de regel geldt voor elk marktbegrip en elke valuta.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes); KISS en YAGNI. Geen nieuwe status, tabel, bron
of ouderdomsgrens. Bestaande mechanismen: `_begrippen` (`application/marktgegevens.py`),
`market_concepts_to_refresh` en `record_market_update` (`application/evidence.py`), en `market_warnings`
(`normalization/market.py`). Dit maakt
[marktgegevens niet verouderd](../.archive/marktgegevens-niet-verouderd/report.md) af, punt 3: "geen poort, wel een
melding".
**Vastgelegd:** 16 december 2026, na de eerste marktimport van Ahold op `aimm-dev` (besluit Erwin: "Alleen
bugfixrapport").

## Symptoom

Ahold (`7a0c11c7`), marktimport van 15 december 2026, 22:16:31 UTC, peildatum 15 december. De taak eindigde
`deels mislukt`: "Risicovrije rente: Geen waarde met bron geleverd; Aandelenrisicopremie: Geen waarde met bron
geleverd". Toch had beurt 1 alle vier begrippen met bron vastgelegd (22:17:44–22:17:47 UTC): rente 0,0326 en
risicopremie 0,046 uit de 17e editie van de ValueTrust-studie van 10 maart 2026, sectorbèta 0,65 en belastingtarief
0,258. Daarna volgden nog twee beurten (`evidence.ai_turns` 2 en 3), samen 278.281 invoertokens.

## Oorzaak

1. **Verouderd telt als niet geleverd.** `_begrippen` vraagt na elke beurt `market_concepts_to_refresh`: wat
   ontbreekt of verouderd is. Voor EUR is de grens van rente en risicopremie 9 maanden. Op 15 december was de editie
   van 10 maart vijf dagen te oud. De net vastgelegde waarden bleven daarom gevraagd, en wat na drie beurten
   overblijft maakt de taak `deels mislukt` of `mislukt`.
2. **De herhaling kan niets opleveren.** Op de nieuwspagina van ValueTrust (value-trust.com/news, gelezen op
   15 december) is de 17e editie de nieuwste. Levert de agent haar opnieuw, dan weigert `record_market_update`:
   "Publicatiedag is niet nieuwer dan de bestaande waarneming". Levert hij niets, dan wordt de reden "Geen waarde met
   bron geleverd".
3. **De reden misleidt.** Alleen de laatste reden per begrip blijft bewaard. Wat beurt 2 opleverde, is daarom
   onbekend.

Sinds 11 december 2026 treft dit elke marktimport met rekenvaluta EUR, tot er een nieuwere editie is. Het raakt elk
begrip waarvan de uitgever later publiceert dan de grens toelaat.

## Gewenst gedrag

1. **Eén zoekbeurt per verouderd begrip.** Levert de eerste geslaagde zoekbeurt niets, dezelfde of een oudere
   editie, dan volstaat de bestaande bruikbare waarde. Een in deze import vastgelegde waarde volstaat meteen.
2. **Maximaal drie beurten in totaal.** Herhaal bij een ontbrekend begrip of een mislukte beurt. Herhaal ook
   voor een nieuwere editie die op bron of citaat is afgewezen. Die blijft met afwijsreden open tot herstel,
   ook als een herstelbeurt niets of een oudere editie oplevert.
3. **Marktbegrippen.** Alleen wat na punt 2 openblijft, leidt tot `deels mislukt` of `mislukt`. Anders geldt
   `geslaagd` als iets is vastgelegd en anders `actueel`. De verwerking van wisselkoersfouten blijft gelijk.
   De melding
   "Waarneming van … verouderd. Grens 9 maanden." blijft in Activiteit en snapshot staan.
4. **Wat Erwin daarna ziet:** bij Ahold staat "Marktgegevens aanvullen" op `klaar`, met bij rente en risicopremie
   dat de waarneming van 10 maart 2026 verouderd is. Inrichten en Activiteit tonen geen fout en geen knop
   **Opnieuw proberen**.

## Acceptatie

- Breid de bestaande [marktimportproeven](../../../backend/tests/test_marktgegevens_integration.py) uit, zonder
  echte beurt of netwerk:
  - normaal geval: zonder opgeslagen waarden levert beurt 1 alle begrippen, met een EUR-rente en risicopremie ouder
    dan 9 maanden. Er is precies één beurt, de taak is `geslaagd` en de melding "verouderd" staat bij beide;
  - faalgeval: bij een verouderde waarde strandt een nieuwere editie op het citaat. Beurt 2 levert niets, beurt 3
    een oudere editie. De taak is `mislukt` of `deels mislukt` met de citaatfout.
- `sh scripts/check.sh main` slaagt, net als de tests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- De ouderdomsgrenzen, de bronkeuze en de controle op bron, citaat en omzetting blijven gelijk.
- Een verouderde waarde blijft bruikbaar met voorbehoud; een ontbrekende waarde blijft ontbrekend.
- Een volgende import vraagt een verouderd begrip opnieuw, zodat een nieuwe editie vanzelf binnenkomt.
- Bestaande snapshots, analyses en taken veranderen niet.

## Buiten deze opdracht

- Alle redenen per beurt bewaren: dat had deze uitkomst niet voorkomen.
- Een andere bron of grens voor rente en risicopremie in EUR.
- De tekst "niet vernieuwd" in spec 65 en op het canvas; die corrigeren we daar.

## Acceptatietest eigenaar

Erwin opent in de acceptatieomgeving **Ahold → Bedrijfsdata**, importeert Marktgegevens en ziet in Activiteit
`klaar` met de melding dat rente en risicopremie van 10 maart 2026 verouderd zijn.
