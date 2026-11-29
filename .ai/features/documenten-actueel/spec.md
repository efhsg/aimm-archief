# Actuele documenten op de peildatum

**Doel** — AIMM bepaalt per aandeel welke periodieke berichten op de peildatum van de run verwacht zijn, haalt ontbrekende
berichten op en levert die actualiteitsuitkomst aan de aanbevelingsopdracht. Aannames citeren alleen documenten in AIMM.
**Vereiste kwaliteit** — Hergebruik zoekrun, `add_document_from_url`, extractie en figure-run. Geen extra zoekroute, ophaalroute of migratie.

## Resultaat

1. **Dekking op peildatum P.** Een zoekkandidaat (‘toegevoegd’ of ‘al aanwezig’, ook bij gelijke inhoud) dekt zijn
   periode als het gekoppelde, niet-ingetrokken rapport de onderneming en verslagperiode bevestigt en een gedateerde openbare
   publicatiebron voor dat rapport of een vastgelegde publieke ophaling beschikbaarheid uiterlijk op P bewijst.
2. **Verwachting op P.** Verwacht een boekjaar of kwartaal als einde + 60 dagen ≤ P en dezelfde periode een jaar eerder op P
   gedekt is. Voor het boekjaar na het laatst bevestigde leidt Evidence ontbrekende perioden af door hun voorgangers één
   boekjaarlengte te verschuiven en het labeljaar te verhogen. Openstaande kwartalen van bevestigde boekjaren gebruiken het
   einde uit hun bestaande kwartaalvoorstel. Afgeleid boekjaar, afgeleid Q4 en kwartaalvoorstellen blijven voorlopig tot hun eigen bevestiging.
3. **Actualiteit.** `Evidence.document_actualiteit(security_id, P)` geeft ‘onbekend’ met reden zonder dekking of
   zonder verwachte periode die eindigt in de twaalf maanden vóór P. Bij volledige dekking van die verwachting geeft
   het ‘actueel’ met de nieuwste verwachte periode en haar document, anders ‘verouderd’ met de ontbrekende labels.
   Meld voorlopige verwachtingen in het venster en onbewezen publieke beschikbaarheid op P als die dekking verhindert.
   De aanbevelingsopdracht gebruikt dit contract met het aandeel en de snapshotpeildatum van de doelrun.
4. **Zoeken op peildatum.** `start_report_search` vraagt de open perioden van nu en bij een optionele P ook de ontbrekende
   perioden uit 3, met de bestaande volgorde en grens. **Rapporten zoeken** gebruikt vandaag als P. Koppel een kandidaat
   met een bekende URL na verificatie van onderneming en periode aan het document van dit aandeel als ‘al aanwezig’.
5. **Documenten** toont onder de zoekrun één actualiteitsregel voor vandaag volgens 3 en [ui.md](../../../.claude/rules/ui.md).
   Bij alleen gedekte boekjaren heet de uitkomst ‘jaaractualiteit’.
