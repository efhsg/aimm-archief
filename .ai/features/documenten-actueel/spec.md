# Actuele documenten op de peildatum

**Doel** — AIMM bepaalt per aandeel welke periodieke berichten op de peildatum verwacht zijn, haalt ontbrekende berichten
op en levert die actualiteitsuitkomst aan de aanbevelingsopdracht.
**Vereiste kwaliteit** — Alleen Evidence en de bestaande zoekrun veranderen. Geen extra zoek-, ophaal- of controleroute,
geen migratie en geen wijziging aan rapport, UI of aannamebestand.

## Resultaat

1. **Dekking.** Een zoekkandidaat (‘toegevoegd’ of ‘al aanwezig’) met een niet-ingetrokken document dekt de periode die
   de zoekrun voor hem vastlegde.
2. **Verwachting op P.** Een kwartaal is verwacht als einde + 60 dagen ≤ P, een boekjaar als einde + 120 dagen ≤ P, telkens
   alleen als dezelfde periode een jaar eerder gedekt is. Na het laatste boekjaar in de kalender verschuift Evidence de
   perioden van dat boekjaar met zijn lengte en verhoogt het labeljaar. De afleiding blijft buiten de kalender.
3. **Actualiteit.** `Evidence.document_actualiteit(security_id, P)` geeft ‘onbekend’ met reden zonder dekking of zonder
   verwachte periode die eindigt in de twaalf maanden vóór P; ‘actueel’ met de nieuwste verwachte periode en haar document
   als alle verwachte perioden in dat venster gedekt zijn; anders ‘verouderd’ met de ontbrekende labels.
   De afzonderlijke feature [aanbeveling-opdracht](../aanbeveling-opdracht/spec.md#resultaat) gebruikt dit contract met
   `snapshot_peildatum` als P, zoals haar Resultaat 2 bepaalt.
4. **Zoeken op peildatum.** `start_report_search` vraagt de open perioden van nu en bij een optionele P ook elke ongedekte
   afgeleide periode die volgens de termijnen uit 2 vóór P verschenen is en eindigt in het venster uit 3, plus haar ongedekte
   voorganger van een jaar eerder, met de bestaande volgorde en grens. Wat niet gevonden wordt, blijft ongedekt en dus niet
   verwacht. **Rapporten zoeken** gebruikt vandaag als P. Een kandidaat met een URL die al bij een document van dit aandeel
   hoort, wordt zonder nieuwe ophaling ‘al aanwezig’ met dat document.

## Meetbare acceptatie

- **Eenheidstests** met per regel een normaal en een faalgeval: Ahold-afleiding, grens van 60 en 120 dagen, ongedekte
  voorganger, intrekking, de drie statussen (ook een gedekt jaarbericht met leeg venster) en de zoekperioden uit 4 met
  voorganger.
- **Integratie** toetst ‘al aanwezig’ voor een bekende URL zonder nieuwe ophaling.
- `sh scripts/check.sh` slaagt.
- Registreer `documenten-actueel` in de ketentabel bij stap `actualiteit`. Die hangt alleen af van de herstelde Ahold-basis
  zonder 2026-documenten en dekt 2025-Q1 t/m Q3 via vaste kandidaten met
  [bestaande proefbronnen](../.archive/rapporten-zoeken/implementation/report.md#herstelronde-2-p1-f1). Toets ‘verouderd’
  met minstens 2026-Q1 t/m Q3 op P = 28 nov 2026 en zoek op die P. Alleen die zoekbeurt krijgt AI-zoektoegang; EODHD
  blijft dicht. Toets per ontbrekend label een toegevoegd document en daarna ‘actueel’ met 2026-Q3.

## Beoordeelbare acceptatie

Voor elk kwartaal van 2026-Q1 t/m Q3 voegt de zoekrun het bijbehorende periodieke bericht van Ahold toe. Dezelfde zoekrun
kan ook rapporten toevoegen voor de overige perioden die hij volgens Resultaat 4 opvraagt. Het proeflog vermeldt per
toegevoegd document de bron en het gevraagde periodelabel.

## Beschermde invarianten

- Geen webrequest in een lees- of analysepad. Alleen de zoekrun haalt op, buiten elke transactie.
- Kalender, snapshots, bestaande analyseruns en afgeronde zoekruns blijven intact.
  Een ingehaalde lopende zoekrun eindigt zoals nu als `mislukt`, met `overgeslagen` voor wachtende kandidaten.
- De zoekrun verwerkt hoogstens 12 kandidaten, alleen `https` en een gevraagde periode. Alleen nieuwe URL’s worden opgehaald.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `actualiteit`. Erwin opent **Documenten** van Ahold en ziet
de berichten over 2026-Q1 t/m Q3.

## Buiten deze opdracht

Een publicatiekalender, persberichten en nieuws, een actualiteitsregel in de UI, aannamebronnen, controle van het
periodelabel van de zoekrun (de ondernemingscontrole van de figure-run blijft), het opstellen van aanbevelingen,
halfjaaractualiteit, publicatiebewijs bij een historische peildatum en 53-weekse boekjaren (de afleiding kan het jaar- en
Q4-einde dan een week te vroeg zetten).
