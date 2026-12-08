# Indexvergelijking met een eerdere peildatum

**Status:** open
**Doel:** de eerste analyse vergelijkt het rendement van het aandeel met dat van de index, als onderdeel van het
prijsoordeel. Nu is die vergelijking bij elk aandeel "niet vergelijkbaar": "De peildata van indexrendement en P0
verschillen." Gezien bij Novo Nordisk. Diageo en Air Liquide gaven dezelfde melding (breedteproef 2, bevinding 7),
maar hun indexpeildatum is niet vastgelegd; of zij onder deze bugfix vallen, is onbekend.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes); KISS en YAGNI. Eén vergelijking in
`vergelijk_index` (`backend/src/aimm/analytics/returns.py`) en één zin in MVP A.8. Geen nieuw begrip, geen nieuw
scherm.
**Vastgelegd:** 8 december 2026, na de Novo-proef (besluit Erwin: "Twee aparte rapporten").

## Symptoom

De eerste analyse van Novo (P0 van 2026-12-07) gaf in alle vier scenario's "niet vergelijkbaar". Het indexrendement
had de peildatum 2026-11-16, de publicatiedag van de risicovrije rente.

## Oorzaak

`vergelijk_index` weigert als `index.peildatum != invoer.peildatum`. Het indexrendement draagt de publicatiedag van
zijn bron: een studie, een rentereeks of de laatste van rf en ERP. P0 draagt de dag van de laatste slotkoers. Die
twee vallen in de praktijk nooit samen. De algemene bronregel van de MVP eist "peildatum uiterlijk op de
analysepeildatum", niet dezelfde dag.

## Gewenst gedrag

1. **Index uiterlijk op de peildatum van P0.** `vergelijk_index` geeft alleen "niet vergelijkbaar" als de peildatum
   van het indexrendement na die van P0 ligt. De reden wordt "Het indexrendement is van na de peildatum van P0."
2. **MVP A.8:** "Vergelijk index en aandeel op dezelfde peildatum" wordt "Vergelijk index en aandeel met een
   indexrendement van uiterlijk de peildatum van P0".
3. **Rekenversie:** `CALCULATION_VERSION` gaat van 13 naar 14, omdat dezelfde invoer een andere uitkomst geeft.
   De tests die de versie letterlijk noemen, gaan mee naar 14.
4. **Wat Erwin daarna ziet:** in een nieuwe eerste analyse staat bij de indexvergelijking het verschil met de index
   ("vergelijkbaar"), of "beperkt vergelijkbaar" met reden als het langetermijnrendement ontbreekt. "Niet
   vergelijkbaar" komt alleen nog bij een indexrendement van na P0.

## Acceptatie

- `test_marge_en_indexvergelijking` in `backend/tests/test_analytics.py`:
  - normaal geval: een indexrendement van een dag vóór P0 geeft "vergelijkbaar";
  - faalgeval: een dag ná P0 geeft "niet vergelijkbaar".
  - Pas de bestaande assertie aan, maak geen nieuwe test.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Opgeslagen analyses behouden hun uitkomst en rekenversie.
- "Beperkt vergelijkbaar" bij ontbrekend langetermijnrendement of een indexbeperking blijft zoals het is.

## Buiten deze opdracht

- De actualiteit van de aandelenrisicopremie (eigen bugfix `erp-nieuwste-publicatie`).
- Een marktbegrip dat op de importdag zelf verscheen, ligt na de koersdatum van P0 en blijft "niet vergelijkbaar".
  De structurele route is dat P van de marktimport de koersdatum van de laatste slotkoers wordt; die volgt alleen als
  een proef dit geval laat zien.
- De Novo-analyse na de release: die draait Claude Code daarna los, als waarneming (verwacht "beperkt vergelijkbaar",
  want het beleidspad heeft geen langetermijnrendement).
- Het ontbrekende uitkeringsrendement uit breedteproef 2, bevinding 7 ("Dividend: de bron moet uiterlijk op de
  koersdatum van P0 beschikbaar zijn").

## Reparatie

- De datumcontrole in `vergelijk_index` eiste dat de publicatiedag van het indexrendement samenviel met de koersdatum van P0. Daardoor viel ook een indexrendement van vóór P0 af.
- De controle wijst alleen indexrendement van na P0 af, met de reden “Het indexrendement is van na de peildatum van P0.” MVP A.8 volgt dezelfde regel. Nieuwe analyses krijgen rekenversie 14 en de bijbehorende versieasserties zijn bijgewerkt.
- De bestaande test `test_marge_en_indexvergelijking` verwacht bij één dag vóór P0 “vergelijkbaar” met een verschil van 2 procentpunt. Bij één dag na P0 verwacht de test “niet vergelijkbaar” met de nieuwe reden.
