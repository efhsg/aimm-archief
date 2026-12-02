# Bouwverslag — Herstel R1-F1 t/m R1-F4

Deze ronde herstelt de vier opgegeven PDF-gevallen. De analyseberekeningen, lokale
bronselectie, spec en het design zijn niet gewijzigd.

## Resultaat per bevinding

| Bevinding | Invoer en concrete wijziging | Wat de uitgevoerde PDF toont |
|---|---|---|
| R1-F1 | V6-run met boekjaar 2025, EBIT 150 en geen netto-omzet in het gekoppelde snapshot. Een ontbreekzin is geen staaflabel meer. Een onvolledige omzetreeks wordt tekst; beschikbare bedragen, groei en bronmarkeringen blijven bij hun boekjaar. De uitleg wordt gemeten en de kaart en kerncijfers kunnen doorschuiven. | Een PDF van vijf pagina's. P. 1 toont volledig: ‘Nog geen netto-omzet (2025): niet vastgelegd in het gekoppelde snapshot.’ De tekst blijft binnen het omzetvak; geen `ReportError`. De bestaande PDF-ketenproef bevat dit geval als `ebit_zonder_omzet`. |
| R1-F2 | V6-run met koers/FCFE, zonder bruikbare waarderingscurve en vier opgeslagen omslagmultiples van 21,0×. De compacte curve-uitleg neemt de padwaarden mee en wordt inclusief die waarden gemeten. | P. 3 toont ‘Omslag per pad’ en Negatief, Tegenvaller, Basis en Positief ieder met 21,0×. Het lege curvevak blijft compact. Geval `zonder_curve` controleert de vier cijfers in de gerenderde PDF. |
| R1-F3 | V10-run met acht voorbehouden van één lange zin; elke volledige alinea meet 171 pt. De twee bestaande kolommen gebruiken elk hun eigen hoogte. Eerst krijgt elk item ruimte voor zijn kop met uitleg; de resterende ruimte gaat naar hele alinea's en daarna naar werkelijk passende zinnen. Korte teksten, waaronder het volgmoment, krijgen eerst ruimte. Bij volle kolommen wordt de tussenruimte kleiner. | P. 5 toont vier volledige voorbehouden. De overige vier behouden hun kop en tonen ‘De volledige toelichting past niet op deze pagina.’ Alle acht koppen en de koersdrempel van het volgmoment blijven zichtbaar. Geen acht losse ellipsen meer. Geval `lange_zin` controleert dit. |
| R1-F4 | Dezelfde lange voorbehouden beginnen met ‘De kosten stijgen bijv. als …’. De afkortingspunt van `bijv.` en andere gangbare afkortingen telt midden in een zin niet als zinsgrens. | Vier voorbehouden staan volledig op p. 5; vier krijgen hun kop met de uitleg over paginaruimte. Nergens staat ‘De kosten stijgen bijv. …’. Geval `afkorting` controleert dat ook het volgmoment met koersdrempel behouden blijft. |

De vier herstelgevallen zijn als invoervarianten toegevoegd aan de bestaande
`test_pdf_behoudt_uitkomst_en_afzonderlijke_toelichtingen`. Er zijn geen losse teksttests
of nieuwe testfuncties toegevoegd. Met de productcode van vóór deze herstelronde falen
alle vier de varianten: het eerste geval op de PDF-fout, de andere op ontbrekende cijfers
of volledige inhoud. De vóór-PDF van R1-F3 bevat geen van de acht koppen; die van R1-F4
breekt acht keer af bij ‘bijv.’.

## Opgeslagen Ahold-proef en bestaande gevallen

De eerder bewaarde Ahold-rapportinvoer, run `df4c722e-b759-4fdc-851a-fc03d9c4592b`, is
opnieuw gerenderd. Het resultaat heeft zes pagina's en alle acht oorspronkelijke lange
voorbehouden staan volledig op p. 5. Geen uitleg over ruimtegebrek vervangt die teksten.
De invoer blijft gelijk en twee renderingen geven identieke PDF-bytes. Tijdens het
renderen was het openen van een Python-netwerkverbinding verboden.

