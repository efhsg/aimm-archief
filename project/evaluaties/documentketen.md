# Voorstel — de documentketen structureel opzetten

Opgesteld op 6 december 2026 door Claude Code (Claude Opus 5.5), op verzoek van Erwin: "Ik heb het gevoel dat we
dweilen met de kraan open." Herzien op 7 december na twee externe reviews en een meting. Getoetste versie: `main`
op `a1f3fa1d`. Gelezen: code, migraties, specs en reviews in `artifacts/spec-review/`; aimm-dev alleen gelezen. De meting
liep op een kopie van de aimm-dev-database, die daarna is verwijderd. Versie 4 (10 december) is getoetst op correct,
consistent, DRY, YAGNI en KISS tegen `main` op `cc45be30`.

**Status:** besloten, versie 4. B4 (route A) op 7 december 2026, B1–B3, B5 (als doelbeeld) en B6 op 10 december 2026,
beide door Erwin. Het doelbeeld staat in [ARCHITECTURE.md](../../ARCHITECTURE.md#documentketen).

Voor de fysieke opsplitsing van Evidence vervangt de [review van 15 december](vijf-stappen.md#bouwvolgorde)
de oude planning en de verwijzingen naar facades hieronder.

## Samenvatting

AIMM repareert de documentketen symptoom voor symptoom. Elke reparatie raakt plekken die niemand had gepland, en
pas de review ziet dat. De oorzaak is niet één fout, maar vier ontwerpproblemen. Het zwaarste: een passagenummer in
afgeleide tekst bepaalt nu of een waarde dezelfde blijft, of een keuze telt en of een bron nog klopt. Daardoor
breekt elke verbetering van het uitlezen bewijs dat al vastligt.

Het voorstel heeft drie principes (B1–B3), één productbesluit voor Erwin (B4), vijf modules met elk één eigenaar
(B5) en een vaste volgorde (B6). De meting laat zien dat de voorbewerking de ASML-crash verhelpt en dezelfde cijfers
oplevert. Ze mag pas op bestaande dossiers als B3 het bewijs beschermt.

## Wat er sinds versie 1 veranderde

Versie 2, na de eerste review:

| Reviewpunt | Uitkomst |
|---|---|
| 1. "Exacte migratie" niet bewezen | Klopt. Oude snapshots blijven onaangeroerd (B3). |
| 2. Heruitlezen laat een keuze nog steeds vervallen | Klopt, en dit miste in versie 1. P2 en B3 zijn herschreven. |
| 3. "193 regels terug te vinden" bewijst de uitkomst niet | Klopt. Nu gemeten met de echte cijferroute en de volledige vraag (Meting). |
| 4. B4 mist de route naar het snapshot | Klopt. B4 is nu een open productbesluit, met de eisen per tekstbegrip. |
| 5. Passages schrappen is een productbesluit; Rapport leest meer dan het snapshot | Klopt. Zie P3 en B4. |
| 6. Specs 08–09 en B5 delen dezelfde code anders in | Klopt. B5 wijst nu per onderdeel één eigenaar aan, passend op 08–09. |

Versie 3, na de tweede review (van B1–B3, B5 en B6):

| Reviewpunt | Uitkomst |
|---|---|
| Een keuze en het snapshot vergelijken het bronpad ("bestand passage 40") | Klopt. Een keuze hangt nu aan het waarneming-ID (B3.2). |
| Afgewezen cijfers linken naar een oud nummer | Klopt. Zie B3.4. |
| Een notitie bewaart bij het schrijven alleen document en nummer | Klopt. Zie B3.3. |
| Een cijferrun kan tekst van vóór een heruitlezing vastleggen | Klopt; dat is ook nu al een fout. Zie B3.5. |
| Een som heeft een anker per cel nodig; platte tekst ook een anker | Klopt. Zie B3.3. |
| B2: de start van een uitleesronde wist al status, versie en aantal | Klopt. B2 is aangescherpt. |
| B5: Documenttekst legt de tabelopbouw vast; de rapportzoeker hoort bij Bronnen | Klopt. B5 is aangepast. |
| De twee ASML-verschillen | Nagekeken in het 20-F; ze komen niet door de voorbewerking (Meting). |

Versie 4, na toetsing aan de principes (Erwin, 10 december). Aanleiding: run 435 startte de broncontrole-opdracht
vóór stap 2, omdat de todo de volgorde van B6 niet volgde.

| Bevinding | Uitkomst |
|---|---|
| B3.1 werkt de vindplaats van een append-only waarneming bij; "posities omzetten" is afgewezen | De nieuwe vindplaats komt in een bijtabel, zoals `figure_redeliveries` nu een herlevering vastlegt (B3.1). |
| Stap 2 bundelt vijf regels, een migratie en vier schermen | Gesplitst in 2a en 2b (B6). |
| Een historisch citaat vraagt bewijs dat niemand nodig heeft | Vervallen: bij oude snapshots altijd "citaat ontbreekt" (B3). |
| Stap 1 werkt specs 08 en 09 bij voordat hun spoor start | Vervallen uit stap 1; ze worden bijgewerkt als hun spoor start (B5). |
| B5 en de specs 07–11 splitsen Evidence elk op hun eigen manier | B5 is het doelbeeld; het opsplitsen zelf is een eigen besluit (B5). |
| Een anker uit het bestand vraagt een parser met bronposities per regel en cel | Vervallen: de vindplaats is de passage met de bewaarde tekst; bij een PDF de pagina (B3.3, KISS en YAGNI). |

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

Nagekeken in het 20-F 2023 op sec.gov (7 december). Geen van beide verschillen komt door de voorbewerking; beide
wijzen op een begrip dat de catalogus niet scherp genoeg definieert:
- **4.260,4** is de langlopende schuld: 746,2 kortlopend deel plus 3.514,2 langlopend deel. Volgens de leasetoelichting
  staan leases deels in juist deze regels (leaseverplichtingen 2022: 199,1). "Zonder leases" is voor dit getal dus
  niet aangetoond.
- **−229,6** is de som van twee correcties in het kasstroomoverzicht: −213,7 winst op de verkoop van onderdelen van
  Berliner Glas en −15,9 winst bij afstoting. Of het begrip 213,7 of 229,6 telt, en met welk teken, legt de catalogus
  niet vast.

Beide gaan als catalogusvraag naar de [todo](../aimm_todo.md); ze houden stap 3 niet tegen. PDF-documenten zijn niet
gemeten; het prototype raakt alleen HTML.

## Onderliggende problemen

| # | Probleem | Bewijs | Gevolg |
|---|---|---|---|
| P1 | **Evidence doet te veel.** Eén module haalt, normaliseert, leest tekst uit, laat een model cijfers lezen, bevestigt, kiest, maakt snapshots en beheert marktgegevens. | `evidence/api.py` 4.049 regels; de klasse `Evidence` heeft 74 publieke methoden. Het splitsingsplan (specs 07–11) staat open. | Elke wijziging raakt onvoorziene plekken; de review ontdekt ze. |
| P2 | **Een passagenummer is identiteit.** Een vindplaats is "positie N in de laatste uitleesronde". Dat nummer bepaalt zes dingen. | (a) Gelijkheid: `_same_figure` vergelijkt waarde, valuta, **positie** en periode ([api.py:1073](../../backend/src/aimm/evidence/api.py)). Schuift dezelfde regel van passage 40 naar 12, dan trekt de volgende figure-run de oude waarde in als "vervangen", en vervalt de keuze erop ([completeness.py:863](../../backend/src/aimm/evidence/completeness.py)). (b) Bewijs: handmatige waarnemingen en snapshotbronnen bewaren alleen document en positie. (c) Notities: de lezer toetst alleen of het nummer nog bestaat ([use_cases.py:2175](../../backend/src/aimm/application/use_cases.py)). (d) Aanbeveling: elke bron wordt bij opslaan getoetst tegen de actuele extractie ([analysis_decisions.py:65](../../backend/src/aimm/application/analysis_decisions.py)). (e) Keuze en snapshot: een keuze controleert het bronpad "bestand passage 40" ([api.py:1401](../../backend/src/aimm/evidence/api.py)), en het snapshot herkent dubbele bronnen op dat pad ([completeness.py:1462](../../backend/src/aimm/evidence/completeness.py)). (f) Cijferrun: de run leest de tekst, laat het model buiten de transactie werken en legt vast zonder te toetsen of het document intussen opnieuw is uitgelezen ([use_cases.py:1048](../../backend/src/aimm/application/use_cases.py)). | Elke verbetering van het uitlezen laat keuzes vervallen, telt een bron dubbel, verschuift bewijs en laat notities en links stil naar andere tekst wijzen. De start van een ronde wist bovendien status, versie en aantal, en een mislukte ronde wist alle passages ([postgres.py:1747](../../backend/src/aimm/evidence/adapters/postgres.py)). |
| P3 | **Er is geen vaste afspraak over tekst in de analyse.** | Het [MVP](../aimm_mvp.md) zegt "een analyse leest alleen het snapshot en de opgeslagen passages"; de [architectuurregel](../../.claude/rules/architecture.md) noemt alleen het snapshot. `aanbevelingspassages` stuurt tot 300.000 tekens mee, gekozen op volgorde. De aanbeveling laat zo nodig zelf rapporten zoeken ([aanbevelingsopdracht.py:62](../../backend/src/aimm/application/aanbevelingsopdracht.py)), terwijl het MVP "nooit een zoekbeurt in de analyse" zegt. | De vraag wordt te groot en de keuze van tekst is willekeurig en niet te controleren. |
| P4 | **Geen doelbeeld voor de keten.** | `ARCHITECTURE.md` beschrijft Evidence als één geheel. Spec 08 zet de PDF- en modeladapters in `sources`; spec 09 zet `html_text` en `figures` in `normalization`. | Elke spec is een losse reparatie, en twee sporen delen dezelfde code verschillend in. |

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

Dezelfde bytes langs een tweede weg leveren geen nieuw document, maar een extra herkomst bij het bestaande. Zo werkt
AIMM al.

**B2 — Uitgelezen tekst is een herbouwbare index.** Tekst en passages zijn afgeleid van de bron, met een versie. Ze
mogen altijd opnieuw worden gemaakt. De laatste geslaagde ronde blijft, met haar status, versie en aantal, bruikbaar
voor lezen, zoeken en citeren tot een nieuwe ronde slaagt. Dan wisselen tekst en gegevens in één keer. De uitkomst van
een lopende of mislukte poging staat apart.

**B3 — Een positie is nooit identiteit.** Vijf regels:
1. **Gelijkheid.** Een documentwaarde is dezelfde als document, begrip, periode, waarde en valuta gelijk zijn.
   `_same_figure` laat de positie los. Verschuift alleen de vindplaats, dan blijft dezelfde waarneming (met hetzelfde
   ID) actief. De waarneming blijft append-only: de nieuwe vindplaats komt in een bijtabel, zoals
   `figure_redeliveries` nu een herlevering vastlegt.
2. **Een keuze hangt aan de waarneming.** Een keuze voor een documentwaarde bindt aan het waarneming-ID en de getoonde
   waarde, niet aan het bronpad. Een nieuw snapshot herkent dubbele bronnen aan diezelfde verwijzing, zodat één
   documentbron één keer telt.
3. **Vindplaats.** Elke nieuwe waarde uit een document bewaart de letterlijke tekst waarop ze rust: een cijferwaarde
   haar regel (elke cel van een som), een handmatige waarneming en een notitiebron een citaat van de passage, een
   nieuwe snapshotbron die tekst. De vindplaats is de passage waarin die tekst nu staat, eerst op de bewaarde
   positie; bij een PDF de pagina. Een anker uit het bestand zelf (elementpad, volgnummer) bouwt AIMM pas als
   tekst zoeken tekortschiet (KISS en YAGNI, Erwin 10 december).
4. **Controle en weergave.** Een notitie of aanbeveling toetst haar bron aan de bewaarde tekst, niet aan het
   positienummer. Een link (ook bij een afgewezen cijfer) opent de bewaarde vindplaats. Ontbreekt die, of klopt de
   tekst niet meer, dan zegt het scherm dat, zonder link; het wijst nooit stil naar andere tekst.
5. **Wat gelezen is, wordt vastgelegd.** Een cijferrun legt vast welke uitleesronde hij las. Is het document intussen
   opnieuw uitgelezen, dan legt hij geen waarden vast; een nieuwe run leest de nieuwe tekst.

**Oude snapshots blijven onaangeroerd.** Hun inhoud en vingerafdruk veranderen niet. Bij een waarde zonder bewaarde
tekst meldt het scherm altijd "citaat ontbreekt"; AIMM reconstrueert geen historisch citaat.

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
- **Een aanbevelingsbron wordt getoetst** tegen haar tekst (B3.4). Bij route A komt ze in stap 4 uit
  het snapshot en de tekstbegrippen.
- **De architectuurregel en het MVP** krijgen dezelfde zin.

**Waarom route A:** die volgt de bestaande MVP-regel "elke informatiebehoefte is een begrip" en laat één route
over. Route B blijft een selectie die niemand bevestigt. In het MVP vervalt "en de opgeslagen passages".

**B5 — Vijf modules, elk onderdeel één eigenaar.** De modules volgen de stappen uit [CLAUDE.md](../../CLAUDE.md#principes).
Application stelt samen; de modules importeren elkaar niet, behalve de contracten. B5 is het doelbeeld: een nieuwe
spec plaatst zijn code volgens deze tabel. Het opsplitsen van Evidence zelf (specs 07–11) is een eigen besluit, los
van B6.

| Module | Taak | Onderdelen (nu in `evidence`) | Spec |
|---|---|---|---|
| **Bronnen** (`aimm.sources`) | Ophalen en onveranderlijk bewaren, ook rapporten zoeken om op te halen | adapters `eodhd`, `esef` (ruwe feiten), `web`, `files`; `ReportFinder` met `report_prompt` en zijn Codex- en Claude-adapter | 08, zonder `pdf_text` en de cijferlezer |
| **Documenttekst** | Van bron naar tekst: voorbewerking, tabelopbouw (rij, cel, kolomkop), versie; deterministisch, zonder model | `html_text.py`, adapter `pdf_text`, `text_passages` | nieuw; `html_text` gaat uit 09 |
| **Documentextractie** | Van tekst en leesbehoefte naar voorstellen met citaat: past deze cel bij begrip, periode, valuta en schaal? Het model zit achter een poort. | `figures.py`, `FigureReader` met `figure_prompt` en zijn Codex- en Claude-adapter | nieuw; `figures` gaat uit 09, de cijferlezer uit 08 |
| **Normalisatie** (`aimm.normalization`) | Ruw naar genormaliseerd, catalogus en bevestigingsregels; zuiver | `normalization.py`, `catalog.py`, `completeness.py`, `market.py`, `actualiteit.py` | 09, zonder `html_text` en `figures` |
| **Evidence** | Opslaan: documenten, waarnemingen (append-only), keuzes, snapshots, citaten | adapter `postgres`, de facades | 07, 10 en 11 |

De Codex- en Claude-adapters krijgen per taak een eigenaar: zoeken bij Bronnen, cijfers lezen bij Documentextractie.
Documentextractie leest de tabelopbouw uit Documenttekst en raadt de tabelcontext niet meer uit naburige passages.
Analytics leest alleen het snapshot. Rapport leest daarnaast run, aanbeveling en citaten. Specs 08 en 09 worden op deze tabel bijgewerkt voordat een van beide sporen begint.

**B6 — Volgorde.** Elke spec noemt welke stap hij zet en wordt daarop getoetst.

| # | Stap | Wat Erwin daarna ziet |
|---|---|---|
| 1 | Doelbeeld in `ARCHITECTURE.md` (sectie Documentketen, met B5) en de MVP-zin gelijk aan de architectuurregel (route A, B4) | niets op het scherm |
| 2a | **Gelijkheid en keuze (B2, B3.1–2):** vorige tekst blijft tot de nieuwe slaagt; gelijkheid zonder positie, nieuwe vindplaats in een bijtabel; keuze aan het waarneming-ID, ook in het snapshot. Acceptatie: de omzetregel schuift van passage 40 naar 12, en op 40 komt een andere regel met hetzelfde bedrag. De keuze blijft geldig en een nieuw snapshot telt één documentbron. | dezelfde keuzes na opnieuw uitlezen |
| 2b | **Vindplaats en controle (B3.3–5):** tekst per regel en cel; notities en links vinden hun tekst terug; de cijferrun legt vast welke uitleesronde hij las; oude snapshots ongewijzigd. Acceptatie: na dezelfde verschuiving opent de link de omzetregel in de juiste jaarkolom, bij een som voor elke cel. | dezelfde vindplaatsen na opnieuw uitlezen; "citaat ontbreekt" bij waarden zonder bewaarde tekst |
| 3 | **Documenttekst met voorbewerking en tabelopbouw**, en daarna bestaande documenten opnieuw uitgelezen | het 20-F van ASML in ongeveer 2.000 in plaats van 23.585 passages; de eerste analyse van ASML start weer; keuzes blijven staan |
| 4 | **Tekstbegrippen (B4, route A):** per begrip wat, vanaf welke publicatiedatum en wanneer het telt; `aanbevelingspassages`, de 300.000-grens en de extra zoekbeurt vervallen | guidance en dividendbeleid met citaat in Bevestiging, en de analyse noemt ze als bron |

Stap 3 wacht op 2a en 2b; een opdracht die citaten toetst (zoals de broncontrole) wacht op 2b. Het splitsingsplan
07–11 is een eigen spoor, alleen structuur; specs 08 en 09 worden op B5 bijgewerkt als dat spoor start.

Versie 1 had nog een stap "Documentextractie met secties en leesvolgorde". Die vervalt. De meting laat zien dat
cijfers lezen zonder secties dezelfde cijfers geeft. Een leesvolgorde die vroeg stopt, kan bovendien een preciezer
of strijdig bedrag later in het document missen.

## Gevolgen en risico's

- **De ASML-analyse wacht tot stap 3,** en stap 3 wacht op stap 2. Een tussenoplossing laat P2 staan: heruitlezen
  zou nu keuzes laten vervallen.
- **Stap 2a en 2b vragen elk een migratie.** 2a: de positie in de bijtabel van herleveringen en aparte velden
  voor de lopende uitleespoging. Een documentkeuze hangt al aan het waarneming-ID (`origin`), dus bestaande
  keuzes hoeven niet om (nagekeken 10 december). 2b: een citaat bij nieuwe handmatige
  waarnemingen en notitiebronnen, de nieuwe regel bij een herlevering en de uitleesronde van een cijferrun. Oude waarden krijgen geen citaat (B3).
- **Stap 2 raakt veel.** Evidence, Bevestiging, Notities en de cijferrun. Daarom is ze gesplitst in 2a en 2b, elk
  een spec van één pagina.
- **Een tekstbegrip heeft geen tweede bron.** De controle is het letterlijke citaat. Daarom moet
  "één bron" voor zulke begrippen zonder keuze kunnen tellen. Dat is een nieuwe bronregel en hoort bij stap 4.
- **Meer modules betekent meer grenzen.** Daar staat tegenover dat een wijziging aan het uitlezen dan alleen
  Documenttekst raakt.

## Besluiten voor Erwin

1. ~~B4: route A of route B?~~ Route A (7 december 2026).
2. ~~Akkoord met B1–B3, B5 (als doelbeeld) en B6?~~ Akkoord (10 december 2026).

## Bronnen

- [Bugfix Codex-melding](../../.ai/bugfix/.archive/codex-melding-zichtbaar/report.md),
  [spec 48](../../.ai/features/.archive/48-een-bron-voor-begrippen/spec.md) en de
  [todo, Documentextractie](../aimm_todo.md).
- **Specreviews:** `artifacts/spec-review/49-voorbewerking-documenten/review_1` en `review_2`, en
  `artifacts/spec-review/49-extractierevisies-onveranderlijk/review_1` (lokaal, niet in Git).
- **Externe reviews:** van versie 1 (6 december, zes punten) en van B1–B3, B5 en B6 (7 december), in het gesprek
  met Erwin.
- **ASML 20-F 2023** op sec.gov: toelichtingen langlopende schuld (R27), leases (R25), afstotingen (R21) en het
  kasstroomoverzicht (R10).
- **Splitsingsplan:** [07](../../.ai/features/.archive/07-evidence-opslag-interfaces/spec.md),
  [08](../../.ai/features/.archive/08-bronnen-module/spec.md), [09](../../.ai/features/.archive/09-normalisatie-module/spec.md),
  [10](../../.ai/features/.archive/10-analyse-uit-evidence/spec.md), [11](../../.ai/features/.archive/11-evidence-facades/spec.md).
- **Meting:** prototype en uitkomsten in de scratchpad van de sessie, niet bewaard; de getallen staan hierboven.
