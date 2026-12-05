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
   geen uitkomst is een projectie, koersdoel of advies. Bij te weinig dagen of een ontbrekend bronveld is alleen de
   afhankelijke uitkomst `onbekend` met oorzaak.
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
6. **Wat Erwin ziet.** Elk dossier heeft **Fundamenteel** en **Technisch**. Technisch toont een koersgrafiek met
   slotkoers en beweeglijkheid, staven voor momentum en trend, de balk 52-weeksbereik en één bronregel naar **Bedrijfsdata**.
   Zonder koersen één zin met die weg. Schalen volgen de data, ook buiten ±20% of bij een stop onder het 52-weekslaag.

## Meetbare acceptatie

- **Rekenregels.** Eén unittest per maat (`backend/tests/test_technical.py`) toetst 300 dagen met splitsing aan
  vaste, onafhankelijke referenties op aangepaste koersen (0,5% voor SMA200 en ATR(14)). Bij 100 volledige dagen zijn
  ATR(14), ATR%, stopniveau en stopafstand bekend. Bij ontbrekend laag op de laatste dag met geldig aangepast slot
  blijven de onafhankelijke uitkomsten bekend. De rest is telkens `onbekend` met oorzaak.
- **API.** Eén integratietest: `GET …/technisch` doet geen leveranciersaanroep, schrijft niets en geeft vier maten
  met herkomst en methodeversie.
- `sh scripts/check.sh` (met import-linter) en `sh scripts/api-types.sh` (zonder verschil) slagen.
- Ketenstap `technisch` (`39-technisch`, geen afhankelijkheden) opent de Technisch-API voor Ahold.

## Beoordeelbare acceptatie

Grafieken en balken tonen waarde en lezing in één oogopslag. Lees beide momentumtekens, slot t.o.v. 52-weekshoog
en SMA200, ATR% t.o.v. de mediaan en stopafstand in % bij de stop. Regels staan ingeklapt. Alleen API-waarden.
Geen samenvatting, koersvoorspelling of verwijzing naar koopgrens of modelzone.

## Beschermde invarianten

- Evidence, snapshot, runs, modelzone, koopgrens, aanbeveling en rapport blijven gelijk; `technical` voedt ze niet.
- Openen van **Technisch** doet geen leveranciersaanroep en schrijft niets; links naar `#analyse` blijven werken.

## Buiten deze opdracht

Visie van analisten ([spec 40](../40-analistenvisie/spec.md)), een overzicht over alle aandelen, RSI, Fibonacci,
forward PE en PEG, vergelijking met sector of index (relatief momentum), een neutrale band rond SMA200, een
schakelaar voor 5 jaar koers, instelbare parameters en maten bewaren bij een beslissing.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` zet Ahold klaar via de stap `technisch`.
Erwin ziet in Ahold **Fundamenteel** en toetst op **Technisch** resultaat 6 en de beoordeelbare acceptatie.
