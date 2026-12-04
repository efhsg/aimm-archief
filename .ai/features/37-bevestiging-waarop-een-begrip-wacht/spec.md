# Bevestiging: waarop een begrip wacht

**Doel** — Voor elk aandeel ziet de belegger in Bevestiging bij een begrip zonder documentwaarde waarop het wacht: een
ontbrekend document, een afgewezen voorstel, een mislukte of lopende lezing, of een gelezen document zonder waarde.
Eén klik brengt hem naar Documenten of naar die pagina.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes): alleen opgeslagen waarden; de bestaande selecties
hergebruiken (`open_requirements` in `completeness.py`, `open_periods()` en `document_periods()` in `actualiteit.py`,
`Document.figures`, `openCause` en `readerHref` in de frontend); geen netwerk in het leespad. Ontwerp:
[design.md](design.md). Bouw na [bugfix 10](../../bugfix/.archive/10-documenten-gaten-dichten/report.md). Specreview 293
review_1 verwerkt.

**Aanleiding.** Erwin, 4 december 2026, bij ASML: "Bevestiging meldt 6 begrippen die aandacht vragen; waarom?" De rij
noemt alleen "geen bruikbare waarde" (`_attention`, `completeness.py:1725-1745`); waarom de documentwaarde ontbreekt,
staat alleen op Documenten.

## Resultaat

1. **Wacht per rij.** Een pure functie `row_waits` naast `open_requirements` in `completeness.py` geeft een wacht voor
   elke rij uit `open_requirements` zonder waarde van bron `document`. Andere rijen (ook een documentwaarde die op een
   keuze wacht, een conflict of een blokkade) krijgen geen wacht; daar zegt `attention` al waarom. Met L het
   `calendar_label` van de rij geldt de eerste passende toestand:
   - `ontbreekt`: L is een open periode (`open_periods()`), met haar `candidate`;
   - `afgewezen`: de laatst gestarte run (`Document.figures`) van een actief document is `gereed` en heeft een
     afwijzing met hetzelfde begrip en periode L; bij meer documenten die met de nieuwste periode; met reden en
     alleen een positie als die binnen het opgeslagen aantal pagina’s of passages van een gereed extractie valt
     (van 1 tot en met dat aantal);
   - `lezen`: een actief document heeft L in `periods`, maar geen run `gereed` (geen run, `mislukt`, `bezig`) of een
     extractie die niet `gereed` is; met de reden of de extractiestatus;
   - `geen_waarde`: een actief document met L in `periods` heeft een run `gereed` zonder waarde of afwijzing voor
     dit begrip en L; met het moment van lezen;
   - `niet_gezocht`: L is in geen zoekrun gevraagd en geen actief document heeft L.
2. **Contract en API.** Evidence `row_waits` levert per (begrip, `calendar_label`) een `RowWait`. De use case van
   `GET …/confirmation` geeft het `security_id` van de route, de rijen en dezelfde kalender en peildatum als voor
   het Bevestigingsoverzicht mee. De use case zet het resultaat op `ConfirmationRowResponse.wait`: leeg, of `kind`,
   `label`, `document_id`, `source_type`, `document_label`
   (de periode van het document, of zonder periode de bestandsnaam), `position`, `reason`, `read_at` en `candidate`
   (de ruwe `ReportCandidateResponse` bij `ontbreekt`). Frontendtypen via `sh scripts/api-types.sh`. Geen migratie;
   `completeness.py` blijft in de pure kern; geen importgrens wijzigt.
3. **Scherm.** Volgens [design.md](design.md): in de Begripcel een korte regel, in het open blok één zin met één
   link: **Naar Documenten** (`#documenten`) of **Pagina {n} openen** (`readerHref`). Een afwijzing zonder bruikbare
   positie volgens Resultaat 1 toont de afwijsreden met **Naar Documenten**. De oorzaak bij `ontbreekt`
   komt uit `openCause` van Documenten (geëxporteerd), zodat beide schermen dezelfde woorden gebruiken. De eis
   onder Beoordeelbare acceptatie geldt ook voor de korte regel bij `niet_gezocht`, die het jaarverslag en het jaar noemt.
4. **Wat Erwin ziet.** Bij ASML filtert hij Bevestiging op *Aandacht nodig*. Een begrip zonder documentwaarde draagt
   een korte regel, zoals "Wacht op jaarverslag 2023"; in het open blok staat waarom, met een link naar Documenten of
   de lezer op die pagina.

## Meetbare acceptatie

- Pure test `backend/tests/test_wachtende_begrippen.py`, per regel één normaal en één faalgeval: open periode 2023
  geeft `ontbreekt`, gedekt 2023 niet; een afwijzing voor begrip en 2023 in een gereed run geeft `afgewezen` met
  een bruikbare positie, of zonder positie als die buiten het uitgelezen document valt; in een mislukte run geen
  `afgewezen`; een gedekt document zonder gereed run geeft `lezen`, met gereed run zonder voorstel `geen_waarde`;
  een ongevraagd en ongedekt label geeft `niet_gezocht`, een gevraagd label niet; een rij met een documentwaarde
  die op een keuze wacht, en een begrip met bron E, krijgen geen wacht.
- `sh scripts/check.sh` slaagt (inclusief de gegenereerde typen).
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` draait de stap `documententaak`; de tabelregel krijgt map
  `37-bevestiging-waarop-een-begrip-wacht` erbij. De vaste vinder van die stap noemt zijn `http://`-kandidaat voor
  het eerste gevraagde boekjaar met een rij uit `open_requirements` zonder documentwaarde (via `GET …/confirmation`);
  is er zo'n boekjaar niet, dan faalt de stap met "geen vereiste rij zonder documentwaarde". Na de zoekrun heeft die
  rij `wait.kind` = `ontbreekt` met de kandidaat; de stap drukt begrip, jaar en korte regel af.

## Beoordeelbare acceptatie

Elke wachtregel noemt een soort en periode, of een bestandsnaam, zoals Documenten die toont; geen regel noemt een
interne sleutel of een volledige URL.

## Beschermde invarianten

- Status, keuze, `attention` en de inhoud van het snapshot blijven gelijk; de wacht is alleen uitleg.
- Bevestiging doet geen webrequest en start geen zoekrun of figure-run.

## Buiten deze opdracht

De weg van een document naar zijn waarnemingen (vanuit de lezer), een wacht voor rijen met een documentwaarde of
buiten `open_requirements`, en het starten van een zoekrun vanuit Bevestiging.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie`
Erwin opent Ahold → Bevestiging, filtert op *Aandacht nodig* en opent de rij die de stap afdrukte. Hij ziet "Wacht
op jaarverslag {jaar}" met "geen https-adres" en volgt **Naar Documenten**.
