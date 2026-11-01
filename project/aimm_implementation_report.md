# AIMM — Implementatieverslag fase 2

Voorgaande uitvoering en auditherstel: [archief fase 1](aimm_implementation_report_phase1.md).

## Databaseback-up (Claude, 1 november)

Branch `feature/db-backup`: `2cb73b8` deelt de wegwerpprojectlogica van `verify-1b.sh`
in `scripts/verify-lib.sh`; `0d2a4d7` voegt de back-up toe volgens het
[back-upbeleid](aimm_techstack.md#back-up--vastgesteld). Niet gemerged; aimm-dev is
niet gebruikt of gewijzigd.

**Keuze.** Een aparte Compose-dienst `backup` maakt en herstelt de dumps met de
migratierol, net als `migrate`, en de API legt alleen een aanvraag vast in schema
`backup`. Daarvoor krijgt `aimm_app` alleen leesrecht op dat schema en `INSERT` op de
kolommen `kind` en `file` van `backup.jobs`; dumpen, herstellen en de back-upmap blijven
buiten de API.

| Punt | Commando | Exit | Log |
|---|---|---|---|
| Laag 1 op `0d2a4d7` | `sh scripts/check.sh` | 0 | terminal (`LAAG 1 GESLAAGD`) |
| Back-up automatisch (stap 5) en via het menu (stap 7) | `sh scripts/verify-backup.sh` | 0 | `artifacts/verify-backup-20261101T151042Z.log`, `…-back-up.png` |
| Rotatie: 30 eigen bestanden + 1, de oudste weg, vier vreemde bestanden blijven (stap 8) | idem | 0 | idem |
| Herstel via het menu; data gelijk aan de back-up; `pre-restore` bevat de stand van vóór herstel (stap 9); mislukt herstel laat de data staan (stap 10) | idem | 0 | idem, `…-herstel.png` |
| Niet-main: volume `backups`; met `AIMM_BACKUP_DIR` weigert de dienst en blijft de testmap leeg (stappen 5 en 6) | idem | 0 | idem |
| Rechten `aimm_app` op schema `backup` (stap 4) | idem | 0 | idem |
| Fase 1 na de refactor | `sh scripts/verify-1b.sh` | 0 | `artifacts/verify-1b-20261101T151144Z.log` |

Daarnaast handmatig in de eigen worktree-instantie: herstel van de oudste van 30
back-ups slaagt; die wordt pas na het herstel weggeroteerd.

Open punten:

- Voorwaarde niet vervuld: de Drive-map is niet zichtbaar in de agent-Engine (`mkdir
  /home/esg/gdrive: permission denied`), en de PromptManager-README beschrijft geen
  Drive-stap. Schrijven naar Drive door main is daarom niet getoetst. De map moet
  schrijfbaar zijn voor UID 999 in de container (op de agent-Engine een subuid van
  `pma-docker`).
- Na de merge: `AIMM_BACKUP_DIR` in de `.env` van main en aimm-dev bijwerken (README:
  [Back-up en herstel](../README.md#back-up-en-herstel)).
- Herstel gaat uit van hetzelfde schema als de back-up. Na een latere migratie kan herstel
  van een oudere back-up mislukken (database ongewijzigd) of een migratie vragen.
- Niet aangepast, voor Erwin: MVP-criterium 12 (bronbestanden in de back-up) en F5.5/F6.5
  in het plan van aanpak (sessieopslag en volledige instantie herstellen) wijken af van
  het nieuwe beleid.
- Review door Codex.
