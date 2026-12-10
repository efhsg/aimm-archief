# Opdracht — Evaluatie fase 2

**Sluit:** geen acceptatie-ID; terugblik na de [afsluiting van fase 2](../aimm_implementation_report_phase2.md#afsluiting-fase-2).
Staat in de [todo](../aimm_todo.md) vóór opdracht 5.
**Status:** opgesteld op 13 november 2026, na het besluit van Erwin om fase 2 te accepteren
en eerst te evalueren.
**Cyclus:** documentatie op `main`, zonder worktree; de evaluatie wijzigt geen code
([workflow](../../.claude/rules/workflow.md#branches-en-worktrees)).
**Bronnen:** [MVP §2 en §3](../aimm_mvp.md#2-wat-de-gebruiker-kan),
[plan van aanpak §5](../aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import),
de afgevinkte opdrachten van fase 2 in de todo en hun verslagen, de
[moduleverslagen](../onderhoud/), de [UI-spec](../../.ai/features/.archive/ui-huisstijl/spec.md)
met het canvas "AIMM schermen", de [codestandaard](../../.claude/rules/coding-standards.md),
[ARCHITECTURE.md](../../ARCHITECTURE.md) en het ontwerp van de
[refactorloop](../../.ai/features/.archive/99-refactor-loop/spec.md).

## Doel

Erwin weet na fase 2 wat er is gebouwd, wat hij er als belegger mee kan, waar de schermen
tekortschieten en welke code onderhoud vraagt. De uitkomst is een korte, geordende lijst
voorstellen waaruit hij kiest wat vóór of tijdens fase 3 gebeurt.

## Onderdelen

De drie onderdelen zijn onafhankelijk en mogen tegelijk lopen, elk in een eigen sessie die
alleen het eigen bestand schrijft. Leg vooraf de getoetste versie vast: `git rev-parse HEAD`
op `main`, gelijk aan `origin/main`. Alle onderdelen gebruiken dezelfde versie.

1. **Functionaliteit en gebruikersbehoeften.** Zet op een rij wat fase 2 heeft opgeleverd,
   per gebruikersbehoefte uit MVP §2 en het doel van fase 2: aandeel selecteren, dossier met
   notities en documenten, zoeken, lokale bedrijfsdata met herkomst, bevestiging, keuze en
   snapshot, back-up. Geef per behoefte aan of Erwin haar op `aimm-dev` zelf kan gebruiken,
   alleen via de CLI, of nog niet; en wat ontbreekt voor dagelijks gebruik. Noem ook wat is
   gebouwd zonder directe behoefte uit MVP of plan.
2. **UX/UI van de schermen.** Loop elk scherm na: ontgrendelen, aandelenlijst, nieuw aandeel,
   dossieroverzicht, notities, documenten en lezer, bedrijfsdata en import, bevestiging en
   kalender, snapshots, back-ups. Beoordeel taakgerichtheid, begrijpelijke teksten en
   foutmeldingen, consistentie met het canvas en de huisstijl, en weergave op 1280 en
   375 px, licht en donker. Bekijk `aimm-dev` alleen lezend: navigeren, openen, zoeken en
   lezen; geen handeling die schrijft (opslaan, importeren, bevestigen, back-up, herstel).
   Beoordeel schrijvende stromen in een acceptatieomgeving van een eigen worktree
   (`.promptmanager/acceptance-start.sh`) of uit de screenshots van eerdere proeven.
   Leg per bevinding een screenshot vast onder `artifacts/evaluatie-fase-2/`.
3. **Codekwaliteit en refactoring.** Beoordeel per module (`securities`, `evidence`,
   `backups`, `equity_intelligence`) en voor de applicatielaag (`application/http.py`,
   `use_cases.py`, `cli.py`), de frontendcomponenten en `scripts/` de omvang, de grenzen,
   duplicatie, verouderde of ongebruikte code en de leesbaarheid tegen de codestandaard.
   Hergebruik de moduleverslagen; herhaal geen modulereview en draai geen controles. Neem de
   importknop mee (run 132, `b6b5cc3`), die na de scans van `733acf1` kwam. Wijs per
   kandidaat aan of hij past in de refactorloop (één module tegen haar spec) of een eigen
   opdracht vraagt.

Elke bevinding noemt de vindplaats (scherm, bestand of regel), wat er mis of goed is, het
gevolg voor Erwin en een voorstel. Geen code, todo of spec wijzigen; voorstellen blijven
voorstellen.

## Eindtoestand

- `project/evaluaties/fase-2/` bevat `functionaliteit.md`, `ux-ui.md` en `code.md`, elk met
  de getoetste versie, de beoordelaar (provider en model) en de bevindingen.
- `project/evaluaties/fase-2/samenvatting.md` geeft per onderdeel de belangrijkste
  conclusies en één geordende lijst voorstellen, met per voorstel: soort (todo-regel,
  opdracht, refactorloop, besluit), aanleiding en of het vóór opdracht 5 moet.
- Erwin heeft per voorstel besloten; zijn besluit staat in de samenvatting en de gekozen
  todo-regels of opdrachten staan in de todo. Daarna is deze opdracht afgevinkt.

## Buiten deze opdracht

- Code wijzigen, herstellen of refactoren; dat volgt uit de gekozen voorstellen.
- Nieuwe tests, verify-scripts of acceptatieproeven, en elke schrijvende handeling op
  `aimm-dev`.
- Fase 3 en het documentwerk van opdracht 5.
