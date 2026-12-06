# Voorstel — de documentketen structureel opzetten

Opgesteld op 6 december 2026 door Claude Code (Claude Opus 5.5), op verzoek van Erwin: "Ik heb het gevoel dat we
dweilen met de kraan open." Getoetste versie: `main` op `184af350`. Gelezen: code, migraties, specs en reviews in
`artifacts/spec-review/`; aimm-dev alleen gelezen. Geen tests gedraaid.

**Status:** voorstel. De besluiten B1–B6 gelden pas na akkoord van Erwin.

## Samenvatting

AIMM repareert de documentketen symptoom voor symptoom. Elke reparatie raakt plekken die niemand had gepland, en
pas de review ziet dat. De oorzaak is niet één fout, maar vier ontwerpproblemen: Evidence doet te veel, bewijs hangt
aan afgeleide tekst, ruwe documenttekst gaat buiten het snapshot om de analyse in, en er is geen doelbeeld voor de
keten. Het voorstel: vier principes (B1–B4), vier modules met elk één taak (B5) en een vaste volgorde (B6). Eerst dit
doelbeeld, daarna pas specs, die er elk één stap naartoe zetten.

## Aanleiding

1. **Crash.** De eerste analyse van ASML mislukt. De vraag aan Codex is 1.174.634 tekens; Codex neemt er 1.048.576.
   De oorzaak: het SEC 20-F (`asml-20251231.html`) is uitgelezen als 23.585 passages van gemiddeld 59 tekens, en
   elke passage krijgt in de vraag een kader van ongeveer 147 tekens. De
   [bugfix](../../.ai/bugfix/.archive/codex-melding-zichtbaar/report.md) maakt de oorzaak nu zichtbaar.
2. **Meting.** Een prototype op kopieën van de 32 documenten van ASML en Ahold liet zien:
   - samenvoegen en verborgen XBRL weglaten brengt het 20-F naar 466 tot 1.479 passages;
   - alle 193 cijfers die het model eerder las, blijven terug te vinden;
   - bij jaarverslagen is ongeveer twee derde van de tekst duurzaamheid, governance en beloning, die cijfers lezen
     niet nodig heeft.
3. **Rondjes.** Drie specs op rij liepen vast in specreview 293, met samen acht bevindingen met ernst Hoog:
   - voorbewerking, versie 1 (`review_1`): samenvoegen breekt de tabelcontext van cijfers lezen, en posities omzetten
     vraagt een migratie;
   - voorbewerking, versie 2 (`review_2`): waarnemingen zijn append-only, en de schaalcontrole verzwakt;
   - onveranderlijke extractierevisies: citeren, zoeken, cijfers lezen, snapshots en het scherm kennen geen revisie.

   Elke oplossing schoof het probleem naar een volgende plek.

## Onderliggende problemen

| # | Probleem | Bewijs | Gevolg |
|---|---|---|---|
| P1 | **Evidence doet te veel.** Eén module haalt (EODHD, ESEF, documenten), normaliseert, leest tekst uit, laat een model cijfers lezen, bevestigt, kiest, maakt snapshots en beheert marktgegevens. | `evidence/api.py` 4.049 regels, PostgreSQL-adapter 2.414; de klasse `Evidence` heeft 74 publieke methoden. Het splitsingsplan (specs 13–17) staat open in de todo. | Elke wijziging raakt onvoorziene plekken; de review ontdekt ze. |
| P2 | **Bewijs hangt aan afgeleide tekst.** Een vindplaats is "positie N in de laatste uitleesronde". | `record_extraction` wist alle passages en schrijft nieuwe; 193 cijferwaarden en 15 handmatige waarnemingen en de snapshotbronnen wijzen naar document en positie. Alleen citaten (9) bewaren hun eigen tekst. | Elke verbetering van het uitlezen verschuift het bewijs; een mislukte ronde wist de tekst. |
| P3 | **Ruwe documenttekst gaat buiten het snapshot om de analyse in.** | `aanbevelingspassages` stuurt tot 300.000 tekens passagetekst mee in de vraag van de eerste analyse en de aanbeveling; bij ASML viel het persbericht over 2025 weg en het begin van het 20-F kwam erin. | De vraag wordt te groot, de keuze van tekst is willekeurig en niet te controleren. Het botst met de regel "een analyse leest alleen het snapshot" ([architectuur](../../.claude/rules/architecture.md)). |
| P4 | **Geen doelbeeld voor de keten.** | `ARCHITECTURE.md` beschrijft Evidence als één geheel; de specs 13–17 noemen de documentketen niet. | Elke spec is een losse reparatie; de samenhang komt pas in de review. |

