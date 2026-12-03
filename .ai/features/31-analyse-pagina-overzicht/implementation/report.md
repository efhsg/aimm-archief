# Bouwverslag — Analyse-pagina: eerst het antwoord

## Wijzigingen per resultaat

| Resultaat | Uitvoering | Bewijs (test) |
|---|---|---|
| 1. Antwoordblok | Kaart ‘Analyse nr. {n}’: oordeel met bestaande badges en rendementszin, omslagregel uit de eerste broncontrolepost met afstand, prijsladder met ‘◆ model’ en ‘● advies’ (alleen KOPEN/HOUDEN/VERKOPEN), beslisvlak (280 px rechts, op telefoon onder de ladder) met **Beslissing vastleggen** als enige primaire knop, en twee kerncijfers (`kasrendement_j1` met kasbrug in woorden, `stress.verlies_p0`; zonder getal de eerste opgeslagen reden, bij `null` ‘niet berekend in deze versie’). Kopregel: ‘t.o.v. nr. {m}: …’ of ‘eerste analyse’. Geblokkeerd: bestaand blok in plaats van zin en ladder, **Nieuwe analyse** primair. | `invoerbehoud.mjs`: knophiërarchie op nr. 5, 6–9, 10 (geblokkeerd) en 11; kerncijfers van nr. 11 met kasbrug ‘wijkt af, verklaard’ en ontbrekend stressverlies met reden. |
| 2. Ingeklapte secties | Component `Fold`: kop, titelregel (één regel, afgekapt, op telefoon onder de kop), pijltje, klikdoel 56 px; inhoud blijft geladen (`hidden`). Titelregels volgens design.md voor Advies, Waarom en wanneer omslaan, Onderbouwing en Alle analyses. | `invoerbehoud.mjs`: vier secties dicht op 375 × 812; titelregel Onderbouwing ‘0 scenario's · 1 voorbehouden · kasbrug wijkt af, verklaard’. |
| 3. Vanzelf open | Advies opent bij `bezig`/`mislukt`, Onderbouwing (en daarin Kasbrugtoets) bij kasbrug `afwijkend`, met badge vooraan de titelregel. Eigen klappen blijft staan tot het tabblad wordt verlaten; een andere analyse krijgt haar eigen beginstand (`AnalysisRequest` en Alle analyses zijn per analyse gesleuteld). | `invoerbehoud.mjs` nr. 11: beide open; dichtgeklapt Advies blijft dicht na een herlezing van de lopende opdracht. |
| 4. Advies | These op twee regels, tijdlijn (● advies, ■ beslissing ‘bij advies {tijd}’, ◌ lopend met de bestaande statusregel, ✕ mislukt met de bestaande melding), **Opnieuw opstellen** secundair en uitgeschakeld als ‘Wordt opgesteld…’ bij `bezig`, ‘Opnieuw proberen’ na `mislukt`. *These en tegenbewijs*: versiekeuze, tabel Aanname · Anker en bereik · Tegenbewijs · Slaat om als (3 regels, **Volledig**), vakken kwaliteit/kans/risico, tegenbewijs 4 regels met **Volledige tekst**, overige onderbouwing ongewijzigd. | `invoerbehoud.mjs` nr. 11: knop ‘Wordt opgesteld…’ uitgeschakeld. |
| 5. Waarom en wanneer omslaan | Rendementsbalk (scenario-IRR naar gewicht, ruit voor gewogen, zones bij houdgrens en eis), vier vakken met alleen opgeslagen waarden, bestaande broncontroletabel. | Typecheck; geen rekenwerk behalve schaal en plaats. |
| 6. Onderbouwing | Geneste uitklappen Kasbrugtoets, Scenario's, Afwijkingen van de basislijn, Voorbehouden, Meer gegevens (variant, gevoeligheden, historische multiples, marktinvoer, stress en toetsen, omgekeerde toets, netto uitkeringsrendement, Wat moet waar zijn?, rekenversie en herkomst); **Verwijderen** apart onderaan. | `invoerbehoud.mjs` verwijderen: klapt Onderbouwing open vóór Verwijderen, 409 en 375 px behouden. |
| 7. API | `Analyse` levert `kasrendement_j1` (vanaf versie 6), `kasbrugtoets` (vanaf versie 7) als opgeslagen document en `beslissende_lacunes`; anders `null`. Frontendtypen opnieuw gegenereerd. | `test_eerste_analyse.py::test_analyse_levert_kasdocumenten_en_voorbehouden_alleen_vanaf_hun_versie` (huidige run gelijk aan opgeslagen; als versie 6 geen kasbrugtoets). |
| 8. Regel | `ui.md`: regel voor ingeklapte secties; badges *wordt opgesteld* (`badge-info`) en *kasbrug wijkt af* (`badge-warn`), ook in `ui.tsx`. | — |
| 9. Wat Erwin ziet | Antwoord met beslisknop op het eerste scherm. | `invoerbehoud.mjs`: **Beslissing vastleggen** volledig in beeld op 375 × 812, geen horizontaal scrollen. |

Ketenregistratie: `31-analyse-pagina-overzicht` staat bij `eersteanalyse` in `scripts/verify-ahold-keten-live.sh`.

## Bestanden

- API: `backend/src/aimm/application/analysis_read.py`; test `backend/tests/test_eerste_analyse.py`.
- Typen: `frontend/src/generated/{api.ts,openapi.json}` via `sh scripts/api-types.sh`.
- Scherm: `frontend/src/components/security-analyses.tsx`, `frontend/src/components/ui.tsx`, `frontend/src/app/globals.css`.
- Browserproef: `scripts/invoerbehoud.mjs`; keten: `scripts/verify-ahold-keten-live.sh`; regel: `.claude/rules/ui.md`.

## Uitgevoerd bewijs

| Commando | Exit |
|---|---|
| `sh scripts/api-types.sh` | 0 |
| `cd frontend && pnpm exec tsc --noEmit -p .` | 0 |
| `cd frontend && pnpm exec eslint src/components/security-analyses.tsx src/components/ui.tsx` | 0 |
| `cd backend && uv run --locked ruff check …` en `ruff format` op de gewijzigde bestanden | 0 |
| `cd backend && uv run --locked mypy` | 0 (216 bronbestanden) |
| `cd backend && uv run --locked pytest tests/test_eerste_analyse.py -k kasdocumenten` | 0 (1 geslaagd) |

Niet gedraaid: `sh scripts/check.sh` volledig en `sh scripts/verify-invoerbehoud.sh` (servercontroles).

## Keuzes en open punten

- **Geblokkeerde zone en beslisvlak.** design.md laat het blok ook het beslisvlak vervangen; de beschermde invariant
  ‘beslissing vastleggen werkt zoals nu’ wint, dus het beslisvlak blijft, met de knop secundair. De ladder vervalt
  daar wel; de proef controleert dat.
- **Primaire knop bij een later snapshot.** Voorheen werd **Nieuwe analyse** primair bij een later snapshot; de
  spec maakt **Beslissing vastleggen** de enige primaire knop. De melding over het latere snapshot blijft letterlijk.
- ‘Beslissend: …’ verviel als losse regel; dezelfde waarde staat in het vak ‘Verkoopmultiple’ en in *Wat moet waar zijn?*.
- De 375-px-meting gebruikt de nagebootste nr. 5; de echte Ahold-run (langere zin, advies- en beslisregel) is aan de
  eigenaar in de acceptatie.
