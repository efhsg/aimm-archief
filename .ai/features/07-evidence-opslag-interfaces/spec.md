# Evidence bewaart de voorbereide gegevens

**Status:** accepted

**Doel** — Een snapshot zelfstandig vastleggen uit de opgeslagen selectie voor de peildatum.

**Vereiste kwaliteit** — [Architectuur en principes](../../../CLAUDE.md), [testen](../../../.claude/rules/testing.md).
Na [09](../.archive/09-normalisatie-module/spec.md), inclusief de drie open bevindingen van
[review 9612 in lus 563](http://localhost:8503/template-chain-run/detail?id=563&p=36).

## Resultaat

- **Bronkeuze (R1-F3).** Laat `application` de gegevens aanleveren. Alleen `normalization`
  bepaalt welke documentwaarnemingen meetellen, welke SEC-levering bij de onderneming hoort
  en welke ESEF-rapportages binnen het jaarbereik vallen. Verwijder die keuzes uit `application`.
- **Herkomst (R1-F2).** De opgeslagen selectie vermeldt in `delivery_ids` alle gebruikte
  leveringen, ook oudere kwartaalstanden die de maximale ouderdom van de aandelenstand bepalen.
- **Opslag (R1-F4).** Gebruik `selection` en `freeze_selection` om de opgeslagen selectie
  zelfstandig vast te leggen. Bij gelijke inhoud krijgt de eigenaar hetzelfde snapshot terug,
  ook als vóór migratie 0054 het veld voor jaarultimokoersen ontbrak en het nu leeg is.
  Ontbrekende gegevens blijven zichtbaar. Behoud de gekozen peildatum en versie.
- Deel de volgorde voor de gebruikersactie in HTTP en CLI via application. Alleen daar kan
  vooraf actualisatie en normalisatie plaatsvinden. De losse opslagactie gebruikt uitsluitend
  lokale invoer, zonder ruwe payloads, hernormalisatie of financiële afleiding.
- Bewaar voor analyse de gekozen jaarultimo’s, koersreeks, kalender, documentrevisies en
  geciteerde context via vaste verwijzingen waar mogelijk. Een actuele vindplaats blijft
  bruikbaar voor navigatie zonder het historische bewijs te wijzigen.
- Verwijder de callback via `_evidence_listings` naar Securities. Geef de gekozen noteringen
  expliciet mee. Beperk de bestaande opslaginterface tot het resterende lees- en schrijfwerk.

## Meetbare acceptatie

- Draai `sh scripts/check.sh main` en de door `sh scripts/verify-select.sh main` geselecteerde tests.
- Geef de publieke normalisatie-API ongefilterde kandidaten voor een gewijzigd documenttype,
  een afwijkende SEC-identiteit en een ESEF-rapport buiten het jaarbereik. Toon dat de
  bestaande bronregels zonder hulp van `application` de juiste kandidaten uitsluiten.
- Gebruik met actuele splitsingsgegevens de drie nieuwste kwartaalstanden uit drie afzonderlijke
  leveringen. Lees de selectie terug en toon dat alle drie de levering-ID’s aanwezig zijn.
- Tweemaal vastleggen na teruglezen zonder bronadapter of normalisator behoudt ID en inhoud,
  ook bij een gelijk snapshot van vóór 0054 zonder jaarultimokoersen.
- Verschillen normalisatieversies van één levering alleen in een tussenliggende koers
  of jaarultimokoers, dan krijgt elke selectie een eigen snapshot met haar reeks.
- Na gewijzigde herimport en documentherlezing behoudt het snapshot waarden, revisies en citaten.

## Beoordeelbare acceptatie

Evidence biedt één publieke API voor opslag en ontsluiting. De bronkeuze is vervangbaar
zonder wijzigingen in `application` of Evidence.

## Beschermde invarianten

Behoud transacties, historische snapshots, bronidentiteit, verwijdergedrag, HTTP en CLI.

## Acceptatietest eigenaar

Erwin opent een eerder en een later snapshot van Ahold en ziet per peildatum de eigen waarden en bronnen.
