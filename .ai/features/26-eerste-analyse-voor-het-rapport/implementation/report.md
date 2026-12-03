# Bouwverslag — PLR1714 in de kasbrugkoppeling

Deze stap voegt de twee ongelijkheidsvergelijkingen voor de verklaringreden samen tot
`reden not in (vorige_reden, self.vooraf)`. De controle op dezelfde berekende kasbrug blijft
ongewijzigd. De redenen zijn JSON-waarden; de huidige reden is hier al als niet-lege string
herkend. Een tuple behoudt de gelijkheidsvergelijking zonder hashbaarheid van eerdere
JSON-waarden te vereisen. Er is geen automatische onveilige formatterfix gebruikt.

## Vereiste en behouden bewijs

Voor R1-F5 blijft gelden dat een verklaring nieuw moet zijn ten opzichte van zowel de vorige
als de vooraf geschreven tekst, en bij de actuele berekening moet horen. De bestaande test
`test_kasbrug5045_herstelt_op_berekende_bedragen_en_bewaart_geen_oude_tekst` behoudt alle vier
varianten: verklaren, aansluiten, ontbreekt en achterhaald. De bestaande PDF-test blijft
bedragen, afwijkende toetsstatus, onverklaarde duiding en afwezigheid van de onjuiste tekst eisen.

Er zijn geen verwachtingen gewijzigd of nieuwe gedragstests toegevoegd voor deze equivalente
schrijfwijze. De eerdere herstelacties R1-F1 t/m R1-F5 blijven behouden. De spec is niet gewijzigd.

## Gewijzigde bestanden

- `backend/src/aimm/application/eerste_analyse.py`: samengevoegde vergelijking.
- `project/aimm_todo.md` en dit verslag: administratie van deze stap.

## Uitvoering en open bewijs

De aangeleverde servercontrole
`sh scripts/check.sh 7641e13e1f18b1ebd124f066f763b0491e8012b0` meldt exitstatus 1 door één
PLR1714-melding. Een afzonderlijk logpad is niet meegeleverd.

Volgens opdracht zijn in deze stap geen tests of controles gestart. Het resultaat na herstel
blijft onbekend totdat de server ze uitvoert.

Alleen formattering is uitgevoerd vanuit `backend/`:

```sh
uv run --locked ruff format src/aimm/application/eerste_analyse.py
```

Exitstatus 0. De uitvoer staat in de toolrespons; er is geen formatterlog aangemaakt.
Dit is geen bewijs dat linting, typecontrole of gedragstests slagen.
