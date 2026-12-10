# Analistenvisie

**Doel** — Voor elk aandeel ziet de belegger op een eigen tabblad **Analistenvisie** wat analisten verwachten van de
winst per aandeel, met de consensus voor dit en volgend boekjaar, de verandering over 90 dagen en de herzieningen
in 30 dagen. De werkelijke winst staat tegenover de raming voor de laatste 20 kwartalen met beide bedragen.
Het tabblad toont de mening van anderen met bron en datum; het geeft geen eigen oordeel en raakt analyse, modelzone en
koopgrens niet.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes): de vijf stappen gescheiden (Evidence
normaliseert en slaat op bij de import, `consensus` rekent, Application coördineert, het scherm toont), nul
leveranciersaanroepen bij openen; de consensus is een gegeven (externe verwachting met herkomst), nooit een
AIMM-aanname. Besluit Erwin, 4 december 2026: fundamenteel, technisch en analistenvisie bestaan naast elkaar, nooit
vermengd. Bouw na [spec 13](../13-technisch/spec.md) (tabbladvolgorde). Ontwerp: [design.md](design.md).

**Aanleiding.** De opgeslagen `fundamentals`-levering bevat `Earnings.Trend.Annual` en `Earnings.History`. Evidence
normaliseert ze niet. EODHD geeft de consensus alleen nu en tot 90 dagen terug. `Trend.Annual` houdt oude boekjaren
met het label `0y` en nulwaarden.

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
   - per boekjaar omhoog, omlaag of exact gelijk op basis van de bedragen nu en 90 dagen eerder. Verschil in procent
     bij een positieve basis, anders `n.v.t.`;
   - per boekjaar de geleverde tellingen omlaag en omhoog in 30 dagen, met het analistentotaal apart.
   - over de laatste 20 kwartaalvergelijkingen het aantal kwartalen boven, gelijk aan en onder de verwachting, op de
     bedragen (gelijk bij exact gelijke bedragen); de verrassing in procent alleen bij een verwachting groter dan nul,
     anders `n.v.t.`.
   Ontbreekt een gegeven, dan is alleen dat onderdeel `onbekend` met de oorzaak (bijv. ‘geen consensus in de levering’).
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

- **Normalisatie.** Eén synthetische levering van 1 juli 2026. Twee consensuswaarnemingen behouden de invoer
  (boekjaareinde / nu / 90 dagen eerder / analisten) `2026-12-31 / 2,40 / 2,50 / 8` en
  `2027-12-31 / 2,60 / 2,50 / 9`. Alle 88 kwartalen t/m juni 2026 behouden `epsActual` 0,66, `epsEstimate` 0,60
  en `surprisePercent` 10. Zonder `Trend` of `History` ontbreken die feiten.
- **Rekenregels.** Eén unittest voor verschil en lezing per boekjaar (−1,00 naar −0,50 geeft omhoog en `n.v.t.`),
  `onbekend` bij een ontbrekende herzieningstelling, plus telling boven, gelijk en onder over 20 kwartalen en `n.v.t.`
  bij een verwachting van nul of minder.
- **API.** Eén integratietest: `GET …/analistenvisie` doet geen leveranciersaanroep en schrijft niets.
- `sh scripts/check.sh` (met import-linter) en `sh scripts/api-types.sh` (zonder verschil) slagen.
- Registreer `06-analistenvisie` bij ketenstap `analistenvisie` zonder afhankelijkheid. Vergelijk Aholds consensus en
  kwartalen uit de API met `Earnings.Trend` en `Earnings.History` uit de opgeslagen levering bij de import-ID uit het antwoord.

## Beoordeelbare acceptatie

Elke grafiek is in één oogopslag af te lezen; de bronregel noemt bron en ophaaldatum, de kop van de winstverwachting
het aantal analisten. Het tabblad geeft geen overkoepelend oordeel, koersvoorspelling of verwijzing naar koopgrens of modelzone.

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

Een 100%-verdeling van herzieningen blijft een open punt. Een vast kwartaalvenster valt buiten deze opdracht.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` zet Ahold klaar via de stap `analistenvisie`.
Erwin opent het dossier van Ahold, klikt **Analistenvisie** en ziet resultaat 5.
