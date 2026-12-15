# Rapporteren uit de opgeslagen analyse

**Status:** accepted

**Doel** — Maak het rapport zelfstandig uit de opgeslagen analyse met de gekozen adviesversie,
inclusief de situatie zonder advies.

**Vereiste kwaliteit** — [Architectuur en principes](../../../../CLAUDE.md), [testen](../../../../.claude/rules/testing.md).
Na [10](../10-analyse-uit-evidence/spec.md).

## Resultaat

- Laat application de opgeslagen uitkomst en de bijbehorende versie van advies, status en bewijs
  doorgeven. Behoud de bestaande keuze van het nieuwste advies bij openen. Een herhaling met
  dezelfde versies gebruikt dezelfde inhoud.
- Verwijder de aanvullende dossierlezingen uit `rapport._lees` en `volgmoment_van`. Gebruik de
  vastgelegde kalender, koersen, citaten en bronverwijzingen. Verwijder de oude berekeningen van
  koersbereik, volgprijzen, multiples en koopstatus zodra de uitkomsten uit 10 beschikbaar zijn.
- Verplaats de presentatie uit `application/rapport_schema.py` achter de publieke API van
  `report`. Behoud opmaak, schalen, afronding, bronnummering en weergave van lacunes.
  De eigenaar ziet bij dezelfde analyse dezelfde waarden en hetzelfde advies als op het scherm.
- Gebruik voor oudere runs hun vastgelegde uitkomsten en historische verwijzingen. Vul een
  ontbrekend historisch gegeven niet in met actuele data. Benoem een onherstelbare lacune.

## Meetbare acceptatie

- Draai `sh scripts/check.sh main` en de door `sh scripts/verify-select.sh main` geselecteerde tests.
- Render met de bestaande rapportproef uit alleen de opgeslagen invoer, zonder dossier,
  bronadapter, normalisator of rekenkern. Herhaal met en zonder onderbouwd advies. Vergelijk
  schemawaarden, bronverwijzingen, zichtbare schattingen en meldingen met de uitgangssituatie.
- [Vergelijk](../../../../project/evaluaties/vijf-stappen.md#vergelijking-voor-en-na) alle runs met
  invoer en nulmeting, ook oudere. Meld per reeks wat onbewezen is.

## Beoordeelbare acceptatie

Rapportage ordent en presenteert. De herkomst van een getal is beschikbaar vóór het renderen.

## Beschermde invarianten

Behoud toegang, rekenversiegrens, HTTP, rapportindeling, advieskeuze en leesbaarheid van oude rapporten.

## Acceptatietest eigenaar

Erwin vergelijkt analyse en pdf van Diageo en ziet dezelfde schatting, bronjaar, doeljaar,
motivering en hetzelfde oordeel.
