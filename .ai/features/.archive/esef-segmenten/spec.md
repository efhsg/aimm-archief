# Underlying bedrijfsresultaat uit de ESEF-segmenttoelichting

**Doel:** `underlying_bedrijfsresultaat` (V, per boekjaar) komt automatisch uit de
segmenttoelichting van de gedeponeerde ESEF-filing, zonder handmatige stap, document of
modelbeurt. Bij Ahold vult dat de laatste ontbrekende V-combinatie: boekjaar 2021.
**Vereiste kwaliteit:** begrip, periode en herkomst exact: het groepstotaal van de regel
"underlying operating income" in de segmenttabel van dat boekjaar. Een segmentcel, een ander
jaar of een buurregel telt nooit; bij twijfel geen waarneming.
**Aanleiding:** alleen-lezen telling op `aimm-dev` (19 november 2026, `a31d46f`): Nodig 126 van
127; alleen underlying 2021 ontbreekt. ESEF tagt underlying niet los. De filing over boekjaar 2022
(`aholddelhaize-2023-01-01-en.json`) bevat in
`ifrs-full:DisclosureOfEntitysReportableSegmentsExplanatory` per boekjaar één tabel met de
regels "Operating income (loss)" 2.231, 1.209, (119), 3.320 en "Underlying operating income
(loss)" 2.150, 1.306, (125), **3.331** (2021), en 2.605, 1.173, (10), 3.768 en 2.603, 1.131, (6),
**3.728** (2022). Het getagde `ifrs-full:ProfitLossFromOperatingActivities` is 3.320 voor
2021 en 3.768 voor 2022. Zelfde patroon als het gewogen aantal aandelen uit het EPS-blok.
**Sluit:** geen acceptatie-ID; voorwaarde voor "Ahold tot een snapshot".
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Resultaat

1. **Blok bewaren.** De ESEF-adapter bewaart ook het segmenttekstblok ongewijzigd in de ruwe
   levering; de techstack noemt het als tweede uitzondering naast het EPS-blok.
2. **Afleiding in de normalisatie.** Per boekjaar P van de filing met een getagd, niet-dimensionaal
   `ProfitLossFromOperatingActivities`:
   - de tabel van P is de enige tabel in het blok met een regel "operating income" waarvan de
     laatste cel binnen de afronding gelijk is aan dat getagde bedrag;
   - in die tabel is de regel "underlying operating income" de waarde, als haar laatste cel gelijk
     is aan de som van de cellen ervoor (haakjes negatief) en de schaal uit de tabelkop komt
     ("€ million");
   - anders, of bij meer dan één kandidaat, geen waarneming. Een fout in het blok raakt de
     getagde feiten nooit.
   De waarneming is een ESEF-waarde voor P, met filing, tekstblok en tabel als vindplaats;
   `REPORT_NORMALIZATION_VERSION` + 1. Een vergelijkend jaar volgt de bestaande regel voor
   herpresentatie (laatste filing). Hergebruik de tabelparser van het EPS-blok (`_columns`,
   `_TableCells`) en het adapterfilter voor bewaarde blokken; geen tweede HTML-parser. De
   catalogus blijft ongewijzigd (versie 13): bron `D` blokkeert geen ESEF-waarde.
3. **Bestaande dossiers zonder handmatige stap.** Een gewone ESEF-import haalt een filing opnieuw
   op als de normalisatieversie van haar laatste geslaagde import lager is dan de huidige; anders
   geldt de gewone actualiteitsregel (30 dagen).

## Buiten deze opdracht

Andere tekstblokken, andere regels of segmentcijfers uit dit blok, en de documentroute.

## Meetbare acceptatie

1. Fixture met het echte Ahold-segmentblok en de getagde bedragen: 3.331 mln EUR voor 2021 en
   3.728 mln EUR voor 2022.
2. Faalgevallen geven geen waarneming en laten de getagde feiten intact: een laatste cel die niet
   de som is, geen tabel bij het getagde bedrijfsresultaat, twee passende tabellen.
3. Een filing waarvan de laatste geslaagde import een lagere normalisatieversie heeft, wordt bij
   een gewone import binnen 30 dagen opnieuw opgehaald; een tweede import haalt niets op en geeft geen dubbele waarnemingen.
4. Live bij Ahold zonder document. De stack is bij aanvang leeg, afgezien van een eventueel
   demo-aandeel. Importeer EODHD en ESEF en bevestig de boekjaarkalender 2020–2025.
   Bevestiging toont underlying 2021 = 3.331 en 2022 = 3.728 mln EUR met ESEF als bron,
   en een nieuw snapshot bevat underlying 2021.

## Beoordeelbare acceptatie

- Geen schermwijziging.

## Beschermde invarianten

- Een snapshot verandert nooit; bestaande keuzes en waarnemingen blijven gelden.
- Geen snapshot- of leespad doet een webrequest.
- Getagde ESEF-feiten en de documentroute veranderen niet.

## Acceptatietest eigenaar

1. De agent draait de live-proef van Meetbare acceptatie 4 op de branchcode, met
   `EODHD_API_KEY` uit de `.env` van de worktree. Verwacht: exit 0; het verslag noemt per jaar
   waarde, filing en tabel, en de snapshotwaarde van 2021.
