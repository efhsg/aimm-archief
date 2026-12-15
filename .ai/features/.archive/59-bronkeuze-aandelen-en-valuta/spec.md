# Normalisatie kiest aandelenstanden en wisselkoersen

**Status:** accepted

**Doel** — Alleen `normalization` bepaalt welke lokale aandelenstand en valutalevering
meetellen per peildatum. Een andere selectieregel vergt geen wijziging in SQL of `application`.

**Vereiste kwaliteit** — [Architectuur en principes](../../../../CLAUDE.md) en
[testen](../../../../.claude/rules/testing.md). Vervolg op [58](../58-selectie-bij-normalisatie/spec.md).
Behoud de besluiten over de [kwartaalstand](../../../../project/aimm_canonical_validatie.md#datatypes-en-precisie)
en [valuta](../../../../project/aimm_canonical_validatie.md#besluit-valuta-erwin-4-december-2026).

## Resultaat

- **Aandelen.** Haal de keuze per kwartaaldatum en de vaste grens van drie standen uit
  `recent_quarter_shares`. Laat normalisatie per kwartaal de nieuwste niet-ontbrekende
  EODHD-stand kiezen en de drie nieuwste kwartalen tot en met de peildatum gebruiken.
  Deel die keuze tussen de snapshotselectie en `_document_gaps`. De eigenaar ziet dezelfde
  stand, onderbouwing van de ouderdom en eventuele tekorten.
- **Valuta.** Schrap de voorselectie met `last_import` in `application.Evidence._currency`.
  Laat normalisatie voor de notering en het juiste valutapaar de laatste geslaagde
  levering kiezen. Ontbreekt daarin de koers van de handelsdag, dan blijft die zichtbaar
  ontbreken, ook als een oudere levering hem bevat.
- Laat opslag gericht kandidaten met hun herkomst en revisiegegevens leveren.
  Application regelt de aanlevering en transactie. Behoud de rangorde op ophaaltijd en
  bij gelijke tijd op registratietijd. Hergebruik de bestaande selectie en opslag.

## Meetbare acceptatie

- Draai `sh scripts/check.sh main` en de door `sh scripts/verify-select.sh main` geselecteerde tests.
- Breid de bestaande [aandelenproef](../../../../backend/tests/test_evidence_integration.py)
  uit met vier kwartalen en concurrerende revisies van één kwartaal. Toon dat de publieke
  normalisatie-API zelfstandig kiest en dat beide aanroeppaden dezelfde keuze gebruiken.
  Vergelijk stand, kwartaaldatum, ouderdomsgrens en gebruikte levering-ID’s exact met de nulmeting.
- Gebruik de [valutaproef](../../../../backend/tests/test_market_integration.py) met twee
  geslaagde leveringen voor hetzelfde paar. Vergelijk koers, handelsdag, valuta en herkomst
  exact vóór en na. Herhaal met de ontbrekende handelsdag. Een herimport laat het eerdere
  snapshot ongewijzigd.

## Beoordeelbare acceptatie

Volg beide keuzes vanaf opslag. Welke kandidaten afvallen en waarom is volledig te
verklaren uit normalisatie, ook bij gelijke ophaaltijden.

## Beschermde invarianten

Behoud bronvolgorde, splitsingscorrecties, onderscheid tussen nul en ontbrekend,
rekenmethoden, historische snapshots en lokale uitvoering zonder bronverzoek.

## Acceptatietest eigenaar

Erwin opent een dossier met afwijkende noterings- en rekenvaluta en herkent bij dezelfde
peildatum de aandelenstand, wisselkoers en bijbehorende bronverwijzingen of lacunes.
