# AIMM — Todo

**Datum:** 10 november 2026

**Status:** Fase 1 geaccepteerd; fase 2 loopt. F2.4, F2.5 en F2.6 zijn gerealiseerd en geverifieerd; F2.4 is op 6 november door Erwin geaccepteerd (run 96), verwijderen op 7 november (run 105). F2.1 is gedeeltelijk gebouwd, F2.2–F2.3 ontbreken. F2.7 is afgerond: rekenkern (catalogusversie 5), genormaliseerde leverancierswaarnemingen uit `fundamentals` (normalisatieversie 2, run 106) en de uitkomst van de volledigheidscontrole met catalogusversie in elk snapshot (run 115). De rapportage-identiteit (run 107) en de import van ESEF-jaarverslagen (run 109) zijn gebouwd en geaccepteerd: het gedeponeerde jaarverslag is een tweede bron naast EODHD. F2.8 is gebouwd tot en met de leesweergave. De drie specs van F2.9 zijn gebouwd en geaccepteerd: boekjaarkalender en bevestiging met twee bronnen (run 110, met live-proef in run 111), handmatige waarneming met een document als derde bron (run 113) en keuze met onveranderlijke snapshots (run 115, 10 november). Keuze en snapshot werken via de CLI; bediening in het dossier en via HTTP is de volgende spec. Document toevoegen vanaf een URL is gebouwd en op 10 november geaccepteerd (run 114). Het [brononderzoek voor de jaarverslagaansluiting](../.ai/features/f2-7-jaarverslagaansluiting/implementation/report.md) is voor 2025/2024 uitgevoerd en op 7 november door Erwin geaccepteerd; catalogusversie 3 is dezelfde dag geaccepteerd. Fasen 3–6 zijn nog niet opgeleverd.

Status gecontroleerd op 10 november tegen `main` (`d269ea4`, gelijk aan `origin/main`),
het [MVP](aimm_mvp.md), de code, migraties, mergegeschiedenis en uitvoeringsverslagen.
Afgevinkte bouwtaken betekenen niet automatisch volledige fase- of eigenaaracceptatie.
De laatste codemerge (`8ad9270`, F2.9 keuze en snapshot) staat live op aimm-dev volgens
`artifacts/release-20261110T102211Z.log`; de laatste migratie is 0015. Daarna is alleen
Markdown gewijzigd. CI op `main` is groen. De code bevat nog geen notities (F2.2–F2.3),
geen zoeken in passages, geen spreker per passage en geen keuze of snapshot in de browser
of via HTTP. Bij de lussen van PromptManager staat de eigenaaracceptatie per
afgevinkte taak; voor zoeken en aandelenklasse (F2.1) en voor F2.8 ontbreken review en
eigenaaracceptatie nog. Open acceptatie blijft hieronder zichtbaar.
Alleen documentatie bijgewerkt; bestaande testuitkomsten en logs geraadpleegd, geen
nieuwe testruns of controles tegen `aimm-dev` uitgevoerd.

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

