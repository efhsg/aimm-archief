# Voorstel voor de overzichtspagina van AIMM

12 december 2026 · Herzien na review · plaats van analistenverwachtingen besloten

**Zet de financiële feiten direct onder de koers.** De belegger moet bij een eerste bezoek zelf kunnen beoordelen hoe het bedrijf presteert en wat hij voor die prestaties betaalt. Bij een volgend bezoek wil hij vooral weten wat er sinds zijn beslissing is veranderd. Beide vragen passen op één pagina.

Dit voorstel bouwt voort op het [herontwerp van kwaliteit en prijs](herontwerp_kwaliteit_prijs.md) en de [geplande overzichtspagina](../../.ai/features/.archive/05-overzicht-kwaliteit-prijs/design.md). De belangrijkste wijziging is dat de kengetallen een vaste plaats krijgen, ook voordat de eerste analyse is gemaakt.

## 1. Wat de belegger als eerste ziet

Behoud de AIMM-huisstijl, de bestaande dossiertabs en de witte kaarten op de rustige achtergrond. Gebruik twee kolommen op een breed scherm. Op de telefoon volgt de inhoud dezelfde leesvolgorde.

| Plaats | Links | Rechts |
|---|---|---|
| Kop | Bedrijfsnaam, ticker, beurs en valuta | Laatste lokale slotkoers met datum |
| Direct onder de tabs, volle breedte | Sinds de analyse | Gevolg en eventuele actie |
| Eerste rij | Waardering | Groei en winstgevendheid |
| Compacte kaart, volle breedte | Analistenverwachtingen | Bron, datum en link naar Analistenvisie |
| Daaronder | Kwaliteit van de onderneming | Wat vraagt de koers? |
| Volle breedte | Persoonlijke beslissing | Rendement, koopgrens en verlies bij stress |
| Verdieping | Dragende aannames | Eerstvolgende toets |

Bij een bestaande analyse past de samenvatting van de beslissing al in de regel boven de kengetallen. Bijvoorbeeld *Wachten bij € 100 · koopgrens € 90 · laatste slot € 88 · opnieuw beoordelen*. De bedragen illustreren de werking. De koers passeert de grens, maar de opgeslagen aanbeveling blijft herkenbaar als het oordeel van toen. De volledige onderbouwing staat lager op de pagina.

Zonder analyse staat hier één actie, **Eerste analyse opstellen**, of een verwijzing naar het ontbrekende gegeven dat die stap verhindert. De pagina toont de beschikbare cijfers en laat lege analysekaarten weg.

## 2. De twee financiële kaarten

### Waardering

Toon per regel de waarde, de vergelijkingsbasis en de periode. Een klik op de regel opent de berekening met teller, noemer, bron en peildatum.

| Kengetal | Wat staat ernaast? |
|---|---|
| K/W (P/E) | De winstperiode en de historische band van vergelijkbare waarnemingen |
| Vrijekasstroomrendement | Gerealiseerde vrije kasstroom volgens de kasbrug gedeeld door de beurswaarde |
| EV/EBITDA | De gebruikte periode en historische band bij vergelijkbare behandeling van leases |

Toon bij de K/W de koersdatum, het winstjaar en het aantal maanden sinds het periode-einde. De berekening gebruikt beurswaarde gedeeld door nettowinst voor gewone aandeelhouders. Vermeld bij EV/EBITDA afzonderlijk of de laatste twaalf maanden (TTM) of het laatste boekjaar zijn gebruikt. Noem bij de historische band het aantal jaareindewaarnemingen en de periode. Bij een afwijkende winstperiode vervalt de duiding van een premie of korting.

De [kasbrug](../../backend/src/aimm/analytics/kasbrug.py) trekt investeringen af van de operationele kasstroom en corrigeert voor betaalde rente en leases voor zover die erbuiten vallen. Toon materiële aandelenbeloning en de nettoverandering van het aantal aandelen apart. De kasbrug trekt aandelenbeloning niet af.

### Groei en winstgevendheid

Behoud de jaar-op-jaarverandering. Zet daarnaast de huidige EBIT-marge in de context van de laagste, gemiddelde en hoogste marge over de beschikbare boekjaren. Vermeld het tijdvak, het aantal jaren met omzetdaling en de grootste daling vanaf een eerdere top. Bij onvoldoende historie staat de reden bij de ontbrekende vergelijking.

**Voorbeeld uit het aangeleverde ASML-scherm** · bedragen in mln EUR, afgerond

