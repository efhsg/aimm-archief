# Rapportage werkt uitsluitend met opgeslagen analyse-uitvoer

**Status:** accepted

**Doel** — Erwin kan een rapport direct en later opnieuw maken. Dezelfde analyse
en dezelfde advieskeuze leveren dezelfde inhoud en herkomst, ook zonder toegang
tot het dossier, het snapshot of de rekenkern.

**Vereiste kwaliteit** — [Architectuur en principes](../../../../CLAUDE.md),
[testen](../../../../.claude/rules/testing.md) en [schermontwerp](design.md).
Behoud de vijf rapportpagina’s en de bestaande financiële methoden.

## Resultaat

- Bewaar bij de analyse alleen wat nog ontbreekt in haar bestaande uitvoer om het
  rapport zelfstandig te maken. Behoud feiten, perioden, notering, rekenvaluta,
  koersvenster, omrekening, uitkomsten, voorbehouden en hun herkomst. Bewaar bij
  elk later advies de bijbehorende onderbouwing met citaten en vindplaatsen.
  Een nieuw advies laat de analyse en eerdere adviesversies intact.
- Laat Application via de publieke interface de opgeslagen analyse en desgewenst
  de gekozen opgeslagen adviesversie leveren. Behoud de keuze voor een expliciete
  versie, het nieuwste advies of geen advies. Rapportage selecteert geen feiten,
  reconstrueert geen bronnen en rekent geen financiële uitkomsten opnieuw uit.
  Schrap die omwegen ook uit de voorbereiding van de PDF. Behoud opmaak,
  weergaveafronding, bronnummering en uitleg van vastgelegde lacunes.
- De PDF volgt de getoonde keuze en leest geen actuele opdrachtstatus.
  Zonder advies is de PDF direct beschikbaar, ook bij lopend advies.
- Houd eerder rapporteerbare analyses bruikbaar. Vul ontbrekende rapportgegevens
  voor oude versies zo nodig eenmalig uit hun eigen historische gegevens aan,
  buiten het rapportpad. Meld onherstelbare lacunes. Gebruik nooit actuele vervangers.

## Meetbare acceptatie

- Draai `sh scripts/check.sh main` en de door `sh scripts/verify-select.sh main` geselecteerde tests.
- Breid de [rapportproeven](../../../../backend/tests/test_rapport.py) uit. Maak na
  teruglezen de PDF met uitsluitend de opgeslagen uitvoer, zonder dossier-, snapshot-,
  citaat- of documentopvraging, rekenkern, netwerk of agentbeurt. Vergelijk per pagina
  bedragen, perioden, oordelen, inhoudelijke lacunes en bronverwijzingen exact met de
  nulmeting, ook bij oudere analyses en analyses zonder oordeel.
- Zonder advies geldt één vaste melding, ook tijdens de eerste adviesopdracht
  en na mislukking. Na nieuw advies en herimport blijft de inhoud per expliciete
  keuze gelijk. Controleer dat de nieuwste versie haar eigen citaten toont.

## Beoordeelbare acceptatie

Volg één omgerekende koers en één adviescitaat tot in de PDF. Alle inhoudelijke
beslissingen liggen al vast. Een andere rapportopmaak vraagt geen nieuwe analyse.

## Beschermde invarianten

Behoud autorisatie, koppeling aan aandeel en analyse, versiegrenzen en onderscheid
tussen feit, model, aanname en oordeel. Geen volledige snapshotkopie of tweede rekenpad.

## Acceptatietest eigenaar

Erwin opent een analyse zonder advies en een met advies. Hij kan beide rapporten direct
openen en herkent de getoonde modelzone, het eventuele advies en de bronverwijzingen.
