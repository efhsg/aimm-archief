# Voorstel — de documentketen structureel opzetten

Opgesteld op 6 december 2026 door Claude Code (Claude Opus 5.5), op verzoek van Erwin: "Ik heb het gevoel dat we
dweilen met de kraan open." Herzien op 7 december na een externe review en een meting. Getoetste versie: `main` op
`1001f3b4`. Gelezen: code, migraties, specs en reviews in `artifacts/spec-review/`; aimm-dev alleen gelezen. De meting
liep op een kopie van de aimm-dev-database, die daarna is verwijderd.

**Status:** voorstel, versie 2. B4 is besloten: route A (Erwin, 7 december 2026). De andere besluiten gelden pas na
zijn akkoord.

## Samenvatting

AIMM repareert de documentketen symptoom voor symptoom. Elke reparatie raakt plekken die niemand had gepland, en
pas de review ziet dat. De oorzaak is niet één fout, maar vier ontwerpproblemen. Het zwaarste: een passagenummer in
afgeleide tekst bepaalt nu of een waarde dezelfde blijft, of een keuze telt en of een bron nog klopt. Daardoor
breekt elke verbetering van het uitlezen bewijs dat al vastligt.

Het voorstel heeft drie principes (B1–B3), één productbesluit voor Erwin (B4), vijf modules met elk één eigenaar
(B5) en een vaste volgorde (B6). De meting laat zien dat de voorbewerking de ASML-crash verhelpt en dezelfde cijfers
oplevert. Ze mag pas op bestaande dossiers als B3 het bewijs beschermt.

## Wat er sinds versie 1 veranderde

| Reviewpunt | Uitkomst |
|---|---|
| 1. "Exacte migratie" niet bewezen | Klopt. Oude snapshots blijven onaangeroerd (B3). |
| 2. Heruitlezen laat een keuze nog steeds vervallen | Klopt, en dit miste in versie 1. P2 en B3 zijn herschreven. |
| 3. "193 regels terug te vinden" bewijst de uitkomst niet | Klopt. Nu gemeten met de echte cijferroute en de volledige vraag (Meting). |
| 4. B4 mist de route naar het snapshot | Klopt. B4 is nu een open productbesluit, met de eisen per tekstbegrip. |
| 5. Passages schrappen is een productbesluit; Rapport leest meer dan het snapshot | Klopt. Zie P3 en B4. |
| 6. Specs 14–15 en B5 delen dezelfde code anders in | Klopt. B5 wijst nu per onderdeel één eigenaar aan, passend op 14–15. |

## Aanleiding

1. **Crash.** De eerste analyse van ASML mislukt. De vraag aan Codex is 1.174.634 tekens; Codex neemt er 1.048.576.
   Het SEC 20-F (`asml-20251231.html`) is uitgelezen als 23.585 passages van gemiddeld 59 tekens, en elke passage
   krijgt in de vraag een kader van ongeveer 147 tekens.
2. **Rondjes.** Drie specs op rij liepen vast in specreview 293, met samen acht bevindingen met ernst Hoog. Elke
   oplossing schoof het probleem naar een volgende plek: de tabelcontext, append-only waarnemingen, posities,
   revisies.

## Meting (6 december, kopie van aimm-dev)

Op de kopie zijn de HTML-documenten van ASML opnieuw uitgelezen met een prototype van de voorbewerking:
- de verborgen XBRL-kop valt weg;
- tekst wordt samengevoegd tot hooguit 3.000 tekens;
- het tekstblok direct boven een tabel blijft een eigen passage;
- elke tabel wordt één passage.

| Vraag | Uitkomst |
|---|---|
| Passages | 20-F 2025: van 23.585 naar 2.014; 20-F 2023: van 17.171 naar 1.457 |
| Verhelpt het de crash? | Ja. De volledige vraag van de eerste analyse is 775.572 tekens, en een echte Codex-beurt slaagde in 187 s. |
| Zelfde cijfers? | Ja, op twee na. Cijfers lezen liep per HTML-document vier keer: twee keer op de oude en twee keer op de nieuwe passages, met de echte controle, zonder vast te leggen. Geen geaccepteerde waarde veranderde van getal, valuta of schaal, en er kwam geen schaalfout bij. 20-F 2025: 18 van 20 gelijk, de rest is modelruis. 20-F 2023: 6 van 9 gelijk, met twee systematische verschillen (hieronder). |
| Keuze van tekst | Niet opgelost. Van het 20-F komen alleen de eerste 252 passages in de vraag; het persbericht over 2025 valt weg. |

De twee verschillen in het 20-F 2023:
- **Nieuw geaccepteerd:** bruto schuld zonder leases 2022, 4.260,4 mln EUR.
- **Niet meer geaccepteerd:** eenmalige posten 2021, −229,6 mln EUR. Het model stelt nu 213,7 voor, en de
  regelcontrole wijst dat af.

