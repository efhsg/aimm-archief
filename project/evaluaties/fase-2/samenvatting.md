# Evaluatie fase 2 — Samenvatting

Samenvatting van de [evaluatie van fase 2](../../opdrachten/evaluatie-fase-2.md), 13 november 2026,
Claude Code (Anthropic, Claude Opus 5.5).

**Getoetste versie:** `main` op `1a1c684` voor alle drie onderdelen; de code is gelijk aan
`origin/main` (`12ac8f9`) en aan `aimm-dev` (`bfa31ff`), het verschil is alleen Markdown.
**Deelverslagen:** [functionaliteit](functionaliteit.md), [UX/UI](ux-ui.md), [code](code.md).
Geen tests of verify-scripts gedraaid; `aimm-dev` alleen lezend bekeken.

## Conclusies per onderdeel

**Functionaliteit.** Fase 2 levert wat het plan vraagt: Erwin maakt op `aimm-dev` zelf een echt
aandeel aan, met notities, documenten, zoeken, geïmporteerde bedrijfsdata en herkomst. Alleen
kwartaalperioden en de herbouw van de zoektekst vragen nog de CLI. Voor dagelijks gebruik
ontbreken een zichtbare koers en een korte weg van import naar kerncijfers. Een deel van de
omvang komt uit werk zonder directe behoefte: koers-, dividend- en splitsingsreeksen die nergens
zichtbaar zijn, documenten vanaf een URL, en een bevestigingsmodel met drie bronnen.

**UX/UI.** De huisstijl is consistent en rustig, in licht en donker. Het zwakke punt is
taakgerichtheid: geen enkel aandeel op `aimm-dev` heeft een kalender of snapshot, en het dossier
wijst die eerste stap niet aan ("Niets vraagt nu een handeling", `bruikbaar 0 / 0`). Bedrijfsdata
toont ruwe, deels tegenstrijdige uitkomsten. Beheer loopt op 375 px horizontaal over; de lezer is
op 1280 px te smal voor een jaarverslag. Schrijvende stromen zijn niet in de browser gezien.

**Code.** De modulegrenzen houden en Securities, Backups en Equity Intelligence zijn klein.
Onderhoud zit in `application/http.py` (2.238 regels, 26 keer dezelfde foutvertaling) en
`evidence/api.py` (2.064 regels, vijf deelgebieden), in een importantwoord waaruit de frontend
de uitkomst moet afleiden (CQ-04), en in de release- en deploytooling, die het vaakst wordt
hersteld en bij elke fout groeit.

## Samenhang

Drie onderdelen wijzen op hetzelfde gat: na de import komt Erwin niet vanzelf bij kerncijfers.
Functionaliteit F2 (vier handelingen, label zelf typen), UX B5, B6, B8 en B11a (geen eerste stap,
oorzaak achter gevolg, ruwe uitkomst, label niet voorgevuld) en code CQ-04 en CQ-06 (uitkomst
afgeleid in de UI, dubbel request) vormen samen één kleine opdracht. Opdracht 8 (Ahold door de
hele keten) heeft een snapshot van Ahold nodig; dat gat zit dus op het kritieke pad van fase 3.

## Voorstellen, geordend

