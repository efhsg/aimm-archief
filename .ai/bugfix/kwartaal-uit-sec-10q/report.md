# Nieuwste kwartaal uit de SEC-10-Q-feiten

**Status:** open
**Methode met bron:** Een waardering rekent met de laatst gepubliceerde cijfers op de peildatum (point-in-time). De
twaalf maanden tot het laatste kwartaal: TTM = laatste boekjaar + lopend boekjaar-tot-nu (YTD) − dezelfde YTD een jaar
eerder. Beide YTD-waarden komen uit hetzelfde bericht. Dit is de gangbare LTM-berekening (Damodaran, *Investment
Valuation*; CFA Institute, *Equity Asset Valuation*). Bij verschil beslist de bronvolgorde ESEF > SEC > document >
EODHD (besluit D2); het verschil is een melding.
**Doel:** Elk snapshot opent op het nieuwste gepubliceerde kwartaal waarvan één bron een complete balans geeft, en
rekent de TTM tot dat kwartaal. Voor VS-filers is die bron de getagde 10-Q, die AIMM al importeert. Eén regel voor
opening en TTM geldt voor elke bron (SEC, document, EODHD), en de analyse kent geen bron.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes), [codestandaard](../../../.claude/rules/coding-standards.md)
en [testing.md](../../../.claude/rules/testing.md). Bestaande mechanismen hergebruiken: de SEC-import
(`SEC_COMPANYFACTS_URL`), de tagmapping van de 10-K-route, `OPENING_CONCEPTS`, `TTM_CONCEPTS`, `Q4_MARGE` en
`_ttm_basis`. Geen nieuwe bron, geen nieuw begrip, geen UI-wijziging.
**Vastgelegd:** 12 december 2026, [controle Lululemon ronde 3, H1](../../../artifacts/controle/LULU-2026-12-12/verslag-ronde3.md)
(lokaal). Vervolg op [nieuwste-kwartaal-uit-kwartaalbericht](../.archive/nieuwste-kwartaal-uit-kwartaalbericht/report.md)
(run 500), dat 10-Q-XBRL buiten de opdracht liet.

## Symptoom

- Lululemon nr. 5 (snapshot `63fa8b77`) opent nog op 31 juli 2026, met TTM tot juli en 112,9 mln aandelen.
- Het 10-Q over Q3 (einde 1 november, ingediend 8 december) staat gelezen in het dossier. Van de vijf balansposten
  accepteerde de documentlezing alleen de kas. Daardoor vervalt ook de TTM uit het bericht.
- De melding noemt de kas als ontbrekend, terwijl die gelezen is.
- De SEC-levering van 9 december (CIK 0001397187) bevat dat 10-Q volledig, als getagde feiten:

  | Begrip | Tag | 1 nov 2026 (mln USD) |
  |---|---|---|
  | Liquide middelen | `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` | 1.159,9 |
  | Voorraden | `InventoryNet` | 1.994,1 |
  | Leveranciersschulden | `AccountsPayableCurrent` | 335,6 |
  | Leases | `OperatingLeaseLiabilityCurrent` + `…Noncurrent` | 345,3 + 1.832,2 |
  | Aandelen | `CommonStockSharesOutstanding` | 104,01 mln |
  | YTD 2026 / 2025 | omzet, `OperatingIncomeLoss`, afschrijvingen, CFO, inkoop | beide jaren |

  Er is geen schuldtag (geen leningen) en geen vorderingentag.
- **Effect bij Lululemon:** aandelen 104,0 in plaats van 112,9 mln, nettoschuld 1.017,6 in plaats van 751,4, TTM-EBITDA
  2.366,8 in plaats van 2.509,6, EV/EBITDA bij P0 4,63× in plaats van 3,93×.

## Oorzaak

- `sec_filings` (`evidence/normalization.py:777`) laat alleen `form == "10-K"` door. De 10-Q-feiten staan lokaal, maar
  worden niet genormaliseerd.
- `opening_values` en `ttm_values` (`evidence/completeness.py:1323`, `:1749`) gaan uit van EODHD-kwartaalsleutels.
  Het bericht vult alleen aan of opent als terugval, en de TTM uit het bericht hangt aan die terugval. Er zijn zo drie
  bronspecifieke routes naar dezelfde begrippen.

## Gewenst gedrag

1. **10-Q-feiten normaliseren.** De SEC-normalisatie leest ook 10-Q-feiten met dezelfde tagmapping als de 10-K-route:
   - balansstanden op het kwartaaleinde;
   - YTD-stromen van beide jaren, met hun begin- en einddatum;
   - `CommonStockSharesOutstanding` op de balansdatum.
   De 10-K-regels voor bruto schuld inclusief leases (AF-14, "geen tag" telt als nul met melding) gelden ook voor de
   10-Q. Verhoog de normalisatieversie, zodat de bewaarde SEC-leveringen zonder leveranciersrequest opnieuw
   normaliseren.
