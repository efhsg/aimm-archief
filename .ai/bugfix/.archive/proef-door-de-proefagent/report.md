# Proef door de proefagent: de hook levert alleen de omgeving

**Status:** afgerond in run 549 op 14 december 2026.
**Doel:** een acceptatie draait de live-proef precies zoals de spec haar noemt, één keer, en niets breekt de omgeving
af. Dat lukt met minder onderdelen: de hook bouwt de omgeving, de proefagent draait en beoordeelt de proef.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes) (soepel en licht, eerst weghalen) en
[testing.md](../../../../.claude/rules/testing.md). Hergebruik `.promptmanager/acceptance-start.sh` en
`scripts/verify-acceptance-start.sh`. Geen wijziging in PromptManager.
**Vastgelegd:** run 540.

## Symptoom

- Run 540: `loop_facts` en de acceptatie riepen de hook twee seconden na elkaar aan. De tweede aanroep stopte de proef
  van de eerste terwijl die de database afbrak; `up --wait db` faalde met "container …-db-1 exited (0)". De eigenaar
  moest de Director laten doorgaan.
- Run 540, tweede poging: de spec noemt `sh scripts/verify-proefset-live.sh --acceptatie --alleen ASML.AS,LULU.US`;
  de hook draaide `sh <script> --acceptatie` over alle 17 aandelen. De argumenten uit de spec gaan verloren.

## Oorzaak

