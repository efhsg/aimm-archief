# Bouwverslag — Leesbaar rendementslabel en gerichte PDF-proeven

Deze ronde verandert het zichtbare rendementslabel op p. 5 en verwijdert de twee
opgegeven extra teksttestgevallen. De eerdere herstelcode voor R1-F1 t/m R1-F4 blijft
behouden. De spec, het design, de rekenkern en de lokale bronselectie zijn niet gewijzigd.

## Wijzigingen en bewijs

| Onderdeel | Wat deze stap veranderde en aantoonde |
|---|---|
| Leesbaar label | `rapport_schema.py` toont bij `capm_required` voortaan **Vereist rendement**. Het interne soortveld blijft behouden, zodat de marker open blijft. Op de vaste Ahold-run toont p. 5 ‘Vereist rendement [9] [10]’ met **7,0%**. De verwijzingen staan ook in het bronregister. |
| Cijfers, bronnen en markering | Het voorbereide rapportschema is vergeleken met de productcode van vóór deze wijziging. Alleen het zichtbare label verschilt; alle overige inhoud is gelijk. De getekende markeringen hebben vóór en na dezelfde posities en tekeninstellingen, inclusief de open cirkel met straal 3,5 pt en rand. P. 5 is ook visueel bekeken. |
| Extra teksttestgevallen | `lange_zin` en `afkorting`, hun proefteksten en hun tekstasserties zijn uit `backend/tests/test_rapport.py` verwijderd. De overige bestaande gevallen blijven staan: **14 rapporttests geslaagd**. Er zijn geen vervangende teksttests toegevoegd. |
| R1-F3, gerichte PDF-proef | Acht voorbehouden van één lange zin, elk 171 pt hoog, zijn buiten pytest gerenderd. P. 5 bevat vier volledige alinea's; de overige vier behouden hun kop en de uitleg over paginaruimte. Alle acht koppen en de koersdrempel van het volgmoment blijven zichtbaar. |
| R1-F4, gerichte PDF-proef | Dezelfde proef begint met ‘De kosten stijgen bijv. als …’. Vier alinea's staan volledig; vier behouden kop en uitleg. Nergens wordt de tekst afgebroken op ‘De kosten stijgen bijv. …’. |

## Rapport maken op de vaste Ahold-run

Voor de gerichte controle is de API van de gebonden aparte omgeving bijgewerkt, zonder
de proefdatabase te legen. De reeds opgeslagen run uit de gelogde proef is gebruikt:

