---
name: toets-principes
description: Toets een wijziging, spec, looprun, module of skill aan de principes in CLAUDE.md en noem wat weg kan
---

# Toets principes

Laat snel zien of iets de [principes](../../CLAUDE.md#principes) volgt, en wat weg kan.
Alleen lezen: geen herstel, geen commit, geen tests.

## Invoer

`doel`: een branch, commit of diff (standaard: deze branch tegen `main`), een spec of
bugfixrapport, een looprun (het runspoor in het verslag), een module onder `backend/src/aimm/` of een
skill met zijn command en indexregel.

## Werkwijze

1. **Kijken.** Lees het doel en alleen de code of tekst die het raakt.
2. **Oordeel per principe**, met vindplaats als bewijs; zonder bewijs is het oordeel onbekend:
   - **Prime directive.** Is de oplossing permanent, generiek (elk EU- en VS-aandeel) en robuust
     (een vaste regel in de data, geen hint aan het model)? Welk oordeel verandert het, bij welke
     aandelen, en wat blijft bewust liggen en waarom?
   - **Bewezen methoden.** Volgt elke berekening een methode met bron, op herleidbare data?
   - **Vijf stappen.** Blijft elke stap los uit te voeren op opgeslagen data? Haalt een analyse of
     rapport iets live op, of wacht een stap op een andere?
   - **Modules en interfaces.** Eén taak per module. Hangt iets af van de binnenkant of de adapter
     van een andere module in plaats van haar publieke API of interface?
   - **KISS, YAGNI, DRY.** Een mechanisme, route, instelling of eis zonder concrete noodzaak?
     Dezelfde logica op twee plekken?
   - **Geen knellende poorten.** Een weigering, verplichte bevestiging, status of regel waar een
     melding volstaat?
   - **Kijken, denken, doen.** Begon het werk bij wat er al is en de kleinste stap, of bij uitbreiding?
   - **Bij een skill: het juiste moment.** Brengen `description` en indexregel de skill binnen wanneer
     hij past, en laten ze hem liggen wanneer een andere skill beter past?
3. **Wat kan weg.** Per schending de kleinste verwijdering of versimpeling.

## Uitvoer

Een tabel met principe, oordeel (volgt, schendt of onbekend) en bewijs. Daaronder **Wat kan weg**,
het grootste effect eerst. Niets gevonden is een geldige uitkomst.
