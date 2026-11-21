# Runopslag, herhalen en varianten (opdracht 7)

**Doel:** een rekenrun uit de rekenkern wordt onveranderlijk bewaard met haar invoer, bronnen
en versies; Erwin kan haar herhalen en met één gewijzigde aanname een variant maken.
**Vereiste kwaliteit:** elke invoerwaarde is herleidbaar tot een snapshotwaarde (snapshot,
begrip, periode) of tot een aanname met reden. Een bewaarde run verandert nooit; een
ontbrekend gegeven wordt nooit nul.
**Aanleiding:** F3.3 en F3.6 vragen reproduceerbare runs en varianten; opdracht 8 heeft ze
nodig om Ahold met opgeslagen invoer door te rekenen.
**Vereist:** opdracht 6 (`aimm.analytics`). **Sluit:** F3.3 en F3.6.
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Resultaat

1. **Schema `analytics` met één tabel `runs`**, alleen toevoegen (migratie 0025): id, effect,
   snapshot-ID, ouderrun, aannamebestand (JSONB), opgeloste invoer (JSONB), uitvoer (JSONB),
   `CALCULATION_VERSION`, contractversie, invoerhash en tijdstip. De adapter staat in
   `analytics/adapters/postgres.py` en commit niet; de use-case bepaalt de transactie.
2. **Aannamebestand.** Eén JSON-document per run met de invoer van de rekenkern. Elk
   openingsveld en P0 is óf `{"snapshot": begrip, "periode": …}` óf `{"waarde": …, "reden": …}`.
   De methodevelden van opdracht 6 (`kasstroombasis`, `eindfase`) staan verplicht in het
   aannamebestand en tellen dus mee in de invoerhash.
   Application leest het snapshot via de voordeur van Evidence en geeft gewone waarden aan
   Analytics; Analytics leest geen Evidence-tabellen. De opgeloste invoer bewaart per veld
   de waarde met de verwijzing.
3. **Ontbrekend blokkeert alleen wat ervan afhangt.** Verwijst het aannamebestand naar een
   waarde die niet in het snapshot staat, dan komt er geen run en noemt de fout elke
   ontbrekende verwijzing. Een lacune elders in het snapshot blokkeert niets: de
   volledigheidsuitkomst van het snapshot is geen voorwaarde.
4. **Herhalen en varianten.**
   - Een run met dezelfde invoerhash, rekenversie en ouderrun geeft de bestaande run terug
     (`created` onwaar, zoals `SnapshotMade`). Gelijke invoer onder een andere ouder wordt
     een eigen run onder die ouder.
   - `herhaal` rekent een bewaarde run opnieuw met haar opgeslagen invoer en vergelijkt dat met
     de bewaarde uitvoer binnen de tolerantie van A.13; er komt geen nieuwe run.
   - Een variant is een run met een ouderrun en een nieuw aannamebestand of nieuw snapshot.
     Bij het tonen staan de gewijzigde velden (pad, oud, nieuw) naast het effect op V0, P[H],
     gewogen IRR en gewogen koopgrens. Een methodewissel is zo'n variant: alleen de methodevelden wijzigen,
     de ouderrun blijft staan.
5. **CLI** (`application/cli.py`): `aimm analyse run --snapshot <id>` (aannamebestand op stdin),
   `aimm analyse herhaal <run>`, `aimm analyse variant <run> [--snapshot <id>]` (stdin) en
   `aimm analyse toon <run>`. `toon` geeft per scenario V0, P[H], M(q), IRR,
   scenarioprijsgrens K_s en bindende of blokkerende voorwaarde; daarboven de gewogen
   koopgrens K(q) en de gewogen IRR, de omgekeerde toets, de methode en de peildatum van het
   snapshot.

## Buiten deze opdracht

HTTP-routes en schermen (opdracht 18); beslissingen en these (opdracht 19); een
invoerformulier; het invullen van aannames uit AI.

## Meetbare acceptatie

1. Integratietest: een run op een synthetisch snapshot, daarna `herhaal` geeft verschil 0
   binnen de tolerantie; de rij in `runs` is daarna byte-gelijk.
2. Een variant met één gewijzigd veld (bijvoorbeeld de EBIT-marge van basis jaar 3) heeft
   de ouderrun, toont precies dat ene pad als wijziging, en de ouderrun is ongewijzigd.
3. F3.6: na een handmatige keuze in Evidence en een nieuw snapshot gebruikt een variant op
   dat snapshot aantoonbaar de gekozen waarde; de oude run en het oude snapshot zijn
   ongewijzigd.
4. Een aannamebestand dat naar een ontbrekende snapshotwaarde verwijst, geeft geen run en
   noemt de verwijzing. Een lacune in een niet-gebruikt begrip blokkeert niet.
5. Dezelfde invoer twee keer geeft één run; dezelfde variant onder twee ouders geeft twee
   runs, elk met haar eigen ouder. Een aannamebestand zonder methodevelden geeft
   geen run en noemt het ontbrekende veld.
6. `verify-backup.sh` herstelt een database met een run; `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

- Wie `aimm analyse toon` leest, ziet bij elke openingswaarde of die uit het snapshot komt of
  een aanname is.

## Beschermde invarianten

- Snapshots, waarnemingen en keuzes in Evidence veranderen niet.
- Geen run, herhaling of variant doet een webrequest of roept een leverancier aan.
- De rekenkern blijft zonder I/O.

## Acceptatietest eigenaar

1. De agent draait de integratietests van Meetbare acceptatie 1–5 op de branchcode.
   Verwacht: exit 0; het verslag toont de `toon`-uitvoer van een run en van zijn variant.
