# Technisch

**Doel** — Voor elk aandeel ziet de belegger op een eigen tabblad **Technisch** vier koersmaten, elk met waarde,
lezing en regel, en het bestaande tabblad **Analyse** heet voortaan **Fundamenteel**. Technisch is een eigen
benadering naast de fundamentele analyse: geen gecombineerd oordeel, geen invloed op analyse, modelzone of koopgrens.
De belegger beslist zelf wat hij ermee doet.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes): alleen koersen die Evidence al bewaart, nul
leveranciersaanroepen bij openen, een pure rekenkern in een eigen module, geen bibliotheek voor indicatoren; gegevens,
methodekeuzes en uitkomsten herkenbaar gescheiden. Besluit Erwin, 4 december 2026: fundamentele en technische analyse
bestaan naast elkaar, nooit vermengd; de visie van analisten krijgt een eigen tabblad
([spec 40](../40-analistenvisie/spec.md)). Keuze van de maten: [onderzoek](onderzoek.md). Ontwerp:
[design.md](design.md).

## Resultaat

1. **Gegevens.** De dagkoersen (open, hoog, laag, slot, aangepast slot) van de actuele `eod`-levering van de notering
   waarvan het dossier koersen importeert, via het bestaande contract van Evidence (`Evidence.dataset`, zoals de
   use-case `company_dataset`), met import-ID en ophaalmoment uit `last_success`. Evidence verandert niet.
2. **Keuzes (module `technical`).** De methodeparameters zijn benoemde constanten in `technical/contracts.py` met een
   `methodeversie`: vensters 21, 126 en 252 handelsdagen, SMA 200, ATR 14 volgens Wilder (start met het gemiddelde
   van de eerste 14 true ranges), stopfactor 2, en aanpassing van open, hoog, laag en slot met de factor
   `adjusted_close / close` per dag. Elke uitkomst draagt de versie en de gebruikte parameters.
3. **Uitkomsten (module `technical`).** Een pure rekenkern (`api.py`): geen database, netwerk of andere AIMM-module.
   Met `t` de laatste handelsdag: **momentum** 12-1 en 6-1 (slot[t−21] / slot[t−252 of t−126] − 1);
   **52-weeksbereik**: laagste laag en hoogste hoog van 252 dagen met hun datum, en afstand slot[t] / hoog − 1;
   **trend**: SMA200 en afstand slot[t] / SMA200 − 1; **beweeglijkheid**: ATR(14), ook als percentage van slot[t],
   met de mediaan van dat percentage over 252 dagen als referentie, stopniveau slot[t] − 2 × ATR en afstand
   slot[t] / stopniveau − 1. Elke maat heeft een lezing (positief of negatief, boven of onder) en beschrijft het verleden;
   geen uitkomst is een projectie, koersdoel of advies. Te weinig dagen geeft voor die maat `onbekend` met de oorzaak
   (‘minder dan 253 handelsdagen’); de andere rekenen door.
4. **Coördinatie (Application).** Leest in één korte transactie, zet de koersen om in de invoertypen van `technical`
   en rekent buiten de transactie. `GET /api/v1/securities/{id}/technisch` geeft de maten met herkomst (import-ID,
   ophaalmoment en actualiteit van de `eod`-dataset, notering, valuta), de methodeversie met parameters, en per
   handelsdag van de laatste 12 maanden datum, aangepast slot en SMA200 (ook voor aanwijzen in de grafiek). Er wordt niets opgeslagen. `technical` importeert geen andere module en
   wordt alleen door Application geïmporteerd (import-linter). `ARCHITECTURE.md` krijgt de sectie *Technical*: geen
   analyse, leest geen snapshot, schrijft geen run.
5. **Scherm.** Volgens [design.md](design.md): het tabblad **Analyse** heet **Fundamenteel** (adres `#analyse`
   blijft; een analyse blijft een opgeslagen run) en krijgt bovenaan één regel; **Technisch** staat direct erna.
   `ui.md` krijgt in de woordenlijst *Fundamenteel* (het tabblad met de analyses; niet: Analyse als tabnaam) en
   *Technisch* (het tabblad met koersmaten, los van de analyse; niet: signalen, technische analyse).
6. **Wat Erwin ziet.** In het dossier van elk aandeel de tabbladen **Fundamenteel** en **Technisch**; op Technisch
   de koersgrafiek met slotkoers en beweeglijkheid, de staven Momentum en trend, de balk 52-weeksbereik en één
   bronregel met de weg naar **Bedrijfsdata**; zonder koersen één zin met die weg. Schalen volgen de data, ook bij
   een aandeel als BESI (waarden buiten ±20%, stop onder het 52-weekslaag).

## Meetbare acceptatie

- **Rekenregels.** Eén unittest per maat: een vaste reeks van 300 dagen geeft de verwachte uitkomsten; een reeks
  van 100 dagen geeft `onbekend` met oorzaak. SMA200 en ATR(14) komen overeen met een opgeslagen antwoord van de
  EODHD-functies `sma` en `atr` voor dezelfde reeks (tolerantie 0,5%).
- **API.** Eén integratietest: `GET …/technisch` doet geen leveranciersaanroep, schrijft niets en geeft vier maten
  met herkomst en methodeversie.
- `sh scripts/check.sh` (met import-linter) en `sh scripts/api-types.sh` (zonder verschil) slagen.
- Registreer `39-technisch` bij een nieuwe ketenstap `technisch` zonder afhankelijkheid: die opent de API voor Ahold
  en vergelijkt SMA200 en ATR(14) met de EODHD-functies `sma` en `atr` van dezelfde dag (tolerantie 0,5%).

## Beoordeelbare acceptatie

Elke maat is in één oogopslag af te lezen uit een grafiek of balk met haar waarde; de regels staan ingeklapt. Niets
op Technisch vat de maten samen, voorspelt een koers of verwijst naar koopgrens of modelzone; grafieken tonen alleen
waarden uit de API.

## Beschermde invarianten

- Evidence, snapshot, runs, modelzone, koopgrens, aanbeveling en rapport blijven gelijk; `technical` voedt ze niet.
- Openen van **Technisch** doet geen leveranciersaanroep en schrijft niets; links naar `#analyse` blijven werken.

## Buiten deze opdracht

Visie van analisten ([spec 40](../40-analistenvisie/spec.md)), een overzicht over alle aandelen, RSI, Fibonacci,
forward PE en PEG, vergelijking met sector of index (relatief momentum), een neutrale band rond SMA200, een
schakelaar voor 5 jaar koers, instelbare parameters en maten bewaren bij een beslissing.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` zet Ahold klaar via de stap `technisch`.
Erwin opent het dossier van Ahold, ziet **Fundamenteel** en klikt **Technisch**; hij ziet resultaat 6.
