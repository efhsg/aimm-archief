# Visueel ontwerp · Overzicht

Eén scherm voor het aandeel, op de bestaande route `#overzicht`. De [specificatie](spec.md) bepaalt het gedrag. De [AIMM-huisstijl](../../../../.claude/rules/ui.md) bepaalt tokens, componenten, begrippen, getalnotatie en bediening. De voorbeelden hieronder zijn illustratief. De ontwikkelaar kan het scherm zonder extern canvas opbouwen.

**[Open het interactieve prototype](../../../../project/price_quality_analysis/overzicht_prototype.html)** — Vergelijk de indeling, informatiedichtheid en grafieken op 1.280 en 375 px. Kies via **Voorbeeld** de eerste vijf situaties. Gebruik [spec.md](spec.md) voor de functionele eisen en dit document voor de visuele uitwerking en bediening. Beide gaan voor op de demonstratie.

## Compositie

De eerste blik gaat naar koers, beslissing en risico. Daaronder staan de grafieken die het oordeel helpen toetsen. De belegger opent alleen de uitleg die hij nodig heeft.

| Van boven naar beneden | Links · 58% | Rechts · 42% |
|---|---|---|
| Dossierkop | **ASML Holding N.V.** · ASML · Amsterdam · EUR | **€ 1.185,00** · slot 10 dec 2026 |
| Bestaande dossiertabs | **Overzicht** actief | Bestaande volgorde behouden |
| Volle breedte | Beslisstrook | Eventuele melding direct eronder |
| Rij 1 | Koers als koerslijn met analysepunten en grenzen | Waardering met horizontale banden |
| Rij 2 | Kerncijfers in Financiële ontwikkeling met ministaven | Vier grafieken voor financiële kwaliteit |
| Rij 3 | Beleggingsthese en eerstvolgende toets | Ingeprijsde groei |
| Rij 4 | Rendement per scenario | Sinds de vorige analyse |
| Volle breedte | Te doen in Open punten en bronnen | Betreffende vervolgactie |

Gebruik de bestaande paginabreedte, `--s4` tussen kaarten en `--s4` tot `--s5` binnenruimte. Koppen in `--fs-4`, belangrijkste waarden in `--fs-5`, naam en koers in `--fs-6`. Gebruik `--surface` voor kaarten, `--elevated` voor tabelkoppen en uitleg, `--border-subtle` voor rijlijnen. Eén kader per kaart. Geen los kader rond elk cijfer.

- **Vanaf 1.080 px** twee kolommen, binnen elke rij gelijke kaarthoogte. De beslisstrook heeft vijf velden. Op 1.280 px zijn de beslisstrook en beide eerste grafieken in één scherm van 900 px hoog zichtbaar.
- **820–1.079 px** twee kolommen zolang de cijfers passen. Verdeel de beslisstrook over rijen van drie en twee velden. De jaartabel scrolt binnen haar eigen vak.
- **Onder 820 px** één kolom, per rij eerst links. Op 375 px staan koers en naam zo nodig onder elkaar. De beslisstrook krijgt twee velden per rij en het laatste veld over de volle breedte. Houd in de jaartabel kengetal, laatste waarde, mutatie en verloop zichtbaar. Het vorige jaar staat in de uitklapbare reeks. De kwaliteitsgrafieken blijven twee bij twee.
- Gebruik de bestaande tabs en routes van het dossier, inclusief de subroute voor Activiteit. Laat de voorbeeldkeuze, fictieve data, simulatieknoppen en vereenvoudigde navigatie van de demonstratie weg. Geen extra navigatie binnen Overzicht.

## Beslisstrook

| Analyse 10 dec · € 1.185 | Rendement per jaar | Koopgrens | Houdgrens in euro | Stressverlies |
|---|---:|---:|---:|---:|
| **Wachten** | **8,7%** | **€ 1.067** | **€ 1.224** | **−42,0%** |
| Houder · houden | Eis 11% · 5 jaar | −10,0% vanaf slot | Bij 8% per jaar | Limiet 50% |

Toon de opgeslagen uitkomst letterlijk. Toon een afzonderlijk houderoordeel alleen als dat beschikbaar is. Onder de strook staan de eigen keuze en **Beslissing vastleggen**, **Naar Analyse** en **Rapport openen** via de bestaande routes. Bij een uitgeschakelde houdgrens staat ‘uitgeschakeld’. Neem het stresspad en de verliesdefinitie van de [rapportvoorpagina](../rapport-voorpagina/spec.md) over.

