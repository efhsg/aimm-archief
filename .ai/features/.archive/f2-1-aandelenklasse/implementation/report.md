# F2.1 aandelenklasse — Verslag

Bouw van [spec.md](../spec.md) volgens [plan.md](../plan.md), branch
`delivery/run-99-f2-1-aandelenklasse`, codecommit `699b99c`. Alle controles draaiden in
het eigen Compose-project van de worktree (`pm36-wt140-ddc4f9`) of in wegwerpprojecten
`aimm-verify-*`; niets tegen `aimm-dev`, niets tegen de echte leverancier.

## Wijzigingen

| Bestand | Wijziging |
|---|---|
| `backend/src/aimm/securities/contracts.py` | `SHARE_CLASSES` met de vijf vaste keuzes |
| `backend/src/aimm/securities/api.py` | `_share_class`: alleen bij aanmaken, exacte waarde na `strip()`, anders `InvalidIdentityError` (422 via de bestaande vertaling) |
| `frontend/src/components/security-create.tsx` | Verplichte `select` met lege, uitgeschakelde eerste optie; geen voorinvulling uit zoeken; toelichting na kiezen van een zoekresultaat |
| `scripts/identity-dossier.mjs` | `selectOption('Gewoon')`; controleert lege beginwaarde, de vijf keuzes en `valueMissing` |
| `backend/tests/test_security_identity.py` | Elke keuze wordt opgeslagen; `Gewone aandelen`, `gewoon` en leeg geweigerd zonder enige opslagaanroep |
| `backend/tests/test_identity_integration.py` | Bestaand aandeel met `Gewone aandelen`, `""` of `NULL` blijft via detail- en lijstroute leesbaar (PostgreSQL) |
| `README.md` | Vaste keuzes, weigering van andere waarden en waarom de eigenaar na zoeken zelf kiest |
| `project/aimm_todo.md` | Statusverwijzing naar dit verslag |

Ongewijzigd: leesmodellen (`share_class: str | None`), `StrictStr` aan de HTTP-grens en
dus de API-typen, zoeken, migraties, dependencies en beschermde paden.

## Bewijs

| Controle | Commando | Exit | Log |
|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0, `LAAG 1 GESLAAGD`, 107 passed | `artifacts/f2-1-aandelenklasse/check.log` |
| Integratie | `docker compose run --build --rm test` | 0, 18 passed (incl. 3 nieuwe leesbaarheidsgevallen) | `artifacts/f2-1-aandelenklasse/test.log` |
| Browserketen | `sh scripts/verify-f2.1.sh` | 0, `F2.1 VERIFICATIE GESLAAGD`, bron `699b99c`, werkboom schoon | `artifacts/verify-f2.1-20261106T182226Z.log` |
| Eenmalige webproef zoeken + dropdown | `sh -c '. artifacts/f2-1-aandelenklasse/web-proof.sh' scripts/web-proof` | 0, `F2.1 ZOEKEN WEBPROEF GESLAAGD` | `artifacts/web-proof-f2.1-aandelenklasse-20261106T182421Z.log` |

`sh scripts/verify-select.sh` selecteert precies deze drie projectcontroles.
Laag 1 en de integratietests draaiden op de werkboom vlak vóór de codecommit, met
dezelfde inhoud als `699b99c`.

De webproef is een kopie van de F2.1-zoekenproef met de nepleverancier
(`scripts/eodhd-fake.mjs`). Na het kiezen van een zoekresultaat is de dropdown leeg
(`valueMissing`), staat de toelichting er en verzendt **Aandeel aanmaken** niets; daarna
slaagt aanmaken met `Gewoon`. Het aantal leveranciersrequests is ongewijzigd ten
opzichte van die proef.

## Zelfcontrole

Geen punten te herstellen.

- Correct: `" Gewoon "` wordt `Gewoon`; `gewoon` en leeg geven 422 vóór de eerste write.
- Consistent: frontendlijst verwijst naar `SHARE_CLASSES`; README en browserscript bijgewerkt.
- Compleet: `git grep` op de oude toelichting en `.fill('Gewoon')` op dit veld: alleen de
  gearchiveerde proef in `.ai/features/.archive/f2-1-zoeken/` gebruikt nog `fill`; die is geen controle.
- YAGNI/KISS: geen tabel, route of beheerscherm; de frontend houdt de lijst als constante.

## Open punten

- Review en acceptatietest door Erwin op `aimm-dev` na release.
