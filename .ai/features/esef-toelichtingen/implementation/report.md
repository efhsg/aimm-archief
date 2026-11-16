# ESEF-toelichtingen — herstel ronde 3

Startcommit: `dcbbd8c6e3f4c421be30ba7fc38d7540be9c272b`.
De geaccepteerde spec is ongewijzigd, SHA-256
`8ba3b434dbf8d9368de3c294721b258dcd13c7c5a6f96126eabd0fcfd74a9ef4`.

## Herstel

- `backend/src/aimm/evidence/normalization.py`: verwijzingskoppen zoals Notes mogen
  naast jaarkolommen staan. Kostenrijen blijven uitgesloten als jaarkop.
- Jaarlabels worden als een reeks aan aansluitende bekende boekjaren getoetst,
  consequent op begin- of eindjaar. De hoogste kolom is niet automatisch de blokperiode.
  Volledige koppelingen gaan voor onvolledige; alleen bij de blokperiode mogen onbekende
  oudere jaarduren ontbreken. Verschillende passende koppelingen leveren geen waarde.
- Expliciete tabeldatums moeten bij de gekoppelde periodegrenzen passen, met de
  kolomposities uit het bestaande HTML-model voor colspan en rowspan. Een onleesbare
  of ambigue datum levert geen waarde. Ondersteund: ISO en Engelse maandnamen.
- De mypy-fout uit serverlog `#loop-log-2082-0` is bij de oorzaak aangepast:
  `year_numbers` en de kolomlabels gebruiken aparte variabelen met hun eigen type.
- `backend/tests/test_esef_toelichtingen.py`: kernregressies voor beide bevindingen,
  conflicterende datums, dubbelzinnige koppeling en het HTML-kolommodel. De eerdere
  reproducties voor kostenrijen en afwijkende boekjaren blijven behouden, evenals
  Ahold zonder datums, getagde voorrang en nil-uitgifte.

## Uitgevoerd bewijs

| Commando | Exit | Log en beslissende uitvoer |
|---|---|---|
| `cd backend && uv run --locked pytest tests/test_esef_toelichtingen.py -q` vóór herstel | 1, verwacht | `artifacts/esef-toelichtingen-herstel3-red.log`: 7 failed, 21 passed; beide reviewbevindingen gereproduceerd |
| Zelfde gerichte pytest-opdracht na herstel | 0 | `artifacts/esef-toelichtingen-herstel3-green.log`: 29 passed in 0.19s |
| `cd backend && uv run --locked ruff format src/aimm/evidence/normalization.py tests/test_esef_toelichtingen.py` en `uv run --locked ruff check --fix` op die bestanden | 0 | console; eigen bestanden geformatteerd, geen resterende meldingen |
| `sh scripts/verify-select.sh dcbbd8c6e3f4c421be30ba7fc38d7540be9c272b` | 0 | `artifacts/esef-toelichtingen-herstel3-select.log`: check.sh, integratiesuite, verify-f2.6.sh |
| `sh scripts/verify-f2.6.sh` op codecommit `75f40228169d10a05ae577b1139bc4999c6db223` | 0 | `artifacts/verify-f2.6-20261116T132503Z.log` (ook `artifacts/verify-f2.6-herstel3.log`): `F2.6 VERIFICATIE GESLAAGD`; bronversie en schone werkboom bevestigd bij start en einde |

De reproductie met 2024 / 29 December 2024 / 300 miljoen levert alleen 300 miljoen
voor 2024-12-29 als die jaarduur bekend is, anders geen waarde; nooit voor 2025-12-28.
€ million / Notes / 2025 / 2024 levert 3586000000 en 3477000000.

Zelfcontrole op de herstel-diff: normale en conflicterende periodekoppelingen en
de bronvoorrang nagelopen. Geen wijziging aan publieke contracten, importgrenzen,
transacties, snapshots, dependencies of migraties. Geen specbesluit nodig.

## Overdracht

De geselecteerde niet-live controle `verify-f2.6.sh` is na de codecommit geslaagd.
De nepleverancier ontving vier importrequests en geen extra request bij lokaal lezen.
Het script bevestigt dat geen containers, volumes, netwerken of images van zijn
wegwerpproject overbleven. Daarna is alleen dit verslag aangevuld.
Conform het bouwbeleid voert de server `check.sh` (inclusief mypy), de volledige
integratiesuite en live-acceptatie uit. Deze zijn in deze herstelronde niet lokaal
gedraaid. Daarna is een nieuwe onafhankelijke review in een andere sessie nodig.
De todo is in deze lus niet gewijzigd.
