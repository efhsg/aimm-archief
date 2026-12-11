# Ketenproef stopt op een tekstcitaat dat van het model afhangt

**Status:** open
**Methode met bron:** Een proef die bij dezelfde invoer wisselend slaagt, verliest haar waarde als bewijs; houd haar
oordeel bij wat vastligt en maak het wisselende deel zichtbaar zonder dat het de proef laat falen (Martin Fowler,
*Eradicating Non-Determinism in Tests*, 2011; Google Testing Blog, *Flaky Tests at Google and How We Mitigate Them*, 2016).
**Doel:** Een live-ketenproef keurt alleen af op uitkomsten die bij dezelfde invoer vastliggen. Een uitkomst die van een
modelbeurt afhangt en die het product niet nodig heeft, meldt de proef in het log; de proef gaat dan door. Dat geldt
voor elke live-proef en elk aandeel.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes) ("geen knellende poorten") en
[testing.md](../../../../.claude/rules/testing.md). De bestaande helpers in `scripts/verify-lib.sh` worden gebruikt. Er
verandert niets aan de productcode, de lezer of de UI.
**Vastgelegd:** 11 december 2026, uit de acceptatieproef van Loop-run 472 (`analysescherm-oordeel-eerst`).

## Symptoom

De acceptatieproef van run 472 gebruikte `scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh`. Die proef stopte
in stap 4, waar het ESEF-jaarverslag 2025 van ASML werd gelezen. Uit het log (regels 371-410, 11 december 2026,
20:24-20:25 UTC; de worktree is na de release opgeruimd):

| Deel | kapitaalbeleid | guidance | hoofdrisicos |
|---|---|---|---|
| 1 | 1 | 2 | 0 |
| 2-4 | 0 | 0 | 0 |
| 5 | 3 | 0 | 0 |

De regel `^BEVESTIGING-TEKST hoofdrisicos leidend citaten [1-9]...` faalde. Daardoor kwam er geen ASML-analyse en
keurde de Acceptatietest een feature af die alleen het analysescherm wijzigt. Ruim een half uur eerder haalde dezelfde
proef stap 4 wel, in run 471 (acceptatie-item 8443, AKKOORD). Document, delen en vraag waren gelijk; alleen de
modelbeurt verschilde.

## Oorzaak

- De proef eist een citaat per tekstbegrip met `expect_regex`, dat bij een ontbrekend citaat de proef laat stoppen.
  Dat gebeurt twee keer: na het lezen (`verify-kwartaalopening-uit-kwartaalbericht-live.sh:320-323`) en in het
  snapshot (`:405-410`).
- Of de lezer een citaat vindt, hangt af van één modelbeurt per deel van het document. Het risicohoofdstuk staat in
  één deel, dus één gemiste beurt geeft nul citaten.
- Het product heeft die citaten niet nodig. `guidance`, `kapitaalbeleid` en `hoofdrisicos` zijn niet vereist in de
  leesbehoefte (`backend/src/aimm/analytics/leesbehoefte.py:88-90`): ze zijn anker voor de aannamebeurt en de rekenkern
  leest ze niet. Zonder citaat gaat de analyse gewoon door. Alleen de proef maakt er een poort van.
- `scripts/verify-lib.sh` kent alleen stoppende controles (`expect`, `expect_regex`, `expect_not`). Een melding die de
  proef laat doorgaan, bestaat niet.

## Gewenst gedrag

1. **Melding voor een modeluitkomst.** `scripts/verify-lib.sh` krijgt naast `expect_regex` de helper `report_regex`.
   Ontbreekt het patroon, dan logt hij `MELDING ontbreekt: <patroon>` en gaat de proef door. Het commentaar bij de
   helper legt de regel vast: een live-proef stopt alleen op uitkomsten die bij dezelfde invoer vastliggen.
2. **Tekstcitaten.** Ontbreekt bij het lezen van het jaarverslag een citaat, dan worden de citaatcontrole en de
   snapshotcontroles van dat begrip meldingen via `report_regex`. Met citaat blijft `TEKST <begrip>` hard, voor guidance
   ook de jaarverslagbron naast het nieuwere kwartaalbericht en `GUIDANCE beschikbaar` (D2).
3. **Eerlijke uitkomst.** De slotregel noemt welke tekstbegrippen een citaat hebben en welke als melding ontbreken.
   *Erwin ziet in het log van een geslaagde proef per tekstbegrip het citaat of de melding dat het ontbreekt, en de
   analyse staat onder ASML → Analyses.*

## Acceptatie