Eén melding direct onder de strook noemt oorzaak, datum en actie. Bijvoorbeeld **Slot € 1.020 onder koopgrens € 1.067 van 10 dec · Analyse herbeoordelen**. De aanbeveling en het getoonde rendement blijven die van de analyse. Bij meerdere oorzaken krijgt een onvergelijkbare koers voorrang op een grenssignaal. Toon een nieuwer snapshot met beide peildata en link naar Analyse.

## Koers en waardering

**Koers** — Lijn in `--brand`, subtiel vlak eronder. Bovenaan periodekeuze **1 · 3 · 5 · 10 jaar** met 5 jaar als beginstand. Links boven de lijn datum en slotwaarde, rechts de koersverandering over de getoonde periode. Toon het feitelijke bereik bij kortere historie. De x-as volgt handelsdatums, de y-as de noteringsvaluta. Een aanwijzer, tik of pijltjestoets verplaatst de verticale hulplijn en de uitlezing. Begin bij de laatste waarneming.

Markeer analyses met een punt op hun koersdatum. Teken koopgrens doorgetrokken en houdprijs gestreept vanaf het moment dat de analyse beschikbaar was tot de volgende analyse of de laatste koers. Geen lijn terug in de tijd vóór het oordeel. Toon bij selectie datum, P0 en grenzen. Onderbreek de reeks bij een onbewezen aandelenbasis. Een ontbrekende grens heeft geen lijn. Alle zichtbare waarden en referenties passen binnen de as.

**Waardering** — Eén horizontale strook per maat, links de naam en mediaan, rechts de waarde bij de laatste koers in vet. Daartussen de historische band met dunne mediaanstreep en ronde koersmarkering. De onderstaande voorbeeldwaarden zijn afgerond.

| Kengetal | Mediaan | Laag – hoog | Bij slot | Basis |
|---|---:|---:|---:|---|
| K/W (P/E) | 36,0× | 24,0–55,0× | **45,1×** | Boekjaar 2025 |
| EV/EBIT | 29,0× | 20,0–47,0× | **37,6×** | Boekjaar 2025 |
| EV/EBITDA | 26,0× | 16,0–41,0× | **33,5×** | Twaalf maanden t/m sep 2026 |
| FCF-rendement | 2,90% | 1,30–5,10% | **2,37%** | Boekjaar 2025 |
| Dividendrendement | 0,92% | 0,35–1,70% | **0,55%** | Ex-datums 2025 |

Toon periode en ouderdom van de winst direct bij K/W. Noem aantal en frequentie boven de banden. Een rij klapt open met uitersten, teller, noemer, eenheid, bron en datums. De schaal omvat ook een waarde buiten de band. Laat het historische segment liggen en verleng de as tot de marker. Eén geldige waarneming krijgt een punt, geen band. Bij gelijke waarden vallen de markeringen samen met een tekstlabel. Geen kleur voor ‘goedkoop’ of ‘duur’.

## Financiële ontwikkeling en kwaliteit

De schakelaar **3 · 5 · 7 jaar** bestuurt beide kaarten. Begin met zeven afgesloten boekjaren. Label de beschikbare jaren. Behoud een open plek voor een ontbrekend jaar.

| Kengetal · mln EUR tenzij vermeld | 2025 | 2024 | Mutatie | Verloop |
|---|---:|---:|---:|---|
| Netto-omzet | 32.667 | 28.263 | +15,6% | Jaarstaven |
| Bedrijfsresultaat | 12.054 | 9.937 | +21,3% | Jaarstaven |
| Nettowinst | 10.213 | 8.349 | +22,3% | Jaarstaven |
| Winst per aandeel · EUR | 26,25 | 21,24 | +23,6% | Jaarstaven |
| Vrije kasstroom | 10.913 | 8.900 | +22,6% | Jaarstaven |
| FCF per aandeel · EUR | 28,05 | 22,65 | +23,9% | Jaarstaven |
| EBIT-marge | 36,9% | 35,2% | +1,7 procentpunt | Jaarstaven |

Per rij één kleine staafgrafiek, oudste links, nieuwste donker. Eigen schaal per begrip. Toon de exacte waarden per jaar bij selectie en in **Jaarcijfers en brongegevens**. De winst per aandeel in dit voorbeeld gebruikt een jaareindestand. Gebruik het label ‘verwaterde winst per aandeel’ uitsluitend voor een echte verwaterde reeks.

**Financiële kwaliteit** — Vier gelijke vlakken met een dunne scheidingslijn. Linksboven ROIC, rechtsboven kasconversie, linksonder nettoschuld/EBITDA en rechtsonder brutomarge. Elk vlak heeft een naam, laatste waarde, jaarstaven en gemiddelde met aantal geldige jaren. Negatieve nettoschuld staat onder nul. Onder **Cyclus en kasstroom** staan laagste, gemiddelde en hoogste EBIT-marge, aantal jaren omzetdaling en grootste terugval uit de bestaande cyclusberekening met haar eigen tijdvak. Toon materiële aandelenbeloning en nettoverwatering apart indien beschikbaar.

