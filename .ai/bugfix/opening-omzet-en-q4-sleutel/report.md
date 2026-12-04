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
2. **Q4-sleutel.** Een kwartaalsleutel binnen 31 dagen na het laatste boekjaareinde beschrijft dat boekjaareinde:
   geen kwartaalopening, maar de bestaande terugval met voorbehoud. Dat geldt bij het maken van een snapshot én bij
   het lezen van een bestaand snapshot. Een latere sleutel blijft de kwartaalopening.
3. **Wat Erwin ziet.** Bij Ahold dezelfde omzet zolang de agent haar weglaat of volgt; tot het eerste
   kwartaalcijfer ‘laatste boekjaareinde’ bij de openingsposten.

## Acceptatie

- `test_opening_omzet_is_het_laatste_boekjaar`: weggelaten omzet geeft de jaaromzet; een agentwaarde blijft staan;
  een omzet van nul of lager geeft een fout.
- De bestaande Q4-test (nieuwe naam mag): de sleutel van 31 december geeft de terugval op 28 december, ook op een
  bestaand snapshot; een sleutel van 31 maart blijft de kwartaalopening.
- `sh scripts/check.sh` slaagt.

## Buiten deze opdracht

Herkennen wie een reden schreef, de eenheid of valuta van een eigen agentgetal in de adviesprompt, hergebruik van een
opgeslagen run bij gelijke identiteit, het voorbehoud van de agent over balans en omzet, en omzet over de laatste
vier kwartalen (geparkeerd).

## Reparatie

**Oorzaak.** `_kies_jaaromzet` (`backend/src/aimm/analytics/_run_input.py`) verving na de validatie elke omzet door
de jaaromzet. `opening_values` (`backend/src/aimm/evidence/completeness.py`) en `openingsdatum`
(`backend/src/aimm/analytics/basislijn.py`) telden elke sleutel strikt na het boekjaareinde als kwartaal.

**Wijziging.**

- Omzet: `_kies_jaaromzet` is weg. Het nieuwe `_vul_omzet_in` vult alleen een weggelaten `opening.omzet` met
  `netto_omzet` van het laatste boekjaar, met verwijzing en herkomst. Een getal of verwijzing van de agent lost
  op zoals de andere openingsposten en blijft staan. `null` faalt in `rekeninvoer` ("vereist een eindig getal").
  `los_op` weigert nul of negatief direct na `rekeninvoer`, dus vóór de schaalcontrole en de opslag. In de
  aannamevorm is `omzet` niet meer verplicht in `Stand`. De prompt zegt dat de agent haar kan weglaten.
- Q4-sleutel: beide modules hebben `Q4_MARGE = 31 dagen`. `opening_values` neemt alleen sleutels die meer dan
  31 dagen na het boekjaareinde liggen. Bij een bestaand snapshot met een kwartaaldatum binnen die marge valt
  `openingsdatum` terug op het boekjaareinde, met de reden "de EODHD-kwartaalsleutel … beschrijft het
  boekjaareinde …". Het bestaande voorbehoud neemt die reden op.

**Bewijs.** Deze stap draaide geen tests. Ruff format en ruff check, mypy en lint-imports in `backend/` zijn
geslaagd. Twee tests in `backend/tests/test_opening_peildatum.py` falen zonder de fix:

- `test_opening_omzet_is_het_laatste_boekjaar` is herschreven: weggelaten omzet geeft 92.352.000.000 met
  periode 2025; een agentgetal van 89.354.000.000 met reden blijft staan; `null`, nul en −5 geven een fout.
- `test_q4_sleutel_na_een_boekjaareinde_op_28_december_is_geen_kwartaalopening` vervangt de oude Q4-test. Met
  de sleutel 31-12-2025 geeft `opening_values` geen waarden. Een bestaand snapshot met die sleutel opent op
  28-12-2025 (`boekjaareinde`, kas en schuld uit het boekjaar, de sleutel in het voorbehoud). De sleutel
  31-03-2026 blijft de kwartaalopening, zowel in `opening_values` als bij het lezen van een snapshot.

### Herstel R1-F1 en R1-F2

- **R1-F1.** Twee unittests in `backend/tests/test_eerste_analyse.py` en één integratietest in
  `backend/tests/test_eerste_analyse_integration.py` lieten `opening.omzet` weg om een tweede validatiefout te
  krijgen: `test_een_run_of_laatste_weigering_zonder_run`, `test_onbekend_pad_verwerpt_ook_eerdere_wijzigingen_in_de_lijst`
  en `test_api_toegang_opslag_en_herstel`. Met deze bugfix is een weggelaten omzet geldig, want AIMM vult de
  jaaromzet in. De tests geven nu een omzet zonder reden (`"100"`). Die blijft een fout zoals bij elke andere
  openingspost, dus de tests toetsen weer dezelfde herstelroute. De productcode is niet gewijzigd.
- **R1-F2.** `test_opening_omzet_is_het_laatste_boekjaar` dekt weer de verwijzingsgevallen. Een geldige
  verwijzing naar `netto_omzet` 2024 met reden blijft staan: omzet 89.354.000.000, met dezelfde verwijzing en
  reden in de herkomst. Een verwijzing naar 2026, die in het snapshot ontbreekt, geeft de fout
  "opening.omzet: … ontbreekt" en valt niet terug op de jaaromzet.
- Deze stap draaide geen tests. Ruff format, ruff check en mypy in `backend/` zijn geslaagd.
