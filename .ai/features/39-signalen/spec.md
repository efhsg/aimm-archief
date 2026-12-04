# Signalen

**Doel** — Voor elk aandeel ziet de belegger op een eigen tabblad **Signalen** vijf koers- en consensussignalen, elk
met waarde, lezing en regel. Signalen zijn een eigen benadering naast de fundamentele analyse: geen gecombineerd
oordeel, geen invloed op analyse, modelzone of koopgrens. De belegger beslist zelf wat hij ermee doet.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes): de vijf stappen gescheiden (Evidence haalt,
normaliseert en slaat op; `signals` rekent; Application coördineert; het scherm toont), een pure rekenkern in een
eigen module, nul leveranciersaanroepen bij openen, geen bibliotheek voor indicatoren. Gegevens, methodekeuzes en
uitkomsten blijven herkenbaar gescheiden. Besluit Erwin, 4 december 2026: technische en fundamentele analyse bestaan
naast elkaar, nooit vermengd. Keuze van de methodes: [onderzoek](onderzoek.md). Ontwerp: [design.md](design.md).

**Aanleiding.** Een proef op zes aandelen liet zien dat deze signalen per aandeel een andere blik geven dan de
koopgrens. Evidence bewaart al vijf jaar dagkoersen (open, hoog, laag, slot, aangepast slot); de opgeslagen
fundamentals-levering bevat `Earnings.Trend`, maar Evidence normaliseert `Earnings` nog niet.

## Resultaat

1. **Gegevens (Evidence).** Bij het publiceren van een `fundamentals`-levering normaliseert Evidence
   `Earnings.Trend.Annual`, posten `0y` en `+1y`, tot een nieuw feittype *consensuswaarneming*: boekjaar, consensus
   winst per aandeel nu en 7, 30, 60 en 90 dagen eerder, aantal analisten, herzieningen omhoog en omlaag in 7 en 30
   dagen, valuta, `source_path`. Het is een externe verwachting met herkomst EODHD, geen AIMM-aanname: een eigen tabel,
   buiten catalogus, bevestiging en snapshot; de normalisatieversie gaat omhoog. Een levering zonder `Trend` geeft geen
   consensusfeiten. Het publieke contract geeft de koerswaarnemingen van de actuele `eod`-levering en de
   consensuswaarnemingen van de actuele `fundamentals`-levering, elk met levering-ID en leveringsdatum.
2. **Keuzes (`signals`).** De methodeparameters zijn benoemde constanten in `signals/contracts.py` met een
   `methodeversie`: vensters 21, 126 en 252 handelsdagen, SMA 200, ATR 14 volgens Wilder (start met het gemiddelde
   van de eerste 14 true ranges), stopfactor 2, herzieningsvenster 90 dagen, en aanpassing van open, hoog, laag en
   slot met de factor `adjusted_close / close` per dag. Elke uitkomst draagt de versie en de gebruikte parameters.
3. **Uitkomsten (`signals`).** Een pure rekenkern (`api.py`): geen database, netwerk of andere AIMM-module. Met `t`
   de laatste handelsdag: momentum 12-1 en 6-1 (slot[t−21] / slot[t−252 of t−126] − 1); hoogste hoog van 252 dagen
   met datum en afstand; SMA200 en afstand; ATR(14), ook als percentage, en stopniveau slot[t] − 2 × ATR; per
   boekjaar consensusverschil over 90 dagen, analisten en herzieningen. Elke uitkomst heeft een lezing (positief of
   negatief, boven of onder, omhoog, omlaag of gelijk) en beschrijft het verleden of andermans verwachting; geen
   uitkomst is een projectie, koersdoel of advies. Te weinig dagen of geen consensus geeft voor dat signaal
   `onbekend` met de oorzaak; de andere rekenen door.
4. **Coördinatie (Application).** Leest in één korte transactie via het contract van Evidence, zet de feiten om in
   de invoertypen van `signals` en rekent buiten de transactie. `GET /api/v1/securities/{id}/signalen` geeft de vijf
   signalen met hun herkomst (levering-ID en -datum van koersen en consensus, notering en valuta), de methodeversie
   met parameters, en per handelsdag van de laatste 12 maanden datum, aangepast slot en SMA200. Er wordt niets
   opgeslagen. `signals` en `analytics` importeren elkaar niet, `signals` importeert ook Evidence niet
   (import-linter). `ARCHITECTURE.md` krijgt de sectie *Signals*: geen analyse, leest geen snapshot, schrijft geen run.
5. **Scherm.** Volgens [design.md](design.md): tabblad **Signalen** naast **Analyse**. `ui.md` krijgt *signaal*:
   ‘een koers- of consensusmaat op het tabblad Signalen’ (niet: indicator, technische analyse).
6. **Wat Erwin ziet.** In het dossier van elk aandeel met geïmporteerde koersen het tabblad **Signalen** met vijf
   tegels en een koersgrafiek; zonder koersen één zin met de weg naar **Bedrijfsdata**; zonder consensusfeiten bij
   Herzieningen ‘onbekend: nog geen consensus geïmporteerd’.

## Meetbare acceptatie

- **Normalisatie.** Eén test op de opgeslagen Ahold-levering: twee consensuswaarnemingen gelijk aan
  `Earnings.Trend.Annual` `0y` en `+1y`; een levering zonder `Trend` geeft er geen.
- **Rekenregels.** Eén unittest per regel: een vaste reeks van 300 dagen geeft de verwachte uitkomsten; een reeks
  van 100 dagen geeft `onbekend` met oorzaak. SMA200 en ATR(14) komen overeen met een opgeslagen antwoord van de
  EODHD-functies `sma` en `atr` voor dezelfde reeks (tolerantie 0,5%).
- **API.** Eén integratietest: `GET …/signalen` doet geen leveranciersaanroep, schrijft niets en geeft vijf
  signalen met herkomst en methodeversie.
- `sh scripts/check.sh` (met import-linter) en `sh scripts/api-types.sh` (zonder verschil) slagen.
- Registreer `39-signalen` bij een nieuwe ketenstap `signalen` zonder afhankelijkheid: die opent de API voor Ahold
  en vergelijkt SMA200 en ATR(14) met de EODHD-functies `sma` en `atr` van dezelfde dag (tolerantie 0,5%).

## Beoordeelbare acceptatie

Elke tegel toont waarde, lezing, regel (uit de parameters van de API) en datum; niets op het tabblad vat de signalen
samen, voorspelt een koers of verwijst naar koopgrens of modelzone.

## Beschermde invarianten

- Catalogus, bevestiging, snapshotinhoud, runs, modelzone, koopgrens, aanbeveling en rapport blijven gelijk;
  consensuswaarnemingen komen niet in een snapshot of analyse.
- Openen van **Signalen** doet geen leveranciersaanroep en schrijft niets.

## Buiten deze opdracht

Een overzicht over alle aandelen, kwaliteitsmaten, forward PE en PEG, RSI, Fibonacci, vergelijking met sector of
index, instelbare parameters en signalen bewaren bij een beslissing.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` zet Ahold klaar via de stap `signalen`.
Erwin opent het dossier van Ahold, klikt **Signalen** en ziet resultaat 6.