## Onderbouwing en verandering

**Beleggingsthese** — Eén korte kop uit het opgeslagen kwaliteitsoordeel en maximaal twee zinnen met sterkste argument en risico. Behoud de volledige tekst onder **Onderbouwing**. Geef de voornaamste aanname met haar omslagvoorwaarde en eerstvolgende toets voorrang. Klap overige aannames, omzetblootstelling en tegenbewijs in. Laat vrije koppen uit eerdere runs intact.

**Ingeprijsde groei** — Drie horizontale staven op één procentas. Benoem de gerealiseerde jaarmutatie apart van de twee prognoses over dezelfde horizon. Alleen bij gelijke definitie en looptijd verschijnt het verschil in procentpunten. De illustratie gebruikt 15,6% gerealiseerd, 11% eigen verwachting en 17% vereist bij de analysekoers.

```mermaid
xychart-beta horizontal
    title "Omzetgroei per jaar (%)"
    x-axis ["Gerealiseerd 2025", "AIMM 5 jaar", "Koers 5 jaar"]
    y-axis 0 --> 20
    bar [15.6, 11, 17]
```

Open **Modelaannames** voor P0, marge, herinvestering, kapitaalkosten en eindwaardering uit de run. Als de eigen reeks geen vergelijkbare groeivoet bevat, laat de ontbrekende rij dat vermelden.

**Rendement per scenario** — Vier horizontale staven op een gedeelde as. Links de scenarionaam en kans, rechts jaarlijks rendement. Trek een vaste nullijn en een stippellijn bij de persoonlijke rendementseis. Toon ‘zonder herwaardering’ eronder. De illustratie gebruikt kansen van 10%, 60%, 20% en 10% en een eis van 11%.

```mermaid
xychart-beta horizontal
    title "Jaarlijks rendement (%)"
    x-axis ["Negatief", "Bescheiden", "Basis", "Positief"]
    y-axis -15 --> 27
    bar [-12, 6, 13, 24]
```

Onder **Koopgrenzen en gevoeligheden** staat per scenario een punt op een gemeenschappelijke koersas, met P0 en de gewogen koopgrens als gelabelde lijnen. Sorteer rendementsvarianten van laag naar hoog. Toon bij ontbrekende uitkomsten de reden op de betreffende rij.

**Sinds de vorige analyse** — Twee staven per regel, boven de vorige waarde in een lichte tint, onder de huidige donker. Geef beide datums en getallen weer. Elke regel heeft een eigen schaal vanaf nul. Gebruik de twee meest recente analysenummers van dezelfde notering. Bij één run vervalt de vergelijking. Meld een gewijzigde horizon, rendementsnorm of rekenbasis op de betrokken regel. Geen verschil of oorzakelijke uitleg bij onvergelijkbare waarden.

| Vergelijking | 2 sep 2026 | 10 dec 2026 |
|---|---:|---:|
| Analysekoers | € 1.450 | € 1.185 |
| Gewogen eindbedrag inclusief dividend | € 1.720 | € 1.798 |
| Koopgrens | € 1.021 | € 1.067 |
| Jaarrendement | 3,5% | 8,7% |

Het voorbeeld veronderstelt uitbetaling aan het einde van jaar vijf. Gebruik in productie de opgeslagen tijdstippen, bedragen en IRR. Zonder een vergelijkbaar eindbedrag vervalt die regel.

## Toestanden en bediening

| Situatie | Zichtbaar gevolg |
|---|---|
| Geen snapshot | Bestaande inrichting met ontbrekende stap. De beschikbare lokale koers blijft leesbaar. |
| Snapshot zonder analyse | Jaarcijfers en berekenbare kengetallen. **Eerste analyse opstellen** gebruikt de bestaande status, reden bij mislukking en **Opnieuw opstellen**. Geen lege oordeelskaarten. |
| Analyse loopt | Toon de opdrachtstatus. Geef het nummer en de datum bij een nog zichtbare eerdere analyse. |
| Koers op of onder koopgrens | Benoem de positie ten opzichte van de grens. Spreek alleen van een passage als een eerdere vergelijkbare koers erboven lag. |
| Koers boven houdprijs | Benoem de overschrijding alleen bij een actieve houdgrens. Een slot exact op de houdprijs is geen overschrijding. |
| Splitsing of verandering van valuta | Toon de koers met datum. Bij onvoldoende bewijs geen vergelijking, afstand of signaal. Meld de ontbrekende omrekening. |
| Nieuwer snapshot | Gebruik de nieuwe feiten bovenaan. Benoem het oudere snapshot bij de analyse en toon de link naar herbeoordeling. |
| Ontbrekende analyse-invoer | Open **Open punten** bij een beslissende lacune. Groepeer andere punten per oorzaak met link naar het juiste tabblad. |

