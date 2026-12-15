# Evidence bewaart de voorbereide gegevens

**Doel** — Een snapshot zelfstandig vastleggen uit de opgeslagen selectie voor de peildatum.

**Vereiste kwaliteit** — [Architectuur en principes](../../../CLAUDE.md), [testen](../../../.claude/rules/testing.md).
Derde lus, na [09](../.archive/09-normalisatie-module/spec.md).

## Resultaat

- Ruim na 09 resterende toegang tot hernormalisatie en financiële afleiding in het snapshotpad op.
  Laat `Evidence.make_snapshot` de voorbereide waarden en bijbehorende herkomst vastleggen.
  Bij ontbrekende invoer blijven lacunes zichtbaar. Een andere peildatum of versie mag nooit
  stilzwijgend als vervanging dienen.
- Deel de volgorde voor de gebruikersactie in HTTP en CLI via application. Alleen daar kan
  vooraf actualisatie en normalisatie plaatsvinden. De losse opslagactie gebruikt uitsluitend
  lokale invoer en heeft geen toegang tot ruwe payloads nodig.
- Bewaar voor analyse de gekozen jaarultimo’s, koersreeks, kalender, documentrevisies en
  geciteerde context via vaste verwijzingen waar mogelijk. Een actuele vindplaats blijft
  bruikbaar voor navigatie zonder het historische bewijs te wijzigen.
- Verwijder de callback via `_evidence_listings` naar Securities. Geef de gekozen noteringen
  expliciet mee. Beperk de bestaande opslaginterface tot het resterende lees- en schrijfwerk.
  De eigenaar ziet het bestaande snapshot terug bij gelijke inhoud.

## Meetbare acceptatie

- Draai `sh scripts/check.sh main` en de door `sh scripts/verify-select.sh main` geselecteerde tests.
- Maak in de bestaande snapshotproef tweemaal een snapshot uit dezelfde selectie zonder
  bronadapter, normalisator of ruwe payloads. Verwacht dezelfde ID en inhoud.
- Herimporteer gewijzigde gegevens en lees een document opnieuw uit. Controleer dat waarden,
  revisies en citaten van het eerdere snapshot ongewijzigd blijven.

## Beoordeelbare acceptatie

De publieke API van Evidence verricht opslag en ontsluiting. Er is geen tweede route via
facades. Alleen de samengestelde gebruikersactie kan voorgaande stappen starten.

## Beschermde invarianten

Behoud transacties, historische snapshots, bronidentiteit, verwijdergedrag, HTTP en CLI.

## Acceptatietest eigenaar

Erwin opent een eerder en een later snapshot van Ahold en ziet per peildatum de eigen waarden en bronnen.
