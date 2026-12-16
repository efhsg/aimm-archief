# Een opgeslagen snapshot volstaat voor een nieuwe analyse

**Status:** accepted

**Doel** — Erwin kan een aandeel opnieuw analyseren zonder oorspronkelijke leveringen,
bronbestanden of beschikbare normalisatie. Bij gelijke aannames, beslisprofiel en
rekenversie blijven de uitkomsten gelijk.

**Vereiste kwaliteit** — [Architectuur](../../../../CLAUDE.md), [testen](../../../../.claude/rules/testing.md)
en [financiële definities](../../../../project/aimm_canonical_validatie.md).
Behoud de bestaande rekenmethoden. Vervolg op [spec 60](../60-zelfstandig-snapshot/spec.md).

## Resultaat

- Normalisatie legt bij selectie de notering van de slotkoers en de leaseverwerking
  in de operationele kasstroom vast. Koppel brutobewijs en beschikbaarheidsdatum
  alleen aan het bewezen inkoopbedrag, de valuta en de periode.
  Behoud betekenis, beschikbaarheidsdatum, bewijs en onzekerheid bij bevriezen en
  teruglezen. Gebruik bestaande velden waar ze volstaan.
- Gebruik die uitkomst bij eerste analyse, herziening, kasbrug, uitkeringsrendement en
  waarschuwingen. Schrap herkenning via taxonomietags en vindplaatsteksten uit analyse
  en de terugvraag naar de koerslevering uit Application. Behoud de controle dat de
  vastgelegde notering bij het gekozen aandeel hoort.
- Vul oudere selecties en snapshots waar nodig eenmalig aan vanuit hun eigen
  historische revisies, buiten het analysepad. Schrap reconstructie tijdens de analyse.
  Maak onherstelbare lacunes expliciet. Laat bestaande runs en hun uitkomsten intact.

## Meetbare acceptatie

- Draai `sh scripts/check.sh main` en de door `sh scripts/verify-select.sh main` geselecteerde tests.
- Breid de bestaande [ketenproef](../../../../backend/tests/test_opening_peildatum.py)
  uit met isolatieproeven. Herbereken na teruglezen
  via `analyse_run` met vaste aannames. Laat toegang tot leveringen,
  onderliggende feitenreeksen, documenten buiten het snapshot, normalisatie, netwerk
  of agent de proef falen. Vergelijk feiten, tekorten, herkomst, volledige rekenuitvoer
  en oordelen exact met de nulmeting. Test ook een ouder snapshot na aanvulling.
- Weiger een vreemde of onbewezen notering. Varieer bij gelijk bewijs uitsluitend
  de weergavetekst van de [SEC-leasebron](../../../../backend/tests/test_rapportinvoer.py)
  en de ESEF-inkoopbron. Kasbasis, kasstroom, beschikbaarheidsdatum, inkooprendement
  en waarschuwingen blijven gelijk. Onbewezen of te late informatie blijft onbruikbaar,
  ook bij een afwijkend inkoopbedrag zonder eigen bewijs (jaaruitkeringsproef).

## Beoordeelbare acceptatie

Volg één koers en één leaseclassificatie van selectie tot berekening. Toon welke
terugvragen en dubbele beslissingen zijn verdwenen.

## Beschermde invarianten

Behoud autorisatie, aandeelidentiteit, documentintrekkingen bij advies, bronrevisies
en het verschil tussen nul en ontbrekend. Geen actuele vervangers of tweede rekenpad.

## Acceptatietest eigenaar

Erwin ziet dat een herziening bij gelijke invoer de oorspronkelijke analyse behoudt.
