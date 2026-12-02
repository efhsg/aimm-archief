# Bouwverslag — Gemeten bronrijen en leesbare kasreeks

Deze ronde verandert de ruimteverdeling van de broncontroletabel en de weergave
van de kasdefinitie. Productcommit: `608ce9e`.

## Gewijzigde vereisten en bewijs

| Vereiste | Wijziging van deze stap | Uitgevoerd bewijs |
|---|---|---|
| Redenen volledig zolang ze passen | `source_check.py` meet elke cel op de bestaande kolombreedte. De hoogste cel bepaalt de gewenste rijhoogte. Korte rijen houden hun eigen hoogte; pas bij een werkelijke overschrijding wordt de ruimte verdeeld over langere rijen. De vaste celgrens van 140 pt en gelijke verdeling vervallen. | Op de vaste Ahold-PDF staan alle zeven herkomstredenen volledig. De kasrij is 57,6 pt hoog en eindigt met **‘Kwartaalstand als benadering op peildatum.’** |
| Geen overlap bij een volle tabel | De kolomkop, rijafstanden en gemeten voetnoot krijgen ruimte vóór de voettekst. Inkorten gebruikt de bestaande zinsgrenzen; als geen zin past, blijft een gewone uitleg over. | Alle bronrijen blijven minstens 10 pt uit elkaar; de eerste rij staat onder de kop. Een extra proef met zeven lange herkomstredenen toont 32 volledige zinnen en inkorting na een hele zin. De voetnoot eindigt op 760 pt, vóór de voettekst op 775 pt. |
| Korte Nederlandse kasreeks | `rapport_schema.py` toont **‘Vrije kasstroom (EUR)’** op p. 2, met eronder: **‘Operationele kasstroom min betaalde investeringen en nog niet verwerkte rente en leasebetalingen.’** Dezelfde vertaling geldt waar deze definitie in de kasbrug verschijnt. | De werkelijke opgeslagen definitie en varianten met een ontbrekende of lege definitie leveren hetzelfde schema en identieke PDF-bytes op. De ontbreekreden van de kasreeks blijft volledig zichtbaar. Andere opgeslagen definities worden behouden. |
| Gewone definitie past ook in een gevulde kasbrug | `company.py` meet de definitie en plaatst de periode en bedragregels daaronder. Dit voorkomt dat de nieuwe uitleg de periode overlapt. | Een losse proef met de bestaande rapportfixture toont de volledige uitleg op p. 2 en p. 4, met zeven bedragregels. Op p. 4 eindigt de definitie op 449,48 pt, begint de periode op 452,48 pt en de eerste bedragregel op 468,28 pt. |
| Zes pagina's nagelopen | Eén PDF van de vaste Ahold-proef is volledig als tekst gelezen en gecontroleerd. De nog onverklaarde notatie `k_e/kₑ` krijgt een korte uitleg in de bestaande begripsalinea: eigenvermogenskosten. | Geen `CFO`, `kascapex`, `op H`, `Evidence`, placeholder of ellips op p. 1–6. P. 5 behoudt alle acht volledige voorbehouden. P. 6 is ook visueel gecontroleerd op koppen, rijen en voetnoot. |
| Cijfers, bronnen, F/M/O en analyse blijven gelijk | Alleen de kasweergavetekst en begripsuitleg verschillen in het volledige schema. De renderer wijzigt alleen de ruimteverdeling. | Alle overige schemavelden en bronregistratie zijn gelijk. De uitgelezen PDF bevat vóór en na identieke aantallen getallen, bronverwijzingen en F/M/O-labels. De opgeslagen run is na het renderen opnieuw gelezen en heeft dezelfde hash. |

## Eén vaste Ahold-PDF

Gebruikte opgeslagen run uit de bestaande proeflog:

[Run 7316a1ae](http://pm36-wt308-bb0f45.localhost:8505/aandelen/01e60063-3113-4859-927b-fc5eacd05e50#analyse/7316a1ae-7442-4fee-a967-35798b79c398).

De proef leest via `application.rapport._lees` en rendert met de gewijzigde
adapter en rapportmodules uit de worktree, in een afzonderlijk proces. De
normale lokale bronselectie blijft behouden. De draaiende API is niet vervangen;
dit bewijs bevat geen nieuwe browserklik op **Rapport maken**.

Vastgelegde passages uit dezelfde PDF:

- **P. 2:** ‘Vrije kasstroom (EUR)’, de volledige ontbreekreden en de gewone kasdefinitie hierboven.
- **P. 5:** Voorbehoud 1 t/m 8, met alle opgeslagen redenen volledig; bronnen [9] en [10] en het rendementspercentage blijven zichtbaar.
- **P. 6:** De volledige kasherkomst, eindigend met ‘Kwartaalstand als benadering op peildatum.’ Ook de overige zes herkomstredenen staan volledig.

PDF-SHA-256:
`f18f244fb6ccc773f22684d6d2ea8708bdda7f092e026d5c178cc6f7f67dc2da`.

Opgeslagen analyse vóór en na, SHA-256:
`bd38eeca11691e6355dece0e8c5280884b69da41134a752862fdc228822b206c`.

## Gerichte controles

Bewijsmap: `artifacts/27-rapport-zonder-placeholders/rijruimte/`.
Er zijn geen tests toegevoegd of gewijzigd.

| Controle | Commando en waargenomen resultaat |
|---|---|
| Ahold, opgeslagen/standaarddefinitie, geometrie en volle tabel | `docker compose exec -T api python - 01e60063-3113-4859-927b-fc5eacd05e50 7316a1ae-7442-4fee-a967-35798b79c398 < artifacts/27-rapport-zonder-placeholders/rijruimte/ahold-pdf-proef.py`: **exit 0**. `ahold-pdf-proef.log`, `ahold-voor.pdf`, `ahold-na.pdf`, `ahold-vol.pdf`, `geometrie.json`, `vol-geometrie.json`, `bewijs.json`. |
| Eén PDF, alle zes pagina's | `uv run --locked --project backend python artifacts/27-rapport-zonder-placeholders/rijruimte/controle-pdf.py`: **exit 0**. `controle-pdf.log`, de bijbehorende `.txt`-bestanden en `pagina-6.png`. |
| Gevulde kasbrug | `PYTHONPATH=backend/tests uv run --locked --project backend python artifacts/27-rapport-zonder-placeholders/rijruimte/gevulde-kasbrug-proef.py`: **exit 0**. `gevulde-kasbrug-proef.log`, `gevulde-kasbrug.pdf` en `.txt`. Synthetische opzet uit de bestaande fixture; de vaste Ahold-run heeft een lege kasbrug. |
| Eerdere zware R1-F3/F4-invoer | `PYTHONPATH=backend/tests uv run --locked --project backend python artifacts/27-rapport-zonder-placeholders/rijruimte/voorbehouden-proef.py`: **exit 0**. In beide gevallen vier volledige alinea's van 171 pt en vier koppen met uitleg; geen afbreking bij ‘bijv.’. `voorbehouden-proef.log`, `R1-F3.pdf`, `R1-F4.pdf` en uitgelezen tekst. |
| Eerdere R1-F1-invoer | `PYTHONPATH=backend/tests uv run --locked --project backend python artifacts/27-rapport-zonder-placeholders/rijruimte/v6-ebit-proef.py`: **exit 0**. V6, EBIT 150 in boekjaar 2025, geen netto-omzet: vijf pagina's met volledige ontbreekreden. `v6-ebit-proef.log`, `v6-ebit-zonder-omzet.pdf` en `.txt`. |
| Bestaande rapporttests | Met de eigen `pdftotext`-wrapper in `PATH`: `uv run --locked --project backend pytest backend/tests/test_rapport.py -q --basetemp=artifacts/27-rapport-zonder-placeholders/rijruimte/pdf-tests`: **13 geslaagd**, exit 0. `rapporttests.log`. Inclusief de vier opgeslagen padmultiples van 21,0× zonder curve. |
| Snelle bestandscontroles | Vanuit `backend`: `uv run --locked ruff check` en `ruff format --check` op `src/aimm/application/rapport_schema.py`, `src/aimm/report/source_check.py`, `src/aimm/report/company.py`: **exit 0**. `ruff.log`, `format.log`. |
| Diff en bevroren dossier | `git diff --check`: exit 0. De SHA-256 van spec en design blijft gelijk aan het bevroren manifest. |

## Bestanden en open controles

- `backend/src/aimm/report/source_check.py`: meten van rijhoogtes en verdelen van werkelijke ruimte boven voetnoot en voettekst.
- `backend/src/aimm/application/rapport_schema.py`: kasreeks, definitievertaling en korte uitleg voor `k_e/kₑ`.
- `backend/src/aimm/report/company.py`: de periode onder de gemeten kasdefinitie plaatsen.
- Dit verslag; de bestaande voortgangsregel verwijst hier al naar.

De eigen projectgrens is met `acceptatie_project` gecontroleerd. De werkinstantie
`aimm-dev` is niet gebruikt. Geen live-keten of volledige suite opnieuw gestart.

**Laag 1 voor productcommit `608ce9e`: serveruitslag nog niet ontvangen.** Alleen
de serveruitslag voor de aangeboden herstelde versie geldt voor laag 1. De
bovenstaande losse controles vervangen die uitslag niet.

**Oorspronkelijke run `74e843ff`: open.** Deze ronde is via de publieke lokale
API's bij alle aandelen in de gebonden omgeving nagegaan of de run aanwezig is.
Dat is niet zo; de vaste Ahold-proef vervangt het bewijs op die oorspronkelijke
run niet.