[Rapport zonder placeholders, run 7369bc5a](http://pm36-wt308-bb0f45.localhost:8505/aandelen/01e60063-3113-4859-927b-fc5eacd05e50#analyse/7369bc5a-1f9d-410d-a5db-134f852159e0).

Chromium opende die link en koos **Rapport maken**. De download geeft **HTTP 200**,
`rapport-analyse-10.pdf`, 113.564 bytes en zes pagina's. Op p. 5 zijn het leesbare label,
7,0%, de open cirkel, beide bronverwijzingen en **alle acht volledige voorbehouden**
zichtbaar. De PDF bevat geen `capm_required` of `[ontbreekt`.

De browser-PDF is identiek aan de rendering waarmee het label en de markeringen zijn
vergeleken. PDF-SHA-256:
`b82e551ef5e4b2ce8dff481c9600cc82360d9aead07e8feffffc178bdb024c5f`.

Het volledige analyseantwoord vóór en na het klikken is gelijk. De browser heeft bij
**Rapport maken** geen wijzigende requests gedaan. Ook de opgeslagen run, inclusief
invoer, uitvoer en metadata, blijft gelijk. Haar SHA-256 vóór en na is:
`3f615e8f5942ef0af1353a1f12a453b62eef94bfe19ae757ef93bb3a8b8aaca0`.
Er is geen aanbeveling of aanbevelingsopdracht voor deze run.

Dit is een gerichte lokale controle op de bestaande proefrun. De volgende door de
server geplande proef via **Rapport maken** moet deze waarnemingen voor het aangeboden
commit bevestigen. De volledige voorbereidingsketen is in deze ronde niet opnieuw gestart.
De werkinstantie `aimm-dev` is niet gebruikt.

## Controles en bewijsbestanden

Bewijs staat onder `artifacts/27-rapport-zonder-placeholders/label-herstel/`.

| Controle | Commando en resultaat |
|---|---|
| Bestaande rapporttests | `PATH="$PWD/artifacts/27-rapport-zonder-placeholders/bin:$PATH" uv run --locked --project backend pytest backend/tests/test_rapport.py -q --basetemp=artifacts/27-rapport-zonder-placeholders/label-herstel/pdf-tests`: **14 geslaagd**, exit 0; `pytest.log`. |
| R1-F3 en R1-F4 | `PYTHONPATH=backend/tests uv run --locked --project backend python artifacts/27-rapport-zonder-placeholders/label-herstel/pdf-proef-r1.py`: **geslaagd**, exit 0; `pdf-proef-r1.log`, `R1-F3.pdf`, `R1-F4.pdf` en de bijbehorende uitgelezen tekst. Dit is een afzonderlijke uitvoeringsproef, geen onderdeel van de testsuite. |
| Alleen het label gewijzigd | `docker compose exec -T api python - ... < .../label-proef.py`: **geslaagd**, exit 0; `label-proef.log`. Vergelijkt het volledige schema en de getekende markeringen met de vorige productcode. |
| Echte browserknop | `docker compose --profile tools run --rm -T --no-deps ... e2e node --input-type=module -`: **geslaagd**, exit 0; `browser-download.log` en `rapport-browser.mjs`. |
| Gedownloade inhoud | PDF gelezen met `pdftotext -raw`; zes pagina's, nieuw label, beide verwijzingen en acht volledige voorbehouden gecontroleerd: **geslaagd**, exit 0; `pdf-controle.log`, `rapport-browser.pdf`, `rapport-raw.txt` en `pagina-5.png`. |
| Opgeslagen run | `run-integriteit.py` vóór en na de browserhandeling: **geslaagd**, exit 0; `run-voor.log` en `run-na.log` zijn gelijk. |
| Ruff en formattering | Vanuit `backend`: `uv run --locked ruff check src/aimm/application/rapport_schema.py tests/test_rapport.py` en `ruff format --check` op dezelfde bestanden: **geslaagd**, exit 0; `ruff.log`, `format.log`. |
| Typen | Vanuit `backend`: `uv run --locked mypy`: **214 bestanden zonder fouten**, exit 0; `mypy.log`. |
| Diff en bevroren dossier | `git diff --check`: exit 0. De SHA-256 van spec en design blijft gelijk aan het bevroren manifest. |

## Serveruitslag en open oorspronkelijke proef

| Versie of proef | Vastgelegde status |
|---|---|
| Aangeleverde serverbevindingen uit #4937 | Twee afwijkingen: het zichtbare interne label en de extra teksttestgevallen. Deze ronde bevat de bijbehorende wijzigingen en lokaal uitvoeringsbewijs. |
| Aangeboden productcommit `ce109b1` | **Serveruitslag nog niet ontvangen.** De volledige `sh scripts/check.sh`, integratiesuite en de volgende geplande proef blijven bij de server. Lokale resultaten hierboven gelden niet als hun uitslag. |
| Oorspronkelijke run `74e843ff` | **Open.** De run is niet aanwezig bij de aandelen in de gebonden proefomgeving. De vaste Ahold-proef vervangt het bewijs op die oorspronkelijke run niet; deze controle blijft open totdat die run beschikbaar is. Zie `oorspronkelijke-run.log`. |

## Gewijzigde bestanden

- `backend/src/aimm/application/rapport_schema.py`: alleen de weergavetekst bij het CAPM-alternatief.
- `backend/tests/test_rapport.py`: de twee opgegeven extra tekstgevallen met hun hulpproefteksten en asserties verwijderd.
- Dit verslag. De bestaande voortgangsregel blijft naar dit verslag verwijzen.
