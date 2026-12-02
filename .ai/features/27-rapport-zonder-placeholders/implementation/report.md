# Bouwverslag — Prognosetekst en bronzin zonder interne termen

Deze ronde verandert alleen zichtbare rapportteksten en verwijdert het opgegeven
teksttestgeval met zijn opzet. Productcommit: `9739f1b`.

## Gewijzigde vereisten en bewijs

| Onderdeel | Wat deze stap veranderde | Waargenomen bewijs |
|---|---|---|
| Gewone taal, p. 2 | ‘op H’ wordt ‘aan het einde van de prognose’ in het scenariobijschrift, de twee kasbasis-ontbreekredenen en de toelichting bij een bewezen kasbasis. Ook de zichtbare verkoopvergelijking op de optionele rasterpagina gebruikt die formulering. | De vaste Ahold-PDF toont het volledige scenariobijschrift en de volledige kasbasis-ontbreekreden op p. 2. |
| Bronzin, p. 4 en variant op p. 5 | ‘(Evidence)’ vervalt uit de bronzin. De begrippenlijst zegt ‘Feit uit het snapshot’ in plaats van ‘Feit uit Evidence’. | P. 4 toont ‘Feiten uit snapshot 20 nov 2026; projecties uit het Basispad van de run (M).’ P. 5 toont de aangepaste begripsuitleg. |
| Zes pagina's | De vaste opgeslagen Ahold-proef is door de bestaande lokale leesroute en de gewijzigde adapter gerenderd; elke pagina is gericht als tekst gecontroleerd. | Geen ‘op H’, ‘Evidence’ of `[ontbreekt` op p. 1–6. Alle acht voorbehouden staan volledig op p. 5. |
| Cijfers, bronnen en F/M/O | Het volledige nieuwe schema is vergeleken met de vorige productcode. Alleen de opgegeven tekstvervangingen verschillen. Ook de getallen, bronverwijzingen en F/M/O-markeringen in de uitgelezen PDF zijn vergeleken. | Alle numerieke velden, bronregistratie en markeringen blijven gelijk. De aantallen van alle getallen, verwijzingen en F/M/O-labels in de PDF blijven gelijk. |
| R1-F1, losse PDF-proef | `ebit_zonder_omzet` is uit `test_rapport.py` verwijderd, inclusief de historie- en snapshot-opzet, helper `_waarde` en de bijbehorende imports. Het geval is buiten de suite uitgevoerd. | Een v6-run met EBIT 150 over boekjaar 2025 en zonder netto-omzet in het gekoppelde snapshot levert vijf PDF-pagina's op. De voorpagina toont volledig: ‘Nog geen netto-omzet (2025): niet vastgelegd in het gekoppelde snapshot.’ |
| Volledige testdiff | Alle gewijzigde testbestanden zijn tegen broncommit `7bca97a161466dbbbb5e9cbbdebd21564becf530` bekeken; alleen `backend/tests/test_rapport.py` wijkt af. | Geen extra testfuncties. De oorspronkelijke gevallen `jpy`, `voorbehouden`, `blokkade` en `volgtabel` blijven. Het enige extra geval is `zonder_curve`, dat de vier opgeslagen multiples van 21,0× bewaakt. `lange_zin`, `afkorting` en `ebit_zonder_omzet` zijn afwezig. Bestaande cijfercontroles blijven behouden. |

## Opgeslagen Ahold-proef

Gebruikte run uit de bestaande log:

