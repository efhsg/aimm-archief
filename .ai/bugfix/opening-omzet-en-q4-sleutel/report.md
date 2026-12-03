# Opening: jaaromzet overschrijdt de agent en een Q4-sleutel telt als kwartaal

**Status:** open
**Vastgelegd:** 3 december 2026 (controle van lusrun 302, spec 33; besluit Erwin: rapport schrijven)
**Herkomst:** code op `main` na merge `e71d9ea`, alleen gelezen; geldt voor elk aandeel.
**Git-basis bij onderzoek:** `a523217`

## Symptoom

1. **Omzet van de agent verdwijnt.** Geeft de agent `opening.omzet` als eigen getal of verwijzing met een reden, dan
   vervangt AIMM die door `netto_omzet` van het laatste boekjaar en laat de reden vallen. Een beredeneerde omzet,
   bijvoorbeeld na verkoop van een divisie, is zo niet meer mogelijk.
2. **Q4-sleutel als kwartaalopening.** Bij een boekjaareinde op 28 december 2025 telt de EODHD-sleutel 31 december
   2025 als kwartaal na het boekjaar. Tot het eerste kwartaalcijfer opent Ahold dan op dezelfde balans als het
   boekjaareinde, maar uit EODHD in plaats van ESEF en met het label `kwartaal`.

## Oorzaak

- `_kies_jaaromzet` in `backend/src/aimm/analytics/_run_input.py` (herstel R2-F5 van run 302) zet na de validatie
  altijd de jaaromzet. Spec 33 (resultaat 4) bedoelde met ‘`opening.omzet` blijft `netto_omzet` van het laatste
  boekjaar’ alleen dat de omzet niet naar het kwartaal gaat.
- `opening_values` in `backend/src/aimm/evidence/completeness.py` (herstel R3) telt elke sleutel strikt na het
  boekjaareinde, ook een sleutel enkele dagen erna die hetzelfde jaareinde beschrijft.

## Gewenst gedrag

1. **Omzet.** Laat de agent `opening.omzet` weg, of geeft hij die zonder reden, dan vult AIMM de jaaromzet met haar
   herkomst. Met een reden wint de waarde van de agent, met die reden in de herkomst, zoals bij kas, schuld en
   werkkapitaal. Ongeldige invoer blijft een fout. Erwin ziet bij Ahold dezelfde omzet zolang de agent haar volgt.
2. **Q4-sleutel.** Een kwartaalsleutel tot en met 7 dagen na het laatste boekjaareinde is dat boekjaareinde: de
   opening valt terug op het boekjaareinde, met het bestaande terugvalvoorbehoud. Een latere sleutel blijft de
   kwartaalopening. Erwin ziet dan tot het eerste kwartaal ‘laatste boekjaareinde’ bij de openingsposten.

## Acceptatie

- `test_opening_omzet_is_het_laatste_boekjaar` toetst: weggelaten omzet geeft de jaaromzet; een agentgetal met reden
  blijft staan met die reden.
- `test_q4_sleutel_na_een_boekjaareinde_op_28_december_is_de_opening` toetst: de sleutel van 31 december geeft de
  terugval op 28 december; een sleutel na de 7 dagen blijft de kwartaalopening.
- `sh scripts/check.sh` slaagt.

## Buiten deze opdracht

Het voorbehoud van de agent over kwartaalbalans en jaaromzet, omzet over de laatste vier kwartalen (geparkeerd) en
het opschonen van de overige tests van spec 33.
