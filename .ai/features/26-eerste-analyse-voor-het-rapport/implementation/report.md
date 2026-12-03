# Bouwverslag — Twee resterende lintblokkades

Deze stap beperkt zich tot de twee meldingen uit de laatst aangeleverde servercontrole.
De bestaande herstelacties voor R1-F1 t/m R1-F5 blijven behouden.

## Wijzigingen en gericht bewijs

| Melding / vereiste | Wijziging in deze stap | Behouden bewijs in de code |
|---|---|---|
| `PLR0912` in `_doel`, bij R1-F4 | Het ontvouwen van een gemotiveerde waarde en haar schemaomhulling is verplaatst naar `_inhoud`. `_doel` roept deze helper aan voordat hij de veldpaden doorloopt. Dezelfde vertakkingen en voorwaarden blijven gelden; de navigatiefunctie bevat de twee vertakkingen voor het ontvouwen niet meer zelf. | `test_herstel_vult_bovengrens_van_gemotiveerd_interval_aan` blijft de ontbrekende bovengrens via één gericht veldpad aanvullen en toetst redenbehoud, twee beurten, één run, ongewijzigde providerbasis en herhaalbaarheid. De bestaande tests voor onbekende paden en atomaire wijzigingen blijven behouden. |
| `PLR0915` in de eerste-analysetest, bij R1-F1, R1-F2, R1-F3 en R1-F5 | De volledige controle van de ontvangen rapportopdracht is verplaatst naar `_controleer_rapportopdracht`. De testschrijver roept die helper aan vóór zijn antwoord. Alle assertions zijn behouden; de ketentest heeft daardoor minder statements. | `test_eerste_analyse_levert_rapportinvoer_tot_in_het_rapport` blijft beide vier-scenario-vijfjaarspaden toetsen: aangeboden rapportvelden en numerieke vorm, jaarultimo-koers met herkomst, opgeslagen aanvullende waarden, dividend, aansluitende of verklaarde kasbrug, rapportbronnen en PDF-rendering. Ook de bestaande afzonderlijke PDF-teksttest voor p. 1 en p. 4 blijft behouden. |

Er zijn geen verwachtingen versoepeld, suppressies toegevoegd of nieuwe gedragstests gemaakt:
het betreft het uitsplitsen van bestaande code zonder bedoeld nieuw productgedrag.
De twee todo-regels voor dezelfde feature zijn samengevoegd tot één regel met spec en verslag.

## Gewijzigde bestanden in deze stap

- `backend/src/aimm/application/eerste_analyse_herstel.py`: helper voor waarde en schemaomhulling.
- `backend/tests/test_eerste_analyse.py`: helper voor de bestaande promptasserties.
- `project/aimm_todo.md`: één voortgangsregel voor deze feature.
- Dit verslag: huidige wijzigingen, bewijsverwijzingen en uitvoeringsstatus.

## Uitvoering en resterend bewijs

De laatst aangeleverde serveruitvoer meldt exitstatus 1 voor
`sh scripts/check.sh 799e51705705502e1bd6d633d5c68b371de25eaf`, met de twee genoemde
lintmeldingen. Een afzonderlijk logpad is niet meegeleverd.

Tests en controles zijn in deze stap volgens opdracht niet uitgevoerd; hun resultaat na deze
wijzigingen blijft onbekend tot de server ze uitvoert. Het uitsplitsen van de code is geen
bewijs dat de controles slagen.

Alleen formattering is uitgevoerd vanuit `backend/`:

```sh
uv run --locked ruff format src/aimm/application/eerste_analyse_herstel.py tests/test_eerste_analyse.py
```

Exitstatus 0. De uitvoer staat in de toolrespons; er is geen logbestand aangemaakt.
