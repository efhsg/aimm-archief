# F2.4 herstel — Plan

Uitwerking van [spec.md](spec.md); de spec blijft leidend. Gelezen op `main` @ `c44a2ae`,
6 november 2026; controleer de regelnummers.

## Herhaalbare controle

- `proof.md` (verwijderd in run 97; zie git-historie `499bcfc`) bevatte de eenmalige proeven uit run 96; die draaiden groen. Gebruik ze als
  bron voor de stappen. Ze zijn geen eindproduct: de vaste projectnaam en vaste paden horen niet
  in `verify-backup.sh`, en verwijder `proof.md` in deze opdracht als de stappen zijn overgenomen.
- Voeg geen eigen verify-script toe: `check.sh` draait `verify-select.sh --check`, dat elk script
  in de koppeling verwacht, en `verify-backup` is al gekoppeld aan `docker/backup.sh`.
- `verify-backup.sh` bevat de mountcontrole al sinds run 96 en draait in een eigen wegwerpproject.
  Voeg de nieuwe stappen toe na de bestaande back-up- en herstelstappen. De `e2e`-dienst levert
  Node voor de web-proef; een aandeel maken gaat via de API.
- Laat een mislukte kopie optreden zoals de proef deed: maak in het wegwerpproject een bestand
  tijdelijk onleesbaar (0600), en zet het daarna terug.
- Voeg in `verify-select.sh` alleen de regel `frontend/next.config.ts   verify-backup` toe.

## Kortere transactie

Nu doet `Evidence.add_document` (`evidence/api.py`) alles in de transactie van `runtime.evidence`:
valideren, hashen, opzoeken, `files.store` en invoegen. De volgorde na de wijziging:

1. Buiten een transactie: `document_media_type` en de SHA-256.
2. Korte transactie: bestaat het document al? Dan is het klaar.
3. Buiten een transactie: `files.store`.
4. Korte transactie: de metadata invoegen; een conflict geeft het bestaande document.

`Runtime` maakt de bestandsadapter al eenmalig aan. Geef `use_cases.add_document` wat het nodig
heeft zonder dat Application de adapter kent; kies de kleinste vorm die past bij de codestandaard.
De controle op het aandeel via Securities blijft vooraan. De bestaande gelijktijdigheidstest blijft
de bewaking dat dit veilig is; een bestand zonder metadata was al toegestaan.

## Duurzaam schrijven

In `adapters/files.py`: maakt `store` de submap nieuw aan, doe dan na het hernoemen ook `fsync` op
de documentmap, naast de bestaande `fsync` op de submap. Dit is niet zinvol te testen zonder
stroomstoring; geen eigen test.

## Stand bijwerken

- `project/aimm_todo.md`: de statusregel bovenaan. F2.4 is geaccepteerd door de eigenaar op 6 november
  2026 (run 96). De taken voor F2.1 en voor notities en zoeken blijven open.
- `.ai/features/.archive/f2-4/spec.md`: één zin bij de beschermde invarianten over de uitzondering voor de
  mountcontroles, met verwijzing naar het verslag.
- Verwijder `.ai/features/.archive/f2-4/`: dat is een kopie, de originelen staan in `.ai/features/.archive/f2-4/`.

## Tests

Volg `.claude/rules/testing.md`. Eén nieuwe test is genoeg: een nep-opslag die vaststelt dat er
tijdens `store` geen transactie open is. De web- en back-upcontroles staan in `verify-backup.sh`.
Draai `sh scripts/verify-backup.sh` zelf en leg commando, exitstatus en log vast in het verslag.