Ook de bestaande Ahold-replay is opnieuw door de rapport-use-case uitgevoerd, met opslag
in de geheugenadapter. De vaste proefvariant geeft nul verschillen bij analyseherhaling
en een herhaalbare PDF. Het historische opgeslagen Ahold-v6-record en het gevulde rapport
met zes onderbouwingsvelden van elk 300 tekens leveren elk vijf pagina's zonder placeholders.
Dit is bewijs met lokale vaste invoer; er is geen nieuwe PostgreSQL- of live-proef uitgevoerd.

## Controles

Alle onderstaande commando's zijn uitgevoerd vanuit de worktree, tenzij anders aangegeven.

| Controle | Commando | Resultaat en log |
|---|---|---|
| Bestaande rapportcontroles | `PATH="$PWD/artifacts/27-rapport-zonder-placeholders/bin:$PATH" uv run --locked --project backend pytest backend/tests/test_rapport.py -q --basetemp=artifacts/27-rapport-zonder-placeholders/herstel/pdf` | **16 geslaagd**, exit 0; `herstel/pytest.log`. |
| Onderscheidend bewijs | Dezelfde vier herstelvarianten met `PYTHONPATH` naar de productcode uit `HEAD` vóór deze ronde; selectie `-k 'ebit_zonder_omzet or zonder_curve or lange_zin or afkorting'` | **Vier verwacht gefaalde gevallen**, exit 1; `herstel/voor-herstel.log`. |
| Opgeslagen proef en PDF-tekst | `PYTHONPATH=backend/tests uv run --locked --project backend python artifacts/27-rapport-zonder-placeholders/herstel/bewijs.py` | **Geslaagd**, exit 0; `herstel/pdf-bewijs.log`. Ook de tekstposities zijn uitgelezen met `pdftotext -bbox`. |
| Bestaande Ahold-, v6- en gevulde keten | `PYTHONPATH=backend/tests uv run --locked --project backend python artifacts/27-rapport-zonder-placeholders/herstel/bestaande-keten.py` | **Geslaagd**, exit 0; `herstel/keten.log`. |
| Ruff en formattering | Vanuit `backend`: `uv run --locked ruff check` en `ruff format --check` op de zes gewijzigde Pythonbestanden | **Geslaagd**, exit 0; `herstel/ruff.log` en `herstel/format.log`. |
| Typen | Vanuit `backend`: `uv run --locked mypy` | **214 bestanden zonder fouten**, exit 0; `herstel/mypy.log`. |
| Importgrenzen | Vanuit `backend`: `uv run --locked lint-imports` | **15 contracten behouden**, exit 0; `herstel/imports.log`. |
| Diff en bevroren dossier | `git diff --check`; SHA-256 van spec en design | **Geslaagd**, exit 0; beide hashes gelijk aan het bevroren manifest. |

De lognamen in de tabel staan onder `artifacts/27-rapport-zonder-placeholders/`.
De lokale `pdftotext`-doorgever gebruikt een losse container met de bestaande backendimage,
zonder database of toegang tot een draaiende AIMM-stack. De gerepareerde PDF's en hun
uitgelezen tekst staan onder `herstel/pdf/`; de bewaarde Ahold-proef staat als
`herstel/ahold-opgeslagen.pdf` en `herstel/ahold-opgeslagen.txt`.

## Gewijzigde bestanden

- `backend/src/aimm/application/rapport_schema.py`: neutrale omzetlabels en de ontbreekreden per reeks.
- `backend/src/aimm/report/cover.py`: meegemeten tekstvak voor ontbrekende omzet en doorschuivende inhoud.
- `backend/src/aimm/report/valuation.py`: opgeslagen padmultiples in de compacte weergave zonder curve.
- `backend/src/aimm/report/audit.py`: onafhankelijke kolomhoogten, volledige alinea's en leesbare uitleg bij ruimtegebrek.
- `backend/src/aimm/report/canvas.py`: afkortingen bij zinsgrenzen en meegegeven vervangende tekst als geen hele zin past.
- `backend/tests/test_rapport.py`: vier herstelvarianten binnen de bestaande PDF-ketenproef.
- Dit bouwverslag; de bestaande voortgangsregel blijft naar dit verslag verwijzen.

## Open controles

De volledige `sh scripts/check.sh`, integratiesuite en live-ketenproef blijven conform de
herstelopdracht aan de server. Deze ronde heeft alleen de gerichte rapportcontroles en
bestandscontroles uitgevoerd. Spec-SHA-256:
`62e3429015450d259b6eb3668c59b0fd4e9244e602b413f9091ec836db122515`.
