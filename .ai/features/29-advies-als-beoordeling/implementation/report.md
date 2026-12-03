# Bouwverslag — Advies als onafhankelijke beoordeling

De bestaande adviesvraag beoordeelt nu expliciet de analyse: analysekwaliteit en
beleggingskwaliteit afzonderlijk, de dragende aanname, persoonlijke q tegenover economische
waardering, kasstroom, uitkeringen, scenariogewichten en de omvang van actualiteit.
Alleen het doel en de invoer van deze bestaande beurt zijn verbreed.

## Wijzigingen per vereiste

- **Resultaat 1, 3 en 4:** de instructie vraagt these en tegenbewijs over de dragende
  kasstroom, uitkeringen of gewichten. Zij vraagt gewichten te toetsen aan hun redenen en
  omslaggewicht en gebeurtenissen af te zetten tegen de jaarlijkse kasstroom, ook in
  kwaliteitsoordeel, kans en risico. Een afwijking moet het rungegeven noemen en een
  passende meegeleverde passage citeren; zonder passende passage volgt het advies de
  modelzone en noemt het tegenbewijs de zwakte. De feitelijke tekst van een gegenereerd
  advies en PDF is in deze stap niet uitgevoerd en blijft onbekend.
- **Resultaat 2, M:** de vraag leest de extra waarden uit de opgeslagen run: kasrendement J1,
  totaal uitkeringsrendement, kasbrugstatus, duiding, redenen, definitie, boekjaar en beide
  kasbedragen, omslaggewicht, omslag-k_e, eigenvermogenskosten, beslissende lacunes en
  gewichtsredenen per scenariorol. Rendementen en gewichten zijn fracties, omslaggewicht
  staat in procentpunten en de kasbrugbedragen dragen de runvaluta.
- **Resultaat 2, F:** een afzonderlijk blok leest uitsluitend het laatste boekjaar uit
  `opgeloste_invoer.aanvullend.historie`, met vrije kasstroom, betaald dividend en netto-inkoop.
  De valuta komt per begrip uit de snapshotherkomst. Zowel de oude kasstroomnaam als de
  genormaliseerde naam met herkomst onder de oude naam blijven leesbaar. Ontbrekende
  gegevens worden expliciet gemeld; hiervoor komt geen weigering bij.
- **Ketenregistratie:** `29-advies-als-beoordeling` staat bij `eersteanalyse` in de bestaande
  stappentabel.

De toegevoegde test `test_adviesbeurt_toetst_opgeslagen_run_met_model_en_jaarfeiten` loopt
via de bestaande adviesopdracht tot en met de schrijver en het vastleggen van diens
testantwoord. Zij controleert alle nieuwe runwaarden en eenheden, vier ongelijke gewichten
met rolgebonden redenen, de keuze van het laatste boekjaar, drie vormen van de
kasstroomnaam/herkomst en het ongemoeid laten van de run. Het kasvoorbeeld bevat
EUR 2,220 miljard gerealiseerd tegenover EUR 1,585 miljard Basis J1.

`test_adviesbeurt_gaat_door_met_ontbrekende_beoordelingsinvoer` controleert dezelfde
opdrachtroute met ontbrekende modelwaarden, historie en gewichtsredenen, zowel bij een
onbruikbare als bij een geheel ontbrekende kasbrug. Beide tests eisen precies één
schrijfbeurt en een voltooide testopdracht. Deze tests zijn toegevoegd, niet uitgevoerd.
Zij leveren pas gedragsbewijs na uitvoering.

## Aangetoonde controles

Vanuit `backend/`, alle exitstatus **0**:

| Commando | Log onder `artifacts/29-advies-als-beoordeling/` |
|---|---|
| `uv run --locked ruff format --check src/aimm/application/aanbeveling_prompt.py tests/test_aanbevelingsopdracht.py` | `ruff-format.log` |
| `uv run --locked ruff check src/aimm/application/aanbeveling_prompt.py tests/test_aanbevelingsopdracht.py` | `ruff-check.log` |
| `uv run --locked mypy src/aimm/application/aanbeveling_prompt.py tests/test_aanbevelingsopdracht.py` | `mypy.log` |
| `uv run --locked lint-imports` | `imports.log` |

Vanuit de worktree-root: `sh -n scripts/verify-ahold-keten-live.sh`, exitstatus **0**,
log `artifacts/29-advies-als-beoordeling/shell-syntax.log`.

Volgens de bouwopdracht zijn geen tests gestart. `sh scripts/check.sh` bevat tests en
is daarom evenmin gestart; het resultaat daarvan blijft open. Dependencies zijn met
`uv sync --locked` geïnstalleerd (exitstatus 0); de lockfile is ongewijzigd.

## Bestanden en grenzen

Gewijzigd: `backend/src/aimm/application/aanbeveling_prompt.py`,
`backend/tests/test_aanbevelingsopdracht.py`, `scripts/verify-ahold-keten-live.sh`,
`project/aimm_todo.md` en dit verslag.

Het adviesschema en de validatie zijn ongewijzigd, evenals rapport, UI, rekenregels,
runopslag en de eerste-analysebeurt. De adviesvraag leest alleen bestaande rungegevens;
zij voegt geen webrequest of beurt toe. De spec is ongewijzigd; haar SHA-256 blijft
`d3c5e837933111b89b3a1b871715011050afefdbf5237e5d6ebb9ff63b06d9c3`.
