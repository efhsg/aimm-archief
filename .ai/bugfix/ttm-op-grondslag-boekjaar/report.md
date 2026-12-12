# TTM op de grondslag van het boekjaar

**Status:** open
**Methode met bron:** Een multiple vergelijkt alleen goed als teller, noemer en vergelijkingsreeks dezelfde definities
en dezelfde verslaggevingsgrondslag gebruiken (McKinsey *Valuation*, Koller e.a., H. 18, multiples; Damodaran,
*Investment Valuation*, H. 17, consistentie van multiples). De twaalf maanden tot de peildatum (TTM) moeten dus op de
grondslag staan van het boekjaar waarmee band, basislijn en verkoopwaarde rekenen.
**Doel:** De TTM-stromen op de peildatum staan op dezelfde grondslag als de boekjaarwaarde volgens de bronvolgorde
(besluit D2). Dat geldt voor elk aandeel. Het raakt vooral een aandeel met kwartaalcijfers op een andere grondslag
(ASML: kwartalen in US GAAP, jaarverslag in IFRS), en verder elke EODHD-kwartaalreeks die van de leidende bron afwijkt.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes), [codestandaard](../../../.claude/rules/coding-standards.md)
en [testing.md](../../../.claude/rules/testing.md); het bestaande mechanisme hergebruiken (`ttm_values` en
`_ttm_year_check` in `evidence/completeness.py`, `year_values` zoals `opening_values` ze krijgt, `notice` op
`SnapshotValue`, de tolerantie van 0,5% uit de [werkwijze](../../../.claude/rules/workflow.md#ontwikkelcyclus));
geen nieuw begrip, geen nieuwe bron, geen UI-wijziging.
**Vastgelegd:** 12 december 2026, uit bevinding M1 van de controle van ASML (analyse `2be2fcae`, snapshot `dc5b8083`,
11 december; [verslag](../../../artifacts/controle/ASML-2026-12-11/verslag.md), lokaal).

## Symptoom

Bij ASML is EV/EBITDA bij P0 **27,3×**: EV €443,68 mrd gedeeld door TTM-EBIT €15.217,8 mln plus TTM-afschrijvingen
€1.024,4 mln, beide uit EODHD-kwartalen in US GAAP. De band en de verkoopmultiple rekenen met IFRS-boekjaren. Voor
boekjaar 2025 telt het snapshot (bron, waarde, melding met de EODHD-jaarwaarde):

| Begrip | Telt (bron) | EODHD-jaarwaarde | Verhouding |
|---|---|---|---|
| `bedrijfsresultaat_ifrs` | 12.054,0 (ESEF) | 11.301,4 | 1,0666 |
| `afschrijvingen_amortisatie` | 1.432,8 (document) | 1.025,9 | 1,3966 |
| `capex_totaal` | 2.710,4 (ESEF) | 1.573,6 | 1,7224 |
| `aandelengebaseerde_beloning` | 215,4 (ESEF) | 202,3 | 1,0648 |
| `netto_omzet` | 32.667,0 (document) | 32.667,3 | binnen 0,5% |

Op één grondslag is EV/EBITDA bij P0 circa **25,1×** (EV / (15.217,8 × 1,0666 + 1.024,4 × 1,3966)). Houdt de
verkoopmultiple de multiple bij P0 vast, dan daalt de gewogen IRR van circa 13,5% naar 11,5%.

## Oorzaak

`_ttm_year_check` toetst de vier kwartalen alleen tegen de EODHD-jaarwaarde uit dezelfde levering. Bij ASML staan
beide in US GAAP, dus de toets slaagt. Niemand legt de kwartalen naast de jaarwaarde die volgens de bronvolgorde telt.

## Gewenst gedrag

1. **Grondslagtoets per TTM-stroom.** `ttm_values` krijgt de snapshotwaarden van het boekjaar (`year_values`). Per
   begrip in `TTM_CONCEPTS` vergelijkt het de EODHD-jaarwaarde van het toetsjaar met de waarde die voor dat boekjaar
   telt, in dezelfde valuta. Wijkt die meer dan 0,5% af, dan wordt de TTM-waarde `som van de kwartalen × (telt /
   EODHD-jaar)`. De `notice` noemt de bron die telt, beide jaarwaarden en de factor. Binnen 0,5%, of als EODHD zelf
   telt, blijft de TTM de som van de kwartalen zonder melding. De TTM-omzet een jaar eerder krijgt dezelfde factor
   als de TTM-omzet.
2. **Geen herschaling zonder grond.** Bij verschillende valuta, een jaarwaarde nul, verschillende tekens van de
   jaarwaarden of een te herschalen TTM-kwartaalsom met een teken tegengesteld aan beide jaarwaarden, ontbreekt de
   TTM van dat begrip met die reden (`Ruling` "ontbrekend"). Bij terugval rekent de multiple bij P0
   volledig op het laatste boekjaar.

*Erwin beoordeelt bij ASML in Analyse de EV/EBITDA bij P0. Met de invoer onder Symptoom is die circa 25×.
Het snapshot noemt de herschaling bij de herkomst van de aangepaste TTM-waarden.*

## Acceptatie

- `sh scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh --acceptatie` logt uit het nieuwe snapshot per
  TTM-begrip de waarde, EODHD-kwartaalsom, beide jaarwaarden en de melding. Toets waarde en melding daarmee volgens
  regel 1 (rekentolerantie 0,5%). Het log noemt EV/EBITDA bij P0 uit de eerste analyse. Die is EV / (TTM-EBIT +
  TTM-afschrijvingen) uit dezelfde runinvoer (tolerantie 0,5%).
- Pas tests in `backend/tests/test_opening_peildatum.py` aan of vul ze aan met per regel één normaal en één
  faalgeval. Boven 0,5% volgt herschaling met melding, binnen 0,5% blijft de som zonder melding. Een jaarwaarde nul,
  verschillende tekens van de jaarwaarden of een tegengesteld teken bij de te herschalen TTM-kwartaalsom geeft "ontbrekend".
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Bestaande snapshots en analyses veranderen niet; alleen een nieuw snapshot krijgt de herschaalde TTM.
- Een aandeel waarvan de EODHD-jaarwaarden binnen 0,5% van de leidende bron liggen, krijgt exact dezelfde TTM als nu.
- De jaarsomtoets tegen de EODHD-jaarwaarde blijft; de grondslagtoets komt erbij.

## Buiten deze opdracht

- Of de afschrijvingen uit het document (1.432,8, de kasstroompost) financieringsamortisatie bevatten.
- IFRS-tussentijdse cijfers uit halfjaar- of kwartaalberichten als TTM-bron.
- De keuze van de verkoopmultiple door de agent; die ziet alleen de gecorrigeerde multiple bij P0.

## Reparatie

**Oorzaak.** `ttm_values` kende alleen de EODHD-levering: `_ttm_year_check` legt de kwartalen naast de
EODHD-jaarwaarde uit dezelfde levering en geen stap legt die jaarwaarde naast de boekjaarwaarde die volgens de
bronvolgorde telt. Bij ASML staan kwartalen en EODHD-jaar beide in US GAAP, dus de TTM bleef US GAAP.

**Wijziging.**
- `evidence/completeness.py`: `_ttm_year_check` geeft de bewezen EODHD-jaarrij terug en `_ttm_quarters` levert
  die naast de vier kwartalen. `ttm_values` krijgt `year_values` (de snapshotwaarden, zoals `opening_values`) en
  toetst per begrip in `TTM_CONCEPTS` met `_ttm_basis`: zonder eenduidige boekjaarwaarde of als EODHD telt (eerste
  bron), of binnen 0,5% van de waarde die telt, blijft de som zonder melding. Anders wordt de TTM
  `som × (telt / EODHD-jaar)` met een `notice` die de bron, beide jaarwaarden en de factor noemt; de
  EODHD-bron houdt de kwartaalsom. Andere valuta, een jaarwaarde nul of verschillende tekens van de jaarwaarden,
  of een kwartaalsom met een teken tegengesteld aan beide, geeft een `Ruling` "ontbrekend" met de reden. De
  TTM-omzet een jaar eerder krijgt dezelfde factor. Bij een ontbrekende TTM-EBIT of -afschrijving rekent
  `_ev_bij_p0` al volledig op het laatste boekjaar; daar is niets veranderd.
- `evidence/api.py`: de snapshotbouw geeft `year_values=values` door.
- `scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh`: het log noemt per TTM-begrip waarde,
  kwartaalsom, jaarwaarde 2025 die telt, EODHD-jaarwaarde en melding met de toets volgens regel 1 (`TTM … ok`),
  en EV/EBITDA bij P0 naast EV / (TTM-EBIT + TTM-afschrijvingen) uit dezelfde runinvoer (`EV-EBITDA-P0 … ok`).

**Bewijs.** `backend/tests/test_opening_peildatum.py`:
`test_ttm_op_de_grondslag_van_het_boekjaar` (ESEF 484 tegen EODHD 440: TTM 485 → 533,5 en een jaar eerder
430 → 473 met melding; ESEF 441: 485 zonder melding; nul en tegengesteld teken: ontbrekend) en
`test_ttm_zonder_grond_bij_een_kwartaalsom_tegen_beide_jaarwaarden`. Zonder de wijziging falen beide (geen
`year_values`, geen herschaling). Uitgevoerd: `sh scripts/check.sh` (exit 0, LAAG 1 GESLAAGD) en de
integratietests van `test_opening_peildatum`, `test_kwartaalopening_document`, `test_eerste_analyse_integration`,
`test_esef_leidend_integration`, `test_snapshot_http_integration`, `test_evidence_integration` en
`test_nieuwe_analyse_integration` (24 passed). De live-proef is niet gedraaid.

### Herstel R1-F1 en R1-F2

**R1-F1 (regel 1 in de live-proef).** De snapshottoets liet een ontbrekende TTM door, accepteerde elke melding en
nam de "telt"-waarde uit de bevestiging. Nu toetst `ttm_toets` in de proef per TTM-begrip: een ontbrekende TTM,
jaarwaarde 2025 die telt (uit het snapshot) of EODHD-jaarwaarde 2025 (uit de bevestiging) is een afwijking. Telt
EODHD of ligt het verschil binnen 0,5%, dan moet de TTM gelijk zijn aan de kwartaalsom en zonder melding. Anders
moet hij binnen 0,5% van `kwartaalsom × telt / EODHD-jaar` liggen. De melding moet dan de bron die telt
(`SOURCE_NAMES`) noemen, beide jaarwaarden (0,5%) en de factor (0,0001). De shell eist voor alle vijf begrippen
een regel `TTM <begrip> … ok`; het alternatief `ontbreekt` is weg.

**R1-F2 (EV/EBITDA bij P0 op TTM).** De toets vulde ontbrekende TTM-posten aan met boekjaarcijfers en keek niet naar
de periode. Nu is het een afwijking als de periode van `bij_p0.ev_ebitda` geen `ttm` is, als TTM-EBIT of
TTM-afschrijvingen in het snapshot van de run of in de kwartaalgrondslag van de run (`ev_bij_p0.waarden`) ontbreken,
of als een EV-post ontbreekt. De noemer komt uit de TTM-waarden van het snapshot, en de run moet die waarden
overnemen (0,5%). De shell eist `EV-EBITDA-P0 <waarde> periode ttm … ok`.

**Bewijs.** Een lokale replay van `ttm_toets` met de ASML-getallen uit Symptoom (EBIT 15.217,8 × 12.054,0 /
11.301,4) gaf `ok` voor de juiste herschaling met ESEF-melding en voor omzet binnen 0,5%. Het gaf `afwijking` voor
een verkeerde bron (document), een willekeurige melding, een niet-herschaalde som en een ontbrekende TTM. De
EV-toets is niet lokaal herhaald; zij draait alleen in de live-proef, die hier niet is gedraaid.
`sh scripts/check.sh`: exit 0, LAAG 1 GESLAAGD.

### Herstel R2-F1

**Geschonden regel.** De beschermde invariant "de jaarsomtoets tegen de EODHD-jaarwaarde blijft". De proef eiste
een TTM voor alle vijf begrippen. Bij ASML wijst de jaarsomtoets TTM-capex en TTM-aandelenbeloning terecht af,
omdat de kwartaalsom 2025 meer dan 0,5% van de EODHD-jaarwaarde afwijkt. Daardoor stopte de proef vóór de eerste
analyse.

**Wijziging** (`scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh`). Een ontbrekende TTM is in `ttm_toets` alleen `ok`
als de reden de afwijzing door de jaarsomtoets is en de proef die zelf narekent. Daarvoor leest `levering_kwartalen`
de nieuwste EODHD-fundamentalslevering van ASML.AS uit `evidence.deliveries` en normaliseert die met `normalize`,
zoals de import. De proef telt de vier kwartalen binnen de boekjaarperiode 2025 van het snapshot op. Die jaarsom
moet meer dan 0,5% afwijken van de EODHD-jaarwaarde 2025 uit de bevestiging. Het log noemt jaarsom, aantal
kwartalen en EODHD-jaarwaarde. Elke andere ontbrekende TTM blijft een afwijking: een andere reden, geen vier
kwartalen, een jaarsom binnen 0,5% of een ontbrekende jaarwaarde. De shell accepteert `TTM <begrip> ontbreekt … ok`
naast `TTM <begrip> <waarde> kwartaalsom … ok`. Daarna loopt de proef door naar de eerste analyse. Daar blijven
TTM-EBIT en TTM-afschrijvingen verplicht voor `EV-EBITDA-P0 … periode ttm … ok`.

**Bewijs.** Lokale replay van `ttm_toets`:
- `ok` bij een jaarsomafwijzing waarbij de jaarsom 1.700 is en EODHD 1.573,6.
- `afwijking` bij dezelfde reden met een jaarsom binnen 0,5%.
- `afwijking` bij een ontbrekende TTM met een andere reden.
- De replay van R1 gaf dezelfde uitkomsten als eerder.

De live-proef is niet gedraaid. `sh scripts/check.sh`: exit 0, LAAG 1 GESLAAGD.
