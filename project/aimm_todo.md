# AIMM — Todo

**Datum:** 30 november 2026

**Status:** MVP afgerond: fase 1, 2, 3 en 6 geaccepteerd (fase 6 op 25 november). Sinds 22 november
is het MVP de centrale vraag voor één aandeel ([besluit](evaluaties/mvp-versnellen.md)); fase 4
en 5, Micron, forecastevaluatie, export en "Opschonen" staan in [Na de MVP](aimm_na_mvp.md).

**Volgende opdracht:** geen; het vervolg na de MVP staat in [Na de MVP](aimm_na_mvp.md) en hieronder, elk met zijn trigger.

**Stand op `main` (`512d525`, 30 november):** aimm-dev draait op `08e75a3` (bugfix
03-kasbrug-leasevereiste, `artifacts/release-20261130T110241Z.log`). Migratie 0030, catalogusversie 15,
ESEF-normalisatieversie 6, rekenversie 8, contractversie 3.0. Modules: Securities, Evidence,
Equity Intelligence, Backups en Analytics. Analyses en rapport staan in de CLI (`aimm analyse`) en in
tabblad Analyse van het dossier; een nieuwe analyse stelt de aanbeveling op als achtergrondbeurt
(run 244), handmatig via `aimm aanbeveling vastleggen`; beslissingen via het Analyse-formulier.
Wat sinds 25 november is gereleased, staat in het [archief](aimm_todo_archief.md#na-de-mvp--gereleased-25-tot-en-met-30-november).
Vastgesteld uit Git, code, verslagen en logs; geen tests of controles tegen `aimm-dev`.

Dit is de enige afvinkbare voortgangslijst: één regel per item met een link naar het verslag;
afvinken pas als resultaat en controle bewijs hebben. Het [plan van aanpak](aimm_plan_van_aanpak.md)
beheert fasen en acceptatie, de [werkwijze](../.claude/rules/workflow.md#ontwikkelcyclus) de
cyclus. Afgeronde fasen en de volledige tekst van oudere items staan in het
[archief](aimm_todo_archief.md).

## Fase 1 — Werkend fundament

- [x] Geaccepteerd; zie het [archief](aimm_todo_archief.md#fase-1--werkend-fundament) en het [verslag fase 1](aimm_implementation_report_phase1.md).

## Fase 2 — Aandelendossier en eerste data-import

- [x] Op 13 november door Erwin geaccepteerd; zie de [afsluiting](aimm_implementation_report_phase2.md#afsluiting-fase-2) en het [archief](aimm_todo_archief.md#fase-2--aandelendossier-en-eerste-data-import). Nog open: spreker per transcriptpassage (zie Nice-to-have).

## Fase 3 — Eerste financiële analyse

- [x] Op 24 november door Erwin geaccepteerd, met twee beperkingen: F3.1 zonder menselijke
  beoordeling (niet geverifieerd) en F3.6 deels (gegevenslijst na de MVP). Zie de
  [doorloop](evaluaties/fase-3-doorloop.md) en het [archief](aimm_todo_archief.md#fase-3--eerste-financiële-analyse-geaccepteerd-24-november).

## Fase 4 en 5 — geparkeerd

Opdracht 10–17 staan sinds 22 november in [Na de MVP](aimm_na_mvp.md#opdrachten-uit-de-todo).

## Fase 6 — Beslissen en herbeoordelen

- [x] Op 25 november door Erwin geaccepteerd, met één beperking: F3.1 zonder menselijke
  beoordeling (niet geverifieerd). Zie de [doorloop](evaluaties/fase-6-doorloop.md) en het
  [archief](aimm_todo_archief.md#fase-6--beslissen-en-herbeoordelen-geaccepteerd-25-november).

## Na de MVP

- [ ] **Basislijn uit de historie (28).** R1-F1/R1-F2: voorwaardelijke rente-instructie voor de gekozen runopening en gelijke redenen onderdrukken bij Alle posten in Analyse. Regressietests toegevoegd; actuele controles aan de server gelaten. [Bouwverslag](../.ai/features/.archive/28-basislijn-uit-historie/implementation/report.md) · [Herstelverslag](../.ai/features/.archive/28-basislijn-uit-historie/implementation/repair-r1.md)

- [ ] **Eerste analyse levert ook de rapportinvoer (26).** Kasbrugherstel en regressiedekking behouden; de gemelde PLR1714-vergelijking samengevoegd. Uitvoeringsbewijs van de server staat open. [Spec](../.ai/features/.archive/26-eerste-analyse-voor-het-rapport/spec.md) · [Bouwverslag](../.ai/features/.archive/26-eerste-analyse-voor-het-rapport/implementation/report.md)

- [x] Gereleased van 25 tot en met 30 november (runs 201–248, onder meer R1, R2-rapport, documentactualiteit, kasbrugtoets, gevoeligheidsraster, aanbevelingsopdracht en bugfixes 01–03): één regel per item in het [archief](aimm_todo_archief.md#na-de-mvp--gereleased-25-tot-en-met-30-november).

- [x] **Bugfix 04 — zoekbeurt voor de actualiteit.** De aanbevelingsopdracht zoekt alleen de perioden van de actualiteit en doet één extra zoekbeurt voor wat dan nog ontbreekt; nu mislukt ze en mist het rapport Kwaliteit, Kans, Risico en Volgmoment. [Rapport](../.ai/bugfix/.archive/04-zoekbeurt-actualiteit/report.md)

- [x] **Volgmoment uit kalender en run.** Volgmoment wordt M uit boekjaarkalender en run, ook zonder aanbeveling; de AI vraagt het niet meer. Gereviewd in speclus-run 250. [Spec](../.ai/features/.archive/volgmoment-model/spec.md) · [Bouwverslag](../.ai/features/.archive/volgmoment-model/implementation.md)

- [x] **Bugfix 05 — labels van tegenhouders.** Het verwijderblok bij Documenten toont begrip en peildatum in gewone tekst in plaats van sleutel en ISO-datum; de API levert velden in plaats van een label. [Rapport](../.ai/bugfix/.archive/05-tegenhouderlabels/report.md)

- [x] **Eerste broncontrole.** Elke analyse toont per bronwaarde de afstand tot een omslag en de zekerheid; de kleinste is de eerste broncontrole, in tabblad Analyse en op een rapportpagina. [Spec](../.ai/features/.archive/data-eisen-naar-gevoeligheid/spec.md); v9 gebouwd, [uitvoering](../.ai/features/.archive/data-eisen-naar-gevoeligheid/implementation/report.md).

- [ ] **Catalogus met geldigheid.** Elke informatiebehoefte van een analyse wordt een catalogusbegrip; marktwaarden zoals rente, ERP en indexrendement gelden per valuta en komen zo in elk snapshot. Vóór Eerste analyse opstellen. [Spec](../.ai/features/.archive/01-catalogus-met-geldigheid/spec.md) · Implementatie en uitvoeringsbewijs: [verslag](../.ai/features/.archive/01-catalogus-met-geldigheid/implementation/report.md). Review #4477 R1-F1 t/m R1-F6 en #4486 R2-F1 hersteld, evenals mypy #4484 en R3-F1 (scan vanuit snapshot met pagina en download); gerichte typecontroles, historische API-keten en browserproeven geslaagd. Brede servercontroles en eigenaaracceptatie open.
- [x] **Marktinvoer uit het snapshot.** `analyse_run` stelt een ontbrekende `markt` zelf samen uit het snapshot, met herleverde bèta. Gereleased in loop-run 273 (`69f6cd8`); daarna vereenvoudigd volgens `/toets-principes` (`a92f076`): alleen een ontbrekend begrip weigert, afwijkingen worden een opmerking. [Spec](../.ai/features/.archive/02a-marktinvoer-uit-snapshot/spec.md) · [Verslag](../.ai/features/.archive/02a-marktinvoer-uit-snapshot/implementation/report.md)
- [x] **Eerste analyse opstellen.** P2-F1 gebouwd: prompt en herstel tonen één gemotiveerd k_e-interval; replay van de oude promptvorm weigert vóór opslag, correctie geeft één run met vier gewogen scenario’s, bronredenen en terugberekende omslag-k_e. Dividendcontrole en financiële blokkades blijven behouden. 87 eenheidstests, twee omslagtests en 23 gerichte integratiegevallen geslaagd; na groene serverchecks en onafhankelijke Review PASS opnieuw live Ahold voor Erwin. [Spec](../.ai/features/.archive/02-eerste-analyse-opstellen/spec.md) · [Bouwverslag](../.ai/features/.archive/02-eerste-analyse-opstellen/implementation/report.md)
- [x] **Kalender weg (optie a).** Geen opgeslagen boekjaarkalender en geen bevestigingsstap meer: boekjaren komen uit de periodes van de ESEF-filings, EODHD koppelt binnen 7 dagen van het ESEF-jaareinde, kwartalen alleen ter plekke voor actualiteit, rapporten zoeken en volgmoment. Catalogusversie 17 zonder kwartalen; jaarsom, nulkwartalen en R3 vervallen; migratie 0036 verwijdert `evidence.fiscal_periods`. Gereleased op 1 december (`28a207f`); de afgeleide boekjaren van Ahold in aimm-dev zijn gelijk aan de zes oude.
- [ ] **Aanbevelingsopdracht zonder zoekpad.** De aanbevelingsopdracht zoekt bij niet-actuele documenten nog zelf; volgens de [snapshotregel](../.claude/rules/architecture.md) wordt dat de ontbrekende stap **Rapporten zoeken**. Na Eerste analyse opstellen. [Spec aanbevelingsopdracht](../.ai/features/.archive/aanbeveling-opdracht/spec.md#resultaat)

- [ ] **Overzicht rond kwaliteit en prijs.** Overzicht toont kwaliteit, prijs en persoonlijke beslissing elk in een eigen kaart, uit de nieuwste analyse en het snapshot; nu toont het vooral de stand van de gegevens. Na Eerste analyse opstellen. [Spec](../.ai/features/03-overzicht-kwaliteit-prijs/spec.md)

- [ ] **Broncontrole-opdracht.** Eén klik laat AIMM de eerste broncontrole uitvoeren; een tweede klik neemt het voorstel over als variant met nieuwe analyse. Na de eerste broncontrole. [Spec](../.ai/features/04-broncontrole-opdracht/spec.md)

- [ ] **Marktgegevens aanvullen.** Eerste analyse opstellen zoekt ontbrekende marktbegrippen eerst zelf op, haalt de bron op en legt ze vast. Gereleased 2 december (`d3b145f`), zonder review na R2 (akkoord Erwin); live in de acceptatieomgeving vijf waarden, belastingtarief 0,258. Open: eigenaaracceptatie op aimm-dev (Eerste analyse Ahold) en servercontroles op `fa6175b`–`a22d389`. Het halen verhuist naar Bedrijfsdata in 21. [Spec](../.ai/features/.archive/05-marktgegevens-aanvullen/spec.md) · [Verslag](aimm_implementation_report_phase2.md#marktgegevens-aanvullen-05)

### Lus lichter (2 december)

Eerst de lus, dan de productspecs hieronder. De PromptManager-specs staan in de PromptManager-repository.

- [ ] **PromptManager `01-loop-vrije-specvorm`.** De lus start op elke niet-lege spec; geen vaste koppen, geen escalatie zonder acceptatietestkop. Vóór 07.
- [ ] **07 Lichte opdracht.** Spec = doel, Resultaat, Acceptatie; specreview 293 alleen op aanvraag; de hook start alleen de omgeving, de live keten draait op aanvraag. [Spec](../.ai/features/07-lichte-opdracht/spec.md)
- [ ] **PromptManager `02-loop-proef-als-advies`.** De AI-acceptatiestap is de enige proef (besluit 2 december); haar afkeuring wordt advies bij het aanbod, geen verplichte herstelronde.
- [ ] **PromptManager `03-loop-een-review`.** Eén review per featurelus; na herstel direct naar controles en aanbod.
- [ ] **08 Verify-scripts snoeien.** Van 21 naar hooguit 8 plus de twee bibliotheken. [Spec](../.ai/features/08-verify-scripts-snoeien/spec.md)
- [x] **Bugfix — servercontroles snel en leesbaar.** Unittests in laag 1 parallel; een rode proef eindigt met haar reden. [Rapport](../.ai/bugfix/.archive/servercontroles-snel-en-leesbaar/report.md)
- [x] **PromptManager `loop-hergebruik-na-rode-controle`.** Groen bewijs uit een rode controleronde telt in de volgende ronde.
- [x] **PDF-teksttests die nooit draaiden weg; verslag fase 2 gearchiveerd.** Uit de monitor van run 299. [Verslag](aimm_implementation_report.md#merge-en-deploy-refactorpdftekst-tests-weg-3-december-2026)

### Vereenvoudiging (inventaris van poorten, 2 december)

Volgorde van boven naar beneden; 09 wacht op besluit D2, 12 op besluit D3. A1, A2 en A4 zijn klaar (A4: volledigheid
houdt niets tegen; het dode restje gaat mee in 09).

- [ ] **09 Bronvolgorde zonder keuzes (A3).** Vaste volgorde ESEF > document > EODHD, een conflict wordt een melding, keuzes en bevestigingsformulier weg. Wacht op D2. [Spec](../.ai/features/09-bronvolgorde-zonder-keuzes/spec.md)
- [ ] **10 Verwijderen zonder tegenhouders (A5).** Bevestigen en weg; intrekken, tegenhouders en telcontroles vervallen. [Spec](../.ai/features/10-verwijderen-zonder-tegenhouders/spec.md)
- [ ] **11 Valuta als gegeven (A6).** Dossiervaluta in plaats van vast EUR; valutaweigeringen worden meldingen. [Spec](../.ai/features/.archive/11-valuta-als-gegeven/spec.md)
- [ ] **12 Marktwaarde met URL (D3).** Een marktwaarde mag rusten op URL en reden. Wacht op D3; vervalt bij nee. [Spec](../.ai/features/12-marktwaarde-met-url/spec.md)
- [ ] **13–17 Evidence opsplitsen.** Smalle opslag-interfaces, `aimm.sources`, `aimm.normalization`, analyse uit Evidence, facades; elk een eigen branch. [13](../.ai/features/13-evidence-opslag-interfaces/spec.md) · [14](../.ai/features/14-bronnen-module/spec.md) · [15](../.ai/features/15-normalisatie-module/spec.md) · [16](../.ai/features/16-analyse-uit-evidence/spec.md) · [17](../.ai/features/17-evidence-facades/spec.md)
- [ ] **18 Eén route naar een analyse.** [Spec](../.ai/features/18-een-route-naar-analyse/spec.md)
- [ ] **19 Application dun.** Rapportschema naar `report`, multiples en koopstatus naar `analytics`. [Spec](../.ai/features/19-application-dun/spec.md)
- [ ] **20 Eén snapshotopzoeking.** [Spec](../.ai/features/20-een-snapshotopzoeking/spec.md)
- [ ] **21 Marktgegevens halen bij importeren.** Marktgegevens worden een zesde importrij in Bedrijfsdata; Eerste analyse leest alleen het snapshot (principe 1). Specreview 293 verwerkt. [Spec](../.ai/features/.archive/21-marktgegevens-bij-importeren/spec.md) · [Ontwerp](https://claude.ai/artifact/NsR4rRs7BJhkbZRE1n679c) · [Bouwverslag](../.ai/features/.archive/21-marktgegevens-bij-importeren/implementation/report.md)
- [ ] **23 Gerichte herstelbeurt bij Eerste analyse.** Gebouwd; R1-F1/R1-F2 en R2-F1 hersteld: getaltypen behouden, ontbrekend jaar en basisscenario per veldpad aanvullen; 32 betrokken tests en bestandscontroles geslaagd bij R2-F1. Acceptatievoorbereiding uit bouw #4841 behouden. Volledige `check.sh` en PostgreSQL-integratiesuite blijven bij de server. [Bouwverslag](../.ai/features/.archive/23-gerichte-herstelbeurt/implementation/report.md)
- [ ] **24 Analyse altijd bruikbaar.** Gebouwd: lacunes als toelichting in rekenversie 10, modelzoneredenen in de bestaande herstelbeurt en inkorten van rapporttekst. 87 betrokken tests en bestandscontroles geslaagd; Ahold-replay geeft VERKOPEN met rapport. [Bouwverslag](../.ai/features/.archive/24-analyse-altijd-bruikbaar/implementation/report.md)
- [ ] **25 Aanbeveling na de eerste analyse.** R1-F1/R1-F2 en de PDF-onderbouwing behouden. Nieuwe PDF-uitleestest volgt de bestaande omgevingsvoorwaarde: lokaal 8 rapporttests geslaagd en 7 overgeslagen zonder pdftotext; beide nieuwe PDF-gevallen daadwerkelijk geslaagd in de testimage. Strikte typen: 97 bronbestanden zonder fouten. [Bouwverslag](../.ai/features/.archive/25-aanbeveling-na-eerste-analyse/implementation/report.md)
- [ ] **27 Rapport zonder placeholders.** Gebouwd: gewone ontbreekredenen, krimpende lege vakken, volledige voorbehouden en passende kolomkoppen; vaste Ahold-proef bij `tekstruimte`. [Bouwverslag](../.ai/features/.archive/27-rapport-zonder-placeholders/implementation/report.md)
- [ ] **28 Basislijn uit de historie.** AIMM leidt afschrijvings-, werkkapitaal-, belasting- en rentevoeten uit het laatste boekjaar af; de agent wijkt alleen met reden af. Versmald na specreview 293; vervangt geparkeerde 22. [Spec](../.ai/features/.archive/28-basislijn-uit-historie/spec.md)
- [ ] **29 Advies als onafhankelijke beoordeling.** R6-F1: onbegrensde groei van de prijskaart verwijderd; met bewaarde invoer #5114 zijn kwaliteitsduiding en kans-/risicokoppen op p. 1 visueel en via tekstextractie leesbaar zonder overlap. Gebruikelijke prijskaart levert identieke PDF-bytes op. PDF-regressietest uitgebreid; lint en typen slagen, pytest niet gestart. Adviesvraag behouden; R6-F2 blijft afzonderlijk open. [Spec](../.ai/features/.archive/29-advies-als-beoordeling/spec.md) · [Bouwverslag](../.ai/features/.archive/29-advies-als-beoordeling/implementation/report.md)
- [ ] **Bugfix — rentelast boven modelrente.** Eerste analyse weigert als de opgegeven rentelast in CFO de modelrente overschrijdt; de kern begrenst die voortaan op de modelrente. [Rapport](../.ai/bugfix/.archive/rentelast-boven-modelrente/report.md)
- [ ] **30 Kasstroom zonder kasbasis.** R1-F1 t/m R1-F4 en de oorzaken van de overige rode tests hersteld: rapportstructuur, onvoorwaardelijke aansluiting, null-jaarpad, v10-variant, rasterreferentie en providerfixtures. Lint en typen uitgevoerd; tests aan de server gelaten. [Bouwverslag](../.ai/features/.archive/30-kasstroom-zonder-kasbasis/implementation/report.md) · [Herstelverslag](../.ai/features/.archive/30-kasstroom-zonder-kasbasis/implementation/repair-r1.md)
- [ ] **31 Analyse-pagina: eerst het antwoord.** Gebouwd: antwoordblok met beslisknop, vier ingeklapte secties met titelregel, API-velden `kasrendement_j1`, `kasbrugtoets` en `beslissende_lacunes`. Lint, typen en de nieuwe API-test geslaagd; browserproef aan de server. [Spec](../.ai/features/.archive/31-analyse-pagina-overzicht/spec.md) · [Bouwverslag](../.ai/features/.archive/31-analyse-pagina-overzicht/implementation/report.md) · [Herstelverslag R1](../.ai/features/.archive/31-analyse-pagina-overzicht/implementation/repair-r1.md) · [Herstelverslag R2](../.ai/features/.archive/31-analyse-pagina-overzicht/implementation/repair-r2.md)
- [ ] **32 Voorbehouden kort en één keer.** Hooguit 8 voorbehouden `{tekst, bron}`, één keer in de opgeloste invoer; de kern en het rapport hangen ze nergens anders aan; p. 5 en Analyse tonen de lijst (rekenversie 12). Gebouwd; lint, typen en de twee kerntests geslaagd, overige controles aan de server. [Spec](../.ai/features/.archive/32-voorbehouden-kort/spec.md) · [Bouwverslag](../.ai/features/.archive/32-voorbehouden-kort/implementation/report.md) · [Herstelverslag R1](../.ai/features/.archive/32-voorbehouden-kort/implementation/repair-r1.md)
- [ ] **33 Opening op de peildatum.** Besluiten Erwin, 3 december 2026: opening op de laatste EODHD-kwartaalbalans na het boekjaareinde, die daar zonder documentbevestiging telt; omzet blijft het boekjaar; terugval met voorbehoud. Na 32; specreview 293 verwerkt. Gebouwd: kwartaalopening in het snapshot (catalogus 18, normalisatie 4), invullen bij oplossen en nieuwe analyse, ‘per {datum}’ in Analyse en rapport; lint en typen geslaagd, tests aan de server. [Spec](../.ai/features/.archive/33-opening-op-de-peildatum/spec.md) · [Bouwverslag](../.ai/features/.archive/33-opening-op-de-peildatum/implementation/report.md) · [Herstelverslag R1](../.ai/features/.archive/33-opening-op-de-peildatum/implementation/repair-r1.md) · [Herstelverslag R2](../.ai/features/.archive/33-opening-op-de-peildatum/implementation/repair-r2.md) · [Herstelverslag R3](../.ai/features/.archive/33-opening-op-de-peildatum/implementation/repair-r3.md) · [Herstelverslag R4](../.ai/features/.archive/33-opening-op-de-peildatum/implementation/repair-r4.md) · [Herstel acceptatie #5425](../.ai/features/.archive/33-opening-op-de-peildatum/implementation/repair-acceptatie-5425.md)
- [ ] **Omzet over de laatste vier kwartalen (geparkeerd).** Besluit Erwin, 3 december 2026: na spec 33. Trigger: de eerste analyse na een overname of desinvestering midden in een boekjaar (bij Ahold de aankoop van Tesco Tsjechië en Slowakije, 2027).
- [ ] **34 Prompts snoeien.** De kern vult de rapportinvoer uit het snapshot (met beschikbaarheidsdatum per bron); aanname-, herstel- en adviesprompt worden versiebeheerde Markdown-bestanden met Rol, Doel, Invoer, Uitvoer en Grenzen, zichtbaar in *Beheer → Prompts*. Na 33. Specreview 293 verwerkt. [Spec](../.ai/features/34-prompts-snoeien/spec.md)
- [ ] **35 Voortgang eerste analyse.** Tijdens de eerste analyse ziet de belegger de stappen met tijden, verwachte tijden voor analyse en advies uit gemeten duren, en bij een controle in gewone woorden waarom de agent bijstelt. Na 34. Specreview 293 verwerkt (run 304). Gebouwd: stappen en adviesduur vastgelegd (migratie 0039), schatting uit medianen, kaart met stappen, tijdlijn en kasbruguitleg. [Spec](../.ai/features/.archive/35-voortgang-eerste-analyse/spec.md) · [Bouwverslag](../.ai/features/.archive/35-voortgang-eerste-analyse/implementation/report.md) · [Herstelverslag R1](../.ai/features/.archive/35-voortgang-eerste-analyse/implementation/repair-r1.md) · [Herstelverslag R2](../.ai/features/.archive/35-voortgang-eerste-analyse/implementation/repair-r2.md) · [Herstelverslag R3](../.ai/features/.archive/35-voortgang-eerste-analyse/implementation/repair-r3.md)
- [ ] **AI-beurten zichtbaar.** Besluit Erwin, 3 december 2026: per AI-beurt bewaart AIMM promptversie, invoerblokken met omvang, ruw antwoord en weigering, ook bij een mislukte opdracht; Analyse toont onder Onderbouwing een ingeklapte sectie *Hoe kwam dit tot stand?* met de beurten, en het rapport noemt model en promptversies. Na *Prompts snoeien*. Spec volgt.
- [ ] **Bugfix — rapport na het advies.** **Rapport maken** staat uit zolang het eerste advies wordt opgesteld; het rapport noemt de echte adviesstand (wordt opgesteld, mislukt met reden, niet opgesteld). Besluit Erwin, 3 december 2026, optie A. [Rapport](../.ai/bugfix/.archive/rapport-na-het-advies/report.md)
- [ ] **Bugfix — nazorg rapport na het advies.** Presentatietest van p. 1 weg (`testing.md`) en één constante voor de lokale tijdzone. [Rapport](../.ai/bugfix/.archive/rapport-na-het-advies-nazorg/report.md)
- [ ] **Bugfix — servercontroles tot de essentie.** Browserproef terug naar invoerbehoud, `verify-f2.6` alleen bij de EODHD-adapter en het importpad, integratiesuite getoetst aan de kern van testing.md; doel: servercontroles hooguit 2 minuten. [Rapport](../.ai/bugfix/.archive/servercontroles-tot-de-essentie/report.md)
- [ ] **Bugfix — opening: omzet en Q4-sleutel.** AIMM vult de jaaromzet alleen als de agent haar weglaat; elke agentwaarde blijft staan. Een kwartaalsleutel binnen 31 dagen na het boekjaareinde telt als dat boekjaareinde. Herschreven na lusrun 306 (gestopt). [Rapport](../.ai/bugfix/.archive/opening-omzet-en-q4-sleutel/report.md)
- [ ] **Bugfix — ESEF-tags en grote jaarverslagen.** ESEF-mapping voor gewogen aantallen en minderheidsbelangen (rentemapping geschrapt, besluit Erwin); de afleiding van bruto schuld alleen als het EODHD-totaal de leases precies één keer bevat; het model weigert alleen bij een andere onderneming; documenten boven 300.000 tekens in delen; een waarde als som van getoonde cellen; de preciezere waarde telt binnen de afrondingsafstand (vervangt het geparkeerde item). Aanleiding: ASML mist 9 begrippen. Specreview 293 verwerkt. [Rapport](../.ai/bugfix/.archive/esef-tags-en-grote-jaarverslagen/report.md)
- [ ] **Bugfix 09 — Documenten taakgericht.** Periodenraster (jaarverslag en kwartalen per boekjaar) met een antwoordzin, de oorzaak per ontbrekende periode en Rapporten zoeken als primaire knop; een vinkje opent het document in de lezer met bron, cijfers en acties (API levert `periods` per document en open perioden over alle zoekruns); geen URL's of model in de gewone weergave. Aanleiding: ASML, ontbrekende jaarverslagen onzichtbaar. Specreview 293 verwerkt; besluiten Erwin R1-03, R1-04 en periodenraster. [Rapport](../.ai/bugfix/.archive/09-documenten-taakgericht/report.md) · [Ontwerp](../.ai/bugfix/.archive/09-documenten-taakgericht/design.md)
- [ ] **Bugfix 10 — Documenten: één antwoord.** Bovenaan één blok: actueel voor een advies (nieuwe route op `document_actualiteit`), wat verder ontbreekt, de oorzaak en Opnieuw zoeken; Rapporten zoeken geeft het model de vorige overgeslagen adressen als `excluded_urls`; het raster gebruikt de tekens van Dekking; telcijfer, legenda en voetknop weg. Na bugfix 09; specreview 293 verwerkt. [Rapport](../.ai/bugfix/10-documenten-gaten-dichten/report.md) · [Ontwerp](../.ai/bugfix/10-documenten-gaten-dichten/design.md)
- [ ] **Bevestiging: waarop een begrip wacht.** Bij een begrip met aandacht noemt Bevestiging de ontbrekende periode en het document waarop het wacht, met een link naar Documenten (Erwin, 4 december 2026: "waarom 6 begrippen?"). Na bugfix 10. Spec volgt.
- [ ] **Bugfix — SEC-ophalen met contactadres.** De User-Agent krijgt het contactadres uit `AIMM_CONTACT`, zodat sec.gov documenten niet meer met HTTP 403 weigert; ASML mist zonder dat de jaarverslagen 2022 en 2023. [Rapport](../.ai/bugfix/.archive/sec-user-agent/report.md)

Geparkeerde MVP-functionaliteit, met haar oorspronkelijke eisen en triggers: [Na de MVP](aimm_na_mvp.md).


- [ ] **Beoordeling door een beleggingsexpert** (20 november 2026) — de punten met status open
  in de [beoordeling](evaluaties/beleggingsexpert.md): data-eisen naar gevoeligheid, catalogus
  los van Ahold, methode terugschalen per geval, kasposten en aandelenaantallen, ROIC,
  positionering (de beslislog ging mee in opdracht 19). Trigger: afsluiting van fase 6; de catalogus uiterlijk bij
  opdracht 13, de kasposten zo mogelijk in opdracht 10 (beide geparkeerd).
- [ ] Herstel van een dump met een oudere schemaversie na verlies van de host. [Spec](../.ai/features/.backlog/herstel-oudere-dump/spec.md) in de backlog, nog niet door specreview 293. Na de MVP (besluit Erwin, 24 november); F6.5 vraagt herstel op dezelfde schemaversie.

## Nice-to-have — geen oplevervoorwaarde

- [ ] Director leest bewijs (PromptManager, na run 174): onafhankelijke herreview van het herstel. Zie het [archief](aimm_todo_archief.md#opdrachten).
- [ ] Tolerantie tussen bronnen: de conflictlogica past de materialiteitsgrens uit `.claude/rules/workflow.md` toe, zodat een verschil tussen bronnen binnen de grens geen conflict geeft (bij Ahold: Q4 2025-bericht 18.404 tegenover EODHD 18.403 mln). Trigger: een volgend begrip met een document- en een EODHD-bron.

- [x] Laag 2 in de PromptManager-runner beschikbaar; zie het [archief fase 1](aimm_implementation_report_phase1.md#gebruiksketen-31-oktober).
- [ ] Beperkt containerbeheer vanuit PromptManager (status, logs, starten/stoppen) later specificeren; nog geen beheervoorziening bouwen.
- [ ] Private HTTPS-ingang inrichten zodra AIMM vanaf een ander apparaat wordt gebruikt.
- [ ] Productie op de Mac Mini, zonder PromptManager (notitie Erwin, 16 november 2026; nog geen spec). Route: Docker Desktop of OrbStack, clone, `docker/setup-env.sh`, `scripts/deploy.sh` op de standaard-Engine, data via back-up van aimm-dev en herstel, Codex-login en Claude-token op de Mac; updates met `git pull` en `deploy.sh`. Nodig: arm64-images (de Codex CLI is nu vast `x86_64` in `docker/backend.Dockerfile`; de Claude CLI uit ai-providers idem), de private HTTPS-ingang hierboven, `AIMM_BACKUP_DIR` op macOS, en een proef met een verse clone als eerste bewijs van zelfstandigheid op een andere host. Trigger: Erwin besluit tot een productieomgeving.
- [ ] Zichtbaarheid van `efhsg/aimm` heroverwegen (AIMM is ook een werkproef): leveranciersdata alleen synthetisch in Git, geen persoonlijke dossiers, secret-scan, en de geschiedenis controleren vóór openbaar maken.
- [x] Ontwerp van het notitiescherm verbeteren: lijst, actieve notitie, knoppen, lange notities en werkbalk. [Spec](../.ai/features/.archive/f2-2-notities-ontwerp/spec.md). Gebouwd in run 125; acceptatie AKKOORD, op 12 november gereleased (merge `60c553e`, `artifacts/release-20261112T151050Z.log`). De lus sloeg het archiveren en het runspoor over, omdat de hoofdmap toen ongecommitte wijzigingen had; op 12 november met de hand gearchiveerd, met een kort [verslag](../.ai/features/.archive/f2-2-notities-ontwerp/implementation/report.md).
- [x] SEC-2026-02: eigenaar van het actuele Securities-contract is [ARCHITECTURE → Securities](../ARCHITECTURE.md#securities), met de details in de specs (besluit Erwin, 12 november). Codestandaard, implementatieplan en de statusregel van ARCHITECTURE verwijzen ernaar. Zie het [moduleverslag Securities](onderhoud/securities.md#herstelpakket).
- [ ] SEC-2026-03: bepaal welke "relevante wijzigingen" Securities volgens het [MVP](aimm_mvp.md) moet bewaren, en in welke fase. Niet in het MVP; opdracht 19 heeft het niet nodig (besluit Erwin, 24 november). Trigger: het eerste echte aandeel met een naam- of tickerwijziging.
- [ ] SEC-2026-04, -05 en -06: leg de tekstregels voor effectidentiteit vast in de README of verwerp ze: 1–200 tekens, stuurtekens ook bij hernoemen, hoofdletters voor ISIN, MIC en ticker. Trigger: de volgende wijziging aan de tekst- of normalisatieregels in `securities/api.py` (`_text`, `rename_security`, de normalisatie van ISIN, MIC en ticker); voor -06 uiterlijk vóór het eerste aandeel dat handmatig met een ticker in kleine letters wordt ingevoerd.
- [ ] SEC-2026-07: laat de OpenAPI-beschrijving van 409 bij het bevestigen van de rapportage-identiteit (`application/http.py`) de regel per effect noemen, zoals sinds run 126. Trigger: de volgende wijziging aan de route `/reporting-identity`, of samen met SEC-2026-02. Zie het [moduleverslag Securities](onderhoud/securities.md).
- [ ] EVI-2026-02: weiger een NUL-teken in de redenvelden van waarneming en keuze met 422 in plaats van 500. Trigger: de volgende wijziging aan de validatie in `evidence/api.py`. Zie het [moduleverslag Evidence](onderhoud/evidence.md).
- [ ] EVI-2026-03: bepaal of een vindplaats van een handmatige waarneming een broncitaat is, en pas techstack of waarneming daarop aan. Trigger: de specificatie van fase 5 (broncitaten) of een nieuwe extractorversie voor tekst of HTML.
- [ ] EVI-2026-04: werk de identifierregel in ARCHITECTURE.md (Evidence, rapportagebron) bij naar één per effect, zoals sinds run 126. Trigger: de volgende wijziging aan ARCHITECTURE.md.
- [ ] BAK-2026-02 en -03: laat techstack → PDF-tekstextractie en het chatontwerp naar de back-upsectie verwijzen; documenten gaan sinds F2.4 als kopie mee. Trigger: de volgende wijziging aan techstack of chatontwerp. Zie het [moduleverslag Backups](onderhoud/backups.md).
- [ ] EI-2026-01: laat een `documentId` in hoofdletters de verwijzing niet breken (weigeren of normaliseren), zodat label en lezer werken zoals de F2.2-spec vraagt. Trigger: de volgende wijziging aan `equity_intelligence/content.py` of `note-editor.tsx`. Zie het [moduleverslag Equity Intelligence](onderhoud/equity_intelligence.md).
- [ ] EI-2026-02: neem bij een strengere notitievalidator of een nieuw notitieschema een migratie van bestaande notities op, en laat lezen van een ongeldige notitie niet met 500 eindigen. Trigger: zo'n wijziging aan `content.py`, een hogere `NOTE_SCHEMA_VERSION` of de herbouw in F2.3.
- [ ] Een ontbrekende EODHD-identifier bij een bestaand aandeel in de browser invullen (formulier in Gegevens), zodat zo'n dossier niet blijft steken bij stap 1 van Inrichten ([redesign open vraag 5](opdrachten/redesign-ui.md#open-vragen), geval ASML). Trigger: het eerste aandeel dat Erwin wil inrichten zonder EODHD-identifier.
- [ ] Volledige ronde Equity Intelligence (evaluatie voorstel 8). Trigger: EI-2026-02 gaat af.
- [ ] Een notering toevoegen na het aanmaken van een aandeel (evaluatie voorstel 11, F6). Trigger: het eerste aandeel dat een notering mist.
- [ ] Zoeken over alle dossiers (evaluatie voorstel 11, F5). Trigger: het vijfde dossier.
- [x] Kwartaalperioden in de browser vastleggen; nu alleen via `aimm kalender vastleggen --soort kwartaal` (evaluatie voorstel 11, F4). Trigger: de eerste opdracht die kwartalen nodig heeft. Wordt gedekt door de [spec kwartalen-automatisch](../.ai/features/.archive/kwartalen-automatisch/spec.md) (kwartaalvoorstellen op het scherm Kalender).
- [ ] **Restpunten bugfix 18a** (review 2 van run 193, Midden): een documentvindplaats met een underscore wordt vertaald (`bruto_schuld_totaal.pdf p. 15` wordt "Bruto schuld inclusief leases.pdf p. 15"), en de koersas op Overzicht toont een negatief getal met een koppelteken (`axisText` in `dossier-market.tsx`). Trigger: een document met zo'n bestandsnaam als bron van een run, of een negatieve koers.
- [ ] **Technische schuld** (CQ-07, evaluatie voorstel 11): de bestaande frontend-parsers in `api-client.ts` gebruiken de gedeelde helpers (`pick`, `text`, `list`, `record`) nog niet. Nieuwe parsers, zoals die van opdracht 19, gebruiken ze wel; de oude blijven tot na de MVP (besluit Erwin, 24 november). Trigger: na de MVP, of een fout in een oude parser.
- [ ] Spreker per transcriptpassage vastleggen volgens [canonical-validatie §6](aimm_canonical_validatie.md#6-eis-voor-f24f28-brontype-en-spreker). Passages bestaan inmiddels, maar naam, functie en organisatie van de spreker ontbreken nog.
- [ ] Eenmalige posten en segmentcijfers (V*) uit de ESEF-toelichtingen halen. Underlying bedrijfsresultaat (V) komt sinds run 176 (merge `7d9ac34`) zonder LLM uit het segmenttekstblok, via het getagde bedrijfsresultaat en een somcontrole; alleen met Ahold onderbouwd. Uitgesteld in de [spec gewogen aantal aandelen](../.ai/features/.archive/esef-gewogen-aandelen/spec.md), keuze 1. Trigger: fase 5, of eerder als Erwin het besluit.
- [x] Bruto schuld zonder leases (V) generiek afleiden: ESEF tagt bij Ahold `LongtermBorrowings`, maar het kortlopende deel niet apart. Afgeleid uit EODHD-totaal min leaseverplichtingen uit één levering in run 172 (merge `fde259f`); alleen voor Ahold onderbouwd.
- [ ] Minderheidsbelangen (V) generiek afleiden, bijvoorbeeld eigen vermogen totaal min het deel van de aandeelhouders; Ahold tagt geen balanspost (het resultaat is 0). Trigger: idem.
- [ ] Kwartaalwaarden voor begrippen zonder EODHD-mapping (resultaat vóór belasting, leasebetalingen; beide V) blijven ontbreken na de [spec kwartalen-automatisch](../.ai/features/.archive/kwartalen-automatisch/spec.md). Trigger: na de release van die spec, bij de volgende telling van Ahold.
- [ ] Bruto schuld zonder leases uit ESEF: leningen, bankoverdrafts en overige kortlopende financiering (Notes 22, 23 en 26; canonieke validatie §3: 6.430/8.062 bij Ahold). Uit de [spec esef-toelichtingen](../.ai/features/.archive/esef-toelichtingen/spec.md) gehaald na R01 (te smalle definitie). Sinds run 172 komt de waarde uit EODHD. Trigger: de EODHD-afleiding wijkt bij een ander aandeel meer dan 0,5% af van de publicatie.
- [ ] Afschrijvingen zonder getagd concept (zoals Ahold) uit de toelichting of het jaarverslag halen via de documentroute met tabelherkenning, niet met tabelheuristiek in de ESEF-adapter (besluit Erwin na run 163). Trigger: de spec voor kwartaalberichten en toelichtingen als publieke bron.
- [ ] Documentcijfers vervolg: Meetbare acceptatie 7 en `verify-documentcijfers-live.sh` laten p. 6 en p. 30 toestaan voor underlying (run 164); kwartalen afleiden uit jaar-tot-datumcijfers; halfjaarperioden; `leasebetalingen` als som van leaseaflossing en leaserente; kwartaalberichten en jaarverslagen zelf laten zoeken (gericht webonderzoek, F5.7). Zodra een CLI een tool krijgt (webzoeken), in die zoek- of workerspec: de CLI's in een eigen worker-container zonder `AIMM_API_KEY` en databasebeheerrechten (chatontwerp §1 en §5); een expliciete lijst van toegestane Codex-features in plaats van uitgezette, want `unified_exec` blijft aan ondanks `--disable` en o.a. `browser_use_external`, `in_app_local_automation`, `worktrees` en `remote_plugin` staan niet in de lijst (controle 16 november, CLI 0.169.0); de korte melding van een geaccepteerd `error`-item bij de run vastleggen, zonder documenttekst (run 164 had er één). Trigger: de volgende spec op de documentroute.
- [ ] Leaseaflossingen (V*, alleen hoofdsom): Ahold splitst rente en hoofdsom niet in een openbare bron ([canonieke validatie §3](aimm_canonical_validatie.md), Leasehoofdsom). Trigger: een methode die de hoofdsom apart nodig heeft.
- [ ] Capex naar onderhoud en groei als aanname van de analist vastleggen; niet openbaar gepubliceerd. Het begrip `capex_onderhoud_groei` is met run 174 uit de catalogus gehaald. Trigger: opdracht 10 (opdracht 5 verschoof de gegevenslijst daarheen).
- [ ] Kwartalen van het lopende boekjaar en tussentijdse balansstanden opnieuw eisen als een methode ze nodig heeft; de [spec kwartalen-automatisch](../.ai/features/.archive/kwartalen-automatisch/spec.md) liet die eis vervallen. Trigger: opdracht 10 (de brug van kwartaalultimo naar peildatum uit opdracht 8).
- [ ] De marge van de jaarsom telt ook ESEF-nil-feiten zonder `decimals` mee (`esef_rounding`), waardoor de marge te klein kan worden en kwartalen onnodig `één bron` blijven; nooit te ruim. Open bevinding R5-F1 (middel) uit run 156. Trigger: een jaarsom die bij Ahold of een ander aandeel onterecht niet sluit.
- [x] `verify-f2.9-live.sh` telt afgeleide nullen ten onrechte onder "RESTEREND ontbrekend" (selecteert op lege `values` in plaats van status `ontbrekend`). Open bevinding R1-F1 (laag) uit run 158. Trigger: de spec verify-kern, die dit script toch ombouwt. Vervallen met de [spec verify-kern](../.ai/features/.archive/verify-kern/spec.md): het script telt geen ontbrekende waarden meer.
- [ ] Bevestiging → Nodig: Toon biedt ook boekjaren zonder verplichte combinaties (bij Ahold 2020) en meldt dan "Geen combinaties bij dit filter", wat leest als ontbrekende gegevens. Toon daar alleen boekjaren met een V-eis, of zeg dat dit boekjaar niet nodig is. Gemeld door Erwin op 19 november. Trigger: de volgende wijziging aan `security-confirmation.tsx`.
- [ ] Env-bestanden van wegwerpprojecten (`verify-lib.sh`, met `AIMM_API_KEY` en databasewachtwoorden) staan in `artifacts/`, wat `rules/security.md` uitsluit; `--acceptatie` gebruikt al een `mktemp`-bestand ([verslag](aimm_implementation_report_phase2.md#bugfix-live-proefdata-in-de-acceptatieomgeving-25-november-2026)). Trigger: de volgende wijziging aan `verify-lib.sh`.
- [ ] Begrippen met "Ahold" in de naam (zoals `vrije_kasstroom_ahold`) generiek benoemen, bijvoorbeeld "volgens de definitie van de onderneming". Trigger: opdracht 10, uiterlijk opdracht 13 (catalogus los van Ahold).

Productiedeployment valt buiten deze oplevering. Aanvullende infrastructuur wordt
pas toegevoegd wanneer een concrete behoefte dat rechtvaardigt.
