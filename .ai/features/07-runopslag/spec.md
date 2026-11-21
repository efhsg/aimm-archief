# Runopslag, herhalen en varianten (opdracht 7)

**Doel:** een rekenrun uit de rekenkern wordt onveranderlijk bewaard met haar invoer, bronnen
en versies; Erwin kan haar herhalen en met één gewijzigde aanname een variant maken.
**Vereiste kwaliteit:** elke openingswaarde en P0 is herleidbaar tot een snapshotwaarde of tot
een aanname met reden; elke gewijzigde aanname in een variant heeft een reden. Een bewaarde
run verandert nooit; een ontbrekend gegeven wordt nooit nul.
**Aanleiding:** F3.3 en F3.6 vragen reproduceerbare runs en varianten; opdracht 8 heeft ze
nodig om Ahold met opgeslagen invoer door te rekenen.
**Vereist:** opdracht 6 (`aimm.analytics`). **Sluit:** F3.3 en F3.6 deels; de bevestiging
van de gegevenslijst volgt in opdracht 10.
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Resultaat

1. **Schema `analytics` met één tabel `runs`**, alleen toevoegen (migratie 0025): id, effect,
   snapshot-ID, ouderrun, aannamebestand (JSONB), opgeloste invoer (JSONB), uitvoer (JSONB),
   `CALCULATION_VERSION`, contractversie, invoerhash en tijdstip. `aimm_app` krijgt op `runs`
   alleen `SELECT` en `INSERT`. De adapter staat in `analytics/adapters/postgres.py` en
   commit niet; de use-case bepaalt de transactie. **Importgrenzen:**
   - het zuiverheidscontract blijft gelden voor de rekenkern (`api`, `contracts`,
     `projection`, `valuation`, `returns`), niet voor heel Analytics;
   - de runopslag is een eigen deel van Analytics met een store-protocol; zij gebruikt de
     rekenkern, en een contract verbiedt de rekenkern de runopslag en de adapter te
     importeren;
   - `aimm.analytics.adapters` valt onder de bestaande adaptercontracten: alleen bootstrap
     importeert haar, use-cases niet, en publieke operaties importeren geen infrastructuur;
   - "Analytics heeft nog geen afnemers" wordt: Application gebruikt alleen de publieke
     ingangen van Analytics;
   - `ARCHITECTURE.md` beschrijft deze indeling bij Analytics.
2. **Aannamebestand.** Eén JSON-document per run met de invoer van de rekenkern, inclusief het
   hele `Methode`-contract (`kasstroombasis`, `eindfase`, `uitkeringsbasis`). Elk veld mag
   `{"waarde": …, "reden": …}` zijn. Elk openingsveld en P0 is óf die vorm óf een
   snapshotverwijzing: `{"snapshot": begrip, "periode": …}` voor een periodewaarde,
   `{"snapshot": begrip, "datum": …}` voor een datumwaarde zoals de slotkoers. De eenheid van
   de snapshotwaarde (bedrag, aantal, bedrag per aandeel) past bij het veld; anders komt er
   geen run en noemt de fout het veld. Application leest het snapshot via de voordeur van
   Evidence, met de bestaande controle dat het bij de onderneming van het effect hoort, en
   geeft gewone waarden aan Analytics; Analytics leest geen Evidence-tabellen. De opgeloste
   invoer bewaart per veld de waarde met de verwijzing, bij een koers ook de handelsdatum en
   bron uit het snapshot. De peildatum van de invoer is de datum van P0: bij een
   snapshotverwijzing de handelsdatum uit de bron, bij een aanname de datum in het
   aannamebestand.
3. **Ontbrekend blokkeert alleen wat ervan afhangt.** Verwijst het aannamebestand naar een
   waarde die niet in het snapshot staat, dan komt er geen run en noemt de fout elke
   ontbrekende verwijzing. Een lacune elders in het snapshot blokkeert niets: de
   volledigheidsuitkomst van het snapshot is geen voorwaarde.
4. **Herhalen en varianten.**
   - Dezelfde run is: hetzelfde effect, snapshot en aannamebestand, dezelfde reken- en
     contractversie en dezelfde ouderrun. Dan komt de bestaande run terug (`created` onwaar,
     zoals `SnapshotMade`); verschilt één ervan, dan ontstaat een eigen run.
   - `herhaal` rekent een bewaarde run opnieuw met haar opgeslagen invoer; er komt geen nieuwe
     run. Getallen vergelijkt hij binnen de tolerantie van A.13, statussen, redenen en datums
     exact, en hij noemt elk verschil met pad. Wijkt de opgeslagen reken- of contractversie
     af van de huidige, dan weigert `herhaal` en noemt beide versies.
   - Een variant is een run met een ouderrun, het effect van die ouder en een nieuw
     aannamebestand of nieuw snapshot. Elk gewijzigd veld heeft de vorm met reden; anders komt
     er geen variant en noemt de fout het pad. Bij het tonen staan de gewijzigde velden van de
     opgeloste invoer (pad, oud, nieuw, met reden of snapshotverwijzing) naast het effect op V0, P[H], gewogen IRR en gewogen koopgrens. Is
     een koopgrens geblokkeerd, dan staat daar de status met reden, geen verschil en nooit 0.
     Een methodewissel is zo'n variant: alleen `uitkeringsbasis` wijzigt, de ouderrun blijft
     staan.
