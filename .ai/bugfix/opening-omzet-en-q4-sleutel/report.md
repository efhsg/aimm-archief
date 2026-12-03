# Opening: jaaromzet overschrijft de agent en een Q4-sleutel telt als kwartaal

**Status:** open
**Vastgelegd:** 3 december 2026, herschreven 4 december 2026 (controle van lusrun 302; lusrun 306 gestopt na negen
reviews; besluit Erwin: eenvoudige regels, nieuwe run vanaf `main`)
**Herkomst:** code op `main`, alleen gelezen; geldt voor elk aandeel.
**Git-basis bij onderzoek:** `caabc87`

## Symptoom

1. **Omzet van de agent verdwijnt.** Geeft de agent `opening.omzet` als getal of verwijzing, dan vervangt AIMM die
   door `netto_omzet` van het laatste boekjaar en laat de reden vallen.
2. **Q4-sleutel als kwartaalopening.** EODHD zet een periode-einde op de laatste dag van de maand; een 52/53-weeks
   boekjaar eindigt enkele dagen eerder (Ahold: 28 december 2025, EODHD-sleutel 31 december 2025). Die sleutel telt
   nu als kwartaal na het boekjaar, zodat de opening tot het eerste kwartaalcijfer op hetzelfde jaareinde staat, uit
   EODHD in plaats van ESEF en met het label `kwartaal`.

## Oorzaak

- `_kies_jaaromzet` in `backend/src/aimm/analytics/_run_input.py` (lusrun 302, herstel R2-F5) zet na de validatie
  altijd de jaaromzet.
- `opening_values` in `backend/src/aimm/evidence/completeness.py` en `openingsdatum` in
  `backend/src/aimm/analytics/basislijn.py` tellen elke sleutel strikt na het boekjaareinde als kwartaal.

Lusrun 306 maakte regel 1 afhankelijk van de vraag of de agent een reden gaf. Omdat AIMM bij een nieuwe analyse zelf
redenen in varianten schrijft, bleef dat onderscheid steeds randgevallen opleveren. Dit rapport vervangt die regel.

## Gewenst gedrag

1. **Omzet.** Laat de agent `opening.omzet` weg, dan vult AIMM `netto_omzet` van het laatste boekjaar met haar
   herkomst, zoals kas, schuld en werkkapitaal. Elke waarde die de agent geeft, getal of verwijzing, lost op zoals
   elke andere openingspost en blijft staan; er is geen onderscheid naar reden. `null`, nul of negatief blijft een
   fout. `_kies_jaaromzet` vervalt. In de aannamevorm is `opening.omzet` niet meer verplicht.
2. **Q4-sleutel.** Een kwartaalsleutel minder dan een maand na het laatste boekjaareinde beschrijft dat boekjaareinde:
   geen kwartaalopening, maar de bestaande terugval met voorbehoud. Dat geldt bij het maken van een snapshot én bij
   het lezen van een bestaand snapshot. Een sleutel vanaf een maand erna blijft de kwartaalopening.
3. **Wat Erwin ziet.** Bij Ahold dezelfde omzet zolang de agent haar weglaat of volgt; tot het eerste
   kwartaalcijfer ‘laatste boekjaareinde’ bij de openingsposten.

## Acceptatie

- `test_opening_omzet_is_het_laatste_boekjaar`: weggelaten omzet geeft de jaaromzet; een agentwaarde blijft staan;
  een omzet van nul of lager geeft een fout.
- `test_q4_sleutel_na_een_boekjaareinde_op_28_december_is_de_opening`: de sleutel van 31 december geeft de terugval
  op 28 december, ook op een bestaand snapshot; een sleutel van 31 maart blijft de kwartaalopening.
- `sh scripts/check.sh` slaagt.

## Buiten deze opdracht

Herkennen wie een reden schreef, de eenheid of valuta van een eigen agentgetal in de adviesprompt, hergebruik van een
opgeslagen run bij gelijke identiteit, het voorbehoud van de agent over balans en omzet, en omzet over de laatste
vier kwartalen (geparkeerd).
