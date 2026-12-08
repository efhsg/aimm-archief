# Aandelenstand per boekjaar bij een gebroken boekjaar

**Status:** open; bouwen na `sec-balans-juiste-10k` (eigen balansdatum van een 10-K)
**Doel:** de eerste analyse leidt de historische K/W-band af uit de aandelenstand per boekjaar, als basis voor het
prijsoordeel. Bij een boekjaar dat niet op 31 december eindigt, ontbreekt die stand in elk boekjaar, en rekent de
analyse met aangenomen multiples. Gezien bij Apple (boekjaar tot september): vijf boekjaren "aandelen_uitstaand
ontbreekt", oordeel VERKOPEN op multiples 16 tot 28.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes); KISS en YAGNI; goed genoeg voor het kwaliteit- en
prijsoordeel. Hetzelfde begrip als bij boekjaren tot 31 december (de EODHD-stand), met de SEC alleen waar EODHD
niets heeft. Bestaande mechanismen: de EODHD-koppeling in `backend/src/aimm/evidence/completeness.py` en de
SEC-aanvulling in `backend/src/aimm/evidence/normalization.py` en `api.py`. Geen nieuwe bron, geen nieuw scherm.
Geldt voor elk Europees en Amerikaans aandeel.
**Vastgelegd:** 8 december 2026, na de Apple- en Fiserv-proef; herschreven op besluit van Erwin ("Ja, herschrijven"):
beste data die de bronnen toelaten, met kosten en baten afgewogen.

## Symptoom

Het bevestigingsoverzicht van Apple toont `aandelen_uitstaand` op 30 september 2022 tot en met 2026 als "ontbrekend",
met reden "geen waarneming". Hetzelfde geldt voor elk boekjaar dat niet op 31 december eindigt (Siemens, Diageo,
Pernod, Nvidia).

## Oorzaak

EODHD levert `outstandingShares.annual` altijd per 31 december, ook bij een ander boekjaareinde. Kwartaalstanden staan
op 31 maart, 30 juni, 30 september en 31 december. `eodhd_period_links` koppelt een EODHD-sleutel alleen aan een
kalenderperiode met hetzelfde einde, en de kalender (`derive_fiscal_years`) kent alleen boekjaren. De jaarstand valt
dus naast elk gebroken boekjaar, en een kwartaalstand koppelt nergens aan. ESEF tagt de aandelenstand niet; de
SEC-aanvulling kent `aandelen_uitstaand` niet.

EODHD `outstandingShares` is het gewogen verwaterde aantal, ook bij boekjaren tot 31 december. Voor de K/W is dat de
gangbare noemer; het verschil met de stand op balansdatum (Apple 2025: 1,6%) verandert geen prijsoordeel (besluit
Erwin, 8 december).

## Gewenst gedrag

1. **EODHD-kwartaalstand op het boekjaareinde.** Heeft een boekjaar geen EODHD-jaarstand op zijn einde, dan telt een
   EODHD-kwartaalstand van `aandelen_uitstaand` op dat einde als de stand van dat boekjaar. "Op dat einde" volgt de
   bestaande marge van `eodhd_period_links`: dezelfde datum bij een EODHD-boekjaar, hooguit 7 dagen bij een
   ESEF-boekjaar. Het bronpad blijft dat van de kwartaalrij. Andere kwartaalwaarden koppelen niet aan een boekjaar.
2. **SEC-stand waar EODHD niets heeft.** Eindigt het boekjaar midden in een kwartaal (Nvidia, Walmart, Oracle), dan
   neemt de SEC-aanvulling het dimensieloze feit `us-gaap:CommonStockSharesOutstanding` (eenheid `shares`) op de
   balansdatum, met eenheid `aantal`, zonder valuta en zonder bewezen 0. Het komt uit de 10-K over dat boekjaar zelf
   (eigen balansdatum uit `sec-balans-juiste-10k`), zodat de stand ook na een latere splitsing bij de slotkoers van
   toen past (Nvidia 10:1 in juni 2024).
3. **Eén bron per boekjaar.** `_sec_values` voegt geen SEC-stand toe als EODHD voor dat boekjaar een stand heeft,
   jaar of kwartaal (punt 1). Nu kijkt die filter alleen naar EODHD-waarden van soort `boekjaar`.
4. **Wat ontbreekt, blijft ontbrekend:** een boekjaar midden in een kwartaal zonder 10-K, of een bedrijf dat aandelen
   alleen per klasse tagt.
5. **Wat Erwin daarna ziet:** na de release toont het bevestigingsoverzicht van Apple per boekjaar een
   EODHD-aandelenstand, en dat van Nvidia een SEC-stand met het 10-K-bronpad. Een nieuwe eerste analyse van zo'n
   aandeel heeft een historische K/W-band in plaats van aangenomen multiples.

## Acceptatie

- Eén test bij de bestaande koppel- of bevestigingstests in `backend/tests/test_evidence_volledigheid.py`:
  - normaal geval: een boekjaar tot 30 september met een kwartaalstand op 30 september en een jaarstand op
    31 december geeft `aandelen_uitstaand` op 30 september met de kwartaalwaarde;
  - faalgeval: een boekjaar tot 26 januari met alleen een kwartaalstand op 31 december geeft geen EODHD-stand.
- Eén test in `backend/tests/test_sec_feiten.py`:
  - normaal geval: `CommonStockSharesOutstanding` op de balansdatum in de 10-K over dat jaar geeft
    `aandelen_uitstaand` met die waarde en eenheid `aantal`, ook als de 10-K van het jaar erna een andere
    (herrekende) waarde op die datum heeft;
  - faalgeval: zonder dat feit in de eigen 10-K komt er niets, ook geen 0.