## Afgewezen oplossingen

| Oplossing | Waarom niet |
|---|---|
| Passages in de vraag groeperen of beter begrenzen | Lost alleen de omvang op; P2–P4 blijven. Het is een tussenstap op een route die verdwijnt. |
| Posities bij opnieuw uitlezen omzetten | Waarnemingen zijn bewust append-only; omzetten vraagt een migratie op juist die tabel en botst met eerdere besluiten. |
| Onveranderlijke extractierevisies | Juist van idee, maar elke lezer, de figure-run, de snapshots en het scherm moeten de revisie leren kennen. Het bestrijdt P2 aan de verkeerde kant. |
| Opnieuw uitlezen en de figure-run laten vervangen (bestaand mechanisme) | Werkt vandaag (0 keuzes op aimm-dev), maar laat P2 staan; bij elke volgende verbetering speelt het weer. |

## Besluiten

**B1 — De bron is onveranderlijk.** Een document is zijn bestand met SHA-256 en herkomst. Het verandert nooit; een
andere versie is een ander document.

**B2 — Uitgelezen tekst is een herbouwbare index.** Tekst, passages en secties zijn afgeleid van de bron, met een
versie. Ze mogen altijd opnieuw worden gemaakt. Niets dat blijvend is (waarneming, keuze, snapshot, citaat) verwijst
er voor zijn betekenis naar.

**B3 — Bewijs draagt zijn eigen citaat.** Elke waarde uit een document bewaart de letterlijke tekst waarop ze rust
(de regel of cellen) en een anker in de bron: document, pagina of locator. Een positie in de index helpt bij het
tonen, maar is niet de identiteit. Cijfers uit een figure-run hebben dat al (`figure_line`, `figure_cells`), net als
citaten; handmatige waarnemingen en snapshotbronnen krijgen het. Daarna is opnieuw uitlezen onschadelijk.

