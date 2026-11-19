# Underlying bedrijfsresultaat uit de ESEF-segmenttoelichting

**Doel:** `underlying_bedrijfsresultaat` (V, per boekjaar) komt automatisch uit de
segmenttoelichting van de gedeponeerde ESEF-filing, zonder handmatige stap en zonder PDF.
Bij Ahold vult dat de laatste ontbrekende V-combinatie: boekjaar 2021.
**Vereiste kwaliteit:** begrip, periode en herkomst exact: het groepstotaal van de regel
"underlying operating income" in de tabel van dat boekjaar, met filing, tekstblok en passage als
vindplaats. Een segmentcel, een ander jaar of een buurregel telt nooit.
**Aanleiding:** alleen-lezen telling op `aimm-dev` (19 november 2026, `a31d46f`): Nodig 126 van
127; alleen underlying 2021 ontbreekt. ESEF tagt underlying niet los, maar de filing over boekjaar
2022 (`aholddelhaize-2023-01-01-en.json`) bevat in
`ifrs-full:DisclosureOfEntitysReportableSegmentsExplanatory` twee tabellen onder de koppen
"Segment reporting 2022" en "Segment reporting 2021", elk met een koprij "€ million … Ahold
Delhaize Group" en de regel "Underlying operating income (loss)": 2.603, 1.131, (6), **3.728** en
2.150, 1.306, (125), **3.331**. Gestructureerde bron vóór documenten
([workflow](../../../.claude/rules/workflow.md#ontwikkelcyclus)).
**Sluit:** geen acceptatie-ID; voorwaarde voor "Ahold tot een snapshot".
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Resultaat

1. **Segmentdocument bij elke ESEF-import.** De ESEF-adapter bewaart ook dit tekstblok,
   ongewijzigd (tweede uitzondering naast het EPS-blok in de techstack). Elke ESEF-import, ook
   zonder nieuwe filing, zorgt dat elk bewaard segmentblok als HTML-document in het dossier
   staat: brontype `jaarverslag`, één document per inhoud (SHA-256), met elke filing als
   herkomst. Een bewaarde levering van vóór deze opdracht, zonder het blok, haalt de import
   eenmalig opnieuw op. Een mislukte documentopslag krijgt een reden in de importuitkomst; de
   volgende import vult haar aan.
2. **Automatisch lezen, in elke volgorde.** Het segmentdocument wordt gelezen na extractie en
   opnieuw na elke bevestiging van de boekjaarkalender, zolang een boekjaar zonder bruikbare
   underlying-waarde bestaat. De vraag bevat alleen `underlying_bedrijfsresultaat` per boekjaar.
   De onderneming volgt uit de LEI van de filing, niet uit de naam op de eerste passage.
3. **Getalcontrole voor deze tabel.** Een tabel is één passage, samen met de kop direct ervoor.
   Naast de bestaande controle geldt: het jaar van het boekjaar staat in die kop, en het getal is
   de laatste cel van zijn regel en gelijk aan de som van de cellen ervoor (2.150 + 1.306 − 125 =
   3.331). Anders telt het voorstel niet, met reden.
4. **Bronregels ongewijzigd.** Een segmentwaarde is een documentwaarde (`esef-leidend-5`). Twee
   ongelijke documentwaarden voor dezelfde combinatie geven het bestaande conflict; er komt geen
   nieuwe voorrang. Bestaande keuzes en snapshots blijven gelden.

## Buiten deze opdracht

Andere ESEF-tekstblokken en andere begrippen uit het segmentdocument; voorrang van de laatste
filing tussen documentwaarden; een nieuwe HTTP-route.

## Meetbare acceptatie

1. Fixture met het echte Ahold-segmentblok: lezen geeft 3.331 mln EUR voor 2021 en 3.728 mln EUR
   voor 2022. Een voorstel met een segmentcel (2.150), het andere jaar of "Operating income"
   (3.320) telt niet.
2. Een tweede import maakt geen tweede document; een filing zonder blok geeft geen document en
   geen fout; een bewaarde levering zonder blok wordt bij de volgende import aangevuld.
3. Kalender bevestigd vóór de ESEF-import en kalender bevestigd erna: beide geven een bruikbare
   2021-waarde, zonder handmatige stap.
4. Live bij Ahold vanaf een lege stack, zonder handmatig toegevoegd document: EODHD en ESEF
   importeren, boekjaarkalender 2020–2025 bevestigen, wachten op de afgeronde figure-run.
   Bevestiging toont 2021 = 3.331 en 2022 = 3.728 mln EUR met filing en passage, en een nieuw
   snapshot bevat underlying 2021.

## Beoordeelbare acceptatie

- In Documenten is het segmentdocument herkenbaar als ESEF-toelichting met boekjaar
  ([ui.md](../../../.claude/rules/ui.md)).

## Beschermde invarianten

- Een snapshot verandert nooit; bestaande keuzes en waarnemingen blijven gelden.
- Geen snapshot- of leespad doet een webrequest; het document komt uit de bewaarde levering.
- Toegang en afwijzingen van de bestaande routes blijven gelijk; een filing met een andere LEI
  levert geen document.
- Andere documenten houden hun naamcontrole en getalcontrole.

## Acceptatietest eigenaar

1. De agent draait de live-proef van Meetbare acceptatie 4 op de branchcode, met
   `EODHD_API_KEY` en `CLAUDE_CODE_OAUTH_TOKEN` uit de `.env` van de worktree. Verwacht: exit 0;
   het verslag noemt per jaar waarde, filing en passage, en de snapshotwaarde van 2021.
