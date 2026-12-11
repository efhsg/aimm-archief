---
name: controleer-analyse
description: Controleer de laatste analyse en het rapport van één aandeel onafhankelijk tegen primaire bronnen, op kwaliteit en prijs
---

# Controleer analyse

Een onafhankelijke controle van de laatste analyse en het rapport van één aandeel. Je hebt niet aan die analyse
meegewerkt. Toets of zij de twee doelen haalt: (1) op feiten vaststellen of het bedrijf kwalitatief goed is, en
(2) op feiten, onderbouwde aannames en bewezen methoden vaststellen of de prijs goed is. Bevestig niets op gezag
van het rapport; toets aan primaire bronnen en aan je eigen narekening.

## Invoer

`aandeel`: naam, ticker of dossier-URL. Optioneel `run`: een analyse-ID; standaard de nieuwste analyse.

## Grenzen

- Alleen lezen. Maak geen snapshot, analyse, keuze, waarneming of notitie; start geen import; wijzig niets in AIMM,
  de repository of de database. Klik in de UI niets dat iets start of opslaat.
- Geen sleutels, tokens of `.env`-inhoud in uitvoer of verslag.
- Marge en exactheid van financiële waarden: [workflow.md → Ontwikkelcyclus](../rules/workflow.md#ontwikkelcyclus).
- Toets een post die het advies kan veranderen aan de oorspronkelijke publicatie (10-K, ESEF of jaarverslag);
  EODHD-fundamentals bevestigen alleen een waarde die niet uit EODHD komt.
- Weeg kosten en baten: meld alleen wat een kwaliteits- of prijsoordeel verandert of een stille fout daarin
  voorkomt. Vermeld per claim of je haar zelf nakeek; wat je niet kon nakijken, heet onbekend.

## Toegang

- **AIMM (aimm-dev), alleen GET**, zonder sleutel via de eigen origin:
  `curl -s -H 'Sec-Fetch-Site: same-origin' http://aimm-dev.localhost:8504/api/v1/securities<pad>`

  | Pad | Inhoud |
  |---|---|
  | (leeg) | alle aandelen: `id`, `name`, `symbol`, ISIN, noteringen |
  | `/{id}` | het aandeel, met `without_esef_on` en de EODHD-identifier (de CIK staat in EODHD `General.CIK`) |
  | `/{id}/analyses` | analyses, nieuwste eerst |
  | `/{id}/analyses/{run}` | de run: `samenvatting`, `opening`, `scenarios[]` (gewicht, IRR, `horizonbrug`, `verkoopaanname`, `gekozen_verkoop`), `multiples` (`bij_p0`, `ev_band`, `kw_band`, `historie`), `kasbrugtoets`, `eigenvermogenskosten`, `p_fcfe_toets`, `omgekeerde_toets`, `aannameredenen`, `aanbevelingen`, `beslissende_lacunes` |
  | `/{id}/analyses/{run}/rapport.pdf` | het rapport; lees met `pdftotext -layout` |
  | `/{id}/snapshots/{snapshot}` | de snapshotwaarden met bron en vindplaats |
  | `/{id}/confirmation` | boekjaren (`calendar`) en de bevestiging per begrip en periode |

  De UI is `http://aimm-dev.localhost:8504/aandelen/{id}`.
- **Bronnen** via de EODHD-MCP-tools (laad ze met ToolSearch):
  - VS (SEC-filer): `get_sec_filings` met `form=10k` en `limit=1` (jaarcijfers met accessienummer, compact);
    `get_sec_company_financials` alleen als een oudere jaarreeks nodig is (zeer groot);
  - alle aandelen: `get_fundamentals_data` (jaarrekening, `outstandingShares`, `General.CIK`),
    `get_historical_stock_prices`; controleer bij bruto schuld of `shortLongTermDebtTotal` de leases bevat;
  - rf op de peildatum: de 10-jaars staatsrente in de rekenvaluta. USD: `get_ust_yield_rates` (de laatste dag
    staat aan het eind: `offset = total − 14`); EUR: de ECB-rendementscurve (AAA, 10 jaar;
    `data-api.ecb.europa.eu`, reeks `YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_10Y`, csvdata); andere valuta: de
    centrale bank of het statistiekbureau van het land, via WebFetch;
  - wisselkoers bij een rekenvaluta die afwijkt van de koersvaluta: `get_historical_stock_prices` op het valutapaar
    (bijvoorbeeld `DKKUSD.FOREX`) op de koersdatum;
  - rf, ERP en bèta: toets aan de bron die de run noemt (`aannameredenen`, snapshotherkomst), met editie en datum.
    Noemt de run geen bron, of komen ze uit verschillende studies, dan is de maatstaf: buiten EUR Damodarans
    landentabel (`ctryprem.html`) en `Betas.html`; voor EUR de ValueTrust European Capital Market Study
    (`value-trust.com/images/valuetrust/<yyyymmdd>_European_Capital_Market_Study_Website.pdf`; downloaden en
    `pdftotext`, WebFetch leest het niet);
  - EU/EER: het ESEF-jaarverslag (filings.xbrl.org) of het jaarverslag op de IR-site. Alleen de hoofdstaten zijn
    getagd; schuld, aandelenstand en afschrijvingen zoek je op hun tekst in de xhtml.
  Bewaar grote antwoorden (`get_fundamentals_data` circa 1 MB, nieuws) in een bestand en lees ze met een script.
  Rechtstreeks SEC EDGAR vraagt een contactadres in de User-Agent; gebruik dan de EODHD-route.
- **Bekende punten:** zoek met `grep -i` op ticker, naam, regio, bron (ESEF, SEC, EODHD) en de geraakte begrippen
  in de open items van [project/aimm_todo.md](../../project/aimm_todo.md) en in de lopende rapporten onder
  `.ai/bugfix/` en `.ai/features/` (niet `.archive`). Meld ze niet opnieuw, tenzij ze hier erger uitpakken; noem
  dan het item. Hun effect telt wel mee in het oordeel.

## Werkwijze

1. **Kijken.** Zoek aandeel, run, snapshot en rapport. Noteer peildatum, P0, horizon, q, houdgrens, rekenversie,
   **rekenvaluta** en **boekjaareinde** (uit `confirmation.calendar`). Een boekjaar dat niet op 31 december eindigt
   of een andere valuta dan de koers is een bekende risicoplek: toets daar periode en valuta extra.
2. **Feiten (tabel A).** Vergelijk de kerncijfers van het laatste boekjaar met de primaire bron: netto-omzet, EBIT,
   resultaat vóór belasting, nettowinst, operationele kasstroom, capex, betaald dividend, inkoop eigen aandelen,
   kas, kortlopende beleggingen, bruto schuld inclusief leases en aandelen uitstaand. Wijkt de rekenvaluta af van de
   koersvaluta, voeg dan de wisselkoers op de koersdatum toe als dertiende regel. Heeft de onderneming meer
   aandelenklassen, toets dan of het aantal alle economisch gelijke klassen omvat. Noteer elke post die een oordeel
   kan veranderen maar ontbreekt (bijvoorbeeld langlopende beleggingen in de EV). Zoek met `get_company_news`
   tussen boekjaareinde en peildatum naar kwartaalcijfers, overnames of winstwaarschuwingen die het advies raken; vraag
   per cijferdatum een venster van enkele dagen op.
3. **Aannames (tabel B).** Toets altijd deze tien, uit `omgekeerde_toets.vaste_invoer` en `aannameredenen`:
   rf, ERP, bèta, omzetgroei (basis), EBIT-marge (basis), capex, werkkapitaal, scenariogewichten, verkoopmultiples
   (tegenover `multiples.ev_band` of `kw_band`) en kasbuffer. Toets bij rf en ERP ook de datum tegenover de
   peildatum. Toets omzetgroei, marge, capex en werkkapitaal tegen de eigen historie en op samenhang: groei zonder
   de capex en het werkkapitaal die zij vraagt, is niet onderbouwd. Wijs de aanname aan die het advies het meest
   bepaalt. Vergelijk `omgekeerde_toets.omzetgroei` (de groei die P0 vereist) met de basisgroei en de historie.
4. **Narekening (tabel C).** Reken na uit de run zelf, niet met een eigen model:
   - verkoopprijs per scenario uit `horizonbrug` en `verkoopaanname`: bij EV/EBITDA (multiple × (EBIT_H +
     afschrijvingen_H) − bruto schuld + cash + kortlopende beleggingen − minderheidsbelangen) / aandelen, bij
     P/FCFE multiple × FCFE_H / aandelen; vergelijk met `gekozen_verkoop`;
   - multiple bij P0: (P0 × aandelen + bruto schuld − kas − kortlopende beleggingen + minderheidsbelangen) /
     (EBIT + afschrijvingen van het laatste boekjaar); vergelijk met `multiples.bij_p0`;
   - kₑ uit rf + bèta × ERP; vergelijk met `eigenvermogenskosten`;
   - koopgrens = Σ gewicht × koopgrens per scenario; de gewogen IRR is de IRR van de gewogen kasstromen, dus niet
     het gewogen gemiddelde van de scenario-IRR's; geeft de run geen jaarlijkse uitkeringen per scenario, benader
     dan met een vlakke uitkering en zeg dat;
   - samenhang: koopgrens < P0 precies als de gewogen IRR < q; houdprijs tussen koopgrens en P0 precies bij
     VERKOPEN.
   Verschilt een getal meer dan 1%, zoek de oorzaak.
5. **Oordelen.** Volgt het advies uit feiten, aannames en methode? Zijn Kwaliteit, Kans, Risico en Volgmoment met
   bronnen onderbouwd, en kloppen de getallen die ze noemen met de run? Noemt het Volgmoment een meetbare drempel
   waarbij het advies omslaat? Wat ontbreekt voor een verdedigbaar kwaliteitsoordeel (rendement op kapitaal,
   kasconversie, vrije kasstroom per aandeel na verwatering, concentratie)? Noemt het rapport een aandeel duur
   terwijl alleen IRR < q geldt, of telt een risico dubbel (in de scenario's én in q of de houdgrens)?
   Blootstelling aan valuta, rente of handelsbeleid die het advies kan omdraaien en waarover de run zwijgt, heet
   onbekend.
   - **Exittoets:** vervang in de `horizonbrug` van elk scenario de verkoopmultiple door die bij P0 van dezelfde
     soort (EV/EBITDA en K/W: `multiples.bij_p0`; P/FCFE: P0 × aandelen / FCFE van het laatste boekjaar) en
     herreken de gewogen IRR; noem de uitkomst in het oordeel.
6. **Rapport.** Kloppen de cijfers met run en snapshot, de labels F/M/O en de bronverwijzingen? Ziet een belegger
   in vijf minuten het advies, waarop het rust en wat het laat omslaan? Wat is onduidelijk of misleidend?

## Uitvoer

Verslag in `artifacts/controle/<ticker>-<peildatum>/verslag.md`; overschrijf nooit een verslag: bestaat het al,
schrijf dan `verslag-ronde<n>.md` met het eerstvolgende n. Steeds in deze vorm:

1. **Oordeel** in drie zinnen: haalt de analyse doel 1 en doel 2, en hoe betrouwbaar is het advies? Daaronder één
   regel: `Score feiten x/n · narekening k/m binnen 1% · bevindingen H/M/L a/b/c`
   (n = 12, of 13 met wisselkoers).
2. **Tabel A, feiten:** begrip · periode · AIMM · bron · vindplaats · afwijking · geslaagd (≤ 0,5%) of niet.
3. **Tabel B, aannames:** aanname · waarde · onderbouwing in de run · eigen toets · onderbouwd ja/nee.
4. **Tabel C, narekening:** grootheid · AIMM · eigen berekening · afwijking · oorzaak bij > 1%.
5. **Bevindingen** op ernst (Hoog: verandert of ondermijnt het advies of een oordeel; Midden: verzwakt de
   onderbouwing; Laag). Per bevinding: wat, met getal en vindplaats; generiek (elk aandeel, elke regio of bron) of
   alleen dit aandeel; vermoedelijke oorzaak in AIMM (data, normalisatie, aanname, methode, weergave); een
   permanente, generieke en robuuste oplossing in één of twee zinnen. Bij Hoog ook het effect op koopgrens of
   gewogen IRR, of onbekend.
6. **Wat goed is**, hooguit vijf punten.
7. **Over de skill:** alleen wat de controle beperkte of veel tijd kostte, in hooguit vijf regels; anders weglaten.

Antwoord in de chat met het oordeel, de scoreregel, de bevindingen Hoog en Midden en het pad van het verslag.
