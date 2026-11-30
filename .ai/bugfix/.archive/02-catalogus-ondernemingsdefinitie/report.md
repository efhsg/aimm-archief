# Catalogusdefinities vragen het model naar de Ahold-definitie

**Status:** open
**Vastgelegd:** 29 november 2026 (beoordeling van de generieke werking van kasbrug-kruistoets)
**Herkomst:** code-inspectie op `141808d`; geen run of data.
**Git-basis bij onderzoek:** `141808d`
**Spec:** [Documentcijfers](../../../features/.archive/documentcijfers/spec.md)

## Symptoom

Bij elk aandeel vraagt de figure-run het model naar ‘Underlying bedrijfsresultaat (Ahold-definitie)’ en naar
guidance met ‘Ahold-definitie’. Bij resultaat vóór belasting krijgt het model een regel die alleen voor Ahold
geldt. Voor een andere onderneming is die vraag onjuist of misleidend.

## Oorzaak

`_question_definition` in `backend/src/aimm/evidence/api.py` (regel 1037) geeft de catalogusdefinitie letterlijk
mee in de vraag aan het model. Drie definities in `backend/src/aimm/evidence/catalog.py` noemen Ahold:
- `underlying_bedrijfsresultaat` (regel 121);
- `resultaat_voor_belasting` (regel 161);
- `guidance` (regel 457).

## Gewenst gedrag

- `underlying_bedrijfsresultaat`: ‘Underlying bedrijfsresultaat volgens de definitie van de onderneming’.
- `resultaat_voor_belasting`: ‘Resultaat vóór belasting zoals de onderneming het rapporteert, ook als het aandeel
  in het resultaat van joint ventures en deelnemingen daarbuiten valt’.
- `guidance`: ‘definitie van de onderneming’ in plaats van ‘Ahold-definitie’.
- `CATALOG_VERSION` gaat naar 15, volgens de regel in `catalog.py`. Begrippen, bronvolgorde, teken en eenheid
  blijven gelijk. Geen migratie.
- Geen definitie in de catalogus noemt nog een onderneming.

## Acceptatie

- **Eenheidstest:** geen catalogusdefinitie bevat ‘Ahold’, en `_question_definition` van de drie begrippen geeft
  de nieuwe tekst.
- `sh scripts/check.sh` slaagt.

Erwin hoeft niets te openen: de wijziging zit alleen in de vraag aan het model, en de servercontroles leveren het
bewijs.

## Reparatie

**Oorzaak:** zoals hierboven. `_question_definition` geeft de catalogusdefinitie letterlijk door, en drie
definities in `catalog.py` noemden Ahold.

**Wijziging:**
- `backend/src/aimm/evidence/catalog.py`: de drie definities hebben de tekst uit Gewenst gedrag;
  `CATALOG_VERSION` gaat van 14 naar 15, met een regel ‘Ondernemingsdefinities (sinds versie 15)’ in de
  docstring. Begrippen, bronvolgorde, teken en eenheid blijven gelijk; geen migratie. Ahold staat in
  `catalog.py` alleen nog in docstringtekst over de bronbevindingen, niet in een definitie.
- `backend/tests/test_documentcijfers.py`: `test_bugfix02_de_vraag_volgt_de_definitie_van_de_onderneming`
  (per begrip bevat `_question_definition` de nieuwe tekst en geen ‘Ahold’) en
  `test_bugfix02_geen_catalogusdefinitie_noemt_een_onderneming`.
- `backend/tests/test_evidence_volledigheid.py`: de vaste verwachting `catalog_version == 14` wordt 15.

**Controles (in deze stap):**
- `uv run pytest -q tests/test_documentcijfers.py tests/test_evidence_volledigheid.py tests/test_kasbrug.py`:
  132 passed, exit 0.
- `uv run ruff check src/aimm/evidence/catalog.py tests/` en `ruff format --check` op de drie bestanden:
  geslaagd, exit 0.
- `sh scripts/verify-select.sh main` selecteert `sh scripts/check.sh` (laag 1); die draait de server in de lus
  en is in deze stap niet zelf gedraaid: uitslag onbekend.

<!-- promptmanager-loop-run-trace run=246 -->
### Runspoor looprun #246

Dit runspoor vat het opgeslagen bewijs van looprun #246 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 246
- Keten: `Bugfixlus`
- Branch: `delivery/run-246-02-catalogus-ondernemingsdefinitie` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `03af5b9c25ca`, spec `61685a63b5cc`

#### Release

- Releasecommit: `07a69bc871ec`
- Mergecommit: `f8b6e29cca08`
- Gedeployde commit: `f8b6e29cca08`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `03af5b9c25ca`, spec `61685a63b5cc`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `03af5b9c25ca`, spec `61685a63b5cc`
- Eerdere controlerondes: 0

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `03af5b9c25ca`, spec `61685a63b5cc`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #4052): controles green in 142 s, review in 39 s

#### Acceptatieproeven

- Versie `07a69bc871ec`: AKKOORD

#### Eigenaarsbesluiten

- 2026-11-30 11:14:12: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