Welke waarde in het document klopt, is nog niet nagekeken. PDF-documenten zijn niet gemeten; het prototype raakt
alleen HTML.

## Onderliggende problemen

| # | Probleem | Bewijs | Gevolg |
|---|---|---|---|
| P1 | **Evidence doet te veel.** Eén module haalt, normaliseert, leest tekst uit, laat een model cijfers lezen, bevestigt, kiest, maakt snapshots en beheert marktgegevens. | `evidence/api.py` 4.049 regels; de klasse `Evidence` heeft 74 publieke methoden. Het splitsingsplan (specs 13–17) staat open. | Elke wijziging raakt onvoorziene plekken; de review ontdekt ze. |
| P2 | **Een passagenummer is identiteit.** Een vindplaats is "positie N in de laatste uitleesronde". Dat nummer bepaalt vier dingen. | (a) Gelijkheid: `_same_figure` vergelijkt waarde, valuta, **positie** en periode ([api.py:1073](../../backend/src/aimm/evidence/api.py)). Schuift dezelfde regel van passage 40 naar 12, dan trekt de volgende figure-run de oude waarde in als "vervangen", en vervalt de keuze erop ([completeness.py:863](../../backend/src/aimm/evidence/completeness.py)). (b) Bewijs: handmatige waarnemingen en snapshotbronnen bewaren alleen document en positie. (c) Notities: de lezer toetst alleen of het nummer nog bestaat ([use_cases.py:2175](../../backend/src/aimm/application/use_cases.py)). (d) Aanbeveling: elke bron wordt bij opslaan getoetst tegen de actuele extractie ([analysis_decisions.py:65](../../backend/src/aimm/application/analysis_decisions.py)). | Elke verbetering van het uitlezen laat keuzes vervallen, verschuift bewijs en laat notities stil naar andere tekst wijzen. `record_extraction` wist bovendien alle passages, dus een mislukte ronde wist de tekst. |
| P3 | **Er is geen vaste afspraak over tekst in de analyse.** | Het [MVP](../aimm_mvp.md) zegt "een analyse leest alleen het snapshot en de opgeslagen passages"; de [architectuurregel](../../.claude/rules/architecture.md) noemt alleen het snapshot. `aanbevelingspassages` stuurt tot 300.000 tekens mee, gekozen op volgorde. De aanbeveling laat zo nodig zelf rapporten zoeken ([aanbevelingsopdracht.py:62](../../backend/src/aimm/application/aanbevelingsopdracht.py)), terwijl het MVP "nooit een zoekbeurt in de analyse" zegt. | De vraag wordt te groot en de keuze van tekst is willekeurig en niet te controleren. |
| P4 | **Geen doelbeeld voor de keten.** | `ARCHITECTURE.md` beschrijft Evidence als één geheel. Spec 14 zet de PDF- en modeladapters in `sources`; spec 15 zet `html_text` en `figures` in `normalization`. | Elke spec is een losse reparatie, en twee sporen delen dezelfde code verschillend in. |

Rapport is geen probleem. Het leest naast het snapshot ook de run, de aanbeveling en haar citaten
([rapport.py:44](../../backend/src/aimm/application/rapport.py)). Citaten bewaren hun eigen tekst, dus heruitlezen
raakt het rapport niet.

## Afgewezen oplossingen

| Oplossing | Waarom niet |
|---|---|
| Passages in de vraag groeperen of beter begrenzen | Lost alleen de omvang op; P2–P4 blijven. |
| Posities bij opnieuw uitlezen omzetten | Waarnemingen zijn bewust append-only; omzetten vraagt een migratie op juist die tabel. |
| Onveranderlijke extractierevisies | Elke lezer, de figure-run, de snapshots en het scherm moeten de revisie leren kennen. Het bestrijdt P2 aan de verkeerde kant. |
| Alleen een citaat toevoegen aan het bewijs (versie 1) | Lost (b) uit P2 op, maar niet (a), (c) en (d): de keuze vervalt nog steeds. |

## Besluiten

**B1 — De bron is onveranderlijk.** Een document is zijn bestand met SHA-256 en herkomst. Het verandert nooit; een
andere versie is een ander document.

**B2 — Uitgelezen tekst is een herbouwbare index.** Tekst en passages zijn afgeleid van de bron, met een versie. Ze
mogen altijd opnieuw worden gemaakt. Een mislukte ronde laat de vorige tekst staan.

**B3 — Een positie is nooit identiteit.** Vier regels:
1. **Gelijkheid.** Een documentwaarde is dezelfde als document, begrip, periode, waarde en valuta gelijk zijn.
   `_same_figure` laat de positie los. Verschuift alleen de vindplaats, dan blijft de waarneming actief en blijft
   haar keuze staan.