`sh scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh --acceptatie` loopt tot het einde en maakt de eerste
ASML-analyse, ook als een tekstbegrip geen citaat krijgt. Het log noemt dan `MELDING ontbreekt` voor dat begrip.

- `sh -n` slaagt voor `scripts/verify-lib.sh` en het gewijzigde script.
- Elke andere controle in het script blijft een `expect` of `expect_regex` en stopt de proef zoals nu.

## Beschermde invarianten

- De productcode, de lezer, de leesbehoefte en de bestaande snapshots veranderen niet.
- Vaste uitkomsten blijven de proef stoppen: import, opening, werkkapitaal, slotkoers, bronvolgorde en het maken van
  de analyse.
- De andere live-proeven veranderen niet; de nieuwe helper is alleen beschikbaar.

## Buiten deze opdracht

- De lezer stabieler maken, bijvoorbeeld met een eigen tekstbeurt. Dat gebeurt pas als een analyse laat zien dat een
  ontbrekend anker het oordeel over kwaliteit of prijs schaadt.
- De PromptManager-lus kon na deze afkeuring op verzoek van de eigenaar geen nieuwe proef starten. Dat staat in het
  PromptManager-bugfixrapport `nieuwe-acceptatieproef-door-eigenaar`.

## Reparatie

- **Oorzaak.** `scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh` eiste per tekstbegrip een citaat met
  `expect_regex`, na het lezen van het jaarverslag en opnieuw in het snapshot. Of de lezer dat citaat vindt, hangt van
  één modelbeurt af; `scripts/verify-lib.sh` had geen controle die meldt en doorgaat.
- **Wijziging.** `scripts/verify-lib.sh` krijgt `report_regex`: ontbreekt het patroon, dan logt hij
  `MELDING ontbreekt: <patroon>`, geeft status 1 en gaat de proef door. Het commentaar legt de regel vast. In de
  ketenproef wordt de citaatcontrole na het lezen een `report_regex`; de proef onthoudt welke begrippen een citaat
  kregen. Voor die begrippen blijven `TEKST <begrip>` en, bij guidance, de jaarverslagbron en `GUIDANCE beschikbaar`
  een `expect_regex`. Voor de begrippen zonder citaat worden dezelfde controles `report_regex`. De slotregel noemt de
  tekstbegrippen met citaat en de begrippen die als melding ontbreken. Alle andere controles en de andere live-proeven
  blijven ongewijzigd.
- **Bewijs.** `sh -n` slaagt voor beide scripts. Een losse proef met de helpers uit `verify-lib.sh` op de uitvoer van
  run 472 (citaten voor guidance en kapitaalbeleid, geen voor hoofdrisicos) logt `MELDING ontbreekt` voor hoofdrisicos,
  gaat door met `met: guidance kapitaalbeleid zonder: hoofdrisicos`, en de oude `expect_regex` stopt op dezelfde
  uitvoer met exit 1. De live-proef zelf is niet gedraaid.

### Herstelronde (R1-F1 en verify-backup)

- **R1-F1.** `report_regex` gaf bij een ontbrekend patroon status 1; onder `set -eu` (zoals in
  `scripts/verify-ahold-keten-live.sh`) stopte de proef daardoor toch. De helper geeft nu altijd status 0. De ketenproef
  bepaalt met `grep -qE` op hetzelfde patroon of het begrip een citaat had. Bewijs: een losse proef onder `sh -eu`
  met `report_regex` op een lege uitvoer logt `MELDING ontbreekt` en bereikt de volgende regel (exit 0).
- **verify-backup (rood, staat los van deze bug).** De controle roept `report_regex` niet aan; deze bugfix verandert
  haar pad niet. Ze faalt ook op `main`, om een reden die van de datum afhangt. `aimm snapshot maken` neemt vandaag als
  peildatum, maar de slotkoersen van `scripts/eodhd-fake.mjs` eindigen op 2026-10-30. Na 7 dagen heeft het snapshot
  daardoor geen slotkoers op de peildatum. Met `--peildatum 2026-10-30` faalt stap 12 meteen op het volgende punt:
  `slotkoers: Wisselkoers ontbreekt` (`p0_weigering`, valuta van het snapshot). De nepleverancier levert geen
  wisselkoers of rekenvaluta. Die deelwijziging heb ik teruggedraaid. Een groen verify-backup vraagt proefdata met een
  vaste peildatum en een omrekening in het snapshot. Dat is een eigen bugfix buiten dit rapport.

### Herstelronde 2 (verify-backup)

