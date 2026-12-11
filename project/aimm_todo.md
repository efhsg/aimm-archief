# AIMM — Todo

**Datum:** 12 december 2026

**Status:** MVP afgerond: fase 1, 2, 3 en 6 geaccepteerd (fase 6 op 25 november). Sinds 22 november
is het MVP de centrale vraag voor één aandeel ([besluit](evaluaties/mvp-versnellen.md)); fase 4
en 5, Micron, forecastevaluatie, export en "Opschonen" staan in [Na de MVP](aimm_na_mvp.md).

**Volgende feature:** 01 · Eén route naar een analyse. De [featureprioriteiten](#featureprioriteiten) geven de volgorde na de MVP.

**Stand op `main` (12 december):** aimm-dev draait op `d249e44b` (bugfix
ketenproef-stopt-op-modelcitaat, `artifacts/release-20261211T225614Z.log`). Migratie 0050, catalogusversie 26,
normalisatieversie 7, rekenversie 23, contractversie 3.0. Modules: Securities, Evidence,
Equity Intelligence, Backups en Analytics. Analyses en rapport staan in de CLI (`aimm analyse`) en in
tabblad Analyse van het dossier; een nieuwe analyse stelt de aanbeveling op als achtergrondbeurt
(run 244), handmatig via `aimm aanbeveling vastleggen`; beslissingen via het Analyse-formulier.
Wat sinds 25 november is gereleased, staat in het archief: [tot en met 30 november](aimm_todo_archief.md#na-de-mvp--gereleased-25-tot-en-met-30-november)
en [van 30 november tot en met 10 december](aimm_todo_archief.md#na-de-mvp--gereleased-30-november-tot-en-met-10-december).
Vastgesteld uit Git, code, verslagen en logs; geen tests of controles tegen `aimm-dev`.

Dit is de enige afvinkbare voortgangslijst: één regel per item met een link naar het verslag;
afvinken pas als resultaat en controle bewijs hebben. Het [plan van aanpak](aimm_plan_van_aanpak.md)
beheert fasen en acceptatie, de [werkwijze](../.claude/rules/workflow.md#ontwikkelcyclus) de
cyclus. Afgeronde fasen en de volledige tekst van oudere items staan in het
[archief](aimm_todo_archief.md).

## Featureprioriteiten

Gerangschikt op belang voor de fundamentele analyse van één aandeel; het featurenummer is de volgorde. Bij een afhankelijkheid staat vermeld wanneer de bouw kan beginnen.

- [x] **01 · Eén route naar een analyse.** Laat CLI, eerste analyse en formulier dezelfde controle op de slotkoers en de bijbehorende notering gebruiken. Run 434, live op 10 december. [Verslag](../.ai/features/.archive/01-een-route-naar-analyse/implementation/report.md) · [Spec](../.ai/features/.archive/01-een-route-naar-analyse/spec.md)
- [x] **Documentketen stap 1 · Doelbeeld.** Akkoord Erwin op B1–B3, B5 en B6 (10 december); `ARCHITECTURE.md` heeft de sectie Documentketen en de MVP-zin volgt route A. [Doelbeeld](../ARCHITECTURE.md#documentketen) · [Voorstel](evaluaties/documentketen.md#besluiten)
- [x] **Documentketen stap 2a · Gelijkheid en keuze.** Vorige tekst blijft tot de nieuwe slaagt; gelijkheid zonder positie, nieuwe vindplaats in een bijtabel; keuze aan het waarneming-ID. Run 437, geaccepteerd en live op 10 december (`9234c873`). [Verslag](../.ai/features/.archive/documentketen-2a-gelijkheid-en-keuze/implementation/report.md) · [Spec](../.ai/features/.archive/documentketen-2a-gelijkheid-en-keuze/spec.md) · [Voorstel, B2–B3](evaluaties/documentketen.md#besluiten)
- [x] **Documentketen stap 2b · Vindplaats en controle.** Tekst per regel en cel; links en notities vinden hun tekst terug of melden "citaat ontbreekt"; cijferrun legt haar uitleesronde vast. Run 439, geaccepteerd en live op 10 december (`d0028a45`). [Verslag](../.ai/features/.archive/documentketen-2b-vindplaats-en-controle/implementation/report.md) · [Spec](../.ai/features/.archive/documentketen-2b-vindplaats-en-controle/spec.md) · [Ontwerp](../.ai/features/.archive/documentketen-2b-vindplaats-en-controle/design.md) · [Voorstel, B3](evaluaties/documentketen.md#besluiten)
- [x] **Documentketen stap 3 · Voorbewerking.** HTML zonder XBRL-kop, tekst samengevoegd, tabel als één passage; bestaande HTML-documenten opnieuw uitgelezen. ASML 20-F: 1.491 passages. Run 442, geaccepteerd en live op 10 december (`e8a5d4dd`); of de eerste analyse van ASML weer start, blijkt op aimm-dev. [Verslag](../.ai/features/.archive/documentketen-3-voorbewerking/implementation/report.md) · [Spec](../.ai/features/.archive/documentketen-3-voorbewerking/spec.md) · [Voorstel, B6](evaluaties/documentketen.md#besluiten)
- [x] **02 · Broncontrole-opdracht.** Een eerste bronpost met één bron laat zich in één klik nalezen door de bestaande cijferrun; de waarde komt met citaat in Bevestiging. Run 443, geaccepteerd en live op 10 december (`9d71cf8d`). [Verslag](../.ai/features/.archive/02-broncontrole-opdracht/implementation/report.md) · [Spec](../.ai/features/.archive/02-broncontrole-opdracht/spec.md)
- [x] **03 · Eén snapshotopzoeking.** De vijf snapshotopzoekingen in `analytics` delen één functie; peildatums van marktinvoer als ISO-tekst. Run 444, live op 10 december (`d4d359fb`). [Verslag](../.ai/features/.archive/03-een-snapshotopzoeking/implementation/report.md) · [Spec](../.ai/features/.archive/03-een-snapshotopzoeking/spec.md)
- [x] **Automatisch nalezen.** Elke cijferrun leest ook vereiste waarden die op één gestructureerde bron rusten; een documentwaarde binnen 0,5% bevestigt die bron, ook bij een bestaande keuze. Run 446, live op 10 december (`81e113bd`). [Verslag](../.ai/features/.archive/automatisch-nalezen/implementation/report.md) · [Spec](../.ai/features/.archive/automatisch-nalezen/spec.md)
- [x] **Aannames herzien.** Het model herziet de aannames vanaf de vorige analyse en wijzigt alleen bij een nieuw feit; zonder wijziging blijft de analyse staan. Run 448, live op 11 december (`8af12981`); resultaat 3 alleen in tests bewezen, de Ahold-proef faalde op de eerste analyse ervoor. [Verslag](../.ai/features/.archive/aannames-herzien/implementation/report.md) · [Spec](../.ai/features/.archive/aannames-herzien/spec.md)
- [x] **Kwartaalopening uit het kwartaalbericht.** Een ontbrekende openingspost komt uit het kwartaalbericht; bij ASML noemt het bericht de post niet, dus de proef toont de vraag en het antwoord van de lezer (run 450, b388d4b3). [Spec](../.ai/features/.archive/kwartaalopening-uit-kwartaalbericht/spec.md)
- [x] **Werkkapitaalpost uit de jaarbalans.** Een werkkapitaalpost zonder kwartaalwaarde komt uit de laatste jaarbalans; ASML opent nu op 30 sep 2026 (run 452, fe136e46). [Spec](../.ai/features/.archive/werkkapitaalpost-uit-jaarbalans/spec.md)
- [x] **Aannames in beeld.** Uitkomstschaal met scenario’s en één strook per kernaanname, dichtst bij omslag eerst; onderbouwing op klik (run 456, dcd1c78c). [Spec](../.ai/features/.archive/aannames-in-beeld/spec.md)
- [ ] **Kansstrook zonder KOPEN-omslag.** Wijst het omslaggewicht alleen naar VERKOPEN, dan zegt de kansstrook nu ‘omslag nog niet gerekend’; toon ‘geen omslag naar KOPEN · VERKOPEN bij +x pp <scenario>’ (proef run 456: +19,2 pp Negatief).
- [x] **Openingswerkkapitaal volgt de ratio.** Bij elke kwartaalopening is het openingswerkkapitaal ratio × openingsomzet; ASML opent in de proef op −€496,6 mln in plaats van €6.730,4 mln. Vóór de fix droegen alle vier de kwartaalopeningen op aimm-dev een kasstroom van 0,4–3,5% van de beurswaarde in jaar 1; bestaande analyses blijven ongewijzigd. Run 471, live op 11 december (`f5396eef`). [Rapport](../.ai/bugfix/.archive/opening-werkkapitaal-volgt-ratio/report.md)
- [ ] **Kwartaalopening zonder werkkapitaalposten.** Na ‘Openingswerkkapitaal volgt de ratio’: laat de eis van vijf posten, de terugval op de jaarbalans en de lezersvraag voor werkkapitaalposten vervallen; kas en schuld volstaan voor een kwartaalopening. Wijzigt welke snapshots op een kwartaal openen.
- [x] **Analysescherm: oordeel eerst.** De kop toont het advies naast de modelzone, wat de koper in jaar 5 moet betalen, de positielimiet en de kans onder de eis; ‘Dichtst bij omslag’ volgt de rangorde van Aannames; de herkomst staat leesbaar en één keer. Run 472, geaccepteerd en live op 11 december (`00374fa3`); de review gaf zes bevindingen, daarna één herstelcommit zonder tweede review. De proef keurde af omdat het proefscript op een modelcitaat stopte, niet op het scherm. [Verslag](../.ai/features/.archive/analysescherm-oordeel-eerst/implementation/report.md) · [Spec](../.ai/features/.archive/analysescherm-oordeel-eerst/spec.md) · [Design](../.ai/features/.archive/analysescherm-oordeel-eerst/design.md)
- [x] **Ketenproef stopt op modelcitaat.** Een live-proef keurt alleen af op uitkomsten die vastliggen; een ontbrekend tekstcitaat uit een modelbeurt wordt een melding in het log. Run 474, proef AKKOORD, live op 11 december (`d249e44b`). [Rapport](../.ai/bugfix/.archive/ketenproef-stopt-op-modelcitaat/report.md)
- [x] **Eerste analyse wisselvallig.** De vormcontrole meldt nu alle vormfouten in één keer (run 454, 1544f3f3). [Spec](../.ai/features/.archive/eerste-analyse-alle-weigeringen/spec.md)
- [ ] **EV/EBITDA-verkoop zonder minderheidsbelangen.** Alleen bij een aandeel zonder ESEF of SEC: EODHD zet `minorityInterest` structureel op nul en laat de NCI-velden leeg. De normale import haalt ESEF/SEC zelf op; run 454 faalde omdat het proefscript geen jaarverslag importeerde. Oplossing: het feit ‘EV/EBITDA niet beschikbaar’ in de invoer en een weigering die scenario’s en open verkoopvormen noemt. Afdwingen via een JSON-schema pas als dit terugkomt.
- [x] **04 · Bronvolgorde zonder keuzes.** Elk aandeel zonder keuzestap tot de analyse. Besluit D2 (Erwin, 11 december 2026): ESEF > SEC > document > EODHD, elk verschil als melding. Run 464, proef AKKOORD, live op 11 december (`1e2eefb8`); de controle van ASML op 11 december bevestigt het op echte data. [Verslag](../.ai/features/.archive/04-bronvolgorde-zonder-keuzes/implementation/report.md) · [Spec](../.ai/features/.archive/04-bronvolgorde-zonder-keuzes/spec.md)
- [ ] **05 · Overzicht rond kwaliteit en prijs.** Toon kwaliteit, prijs en persoonlijke beslissing uit de nieuwste analyse, met een link naar het beslisblok in Analyse. Versmal de spec en schrap de extra afkeurregel voor de kwaliteitskop. [Spec](../.ai/features/05-overzicht-kwaliteit-prijs/spec.md)
- [ ] **06 · Analistenvisie.** Los van 13 te bouwen; alleen de tabbladvolgorde hangt eraan. Toon de winstverwachting, herzieningen en verwacht tegenover werkelijk uit opgeslagen fundamentals. Deze externe verwachtingen staan los van de fundamentele analyse. [Spec](../.ai/features/06-analistenvisie/spec.md) · [Ontwerp](../.ai/features/06-analistenvisie/design.md)
- [ ] **07–11 · Evidence opsplitsen.** Na het besluit over de modulegrenzen en stap 1 van het documentketenplan. Werk specs 08 en 09 daarop bij. Bouw in volgorde, elk op een eigen branch. [Documentketenplan](evaluaties/documentketen.md) · [07](../.ai/features/07-evidence-opslag-interfaces/spec.md) · [08](../.ai/features/08-bronnen-module/spec.md) · [09](../.ai/features/09-normalisatie-module/spec.md) · [10](../.ai/features/10-analyse-uit-evidence/spec.md) · [11](../.ai/features/11-evidence-facades/spec.md)
- [ ] **12 · Verify-scripts snoeien.** Herschrijf op de huidige 45 verify-scripts (33 live). Schrap aantoonbare overlap en behoud controles die als enige een risico afdekken. Herzie het vaste aantal scripts als acceptatie-eis. [Spec](../.ai/features/12-verify-scripts-snoeien/spec.md)
- [ ] **13 · Technisch.** Voeg een tabblad toe met momentum, 52-weeksbereik, SMA200 en ATR uit opgeslagen koersen. Het tabblad Analyse krijgt de naam Fundamenteel. [Spec](../.ai/features/13-technisch/spec.md) · [Ontwerp](../.ai/features/13-technisch/design.md) · [Onderzoek](../.ai/features/13-technisch/onderzoek.md)
- [ ] **14 · Application dun.** Verplaats bij de volgende wijziging aan rapport of koopstatus het rapportschema naar `report` en de financiële berekeningen naar `analytics`. [Spec](../.ai/features/14-application-dun/spec.md)
- [ ] **Herstel van een oudere dump.** Maak na hostverlies een dump van de direct voorafgaande uitgerolde schemaversie herstelbaar. De bestaande herstelroute eist dezelfde schemaversie. Specreview 293 staat open. [Spec](../.ai/features/.backlog/herstel-oudere-dump/spec.md)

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

- [x] Gereleased van 25 november tot en met 10 december (runs 201–426): één regel per item in het archief, [tot en met 30 november](aimm_todo_archief.md#na-de-mvp--gereleased-25-tot-en-met-30-november) en [tot en met 10 december](aimm_todo_archief.md#na-de-mvp--gereleased-30-november-tot-en-met-10-december).

- [ ] **Eigenaaracceptatie open.** Catalogus met geldigheid (01) en Marktgegevens aanvullen (05, Eerste analyse Ahold op aimm-dev) zijn gereleased zonder eigenaaracceptatie. [Verslag 01](../.ai/features/.archive/01-catalogus-met-geldigheid/implementation/report.md) · [Verslag 05](aimm_implementation_report_phase2.md#marktgegevens-aanvullen-05)

- [ ] **Aanbevelingsopdracht zonder zoekpad.** De aanbevelingsopdracht zoekt bij niet-actuele documenten nog zelf; volgens de [snapshotregel](../.claude/rules/architecture.md) wordt dat de ontbrekende stap **Rapporten zoeken**. Na Eerste analyse opstellen. [Spec aanbevelingsopdracht](../.ai/features/.archive/aanbeveling-opdracht/spec.md#resultaat)

### Lus lichter (2 december)

De bijbehorende PromptManager-specs staan in de PromptManager-repository.

- [ ] **PromptManager `01-loop-vrije-specvorm`.** De lus start op elke niet-lege spec; geen vaste koppen, geen escalatie zonder acceptatietestkop. Vóór 07.
- [ ] **PromptManager `02-loop-proef-als-advies`.** De AI-acceptatiestap is de enige proef (besluit 2 december); haar afkeuring wordt advies bij het aanbod, geen verplichte herstelronde.
- [ ] **PromptManager `03-loop-een-review`.** Eén review per featurelus; na herstel direct naar controles en aanbod.

### Vereenvoudiging (inventaris van poorten, 2 december)

A1, A2 en A4 zijn klaar. Het opschonen van de resterende code voor volledigheid hoort bij 09.

- [ ] **AI-beurten zichtbaar.** Besluit Erwin, 3 december 2026: per AI-beurt bewaart AIMM promptversie, invoerblokken met omvang, ruw antwoord en weigering, ook bij een mislukte opdracht; Analyse toont onder Onderbouwing een ingeklapte sectie *Hoe kwam dit tot stand?* met de beurten, en het rapport noemt model en promptversies. Na *Prompts snoeien*. Spec volgt.

### Europese en Amerikaanse aandelen (besluit 7 december)

AIMM richt zich op Europese en Amerikaanse aandelen (besluit Erwin, 7 december 2026). Tot nu toe zijn alleen Nederlandse ESEF-aandelen in EUR doorlopen; vóór opdracht 50 had een aandeel zonder ESEF geen boekjaren of rekenvaluta, zodat geen bedrag in een snapshot telt (`Evidence.fiscal_years`, `_calculation`).

- [ ] **Test aandelenstand toetst de ouderdomscontrole niet.** `test_aandelenstand_peildatum.py` vergelijkt datums met de berekende grens en slaagt ook zonder de controle in `evidence/api.py` (R2-F1 van run 345, niet blokkerend). Trigger: de volgende wijziging aan de peildatumstand.
- [ ] **Live-proef SEC: open regels en minderheidsbelangen.** `verify-sec-documenten-live.sh` filtert open verplichte regels op status `ontbreekt`, de API zegt `ontbrekend`, dus `OPEN2025` is altijd leeg. In run 353 las de 10-K 2025 geen minderheidsbelangen (17 mln), en de proef adviseerde AFKEUREN; de release ging toch door. Trigger: de volgende wijziging aan dat script.
- [ ] **Waarneming Novo na marktfixes (8 december).** Beide bugfixes gehaald: ERP 4,20% (Damodaran juli 2026), ke 7,48%, indexvergelijking "beperkt vergelijkbaar" (beleidspad); KOPEN, koopgrens 356,05 bij P0 282,75. Wel slaagden marktimport ("Geen passage met het brongetal", ERP-PDF zonder landrij) en eerste analyse ("uitkeringen.beurswaarde vereist een waarde met een reden") pas bij de tweede poging; AI-uitvoer per poging wordt niet bewaard. Niet bouwen; bij herhaling in de volgende breedteproef eerst de AI-uitvoer per poging bewaren (besluit Erwin).
- [ ] **Waarneming Apple en Fiserv (8 december).** Beide halen zonder handwerk een eerste analyse: Apple VERKOPEN (P0 349,46, koopgrens 210,63; rente 2026 ontbreekt, de bron meldt haar niet), Fiserv KOPEN (P0 54,71, koopgrens 88,13, index vergelijkbaar). Eenmalig gezien: marktimport Fiserv 17,4 min, en een 503 van het register bij Apple die pas bij de tweede aanroep slaagde. Niet bouwen; bij herhaling eerst meten.
- [ ] **Rapport: afgekapte toelichtingen en bedragnotatie.** P. 5 toont vier keer "De volledige toelichting past niet op deze pagina" (Kwaliteit, Risico, Kans, Volgmoment); kasbrug en dividend tonen bedragen tot op de cent ("$135.493.000.000,00") naast "mrd". Gezien in het Apple-rapport van 8 december. Weergave, lage prioriteit.
- [ ] **Cyclus in basislijn en verkoopwaardering.** De basislijn leidt marges en verhoudingen af uit het laatste boekjaar en de verkoopmultiple geldt op de winst van het horizonjaar; bij een cyclisch aandeel op de top (Micron, geheugencyclus) geeft dat het gunstigste advies op het slechtste moment. Oplossing: bij grote spreiding in de reeks (bugfix aanbeveling-op-doel, cyclusmaatstaven) gemiddelden over de cyclus en een EODHD-historie van 8–10 jaar. Trigger: de eerste controle van een cyclisch aandeel. Boekjaar Micron eindigt eind augustus of begin september. [Rapport](../.ai/bugfix/.archive/aanbeveling-op-doel/report.md)
- [ ] **SEC-stromen uit een te nieuwe 10-K.** Voor oudere boekjaren kiest `_sec_filing` voor stromen een 10-K zonder die stroom (Apple: resultaat vóór belasting 2022 en 2023 ontbreekt), het spiegelbeeld van run 367. Niet verplicht, geen invloed op het oordeel; niet bouwen tot een verplichte stroom zo ontbreekt.
- [ ] **SEC-XBRL als tweede rapportagebron (opdracht 13).** `companyfacts` per CIK levert boekjaren, rekenvaluta, bevestiging en het gedateerde aantal aandelen (`dei:EntityCommonStockSharesOutstanding`) voor een Amerikaans aandeel, zoals ESEF voor een Europees; met leasebehandeling onder US GAAP en boekjaarlabels die niet op 31 december eindigen (Diageo heet nu 2025 voor fiscal 2026). Spec alleen als de tweede breedteproef laat zien dat EODHD voor Amerikaanse aandelen tekortschiet (besluit Erwin, 7 december). [Plan](aimm_na_mvp.md#opdrachten-uit-de-todo)

### Audit fundament (9 december 2026)

Oordeel **Drift** op `ce50af3a` (periode 2026-11-09 t/m 2026-12-09; 8 Hoog, 8 Midden, 1 Laag). [Verslag](../artifacts/audit-fundament/2026-12-09/verslag.md) (lokaal). De bugfixrapporten AF-03 t/m AF-14 zijn gebouwd en gereleased (runs 399–422, [archief](aimm_todo_archief.md#na-de-mvp--gereleased-30-november-tot-en-met-10-december)); AF-15/16 vervielen. Open blijft:

- [ ] **PromptManager: specreview toetst elke rekenregel aan standaardwerken (AF-01).** Pas de specreview-opdracht in de PromptManager-repository aan zodat elke rekenregel tegen een standaardwerk wordt getoetst en elk verslag onder `artifacts/spec-review/` landt. [Auditverslag](../artifacts/audit-fundament/2026-12-09/verslag.md) (lokaal)
- [ ] **Methodebron bovenaan open rekenspecs en -bugfixrapporten (AF-02).** Voeg bij de volgende wijziging of vóór bouw de standaardwerkbron toe aan `13-technisch` en `06-analistenvisie`. [Auditverslag](../artifacts/audit-fundament/2026-12-09/verslag.md) (lokaal)
- [ ] **Controle Ahold (M2): bèta uit dezelfde bron als rf en ERP.** Kies voor EUR-aandelen bèta, rf en ERP uit één samenhangende studie (ValueTrust) of toon het verschil met Damodaran op V0. [Verslag Ahold](../artifacts/controle/AD-2026-12-08/verslag.md) (lokaal)
- [x] **Controle ASML (M2): kwartaalopening-terugval bij één ontbrekende werkkapitaalpost.** Laat een ontbrekende kwartaalpost (zoals crediteuren) de kwartaalopening niet terugzetten op het bijna afgelopen boekjaar, maar neem de werkkapitaalratio van het laatste boekjaar met voorbehoud. [Verslag ASML](../artifacts/controle/ASML-2026-12-08/verslag.md) (lokaal) Opgelost door run 450 (kwartaalbericht) en run 452 (werkkapitaalpost uit de jaarbalans).
- [ ] **Controle GOOGL (M1): langlopende verhandelbare beleggingen in de EV-brug.** Beoordeel en voeg langlopende financiële beleggingen als EV-post toe naast kortlopende beleggingen in historie en verkoop tegelijk (GOOGL $135,2 mrd; AAPL $80,2 mrd). [Verslag GOOGL](../artifacts/controle/GOOGL-2026-12-09/verslag.md) (lokaal)
- [ ] **Controle ASML (M1): EV/EBITDA nu op de grondslag van het boekjaar.** De multiple op de peildatum rekent met US-GAAP-kwartaalcijfers van EODHD, de historische band en de verkoopmultiple met IFRS; ASML staat nu op 27,3× in plaats van circa 25,0×, en de gewogen IRR daalt op gelijke basis van 13,5% naar circa 11,5%. Oplossing: de laatste twaalf maanden als boekjaar plus dit jaar tot nu min dezelfde periode vorig jaar, uit de bron van het boekjaar; een verschil in grondslag wordt een melding. [Verslag ASML](../artifacts/controle/ASML-2026-12-11/verslag.md) (lokaal)
- [ ] **Controle ASML (M3): kasconversie en rendement op kapitaal als rekenuitkomst.** De kwaliteitskant heeft geen vrije kasstroom tegenover nettowinst en geen rendement op geïnvesteerd kapitaal, terwijl het snapshot de posten heeft (ASML 2025: vrije kasstroom €11,1 mrd, 109% van de nettowinst). Herhaling van M4 uit de controle van 8 december; ROIC staat ook open in de [beoordeling door een beleggingsexpert](evaluaties/beleggingsexpert.md). [Verslag ASML](../artifacts/controle/ASML-2026-12-11/verslag.md) (lokaal)

### Documentextractie (plan 6 december)

Aanleiding: de eerste analyse van ASML mislukt; de vraag is 1.174.634 tekens en Codex neemt er 1.048.576. Meting op de 32 documenten van ASML en Ahold (6 december): HTML-passages zijn snippers (asml-20251231: 23.585 passages van gemiddeld 59 tekens); lagen 1–2 brengen dat naar 466 passages en de documenttekst met kader van 24,5 naar 14,0 mln tekens, met alle 193 gelezen cijfers behouden; secties (laag 3) laten cijfers lezen bij jaarverslagen met ongeveer een derde van de tekst beginnen, 186 van 193 cijfers staan daarin. Volgorde besloten door Erwin.

- [ ] **Bugfix — statusmelding met begripssleutel.** Na het vastleggen van een waarneming in Bevestiging noemt de statusmelding de sleutel (`netto_omzet`) in plaats van de naam (`security-confirmation.tsx` r. 606, `row.concept`). Bevinding R1-F2 van run 340, als vervolg aangewezen door de Supervisor. Trigger: de volgende wijziging aan `security-confirmation.tsx`.
- [x] **Stap 4a — tekstbegrippen in het snapshot.** Guidance, kapitaalbeleid en hoofdrisico’s als letterlijk citaat; één citaat telt; één promptzin vraagt een reden bij afwijking van guidance. Specreview 293 (run 459). [Spec](../.ai/features/.archive/documentketen-4a-tekstbegrippen/spec.md) · [Begrippen](evaluaties/tekstbegrippen.md) Gebouwd in run 460; verouderde guidance telt niet (run 462). Grens: een bericht dat via de URL-route zonder zoekrun binnenkomt, heeft geen verslagperiode en telt dan niet als nieuwer.
- [ ] **Stap 4b — analyse alleen uit het snapshot.** `aanbevelingspassages`, de 300.000-grens en de extra zoekbeurt vervallen; adviesbronnen verwijzen naar snapshotwaarden met citaat. Na 4a. [B4](evaluaties/documentketen.md#besluiten)
- [ ] **Ketenproef: herkomst van P0 op een peildatum zonder handelsdag.** In run 343 faalde stap `nieuweanalyse` op `assert opgeslagen(p0) == herkomst(koers)` bij peildatum maandag 7 december en koers van 4 december; zelfde waarde, andere vorm. Vermoeden, nog niet nagekeken.
- [ ] **Ketenproef: zelden gedraaide stappen raken uit de pas.** In run 344 verwachtte de rasterstap (keep=nee) nog "Basis op H" en een IRR als percentage; pas als acceptatie bleek dat. Overweeg of zulke stappen keep=ja worden of vervallen.

Geparkeerde MVP-functionaliteit, met haar oorspronkelijke eisen en triggers: [Na de MVP](aimm_na_mvp.md).

- [ ] **Beoordeling door een beleggingsexpert** (20 november 2026) — de punten met status open
  in de [beoordeling](evaluaties/beleggingsexpert.md): data-eisen naar gevoeligheid, catalogus
  los van Ahold, methode terugschalen per geval, kasposten en aandelenaantallen, ROIC,
  positionering (de beslislog ging mee in opdracht 19). Trigger: afsluiting van fase 6; de catalogus uiterlijk bij
  opdracht 13, de kasposten zo mogelijk in opdracht 10 (beide geparkeerd).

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
- [ ] Afschrijvingen zonder getagd concept uit de toelichting of het jaarverslag halen via de documentroute met tabelherkenning, niet met tabelheuristiek in de ESEF-adapter (besluit Erwin na run 163). `afschrijvingen_amortisatie` is daarbij de operationele afschrijving (materiële en immateriële activa en gebruiksrechten), zonder financieringsamortisatie en bijzondere waardeverminderingen, uit hetzelfde verslag als de EBIT. Twee gevallen: Ahold (alleen een post inclusief bijzondere waardeverminderingen) en ASML (alleen de kasstroompost inclusief financieringsamortisatie, 1.432,8 mln 2025; speclus run 387, S2), zodat EBITDA nu IFRS-EBIT met US-GAAP-afschrijvingen mengt. Trigger: de spec voor kwartaalberichten en toelichtingen als publieke bron, of eerder als het oordeel van een aandeel op EV/EBITDA rust.
- [ ] Documentcijfers vervolg: Meetbare acceptatie 7 en `verify-documentcijfers-live.sh` laten p. 6 en p. 30 toestaan voor underlying (run 164); kwartalen afleiden uit jaar-tot-datumcijfers; halfjaarperioden; `leasebetalingen` als som van leaseaflossing en leaserente; kwartaalberichten en jaarverslagen zelf laten zoeken (gericht webonderzoek, F5.7). Zodra een CLI een tool krijgt (webzoeken), in die zoek- of workerspec: de CLI's in een eigen worker-container zonder `AIMM_API_KEY` en databasebeheerrechten (chatontwerp §1 en §5); een expliciete lijst van toegestane Codex-features in plaats van uitgezette, want `unified_exec` blijft aan ondanks `--disable` en o.a. `browser_use_external`, `in_app_local_automation`, `worktrees` en `remote_plugin` staan niet in de lijst (controle 16 november, CLI 0.169.0); de korte melding van een geaccepteerd `error`-item bij de run vastleggen, zonder documenttekst (run 164 had er één). Trigger: de volgende spec op de documentroute.
- [ ] Leaseaflossingen (V*, alleen hoofdsom): Ahold splitst rente en hoofdsom niet in een openbare bron ([canonieke validatie §3](aimm_canonical_validatie.md), Leasehoofdsom). Trigger: een methode die de hoofdsom apart nodig heeft.
- [ ] Capex naar onderhoud en groei als aanname van de analist vastleggen; niet openbaar gepubliceerd. Het begrip `capex_onderhoud_groei` is met run 174 uit de catalogus gehaald. Trigger: opdracht 10 (opdracht 5 verschoof de gegevenslijst daarheen).
- [ ] Kwartalen van het lopende boekjaar en tussentijdse balansstanden opnieuw eisen als een methode ze nodig heeft; de [spec kwartalen-automatisch](../.ai/features/.archive/kwartalen-automatisch/spec.md) liet die eis vervallen. Trigger: opdracht 10 (de brug van kwartaalultimo naar peildatum uit opdracht 8).
- [ ] De marge van de jaarsom telt ook ESEF-nil-feiten zonder `decimals` mee (`esef_rounding`), waardoor de marge te klein kan worden en kwartalen onnodig `één bron` blijven; nooit te ruim. Open bevinding R5-F1 (middel) uit run 156. Trigger: een jaarsom die bij Ahold of een ander aandeel onterecht niet sluit.
- [x] `verify-f2.9-live.sh` telt afgeleide nullen ten onrechte onder "RESTEREND ontbrekend" (selecteert op lege `values` in plaats van status `ontbrekend`). Open bevinding R1-F1 (laag) uit run 158. Trigger: de spec verify-kern, die dit script toch ombouwt. Vervallen met de [spec verify-kern](../.ai/features/.archive/verify-kern/spec.md): het script telt geen ontbrekende waarden meer.
- [ ] Bevestiging → Nodig: Toon biedt ook boekjaren zonder verplichte combinaties (bij Ahold 2020) en meldt dan "Geen combinaties bij dit filter", wat leest als ontbrekende gegevens. Toon daar alleen boekjaren met een V-eis, of zeg dat dit boekjaar niet nodig is. Gemeld door Erwin op 19 november. Trigger: de volgende wijziging aan `security-confirmation.tsx`.
- [ ] Env-bestanden van wegwerpprojecten (`verify-lib.sh`, met `AIMM_API_KEY` en databasewachtwoorden) staan in `artifacts/`, wat `rules/security.md` uitsluit; `--acceptatie` gebruikt al een `mktemp`-bestand ([verslag](aimm_implementation_report_phase2.md#bugfix-live-proefdata-in-de-acceptatieomgeving-25-november-2026)). Trigger: de volgende wijziging aan `verify-lib.sh`.
- [ ] Begrippen met "Ahold" in de naam (zoals `vrije_kasstroom_ahold`) generiek benoemen, bijvoorbeeld "volgens de definitie van de onderneming". Trigger: opdracht 10, uiterlijk opdracht 13 (catalogus los van Ahold).
- [ ] Modelvorm voor verzekeraars en banken: waarde uit uitkeerbaar kapitaal (kapitaalgeneratie boven de vereiste solvabiliteit, Solvency II of CET1) en rendement op eigen vermogen tegenover de kosten van eigen vermogen (Damodaran, *Valuing Financial Service Firms*, 2009); waardering, IRR en koopgrens blijven. Volgt op de [bugfix financials-buiten-modelvorm](../.ai/bugfix/.archive/financials-buiten-modelvorm/report.md); aanleiding NN Group. Trigger: besluit Erwin.

Productiedeployment valt buiten deze oplevering. Aanvullende infrastructuur wordt
pas toegevoegd wanneer een concrete behoefte dat rechtvaardigt.
