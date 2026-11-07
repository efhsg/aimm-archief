# AIMM — Todo

**Datum:** 1 november 2026

**Status:** Fase 1 geaccepteerd; zie het [archief fase 1](aimm_implementation_report_phase1.md). Fase 2 loopt: de voorbereiding is af, F2.4 en F2.6 zijn af (F2.4 op 6 november 2026 geaccepteerd door Erwin, run 96); F2.1–F2.3 en F2.7–F2.9 nog niet.

Dit is de enige afvinkbare voortgangslijst. Het [plan van aanpak](aimm_plan_van_aanpak.md)
beheert de zes fasen en hun acceptatie. Het [implementatieplan](aimm_implementation_plan.md),
de [techstack](aimm_techstack.md), de [codestandaard](../.claude/rules/coding-standards.md)
en het [chatontwerp](aimm_chat_architecture.md) blijven leidend voor de details.
Vink een taak pas af wanneer het resultaat is gerealiseerd en de bijbehorende
controle is uitgevoerd. Verwijs bij afgeronde taken naar het uitvoeringsbewijs;
houd niet-uitgevoerde controles open. Het implementatieverslag bevat bewijs en
beperkingen, geen tweede taakstatus. Configuratiewaarden staan bij de documenteigenaar.

Agents draaien de snelle controles (laag 1) en Docker/Compose (laag 2) zelf in de
PromptManager-runner, laag 2 via de agent-Engine; Erwin richt die eenmalig in. Zie het
[uitvoeringscontract](aimm_implementation_plan.md#3-uitvoeringscontract).
AIMM blijft zelfstandig zonder PromptManager draaien.

## Fase 1 — Werkend fundament

- [x] Fase 1 geaccepteerd; zie [Afsluiting fase 1](aimm_implementation_report_phase1.md#afsluiting-fase-1).
- [x] Auditherstel en verify met buildcache afgerond; zie het [archief fase 1](aimm_implementation_report_phase1.md).
- [x] Database vanaf de host beschikbaar; zie [database vanaf de host](aimm_implementation_report_phase1.md#database-vanaf-de-host-claude-1-november).
- [x] DBeaver-proef afgerond; zie [DBeaver-proef](aimm_implementation_report_phase1.md#dbeaver-proef-1-november).
- [x] Aanvullend auditherstel afgerond; zie [auditherstel](aimm_implementation_report_phase1.md#aanvullend-auditherstel-1-november).
- [x] Reviewherstel auditherstel uitgevoerd; zie [herstelverslag](aimm_implementation_report_phase1.md#herstel-review-auditherstel-1-november).
- [x] Pytest-tracebacks van de testdienst afgeschermd; zie [korte tracebacks](aimm_implementation_report_phase1.md#korte-tracebacks-in-de-testdienst-claude-1-november).

- [x] Herbeoordeling auditherstel na R1-herstel: PASS; zie [review en bewijs](aimm_implementation_report_phase1.md#r1--verwijder-de-overbodige-tracebacklagen).

## Fase 2 — Aandelendossier en eerste data-import

Acceptatie: F2.1–F2.9 in het plan van aanpak.

- [x] Vóór de eerste echte import: databaseback-up volgens het [back-upbeleid](aimm_techstack.md#back-up--vastgesteld) (dagelijks, maximaal 30, maken en herstellen via het beheermenu). Gebouwd, geverifieerd, gereviewd (PASS) en gemerged; zie het [verslag](aimm_implementation_report.md#databaseback-up-claude-1-november) en de [review](aimm_implementation_report.md#review-db-backup-claude-claudeai).
- [x] Na de merge: `/srv/aimm-backups` op de host aanmaken met eigenaar `pma-docker` (de containerroot van de rootless agent-Engine), `AIMM_BACKUP_DIR=/srv/aimm-backups` in de `.env` van main zetten, aimm-dev bijwerken (ook `db` op de image `aimm-dev-db`) en de eerste back-up van main in die map controleren. Zie het [verslag](aimm_implementation_report.md#main-schrijft-naar-srvaimm-backups-claude-1-november).
- [x] Schijfgebruik van de agent-Engine: dependencylagen gedeeld, e2e-images alleen tijdens een run, geen anoniem volume van `backup`. Gebouwd, geverifieerd, gereviewd (PASS) en gemerged; aimm-dev bijgewerkt en de Engine opgeruimd. Zie het [verslag](aimm_implementation_report.md#schijfgebruik-van-de-agent-engine-claude-1-november).
- [x] Het wegwerpproject van verify maakt zijn env via `setup-env.sh`, zodat verify dat pad dekt; `setup-env.sh` was na de merge van `feature/db-backup` kapot voor nieuwe worktrees zonder dat een controle het ving. Zie de [review](aimm_implementation_report.md#review-images-dedup-claude-claudeai). Gebouwd, geverifieerd, gereviewd (PASS) en gemerged; zie het [verslag](aimm_implementation_report.md#eén-generator-voor-env-bestanden-claude-2-november).
- [x] aimm-dev na een merge bijwerken met `sh scripts/deploy.sh`: weigert buiten de hoofdmap, buiten `main`, met een vuile werkboom of afwijking van `origin/main`; eerst een back-up, dan bouwen, migreren en starten, zonder resten. Gebouwd, geverifieerd, gereviewd (PASS), gemerged en voor het eerst op aimm-dev gedraaid; zie het [verslag](aimm_implementation_report.md#deploy-van-aimm-dev-claude-2-november).
- [x] Compose-setup voor PromptManager-worktrees (`.promptmanager/compose-setup.sh`), zodat elke worktree een eigen `.env` krijgt en PromptManager opruimt bij verwijderen. Opdracht: [compose-setup](opdrachten/compose-setup.md). Gebouwd, geverifieerd, gereviewd (PASS), review verwerkt, vóór F2.6 gemerged en op aimm-dev gedeployd. Zie het [verslag](aimm_implementation_report.md#merge-ci-en-deploy-compose-setup-claude-3-november-2026).
- [x] Verify-scripts structureel gelijktrekken: opruimen van `dc run -d`-containers en de broncommit in `verify-lib.sh`, `verify-select.sh` als enige koppeling tussen paden en controles, een opruimer voor resten van hard gestopte runs en een droge run vóór betaalde EODHD-calls. Opdracht: [verify-lib](opdrachten/verify-lib.md). Gebouwd, geverifieerd, gereviewd (FAIL, hersteld), gemerged en op aimm-dev gedeployd. Zie het [verslag](aimm_implementation_report.md#merge-ci-en-deploy-verify-lib-claude-3-november-2026).
- [x] Releasecontract voor de lus van PromptManager: `.ai/loop.json`, `scripts/release.sh` (ook `--revert`), `deploy.sh --require-backup` en de spec van de eerste proef (`.ai/features/f2-7/spec.md`). Gebouwd, geverifieerd, gereviewd (FAIL, hersteld), gemerged en op aimm-dev gedeployd. Zie het [verslag](aimm_implementation_report.md#merge-ci-en-deploy-release-contract-claude-4-november-2026).
- [ ] Private HTTPS-ingang inrichten zodra AIMM vanaf een ander apparaat wordt gebruikt.
- [ ] Zichtbaarheid van `efhsg/aimm` heroverwegen (AIMM is ook een werkproef): leveranciersdata alleen synthetisch in Git, geen persoonlijke dossiers, secret-scan, en de geschiedenis controleren vóór openbaar maken.
- [ ] Echte aandelen en dossierkoppelingen realiseren. Identiteit, handmatig aanmaken en dossierbasis gebouwd, gereviewd (PASS), gemerged en op aimm-dev gedeployd. Open voor F2.1: notitie en document per aandeel. Zie het [verslag](aimm_implementation_report.md#merge-ci-en-deploy-f21-claude-3-november-2026). Document per aandeel gebouwd in F2.4 ([verslag](../.ai/features/.archive/f2-4/implementation/report.md)); de notitie (F2.2) blijft open. Aandeel zoeken bij het aanmaken gebouwd in de lus F2.1-zoeken ([verslag](../.ai/features/.archive/f2-1-zoeken/implementation/report.md)); review en acceptatie door Erwin open. Aandelenklasse als vaste keuze gebouwd in de lus F2.1-aandelenklasse ([verslag](../.ai/features/.archive/f2-1-aandelenklasse/implementation/report.md)); review en acceptatie open.
- [x] Vóór implementatie van de canonical datamodellen en opslag een validatieronde van de **eigen getypeerde AIMM-structuur** uitvoeren. Toets met concrete EODHD-fixtures en bruikbare voorbeelden uit `aim_old`: veldbetekenis en mapping, datatypes/precisie, eenheden/valuta, boekjaren en verslagperioden, ontbrekende waarden, bronherkomst en revisies. Leg bevindingen en de gevalideerde structuur vast; neem oude aannames niet ongecontroleerd over. Uitgevoerd en beoordeeld (PASS met voorwaarden); zie de [canonical-validatie](aimm_canonical_validatie.md). Open voorwaarde vóór de acceptatie van F2.7: de [aansluiting op het jaarverslag](aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur) van D&A, schuld met of zonder leases, capex en leaseaflossingen.
- [ ] Bij de canonical-validatie de minimale Ahold-gegevenslijst vastleggen en een volledigheidscontrole realiseren volgens het MVP. Lijst vastgelegd; catalogus en controle gebouwd in de lusproef F2.7 ([verslag](../.ai/features/f2-7/implementation/report.md)). Afvinken wacht op de open voorwaarde van de canonical-validatie.
- [ ] Bij de normalisatie van `fundamentals` de uitgestelde bronregels bouwen: kwartalen tellen op tot het jaar, een onbevestigde leveranciersnul is ongeldig, soort en tekenconventie per begrip, de onderdelen van samengestelde begrippen en de inhoud van reeksen. Zie [F2.7, Buiten deze proef](../.ai/features/f2-7/spec.md#buiten-deze-proef).
- [ ] Beperkte handmatige aanvullingen en correcties met expliciete bronselectie realiseren; leveranciersdata en historie behouden.
- [x] Eerste leveranciersadapter (EODHD) binnen Evidence bouwen: gerichte import, blijvende ruwe en genormaliseerde bedrijfsdata en herkomst volgens het MVP-contract. Opdracht: [F2.6 EODHD-import](opdrachten/f2.6-eodhd-import.md). Gebouwd, geverifieerd, ook live; gereviewd (PASS), herstel verwerkt, gemerged en op aimm-dev gedeployd. Zie het [verslag](aimm_implementation_report.md#merge-ci-en-deploy-f26-claude-3-november-2026).
- [x] Fixture en echte import toetsen; lokale dataset met geblokkeerde leverancierstoegang lezen en herstellen. Geverifieerd met F2.6, gemerged en gedeployd.
- [ ] Tiptap-notities, documentopslag en zoeken realiseren volgens de techstack. Documentopslag met back-up gebouwd in de lus F2.4 ([verslag](../.ai/features/.archive/f2-4/implementation/report.md)); de mountcontroles van `verify-1b.sh` en `verify-backup.sh` kennen het documentvolume en zijn groen. Op 6 november 2026 geaccepteerd door Erwin (run 96); de herhaalbare controle staat in `scripts/verify-backup.sh` ([herstel](../.ai/features/.archive/f2-4-herstel/implementation/report.md)). Brontype per document gebouwd in de lus F2.8-brontype ([verslag](../.ai/features/.archive/f2-8-brontype/implementation/report.md)); review en acceptatie open. Open: notities (F2.2) en zoeken (F2.3).
- [ ] Teksthoudende PDF's en aangeleverde tekst ontsluiten met bron-/pagina-/passageverwijzingen; onleesbare inhoud zichtbaar afhandelen Tekstextractie per pagina en passage gebouwd in de lus F2.8-tekstextractie ([verslag](../.ai/features/.archive/f2-8-tekstextractie/implementation/report.md)); leesweergave gebouwd en uitgevoerd, inclusief herstel van R1-F1 t/m R1-F5 en R2-F1/R2-F2, in de lus F2.8-leesweergave ([verslag](../.ai/features/.archive/f2-8-leesweergave/implementation/report.md)); review en acceptatie open. Open: zoeken in passages (stap 3) en de aansluiting van F2.7 (stap 4).

## Fase 3 — Eerste financiële analyse

Acceptatie: F3.1–F3.6 in het plan van aanpak.

- [ ] Het financiële contract harmoniseren met de dan actuele methode vóór financiële code en de minimale gegevenslijst daartegen bevestigen.
- [ ] De kleine Ahold-methodeset vastleggen met vakbronnen, toepassingsgrenzen en onafhankelijke controlevoorbeelden volgens [kennisborging](aimm_kennisborging.md).
- [ ] Erwin de eenmalige inhoudelijke beoordeling van methodeset en Ahold-dossier laten organiseren; bevindingen en afhandeling vastleggen. Tot uitvoering blijft deze validatie open.
- [ ] Analytics en versieopslag bouwen met onafhankelijk controleerbare rekengevallen.
- [ ] Ahold doorrekenen met opgeslagen invoer; reproduceerbaarheid en nul leveranciersaanroepen bij herhaalde analyses aantonen.
- [ ] Bewijzen dat een handmatige correctie alleen een nieuwe analysevariant beïnvloedt en de eerdere analyse intact laat.

## Fase 4 — Efficiënte actualisatie en uitbreiding

Acceptatie: F4.1–F4.6 in het plan van aanpak.

- [ ] Bestaande EODHD-import uitbreiden met benodigde datasets, eenvoudige actualiteitsregels en gerichte actualisatie.
- [ ] Hergebruik, requesttellingen, leverancierscorrecties en behoud van historische snapshots controleren; ook conflicten met geselecteerde handmatige correcties toetsen.
- [ ] PostgreSQL-worker toevoegen bij de eerste achtergrondtaak; herhaling en onderbreking controleren.
- [ ] Fixturecontroles en een beperkte echte leveranciersimport uitvoeren.

## Fase 5 — AI-dialogen en opdrachten

Acceptatie: F5.1–F5.7 in het plan van aanpak.

- [ ] Eerst de [CLI-proef](aimm_chat_architecture.md#cli-proef-vóór-de-volledige-ai-integratie) uitvoeren.
- [ ] Codex aansluiten volgens de [minimale eerste uitvoering](aimm_chat_architecture.md#minimale-eerste-uitvoering).
- [ ] Dialogen en headless opdrachten op dezelfde interne AIMM-uitvoering aansluiten.
- [ ] Passagegebonden brongebruik en inhoudelijk juiste verwijzingen naar PDF-pagina's of tekstpassages verifiëren.
- [ ] Kwalitatieve conclusies toetsen op onderscheid tussen feiten, aannames en gevolgtrekkingen, onzekerheden en relevant tegenbewijs volgens kennisborging.
- [ ] Kwalitatief onderzoek met geselecteerde bronnen realiseren; CLI-ondersteuning voor gericht webonderzoek aantonen vóór aanbieden, anders de aangeleverde-bronnenroute gebruiken.
- [ ] Streaming, annulering, toolrechten en fout-/herstelgedrag controleren volgens het chatontwerp.
- [ ] Persistente CLI-opslag verifiëren; CLI-sessies vallen buiten de [back-up](aimm_techstack.md#back-up--vastgesteld).
- [ ] Claude aansluiten en diens abonnementslogin en sessiehervatting afzonderlijk bewijzen.

## Fase 6 — Beslissingsondersteuning en leren

Acceptatie: F6.1–F6.5 in het plan van aanpak.

- [ ] Scenario's, analyseworkflows, dashboards en export op dezelfde rekenkern aansluiten.
- [ ] Beslissingen, revisievergelijking en forecastevaluatie realiseren; afwijkingen waar onderbouwbaar verklaren volgens kennisborging, met behoud van oorspronkelijke verwachtingen.
- [ ] De geharmoniseerde MVP-criteria en volledig herstel toetsen met Ahold, Micron en gerichte fictieve gevallen.

## Nice-to-have — geen oplevervoorwaarde

- [x] Laag 2 in de PromptManager-runner beschikbaar; zie het [archief fase 1](aimm_implementation_report_phase1.md#gebruiksketen-31-oktober).
- [ ] Beperkt containerbeheer vanuit PromptManager (status, logs, starten/stoppen) later specificeren; nog geen beheervoorziening bouwen.

Productiedeployment valt buiten deze oplevering. Aanvullende infrastructuur wordt
pas toegevoegd wanneer een concrete behoefte dat rechtvaardigt.
