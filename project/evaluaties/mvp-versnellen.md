# Voorstel — het MVP versnellen

Opgesteld op 22 november 2026 door Claude Code (Claude Opus 5.5), op verzoek van Erwin:
"Het MVP duurt veel te lang." Getoetste versie: `main` op `bc80eeb`. Alleen Git, de
[todo](../aimm_todo.md), het [MVP](../aimm_mvp.md) en het [plan van aanpak](../aimm_plan_van_aanpak.md)
gelezen; geen tests.

## Waar de tijd zit

- **Bouwen is snel.** Opdracht 5 tot en met 8 (contract, rekenkern, runopslag, Ahold door de
  keten) zijn op 21 en 22 november gereleased.
- **Werk buiten het plan.** De todo telt 36 opdrachten "buiten de nummering" tegenover 8
  afgeronde genummerde. Na de acceptatie van fase 2 (13 november) ging een week naar het
  compleet maken van Ahold-gegevens.
- **Herstelrondes.** Minstens 20 lusruns hadden 2 tot 8 herstelrondes; minstens 4 kwamen door een
  fout in de spec. Spec 09 kostte op 22 november zes reviewrondes en 28 bevindingen.
- **Resterende scope.** Na opdracht 9 staan er 11 opdrachten open in drie fasen: import en
  worker (fase 4), AI-chat met twee providers (fase 5), en dashboard, export, beslissingen,
  forecasts en een Micron-dossier met SEC-XBRL (fase 6).

## Voorstel: het MVP is de centrale vraag voor één aandeel

Het MVP is af als Erwin voor één aandeel de cyclus uit [MVP §1](../aimm_mvp.md#1-doel) in de app
doorloopt: dossier, analyse met vier scenario's, varianten, een beslissing vastleggen en later
herbeoordelen. Fase 1–3 leveren het grootste deel; er ontbreken een scherm en de beslissing.
Chat, extra databronnen, een tweede aandeel en forecastevaluatie gaan naar "Na de MVP".

| Opdracht | Voorstel | Reden |
|---|---|---|
| 9 Verkoop en omslagpunten | houden | spec gereed |
| Back-up vóór blijvende analyse | houden, klein | runs krijgen blijvende waarde |
| Ahold-analyse met de besluiten | houden | gebruik, geen bouw |
| Opschonen (CQ-01–03, EVI-02–04) | na de MVP | refactor zonder gebruikerswaarde; alleen bij concrete hinder |
| 10 Import aanvullen | na de MVP | ontbrekende invoer gaat als analistinvoer met reden in het aannamebestand |
| 11 Worker | na de MVP | één gebruiker; `BackgroundTasks` volstaat |
| 12 Conflict met correctie | na de MVP | randgeval zonder huidige behoefte |
| 13 SEC-XBRL voor Micron | na de MVP | Micron valt buiten het MVP |
| 14–17 AI-chat (Codex, Claude) | na de MVP | analyse met AI gebeurt nu in Claude Code; de centrale vraag vraagt geen chat in de app |
| 18 Scenario's, dashboard, export | inkorten tot **analysescherm** | run en varianten in de browser tonen en vergelijken; export, PDF en dashboard later |
| 19 Beslissingen, revisies, forecasts | inkorten tot **beslissen en herbeoordelen** | beslissing met reden aan een run koppelen; nieuwe run naast de oude; forecastevaluatie later |
| 20 MVP-criteria en herstel | houden, met Ahold en fictieve gevallen | geen Micron |

Daarmee blijven na opdracht 9 vier bouwopdrachten over (back-up, analysescherm, beslissen en
herbeoordelen, afsluiting) in plaats van twaalf. De volgorde: 9, back-up, Ahold-analyse,
analysescherm, beslissen en herbeoordelen, afsluiting.

## Werkwijze

1. **Alleen bouwen wat de centrale vraag blokkeert.** Een ontbrekend gegeven wordt
   analistinvoer met reden en bron, geschreven door een agent, niet door Erwin. Een
   automatische bron volgt pas bij een tweede aandeel of een herhaald tekort.
2. **Eén specreview.** Alleen Hoog en Midden blokkeren; Laag gaat mee naar de bouw. Een spec
   noemt geen eigen narekening als eis en past op één pagina.
3. **Compacte voortgang.** Eén regel per todo-item met een link naar het verslag; afgeronde
   fasen naar het archief.

## Besluiten voor Erwin

Op 22 november nam Erwin alle zes adviezen aan, met de opdracht de geschrapte
functionaliteit te parkeren in een aparte spec: [Na de MVP](../aimm_na_mvp.md).

| # | Besluit | Advies | Besluit Erwin |
|---|---|---|---|
| 1 | Fase 4 en 5 (opdracht 10–17) naar "Na de MVP" | ja | aangenomen |
| 2 | Micron en SEC-XBRL uit het MVP; F6.4 met Ahold en fictieve gevallen | ja | aangenomen |
| 3 | Opdracht 18 en 19 inkorten zoals hierboven | ja | aangenomen |
| 4 | "Opschonen" naar na de MVP | ja | aangenomen |
| 5 | F3.1: de LLM-beoordeling plus Erwins besluiten volstaan voor het MVP; de menselijke beoordeling volgt na de MVP | ja, met de beperking zichtbaar in de afsluiting | aangenomen |
| 6 | Werkwijze 1–3 vastleggen in `.claude/rules` en PromptTemplate 293 | ja | aangenomen |

## Na een besluit

Bij aanname past een agent op `main` aan: MVP §2, §8 en §9 (chat, forecast, rapport en
profielen naar later), het faseoverzicht en fase 4–6 van het plan van aanpak, en de todo
(opdracht 10–17 naar "Na de MVP", 18–20 herschreven). Besluit 6 gaat in één zin per regel in
`workflow.md` en, via PromptManager, in template 293.