2. **Eén opening, los van de bron.** Kandidaten zijn de kwartaaleinden na het laatste boekjaareinde en uiterlijk op
   de peildatum, uit elke bron. Kwartaaleinden binnen `Q4_MARGE` gelden als hetzelfde kwartaal (EODHD 31-10, SEC 1-11).
   - Per kwartaal kiest de bronvolgorde per post.
   - Het nieuwste kwartaal waarop alle vijf `OPENING_CONCEPTS` één datum delen, opent. De aandelenstand en de
     kortlopende beleggingen komen van dezelfde datum als een bron die geeft.
   - Ontbreekt een post, dan valt de hele opening terug naar het vorige complete kwartaal. Posten van verschillende
     datums mengen nooit.
   - De melding noemt per overgeslagen kwartaal precies welke post ontbreekt.
3. **Eén TTM-regel.** Per `TTM_CONCEPTS`-stroom op het openingskwartaal geldt:
   - **YTD-route:** boekjaar + YTD − vorige YTD als een bron (SEC of document) beide YTD-waarden geeft. De vorige
     YTD komt uit hetzelfde bericht.
   - **EODHD-route:** anders vier EODHD-kwartalen, zoals nu.
   - **Melding:** wijken de routes meer dan 0,5% af, dan beslist de bronvolgorde en komt er een melding.
   - **Grondslag:** de grondslagtoets van run 477 (`_ttm_basis`) geldt voor elke route.
   - **Ontbrekend:** zonder beide YTD-waarden en zonder vier kwartalen ontbreekt de TTM met reden.
4. **Volgmoment.** Dat volgt uit de opening. Het noemt dus het bericht na het openingskwartaal.
5. **Wat Erwin daarna ziet:** na "Snapshot maken" en een nieuwe analyse voor Lululemon:
   - opening op 1 november 2026, met de 10-Q als bron;
   - 104,0 mln aandelen;
   - TTM-omzet en TTM-bedrijfsresultaat tot en met Q3;
   - als volgmoment het Q4-bericht.

## Acceptatie

- `sh scripts/verify-kwartaal-uit-sec-10q-live.sh --acceptatie`
- Tests per regel, door bestaande tests aan te passen of aan te vullen: één normaal en één faalgeval.
  - **Regel 1:** een 10-Q-feit normaliseert met datum en accession. Een feit met dimensies telt niet.
  - **Regel 2:**
    - Een complete SEC-balans op een nieuwer kwartaal opent, ook als de EODHD-rij van dat kwartaal onbruikbaar is.
    - Met vier posten valt de hele opening terug, met een melding over de ene ontbrekende post.
  - **Regel 3:**
    - YTD uit één bericht geeft boekjaar + YTD − vorige YTD.
    - Wijkt EODHD meer dan 0,5% af, dan volgt een melding en wordt niets overschreven.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- **Live-proef:**
  - Het script maakt in de acceptatieomgeving voor LULU.US een snapshot op peildatum 12 december 2026.
  - Het controleert dan: opening 2026-11-01 met bron `sec`; aandelen 104.013.000; TTM-omzet 10.871,4 mln (±0,5%,
    vindplaats 10-K 0001397187-26-000020 en 10-Q 0001397187-26-000150).
  - Het schrijft `artifacts/acceptatie/verify-kwartaal-uit-sec-10q-live.log`.
  - Het maakt ook een snapshot voor ASML.AS. Die opening blijft gelijk aan nu (30 september 2026, EODHD).

## Beschermde invarianten

- Bestaande snapshots en analyses veranderen niet.
- Zonder SEC-kwartaalfeiten (EU, buitenlandse filers) geeft een bruikbare EODHD-balans met vier kwartalen exact
  dezelfde opening en TTM als nu. De documentroute van run 500 blijft werken.
- De 10-K-route en haar meldingen blijven gelijk.
- Een ontbrekende of tegenstrijdige waarde wordt gemeld, nooit stil overschreven of weggegooid.
- Mislukt ophalen of lezen, dan komt er toch een snapshot (run 490).

## Buiten deze opdracht

- **De citaattoets van de documentlezing:** een kolomkop in een andere passage. Voor VS-filers niet meer nodig. Eerst
  een EU-controle die laat zien dat het oordeel ervan afhangt.
- **De aandelenstand van het voorblad (`dei`):** die is recenter, maar ligt na de balansdatum.
- **Exchangeable shares van Lulu Canadian Holding:** dat is een vraag van de volgende controle.
- **Getagde tussentijdse cijfers van buitenlandse filers (6-K):** ASML opent al op het nieuwste kwartaal via EODHD.
- **De vorderingentag (`AccountsReceivableNetCurrent`) in de jaarroute:** controle LULU ronde 3, L1.