**B4 — De analyse leest alleen het snapshot.** Wat een analyse uit tekst nodig heeft (guidance, dividend- en
kapitaalbeleid, belangrijkste risico's), is een catalogusbegrip met citaat. Die begrippen bestaan al in de catalogus
(`guidance`, `dividend_inkoopbeleid`). De aanbevelingspassages en hun grens van 300.000 tekens vervallen. Wat in de
catalogus staat, bepaalt de code; het model mag buiten de catalogus alleen een signaal geven, dat niet verder gaat.

**B5 — Vier modules in de documentketen, elk met één taak en één publieke API.** Ze volgen de vijf stappen uit
[CLAUDE.md](../../CLAUDE.md#principes). Application stelt samen; de modules importeren elkaar niet.

| Stap | Module | Taak | Bestaand |
|---|---|---|---|
| Halen | **Bronnen** | EODHD, ESEF en documenten (upload, URL) ophalen en onveranderlijk bewaren | spec 14, uit te breiden met documenten |
| Normaliseren | **Documenttekst** | bron naar tekst, voorbewerking en secties; deterministisch, met versie, herbouwbaar; zonder model | nu verspreid over `html_text.py`, de PDF-adapter en `DocumentReader` |
| Normaliseren | **Documentextractie** | tekst en leesbehoefte naar voorstellen met citaat; eerst de relevante secties, de rest alleen voor wat ontbreekt; model achter een poort | groeit uit `FigureReader` en `figures.py` |
| Opslaan | **Evidence** | waarnemingen met citaat (append-only), Bevestiging en bronregels, keuzes, snapshots, catalogus | blijft, en wordt kleiner |

Analytics en Rapport veranderen niet van taak: ze lezen alleen het snapshot. De gestructureerde normalisatie
(spec 15) valt buiten de documentketen en blijft in het splitsingsplan.

**B6 — Eerst het doelbeeld, dan kleine specs in deze volgorde.** Elke spec noemt welke stap hij zet en wordt
daarop getoetst.

| # | Stap | Wat Erwin daarna ziet |
|---|---|---|
| 1 | Dit voorstel vastleggen in `ARCHITECTURE.md` (sectie Documentketen); de concepten voor spec 49 en 50 vervallen | niets op het scherm |
| 2 | **Citaat als bewijs (B3):** handmatige waarnemingen en snapshotbronnen bewaren hun tekst; vindplaatsen worden getoond vanuit het citaat | dezelfde vindplaatsen, nu ook na opnieuw uitlezen |
| 3 | **Documenttekst als module, met voorbewerking:** verborgen XBRL weg, tekst samengevoegd, elke tabel één passage met haar kop erboven; bestaande documenten opnieuw uitgelezen | het 20-F van ASML in honderden in plaats van 23.585 passages; de eerste analyse van ASML start weer |
| 4 | **Documentextractie met secties en leesvolgorde** | cijfers lezen bij jaarverslagen sneller, met dezelfde cijfers |
| 5 | **Tekstbegrippen (B4)** | guidance en dividendbeleid met citaat in Bevestiging; de analyse noemt ze als bron |

Het splitsingsplan 13–17 wordt bijgewerkt naar dit doelbeeld en loopt als eigen spoor mee, alleen structuur.

## Gevolgen en risico's

- **De ASML-analyse wacht tot stap 3.** Er komt geen tussenoplossing, omdat die P2 en P3 laat staan.
- **Stap 2 vraagt een migratie** op append-only tabellen, alleen om een kolom toe te voegen en eenmalig te vullen
  uit de huidige tekst. Dat kan nu exact, omdat elke positie nog naar de enige bewaarde tekst wijst.
- **Een tekstbegrip heeft geen tweede bron.** De controle is het letterlijke citaat, dat AIMM tegen de bron toetst;
  zo'n begrip blijft "één bron".
- **Meer modules betekent meer grenzen.** Daar staat tegenover dat een wijziging aan het uitlezen dan alleen
  Documenttekst raakt.

## Vragen aan de reviewer

1. Dekken P1–P4 de rondjes van 6 december, of mist er een oorzaak?
2. Is B3 uitvoerbaar zonder dat het snapshot zijn onveranderlijkheid verliest?
3. Is de grens tussen Documenttekst (zonder model) en Documentextractie (met model) de juiste snede?
4. Moet stap 2 vóór stap 3, of kan de voorbewerking eerder zonder P2 te raken?
5. Botst iets met `ARCHITECTURE.md`, de [codestandaard](../../.claude/rules/coding-standards.md) of de specs
   13–17?

## Bronnen

- [Bugfix Codex-melding](../../.ai/bugfix/.archive/codex-melding-zichtbaar/report.md),
  [spec 48](../../.ai/features/.archive/48-een-bron-voor-begrippen/spec.md) en de
  [todo, Documentextractie](../aimm_todo.md).
- Specreviews: `artifacts/spec-review/49-voorbewerking-documenten/review_1` en `review_2`,
  `artifacts/spec-review/49-extractierevisies-onveranderlijk/review_1` (lokaal, niet in Git).
- Splitsingsplan: [13](../../.ai/features/13-evidence-opslag-interfaces/spec.md),
  [14](../../.ai/features/14-bronnen-module/spec.md), [15](../../.ai/features/15-normalisatie-module/spec.md),
  [16](../../.ai/features/16-analyse-uit-evidence/spec.md), [17](../../.ai/features/17-evidence-facades/spec.md).
- Meting van 6 december op kopieën van aimm-dev: prototype in de scratchpad van deze sessie, niet bewaard; de
  getallen staan hierboven.
