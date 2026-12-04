# Leesversie voor documentcijfers

**Doel** — Voor elk aandeel leest AIMM na een release die de leescode van de figure-run wijzigt elk jaarverslag en
kwartaalbericht vanzelf opnieuw, zoals nu al na een nieuwe catalogusversie. De belegger hoeft daarvoor niets te doen;
de knop **Alle cijfers opnieuw lezen** verdwijnt.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes): het bestaande mechanisme van
`catalog_version` hergebruiken (`start_figure_run`, `outdated_figure_documents` en `outdated_figures` in
`evidence/api.py` en `adapters/postgres.py`, `aimm cijfers bijwerken` in `cli.py`, de aanroep in `scripts/release.sh`);
geen tweede route. Ontwerp: [design.md](design.md). Bouw na
[bugfix 10](../../../bugfix/.archive/10-documenten-gaten-dichten/report.md). Specreview 293 review_1 verwerkt.

**Aanleiding.** Erwin, 4 december 2026: "moet ik een document verwijderen en opnieuw toevoegen als de code
verandert?" Nee, maar na een wijziging van de leescode zonder nieuwe catalogusversie (zoals de ESEF-bugfix: delen en
sommen van cellen) leest alleen die knop alle documenten opnieuw.

## Resultaat

1. **Leesversie.** `FIGURE_READ_VERSION = 1` in `backend/src/aimm/evidence/figures.py`, met erboven één
   commentaarzin: wie de leescode wijzigt (`figures.py`, `adapters/figure_prompt.py`, de figure-lezers in
   `adapters/codex.py` en `adapters/claude.py`, `figure_request`, `record_figure_run` en `_figure_values` in
   `evidence/api.py`, en hun hulpfuncties), verhoogt dit getal. `ARCHITECTURE.md` noemt de regel één keer bij
   Evidence.
2. **Opslag.** Migratie 0043 voegt `figure_runs.read_version` toe (integer, groter dan 0) en zet bestaande runs op 1,
   zodat de invoering niets opnieuw laat lezen (besluit Erwin, 4 december 2026: start op 1). Elke start van een figure-run legt `FIGURE_READ_VERSION` vast,
   naast `CATALOG_VERSION`. Alleen Evidence leest de constante; geen importgrens wijzigt.
3. **Verouderd.** Een document is verouderd als het geen figure-run `gereed` heeft met de huidige catalogusversie én
   de huidige leesversie (`outdated_figure_documents`, `figure_run_versions`). Een automatische waarneming is
   verouderd als haar hoogste catalogusversie of haar hoogste leesversie lager is dan die van de nieuwe run
   (`outdated_figures`). Daarna gaat alles zoals na een nieuwe catalogusversie: de run vraagt die combinaties opnieuw,
   trekt een niet identiek opnieuw geleverde automatische waarde in met de bestaande reden "vervangen na nieuwe
   catalogusversie", en een keuze op zo'n waarde vervalt, zodat Bevestiging opnieuw om een keuze vraagt.
   `aimm cijfers bijwerken` na een release op aimm-dev leest elk verouderd document, aandeel voor aandeel en na
   elkaar; de aanroep in `release.sh` blijft ongewijzigd.
4. **Weg.** De knop **Alle cijfers opnieuw lezen** op Documenten, de route `POST …/documents/figures`,
   `start_all_figure_runs` en `startAllFigures`, met de tests die alleen dat pad bewijzen. **Cijfers opnieuw lezen**
   per document in de lezer blijft.
5. **Wat Erwin ziet.** Op Documenten staat geen knop **Alle cijfers opnieuw lezen** meer. Na een release met een
   hogere leesversie staan de documenten één voor één op "wordt gelezen" en daarna met hun nieuwe cijfers; een
   vervangen waarde die hij had gekozen, vraagt in Bevestiging opnieuw om een keuze. Start de herlezing niet of
   mislukt een run, dan probeert de volgende release het opnieuw; per document blijft **Cijfers opnieuw lezen**.

## Meetbare acceptatie

- Pure test in `backend/tests/test_documentcijfers.py` van `outdated_figure_documents`: een gereed run met de huidige
  catalogus- en leesversie is niet verouderd; dezelfde run met een lagere leesversie wel.
- `backend/tests/test_documentcijfers_integration.py`, de bestaande herleestest (`test_ma5…`) met één run onder een
  hogere leesversie: een niet opnieuw geleverde automatische waarde wordt ingetrokken, een identiek geleverde en een
  handmatige waarneming niet.
- `sh scripts/check.sh` slaagt (inclusief migraties en gegenereerde typen).
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` draait de stap `documententaak`; de tabelregel krijgt map
  `38-leesversie-documentcijfers` erbij. Na die stap controleert hij zonder runs te starten (`db_sql`) dat elke
  figure-run `gereed` van Ahold leesversie `FIGURE_READ_VERSION` heeft en dat de vijf Q4-berichten van de basis niet
  in `outdated_figure_documents` staan.

## Beoordeelbare acceptatie

De commentaarzin bij `FIGURE_READ_VERSION` noemt precies de bestanden en functies uit resultaat 1.

## Beschermde invarianten

- Een release zonder hogere leesversie of catalogusversie leest alleen documenten opnieuw zonder run `gereed` onder
  de huidige versies, zoals nu.
- Handmatige waarnemingen, keuzes op niet-vervangen waarden en snapshots blijven bewaard.
- `aimm cijfers bijwerken` draait alleen op aimm-dev, zoals nu.

## Buiten deze opdracht

Een versie voor de tekstextractie (die heeft **Opnieuw uitlezen** per document), en een controle die afdwingt dat de
leesversie wordt verhoogd.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie`
Erwin opent Ahold → Documenten en ziet geen knop **Alle cijfers opnieuw lezen**; onder **Overige documenten** opent
hij de lezer van een Q4-bericht en ziet daar **Cijfers opnieuw lezen**.