- In deze ronde faalt `verify-backup` in stap 12 op dezelfde oorzaak als hiervoor: `slotkoers: het snapshot heeft geen
  slotkoers op de peildatum`. Ik heb geen code gewijzigd. De verdere oorzaak heb ik nagezocht: met een vaste peildatum
  geeft `koers_in_rekenvaluta` (`backend/src/aimm/analytics/api.py:148`) `REKENVALUTA_ONBEKEND`, omdat de
  nepfundamentals in `scripts/eodhd-fake.mjs` geen financiële staten hebben. Daaruit volgt geen rekenvaluta.
- **Conflict.** Een groen `verify-backup` vraagt nieuwe proefdata: een vaste peildatum en fundamentals met een
  rapportagevaluta. Die proefdata delen `verify-f2.6` en `verify-backup`. Zo'n wijziging valt buiten dit rapport, en
  het rapport laat de andere proeven ongewijzigd. Wat volgens mij het kleinst is: een eigen bugfixrapport
  "verify-backup hangt van de datum af", dat de peildatum van het backupsnapshot vastzet op de laatste nepkoers en de
  nepfundamentals een rapportagevaluta geeft. Deze bugfix laat `verify-backup` ongemoeid.

### Herstelronde 3 (verify-backup, oorzaak bijgesteld)

- Ik heb geen code gewijzigd; deze ronde stelt alleen de oorzaak bij. Op 25 november 2026 slaagde `verify-backup`
  wel (`artifacts/verify-backup-20261125T122254Z.log` in de hoofdmap, "ALLE CONTROLES GESLAAGD"). Het snapshot had
  toen al 0 waarden en dus geen slotkoers. De datum is daarom niet de oorzaak. Sinds Loop-run 434 (`aed557d6`,
  10 december 2026) toetst `use_cases.maak_run` (`backend/src/aimm/application/use_cases.py:1955`) voor elke run de
  slotkoers (`slotkoersweigering`), ook voor `aimm analyse run`. De proefdata van `verify-backup` hebben geen
  slotkoers op de peildatum en geen rekenvaluta. Een vaste peildatum alleen helpt niet (zie de vorige ronde).
- **Conflict.** Het gaat om een regressie op `main` uit run 434. Deze bugfix raakt haar pad niet. Het kleinste herstel
  is een eigen bugfixrapport. Dat geeft `verify-backup` proefdata die een run toelaat: een slotkoers op de peildatum
  en een rekenvaluta uit de nepfundamentals. Zo'n herstel raakt de nepleverancier die `verify-f2.6` deelt, en dat
  past niet bij de invarianten van dit rapport.

### Herstelronde 4 (verify-backup, opdracht van de eigenaar)

- **Wijziging.** In `scripts/verify-backup.sh` maakt stap 12 het snapshot nu met
  `aimm snapshot maken "$eodhd_id" --peildatum 2026-10-30`. Dat is de laatste slotkoers van `scripts/eodhd-fake.mjs`,
  zodat het snapshot een slotkoers op de peildatum heeft. Nepdata en productcode zijn ongewijzigd.
- **Bewijs.** Ik heb `sh scripts/verify-backup.sh` gedraaid (exit 1,
  `artifacts/verify-backup-20261211T221219Z.log`). De melding "geen slotkoers op de peildatum" is weg. Stap 12 faalt
  nu op `slotkoers: Wisselkoers ontbreekt` (`p0_weigering`): `koers_in_rekenvaluta` geeft `rekenvaluta onbekend`,
  omdat de nepfundamentals geen financiële staten hebben waaruit een rekenvaluta volgt.
- **Conflict.** Zonder een wijziging aan de nepdata (een rapportagevaluta in de fundamentals van
  `scripts/eodhd-fake.mjs`) of aan de productcode wordt `verify-backup` niet groen. Beide sluit de opdracht uit. Het
  kleinste vervolg is een rapportagevaluta in de nepfundamentals; die raakt ook `verify-f2.6`.

### Herstelronde 5 (verify-backup groen, opdracht van de eigenaar)

- **Oorzaak.** Een vaste peildatum alleen was niet genoeg: het snapshot had geen rekenvaluta. `verify-backup`
  importeerde alleen `eod`, en de nepfundamentals hadden geen boekjaar met balanstotaal en jaarresultaat
  (`eodhd_year_currencies`). Sinds run 434 weigert elke run dan met "Wisselkoers ontbreekt".