2. **Vindplaats.** Elke nieuwe waarde uit een document bewaart de letterlijke tekst waarop ze rust (regel of
   cellen) en een anker in de bron. Het anker komt uit het onveranderlijke bestand, niet uit de index: bij HTML het
   elementpad, bij PDF de pagina. Het houdt met een volgnummer twee gelijkluidende regels uit elkaar. Cijfers uit een
   figure-run bewaren de tekst al (`figure_line`, `figure_cells`); handmatige waarnemingen, nieuwe snapshotbronnen,
   notitieverwijzingen en aanbevelingsbronnen krijgen tekst en anker.
3. **Controle.** Een notitie of aanbeveling toetst haar bron aan de bewaarde tekst en het anker, niet aan het
   positienummer. Klopt de tekst niet meer, dan zegt het scherm dat; het wijst niet stil naar andere tekst.
4. **Oude snapshots blijven onaangeroerd.** Hun inhoud en vingerafdruk veranderen niet. Een historische aanvulling
   met tekst verschijnt alleen als de herkomst aantoonbaar is: de extractie is gereed en de waarneming is vastgelegd
   na de laatste uitleesronde van haar document. Anders meldt het scherm "citaat ontbreekt". Op aimm-dev geldt de
   herkomst vandaag voor alle waarnemingen; de migratie moet dat zelf aantonen.

**B4 — Tekst in de analyse: route A, alleen het snapshot.** Besloten door Erwin op 7 december 2026. De twee routes
die voorlagen:

| | A — Alleen het snapshot | B — Snapshot en opgeslagen passages (MVP nu) |
|---|---|---|
| Wat | Wat de analyse uit tekst nodig heeft (guidance, dividend- en kapitaalbeleid, belangrijkste risico's), wordt een catalogusbegrip met citaat in het snapshot. `aanbevelingspassages` en de 300.000-grens vervallen. | De analyse krijgt naast het snapshot een vaste selectie passages. |
| Nodig | Per tekstbegrip vastleggen **wat** wordt bewaard (tekst met citaat, of een getal: `dividend_inkoopbeleid` heeft nu eenheid `fractie`), **vanaf welke publicatiedatum** het geldt (guidance: laatste en vorige versie) en **wanneer** het meetelt. Een tekst uit één bron moet zonder keuze in het snapshot kunnen; nu weigert de waarnemingsroute vrije tekst ([api.py:1259](../../backend/src/aimm/evidence/api.py)), en "één bron" zonder keuze valt eruit ([completeness.py:928](../../backend/src/aimm/evidence/completeness.py)). | Een vaste, controleerbare regel voor welke passages meegaan (per document en sectie, op de peildatum) en een grens die nooit de modelinvoer overschrijdt. |
| Voordeel | Eén route; elke informatiebehoefte is een begrip, zoals het MVP al eist; Bevestiging toont wat de analyse gebruikt. | Kleiner om te bouwen; de analyse ziet ook tekst die niemand vooraf als begrip had bedacht. |
| Nadeel | Meer werk vooraf; een behoefte die nog geen begrip is, ziet de analyse niet. | Twee routes naar de analyse; de selectie blijft een keuze die niemand bevestigt. |

In beide routes geldt hetzelfde:
- **Verzamelen gebeurt vóór het snapshot, nooit in de analyse.** De extra zoekbeurt in de aanbeveling vervalt.
- **Een aanbevelingsbron wordt getoetst** tegen haar tekst en anker (B3).
- **De architectuurregel en het MVP** krijgen dezelfde zin.

**Waarom route A:** die volgt de bestaande MVP-regel "elke informatiebehoefte is een begrip" en laat één route
over. Route B blijft een selectie die niemand bevestigt. In het MVP vervalt "en de opgeslagen passages".

**B5 — Vijf modules, elk onderdeel één eigenaar.** De modules volgen de stappen uit [CLAUDE.md](../../CLAUDE.md#principes).
Application stelt samen; de modules importeren elkaar niet, behalve de contracten.

| Module | Taak | Onderdelen (nu in `evidence`) | Spec |
|---|---|---|---|
| **Bronnen** (`aimm.sources`) | Ophalen en onveranderlijk bewaren | adapters `eodhd`, `esef` (ruwe feiten), `web`, `files` | 14, zonder `pdf_text` en de modeladapters |
| **Documenttekst** | Van bron naar tekst: voorbewerking, anker, versie; deterministisch, zonder model | `html_text.py`, adapter `pdf_text` | nieuw; `html_text` gaat uit 15 |
| **Documentextractie** | Van tekst en leesbehoefte naar voorstellen met citaat, getoetst tegen de tekst; het model achter een poort | `figures.py`, `FigureReader`, adapters `codex`, `claude`, `figure_prompt`, `report_prompt` | nieuw; `figures` gaat uit 15, de modeladapters gaan uit 14 |
| **Normalisatie** (`aimm.normalization`) | Ruw naar genormaliseerd, catalogus en bevestigingsregels; zuiver | `normalization.py`, `catalog.py`, `completeness.py`, `market.py`, `actualiteit.py` | 15, zonder `html_text` en `figures` |
| **Evidence** | Opslaan: documenten, waarnemingen (append-only), keuzes, snapshots, citaten | adapter `postgres`, de facades | 13, 16 en 17 |

Analytics leest alleen het snapshot. Rapport leest daarnaast run, aanbeveling en
citaten. Specs 14 en 15 worden op deze tabel bijgewerkt voordat een van beide sporen begint.

**B6 — Volgorde.** Elke spec noemt welke stap hij zet en wordt daarop getoetst.

| # | Stap | Wat Erwin daarna ziet |
|---|---|---|
| 1 | Doelbeeld in `ARCHITECTURE.md` (sectie Documentketen), MVP en architectuurregel gelijk op route A (B4), specs 14 en 15 bijgewerkt (B5) | niets op het scherm |
| 2 | **Bescherming (B3):** gelijkheid zonder positie, tekst en anker bij nieuwe waarden, snapshotbronnen, notities en aanbevelingsbronnen; oude snapshots ongewijzigd | dezelfde vindplaatsen; "citaat ontbreekt" waar de herkomst niet vaststaat |
| 3 | **Documenttekst met voorbewerking**, en daarna bestaande documenten opnieuw uitgelezen. Vooraf nakijken: de twee verschillen in het 20-F 2023. | het 20-F van ASML in ongeveer 2.000 in plaats van 23.585 passages; de eerste analyse van ASML start weer; keuzes blijven staan |
| 4 | **Tekstbegrippen (B4, route A):** per begrip wat, vanaf welke publicatiedatum en wanneer het telt; `aanbevelingspassages`, de 300.000-grens en de extra zoekbeurt vervallen | guidance en dividendbeleid met citaat in Bevestiging, en de analyse noemt ze als bron |

Het splitsingsplan 13–17 loopt als eigen spoor mee, alleen structuur, na stap 1.

Versie 1 had nog een stap "Documentextractie met secties en leesvolgorde". Die vervalt. De meting laat zien dat
cijfers lezen zonder secties dezelfde cijfers geeft. Een leesvolgorde die vroeg stopt, kan bovendien een preciezer
of strijdig bedrag later in het document missen.

## Gevolgen en risico's

- **De ASML-analyse wacht tot stap 3,** en stap 3 wacht op stap 2. Een tussenoplossing laat P2 staan: heruitlezen
  zou nu keuzes laten vervallen.
- **Stap 2 vraagt een migratie** op append-only tabellen: een kolom toevoegen voor tekst en anker. Oude rijen worden
  alleen aangevuld waar de herkomst aantoonbaar is (B3.4).
- **Een tekstbegrip heeft geen tweede bron.** De controle is het letterlijke citaat met anker. Daarom moet
  "één bron" voor zulke begrippen zonder keuze kunnen tellen. Dat is een nieuwe bronregel en hoort bij stap 4.
- **Meer modules betekent meer grenzen.** Daar staat tegenover dat een wijziging aan het uitlezen dan alleen
  Documenttekst raakt.

## Besluiten voor Erwin

1. ~~B4: route A of route B?~~ Route A (7 december 2026).
2. Akkoord met B1–B3, B5 en B6, zodat stap 1 kan beginnen?

## Bronnen

- [Bugfix Codex-melding](../../.ai/bugfix/.archive/codex-melding-zichtbaar/report.md),
  [spec 48](../../.ai/features/.archive/48-een-bron-voor-begrippen/spec.md) en de
  [todo, Documentextractie](../aimm_todo.md).
- **Specreviews:** `artifacts/spec-review/49-voorbewerking-documenten/review_1` en `review_2`, en
  `artifacts/spec-review/49-extractierevisies-onveranderlijk/review_1` (lokaal, niet in Git).
- **Externe review van versie 1:** 6 december, zes punten, in het gesprek met Erwin.
- **Splitsingsplan:** [13](../../.ai/features/13-evidence-opslag-interfaces/spec.md),
  [14](../../.ai/features/14-bronnen-module/spec.md), [15](../../.ai/features/15-normalisatie-module/spec.md),
  [16](../../.ai/features/16-analyse-uit-evidence/spec.md), [17](../../.ai/features/17-evidence-facades/spec.md).
- **Meting:** prototype en uitkomsten in de scratchpad van de sessie, niet bewaard; de getallen staan hierboven.
