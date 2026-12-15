# Normalisatie kiest de revisies van fundamentals en SEC-gegevens

**Status:** accepted

**Doel** — Erwin kan bij een herimport herleiden welke levering de financiële gegevens
van een aandeel bepaalt. Alleen normalisatie beslist. Een andere revisiekeuze vraagt
geen aanpassing van Application of SQL.

**Vereiste kwaliteit** — [Architectuur en principes](../../../CLAUDE.md),
[testen](../../../.claude/rules/testing.md), [SEC-feiten](../.archive/51-sec-feiten/spec.md)
en de bestaande [bronkeuze](../.archive/59-bronkeuze-aandelen-en-valuta/spec.md).

## Resultaat

- Geef normalisatie via de bestaande interfaces de lokale revisiekandidaten per notering
  en dataset. Schrap de financiële voorselectie via `last_import` in Application en SQL.
  Lees gericht de opgeslagen feiten en afleidingen van de gekozen revisie.
- Behoud de huidige keuze. Neem per dataset de laatste geslaagde levering op ophaaltijd,
  bij gelijke tijd op registratietijd. Haal de bedrijfsidentificatie (CIK) uit de gekozen
  fundamentals. Gebruik de gekozen SEC-levering alleen bij overeenkomende CIK en aanwezige
  feiten. Zonder passende gegevens blijft de lacune zichtbaar. Haal geen oudere SEC-feiten
  terug om die te vullen.
- Laat bedrijfscontext, boekjaren, rekenvaluta, jaar- en kwartaalfeiten, documentbehoefte,
  hernormalisatie en snapshot dezelfde keuze volgen waar zij deze revisies gebruiken.
  Application regelt aanlevering en transacties. De laatste importpoging mag zichtbaar
  blijven, ook als zij mislukt en de financiële grondslag gelijk blijft.

## Meetbare acceptatie

- Draai `sh scripts/check.sh main` en de door `sh scripts/verify-select.sh main` geselecteerde tests.
- Breid de [SEC-proeven](../../../backend/tests/test_sec_feiten_integration.py) uit met
  concurrerende revisies, gelijke ophaaltijden en een mislukte herimport. Vergelijk met
  de nulmeting exact de leverings-ID’s, versies, perioden, bedragen, valuta en herkomst.
  Toon dat een nieuwere geslaagde SEC-levering met afwijkende CIK de oudere passende
  levering niet laat meetellen. Het eerdere snapshot blijft ongewijzigd.
- Laat uitsluitend in een proef normalisatie een andere beschikbare revisie kiezen.
  Toon via dezelfde opslag en Application dat de bijbehorende feiten en bedrijfsidentiteit
  samen veranderen, zonder bronverzoek of wijziging aan query of aanroep.

## Beoordeelbare acceptatie

Volg één jaarwaarde en één kwartaalwaarde vanaf de bewaarde leveringen. Alleen de
publieke normalisatie-API verklaart welke revisies afvallen en welke feiten meetellen.

## Beschermde invarianten

Behoud bronvolgorde, publicatiegrenzen op de peildatum, nul versus ontbrekend,
aandelen- en valutaselectie, rekenmethoden en historische analyses. Geen nieuwe
controlelaag of tweede opslagroute.

## Acceptatietest eigenaar

Erwin opent een dossier met meerdere imports en vergelijkt de bronverwijzingen van een
eerder en een later snapshot. Hij herkent de gebruikte jaar- en kwartaalwaarden en ziet
dat een mislukte import de laatst bruikbare gegevens intact laat.
