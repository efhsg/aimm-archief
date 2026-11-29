# Build — herstel Review #3895

Datum: 29 november 2026. Alleen de vijf opgegeven bevindingen hersteld.
Productcode en proef getest op commit `11ad40747e5ebcc84d0ca192936a183ab4c4c7fe`.
De live-proef begon en eindigde op die commit met een schone werkboom.

## Bewijs per bevinding

Het leidende uitvoeringslog is
[`artifacts/verify-ahold-keten-live-20261129T202849Z.log`](../../../../artifacts/verify-ahold-keten-live-20261129T202849Z.log).

| Bevinding | Herstel en waarom de eis nu houdt | Uitgevoerd bewijs |
|---|---|---|
| R1-F1 | `kasbrug` kopieert het aannamebestand naar de API-container en geeft het pad als Python-argument door. Python leest dat bestand expliciet. De stdin-afhandeling van `must` en andere stappen is ongewijzigd. | De volledige acceptatiestap bereikt de opgeslagen v7-run; logregel 430, eindresultaat regel 563. |
| R1-F2 | De proef gebruikt de bestaande leidende jaarwaarneming voor leningrente. Voor andere waarnemingen vraagt zij Evidence of een expliciete keuze nodig is en legt die alleen dan vast. Het nieuwe snapshot moet het verwachte rentebedrag met bronwaarde en niet-lege vindplaats bevatten. | Regels 422–429: 2025 `leidend`, €261.000.000, `ahold-delhaize-q4-2025-summary-report.pdf p. 17`; 2024 €230.000.000 met vindplaats. In deze gebonden bronset zijn de andere posten bevestigd en behoeven ze geen keuze. |
| R1-F3 | De renderer geeft de status met reden meer hoogte en plaatst de referentieregel op basis van de werkelijk gebruikte teksthoogte binnen het kasbrugblok. De proef gebruikt de margevariant van 3,4%, slaat een verklaring van 163 tekens op en controleert de volledige verklaring in de uitgelezen PDF. | Regel 468: volledige reden, 163 tekens. P. 4 van [PDF](../../../../artifacts/review-3895-kasbrug.pdf) en [uitgelezen tekst](../../../../artifacts/review-3895-kasbrug.txt). |
| R1-F4 | De reden naast ontbrekende scenariopunten benoemt expliciet de onbewezen of ongelijke kasbasis op H. Zij gebruikt daarvoor niet langer de reden van de J1-vergelijking. De proef maakt zowel een volledig onbewezen model als een run met bewezen J1 en onbewezen H; H is jaar 3, niet het laatste van de vier invoerjaren. | Regel 469 volgt pas na beide PDF-asserties. [Uitgelezen H-proef](../../../../artifacts/review-3895-h-onbewezen.txt), p. 2: ‘Scenariopunten ontbreken: kasbasis op H is onbewezen of ongelijk.’ P. 4 behoudt de J1-vergelijking. |
| R1-F5 | De bestaande `kasblokken`-proef leest de opgeslagen v7-toets, controleert status, redenen en alle vergelijkingsrijen op weergaveprecisie. Zij bepaalt de kasbufferschaal uit de kasbufferkop en behoudt de controles op alle jaarrijen, vervolgpagina’s en de opgeslagen jaarbrugcontrole. `kasbrug` voert deze bestaande proef ook uit. | Regels 538–544: zes vergelijkingsrijen en totaal; 546–551: Opening en J1–J4 precies eenmaal; 552: jaarbrugverschil 0 binnen tolerantie 25; 553: `KASBLOKKEN GETOETST capaciteit`. |

## Gewijzigde bestanden

- `scripts/verify-ahold-keten-live.sh`: bestandsinvoer, bronkeuze, snapshotbewijs, marge- en H-proeven en v7-kasblokkencontrole.
- `backend/src/aimm/report/company.py`: ruimte en plaatsing van status, reden en referenties.
- `backend/src/aimm/application/rapport_schema.py`: eigen reden voor ontbrekende H-punten.
- Dit verslag: administratie en bewijs binnen het geselecteerde dossier.

## Controles en resultaten

| Commando | Exit | Resultaat en log |
|---|---|---|
| `cd backend && uv run --locked pytest tests/test_kasbrug.py -q` | 0 | 10 geslaagd; [log](../../../../artifacts/review-3895-kasbrug.log). Inclusief opslag van onverklaard, v7-herhaling, weigering van v6-herhaling en compatibiliteit met catalogus v13. |
| `cd backend && uv run --locked pytest tests/test_rapport.py -q` | 0 | 93 geslaagd; [log](../../../../artifacts/review-3895-rapport.log). |
| `cd backend && uv run --locked ruff format --check src/aimm/report/company.py src/aimm/application/rapport_schema.py` en overeenkomstige `ruff check` | 0 | Beide bestanden voldoen; [log](../../../../artifacts/review-3895-static.log). |
| `sh -n scripts/verify-ahold-keten-live.sh` en `git diff c5927b6^ HEAD --check` | 0 | Geen shellsyntax- of witruimtefouten. |
| `PROMPTMANAGER_TASK_PATH=.ai/features/.archive/kasbrug-kruistoets sh scripts/verify-ahold-keten-live.sh --acceptatie` | 0 | Gebonden omgeving `pm36-wt272-6536a9`; warme basis, 39,1 s. Volledige v7-keten, snapshot, opslag, nul herhaalverschillen, ongewijzigd oud snapshot, vier PDF-proeven inclusief v6 en kasblokken. Zie uitvoeringslog hierboven. |

Zwaarste proef: vier Ahold-scenario’s, vier modeljaren, H=3, Basis-marge 3,4%.
Gerealiseerd 2025 €2.220.000.000; Basis J1 €1.760.572.448,40;
verschil −€459.427.551,60; definitieverschil €380.000.000.
Status ‘afwijkend’, duiding ‘verklaard’. De zes rijverschillen sluiten op het totaal.
De PDF is als tekst gelezen; er was geen visuele beoordeling nodig.

[Run voor de eigenaar](http://pm36-wt272-6536a9.localhost:8505/aandelen/c6301d88-5312-487e-bdd3-1edaf2bb6abf#analyse/cd158ea5-7cfa-400e-98d9-f8158b057984): open Rapport.

## Grenzen en resterende controles

De brede laag-1-controles en integratiesuite zijn volgens opdracht aan de server gelaten.
De eigenaar moet de inhoudelijke rapportlezing nog uitvoeren.
De proef van bronkeuze bij een conflict is in deze live-bronset niet geraakt: alle betrokken
posten zijn leidend of bevestigd. Er is geen wijziging aan Evidence-regels gemaakt.

Eerdere lokale live-pogingen faalden op een te strenge proefassertie voor ‘bevestigd’,
het verkeerde horizonjaar, PDF-regelafbreking en het minteken in de v7-weergave.
Die proefproblemen zijn hersteld; de uiteindelijke volledige uitvoering slaagt.
De logs van deze pogingen staan in `artifacts/review-3895-live-console{,-2,-3,-4}.log`.

Het genoemde `project/aimm_development_standards.md` bestaat niet in deze worktree;
de codestandaard uit `.claude/rules/coding-standards.md` en `ARCHITECTURE.md` is gevolgd.
`spec.md` is ongewijzigd: SHA-256
`4097744a0ed51386810d0f66009e3f45f3402848df322b22649300ce958cb8c4`.
