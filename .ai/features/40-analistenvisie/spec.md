# Analistenvisie

**Doel** — Voor elk aandeel ziet de belegger op een eigen tabblad **Analistenvisie** wat analisten verwachten van de
winst per aandeel: de consensus voor dit en volgend boekjaar en hoe die in 90 dagen veranderde, hoe breed die
verandering gedragen wordt, en hoe de werkelijke winst de afgelopen 20 kwartalen tegenover hun verwachting uitkwam.
Het tabblad toont de mening van anderen met bron en datum; het geeft geen eigen oordeel en raakt analyse, modelzone en
koopgrens niet.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes): de vijf stappen gescheiden (Evidence
normaliseert en slaat op bij de import, `consensus` rekent, Application coördineert, het scherm toont), nul
leveranciersaanroepen bij openen; de consensus is een gegeven (externe verwachting met herkomst), nooit een
AIMM-aanname. Besluit Erwin, 4 december 2026: fundamenteel, technisch en analistenvisie bestaan naast elkaar, nooit
vermengd. Bouw na [spec 39](../39-technisch/spec.md) (tabbladvolgorde). Ontwerp: [design.md](design.md).

**Aanleiding.** De opgeslagen `fundamentals`-levering bevat `Earnings.Trend.Annual` en `Earnings.History` (bij Ahold
88 kwartalen met verwachte en werkelijke winst per aandeel, sinds 2004); Evidence normaliseert ze niet. EODHD geeft de
consensus alleen nu en tot 90 dagen terug. `Trend.Annual` houdt oude boekjaren met het label `0y` en nulwaarden.

## Resultaat

1. **Gegevens (Evidence).** Bij het publiceren van een `fundamentals`-levering legt Evidence twee nieuwe feittypen
   vast, buiten catalogus, bevestiging en snapshot, in een eigen tabel; de normalisatieversie gaat omhoog:
   - *consensuswaarneming*, voor de eerste twee boekjaren in `Trend.Annual` waarvan `date` op of na het
     ophaalmoment ligt (niet op het label `0y`/`+1y`): boekjaareinde, consensus winst per aandeel nu en 7, 30, 60 en
     90 dagen eerder, laag en hoog, aantal analisten, herzieningen omhoog en omlaag in 7 en 30 dagen, valuta
     (`currency_symbol` van `Income_Statement`), `source_path`. Een post met nul analisten telt niet.
   - *kwartaalvergelijking*, per kwartaal in `Earnings.History` met zowel `epsActual` als `epsEstimate`:
     kwartaaleinde, rapportdatum, werkelijke en verwachte winst per aandeel, `surprisePercent` zoals geleverd, valuta
     (`currency`, anders `currency_symbol` van `Income_Statement`), `source_path`.
   Het publieke contract geeft ze voor de actuele levering, met import-ID en ophaalmoment.
2. **Uitkomsten (module `consensus`).** Een pure rekenkern (`api.py`, `contracts.py` met `methodeversie`):
   - per boekjaar het verschil tussen consensus nu en 90 dagen eerder in procent, met lezing omhoog, omlaag of gelijk
     (gelijk bij exact nul);
   - per boekjaar de herzieningen in 30 dagen als deel van het aantal analisten: omlaag, ongewijzigd (analisten −
     omhoog − omlaag) en omhoog. Aanname: EODHD telt analisten, niet bijstellingen; is omhoog + omlaag groter dan het
     aantal analisten of ontbreekt een telling, dan is de verdeling `onbekend` met de oorzaak, nooit nul;
   - over de laatste 20 kwartaalvergelijkingen het aantal kwartalen boven, gelijk aan en onder de verwachting, op de
     bedragen (gelijk bij exact gelijke bedragen); de verrassing in procent alleen bij een verwachting groter dan nul,
     anders `n.v.t.`.
   Ontbreekt een gegeven, dan is alleen dat onderdeel `onbekend` met de oorzaak (‘geen consensus in de levering’).
