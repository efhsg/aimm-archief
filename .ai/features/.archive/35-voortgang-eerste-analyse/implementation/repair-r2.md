# Herstelverslag R2 — Voortgang van de eerste analyse

## Wat nog niet vaststaat

- **R2-F2 is een opleverblokkade.** *Beheer → Prompts* bestaat pas met spec 34, en spec 34 staat niet op `main`
  (`git ls-tree -r main` noemt alleen `.ai/features/.archive/34-prompts-snoeien/{spec,design}.md`). De link in
  *Hoe werkt dit?* gaat naar `/beheer#prompts`, het adres uit het ontwerp van spec 34. Zodra spec 34 op `main`
  staat: die versie op de runbranch overnemen en controleren dat de link de echte sectie opent. Spec 34 is niet
  in dit herstel gebouwd.
- **Live-proef niet gedraaid.** `verify-ahold-keten-live.sh --acceptatie` vraagt EODHD en Claude. Het Python-fragment
  voor het klaarzetten is wel ongewijzigd uitgevoerd tegen PostgreSQL (zie R2-F1).

## Herstel per bevinding

| Bevinding | Herstel | Bewijs |
|---|---|---|
| R2-F1 | `scripts/verify-ahold-keten-live.sh`: het demosnapshot gaat via `PostgresEvidenceStore.add_snapshot` in een eigen sessie, net als in `test_eerste_analyse_integration.py`. Het krijgt een eigen UUID (`id=uuid4()`) en de onderneming van het demo-aandeel. Alle sleutels blijven actief. De hook controleert vier dingen: (1) de adviesmetingen horen via `analytics.runs` alleen bij het demo-aandeel (`ADVIESMETINGEN BIJ DEMO-RUN`); (2) de run is de run van het demo-aandeel; (3) Ahold heeft vóór en na het klaarzetten geen analyse (`AHOLD ZONDER ANALYSE`); (4) de medianen zijn 600, 30, 300 en 240 s (`GEMETEN DUREN KLAARGEZET`). | Het fragment is letterlijk uit het script gehaald en uitgevoerd in de integratiecontainer, met de app-rol op een vers aandeel en snapshot zoals in `test_herhaal_en_rechten`. Uitvoer: `ADVIESMETINGEN BIJ DEMO-RUN … van …`, `AHOLD ZONDER ANALYSE …`, `GEMETEN DUREN KLAARGEZET {'aannames': 600, 'bijstellen': 300, 'controle': 30, 'advies': 240}`, 1 passed (`artifacts/seed35.log`). De tijdelijke test is daarna verwijderd. |
| R2-F2 | Geen codewijziging; blokkade hierboven. | — |
| R2-F3 | De POST geeft `EersteAnalyseStart` terug: de bestaande opdrachtvelden plus `peildatum` van precies het snapshot dat de server koos (`start_met_peildatum`). De kaart zet snapshot, peildatum en opdrachtpeildatum direct uit dat antwoord, zonder op de volgende statuslezing te wachten. | `test_start_noemt_peildatum_van_nieuwer_snapshot_uit_ander_tabblad`: na een mislukte opdracht en een gelezen stand slaat een ander tabblad een nieuwer snapshot op. Het POST-antwoord noemt dan het nieuwe snapshot en zijn peildatum. `test_api_toegang_opslag_en_herstel` toetst de peildatum ook bij de gewone start. Daarnaast is de kaart als tekst gerenderd uit de oude stand plus het POST-antwoord: `href="#snapshots/s2"` en ‘snapshot van 4 dec 2026’ (`artifacts/render-r2.txt`). |

## Uitgevoerd

- `ruff format`, `ruff check` en `mypy` (backend), `tsc --noEmit` en `eslint` (frontend): geslaagd.
- `sh scripts/api-types.sh --check`: actueel, na het opnieuw genereren voor `EersteAnalyseStart`.
- Integratietests `test_eerste_analyse_integration.py` en `test_aanbevelingsopdracht_integration.py`: 22 geslaagd
  (`artifacts/int-35-r2.log`).

## Bestanden

`scripts/verify-ahold-keten-live.sh`, `backend/src/aimm/application/{eerste_analyse,eerste_analyse_contracts,http}.py`,
`backend/tests/test_eerste_analyse_integration.py`, `frontend/src/lib/api-client.ts`,
`frontend/src/components/security-analyses.tsx`, `frontend/src/generated/`.