- [x] F2.5 — Vóór de eerste echte import: databaseback-up volgens het [back-upbeleid](aimm_techstack.md#back-up--vastgesteld) (dagelijks, maximaal 30, maken en herstellen via het beheermenu). Gebouwd, geverifieerd, gereviewd (PASS) en gemerged; zie het [verslag](aimm_implementation_report.md#databaseback-up-claude-1-november) en de [review](aimm_implementation_report.md#review-db-backup-claude-claudeai).
- [x] Na de merge: `/srv/aimm-backups` op de host aanmaken met eigenaar `pma-docker` (de containerroot van de rootless agent-Engine), `AIMM_BACKUP_DIR=/srv/aimm-backups` in de `.env` van main zetten, aimm-dev bijwerken (ook `db` op de image `aimm-dev-db`) en de eerste back-up van main in die map controleren. Zie het [verslag](aimm_implementation_report.md#main-schrijft-naar-srvaimm-backups-claude-1-november).
- [x] Schijfgebruik van de agent-Engine: dependencylagen gedeeld, e2e-images alleen tijdens een run, geen anoniem volume van `backup`. Gebouwd, geverifieerd, gereviewd (PASS) en gemerged; aimm-dev bijgewerkt en de Engine opgeruimd. Zie het [verslag](aimm_implementation_report.md#schijfgebruik-van-de-agent-engine-claude-1-november).
- [x] Het wegwerpproject van verify maakt zijn env via `setup-env.sh`, zodat verify dat pad dekt; `setup-env.sh` was na de merge van `feature/db-backup` kapot voor nieuwe worktrees zonder dat een controle het ving. Zie de [review](aimm_implementation_report.md#review-images-dedup-claude-claudeai). Gebouwd, geverifieerd, gereviewd (PASS) en gemerged; zie het [verslag](aimm_implementation_report.md#eén-generator-voor-env-bestanden-claude-2-november).
- [x] aimm-dev na een merge bijwerken met `sh scripts/deploy.sh`: weigert buiten de hoofdmap, buiten `main`, met een vuile werkboom of afwijking van `origin/main`; eerst een back-up, dan bouwen, migreren en starten, zonder resten. Gebouwd, geverifieerd, gereviewd (PASS), gemerged en voor het eerst op aimm-dev gedraaid; zie het [verslag](aimm_implementation_report.md#deploy-van-aimm-dev-claude-2-november).
- [x] Compose-setup voor PromptManager-worktrees (`.promptmanager/compose-setup.sh`), zodat elke worktree een eigen `.env` krijgt en PromptManager opruimt bij verwijderen. Opdracht: [compose-setup](opdrachten/compose-setup.md). Gebouwd, geverifieerd, gereviewd (PASS), review verwerkt, vóór F2.6 gemerged en op aimm-dev gedeployd. Zie het [verslag](aimm_implementation_report.md#merge-ci-en-deploy-compose-setup-claude-3-november-2026).
- [x] Verify-scripts structureel gelijktrekken: opruimen van `dc run -d`-containers en de broncommit in `verify-lib.sh`, `verify-select.sh` als enige koppeling tussen paden en controles, een opruimer voor resten van hard gestopte runs en een droge run vóór betaalde EODHD-calls. Opdracht: [verify-lib](opdrachten/verify-lib.md). Gebouwd, geverifieerd, gereviewd (FAIL, hersteld), gemerged en op aimm-dev gedeployd. Zie het [verslag](aimm_implementation_report.md#merge-ci-en-deploy-verify-lib-claude-3-november-2026).
- [x] Releasecontract voor de lus van PromptManager: `.ai/loop.json`, `scripts/release.sh` (ook `--revert`), `deploy.sh --require-backup` en de spec van de eerste proef (`.ai/features/f2-7/spec.md`). Gebouwd, geverifieerd, gereviewd (FAIL, hersteld), gemerged en op aimm-dev gedeployd. Zie het [verslag](aimm_implementation_report.md#merge-ci-en-deploy-release-contract-claude-4-november-2026).
- [x] Acceptatieomgeving voor loops van PromptManager (`.promptmanager/acceptance-start.sh`): elke loop biedt zijn resultaat vóór de merge aan in een eigen stack met seeddata. Opdracht: [acceptance-start](opdrachten/acceptance-start.md). Gebouwd, geverifieerd, gereviewd (PASS), gemerged en op aimm-dev gedeployd. Open: de acceptatie-URL in de browser van Erwin. Zie het [verslag](aimm_implementation_report.md#merge-ci-en-deploy-acceptance-start-claude-8-november-2026).
- [ ] Private HTTPS-ingang inrichten zodra AIMM vanaf een ander apparaat wordt gebruikt.
- [ ] Zichtbaarheid van `efhsg/aimm` heroverwegen (AIMM is ook een werkproef): leveranciersdata alleen synthetisch in Git, geen persoonlijke dossiers, secret-scan, en de geschiedenis controleren vóór openbaar maken.
- [x] Identiteit, handmatig aanmaken en dossierbasis voor echte aandelen bouwen. Gereviewd, gemerged en gedeployd; zie het [verslag](aimm_implementation_report.md#merge-ci-en-deploy-f21-claude-3-november-2026).
- [x] Zoeken bij het aanmaken en aandelenklasse als vaste keuze bouwen en technisch verifiëren. Beide staan op `main`; zie de verslagen van [zoeken](../.ai/features/.archive/f2-1-zoeken/implementation/report.md) en [aandelenklasse](../.ai/features/.archive/f2-1-aandelenklasse/implementation/report.md).
- [ ] F2.1 volledig aantonen met twee echte aandelen, ieder met een eigen notitie en document. Documenten bestaan; notities (F2.2) ontbreken. Definitieve review- en eigenaaracceptatie van zoeken/aandelenklasse zijn in de beschikbare verslagen nog niet vastgelegd.
- [x] Vóór implementatie van de canonical datamodellen en opslag een validatieronde van de **eigen getypeerde AIMM-structuur** uitvoeren. Toets met concrete EODHD-fixtures en bruikbare voorbeelden uit `aim_old`: veldbetekenis en mapping, datatypes/precisie, eenheden/valuta, boekjaren en verslagperioden, ontbrekende waarden, bronherkomst en revisies. Leg bevindingen en de gevalideerde structuur vast; neem oude aannames niet ongecontroleerd over. Uitgevoerd en beoordeeld (PASS met voorwaarden); zie de [canonical-validatie](aimm_canonical_validatie.md). Voorwaarde vóór de acceptatie van F2.7: de [aansluiting op het jaarverslag](aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur) van D&A, schuld met of zonder leases, capex en leasebetalingen; vervuld voor 2025/2024 op 7 november.
- [x] Minimale Ahold-gegevenslijst, begrippencatalogus en pure volledigheidscontrole bouwen en met volledige/onvolledige synthetische snapshots verifiëren. Catalogusversie 2 kwam met [run 94](../.ai/features/f2-7/implementation/report.md#run-94-validatie-op-main); versie 3 staat hieronder. Dit bewijst nog geen volledige echte dataset.
- [x] F2.7 jaarverslagaansluiting 2025/2024 volgens de [spec](../.ai/features/f2-7-jaarverslagaansluiting/spec.md): alle vier groepen hebben een bronroute; voor leases zijn betalingen inclusief rente verplicht en is de afzonderlijke hoofdsom V*. PDF-bronpakket met hashes en visuele controle afgerond; op 7 november door Erwin geaccepteerd (twee eigenaarcontroles akkoord). Zie het [verslag](../.ai/features/f2-7-jaarverslagaansluiting/implementation/report.md#eigenaaracceptatie--7-november-2026). Andere jaren en kwartalen blijven onbevestigd.
- [x] F2.7 afronden: de uitkomst met catalogusversie bij het gekozen snapshot bewaren zodra F2.9 de snapshots levert; zie de [volledigheidscontrole](aimm_canonical_validatie.md#5-volledigheidscontrole-f27). Gebouwd met de snapshots van F2.9 in run 115 (catalogusversie 5); zie het [verslag](../.ai/features/.archive/f2-9-keuze-snapshot/implementation/report.md).
- [x] Catalogusversie 3 en importgrenzen bouwen volgens de [spec](../.ai/features/.archive/f2-7-catalogus-lease/spec.md): `leasebetalingen` (V) toevoegen en `leaseaflossingen` V* maken volgens het leasebesluit van 7 november (zie de [canonical-validatie](aimm_canonical_validatie.md#jaarverslagaansluiting-7-november-2026)), en `catalog.py` en `completeness.py` opnemen in het infrastructuurverbod van `backend/pyproject.toml` (beschermd pad; de spec bevat de toegestane uitzondering). Gebouwd in run 103, gemerged en gereleased (`f07c7a8`); op 7 november door Erwin geaccepteerd. Zie het [verslag](../.ai/features/.archive/f2-7-catalogus-lease/implementation/report.md#eigenaaracceptatie--7-november-2026).
- [x] `fundamentals` normaliseren naar financiële waarnemingen en aansluiten op de volledigheidscontrole volgens de [spec](../.ai/features/.archive/f2-7-normalisatie/spec.md): catalogusversie 4 (teken per begrip, gesplitste bundels), normalisatieversie 2 met opslag (migratie 0010), expliciete periodekoppeling en bronregels R1–R4. Gebouwd in run 106, gereviewd (PASS), gemerged en gereleased (`a79ba70`); op 8 november door Erwin geaccepteerd. Zie het [verslag](../.ai/features/.archive/f2-7-normalisatie/implementation/report.md). De inhoud van reeksen (koersen, dividenden) als invoer voor de controle blijft open.
- [x] F2.4: een document uit het dossier verwijderen volgens de [spec](../.ai/features/.archive/f2-4-verwijderen/spec.md): document, extractie en passages in één transactie; het bestand alleen als geen ander document het gebruikt, onder een lock per bestand. Gebouwd in run 105, na twee herstelrondes gemerged en gereleased (`1faaa43`); op 7 november door Erwin geaccepteerd. Integratietests draaien in een testomgeving nu ook met de rechten van `aimm_app`. Zie het [verslag](../.ai/features/.archive/f2-4-verwijderen/implementation/report.md).
- [x] Rapportage-identiteit bouwen volgens de [spec](../.ai/features/.archive/rapportage-identiteit/spec.md): de poort rapportagebron in Evidence ("identiteit zoeken", "rapportages vinden") met de ESEF-adapter (GLEIF, `filings.xbrl.org`), en op de dossierpagina zoeken op naam met bevestiging; daarna heeft de notering een `esef`-identifier met de LEI. Gebouwd in run 107, na twee herstelrondes gemerged en gereleased (`a037c36`); op 8 november door Erwin geaccepteerd. Zie het [verslag](../.ai/features/.archive/rapportage-identiteit/implementation/report.md).
- [x] Gedeponeerde rapportages importeren met ESEF als eerste implementatie, volgens de [spec](../.ai/features/.archive/esef-import/spec.md) en [besluit 9](aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur), na de rapportage-identiteit: "rapportage ophalen" in de poort, `aimm import esef`, actualiteit per filing en een mappingtabel per taxonomie. Het gedeponeerde ESEF-jaarverslag wordt de primaire bron voor jaarcijfers, met bewaarde ruwe levering, mapping van tags naar catalogusbegrippen en vindplaats per waarde. De filings staan op `filings.xbrl.org` per LEI; zie de [ESEF-proef](../artifacts/esef-proef/verslag.md). De [techstack](aimm_techstack.md#leveranciersimport-en-lokale-opslag) noemt de tweede bron. Gebouwd in run 109 (migratie 0011), na zeven herstelrondes gereviewd (PASS); op 9 november op de branch door Erwin geaccepteerd en daarna gemerged en gereleased (`3b3e4f3`). Zie het [verslag](../.ai/features/.archive/esef-import/implementation/report.md).
- [x] F2.9 bouwen: handmatige aanvullingen en correcties met bron en reden, expliciete bronselectie en onveranderlijke snapshots. Leveranciersdata en historie behouden; herimport mag de keuze niet overschrijven. Kern volgens [besluit 8](aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur): een leveranciersbedrag telt pas na bevestiging per begrip en periode, met vindplaats (document, pagina of passage, waarde); bron E voor bedragen vervalt in de catalogus. Bevestigd is een waarde als twee onafhankelijke bronnen gelijk zijn ([besluit 9](aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur): ESEF, EODHD, documentpassage); alleen een verschil vraagt de eigenaar. Gebruik voor documenten de tekstpassages van F2.8. Genormaliseerde leverancierswaarnemingen en de koppeling aan verslagperioden bestaan (run 106). Route in drie specs. De eerste, [kalender en bevestiging](../.ai/features/.archive/f2-9-bevestiging/spec.md) (migratie 0012, CLI `kalender` en `bevestiging`), is gebouwd in run 110, gereviewd (PASS, één bevinding middel), met echte Ahold-gegevens op de branch beproefd en op 9 november door Erwin geaccepteerd, gemerged en gereleased (`b263907`); zie het [verslag](../.ai/features/.archive/f2-9-bevestiging/implementation/report.md). De [live-proef](../.ai/features/.archive/f2-9-live-proef/spec.md) (`verify-f2.9-live.sh`, herstel van reviewbevinding R1-F1 en de naamregel voor live-proeven) is gebouwd in run 111, gereviewd (PASS), op de branch beproefd (AKKOORD) en op 9 november door Erwin geaccepteerd, gemerged en gereleased (`ffbfb80`); zie het [verslag](../.ai/features/.archive/f2-9-live-proef/implementation/report.md). De reviewbevinding (middel) dat een mislukte `dc logs` werd genegeerd, is hersteld volgens de spec [sleutelcontrole](../.ai/features/.archive/verify-live-sleutelcontrole/spec.md): gebouwd in run 112, gereviewd (PASS), op de branch beproefd (AKKOORD) en op 9 november door Erwin geaccepteerd, gemerged en gereleased (`4afe68e`); zie het [verslag](../.ai/features/.archive/verify-live-sleutelcontrole/implementation/report.md). Spec twee, [handmatige waarneming](../.ai/features/.archive/f2-9-waarneming/spec.md) met een document als derde bron en intrekken in plaats van verwijderen bij een verwijzing, is gebouwd in run 113 (migratie 0013, CLI `waarneming`), gereviewd (FAIL, hersteld in `947d3bd`, daarna PASS), op de branch met de live-proef beproefd (AKKOORD) en op 9 november door Erwin geaccepteerd, gemerged en gereleased (`867273f`); zie het [verslag](../.ai/features/.archive/f2-9-waarneming/implementation/report.md). Open uit dat verslag: een browsercontrole van de ingetrokken weergave in het dossier. Spec drie, [keuze en snapshot](../.ai/features/.archive/f2-9-keuze-snapshot/spec.md), is gebouwd in run 115 (migratie 0015, CLI `keuze` en `snapshot`, catalogusversie 5), gereviewd (FAIL, hersteld in `d133129`, daarna PASS), op de branch met de live-proef beproefd (AKKOORD) en op 10 november door Erwin geaccepteerd, gemerged en gereleased (`8ad9270`); zie het [verslag](../.ai/features/.archive/f2-9-keuze-snapshot/implementation/report.md). De live-proef toetst de F2.9-acceptatie uit het plan van aanpak via de CLI: ongeldige keuze geweigerd, eigen snapshot per selectie, herimport laat keuze en eerder snapshot intact.
- [ ] Keuze en snapshot in het dossier (browser) en via HTTP bedienen; de volgende spec volgens [keuze en snapshot](../.ai/features/.archive/f2-9-keuze-snapshot/spec.md#buiten-deze-opdracht). Route in twee specs, op 10 november opgesteld en ter beoordeling: eerst [bevestiging in het dossier](../.ai/features/f2-9-dossier-bevestiging/spec.md) (overzicht, waarneming en keuze), na de release daarvan [snapshots in het dossier](../.ai/features/f2-9-dossier-snapshot/spec.md). Neem daarbij de open browsercontrole van de ingetrokken waarneming uit [run 113](../.ai/features/.archive/f2-9-waarneming/implementation/report.md) mee.
- [x] Eerste leveranciersadapter (EODHD) binnen Evidence bouwen: gerichte import, blijvende ruwe leveringen, genormaliseerde koersen/dividenden/splitsingen en herkomst. `fundamentals` wordt alleen ruw bewaard; financiële normalisatie staat hierboven open. Opdracht: [F2.6 EODHD-import](opdrachten/f2.6-eodhd-import.md). Gebouwd, geverifieerd, ook live; gereviewd (PASS), herstel verwerkt, gemerged en op aimm-dev gedeployd. Zie het [verslag](aimm_implementation_report.md#merge-ci-en-deploy-f26-claude-3-november-2026).
- [x] Fixture en echte import toetsen; lokale dataset met geblokkeerde leverancierstoegang lezen en herstellen. Geverifieerd met F2.6, gemerged en gedeployd.
- [x] F2.4: documentopslag per aandeel met back-up en herstel bouwen en verifiëren. Op 6 november geaccepteerd door Erwin (run 96); zie [bouw](../.ai/features/.archive/f2-4/implementation/report.md) en [herstel met herhaalbare back-upcontrole](../.ai/features/.archive/f2-4-herstel/implementation/report.md). Staat op `main`.
- [ ] F2.2: Tiptap-notities met opmaak, ondersteunde verwijzingen en consistente revisies bouwen; opslaan, heropenen en wijzigen aantonen volgens de techstack.
- [ ] F2.3: zoeken in notities met afgeleide zoektekst en herbouw realiseren; gewijzigde/verwijderde tekst mag niet als actuele treffer blijven bestaan.
- [x] F2.8: verplicht, corrigeerbaar brontype per document bouwen en technisch verifiëren, inclusief reviewherstel. Staat op `main`; zie het [verslag](../.ai/features/.archive/f2-8-brontype/implementation/report.md).
- [x] F2.8: tekstextractie per fysieke PDF-pagina of tekstpassage met zichtbare foutstatussen bouwen en technisch verifiëren, inclusief reviewherstel. Staat op `main`; zie het [verslag](../.ai/features/.archive/f2-8-tekstextractie/implementation/report.md).
- [x] F2.8: leesweergave met navigatie, foutafhandeling en toetsenbordbediening bouwen en technisch verifiëren. Herstel R1 en R2 staat op `main`; zie het [verslag](../.ai/features/.archive/f2-8-leesweergave/implementation/report.md).
- [ ] F2.8 afronden: zoeken in passages (stap 3), met treffers onder de juiste bronrevisie en pagina/passage; daarna de aansluiting voor F2.7 (stap 4). Bladeren door tekst is nog geen zoekfunctie. Definitieve review- en eigenaaracceptatie van brontype, extractie en lezer zijn niet vastgelegd in de beschikbare verslagen; de proef met een echt jaarverslag blijft open.
- [x] Document toevoegen vanaf een URL volgens de [spec](../.ai/features/.archive/document-url/spec.md): herbruikbare poort `WebSource` met adresbeveiliging en grenzen, `html_passages` voor HTML-documenten, herkomst per document, HTTP-route en veld in het dossier. Gebouwd in run 114 (migratie 0014, `verify-document-url-live.sh`), gereviewd (acht keer FAIL met herstel, daarna PASS), op de branch beproefd (AKKOORD) en op 10 november door Erwin geaccepteerd, gemerged en gereleased (`234e597`); zie het [verslag](../.ai/features/.archive/document-url/implementation/report.md).
- [ ] Spreker per transcriptpassage vastleggen volgens [canonical-validatie §6](aimm_canonical_validatie.md#6-eis-voor-f24f28-brontype-en-spreker). Passages bestaan inmiddels, maar naam, functie en organisatie van de spreker ontbreken nog.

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

- [ ] Bestaande EODHD-import uitbreiden voor de databehoeften uit fase 3. F2.6 bevat al actualiteitsregels, expliciete force-refresh en hergebruik van identieke leveringen; zie het [verslag](aimm_implementation_report.md#f26-eodhd-import-en-lokaal-leespad-claude-3-november-2026). Aanvullende financiële datasets en de volledige F4-acceptatie blijven open.
- [ ] SEC-XBRL als tweede implementatie van de [rapportagebron](../.ai/features/.archive/esef-import/spec.md) bouwen bij de start van het Micron-dossier, volgens [besluit 9](aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur): de XBRL-gegevens van de SEC (`companyfacts` per CIK) als primaire bron voor jaar- én kwartaalcijfers van een Amerikaans effect. Contract, opslag, koppeling, bevestiging en het identiteitsscherm bestaan dan al; nieuw zijn de adapter (CIK zoeken via de SEC, User-Agent met contactgegevens), een US GAAP-tabel per begrip en de afleiding van losse kwartalen uit cumulatieve perioden. Andere landen (VK, Japan, overig) pas bij een concreet aandeel; tot dan geldt de terugval met jaarverslag-PDF en EODHD, met bevestiging per waarde.
- [ ] Hergebruik, requesttellingen, leverancierscorrecties en behoud van historische snapshots controleren; ook conflicten met geselecteerde handmatige correcties toetsen.
- [ ] PostgreSQL-worker toevoegen bij de eerste taak die duurzame achtergrondverwerking nodig heeft; herhaling en onderbreking controleren. Tekstextractie gebruikt nu `BackgroundTasks` in het API-proces; na procesuitval kan `bezig` blijven staan en is handmatig herstarten nodig. Zie [extractieverslag](../.ai/features/.archive/f2-8-tekstextractie/implementation/report.md#open-punten).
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
