# F2.9 waarneming — Uitvoering (run 113)

**Spec:** [spec.md](../spec.md), SHA-256 `0fc30d9f…4f235`, broncommit `316795c`.
**Branch:** `delivery/run-113-f2-9-waarneming`. Dit verslag beschrijft alleen de bouwstap.

## Resultaat

- **Migratie 0013**: `evidence.manual_observations` (onderneming als `uuid`, begrip,
  periodesoort, label, begin alleen bij een stroom, einde, waarde, eenheid `bedrag`/`aantal`,
  valuta, document met verwijzende sleutel zonder cascade, positie ≥ 1, reden, betwiste
  waarde met bronsoort, filing- of leverings-ID en bronpad, vastlegmoment),
  `evidence.observation_withdrawals` (reden, moment) en `evidence.document_withdrawals`
  (moment). `aimm_app` krijgt alleen `SELECT, INSERT`. Alleen vooruit.
- **Contracten**: `ObservationInput`, `ManualObservation` (met `location`:
  `p. <n>` of `passage <n>`), `DisputedValue`, `InvalidObservationError`;
  `SourceKind` krijgt `document`, `SourceValue` een optionele `disputed`;
  `Document.withdrawn_at`.
- **Vastleggen** (`Evidence.record_observation`): reden, begrip (alleen `bedrag`/`aantal`),
  getal, teken, valuta en positie ≥ 1 vóór de opslag; daarna het label in de actuele
  kalender, het document van het effect onder `FOR SHARE` (niet ingetrokken, positie ≤ het
  aantal pagina's of passages als de extractie dat kent) en bij `--corrigeert` de betwiste
  waarde uit `confirm` over de ESEF- en EODHD-waarden (geen of meer dan één verschillende
  waarde: geweigerd). Intrekken via een `ON CONFLICT DO NOTHING` op de primaire sleutel.
- **Bevestiging** (`completeness.confirm`): derde parameter met handmatige waarnemingen;
  ingetrokken tellen niet mee. Documentstroom koppelt op soort, begin en einde, een stand
  aan een periode-einde. Bevestigd bij minstens twee bronsoorten. Conflictreden tussen
  bronnen: waarde per bronsoort in de volgorde esef, eodhd, document; binnen de documenten
  `document verschilt: waarneming <id> …`. Zonder documentwaarde is de uitvoer gelijk aan
  spec 1 (bestaande tests ongewijzigd groen).
- **Verwijderen** (`use_cases.delete_document`, de enige keuzeplek): het document wordt
  exclusief vergrendeld; met een verwijzende waarneming (ook ingetrokken) volgt intrekken,
  anders het wissen van F2.4. HTTP `DELETE` geeft `204` of `200` met het document;
  `DocumentResponse.withdrawn_at`; OpenAPI en gegenereerde typen bijgewerkt.
- **Frontend**: de bevestigingsvraag noemt het intrekken; na intrekken een melding, de regel
  "Ingetrokken op …" en geen knop Verwijderen. De e2e-fixture kreeg `withdrawn_at: null`.
- **CLI**: `aimm waarneming vastleggen|intrekken`; `aimm bevestiging` toont documentwaarden
  met vindplaats en ID, en bij een correctie `; corrigeert <bron> <waarde> — …`. Fout: exit 1.
- **Live-proef** `scripts/verify-f2.9-live.sh`: na de bestaande stappen download, hash,
  toevoegen, wachten op extractie, twee waarnemingen (pagina 3), bevestiging, verwijderen
  (200 en intrekmoment in de lijst) en intrekken, met letterlijke regels uit de spec.
- **Documentatie**: README (sectie Handmatige waarneming, Intrekken bij Documenten,
  bevestiging), canonical-validatie §4 punt 7, ARCHITECTURE.md, todo.
- Niet gewijzigd: import, normalisatie, `CATALOG_VERSION` (4), volledigheidscontrole,
  beschermde paden.

## Tests

- `tests/test_bevestiging.py` (puur): EODHD en document gelijk voor een kwartaal is
  bevestigd; alleen document is één bron; ESEF 100, EODHD 101, document 100 geeft
  `esef 100, eodhd 101, document 100`; twee documentwaarden 100/99 is een conflict binnen de
  bron; een ingetrokken waarneming telt niet; een documentstroom 1-1 t/m 31-12-2025 koppelt
  niet aan boekjaar t/m 28-12; een documentstand koppelt aan het kwartaaleinde.
- `tests/test_waarneming_integration.py` (PostgreSQL, 8 tests): boekjaar-, kwartaalstroom,
  stand en aantal opslaan en teruglezen; vijftien weigergevallen met reden en zonder opslag
  (ook `--corrigeert eodhd` zonder EODHD-waarde); intrekken met de weigeringen; correctie op
  EODHD met geblokkeerd netwerk (nul requests, bronwaarden ongewijzigd); verwijderen met een
  ingetrokken waarneming (200, bestand, passages, download, lijst, opnieuw verwijderen,
  opnieuw toevoegen) naast wissen zonder verwijzing (204); de keten als `aimm_app` plus een
  `DELETE` op `evidence.documents` die op `fk_manual_observations_document` faalt;
  gelijktijdig vastleggen en verwijderen in beide volgordes.
- Mutatiecontrole: zonder de gedeelde lock bij vastleggen faalden beide
  gelijktijdigheidstests (`ForeignKeyViolation`); daarna hersteld.
- Vooraf gecontroleerd: de PDF heeft SHA-256 `b4f2e280…fdae91`, 111 pagina's, en pagina 3
  bevat "Net sales … 89,356" en "Income before income taxes 2,895".

## Bewijs op commit `15613d3`

| Controle | Commando | Exit | Relevante uitvoer |
|---|---|---|---|
| Selectie | `sh scripts/verify-select.sh` | 0 | `check.sh`, `docker compose run --build --rm test`, `verify-1b.sh`, `verify-f2.1.sh`, `verify-f2.6.sh` |
| Laag 1 | `sh scripts/check.sh` | 0 | `178 passed, 78 deselected`; `API-typen actueel`; `LAAG 1 GESLAAGD` |
| Integratiesuite | `docker compose run --build --rm test` | 0 | `78 passed, 178 deselected` |
| F2.6 | `sh scripts/verify-f2.6.sh` | 0 | bronversie `15613d3…` begin en eind, werkboom schoon; `F2.6 VERIFICATIE GESLAAGD` |
| F2.1 | `sh scripts/verify-f2.1.sh` | 0 | `F2.1 VERIFICATIE GESLAAGD` |
| 1b | `sh scripts/verify-1b.sh` | 0 | Playwright `1 passed`; `ALLE CONTROLES GESLAAGD` |
| Live-proef zonder sleutel | `env -u EODHD_API_KEY sh scripts/verify-f2.9-live.sh` | 2 | `Geweigerd: EODHD_API_KEY ontbreekt…`; geen log aangemaakt |

Logs (verdwijnen met de worktree): `artifacts/f2-9-w-check-15613d3.log`,
`artifacts/f2-9-w-test-15613d3.log`, `artifacts/verify-f2.6-20261109T192403Z.log`,
`artifacts/verify-f2.1-20261109T192730Z.log`, `artifacts/verify-1b-20261109T192909Z.log`.
Alle wegwerpprojecten zijn opgeruimd.

Zelfcontrole: 2 punten hersteld (KISS: `recorded_at` zonder databasedefault naast de
applicatiewaarde; Consistent: de publieke toetsfunctie met privé resultaattype privé gemaakt).

## Open

- De live-proef met `EODHD_API_KEY` (Acceptatietest eigenaar) is in deze stap niet
  gedraaid; die hoort bij de acceptatie.
- Geen aparte browsercontrole van de ingetrokken weergave in het dossier; alleen statische
  controles en de bestaande Playwright-smoketest (verwijderen met 204).
