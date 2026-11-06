# F2.4 — Plan

Uitwerking van [spec.md](spec.md); de spec blijft leidend. Gelezen op `main` @ `457d3de`,
6 november 2026; controleer de regelnummers.

## Indeling

| Bestand | Inhoud |
|---|---|
| `backend/migrations/versions/0006_documents.py` | Tabel `evidence.documents`: `id`, `security_id` (uuid zonder foreign key, zoals `0005`), bestandsnaam, mediatype, grootte, `sha256`, relatieve verwijzing, tijdstip; uniek op `security_id` + `sha256`; rechten alleen lezen en toevoegen |
| `backend/src/aimm/evidence/contracts.py` | Publieke typen en fouten voor documenten |
| `backend/src/aimm/evidence/api.py` | Toevoegen, lijst en ophalen via Evidence |
| `backend/src/aimm/evidence/adapters/postgres.py` | Metadata |
| `backend/src/aimm/evidence/adapters/files.py` | Bestanden in de documentmap |
| `backend/src/aimm/application/` | Routes onder `/api/v1/securities/{id}/documents`; de use case controleert het aandeel via Securities |
| `frontend/src/components/` en `lib/api-client.ts` | Documentblok in `security-dossier.tsx` |
| `compose.yaml`, `docker/backend.Dockerfile`, `docker/backup.sh` | Volume `documents`, map van UID 1000, kopie in de back-up |
| `README.md`, `ARCHITECTURE.md`, `project/aimm_todo.md`, `project/aimm_techstack.md` | Volume, handmatig herstel, stand van de taak en het back-upbesluit |

## Keuzes

- **Upload als ruwe body, geen multipart.** FastAPI's `UploadFile` vraagt `python-multipart`,
  en `backend/pyproject.toml` is beschermd. De browser stuurt het bestand als body met het
  echte `Content-Type`; de naam gaat als URL-gecodeerde queryparameter mee. De route leest
  de stream en stopt boven 50 MB.
- **Bestaande guard.** De guard van wijzigende browserrequests (`application/http.py` rond
  r247) eist de web-origin en het JSON-mediatype. Houd de Origin-controle; de uploadroute
  controleert haar eigen toegestane typen. Verzwak de guard niet voor andere routes.
- **Opslag op inhoudshash.** Verwijzing: `<eerste twee hexadecimale tekens>/<sha256>`. Schrijf
  naar een tijdelijk bestand in dezelfde map, bereken de hash, `fsync`, en hernoem
  atomair. Daarna pas de metadata in de transactie. Een achtergebleven bestand zonder
  metadata is onschadelijk.
- **Gelijktijdig hetzelfde bestand.** De unieke sleutel beslist: bij een conflict geeft
  de route het bestaande document terug.
- **Pad oplossen.** De bestandsadapter weigert absolute paden en `..`, en controleert na
  `resolve()` dat het pad onder de documentmap blijft. De bestandsnaam komt nooit in het
  pad; hij staat alleen in de metadata en in `Content-Disposition`, veilig gecodeerd.
- **Download.** `Content-Disposition: attachment`, `X-Content-Type-Options: nosniff` en het
  opgeslagen mediatype.
- **Back-up.** Mount het volume alleen-lezen in de dienst `backup`. Kopieer ná de databasedump
  de ontbrekende bestanden naar `/backups/documents/`, eerst naar een tijdelijke naam en
  dan hernoemen. Bestanden zijn onveranderlijk, dus dit voegt alleen toe en valt buiten de
  rotatie. Doordat de kopie ná de dump volgt, staat elk bestand uit de dump erin. De
  dienst draait zonder capabilities: de bestanden moeten leesbaar zijn voor anderen
  (0644) en de mappen doorzoekbaar (0755).
- **Herstel.** Herstel via het menu raakt alleen de database. Omdat documenten niet
  verdwijnen, verwijst een oudere dump alleen naar bestanden die er staan. Beschrijf in de
  README hoe het volume uit `/backups/documents` wordt teruggezet bij verlies.
- **Web-ingang.** Uploads gaan via de rewrite van Next.js. Controleer met een bestand van 50 MB
  dat die de body heel doorgeeft. Lukt dat niet, stop dan en meld het; kies geen tweede
  ingang buiten de bestaande toegang.

## Tests

Volg `.claude/rules/testing.md`. Essentieel, omdat dit bronbewijs is en de eerste bestanden
op eigen opslag:

- bytes en hash blijven gelijk; hetzelfde bestand tweemaal geeft één document;
- geen document of inhoud over de dossiergrens, en geen pad buiten de documentmap;
- de weigeringen uit de spec laten geen metadata achter.

Bewijs de back-upkopie en de upload van 50 MB in een eigen wegwerpinstantie of worktree en leg
dat vast in het verslag; `scripts/verify-*` en `scripts/verify-select.sh` zijn beschermd.
Draai `sh scripts/verify-backup.sh` als regressie. Knoppen en teksten krijgen geen eigen test.
Gebruik geen echte documenten en niet `aimm-dev`.