| # | Voorstel | Aanleiding | Soort | Vóór opdracht 5? |
|---|---|---|---|---|
| 1 | **Van import naar kerncijfers:** ontbrekende kalender als Te doen-punt met link; oorzaak vóór gevolg (geblokkeerde dataset); boekjaarlabel voorvullen uit de ESEF-periode; uitkomst per import uit de API in plaats van afgeleid, in lokale tijd en Nederlandse termen; één request voor bedrijfsdata. Acceptatie: Erwin brengt Ahold op `aimm-dev` zelf tot een snapshot met kerncijfers | Functionaliteit F2; UX B5, B6, B8, B8a, B11a; code CQ-04, CQ-06 | opdracht | ja |
| 2 | `position: relative` op `.table-box` en alle tabellen op 375 px nalopen | UX B12 | todo-regel | nee, wel snel |
| 3 | Back-up: per bestand tonen of het herstelbaar is (schemaversie), kiezen of een kopie buiten de host nodig is, en de bewaarregel vastleggen | Functionaliteit F3; UX B13 | besluit, daarna todo-regel | nee; vóór analyses in fase 3 blijvende waarde krijgen |
| 4 | Twee KISS-besluiten: geen nieuwe dataset of bron zonder berekening die hem nodig heeft; geen nieuwe controle in release of deploy zonder concrete fout op `main` | Functionaliteit "gebouwd zonder behoefte"; code CQ-10 | besluit | bij opdracht 5 |
| 5 | Laatste slotkoers met peildatum in het dossieroverzicht, uit lokale `eod`-data | Functionaliteit F1 | todo-regel | nee; vóór opdracht 8 |
| 6 | Application opschonen: eerst één exception handler voor `SecurityNotFoundError` (CQ-02), daarna `http.py` splitsen per domein met gelijke OpenAPI (CQ-01) | Code CQ-01, CQ-02 | opdracht | nee; vóór fase 3 nieuwe routes toevoegt (opdracht 6–7) |
| 7 | Evidence-ronde: CQ-08 (code alleen voor tests), CQ-09 (twee schrijfpaden voor de kalender, te verifiëren), EVI-2026-02 tot en met -04; splitsen van `evidence/api.py` per deelgebied als eigen opdracht (CQ-03) | Code CQ-03, CQ-08, CQ-09; moduleverslag Evidence | refactorloop / opdracht | nee |
| 8 | Volledige ronde Equity Intelligence na het afgaan van de trigger van EI-2026-02 | Afsluiting fase 2, scan 2 | todo-regel | nee |
| 9 | Lezer breder met eigen scroll; sectienavigatie op een telefoon één rij of niet vast | UX B9, B4 | todo-regel | nee |
| 10 | Verzamelregel kleine teksten en afwerking (ontgrendeltekst, menunaam, mono-label, actief menu, dubbele knoppen, UUID's naar Details) | UX B1–B3, B4a, B7, B11 | todo-regel | nee |
| 11 | Todo-regels met trigger: notering toevoegen (eerste aandeel dat er een mist), zoeken over dossiers (vijfde dossier), kwartalen in de browser (eerste opdracht die ze nodig heeft), parsers naar de helpers (volgende wijziging) | Functionaliteit F4–F6; code CQ-07 | todo-regel | nee |
| 12 | Geen formatter voor de frontend; de uitkomstlogica van `company-data.tsx` wordt in voorstel 1 een pure functie. Prettier alleen als dichte code terugkomt | Code CQ-05 | besluit | nee |

Geen actie: CQ-11 (herhaald laadpatroon, pas bij meerdere nieuwe schermen) en de open punten die
al in de todo staan (extractie blijft na procesuitval op `bezig`, spreker per passage).

## Beperkingen

- Schrijvende stromen, gevulde snapshots en Bevestiging met keuzes zijn niet in de browser gezien;
  UX beoordeelde ze uit code en eerdere verslagen.
- CQ-09 is niet geverifieerd tegen de specs; het voorstel is een vergelijking, geen herstel.
- Testkwaliteit, migraties en de inhoudelijke juistheid van normalisatie en volledigheid zijn niet
  beoordeeld.
- Screenshots staan in `artifacts/evaluatie-fase-2/`, buiten Git.

## Besluit Erwin

Op 15 november 2026, na het redesign van de schermen, met de aanbevelingen.

| # | Besluit | Vastgelegd in |
|---|---|---|
| 1 | Uitgevoerd in het [redesign](../../opdrachten/redesign-ui.md) (opdracht 1, C1, C3). Het restant blijft: Erwin brengt Ahold op `aimm-dev` zelf tot een snapshot met kerncijfers; op 15 november had geen aandeel een snapshot | [todo](../../aimm_todo.md), vóór opdracht 5 |
| 2 | Uitgevoerd in redesign A | — |
| 3 | Uitstellen tot vóór de eerste analyse in fase 3 met blijvende waarde; dan ook kiezen voor een kopie buiten de host | todo, Nice-to-have |
| 4 | Aangenomen | [MVP → Lokale bedrijfsdata](../../aimm_mvp.md#lokale-bedrijfsdata-als-analysebron), [workflow.md → Samenwerking](../../../.claude/rules/workflow.md#samenwerking) |
| 5 | Uitgevoerd in redesign D en D-nazorg | — |
| 6 | Opdracht vóór opdracht 6, samen met 7 als blok "Opschonen vóór fase 3" | todo, vóór opdracht 6 |
| 7 | Refactorloop na opdracht 5, vóór opdracht 6, in hetzelfde blok als 6 | todo, vóór opdracht 6 |
| 8 | Todo-regel; trigger: EI-2026-02 gaat af | todo, Nice-to-have |
| 9 | Uitgevoerd in redesign C2 en B1 | — |
| 10 | Uitgevoerd in redesign A en C1 | — |
| 11 | Vier todo-regels met de triggers uit het voorstel | todo, Nice-to-have |
| 12 | Aangenomen: geen formatter. Het deel over een pure functie vervalt; C1 leest de actualiteit uit de API | — |
