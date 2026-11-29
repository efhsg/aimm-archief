# Bouwverslag documenten-actueel

Gebouwd tegen de vastgezette spec met SHA-256
`c5669c2c1f1df3bff253f6412a20bbc2ce726016c6aabbdf5e9d2596166d0f7d`.
De spec en beschermde bestanden zijn ongewijzigd.

## Gedrag en bewijs per eis

| Eis | Wat deze stap bouwde | Uitgevoerd bewijs |
|---|---|---|
| 1. Dekking | Evidence leest kandidaten uit alle opgeslagen zoekruns. Alleen `toegevoegd` en `al aanwezig` met een bestaand, niet-ingetrokken document dekken exact de vastgelegde periode. | `test_alleen_geslaagde_kandidaat_met_actief_document_dekt_vastgelegde_periode`: beide uitkomsten, intrekking, gewist document, overgeslagen kandidaat en ontbrekende zoekperiode. |
| 2. Verwachting | Pure afleiding verschuift het laatste kalenderboekjaar en zijn kwartalen met de boekjaarlengte. De 60/120-dagengrens is inclusief; verwachting vereist voorgangerdekking. De kalender wordt niet geschreven. | `test_ahold_afleiding_blijft_buiten_de_kalender`, `test_publicatietermijn_inclusief_grens` en `test_jaarverwachting_vraagt_dekking_van_hetzelfde_jaar_eerder`. |
| 3. Actualiteit | `Evidence.document_actualiteit(security_id, reference_date)` levert status, reden, ontbrekende labels of nieuwste periode met document-ID. Application sluit de bestaande Securities-identiteit en Evidence-kalender aan binnen dezelfde leestransactie. | `test_statussen_en_ongedekte_voorganger` toetst alle statussen en een gedekt jaarbericht met leeg venster. PostgreSQL-ketentest `test_documentactualiteit_van_voorgangers_tot_nieuwste_kwartaal` doorloopt twee zoekruns tot actueel met 2026-Q3 op 3 december. De aanbevelingsaansluiting ontbreekt; zie open punten. |
| 4. Zoeken | Optionele peildatum op de bestaande startroute; de HTTP-knop geeft vandaag mee. Afgeleide ongedekte perioden en hun ongedekte voorgangers delen de bestaande sortering en limiet met de open kalenderperioden. Een bekende URL koppelt direct het bestaande document, zonder ophalen. | `test_zoekperioden_met_ongedekte_voorganger_en_bestaande_volgorde`; bestaande PostgreSQL-test `test_ma1_ma5_kandidaten_worden_gecontroleerd_begrensd_en_niet_dubbel_toegevoegd` controleert bekende URL, nul nieuwe ophaling daarvoor, https, gevraagde periode, grens en deduplicatie. |
| Ketentabel | `documenten-actueel` staat bij `actualiteit`, zonder afhankelijkheid van andere vervolgstappen. De stap gebruikt vaste proefbronnen voor 2025-Q1–Q3, daarna uitsluitend voor de uiteindelijke zoekbeurt de AI-zoekpoort. EODHD blijft na de basis gesloten. | Shellsyntax gecontroleerd. Live-uitvoering blijft open wegens de tegenstrijdige peildatumeis hieronder. |

## Gewijzigde bestanden

- `backend/src/aimm/evidence/actualiteit.py`: pure periode-, dekkings- en statusregels.
- `backend/src/aimm/evidence/contracts.py`, `api.py` en `adapters/postgres.py`: publiek actualiteitscontract, lokale zoekhistorie en periodekeuze.
- `backend/src/aimm/application/bootstrap.py`, `use_cases.py` en `http.py`: bestaande transacties, optionele peildatum en koppeling van bekende URL's.
- `backend/tests/test_documenten_actueel.py` en `test_rapporten_zoeken_integration.py`: gericht bewijs voor de bronregels en zoekketen.
- `scripts/verify-ahold-keten-live.sh`: de voorgeschreven ketenstap.
- Dit verslag. Geen migratie, UI-, rapport- of aannamewijzigingen.

## Controles

| Commando | Resultaat | Log |
|---|---|---|
| Vanuit `backend`: `uv run --locked ruff format --check .`, `uv run --locked ruff check .`, `uv run --locked mypy`, `uv run --locked lint-imports`, `uv run --locked pytest -q tests/test_documenten_actueel.py tests/test_rapporten_zoeken.py` | Exit 0; 23 tests; 15 importcontracten intact | `artifacts/documenten-gericht.log` |
| `docker compose run --build --rm test pytest -m integration tests/test_rapporten_zoeken_integration.py` | Exit 0; 9 tests, synthetische bronnen en geïsoleerde PostgreSQL-testdatabase | `artifacts/documenten-integratie.log` |
| `sh -n scripts/verify-ahold-keten-live.sh`; Python-heredoc van `actualiteit` parsen met `ast.parse`; `git diff --check` | Exit 0 | terminal |
| `sh scripts/verify-select.sh` | Exit 0; selecteert laag 1, integratiesuite en `verify-f2.6` | `artifacts/documenten-selectie.log` |
| `sh scripts/verify-f2.6.sh` | Exit 0; vier datasets via de nepleverancier, lokaal lezen zonder leveranciersrequests, opgeslagen analyseruns en controle op geheimen. Getoetste codecommit `f73268c`; wegwerpproject opgeruimd. | `artifacts/verify-f2.6-20261129T182035Z.log` |
| `sh scripts/check.sh` en volledige integratiesuite | Niet door deze bouwstap gedraaid; de lus draait deze servercontroles volgens `.claude/rules/testing.md`. | Geen uitvoeringsclaim |
| `sh scripts/verify-ahold-keten-live.sh --acceptatie` | Niet gedraaid wegens specconflict. Echte 2026-documenten zijn daarmee nog niet aangetoond. | Geen uitvoeringsclaim |

## Open punten voor de Director

1. **Tegenstrijdige peildatum.** De Ahold-kalender geeft 2025-Q3 als 14 juli–5 oktober 2025.
   Verschuiven met de lengte van boekjaar 2025 (364 dagen) geeft 2026-Q3 als
   13 juli–4 oktober 2026. Einde + 60 dagen is **3 december 2026**. De meetbare eis vraagt
   Q3 al op **28 november 2026** te verwachten en te zoeken. Beide eisen kunnen niet tegelijk
   gelden. De code volgt Resultaat 2 en 4. De ketenstap bewaart de opgegeven Q3-eis en stopt
   op de ontbrekende Q3-verwachting voordat de AI-zoekbeurt begint. De PostgreSQL-ketentest
   bewijst expliciet Q1/Q2 op 28 november en Q1/Q2/Q3 op 3 december. Voorstel aan de Director:
   laat de proefpeildatum wijzigen naar 3 december 2026; de spec is hier niet aangepast.
2. **Aanbevelingsopdracht ontbreekt in de werkboom.** Er is geen geïmplementeerde
   aanbevelingsopdracht die dit contract kan consumeren. Deze stap levert het Evidence-contract,
   maar voegt geen nieuwe aanbevelingsroute toe. Dit deel van Resultaat 3 blijft open.
3. Het in de rol genoemde `project/aimm_development_standards.md` bestaat niet. Gevolgd zijn
   `CLAUDE.md`, alle `.claude/rules/`, de projectconfiguratie en de bestaande modulepatronen.