5. **Dossier verwijderen neemt de runs mee.** Analytics krijgt, net als Evidence en
   Securities ([aandeel verwijderen](../.archive/aandeel-verwijderen/spec.md), keuze 4), één
   databasefunctie (`SECURITY DEFINER`, vaste `search_path`) die alle runs van één effect
   wist; `aimm_app` krijgt daarop alleen `EXECUTE`. De bestaande dossierverwijdering roept
   haar aan in dezelfde transactie. Een losse run blijft onverwijderbaar.
6. **CLI** (`application/cli.py`): `aimm analyse run --effect <id> --snapshot <id>`
   (aannamebestand op stdin), `aimm analyse herhaal <run>`, `aimm analyse variant <run>
   [--snapshot <id>]` (stdin) en `aimm analyse toon <run>`. `toon` geeft per scenario V0,
   P[H], M(q), IRR, scenarioprijsgrens K_s en bindende of blokkerende voorwaarde; daarboven
   de gewogen koopgrens K(q) en de gewogen IRR, de omgekeerde toets, de methode, de
   peildatum van het snapshot en de koersdatum van P0. Een fout stopt met foutstatus en schrijft niets.

## Buiten deze opdracht

HTTP-routes en schermen (opdracht 18); beslissingen en these (opdracht 19); een
invoerformulier; het invullen van aannames uit AI; herhalen onder een oudere rekenversie.

## Meetbare acceptatie

1. Integratietest: een run op een synthetisch snapshot, daarna `herhaal` geeft verschil 0
   binnen de tolerantie; de rij in `runs` is daarna byte-gelijk. Als `aimm_app` falen
   `UPDATE` en `DELETE` op die rij. Met een andere opgeslagen rekenversie weigert `herhaal`
   en noemt beide versies.
2. Een variant met één gewijzigd veld met reden (de EBIT-marge van basis jaar 3) heeft de
   ouderrun, toont precies dat pad met oud, nieuw en reden, en de ouderrun is ongewijzigd.
   Een methodewissel van `beleid` naar `capaciteit` toont alleen `uitkeringsbasis`. Een
   gewijzigd veld zonder reden geeft geen variant en noemt het pad.
3. F3.6: na een handmatige keuze in Evidence en een nieuw snapshot gebruikt een variant op
   dat snapshot aantoonbaar de gekozen waarde; de oude run en het oude snapshot zijn
   ongewijzigd. Een snapshot van een andere onderneming dan het effect geeft geen run.
4. Een aannamebestand dat naar een ontbrekende snapshotwaarde verwijst, geeft geen run en
   noemt de verwijzing; een lacune in een niet-gebruikt begrip blokkeert niet. Een
   verwijzing naar een bedrag voor de openingsaandelen geeft geen run en noemt het veld. Een
   slotkoers als P0 behoudt in de opgeloste invoer haar handelsdatum, en die is de peildatum
   van de invoer. Een variant waarin een
   beslissende lacune de koopgrens blokkeert, wordt bewaard en toont status en reden.
5. Dezelfde invoer twee keer geeft één run; hetzelfde aannamebestand op een ander snapshot
   geeft een eigen run; dezelfde variant onder twee ouders geeft twee runs, elk met haar
   eigen ouder. Een aannamebestand zonder `uitkeringsbasis` geeft geen run en noemt het veld.
6. Het dossier van effect A verwijderen wist de runs en varianten van A; de runs van effect B
   blijven.
7. `verify-backup.sh` herstelt een database met een run en een variant; daarna geven beide
   met `toon` dezelfde uitvoer en slaagt `herhaal`. `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

- Wie `aimm analyse toon` leest, ziet bij elke openingswaarde of die uit het snapshot komt of
  een aanname is.

## Beschermde invarianten

- Snapshots, waarnemingen en keuzes in Evidence veranderen niet; alleen de bestaande
  dossierverwijdering wist ze.
- Geen run, herhaling of variant doet een webrequest of roept een leverancier aan.
- De rekenkern blijft zonder I/O.

## Acceptatietest eigenaar

1. De agent draait de integratietests van Meetbare acceptatie 1–6 op de branchcode.
   Verwacht: exit 0; het verslag toont de `toon`-uitvoer van een run en van zijn variant.