- `sh scripts/verify-aandelenstand-gebroken-boekjaar-live.sh --acceptatie`, naar het patroon van
  `verify-sec-feiten-live.sh` (EODHD- en SEC-import), importeert Apple (AAPL.US) en Nvidia (NVDA.US); tolerantie 0:
  - Apple 2025-09-30: 15.004.697.000 uit EODHD `outstandingShares.quarterly` (2025-Q3), geen SEC-stand;
  - Nvidia 2026-01-25: 24.304.000.000 uit 10-K 0001045810-26-000021 (SEC companyfacts);
  - Nvidia 2024-01-28 (vóór de splitsing): 2.464.000.000 uit 10-K 0001045810-24-000029.
  - Het script noemt de bevestigingspagina's die Erwin opent.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Bij een boekjaar tot 31 december telt de EODHD-stand één keer, zoals nu.
- De stand op de peildatum (ouderdomsregel van run 345) blijft zoals zij is.
- Een EODHD- of ESEF-waarde gaat voor; SEC vult alleen aan.
- Bestaande snapshots en analyses veranderen niet.

## Buiten deze opdracht

- De keuze van de 10-K voor de andere standen (eigen bugfix `sec-balans-juiste-10k`, eerst te bouwen).
- De EV/EBITDA-band, die ook de andere EV-posten vraagt.
- Apple meldt rente niet apart; dat ligt aan de bron.

## Reparatie

- De koppeling zocht voor een boekjaar alleen EODHD-jaarrijen. Daardoor bleef de passende kwartaalstand buiten het
  snapshot. De SEC-aanvulling had geen aandelenstand en de bestaande selectie voor andere balansposten staat een
  latere 10-K met vergelijkende cijfers toe.
- De bevestiging en de SEC-filter gebruiken dezelfde EODHD-koppeling voor aandelenstanden. Als de jaarstand
  ontbreekt, telt een passende kwartaalstand binnen de bestaande datummarge, met haar eigen datum en bronpad.
  SEC vult een open boekjaar aan met `CommonStockSharesOutstanding` in `shares` op de eigen balansdatum van de 10-K.
  Die stand telt als `aantal` zonder valuta. Ontbreekt het ondernemingsfeit, dan blijft de stand open.
  Valt de peildatum samen met het boekjaareinde, dan blijft de bestaande selectie voor de peildatum gelden.
- `test_kwartaalaandelen_tellen_alleen_als_jaarstand_op_het_boekjaareinde` legt de koppeling voor september, de
  ESEF-marge, de ontbrekende koppeling voor januari en de voorrang van de jaarstand vast.
  `test_aandelenstand_komt_van_de_eigen_balansdatum` legt vast dat het eigen feit vóór de splitsing telt en dat
  een klassespecifiek feit geen stand oplevert, ook als de latere 10-K een herrekend ondernemingsfeit heeft.
- Het nieuwe live-script controleert de drie gevraagde bronwaarden in bevestiging en snapshot met tolerantie 0
  en schrijft de links naar de bevestigingspagina’s van Apple en Nvidia.

### Werkelijke balansdatum

- De SEC-normalisatie nam het juiste aantal over, maar verving de datum van het feit door de EODHD-jaarsleutel.
  Bevestiging, snapshot en historische koersselectie gebruikten daardoor het maandultimo.
- Een aangevulde SEC-aandelenstand houdt de balansdatum uit de eigen 10-K. Bij een EODHD-boekjaar met een
  afgerond einde gebruikt de kalender die datum voor het boekjaar en behoudt zij de oorspronkelijke sleutel
  voor de koppeling met EODHD en de rekenvaluta. De selectie van de overige SEC-posten gebruikt dezelfde
  leverancierssleutel als voorheen. Bij een ESEF-boekjaar moet de SEC-stand op de bekende balansdatum vallen.
- De aangevulde normalisatietest dekt het verschil tussen balansdatum en jaarsleutel, de grens van zeven dagen
  en de bekende ESEF-datum. De ketentest legt vast dat 25 januari in bevestiging en snapshot staat, dat de
  EODHD-omzet aan hetzelfde boekjaar gekoppeld blijft en dat de historie de slotkoers van 23 januari gebruikt.

### Bestaande keuze en rekenvaluta

- De kalender gebruikte na SEC-import de balansdatum, terwijl bestaande waarnemingen en keuzes nog onder de
  oorspronkelijke EODHD-periode stonden. Bij het lezen koppelen die vastgelegde gegevens nu aan hetzelfde
  boekjaar als soort, label en oorspronkelijke datums overeenkomen. Daardoor blijft de documentkeuze actief
  en gebruikt een nieuw snapshot haar gekozen aantal met de slotkoers van het werkelijke boekjaareinde.
- Kalender- en valutabepaling lazen altijd genormaliseerde bronwaarden. Ze lezen die nu wanneer een bruikbare
  SEC-levering het boekjaareinde kan corrigeren. Bevestiging en snapshot halen de bronwaarden op zoals nodig.
- De uitgebreide ketentest kiest vóór SEC-import 24.514.000.000 aandelen uit een document en controleert
  dezelfde actieve keuze, het aantal in het snapshot en de historie na de import. De bestaande valutatoets
  controleert ook dat het pad zonder bruikbare SEC-levering geen genormaliseerde feiten opvraagt.
