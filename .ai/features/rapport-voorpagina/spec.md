# Voorpagina: in één oogopslag advies, prijs en kwaliteit

**Doel** — P. 1 toont voor elk aandeel met grafieken in één oogopslag advies en afstand tot omslag, prijs tegenover waarde
en historie, en bedrijfskwaliteit. Verdieping staat op p. 2–5.

**Vereiste kwaliteit** — Cijfers komen uit de opgeslagen run, het runsnapshot of de aanbeveling bij die run. Het slotbereik
komt via Evidence uit de levering en bronrevisie van P0, met bronmarkering en lacune volgens [Rapport-lacunes](../.archive/rapport-lacunes/spec.md#resultaat).
Rapport en adapter rekenen niets na. Eén scenariopalet voor alle pagina’s met Negatief `#5c2f0e`.

## Resultaat

1. **Rekenvelden (rekenversie 6, veldnamen volgens 2).** Bewaar de eerste drie per boekjaar bij de historische maatstaven.
   - Underlying marge = `underlying_bedrijfsresultaat` / `netto_omzet`.
   - Omzetgroei = `netto_omzet` / `netto_omzet` van het direct voorafgaande boekjaar − 1.
   - Nettoschuld/EBITDA = (`bruto_schuld_zonder_leases` + `leaseverplichtingen` − `liquide_middelen`) op balansdatum / `ebitda`.
   - Kasrendement J1 per run = `cash_fcfe` van Basis in jaar 1 / (P0 × `opening.aandelen`).
   - Geef status met reden bij ontbrekende invoer, geen voorgaand jaar, EBITDA ≤ 0 of een niet-positieve noemer.
   - V5 blijft rapporteerbaar met ‘niet in deze versie’ bij de vier velden.
2. **P. 1** volgt [design.md](design.md#elementen). Kerncijfers (#17c) bevat alleen kasrendement en nettoschuld/EBITDA.
   ‘Stresspad’ (#18c) toont voor het gekozen pad de grootte van `stress.verlies_p0` als verlies bij een positieve waarde,
   winst bij een negatieve waarde en 0% bij nul. Bij een onbruikbare maat vervangt de opgeslagen status het percentage.
   - De koersas (#11) blijft zoals gespecificeerd en geldt ook voor de prijskaart (#9). Ligt V0 buiten de as, plaats dan de
     V0-stip op de rand van het spoor met een pijl naar buiten en het label ‘V0 {waarde}’ met het werkelijke bedrag.
     Schuif overlappende labels uit elkaar binnen de kaart.
   - Centreer elk zonelabel (#13) in zijn eigen vlak als het daar leesbaar past en vrij blijft van de koersstreep (#14).
     Plaats het anders direct boven of onder de zonebalk, zo dicht mogelijk bij het midden van zijn zone, met een korte
     verbindingslijn naar die zone.
   - Leg deze regels in dezelfde wijziging ook vast in [design.md](design.md#elementen).
3. **Advies en oordelen.**
   - Heeft het nieuwste advies onderbouwing, toon het als O, inclusief AFBOUWEN en ONVOLDOENDE BASIS. Anders toont de
     tegel de modelzone (M) of ‘geen advies’ met opgeslagen zonestatus en reden. Kwaliteit, Kans, Risico en Volgmoment tonen bij
     terugval `[ontbreekt: …]` en bij O hun onderbouwingskop vóór de eerste ‘: ’ (1–40 tekens) of `[ontbreekt: kop]`.
   - Bij elk O-advies staan koers- en adviesdatum naast elkaar op p. 1. De [R2-duiding](../.archive/r2-rapport/spec.md#resultaat)
     toont bij afwijkend O-advies of O-advies zonder zonelabel ook compact de vastgelegde these (O) en de modelzone (M) of haar status en reden.
   - Een bruikbare, ongeronde opgeslagen afstand telt bij absolute waarde ≤ 1%. De tegel toont ‘op de grens met
     Verkopen’ bij alleen de houdprijs, ‘op de grens met Kopen’ bij alleen de koopgrens en ‘Op beide modelgrenzen’ bij beide.
4. **Omslagmultiples.** P. 1 (#19b) en p. 3 benoemen de verkoopmaatstaf van Basis bij ‘nu’, historie, model en ankers.
   Beide volgen de [bestaande maatstafcontrole en lacunes](../../bugfix/.archive/rapport-maatstaf-en-periode/report.md#gewenst-gedrag)
   en tonen de drie opgeslagen curveankers alleen bij passende grondslag. P. 3 laat de gewogen omslagmultiple weg.
5. **Leesbaarheid.** Elke tekst op p. 1 is minstens 7,5 pt. Overloop geeft HTTP 409 zonder PDF, met ‘Voorpagina’.
   Voor de labels van #9 en #13 geldt dit pas als ook de plaatsing volgens 2 geen leesbare weergave oplevert.

## Meetbare acceptatie

- **Eenheidstests.** Eén normaal en één faalgeval per rekenregel met vaste invoer, vooraf vastgelegde uitkomsten binnen
  [A.13-tolerantie](../../../project/aimm_mvp.md#a13-op-te-slaan-uitvoer-en-aansluitcontroles) en status en reden volgens 1.
- **PDF-randgevallen.** Toets 3 zonder advies, zonder onderbouwing bij het nieuwste advies, met zonelacune, geldige O-labels
  en koppen met en zonder ‘: ’. Hergebruik R2 voor HOUDEN (O) bij KOPEN (M). Toets beide datums ook bij gelijk advies en modelzone.
  Toets grenslabels bij 0,04%, exact 1%, samenvallende grenzen binnen 1% en afwezigheid bij ±12%. Toets Stresspad bij verlies,
  nul, winst en onbruikbaarheid volgens 2. Toets de v5-PDF volgens 1 en de
  [overloopproef met 200 tekens](../../bugfix/.archive/rapport-tekstruimte/report.md#reparatie) volgens 5.
- **Curvegrondslag.** Gebruik de rapportproef met curvepunten ook bij afwijkende curvegrondslag.
  P. 1 en p. 3 tonen dan dezelfde curvelacune zonder ankers.
- **Ahold.** De opgeslagen underlying marge is 4,0% ± 0,1 pp voor boekjaar 2025. [Q4 2025 Summary Report, p. 3, tabel voor 52 weken](https://media.aholddelhaize.com/media/bdsnpbxm/ahold-delhaize-q4-2025-summary-report.pdf#page=3)
  Toets de elementen van 2 op weergaveprecisie, inclusief de vier opgeslagen rekenvelden, en de lettergrootte volgens 5.
  P. 1 en p. 3 tonen dezelfde verkoopmaatstaf en omslagmultiples of dezelfde lacune. Elke Negatief-markering volgt het palet.
  Voetnoten op p. 2 en p. 3 tonen de rekenversie van de run.
- `aimm analyse herhaal` geeft 0 verschillen op v6 en weigert v5 met beide rekenversies, volgens [Opdracht 7](../.archive/07-runopslag/spec.md#resultaat).
- `sh scripts/check.sh` slaagt.
- Herstel de PDF-terugvalproef zonder onderbouwd advies volgens 3. `docker compose run --build --rm test` slaagt.
  Lever het volledige serverlog van die integratiecontrole als bewijs.

## Beoordeelbare acceptatie

Erwin ziet binnen tien seconden het advies, of het op de grens ligt, prijs tegenover waarde en historie, kwaliteit en de uitkomst van het stresspad.

## Beschermde invarianten

- Bestaande rekenregels, opgeslagen runs, aanbevelingen en snapshots blijven ongewijzigd.
- Geen webrequest in het reken- of rapportpad.
- Op p. 2–5 wijzigen alleen palet, omslagbron en versieaanduidingen volgens de opgeslagen run.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` maakt een v6-Ahold-run met een aanbeveling met vier onderbouwingskoppen en toetst de PDF.
Erwin opent de gemelde run-URL, klikt op **Rapport maken** en vergelijkt p. 1 met het canvas volgens 2 en 3.

## Buiten deze opdracht

Rendement op geïnvesteerd kapitaal, rating, omzetaandeel per regio, sectorgenoten, een omslagkans voor Negatief,
een aparte slechtste uitkomst en herhalen over rekenversies.
