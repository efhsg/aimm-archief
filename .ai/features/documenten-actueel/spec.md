# Actuele documenten op de peildatum

**Doel** — AIMM bepaalt per aandeel welke periodieke berichten op de peildatum van de run verwacht zijn, haalt ontbrekende
berichten op en levert die actualiteitsuitkomst aan de aanbevelingsopdracht. Een aannamebron is altijd een document in AIMM.
**Vereiste kwaliteit** — Hergebruik zoekrun, `add_document_from_url`, figure-run en R2-citaten. Geen extra zoekroute,
ophaalroute, controlebeurt of migratie.

## Resultaat

1. **Dekking.** Een periode is gedekt door een niet-ingetrokken document van een zoekkandidaat (‘toegevoegd’ of ‘al
   aanwezig’) met minstens één vastgesteld documentcijfer uit de figure-run voor die periode.
2. **Verwachting op P.** Een kwartaal is verwacht als einde + 60 dagen ≤ P, een boekjaar als einde + 120 dagen ≤ P, telkens
   alleen als dezelfde periode een jaar eerder gedekt is. Na het laatste boekjaar in de kalender verschuift Evidence de
   perioden van dat boekjaar met zijn lengte en verhoogt het labeljaar. De afleiding blijft buiten de kalender.
3. **Actualiteit.** `Evidence.document_actualiteit(security_id, P)` geeft ‘onbekend’ met reden zonder dekking of zonder
   verwachte periode die eindigt in de twaalf maanden vóór P; ‘actueel’ met de nieuwste verwachte periode en haar document
   als alle verwachte perioden in dat venster gedekt zijn; anders ‘verouderd’ met de ontbrekende labels.
   De aanbevelingsopdracht gebruikt dit contract.
4. **Zoeken op peildatum.** `start_report_search` vraagt de open perioden van nu en bij een optionele P ook elke ongedekte
   afgeleide periode die volgens de termijnen uit 2 vóór P verschenen is en eindigt in het venster uit 3, plus haar ongedekte
   voorganger van een jaar eerder. Dat gebeurt met de bestaande volgorde en grens. Wat niet gevonden wordt, blijft ongedekt
   en dus niet verwacht. **Rapporten zoeken** gebruikt vandaag als P. Een kandidaat met een URL die al bij een document van
   dit aandeel hoort, wordt zonder nieuwe ophaling ‘al aanwezig’ met dat document.
5. **Documenten** toont onder de zoekrun één actualiteitsregel voor vandaag volgens 3 en [ui.md](../../../.claude/rules/ui.md).
6. **Aannamebronnen.** De bestaande aannamevorm `{waarde, reden}` krijgt optioneel `bronnen` (`document_id`, `positie`), voor
   elke aanname. Application legt opgegeven bronnen vast als onveranderlijke citaten in de transactie van de run, volgens
   [R2](../.archive/r2-rapport/spec.md#resultaat). Een onbekende bron of positie weigert de run met begrip en reden. P. 2 toont
   per scenario de gewichtsreden met bronnummer of ‘bron ontbreekt’. De bronnenpagina toont de vindplaats.

## Meetbare acceptatie

- **Eenheidstests** met per regel een normaal en een faalgeval: Ahold-afleiding, grens van 60 en 120 dagen, ongedekte
  voorganger, document zonder documentcijfer voor de periode, intrekking, de drie statussen (ook een gedekt jaarbericht
  met leeg venster), zoekperioden uit 4 met voorganger, weigering bij een onbekende bron en een geldige bronloze aanname.
- **Integratie** toetst ‘al aanwezig’ voor een handmatig toegevoegde URL zonder nieuwe ophaling.
- `sh scripts/check.sh` slaagt.
- Registreer `documenten-actueel` in de ketentabel bij `actualiteit` en `r2rapport`.
  - `actualiteit` hangt alleen af van de herstelde Ahold-basis zonder 2026-documenten en dekt 2025-Q1 t/m Q3 via vaste
    kandidaten met [bestaande proefbronnen](../.archive/rapporten-zoeken/implementation/report.md#herstelronde-2-p1-f1) en
    hun figure-run. Toets ‘verouderd’ met minstens 2026-Q1 t/m Q3 op P = 28 nov 2026 en zoek op die P. Alleen die zoekbeurt
    krijgt AI-zoektoegang; EODHD blijft dicht. Toets per ontbrekend label een toegevoegd document met extractie ‘gereed’ en
    een documentcijfer voor die periode, en daarna ‘actueel’ met 2026-Q3.
  - `r2rapport` behoudt zijn afhankelijkheden. Elk proefgewicht krijgt een bron. Vergelijk per scenario de opgeslagen reden
    en bron met p. 2 en de bronnenpagina.

## Beoordeelbare acceptatie

De actualiteitsregel in Documenten is in één oogopslag te lezen: status, nieuwste periode of de ontbrekende labels.

## Beschermde invarianten

- Geen webrequest in een lees- of analysepad. Alleen de zoekrun haalt op, buiten elke transactie.
- Kalender, snapshots, bestaande analyseruns en afgeronde zoekruns blijven intact. Een bestaande run blijft herhaalbaar.
  Een ingehaalde lopende zoekrun eindigt zoals nu als `mislukt`, met `overgeslagen` voor wachtende kandidaten.
- De zoekrun verwerkt hoogstens 12 kandidaten, alleen `https` en een gevraagde periode. Alleen nieuwe URL’s worden opgehaald.
- Een aannamebestand zonder `bronnen` blijft geldig.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait de actualiteits- en PDF-proef. Erwin opent **Documenten**
van Ahold, ziet de berichten over 2026-Q1 t/m Q3 en leest de actualiteitsregel. Daarna opent hij **Rapport** van de
r2rapport-run en ziet op p. 2 per scenario de gewichtsreden met bronnummer.

## Buiten deze opdracht

Een publicatiekalender, persberichten en nieuws, het opstellen van aanbevelingen en het afdwingen van hun bron- en
actualiteitseis, halfjaaractualiteit, publicatiebewijs bij een historische peildatum en 53-weekse boekjaren (de afleiding
kan het jaar- en Q4-einde dan een week te vroeg zetten).
