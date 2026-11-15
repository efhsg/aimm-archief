# Rapportage-identiteit ook vinden op ISIN

**Doel:** het zoeken naar de rapportage-identiteit vindt een onderneming die GLEIF aan de ISIN van
het aandeel koppelt, ongeacht hoe de naam is geschreven. **Aanleiding:** bij "Ahold tot een
snapshot" gaf zoeken op "Koninklijke Ahold Delhaize NV" geen treffer. GLEIF eist in de
naamzoekvraag elk woord en kent de naam als "Koninklijke Ahold Delhaize N.V.". De zoekvraag op
ISIN (`NL0011794037`) vond de juiste LEI (`724500C9GNBV20UYRX36`) wel, maar
`EsefSource.find_identity` gebruikt dat antwoord alleen om kandidaten van de naamzoekvraag te
markeren (`backend/src/aimm/evidence/adapters/esef.py:61-87`). Dat raakt elk aandeel waarvan de
naam in AIMM afwijkt van de juridische naam bij GLEIF.
**Sluit:** geen acceptatie-ID.
**Status:** opgesteld op 15 november 2026; na de specreview
(`artifacts/spec-review/identiteit-op-isin/review_1/`, ISIN-01 tot en met ISIN-03) herzien en dezelfde dag door Erwin goedgekeurd, met de
aanbevelingen bij de keuzes.
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes (goedgekeurd)

1. **De treffers op ISIN worden ook kandidaten.** `find_identity` neemt de records van de
   zoekvraag op ISIN op als kandidaat, naast die van de naamzoekvraag, één keer per LEI. Er komt
   geen GLEIF-zoekvraag bij; de bestaande rangschikking en voorselectie in `find_reporting_identity`
   blijven gelden. Alternatief: de naam normaliseren (rechtsvormen als "NV" of "N.V." weglaten);
   dat helpt ook zonder ISIN-koppeling, maar hangt af van een lijst rechtsvormen per land en van
   het zoekgedrag van GLEIF. Aanbeveling: treffers op ISIN; normaliseren alleen bij een concreet
   aandeel zonder ISIN-koppeling.
2. **De live-proef staat in `scripts/verify-esef-live.sh`.** Dat script spreekt GLEIF niet aan
   en importeert alleen; er komt één stap bij met `aimm identiteit zoek` op de naam uit de
   aanleiding. GLEIF is openbaar en zonder sleutel. Alternatief: een nieuw
   `verify-identity-live.sh`, met een eigen wegwerpproject voor één CLI-aanroep. Aanbeveling:
   het bestaande script.

## Resultaat

- `EsefSource.find_identity` levert elke LEI uit de zoekvraag op naam en uit de zoekvraag op
  ISIN als kandidaat, met `isin_linked` voor de LEI's uit de zoekvraag op ISIN. De controle op
  rapportages in het register (`_registered`) geldt voor alle kandidaten.
- Er komt geen GLEIF-zoekvraag bij. Heeft alleen de zoekvraag op ISIN een treffer, dan volgt
  daarna de bestaande registervraag, zoals nu bij treffers op naam. De docstring van de adapter
  beschrijft de nieuwe werking.
- `scripts/verify-esef-live.sh` zoekt na de bestaande stappen met
  `aimm identiteit zoek "Koninklijke Ahold Delhaize NV" --isin NL0011794037` en verwacht
  `724500C9GNBV20UYRX36` als voorgeselecteerde kandidaat.

## Meetbare acceptatie

1. Met een nep-GLEIF zonder treffers op naam en met één treffer op ISIN, die rapportages heeft,
   is die treffer de enige kandidaat, met beide controles, en voorgeselecteerd. Er is geen melding.
2. Levert de naam A en B, de ISIN B en C, en kent het register B en C, dan zijn de kandidaten
   precies A, B en C, elk één keer. Alleen B en C hebben `isin_linked` en rapportages; er is
   niets voorgeselecteerd en de melding is "Meer dan één kandidaat heeft beide controles; kies
   zelf."
3. Zonder treffers op naam en op ISIN blijft de melding "Geen treffer bij het register; probeer
   een andere naam." en is niets voorgeselecteerd.

## Beoordeelbare acceptatie

- Geen.

## Beschermde invarianten

- Zoeken slaat niets op; alleen de bevestiging door de gebruiker zet een identifier.
- Een kandidaat heeft `isin_linked` alleen als GLEIF zijn LEI aan de ISIN van het aandeel koppelt.
- Geen nieuwe dependency, geen migratie, geen wijziging van de API of de frontend.

## Acceptatietest eigenaar

1. Draai `sh scripts/verify-esef-live.sh` op de branchcode. Verwacht: exit 0, en in het log onder
   de nieuwe stap een regel die begint met `* esef 724500C9GNBV20UYRX36`.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- De naam normaliseren of rechtsvormen weglaten (keuze 1).
- De rapportage-identiteit automatisch bevestigen; bevestigen blijft een handeling van Erwin.