| Kengetal | 2025 | 2024 | Verandering |
|---|---:|---:|---:|
| Netto-omzet | 32.667 | 28.263 | +15,6% |
| Bedrijfsresultaat (IFRS) | 12.054 | 9.937 | +21,3% |
| Operationele marge | 36,9% | 35,2% | +1,7 procentpunt |
| Nettowinst gewone aandeelhouders | 10.213 | 8.349 | +22,3% |

Het bedrijfsresultaat groeide sneller dan de omzet. De hogere marge maakt dat direct zichtbaar. Of de aandeelhouder ook meer geld overhoudt, blijft met deze vier regels open. Voeg daarom **verwaterde winst per aandeel** en **vrije kasstroom per aandeel** toe zodra de benodigde cijfers beschikbaar zijn. Toon bij een omslag van verlies naar winst beide bedragen en de omslag in woorden.

Zet **rendement op geïnvesteerd kapitaal (ROIC)**, kasconversie, vrije kasstroom per aandeel en nettoschuld/EBITDA op de hoofdkaart. Onder *Meer kengetallen* staan brutomarge, rentedekking, investeringen, aandelenverwatering en dividend.

### Analistenverwachtingen

**Besluit Erwin, 12 december 2026.** Het overzicht krijgt een eigen compacte kaart met externe verwachtingen. Het tabblad [Analistenvisie](../../.ai/features/06-analistenvisie/spec.md) blijft de plek voor details. De scheiding van 4 december blijft gelden. Een gewijzigde consensus verandert alleen deze kaart en Analistenvisie. De eigen aannames, modelzone, koop- en houdgrens en aanbeveling blijven gelijk.

| In de kaart | Weergave |
|---|---|
| Forward P/E | Laatste lokale slotkoers gedeeld door de geraamde winst per aandeel voor het volgende boekjaar. Toon boekjaar en koersdatum. |
| Winst per aandeel (EPS) | Consensus voor het lopende en volgende boekjaar, met valuta en aantal analisten per jaar |
| Verwachte EPS-groei | Verandering tussen beide ramingen bij gelijke winstbasis en een positieve beginwaarde |
| Bijstelling in 90 dagen | Verandering van de raming voor hetzelfde volgende boekjaar, met richting en percentage indien berekenbaar |
| Voet | Bron, ophaaldatum en **Naar Analistenvisie** |

Toon Forward P/E alleen bij een positieve raming, een bekende winstdefinitie en een overeenkomende valuta en aandelenbasis. Bij een ontbrekende voorwaarde krijgt alleen de betrokken regel een korte reden. Toon beschikbare bronramingen ook als de definitie onbekend is, met die beperking erbij. Leid geen winstgroei af uit het verschil tussen de fundamentele K/W en Forward P/E. Gerapporteerde nettowinst en aangepaste verwaterde EPS kunnen verschillen.

PEG vervalt. De twee beschikbare ramingsjaren volstaan niet voor de voorgestelde driejarige groeivoet. De omgekeerde waardering laat bovendien zien hoeveel herinvestering de groei vraagt.

## 3. Van cijfers naar oordeel

**Kwaliteit van de onderneming** geeft een oordeel met het sterkste bewijs en het belangrijkste tegenargument. Leg uit waardoor marges of kasstromen veranderen, hoeveel kapitaal groei vraagt en wat de concurrentiepositie bedreigt. Eén concrete observatie per onderwerp volstaat. De volledige analyse blijft bereikbaar.

**Wat vraagt de koers?** vergelijkt gerealiseerde omzetgroei, de eigen verwachting en de groei die volgens het model nodig is om de analysekoers te rechtvaardigen. Toon de termijn bij elke reeks. Zet eigen verwachting en vereiste groei alleen naast elkaar bij gelijke horizon en definitie. Maak de aangenomen marge, herinvestering, kapitaalkosten en eindwaardering opvraagbaar.

**Persoonlijke beslissing** toont het gewogen jaarrendement naast de persoonlijke eis, de horizon, de koopgrens en het stressverlies naast de verlieslimiet. Onderscheid de aanbeveling van AIMM en de vastgelegde keuze van de belegger. Toon een economische waarde alleen als die afzonderlijk is bepaald. Onder *Scenario’s* staan de vier uitkomsten, hun gewichten, het rendement zonder herwaardering en de gevoeligheden. De belegger kan zo zien hoeveel van de uitkomst op een hogere eindwaardering rust.

**Dragende aannames en volgende toets** koppelt maximaal drie aannames aan waarneembaar bewijs. Bijvoorbeeld *De marge moet herstellen. Controleer bij de volgende kwartaalcijfers of de productmix verbetert en hoeveel van het herstel in kasstroom terugkomt.* Toon een omslaggrens en het gevolg als de analyse die bevat.