[Run 01859eff](http://pm36-wt308-bb0f45.localhost:8505/aandelen/01e60063-3113-4859-927b-fc5eacd05e50#analyse/01859eff-dc2f-4aec-8ad9-e5a448cf944a).

De proef leest via `application.rapport._lees`, maakt vóór en na een PDF en leest
de opgeslagen run opnieuw. Alleen de adapter is voor dit afzonderlijke proces uit
de worktree geladen; de draaiende API is niet vervangen. Dit is bewijs op de
opgeslagen proefinvoer, geen nieuwe browserklik op **Rapport maken**.

SHA-256 van de opgeslagen analyse vóór en na:
`45d2daeab4e7ca17960ca8fa6791503dbe029c249debf7814335c631bf7b91cc`.

SHA-256 van de gewijzigde Ahold-PDF:
`8358a31b4b55cbd93dd40b32dbbaca4796d0948decd8063782ef9d4e74c95f74`.

SHA-256 van de v6-PDF met EBIT zonder omzet:
`3d5e9d2f914458c9250f92410ed3084692c2959a8de447da51e3741ce77735a9`.

De volgende proef via **Rapport maken** moet op de aangeboden versie vooral de
gewijzigde passages op p. 2, 4 en 5, de acht volledige voorbehouden en de
ongewijzigde opgeslagen analyse bevestigen. De testdiff staat apart bij het bewijs.

## Uitgevoerde gerichte controles

Bewijsmap: `artifacts/27-rapport-zonder-placeholders/taalherstel/`.

| Controle | Commando en resultaat |
|---|---|
| Ahold, schema en opgeslagen analyse | `docker compose exec -T api python - 01e60063-3113-4859-927b-fc5eacd05e50 01859eff-dc2f-4aec-8ad9-e5a448cf944a < artifacts/27-rapport-zonder-placeholders/taalherstel/ahold-pdf-proef.py`: **exit 0**. `ahold-pdf-proef.log`, `ahold-voor.pdf`, `ahold-na.pdf`. |
| Zes pagina's als tekst | `uv run --locked --project backend python artifacts/27-rapport-zonder-placeholders/taalherstel/controle-pdf-tekst.py`: **exit 0**. `controle-pdf-tekst.log`, `ahold-voor.txt`, `ahold-na.txt`. |
| v6, EBIT zonder omzet | `PYTHONPATH=backend/tests uv run --locked --project backend python artifacts/27-rapport-zonder-placeholders/taalherstel/v6-ebit-pdf-proef.py`: **exit 0**. `v6-ebit-pdf-proef.log`, `v6-ebit-zonder-omzet.pdf` en `.txt`. Geen onderdeel van de testsuite. |
| Bestaande cijfergevallen | Met de eigen `pdftotext`-wrapper in `PATH`: `uv run --locked --project backend pytest backend/tests/test_rapport.py -q -k 'jpy or zonder_curve or volgtabel' --basetemp=artifacts/27-rapport-zonder-placeholders/taalherstel/pdf-tests`: **4 geslaagd, 9 niet geselecteerd**, exit 0. `cijfertests.log`. |
| Testdiff | `git diff 7bca97a161466dbbbb5e9cbbdebd21564becf530 -- backend/tests`, gelezen en gecontroleerd op parametervarianten en behouden cijferasserties: **geslaagd**. `testdiff.patch`, `testdiff-controle.log`. |
| Snelle bestandscontroles | Vanuit `backend`: `uv run --locked ruff check src/aimm/application/rapport_schema.py tests/test_rapport.py` en `ruff format --check` op dezelfde bestanden: **exit 0**. `ruff.log`, `format.log`. |
| Diff en bevroren dossier | `git diff --check`: exit 0. Spec en design hebben nog de SHA-256 uit het bevroren manifest. |

De eigen projectgrens is met `acceptatie_project` gecontroleerd. De werkinstantie
`aimm-dev` is niet gebruikt. Geen live-keten of volledige suite opnieuw gestart.

## Gewijzigde bestanden en open controles

- `backend/src/aimm/application/rapport_schema.py`: zeven zichtbare tekstvarianten aangepast.
- `backend/tests/test_rapport.py`: opgegeven geval, zijn opzet en ongebruikte helper/imports verwijderd; cijfercontroles behouden.
- Dit verslag; de bestaande voortgangsregel verwijst hier al naar.

**Laag 1 voor productcommit `9739f1b`: serveruitslag nog niet ontvangen.** Alleen
de serveruitslag van de aangeboden gewijzigde versie geldt voor laag 1. De losse
controles hierboven vervangen die uitslag niet.

**Oorspronkelijke run `74e843ff`: open.** Deze ronde is via de publieke lokale
API's bij alle aandelen in de gebonden omgeving nagegaan of de run aanwezig is.
Dat is niet zo. De vaste Ahold-proef vervangt het bewijs op die oorspronkelijke
run niet.