Sinds run 536 ([hookproef-op-achtergrond](../hookproef-op-achtergrond/report.md)) beheren twee partijen
dezelfde omgeving: de hook bouwt haar en start de proef, de proef leegt en bouwt haar opnieuw. Elke extra
hookaanroep stopt een lopende proef. De hook knipt het script uit de specregel (`acceptance-start.sh` rond regel 90)
en laat de rest weg. Run 536 loste een tijdslimiet van de hook op door de proef in de hook te houden; de proefagent
mocht het script niet draaien ([workflow.md](../../../../.claude/rules/workflow.md#ontwikkelcyclus)).

## Gewenst gedrag

1. **De hook levert alleen de omgeving.** Bouwen, `up --wait`, migreren, seed zonder live-script, `ACCEPTANCE_URL`.
   Het starten van de proef, het pidbestand, de achtergrondsessie, de herstart en de regel PROEF EINDE gaan weg.
   De herstart na de proef (na een afkeuring `migrate`, daarna `up -d --wait --no-recreate api web`) verhuist naar
   het einde van `scripts/verify-live-lib.sh`, zodat elk live-script de omgeving draaiend achterlaat en de eigenaar
   ook na een afkeuring kan kijken.
   De hook blijft de omgeving bouwen: `acceptatie_project` (via `verify-live-lib.sh`) laat een proef alleen een
   omgeving legen die al uit deze worktree draait. Hook en proef bouwen na elkaar, nooit tegelijk: PromptManager roept
   de hook aan vóór de proefstap.
2. **De proefagent draait de acceptatieregel letterlijk.** Bij live-scripts volstaan
   de sleutels uit de worktree-`.env`. Hij toetst de wijziging in de echte keten met precies de opgegeven aandelen en meldt
   als `dekking.md` een andere set toont. Proeven van meer dan één opdracht start hij op de achtergrond en volgt hij via
   het log tot het einde. Hij beoordeelt de proef.
3. **workflow.md wordt korter.** De zinnen over PROEF EINDE, de 55 minuten en "de proef draait het script niet zelf"
   gaan weg; ervoor in de plaats één zin met het doel uit punt 2. De regel `--acceptatie` zonder `--keep` blijft.
4. `scripts/verify-acceptance-start.sh` verliest de controles op de achtergrondproef; README en
   [proefset-steekproef](../proefset-steekproef/report.md) verwijzen niet meer naar PROEF EINDE.

## Meetbare acceptatie

- `sh scripts/verify-select.sh` groen; `sh scripts/verify-acceptance-start.sh` groen.
- Twee hookaanroepen achter elkaar op dezelfde worktree eindigen allebei met exit 0 en een draaiende omgeving.
- `acceptance-start.sh` is korter dan nu en bevat geen `setsid`, pidbestand of PROEF EINDE.
- `sh scripts/verify-aandelenstand-halfjaar-live.sh --acceptatie` slaagt met `EODHD_API_KEY` alleen in de worktree-`.env`.

## Beschermde invarianten

- Geen proef tegen `aimm-dev`; de weigering in `scripts/acceptatie-project.sh` blijft.
- Geen sleutelwaarde in logs of `artifacts/`.

## Acceptatie

`sh scripts/verify-proefset-live.sh --acceptatie --alleen LULU.US`

De eigenaar ziet in de lus één acceptatie zonder escalatie, en in `artifacts/proefset/<datum>/dekking.md` alleen
Lululemon.

## Reparatie

De hook startte zelf een ingekorte proef en stopte bij een volgende aanroep de lopende proef.
De hook bouwt nu alleen de omgeving en slaat bij een live-regel de seed over. De proefagent
draait de volledige regel één keer en vergelijkt de aandelen met `dekking.md`.

Zeven scripts die vooraf sleutels eisten, lezen ze bij `--acceptatie` ook uit de worktree-`.env`.
Na de projectcontrole regelt de live-proef zelf de herstart bij afsluiten, met eerst een migratie
na een fout. Het logfilter schermt ook de API-sleutel en het contactadres af.

`sh scripts/verify-acceptance-start.sh` toetst met nagebootste Docker twee opeenvolgende
hookaanroepen met `--alleen` zonder proef of reset, en een aparte proef met synthetische
sleutels uit `.env`, inclusief herstel na een fout en afscherming in de logs.

<!-- promptmanager-loop-run-trace run=549 -->
### Runspoor looprun #549

Dit runspoor vat het opgeslagen bewijs van looprun #549 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 549
- Keten: `Bugfix`
- Branch: `delivery/run-549-proef-door-de-proefagent` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `d821a479040a`, spec `e40b052e3132`

#### Release

- Releasecommit: `972c02f7953f`
- Mergecommit: `93a5522867fc`
- Gedeployde commit: `93a5522867fc`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `sh scripts/verify-1b.sh`, `sh scripts/verify-test-databases.sh`, `sh scripts/verify-deploy.sh`, `sh scripts/verify-release.sh`, `sh scripts/verify-backup.sh`, `sh scripts/verify-compose-setup.sh`, `sh scripts/verify-acceptance-start.sh`, `sh scripts/verify-f2.6.sh`, `sh scripts/verify-invoerbehoud.sh`, `sh scripts/verify-cleanup.sh`
- Opdracht `sh scripts/check.sh 9d9ddbd4fb87d065e7ff01aa699ca77ed3496e12`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `d821a479040a`, spec `e40b052e3132`
- Opdracht `sh scripts/verify-1b.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `d821a479040a`, spec `e40b052e3132`
- Opdracht `sh scripts/verify-test-databases.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `d821a479040a`, spec `e40b052e3132`
- Opdracht `sh scripts/verify-deploy.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `d821a479040a`, spec `e40b052e3132`
- Opdracht `sh scripts/verify-release.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `d821a479040a`, spec `e40b052e3132`
- Opdracht `sh scripts/verify-backup.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `d821a479040a`, spec `e40b052e3132`
- Opdracht `sh scripts/verify-compose-setup.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `d821a479040a`, spec `e40b052e3132`
- Opdracht `sh scripts/verify-acceptance-start.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `d821a479040a`, spec `e40b052e3132`
- Opdracht `sh scripts/verify-f2.6.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `d821a479040a`, spec `e40b052e3132`
- Opdracht `sh scripts/verify-invoerbehoud.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `d821a479040a`, spec `e40b052e3132`
- Opdracht `sh scripts/verify-cleanup.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `d821a479040a`, spec `e40b052e3132`
- Eerdere controlerondes: 0

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel PASS, score 9, gecontroleerde versie inhoud `d821a479040a`, spec `e40b052e3132`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #9377): controles green in 249 s, review in 37 s

#### Acceptatieproeven

- Versie `972c02f7953f`: AKKOORD

#### Eigenaarsbesluiten

- 2026-12-14 12:21:13: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
