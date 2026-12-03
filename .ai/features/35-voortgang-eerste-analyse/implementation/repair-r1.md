# Herstelverslag R1 — Voortgang van de eerste analyse

## Wat nog niet vaststaat

- **R1-F7: blokkade tot spec 34 er is.** *Hoe werkt dit?* linkt naar `/beheer#prompts`. Dat adres staat in het
  ontwerp van spec 34. Spec 34 staat niet op `main` (gecontroleerd met `git ls-tree main`): Beheer toont alleen
  back-ups en het beslisprofiel, dus de link opent de sectie Prompts nog niet. Zodra spec 34 op `main` staat, werkt
  de link zonder wijziging. Spec 34 is volgens de opdracht niet in dit herstel gebouwd.
- **R1-F6: de acceptatieproef zelf is niet gedraaid.** Het nieuwe klaarzetten is in Python geschreven met de eigen
  adapters. Het script is geparsed en tegen de typen van de modules gecontroleerd. De live-proef
  (`verify-ahold-keten-live.sh --acceptatie`) vraagt EODHD en Claude en is niet gedraaid.
- **R1-F8 alleen beredeneerd.** De link na herladen of in een nieuw tabblad is niet in een browser beproefd.

## Herstel per bevinding

| Bevinding | Geschonden regel | Herstel | Bewijs |
|---|---|---|---|
| R1-F1 (en F8) | Resultaat 4: de kaart hoort bij de opdracht, met haar eigen snapshot en peildatum | Na **Opnieuw opstellen** zet de kaart meteen de nieuwe opdracht, zonder stappen of schatting en met de peildatum van haar snapshot. `FirstProgress` neemt alleen de stappen met `opdracht_id` van de getoonde opdracht. De peildatum is die van het nieuwste snapshot als dat het snapshot van de opdracht is, anders `opdracht_peildatum`. | De kaart als tekst gerenderd met een open stap van een vervangen opdracht op poging 3: ‘Gestart 00:06 · …’ en ‘snapshot van 4 dec 2026’, zonder ‘laatste poging’. |
| R1-F8 | Resultaat 4: Snapshot bekijken opent het snapshot van de opdracht | Het dossier leest `#snapshots/<id>` ook bij laden, `hashchange` en `popstate`, niet alleen bij een klik. Snapshots opent dan dat snapshot. | tsc en eslint; niet in een browser beproefd |
| R1-F2 | Resultaat 1: elke stap heeft einde en uitkomst | Een opdracht die tijdens haar beurt is vervangen, gooit `_VervangenError` in plaats van `return None`. De bestaande buitenste afhandeling sluit de lopende stap af met `mislukt` en laat de nieuwe opdracht ongemoeid, omdat `_afronden` alleen de actieve opdracht bewaart. | `test_overlappende_posts_starten_alleen_bij_actieve_afronding[True/False]`: alle stappen van beide opdrachten hebben einde en uitkomst; de laatste uitkomsten zijn `klaar` en `mislukt`. |
| R1-F3 | Resultaat 2 (correctie #29): tijdens `snapshot` geldt `geen_meting` | `verwachting` geeft bij een lopende `snapshot` `geen_meting`. | `test_eerste_analyse_voortgang.py`: snapshot met alle medianen bekend geeft `geen_meting`. |
| R1-F4 | Resultaat 2: de mediaan loopt over de laatste 20 afgeronde metingen | `duren` neemt elke stap met een einde (ook `mislukt`) en elke adviesopdracht met een eindtijd, ongeacht de status. | `test_eerste_analyse_tot_aanbeveling_en_pdf[True]`: het mislukte advies telt als één meting. |
| R1-F5 | Resultaat 2: afgeronde metingen blijven bewaard | Migratie 0039 voegt `application.adviesmetingen` toe (opdracht, run met sleutel en cascade, begin, einde). `PostgresOpdrachten.bewaar` zet de eindtijd en schrijft in dezelfde instructie de meting. Een nieuwe start voor dezelfde run vervangt alleen de opdracht. | `test_eerste_analyse_tot_aanbeveling_en_pdf[False/True]`: na `start_in_dossier` op dezelfde run blijft de adviesmeting. |
| R1-F6 | Acceptatietest eigenaar: duren van een ander aandeel | Geen `session_replication_role` en geen willekeurige run-ID's meer. Het klaarzetten gaat nu zo: (1) `aimm seed` maakt het demo-aandeel. (2) Het basissnapshot van Ahold wordt via `Evidence.add_snapshot` gekopieerd naar de onderneming van het demo-aandeel. (3) Daarop komt een echte run met de proefaannames. (4) De stappen worden bewaard via `bewaar_stap`. (5) Drie adviesopdrachten op die run gaan via `start` en `bewaar`. Alle sleutels blijven actief. De proef toetst de medianen 600, 30, 300 en 240 s en dat Ahold geen analyse heeft. | Python geparsed (ruff F) en tegen de moduletypen gecontroleerd; live niet gedraaid |
| R1-F7 | Resultaat 4: link naar Beheer → Prompts | Geen codewijziging: het adres volgt spec 34. Vastgelegd als blokkade hierboven. | — |

## Uitgevoerd

- `uv run --locked ruff format --check .`, `ruff check .` en `mypy`: geslaagd. Mypy pas na het wissen van een
  verouderde `.mypy_cache`.
- `pnpm exec tsc --noEmit` en `pnpm exec eslint .`: geslaagd.
- `sh scripts/api-types.sh --check`: actueel.
- `pytest tests/test_eerste_analyse.py tests/test_eerste_analyse_voortgang.py tests/test_kasbrug.py tests/test_aanbevelingsopdracht.py`: 81 geslaagd.
- `docker compose run --build --rm test pytest -m integration -n 0 tests/test_eerste_analyse_integration.py tests/test_aanbevelingsopdracht_integration.py`: 21 geslaagd (`artifacts/int-35-r1.log`).

## Bestanden

`backend/migrations/versions/0039_analysestappen.py`, `backend/src/aimm/application/{eerste_analyse,eerste_analyse_voortgang}.py`,
`backend/src/aimm/application/adapters/{aanbevelingen,eerste_analyses}.py`,
`backend/tests/{test_eerste_analyse_integration,test_eerste_analyse_voortgang}.py`,
`frontend/src/components/{security-analyses,security-dossier}.tsx`, `scripts/verify-ahold-keten-live.sh`.