- **Wijziging.**
  - `scripts/eodhd-fake.mjs`: de fundamentals krijgen `Financials` met één boekjaar, 2025-12-31, met `totalAssets`
    en `netIncome` in EUR (`currency_symbol`).
  - `scripts/verify-backup.sh`: `eodhd_import` neemt de dataset als argument. Stap 12 importeert `eod` en
    `fundamentals` en maakt het snapshot op `--peildatum 2026-10-30` (uit ronde 4).
  - `scripts/verify-f2.6.sh`: de import van de fundamentals telt nu 1 feit in plaats van 0, een gevolg van de nieuwe
    nepdata.
  - De productcode is ongewijzigd.
- **Bewijs.** `sh scripts/verify-backup.sh` gaf exit 0 ("ALLE CONTROLES GESLAAGD"). `sh scripts/verify-f2.6.sh` gaf
  eerst exit 1 op de feitentelling (`fundamentals:published:200:1:1`). Na de aangepaste verwachting gaf ze exit 0
  ("F2.6 VERIFICATIE GESLAAGD", `artifacts/verify-f2.6-20261211T222122Z.log`).

<!-- promptmanager-loop-run-trace run=474 -->
### Runspoor looprun #474

Dit runspoor vat het opgeslagen bewijs van looprun #474 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 474
- Keten: `Bugfix`
- Branch: `delivery/run-474-ketenproef-stopt-op-modelcitaat` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `cd89e7f386f7`, spec `88f67ebcf776`

#### Release

- Releasecommit: `a1e289d3764f`
- Mergecommit: `d249e44b8af9`
- Gedeployde commit: `d249e44b8af9`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `sh scripts/verify-backup.sh`, `sh scripts/verify-f2.6.sh`
- Testdienst hergebruikt van item #8501 (basis `21ad9658e2f9`): `sh scripts/verify-1b.sh`, `sh scripts/verify-test-databases.sh`, `sh scripts/verify-deploy.sh`, `sh scripts/verify-release.sh`, `sh scripts/verify-compose-setup.sh`, `sh scripts/verify-acceptance-start.sh`, `sh scripts/verify-invoerbehoud.sh`, `sh scripts/verify-cleanup.sh`
- Opdracht `sh scripts/check.sh 21ad9658e2f9b539a2a3f72e5de652ee19436723`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `cd89e7f386f7`, spec `88f67ebcf776`
- Opdracht `sh scripts/verify-backup.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `cd89e7f386f7`, spec `88f67ebcf776`
- Opdracht `sh scripts/verify-f2.6.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `cd89e7f386f7`, spec `88f67ebcf776`
- Eerdere controlerondes: 5

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `46f7fa1aef7a`, spec `88f67ebcf776`, bevindingen: 1
  - middel: Een zelfstandige aanroep van 'report\_regex' met het ontbrekende ASML-hoofdrisicocitaat uit run 472 logde onder 'sh -eu' wel 'MELDING ontbreekt', maar beëindigde de shell met exitcode 1 vóór de volgende stap, terwijl de gedeelde helper ook moet doorgaan in live-proeven die 'set -eu' gebruiken, zoals…
  - Tegelijk met de controles (item #8472): controles red in 198 s, review in 150 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `a459f1a8d338`, spec `88f67ebcf776`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #8479): controles red in 176 s, review in 77 s
- Reviewronde 3: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `65975e631d53`, spec `88f67ebcf776`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #8486): controles red in 101 s, review in 104 s
- Reviewronde 4: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `8c05ee3efeef`, spec `88f67ebcf776`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #8493): controles red in 90 s, review in 102 s
- Reviewronde 5: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `cafce5b1fbfa`, spec `88f67ebcf776`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #8501): controles red in 86 s, review in 122 s
- Reviewronde 6: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `cd89e7f386f7`, spec `88f67ebcf776`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #8509): controles green in 227 s, review in 93 s

#### Acceptatieproeven

- Versie `a1e289d3764f`: AKKOORD

#### Eigenaarsbesluiten

- 2026-12-11 23:12:12: herstelbudget verhoogd naar 4; instructie voor de bouwer: Herstel de rode controle scripts/verify-backup.sh; de rest van de bugfix is goed (Review PASS, overige controles groen). Oorzaak: stap 12 maakt het snapshot op vandaag, maar de nep-EODHD-koersen (scripts/eodhd-fake.mjs) lopen tot en met 2026-10-30. Het snapshot heeft daardoor geen slotkoers op de p…
- 2026-12-11 23:16:58: herstelbudget verhoogd naar 5; instructie voor de bouwer: Pas de nepdata aan: geef de nepfundamentals in scripts/eodhd-fake.mjs een rapportagevaluta (EUR), zodat het snapshot een rekenvaluta heeft. Draai verify-backup en verify-f2.6; beide moeten groen zijn. Leg het vast onder Reparatie.
- 2026-12-11 23:56:12: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
