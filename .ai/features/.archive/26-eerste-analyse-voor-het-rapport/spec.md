# Eerste analyse levert ook de rapportinvoer

**Doel** — Elke eerste analyse, voor elk aandeel, levert naast een bruikbare modelzone ook de invoer die het rapport
draagt: verkoopmaatstaf, kasbasis, uitkeringen en alternatieven. Wat het snapshot draagt, komt in het rapport.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes): het doel van de agent verbreden en hem de
bestaande velden tonen. Geen nieuwe weigering: een veld dat het snapshot niet draagt, wordt analistinvoer met reden
of blijft weg.

**Aanleiding.** Ahold-run `74e843ff` (2 december 2026): verkoopaanname `economisch` in alle vier scenario's, geen
`uitkeringen`, `alternatieven`, `historische_kasbasis` of jaar-`kasbasis`. Het snapshot bevat wel EV/EBITDA-historie
(band 5,5–6,8×), operationele kasstroom, investeringen, dividend en inkoop over 2025. Het rapport toonde
‘[ontbreekt: maatstaf]’ (p. 1–3), ‘Dividend: brongebonden invoer ontbreekt’, ‘Kasbasis van het boekjaar is
onbewezen’ en ‘Alternatieven ontbreken’. Oorzaak: de beurt krijgt alleen het rekencontract (`Invoer`) als vorm;
de aanvullende velden (`analytics/_run_input.py:356-366`) ziet ze niet, en haar doel noemt alleen de modelzone
(`application/eerste_analyse_prompt.py`).

## Resultaat

1. **Doel.** De beurt werkt naar een bruikbare modelzone én een rapport dat de belegger koopwaardering, kasbrug en
   aandeelhoudersrendement toont. Ze kiest een verkoopmaatstaf met multiple als het snapshot een historie draagt en
   onderbouwt die met die historie. De kasstroom voor aandeelhouders in jaar 1 van het basisscenario sluit aan op de
   gerealiseerde kasbasis van het laatste boekjaar in het snapshot; wijkt ze meer dan 10% af, dan verklaart
   `kasbrugafwijking` waarom, met bron.
2. **Vorm.** De aannamevorm toont de aanvullende velden die het rapport leest (`uitkeringen`, `alternatieven`,
   `historische_kasbasis`, `kasbrugafwijking`) met de vorm die hun lezer in Analytics verwacht, beschreven op één plek. De jaar-kasbasis
   in het rekencontract krijgt een vindplaats uit de snapshotherkomst.
3. **Leesbare redenen.** Bedragen in redenen staan leesbaar (‘€ 4,79 mrd’), niet als ruw getal.
4. **Wat Erwin ziet.** Na **Eerste analyse opstellen** en **Rapport maken** toont het rapport een verkoopmaatstaf
   (p. 1–3), ‘Terug aan aandeelhouders’ (p. 1), kasstroom per scenario (p. 2), de kasbrugtoets (p. 4) en
   alternatieven (p. 5), elk met herkomst. Wat niet lukte, toont zijn reden.

## Meetbare acceptatie

- **Eenheidstest via de eerste analyse.** De testschrijver ontvangt de rapportopdracht uit resultaat 1 en de
  aannamevorm met de velden en subvelden voor `uitkeringen`, `alternatieven` en `historische_kasbasis` uit resultaat 2.
  Hij levert deze drie onderdelen en een EV/EBITDA-verkoopaanname terug. De opgeslagen run bevat de aangeleverde
  waarden in de aanvullende invoer en de verkoopaanname in het bijbehorende scenario.
- `sh scripts/check.sh` slaagt.
- Registreer `26-eerste-analyse-voor-het-rapport` bij de ketenstap `eersteanalyse`.

## Beoordeelbare acceptatie

De verkoopmultiple van Ahold ligt in of nabij de historische band, of de reden zegt waarom niet.
De kasbrugtoets van Ahold is aansluitend of verklaard. Referentie: gerealiseerd 2025 is € 2,22 mrd (operationele
kasstroom 6,989 − kascapex 2,564 − rente buiten CFO 0,261 − leasebetalingen 1,944, runsnapshot); run `947516b5`
kwam met € 1,585 mrd 29% lager uit, zonder verklaring.
Voor boekjaar 2025 vergelijkt Erwin het dividend met de ongeronde EUR-waarde van `betaald_dividend` in het
runsnapshot (boekjaareinde 28 december 2025, tolerantie 0,5%). De snapshotpost `inkoop_eigen_aandelen` over
diezelfde periode is netto-inkoop ([Ahold-bronproef](../../../../scripts/verify-esef-live.sh), € 1.008 mln).
Bruto-inkoop en uitgifte krijgen elk hun eigen bedrag en vindplaats als het snapshot die draagt. Is alleen
netto-inkoop bekend, dan blijft bruto-inkoop open en vermeldt het rapport waarom.

## Beschermde invarianten

- Eerste analyse leest alleen het snapshot; geen webrequest.
- Rekenregels en opgeslagen runs blijven gelijk.
- Een ontbrekend aanvullend veld weigert de beurt niet.

## Buiten deze opdracht

De aanbeveling (spec 25), de opmaak van het rapport en nieuwe snapshotbegrippen.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` zet Ahold klaar via de stap `eersteanalyse`.
Erwin klikt **Eerste analyse opstellen** en daarna **Rapport maken**, en ziet de onderdelen uit resultaat 4.
