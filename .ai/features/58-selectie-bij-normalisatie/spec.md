# Normalisatie levert de volledige selectie per peildatum

**Status:** accepted

**Doel** — Laat de eigenaar dezelfde selectie opnieuw vastleggen, ook als de normalisator
inmiddels is vervangen. Een wijziging in de selectie van koersen of bewijs raakt alleen
`normalization`.

**Vereiste kwaliteit** — [Architectuur en principes](../../../CLAUDE.md) en
[testen](../../../.claude/rules/testing.md). Vervolg op [09](../.archive/09-normalisatie-module/spec.md)
en [07](../.archive/07-evidence-opslag-interfaces/spec.md).

## Resultaat

- Nu vult [prepare_selection](../../../backend/src/aimm/application/evidence.py) na `SelectionInputs.select`
  nog jaarultimokoersen, passages en analysecontext aan. Laat `normalization` bepalen welke
  boekjaareinden, koers- en splitsingsrevisies, documenten en citaten bij de peildatum horen.
  De eigenaar ziet bij elk getal dezelfde waarde en herkomst als voorheen.
- Laat `application` de handeling en transactie regelen, via de opslaginterface de benodigde
  kandidaten aanleveren en de complete selectie bewaren. Schrap inhoudelijke keuzes
  en nabewerking uit `application.Evidence`. Hergebruik de bestaande selectielogica en
  gerichte lezingen. Een ontbrekend gegeven blijft herkenbaar.
- Laat `evidence` de bewaarde selectie zelfstandig teruglezen en bevriezen via
  `freeze_selection`. De eigenaar kan een eerdere selectie na een herimport ongewijzigd
  gebruiken. Laat analyse en rapportage buiten deze wijziging.

## Meetbare acceptatie

- Draai `sh scripts/check.sh main` en de door `sh scripts/verify-select.sh main` geselecteerde tests.
- Gebruik de bestaande koers- en documentproeven. Vergelijk vóór en na bij dezelfde lokale
  invoer en peildatum de waarden, valuta, perioden, meldingen, levering-ID’s, koersreeksen,
  jaarultimo’s, documentrevisies en geciteerde passages exact.
- Toon dat de publieke normalisatie-API uit concurrerende lokale koers- en splitsingsrevisies
  kiest en de complete selectie levert zonder bronadapter, database of hulp van `application`
  bij de keuzes. Lees na een gewijzigde koerslevering en documentherlezing de eerdere
  selectie terug. Bevries die tweemaal zonder
  normalisator en toon hetzelfde snapshot-ID, dezelfde inhoud en dezelfde verwijzingen.

## Beoordeelbare acceptatie

Volg één jaarultimokoers en één citaat van invoer tot snapshot. Voor beide is op één plek
in normalisatie te zien waarom juist deze waarde of passage meetelt.

## Beschermde invarianten

Behoud bronvolgorde, rekenregels, onderscheid tussen nul en ontbrekend, transacties,
vergrendeling van tekstversies, historische snapshots, HTTP en CLI.

## Acceptatietest eigenaar

Erwin opent een bestaand dossier met twee peildata en ziet bij elke peildatum de eigen
koersen en bronverwijzingen terug, ook na een latere import.
