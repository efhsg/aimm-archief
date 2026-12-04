# Analistenvisie

**Doel** — Voor elk aandeel ziet de belegger op een eigen tabblad **Analistenvisie** wat analisten verwachten: de
consensus winst per aandeel voor dit en volgend boekjaar en hoe die in 90 dagen veranderde, het koersdoel tegenover
de koers en, als de levering ze heeft, hun adviezen. Het tabblad toont de mening van anderen met bron en datum; het
geeft geen eigen oordeel en raakt analyse, modelzone en koopgrens niet.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes): de vijf stappen gescheiden (Evidence
normaliseert en slaat op bij de import, `consensus` rekent, Application coördineert, het scherm toont), nul
leveranciersaanroepen bij openen; de consensus is een gegeven (externe verwachting met herkomst), nooit een
AIMM-aanname. Besluit Erwin, 4 december 2026: fundamenteel, technisch en analistenvisie bestaan naast elkaar, nooit
vermengd. Bouw na [spec 39](../39-technisch/spec.md) (tabbladvolgorde). Ontwerp: [design.md](design.md).

**Aanleiding.** De opgeslagen `fundamentals`-levering bevat `Earnings.Trend.Annual` en `Highlights.WallStreetTargetPrice`;
Evidence normaliseert ze niet. `Trend.Annual` houdt oude boekjaren met het label `0y` en nulwaarden;
`AnalystRatings` is bij Ahold en Shell leeg.

## Resultaat

1. **Gegevens (Evidence).** Bij het publiceren van een `fundamentals`-levering legt Evidence twee nieuwe feittypen
   vast, buiten catalogus, bevestiging en snapshot, in een eigen tabel; de normalisatieversie gaat omhoog:
   - *consensuswaarneming*, voor de eerste twee boekjaren in `Trend.Annual` waarvan `date` op of na het
     ophaalmoment ligt (niet op het label `0y`/`+1y`): boekjaareinde, consensus winst per aandeel nu en 7, 30, 60 en
     90 dagen eerder, laag en hoog, aantal analisten, herzieningen omhoog en omlaag in 7 en 30 dagen, valuta
     (`currency_symbol` van `Income_Statement`), `source_path`. Een post met nul analisten telt niet.
   - *koersdoel*: `WallStreetTargetPrice` in de valuta `General.CurrencyCode`, en de adviezen uit `AnalystRatings`
     (sterk kopen tot sterk verkopen) als die er zijn.
   Het publieke contract geeft ze voor de actuele levering, met import-ID en ophaalmoment.
2. **Uitkomsten (module `consensus`).** Een pure rekenkern (`api.py`, `contracts.py` met `methodeversie`): per
   boekjaar het verschil tussen consensus nu en 90 dagen eerder in procent, met lezing omhoog, omlaag of gelijk
   (gelijk bij exact nul); de afstand van de laatste slotkoers (uit `eod`, via `Evidence.dataset`) tot het koersdoel
   in procent, alleen bij gelijke valuta, anders `onbekend` met de oorzaak. Ontbreekt een gegeven, dan is alleen dat
   onderdeel `onbekend` met de oorzaak (‘geen consensus in de levering’, ‘geen adviezen in de levering’).
3. **Coördinatie (Application).** Leest in één korte transactie, zet de feiten om in de invoertypen van
   `consensus` en rekent erbuiten. `GET /api/v1/securities/{id}/analistenvisie` geeft de uitkomsten,
   per boekjaar de consensus nu en 7, 30, 60 en 90 dagen eerder met laag en hoog, met herkomst (import-ID,
   ophaalmoment en actualiteit van de `fundamentals`-dataset, valuta) en de methodeversie; er wordt niets opgeslagen. `consensus` importeert geen
   andere module en wordt alleen door Application geïmporteerd (import-linter); `ARCHITECTURE.md` krijgt de sectie
   *Consensus*.
4. **Scherm.** Volgens [design.md](design.md): tabblad **Analistenvisie** direct na **Technisch**. `ui.md` krijgt
   *Analistenvisie*: ‘het tabblad met verwachtingen van analisten’ (niet: consensus als tabnaam, advies).
5. **Wat Erwin ziet.** In het dossier van elk aandeel het tabblad **Analistenvisie** met vier grafieken: het verloop
   van de winstverwachting, de herzieningen, het koersdoel tegenover de koers en de adviezen, en één bronregel met de
   weg naar **Bedrijfsdata**; ontbreekt iets in de levering, dan zegt die grafiek wat er ontbreekt.

## Meetbare acceptatie

- **Normalisatie.** Eén test op een uittreksel van de Ahold-levering van 2 november 2026
  (`artifacts/eodhd-validatie/raw/fundamentals-AD.AS.json`, als testfixture): twee consensuswaarnemingen voor
  boekjaar 2026 (2,7083; 90 dagen eerder 2,7637; 15 analisten) en 2027 (2,9048; 2,9599; 15), koersdoel 37,1724 EUR,
  geen adviezen; een levering zonder `Trend` geeft geen consensuswaarnemingen.
- **Rekenregels.** Eén unittest: verschil en lezing per boekjaar, afstand tot het koersdoel, en `onbekend` bij
  ongelijke valuta.
- **API.** Eén integratietest: `GET …/analistenvisie` doet geen leveranciersaanroep en schrijft niets.
- `sh scripts/check.sh` (met import-linter) en `sh scripts/api-types.sh` (zonder verschil) slagen.
- Registreer `40-analistenvisie` bij een nieuwe ketenstap `analistenvisie` zonder afhankelijkheid: die opent de API
  voor Ahold en vergelijkt consensus en koersdoel met `Earnings.Trend` en `Highlights` uit de levering van die dag.

## Beoordeelbare acceptatie

Elke grafiek is in één oogopslag af te lezen; de bronregel noemt bron, ophaaldatum en aantal analisten. Niets op het
tabblad vat samen, voorspelt een koers als AIMM-uitkomst of verwijst naar koopgrens of modelzone.

## Beschermde invarianten

- Catalogus, bevestiging, snapshotinhoud, runs, modelzone, koopgrens, aanbeveling en rapport blijven gelijk;
  consensus en koersdoel komen niet in een snapshot of analyse.
- Openen van **Analistenvisie** doet geen leveranciersaanroep en schrijft niets.

## Buiten deze opdracht

Historie van de consensus over meerdere leveringen, omzetverwachtingen, kwartaalposten, vergelijking met de eigen
scenario's en een overzicht over alle aandelen.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` zet Ahold klaar via de stap `analistenvisie`.
Erwin opent het dossier van Ahold, klikt **Analistenvisie** en ziet resultaat 5.
