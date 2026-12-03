# Bouwverslag — Voortgang van de eerste analyse

## Wat nog niet vaststaat

- **Beheer → Prompts bestaat nog niet.** Spec 34 is nog niet gebouwd. *Hoe werkt dit?* linkt naar
  `/beheer#prompts`. Die link werkt pas als spec 34 die sectie levert.
- **Verwachte tijd tijdens het snapshot.** De spec noemt geen meting voor `snapshot`. Tijdens die stap
  telt AIMM het begin van de stap plus de medianen van aannames en controle. De grens van 1,5 maal geldt
  daar niet. De stap duurt hooguit enkele seconden.
- **Afgerond.** Een stap telt mee voor de mediaan met een einde en de uitkomst `klaar` of `bijstellen`.
  Een advies telt mee met `gereed` en een eindtijd. Mislukte beurten tellen niet mee.
- **Kasbrug en andere herstelredenen samen.** Noemt de herstelreden ook de kasbrug, dan bewaart de
  controle de reden `kasbrug`. Anders bewaart ze `overig` met de herstelreden.
- **Acceptatiedata.** `--acceptatie` maakt via `aimm seed` het demo-aandeel aan, met drie afgeronde
  stappen per soort (mediaan aannames 10 min, controle 30 s, bijstellen 5 min). Er komen ook drie
  adviesopdrachten bij (mediaan 4 min). Die adviesopdrachten verwijzen naar een run-ID zonder run
  (`session_replication_role = replica`): voor alleen een duur is een echte run van een ander aandeel
  te zwaar. Dit gebeurt alleen in het wegwerpproject.

## Wijzigingen per resultaat

| Resultaat | Uitvoering | Bewijs |
|---|---|---|
| 1. Stappen vastleggen | Migratie 0039: `application.eerste_analysestappen` met de sleutel (opdracht, nummer), soort, poging, begin, einde, uitkomst en een reden in jsonb. `aanbevelingsopdrachten.geeindigd` wordt gezet zodra de status niet meer `bezig` is. `Stappen` (in `eerste_analyse_voortgang.py`) schrijft elke stap in een eigen korte transactie. Een fout daarbij wordt gelogd en breekt de analyse niet af. `snapshot` begint op `opdracht.gestart`. Elke volgende stap begint op het einde van de vorige. Bij bijstellen bewaart de controle de reden: `Kasbrugreden` (boekjaar, gerealiseerd, basis_j1, afwijking, richting) of `Overigereden`. De afwijking komt uit `kasbrug.afwijking`. De toets gebruikt dezelfde functie, dus de rekenregel is ongewijzigd. | `test_kasbrug5045_…` (vier varianten: volgorde, aansluiting, kasbrug 2025, 2,22 en 1,30 mrd, 41,44% lager); `test_eerste_analyse_tot_aanbeveling_en_pdf[False/True]` (zeven stappen via de API, aansluitend, en duren per soort, advies alleen bij gereed) |
| 2. Schatting | `medianen` en `verwachting` zijn pure functies. De adapter levert de duren van de laatste 20 afgeronde stappen per soort, over alle aandelen. | `test_eerste_analyse_voortgang.py` (drie duren per soort, mediaan, verwachte tijden, verstreken tijd vóór de grens, `langer`, `geen_meting`) |
| 3. API | `EersteAnalyseStand` levert `opdracht_peildatum`, `stappen` en `verwacht`. `verwacht` is er alleen bij `bezig`. De frontendtypen zijn opnieuw gegenereerd. | `sh scripts/api-types.sh --check` (actueel) |
| 4. Scherm | `FirstProgress` volgt design.md: een badge (‘stap n van 4’ of ‘laatste poging’), de schatting, een stappenlijst, ‘Nu’ met titel, de tijdlijn (alleen bij twee schattingen), de kasbruguitleg, *Intussen* en *Hoe werkt dit?*. Op 375 px staat ‘Nu’ eerst. De onbepaalde balk en haar CSS zijn weg. `formatTime` staat in `ui.tsx` en `ui.md`. `Badge` kreeg `tone` voor de wisselende tekst ‘stap n van 4’. **Snapshot bekijken** linkt naar `#snapshots/<id>` van de opdracht, en Snapshots opent dat snapshot. De peildatum komt uit het snapshot van de opdracht, niet uit het nieuwste. Een opdracht zonder stappen toont alleen ‘Gestart …’. De mislukte staat is ongewijzigd. | Server-side render als tekst (aannames, kasbrug op poging 3, oud zonder stappen); tsc en eslint |
| 5. Wat Erwin ziet | `35-voortgang-eerste-analyse` staat bij `eersteanalyse` in `scripts/verify-ahold-keten-live.sh`. Met `--acceptatie` zet de stap de duren klaar en toetst ze de medianen (`GEMETEN DUREN KLAARGEZET`). | SQL in een teruggedraaide transactie tegen `aimm_test`: medianen 600, 300, 30 en 240 s |

## Uitgevoerd

- `uv run --locked ruff format --check .`, `ruff check .` en `mypy`: geslaagd.
- `pnpm exec tsc --noEmit` en `pnpm exec eslint .`: geslaagd.
- `sh scripts/api-types.sh --check`: actueel.
- `pytest tests/test_eerste_analyse.py tests/test_eerste_analyse_voortgang.py tests/test_kasbrug.py tests/test_aanbevelingsopdracht.py`: 81 geslaagd.
- `docker compose run --build --rm test pytest -m integration -n 0 tests/test_eerste_analyse_integration.py tests/test_aanbevelingsopdracht_integration.py`: 21 geslaagd.

## Bestanden

- Migratie: `backend/migrations/versions/0039_analysestappen.py`.
- Application: `eerste_analyse.py`, `eerste_analyse_contracts.py`, `eerste_analyse_voortgang.py` (nieuw), `adapters/eerste_analyses.py`, `adapters/aanbevelingen.py`.
- Analytics: `kasbrug.py` (`afwijking`, gedeeld door de toets).
- Tests: `test_eerste_analyse.py`, `test_eerste_analyse_voortgang.py` (nieuw), `test_eerste_analyse_integration.py`.
- Frontend: `security-analyses.tsx`, `security-dossier.tsx`, `security-snapshots.tsx`, `ui.tsx`, `api-client.ts`, `globals.css`, `generated/`.
- Regels en proef: `.claude/rules/ui.md`, `scripts/verify-ahold-keten-live.sh`.