Grafieken volgen [ui.md](../../../../.claude/rules/ui.md). Houd assen en labels leesbaar op beide breedtes. Staafassen bevatten nul en alle referenties. Schaal tekst nooit mee met de grafiek. Gebruik naast kleur ook vorm, lijnstijl, richting en labels. Maak aanwijzen, aanraken en toetsenbord gelijkwaardig. Bied bij lange reeksen een uitklapbare gegevenstabel. Laden en fouten blijven lokaal met **Opnieuw proberen**. Wis waarden van het vorige aandeel zodra de notering verandert.

## Rekenbasis

De backend levert waarden en status. Het scherm verzorgt schaal, positie, selectie en afronding. Bewaar onderscheid tussen de laatste lokale slotkoers, de koers van een analyse en een historische jaareindekoers.

| Maatstaf | Definitie en begrenzing |
|---|---|
| Koers en signalen | Gebruik lokale slotkoersen op dezelfde notering en aandelenbasis. Koersverandering = laatste / eerste − 1, exclusief dividend. Grensafstand volgt [grensafstand](../../../../backend/src/aimm/analytics/decision.py). Toon alleen een passage binnen de geldigheid van dezelfde analyse. Bij een bevestigde splitsing zet de backend de historische prijs en beide grenzen op dezelfde basis. Corrigeer verstreken tijd nooit stilzwijgend. |
| Historische band | Selecteer de laatste vijf afgesloten boekjaren. Gebruik de geldige jaareindewaarden per maatstaf. Minimum en maximum volgen [multipleband](../../../../backend/src/aimm/analytics/run_output.py). Mediaan is de middelste waarde na sortering of het gemiddelde van de twee middelste. Toon aantal en meetjaren. |
| K/W en EV | Volg de bestaande waarderingsbrug voor beurswaarde, aandelenstand, nettoschuld en leases. K/W = beurswaarde / nettowinst gewone aandeelhouders. Gebruik TTM zodra de aansluitende twaalf maanden bewezen zijn, anders het gelabelde boekjaar. EV/EBIT en EV/EBITDA delen dezelfde ondernemingswaarde door het bijbehorende operationele resultaat op de benoemde periode. Bij niet-positieve winst geen multiple. |
| Kasstroom en dividend | Deel gerealiseerde vrije kasstroom volgens de kasbrug door beurswaarde. De kasbrug trekt aandelenbeloning niet apart af. Deel dividend per aandeel uit het laatste volledige kalenderjaar op ex-datum door de koers in dezelfde valuta en aandelenbasis. Geen nul bij onvolledige dekking. |
| Groei | Mutatie = nieuw / vorig − 1 voor aansluitende perioden bij een positieve basis. Bij verlies naar winst toon de omslag in woorden. Voor marges gebruik procentpunten. Winst per aandeel op jaareinde = nettowinst gewone aandeelhouders / uitstaande aandelen op jaareinde. Geen vermenging met gemiddelde verwaterde aantallen. |
| Kwaliteit | Gebruik de bestaande kasconversie, FCF per aandeel, nettoschuld/EBITDA, brutomarge en ROIC per beschikbaar jaar. Gemiddelde is het rekenkundig gemiddelde van de bruikbare waarden in het gekozen venster. Een ontbrekend jaar telt niet mee. |

## Rekenvoorbeelden

Gebruik de volgende vaste ontwerpgevallen bij de verificatie. Vergelijk met de getoonde precisie na afronding, zonder tussentijds af te ronden. Status, valuta en periode moeten exact kloppen.

- **Waardering** — € 1.185 × 389 mln aandelen en € 10.213 mln nettowinst in 2025 geven 45,1× K/W. € 10.912,9 mln gerealiseerde vrije kasstroom geeft 2,37% FCF-rendement. De referentiereeks 24, 31, 36, 44 en 55 geeft mediaan 36 en band 24–55.
- **Splitsing** — Bij een splitsing van één naar twee aandelen zijn een oude koers van € 100 en grens van € 90 vergelijkbaar met € 50 en € 45. Een nieuw slot van € 50 geeft geen koopgrenspassage. Bij onbewezen factor ontbreekt de vergelijking.