6. **Aannamebronnen.** Aannames kunnen bronnen dragen. Elk scenariogewicht vereist een bron, behalve bij ongewijzigde
   bronloze overname uit een historische ouderrun via **Nieuwe analyse**. Een ongewijzigd overgenomen gewicht behoudt
   zijn vastgelegde citaat. Leg nieuwe citaten samen met de run onveranderlijk vast volgens [R2](../.archive/r2-rapport/spec.md#resultaat).
   Een ongeldige bron weigert de run met begrip en reden. Verwijderen trekt een geciteerd document in.
   P. 2 toont per scenario de gewichtsreden met bronnummer of bij een historisch gewicht zonder bron ‘bron ontbreekt’.
   De bronnenpagina geeft de vindplaats bij elk bronnummer.

## Meetbare acceptatie

- **Eenheidstests.** Toets 60-dagengrens, ongedekte voorganger en drie statussen, inclusief gedekt jaarbericht met leeg venster.
  Toets dekking bij intrekking, verkeerd label, publicatie na P en onbewezen beschikbaarheid. Toets weigering bij een nieuw
  bronloos gewicht of onbekende bron.
- **Kalenderproef Ahold 2026.** Proefinvoer: jaarstart 29 dec 2025 en gedekte voorgangers. De afgeleide Q1–Q3-einddatums
  liggen exact 52 weken na de [Ahold-einddatums voor 2025](../../../backend/tests/test_kwartalen_automatisch.py#L192-L196).
  Zonder bevestigde einddatums zijn boekjaar en Q4 op 25 feb 2027 voorlopig verwacht. Bevestig alleen het boekjaar (einde 3 jan 2027).
  Ongedekt Q3 blijft op 28 nov 2026 voorlopig verwacht. Q4 is op 25 feb nog niet verwacht en op 4 mrt voorlopig verwacht.
- **Integratie.** Toets ‘al aanwezig’ met dekking voor een handmatig toegevoegde URL zonder nieuwe ophaling. Toets
  behoud van tekst, vindplaats en revisie na herextractie en intrekking voor de ouderrun en een daarna via **Nieuwe analyse**
  gemaakte variant met ongewijzigde gewichten. Toets overdracht volgens 3 bij een doelrun met een andere uitkomst
  op zijn peildatum dan vandaag, zonder aanbeveling op te slaan.
- `sh scripts/check.sh` slaagt.
- Registreer `documenten-actueel` bij `actualiteit` en `r2rapport` in de ketentabel. Alle gewichten in de ketenproef hebben bronnen.
  - `actualiteit` gebruikt alleen de herstelde Ahold-basis zonder 2026-documenten. De zes Ahold-publicaties bewijzen volgens 1
    de beschikbaarheid van hun interimrapporten.
    Verwerk de interimrapporten bij [7 mei](https://newsroom.aholddelhaize.com/ahold-delhaize-reports-strong-first-quarter-sales-growth-and-reiterates-2025-outlook/), [6 aug](https://newsroom.aholddelhaize.com/ahold-delhaize-reports-solid-q2-performance-driven-by-sales-growth-2025-outlook-reiterated/) en [5 nov 2025](https://newsroom.aholddelhaize.com/ahold-delhaize-reports-strong-q3-performance-2025-outlook-reconfirmed/) als vaste kandidaten. Bij de live gevonden interimrapporten horen
    [6 mei](https://newsroom.aholddelhaize.com/ahold-delhaize-reports-solid-q1-2026-results-and-reiterates-guidance-for-the-year/), [5 aug](https://newsroom.aholddelhaize.com/ahold-delhaize-reports-resilient-q2-2026-results-and-reiterates-guidance-for-the-year/) en [4 nov 2026](https://newsroom.aholddelhaize.com/ahold-delhaize-reports-resilient-q3-2026-results-and-updates-2026-guidance-to-reflect-business-disruption-caused-by-recent-cybersecurity-incident/).
    Toets op 28 nov 2026 ‘verouderd’ met minstens 2026-Q1 t/m Q3 en zoek op die datum. Na herstel krijgt alleen die zoekbeurt
    AI-zoektoegang. EODHD blijft dicht. Toets per ontbrekend label een toegevoegd document met extractie ‘gereed’ en dekking
    volgens 1, daarna ‘actueel’ met 2026-Q3.
  - `r2rapport` behoudt zijn afhankelijkheden. Gebruik verschillende vindplaatsen en vergelijk per scenario de opgeslagen
    reden en bron met reden en bronnummer op p. 2 en de bijbehorende vindplaats op de bronnenpagina.

## Beoordeelbare acceptatie

Volg met de proefdatum als vandaag in het geopende Ahold-dossier zonder herladen de overgang van ‘verouderd’ met
ontbrekend 2026-Q3 naar ‘actueel’ met 2026-Q3. Leg beide standen vast. Controleer ‘jaaractualiteit’ bij het jaarbericht met leeg venster.
Maak via **Nieuwe analyse** een variant met ongewijzigde bronloze gewichten uit een historische ouderrun en controleer de bronlacune op p. 2.

## Beschermde invarianten

- Geen webrequest in een lees- of analysepad. Voor actualiteit haalt alleen de zoekrun op, buiten elke transactie.
- Kalender, snapshots, bestaande analyseruns en afgeronde zoekruns blijven intact. Een bestaande run blijft herhaalbaar.
  Een ingehaalde lopende zoekrun eindigt zoals nu als `mislukt`, met `overgeslagen` voor wachtende kandidaten.
- De zoekrun verwerkt hoogstens 12 kandidaten. `https` en een gevraagde periode zijn vereist. Alleen nieuwe URL’s worden opgehaald.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait de actualiteits- en PDF-proef. Erwin opent **Documenten**
van Ahold, ziet de berichten over 2026-Q1 t/m Q3 en ‘actueel’ met 2026-Q3, en bekijkt de vastgelegde overgang.

## Buiten deze opdracht

Een publicatiekalender, persberichten en nieuws, het opstellen van aanbevelingen, het afdwingen van hun actualiteitseis
en broninvoer voor historische gewichten. Open blijven halfjaaractualiteit en de actualiteit bij een kwartaalvoorstel dat door
overlap met een bevestigd kwartaal wegvalt.
