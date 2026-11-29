# Actuele documenten op de peildatum

**Doel** — AIMM bepaalt per aandeel welke periodieke berichten op de peildatum van de run verwacht zijn, haalt ontbrekende
berichten op en levert die actualiteitsuitkomst aan de aanbevelingsopdracht. Aannames citeren alleen documenten in AIMM.
**Vereiste kwaliteit** — Hergebruik zoekrun, `add_document_from_url`, extractie en figure-run. Geen extra zoekroute, ophaalroute of migratie.

## Resultaat

1. **Dekking.** Een zoekkandidaat (‘toegevoegd’ of ‘al aanwezig’) dekt zijn periode als het gekoppelde, niet-ingetrokken
   rapport onderneming en verslagperiode bevestigt.
2. **Verwachting op P.** Een boekjaar of kwartaal is verwacht als einde + 60 dagen ≤ P en dezelfde periode een jaar eerder
   gedekt is. Na het laatst bevestigde boekjaar verschuift Evidence de perioden van het vorige boekjaar met de lengte van
   dat boekjaar en verhoogt het labeljaar. De afleiding blijft buiten de kalender.
3. **Actualiteit.** `Evidence.document_actualiteit(security_id, P)` geeft ‘onbekend’ met reden zonder dekking of zonder
   verwachte periode die eindigt in de twaalf maanden vóór P; ‘actueel’ met de nieuwste periode en haar document als alle
   verwachte perioden in dat venster gedekt zijn; anders ‘verouderd’ met de ontbrekende labels.
   De aanbevelingsopdracht gebruikt dit contract.
4. **Zoeken op peildatum.** `start_report_search` vraagt de open perioden van nu en bij een optionele P ook de ontbrekende
   perioden uit 3, met de bestaande volgorde en grens. **Rapporten zoeken** gebruikt vandaag als P. Een kandidaat met een
   bekende URL wordt na verificatie volgens 1 zonder nieuwe ophaling ‘al aanwezig’.
5. **Documenten** toont onder de zoekrun één actualiteitsregel voor vandaag volgens 3 en [ui.md](../../../.claude/rules/ui.md).
   Bij alleen gedekte boekjaren heet de uitkomst ‘jaaractualiteit’.
6. **Aannamebronnen.** Elk nieuw of gewijzigd scenariogewicht vereist een bron met `document_id` en `positie`. Een ongewijzigd
   overgenomen gewicht uit **Nieuwe analyse** mag zonder bron; p. 2 toont dan ‘bron ontbreekt’. Application legt citaten
   onveranderlijk vast in de transactie van de run, volgens [R2](../.archive/r2-rapport/spec.md#resultaat). Een ongeldige bron
   weigert de run met begrip en reden. P. 2 toont per scenario de gewichtsreden met bronnummer; de bronnenpagina de vindplaats.

## Meetbare acceptatie

- **Eenheidstests** met per regel een normaal en faalgeval: Ahold-afleiding, 60-dagengrens, ongedekte voorganger, verkeerd
  gelabeld rapport, intrekking, de drie statussen (ook een gedekt jaarbericht met leeg venster) en weigering bij een nieuw
  bronloos gewicht of onbekende bron.
- **Integratie** toetst ‘al aanwezig’ voor een handmatig toegevoegde URL zonder nieuwe ophaling, en bronbehoud (tekst,
  vindplaats, revisie) na herextractie en intrekking.
- `sh scripts/check.sh` slaagt.
- Registreer `documenten-actueel` bij `actualiteit` en `r2rapport` in de ketentabel. Alle proefgewichten hebben bronnen.
  - `actualiteit` hangt alleen af van de herstelde Ahold-basis zonder 2026-documenten en dekt 2025-Q1 t/m Q3 via vaste
    kandidaten met [bestaande proefbronnen](../.archive/rapporten-zoeken/implementation/report.md#herstelronde-2-p1-f1).
    Toets ‘verouderd’ met minstens 2026-Q1 t/m Q3 op 28 nov 2026 en zoek op die datum. Alleen die zoekbeurt krijgt
    AI-zoektoegang; EODHD blijft dicht. Toets per ontbrekend label een toegevoegd document met extractie ‘gereed’ en
    daarna ‘actueel’ met 2026-Q3.
  - `r2rapport` behoudt zijn afhankelijkheden. Vergelijk per scenario de opgeslagen reden en bron met p. 2 en de bronnenpagina.

## Beoordeelbare acceptatie

Volg op de proefdatum in het geopende Ahold-dossier zonder herladen de overgang van ‘verouderd’ met ontbrekend 2026-Q3
naar ‘actueel’ met 2026-Q3. Leg beide standen vast.

## Beschermde invarianten

- Geen webrequest in een lees- of analysepad. Alleen de zoekrun haalt op, buiten elke transactie.
- Kalender, snapshots, bestaande analyseruns en afgeronde zoekruns blijven intact. Een bestaande run blijft herhaalbaar.
  Een ingehaalde lopende zoekrun eindigt zoals nu als `mislukt`, met `overgeslagen` voor wachtende kandidaten.
- De zoekrun verwerkt hoogstens 12 kandidaten, alleen `https` en een gevraagde periode. Alleen nieuwe URL’s worden opgehaald.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait de actualiteits- en PDF-proef. Erwin opent **Documenten**
van Ahold, ziet de berichten over 2026-Q1 t/m Q3 en ‘actueel’ met 2026-Q3, en bekijkt de vastgelegde overgang.

## Buiten deze opdracht

Een publicatiekalender, persberichten en nieuws, het opstellen van aanbevelingen en het afdwingen van hun actualiteitseis,
broninvoer voor historische gewichten, halfjaaractualiteit, en publicatiebewijs bij een historische peildatum en
53-weekse boekjaren (de afleiding kan het jaar- en Q4-einde dan een week te vroeg zetten).