3. **Coördinatie (Application).** Leest in één korte transactie, zet de feiten om in de invoertypen van `consensus`
   en rekent erbuiten. `GET /api/v1/securities/{id}/analistenvisie` geeft de uitkomsten, per boekjaar de consensus nu
   en 7, 30, 60 en 90 dagen eerder met laag en hoog, de laatste 20 kwartaalvergelijkingen, met herkomst (import-ID,
   ophaalmoment en actualiteit van de `fundamentals`-dataset, valuta) en de methodeversie; er wordt niets opgeslagen.
   `consensus` importeert geen andere module en wordt alleen door Application geïmporteerd (import-linter);
   `ARCHITECTURE.md` krijgt de sectie *Consensus*.
4. **Scherm.** Volgens [design.md](design.md): tabblad **Analistenvisie** direct na **Technisch**. `ui.md` krijgt
   *Analistenvisie*: ‘het tabblad met verwachtingen van analisten’ (niet: consensus als tabnaam, advies).
5. **Wat Erwin ziet.** In het dossier van elk aandeel het tabblad **Analistenvisie** met grafieken voor het verloop
   van de winstverwachting, verwacht tegenover werkelijk per kwartaal en de herzieningen, en één bronregel met de weg
   naar **Bedrijfsdata**; ontbreekt iets in de levering, dan zegt die grafiek wat er ontbreekt.

## Meetbare acceptatie

- **Normalisatie.** Eén test op een uittreksel van de Ahold-levering van 2 november 2026
  (`artifacts/eodhd-validatie/raw/fundamentals-AD.AS.json`, als testfixture): twee consensuswaarnemingen voor
  boekjaar 2026 (2,7083; 90 dagen eerder 2,7637; 15 analisten) en 2027 (2,9048; 2,9599; 15); 88
  kwartaalvergelijkingen, waarvan kwartaal 30 juni 2026 werkelijk 0,64 en verwacht 0,63 (1,5873%); een levering
  zonder `Trend` of `History` geeft die feiten niet.
- **Rekenregels.** Eén unittest: verschil en lezing per boekjaar; de verdeling van herzieningen (16 analisten, 10
  omlaag, 5 omhoog geeft 1 ongewijzigd) en `onbekend` bij een ontbrekende of te grote telling; telling boven, gelijk
  en onder over 20 kwartalen en `n.v.t.` bij een verwachting van nul of minder.
- **API.** Eén integratietest: `GET …/analistenvisie` doet geen leveranciersaanroep en schrijft niets.
- `sh scripts/check.sh` (met import-linter) en `sh scripts/api-types.sh` (zonder verschil) slagen.
- Registreer `40-analistenvisie` bij een nieuwe ketenstap `analistenvisie` zonder afhankelijkheid: die opent de API
  voor Ahold en vergelijkt consensus en kwartalen met `Earnings.Trend` en `Earnings.History` uit de levering van die
  dag.

## Beoordeelbare acceptatie

Elke grafiek is in één oogopslag af te lezen; de bronregel noemt bron en ophaaldatum, de kop van de winstverwachting
het aantal analisten. Niets op het tabblad vat samen, voorspelt een koers of verwijst naar koopgrens of modelzone.

## Beschermde invarianten

- Catalogus, bevestiging, snapshotinhoud, runs, modelzone, koopgrens, aanbeveling en rapport blijven gelijk;
  consensus en kwartaalvergelijkingen komen niet in een snapshot of analyse.
- Openen van **Analistenvisie** doet geen leveranciersaanroep en schrijft niets.

## Buiten deze opdracht

Historie van de consensus over meerdere leveringen (eigen reeks uit opgeslagen leveringen), omzetverwachtingen,
kwartaalposten van de consensus, vergelijking met de eigen scenario's, een overzicht over alle aandelen, en (besluiten
Erwin, 4 december 2026) adviezen van analisten (`AnalystRatings`: bij EODHD alleen voor Amerikaanse aandelen, met een
sterke koopbias) en het koersdoel (`WallStreetTargetPrice`: zonder horizon, datum of aantal analisten; koersdoelen
liggen gemiddeld 15 procentpunt te hoog en worden aan het eind van 12 maanden in 38% van de gevallen gehaald, volgens
[Bradshaw, Brown en Huang 2013](https://ideas.repec.org/a/spr/reaccs/v18y2013i4d10.1007_s11142-012-9216-5.html)).

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` zet Ahold klaar via de stap `analistenvisie`.
Erwin opent het dossier van Ahold, klikt **Analistenvisie** en ziet resultaat 5.
