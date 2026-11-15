# Rapportage-identiteit op ISIN — Verslag van de bouwstap

**Spec:** [spec.md](../spec.md), SHA-256 `c4d6a83e…6d`, broncommit `b0049bb`.
**Branch:** `delivery/run-149-identiteit-op-isin`. Dit verslag beschrijft alleen de bouwstap.
Niets draaide tegen `aimm-dev`.

## Wijzigingen

| Bestand | Wijziging |
|---|---|
| `backend/src/aimm/evidence/adapters/esef.py` | `find_identity` neemt de records van de zoekvraag op naam en die op ISIN samen als kandidaat, één keer per LEI, eerst in de volgorde van de naamzoekvraag. `isin_linked` blijft alleen voor LEI's uit de zoekvraag op ISIN; `_registered` geldt voor alle kandidaten. Geen extra GLEIF-request. Docstring beschrijft de werking |
| `backend/tests/test_reporting_identity.py` | Meetbare acceptatie 1 (alleen een treffer op ISIN: enige kandidaat, voorgeselecteerd, geen melding) en 2 (A, B en C elk één keer; melding "Meer dan één kandidaat…"). Het bestaande geval "Geen treffer" krijgt ook geen treffer op ISIN (acceptatie 3) |
| `scripts/verify-esef-live.sh` | Nieuwe laatste stap: `aimm identiteit zoek "Koninklijke Ahold Delhaize NV" --isin NL0011794037`, verwacht `^\* esef 724500C9GNBV20UYRX36 ` en de voorselectie |
| `ARCHITECTURE.md`, `README.md` | Zoeken op naam en ISIN; treffers van beide GLEIF-vragen zijn kandidaat |

Geen nieuwe dependency, geen migratie, geen wijziging van API of frontend.

## Bewijs

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Gerichte tests | `uv run pytest -q tests/test_reporting_identity.py` (in `backend/`) | 0 | `16 passed`; tegen de oude adapter faalden precies de twee nieuwe tests |
| Laag 1 | `sh scripts/check.sh` | 0 | `LAAG 1 GESLAAGD` |
| Selectie | `sh scripts/verify-select.sh b0049bb` | 0 | alleen `check.sh` en `test`; geen verify-script geselecteerd |
| Korte live-zoekvraag | `uv run aimm identiteit zoek "Koninklijke Ahold Delhaize NV" --isin NL0011794037` | 0 | zie hieronder |

Uitvoer van de live-zoekvraag tegen GLEIF en het register (geen sleutel, geen database):

```
Kandidaten: 1
* esef 724500C9GNBV20UYRX36  Koninklijke Ahold Delhaize N.V. (NL, ACTIVE/ISSUED): ISIN-koppeling, rapportages aanwezig
Voorgeselecteerd: esef 724500C9GNBV20UYRX36
```

Volgens testing.md draaide ik als bouwer niet de integratiesuite (`test`) en niet
`verify-esef-live.sh`; dat laatste is de Acceptatietest eigenaar. Logs onder `artifacts/`
verdwijnen met de worktree.

## Zelfcontrole

Geen punten. Normaal geval (naam en ISIN met overlap) en faalgeval (onleesbaar GLEIF-antwoord
valt nog vóór het samenvoegen af) doorgelopen; invarianten getoetst: zoeken schrijft niets,
`isin_linked` alleen uit de zoekvraag op ISIN.

## Open punten

- Geen.

<!-- promptmanager-loop-run-trace run=149 -->
## Runspoor looprun #149

Dit runspoor vat het opgeslagen bewijs van looprun #149 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 149
- Keten: `Implementation loop`
- Branch: `delivery/run-149-identiteit-op-isin` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `e4b6232819f2`, spec `c4d6a83ea66b`

### Release

- Releasecommit: `750f9130754d`
- Mergecommit: `3179eba4842a`
- Gedeployde commit: `3179eba4842a`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e4b6232819f2`, spec `c4d6a83ea66b`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e4b6232819f2`, spec `c4d6a83ea66b`
- Eerdere controlerondes: 0

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `e4b6232819f2`, spec `c4d6a83ea66b`, bevindingen: geen bevindingen

### Acceptatieproeven

- Versie `750f9130754d`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-15 13:45:48: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