## 4. Wat is veranderd?

Geef een verandering bovenaan alleen extra nadruk als die een handeling of herbeoordeling verdient.

| Gebeurtenis | Wat ziet de belegger? |
|---|---|
| Alleen de koers verandert | Laatste koers en verschil met de analysekoers. Het opgeslagen rendement blijft bij de oorspronkelijke koers staan. |
| De koers passeert de koopgrens | Richting, grens en actie **Analyse herbeoordelen**. |
| De koers stijgt boven de koersgrens voor houden | Toon de grens en **Analyse herbeoordelen** als de houdgrens actief is. |
| Een aandeel is gesplitst | Vergelijk alleen bedragen op dezelfde aandelenbasis. Bij twijfel vervalt het grenssignaal met een reden. |
| De analyse wordt ouder | Toon datum en ouderdom bij de oorspronkelijke grenzen. Laat de bedragen staan tot herberekening met resterende kasstromen, uitkeringen en horizon. |
| Er zijn nieuwe cijfers | Welke verslagperiode beschikbaar is en tot welke periode de analyse reikt. |
| Een aanname wordt geraakt | De uitkomst naast de vooraf vastgelegde grens en het gevolg voor de these. |
| Een beslissend gegeven ontbreekt | Welke conclusie onzeker is en waar het gegeven kan worden aangevuld. |

De snapshotdatum, de laatste verslagperiode en de koersdatum hebben elk een eigen betekenis. Toon geen melding dat alles actueel is als AIMM alleen weet wanneer het snapshot is gemaakt.

## 5. Wat verdwijnt uit de hoofdweergave?

- De dekkingsmatrix, technische broncodes en importmomenten gaan naar Bedrijfsdata. De bron van elk getal blijft opvraagbaar.
- De dubbele bedrijfsnaam, ISIN en aandeelklasse gaan naar Gegevens, tenzij de klasse nodig is om noteringen te onderscheiden.
- De laatste notitie en het activiteitenlog maken plaats voor wijzigingen die de these raken.
- Dividend komt bij kapitaalallocatie. Maak onderscheid tussen dividend over een boekjaar en uitkeringen gegroepeerd op ex-datum.
- De koersgrafiek blijft bereikbaar vanuit de koers in de kop. Geef de historische waarderingsband voorrang op het overzicht.

## 6. Wat kan eerst?

De [huidige analyse-uitvoer](../../backend/src/aimm/analytics/run_output.py) bevat historische multiples, banden voor K/W en EV/EBITDA, jaarmaatstaven en multiples bij de analysekoers. De [bestaande opdracht](../../.ai/features/.archive/05-overzicht-kwaliteit-prijs/spec.md) richt zich op het tonen van opgeslagen gegevens. De uitvoering valt uiteen in drie stappen.

1. **Bestaande gegevens tonen.** Vóór de eerste analyse toont de pagina de beschikbare snapshotbedragen. Met een analyse komen de opgeslagen maatstaven erbij, waaronder omzetgroei, ROIC, kasconversie, FCF per aandeel en de cyclusgegevens. Gebruik de koers van de analyse bij de opgeslagen multiples. De mutaties in het ASML-voorbeeld illustreren het eindontwerp. Groei van bedrijfsresultaat en nettowinst is nog niet opgeslagen.
2. **Kengetallen onafhankelijk van de analyse berekenen.** Laat de backend de bestaande rekenfuncties hergebruiken en voeg de ontbrekende groeicijfers toe. Gebruik K/W op TTM zodra aansluitende tussentijdse cijfers beschikbaar zijn. Houd de actuele lokale gegevens gescheiden van het oorspronkelijke analysesnapshot. Nieuwe berekeningen en grenssignalen vallen buiten de huidige opdracht 05.
3. **Analistenkaart toevoegen.** Hergebruik de jaarconsensus en 90-dagenvergelijking uit opdracht 06. Forward P/E en groei tussen de twee ramingen vragen aanvullende berekeningen en controle van de winstbasis. De kaart kan ook zonder AIMM-analyse werken. De browser toont de aangeleverde uitkomsten.

**Ontwerp toetsen** — Bekijk hetzelfde aandeel vóór de eerste analyse, na een analyse en na een grenspassage. Controleer daarnaast dat een splitsing geen vals signaal geeft en dat bij een wijziging van uitsluitend de consensus alle fundamentele uitkomsten en de persoonlijke beslissing identiek blijven.
