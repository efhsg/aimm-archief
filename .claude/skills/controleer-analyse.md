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
  de repository of de database.
- Lees aimm-dev via de UI (`http://aimm-dev.localhost:8504/`) of met GET via dezelfde origin:
  `curl -s -H 'Sec-Fetch-Site: same-origin' http://aimm-dev.localhost:8504/api/v1/securities/...`. Geen sleutels,
  tokens of `.env`-inhoud in uitvoer of verslag.
- Feiten tussen bronnen mogen 0,5% afwijken; begrip, periode en valuta moeten exact kloppen.
- Bekende punten staan als open items in [project/aimm_todo.md](../../project/aimm_todo.md). Meld ze niet opnieuw,
  tenzij ze bij dit aandeel erger uitpakken dan daar beschreven; noem dan het item.

## Werkwijze

1. **Kijken.** Zoek het aandeel (`GET /api/v1/securities`), de analyse (`/analyses`), haar snapshot en het rapport
   (`/analyses/{run}/rapport.pdf`, lees de tekst met `pdftotext -layout`). Noteer peildatum, P0, horizon, q,
   houdgrens, rekenversie en het boekjaareinde.
2. **Primaire bronnen** naar notering:
   - VS: 10-K's via SEC EDGAR (CIK uit het dossier, Gegevens);
   - EU/EER: het ESEF-jaarverslag (filings.xbrl.org of de IR-site), anders het jaarverslag van de onderneming;
   - elders: het geauditeerde jaarverslag.
   Koersen en fundamentals van EODHD; rf, ERP en bèta volgens de bronnen die de analyse noemt.
3. **Feiten en normalisatie.** Vergelijk minstens tien kerncijfers van het laatste boekjaar met de primaire bron:
   netto-omzet, EBIT, resultaat vóór belasting, nettowinst, operationele kasstroom, capex, uitkeringen (dividend en
   inkoop), kas en beleggingen, bruto schuld inclusief leases, aandelen uitstaand. Per cijfer: begrip, periode,
   valuta, herkomst. Ontbreekt een post die het oordeel kan veranderen?
4. **Aannames.** Toets kₑ (rf, ERP, bèta en bronnen), de scenario's (groei, marge, capex, werkkapitaal, gewichten),
   de verkoopmultiples tegenover de historische band en de kasbuffer. Welke aanname weegt het zwaarst in het advies,
   en is die met feiten onderbouwd?
5. **Narekening.** Reken onafhankelijk en globaal koopgrens, gewogen rendement, V0 en omslag-kₑ na met de aannames
   van de run. Zoek bij meer dan 10% verschil de oorzaak. Toets de waarderingsbrug (schuld, kas, beleggingen,
   minderheidsbelangen, leases; kas één keer).
6. **Oordelen.** Volgt het advies logisch uit feiten, aannames en methode? Zijn Kwaliteit, Kans, Risico en
   Volgmoment met bronnen onderbouwd? Wat ontbreekt voor een verdedigbaar kwaliteitsoordeel (rendement op kapitaal,
   marges in de tijd, kasconversie, concentratie)?
7. **Rapport.** Kloppen de cijfers met run en snapshot, de labels F/M/O en de bronverwijzingen? Ziet een belegger
   in vijf minuten het advies, waarop het rust en wat het laat omslaan? Wat is onduidelijk of misleidend?

Weeg kosten en baten: meld alleen wat een kwaliteits- of prijsoordeel verandert of een stille fout daarin voorkomt.
Vermeld per claim of je haar zelf nakeek; wat je niet kon nakijken, heet onbekend.

## Uitvoer

Verslag in `artifacts/controle/<ticker>-<peildatum>/verslag.md`:

1. **Oordeel** in drie zinnen: haalt de analyse doel 1 en doel 2, en hoe betrouwbaar is het advies?
2. **Bevindingen** op ernst (Hoog: verandert of ondermijnt het advies of een oordeel; Midden: verzwakt de
   onderbouwing; Laag). Per bevinding: AIMM-getal tegenover bron-getal met vindplaats; generiek (elk aandeel, elke
   regio of bron) of alleen dit aandeel; vermoedelijke oorzaak in AIMM (data, normalisatie, aanname, methode,
   weergave); een permanente, generieke en robuuste oplossing in één of twee zinnen.
3. **Narekening** met de gebruikte invoer.
4. **Wat goed is**, hooguit vijf punten.

Antwoord in de chat met het oordeel, de bevindingen Hoog en Midden en het pad van het verslag.
