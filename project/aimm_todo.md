# AIMM — Todo

**Datum:** 11 november 2026

**Status:** Fase 1 geaccepteerd; fase 2 loopt; fasen 3–6 zijn niet gestart. Stand van fase 2:

- **Afgerond en geaccepteerd:** F2.4 documentopslag, verwijderen en document vanaf een URL
  (runs 96, 105 en 114); F2.5 back-up; F2.6 EODHD-import; F2.7 catalogus (versie 5),
  normalisatie (versie 2) en de volledigheidsuitkomst per snapshot, met het
  [brononderzoek 2025/2024](../.ai/features/.archive/f2-7-jaarverslagaansluiting/implementation/report.md);
  ESEF als tweede bron (rapportage-identiteit en import, runs 107 en 109).
- **F2.9:** kalender, bevestiging, waarneming, keuze en snapshot werken via de CLI
  (runs 110–115). Bevestiging, waarneming en keuze werken ook in het dossier en via HTTP
  (run 116), met ESEF als leidende bron (run 117 en herstel). Contracttests en de live-proef
  met API-stappen zijn afgerond (run 118). Alles is geaccepteerd en gereleased, laatst op
  11 november. Open: snapshots in het dossier en via HTTP (de spec wacht op beoordeling door
  Erwin; de open browsercontrole van een ingetrokken document uit run 113 staat in de
  acceptatietest).
- **Gedeeltelijk:** F2.1 is gebouwd (identiteit, aanmaken, zoeken, aandelenklasse); het bewijs
  met twee aandelen wacht op notities, en review en eigenaaracceptatie van zoeken en
  aandelenklasse ontbreken. F2.8 is gebouwd tot en met de leesweergave; zoeken in passages (spec ter beoordeling),
  spreker per passage en eigenaaracceptatie ontbreken.
- **Niet gestart:** F2.2 notities (spec ter beoordeling) en F2.3 zoeken in notities.

Status gecontroleerd op 11 november tegen `main` (`226e91f`, gelijk aan `origin/main`),
het [MVP](aimm_mvp.md), de code, migraties, mergegeschiedenis en uitvoeringsverslagen.
Afgevinkte bouwtaken betekenen niet automatisch volledige fase- of eigenaaracceptatie.
ESEF leidend (run 117, `0ce7b94`) is gereleased volgens `artifacts/release-20261111T025152Z.log`,
het herstel daarvan (merge `56a4707`, CI groen) volgens `artifacts/deploy-20261111T040531Z.log`.
Run 118 (merge `2bdeceb`) staat live op aimm-dev volgens `artifacts/release-20261111T103419Z.log`;
die run voegde alleen integratietests toe. Sinds `ad097d7` is geen productiecode,
frontend, migratie of script gewijzigd; de laatste migratie is nog 0015. De code bevat
nog geen notities (F2.2–F2.3), geen zoeken in passages, geen spreker per passage en geen
snapshot in de browser of via HTTP. Bij de lussen van PromptManager staat de eigenaaracceptatie per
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
- [x] Releasecontract voor de lus van PromptManager: `.ai/loop.json`, `scripts/release.sh` (ook `--revert`), `deploy.sh --require-backup` en de spec van de eerste proef (`.ai/features/.archive/f2-7/spec.md`). Gebouwd, geverifieerd, gereviewd (FAIL, hersteld), gemerged en op aimm-dev gedeployd. Zie het [verslag](aimm_implementation_report.md#merge-ci-en-deploy-release-contract-claude-4-november-2026).
- [x] Acceptatieomgeving voor loops van PromptManager (`.promptmanager/acceptance-start.sh`): elke loop biedt zijn resultaat vóór de merge aan in een eigen stack met seeddata. Opdracht: [acceptance-start](opdrachten/acceptance-start.md). Gebouwd, geverifieerd, gereviewd (PASS), gemerged en op aimm-dev gedeployd. Open: de acceptatie-URL in de browser van Erwin. Zie het [verslag](aimm_implementation_report.md#merge-ci-en-deploy-acceptance-start-claude-8-november-2026).
- [x] Releasebeveiliging volgens de [spec](../.ai/features/release-beveiliging/spec.md): ongecommitte Markdown buiten de buildcontext houdt de deploy niet tegen, `deploy.sh --check` als voorcontrole van `release.sh` vóór de merge, een migratietest in laag 1 (één head, unieke ID's) en de lusregel voor migratienummers. Gebouwd, geverifieerd, gereviewd (FAIL, hersteld in `50916be`), gemerged (`c94054a`, CI groen) en op aimm-dev gedeployd. Zie het [verslag](aimm_implementation_report.md#merge-ci-en-deploy-releasebeveiliging-claude-11-november-2026).
- [ ] Private HTTPS-ingang inrichten zodra AIMM vanaf een ander apparaat wordt gebruikt.
- [ ] Zichtbaarheid van `efhsg/aimm` heroverwegen (AIMM is ook een werkproef): leveranciersdata alleen synthetisch in Git, geen persoonlijke dossiers, secret-scan, en de geschiedenis controleren vóór openbaar maken.
- [x] Identiteit, handmatig aanmaken en dossierbasis voor echte aandelen bouwen. Gereviewd, gemerged en gedeployd; zie het [verslag](aimm_implementation_report.md#merge-ci-en-deploy-f21-claude-3-november-2026).
- [x] Zoeken bij het aanmaken en aandelenklasse als vaste keuze bouwen en technisch verifiëren. Beide staan op `main`; zie de verslagen van [zoeken](../.ai/features/.archive/f2-1-zoeken/implementation/report.md) en [aandelenklasse](../.ai/features/.archive/f2-1-aandelenklasse/implementation/report.md).
- [ ] F2.1 volledig aantonen met twee echte aandelen, ieder met een eigen notitie en document. Documenten bestaan; notities (F2.2) ontbreken. Definitieve review- en eigenaaracceptatie van zoeken/aandelenklasse zijn in de beschikbare verslagen nog niet vastgelegd.
- [x] Vóór implementatie van de canonical datamodellen en opslag een validatieronde van de **eigen getypeerde AIMM-structuur** uitvoeren. Toets met concrete EODHD-fixtures en bruikbare voorbeelden uit `aim_old`: veldbetekenis en mapping, datatypes/precisie, eenheden/valuta, boekjaren en verslagperioden, ontbrekende waarden, bronherkomst en revisies. Leg bevindingen en de gevalideerde structuur vast; neem oude aannames niet ongecontroleerd over. Uitgevoerd en beoordeeld (PASS met voorwaarden); zie de [canonical-validatie](aimm_canonical_validatie.md). Voorwaarde vóór de acceptatie van F2.7: de [aansluiting op het jaarverslag](aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur) van D&A, schuld met of zonder leases, capex en leasebetalingen; vervuld voor 2025/2024 op 7 november.
- [x] Minimale Ahold-gegevenslijst, begrippencatalogus en pure volledigheidscontrole bouwen en met volledige/onvolledige synthetische snapshots verifiëren. Catalogusversie 2 kwam met [run 94](../.ai/features/.archive/f2-7/implementation/report.md#run-94-validatie-op-main); versie 3 staat hieronder. Dit bewijst nog geen volledige echte dataset.
- [x] F2.7 jaarverslagaansluiting 2025/2024 volgens de [spec](../.ai/features/.archive/f2-7-jaarverslagaansluiting/spec.md): alle vier groepen hebben een bronroute; voor leases zijn betalingen inclusief rente verplicht en is de afzonderlijke hoofdsom V*. PDF-bronpakket met hashes en visuele controle afgerond; op 7 november door Erwin geaccepteerd (twee eigenaarcontroles akkoord). Zie het [verslag](../.ai/features/.archive/f2-7-jaarverslagaansluiting/implementation/report.md#eigenaaracceptatie--7-november-2026). Andere jaren en kwartalen blijven onbevestigd.
- [x] F2.7 afronden: de uitkomst met catalogusversie bij het gekozen snapshot bewaren zodra F2.9 de snapshots levert; zie de [volledigheidscontrole](aimm_canonical_validatie.md#5-volledigheidscontrole-f27). Gebouwd met de snapshots van F2.9 in run 115 (catalogusversie 5); zie het [verslag](../.ai/features/.archive/f2-9-keuze-snapshot/implementation/report.md).
- [x] Catalogusversie 3 en importgrenzen bouwen volgens de [spec](../.ai/features/.archive/f2-7-catalogus-lease/spec.md): `leasebetalingen` (V) toevoegen en `leaseaflossingen` V* maken volgens het leasebesluit van 7 november (zie de [canonical-validatie](aimm_canonical_validatie.md#jaarverslagaansluiting-7-november-2026)), en `catalog.py` en `completeness.py` opnemen in het infrastructuurverbod van `backend/pyproject.toml` (beschermd pad; de spec bevat de toegestane uitzondering). Gebouwd in run 103, gemerged en gereleased (`f07c7a8`); op 7 november door Erwin geaccepteerd. Zie het [verslag](../.ai/features/.archive/f2-7-catalogus-lease/implementation/report.md#eigenaaracceptatie--7-november-2026).
- [x] `fundamentals` normaliseren naar financiële waarnemingen en aansluiten op de volledigheidscontrole volgens de [spec](../.ai/features/.archive/f2-7-normalisatie/spec.md): catalogusversie 4 (teken per begrip, gesplitste bundels), normalisatieversie 2 met opslag (migratie 0010), expliciete periodekoppeling en bronregels R1–R4. Gebouwd in run 106, gereviewd (PASS), gemerged en gereleased (`a79ba70`); op 8 november door Erwin geaccepteerd. Zie het [verslag](../.ai/features/.archive/f2-7-normalisatie/implementation/report.md). De inhoud van reeksen (koersen, dividenden) als invoer voor de controle blijft open.
- [x] F2.4: een document uit het dossier verwijderen volgens de [spec](../.ai/features/.archive/f2-4-verwijderen/spec.md): document, extractie en passages in één transactie; het bestand alleen als geen ander document het gebruikt, onder een lock per bestand. Gebouwd in run 105, na twee herstelrondes gemerged en gereleased (`1faaa43`); op 7 november door Erwin geaccepteerd. Integratietests draaien in een testomgeving nu ook met de rechten van `aimm_app`. Zie het [verslag](../.ai/features/.archive/f2-4-verwijderen/implementation/report.md).
- [x] Rapportage-identiteit bouwen volgens de [spec](../.ai/features/.archive/rapportage-identiteit/spec.md): de poort rapportagebron in Evidence ("identiteit zoeken", "rapportages vinden") met de ESEF-adapter (GLEIF, `filings.xbrl.org`), en op de dossierpagina zoeken op naam met bevestiging; daarna heeft de notering een `esef`-identifier met de LEI. Gebouwd in run 107, na twee herstelrondes gemerged en gereleased (`a037c36`); op 8 november door Erwin geaccepteerd. Zie het [verslag](../.ai/features/.archive/rapportage-identiteit/implementation/report.md).
- [x] Gedeponeerde rapportages importeren met ESEF als eerste implementatie, volgens de [spec](../.ai/features/.archive/esef-import/spec.md) en [besluit 9](aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur), na de rapportage-identiteit: "rapportage ophalen" in de poort, `aimm import esef`, actualiteit per filing en een mappingtabel per taxonomie. Het gedeponeerde ESEF-jaarverslag wordt de primaire bron voor jaarcijfers, met bewaarde ruwe levering, mapping van tags naar catalogusbegrippen en vindplaats per waarde. De filings staan op `filings.xbrl.org` per LEI; zie de [ESEF-proef](../artifacts/esef-proef/verslag.md). De [techstack](aimm_techstack.md#leveranciersimport-en-lokale-opslag) noemt de tweede bron. Gebouwd in run 109 (migratie 0011), na zeven herstelrondes gereviewd (PASS); op 9 november op de branch door Erwin geaccepteerd en daarna gemerged en gereleased (`3b3e4f3`). Zie het [verslag](../.ai/features/.archive/esef-import/implementation/report.md).
- [x] F2.9 bouwen: handmatige aanvullingen en correcties met bron en reden, expliciete bronselectie en onveranderlijke snapshots. Leveranciersdata en historie behouden; herimport mag de keuze niet overschrijven. Kern volgens [besluit 8](aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur): een leveranciersbedrag telt pas na bevestiging per begrip en periode, met vindplaats (document, pagina of passage, waarde); bron E voor bedragen vervalt in de catalogus. Bevestigd is een waarde als twee onafhankelijke bronnen gelijk zijn ([besluit 9](aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur): ESEF, EODHD, documentpassage); alleen een verschil vraagt de eigenaar. Gebruik voor documenten de tekstpassages van F2.8. Genormaliseerde leverancierswaarnemingen en de koppeling aan verslagperioden bestaan (run 106). Route in drie specs. De eerste, [kalender en bevestiging](../.ai/features/.archive/f2-9-bevestiging/spec.md) (migratie 0012, CLI `kalender` en `bevestiging`), is gebouwd in run 110, gereviewd (PASS, één bevinding middel), met echte Ahold-gegevens op de branch beproefd en op 9 november door Erwin geaccepteerd, gemerged en gereleased (`b263907`); zie het [verslag](../.ai/features/.archive/f2-9-bevestiging/implementation/report.md). De [live-proef](../.ai/features/.archive/f2-9-live-proef/spec.md) (`verify-f2.9-live.sh`, herstel van reviewbevinding R1-F1 en de naamregel voor live-proeven) is gebouwd in run 111, gereviewd (PASS), op de branch beproefd (AKKOORD) en op 9 november door Erwin geaccepteerd, gemerged en gereleased (`ffbfb80`); zie het [verslag](../.ai/features/.archive/f2-9-live-proef/implementation/report.md). De reviewbevinding (middel) dat een mislukte `dc logs` werd genegeerd, is hersteld volgens de spec [sleutelcontrole](../.ai/features/.archive/verify-live-sleutelcontrole/spec.md): gebouwd in run 112, gereviewd (PASS), op de branch beproefd (AKKOORD) en op 9 november door Erwin geaccepteerd, gemerged en gereleased (`4afe68e`); zie het [verslag](../.ai/features/.archive/verify-live-sleutelcontrole/implementation/report.md). Spec twee, [handmatige waarneming](../.ai/features/.archive/f2-9-waarneming/spec.md) met een document als derde bron en intrekken in plaats van verwijderen bij een verwijzing, is gebouwd in run 113 (migratie 0013, CLI `waarneming`), gereviewd (FAIL, hersteld in `947d3bd`, daarna PASS), op de branch met de live-proef beproefd (AKKOORD) en op 9 november door Erwin geaccepteerd, gemerged en gereleased (`867273f`); zie het [verslag](../.ai/features/.archive/f2-9-waarneming/implementation/report.md). Open uit dat verslag: een browsercontrole van de ingetrokken weergave in het dossier. Spec drie, [keuze en snapshot](../.ai/features/.archive/f2-9-keuze-snapshot/spec.md), is gebouwd in run 115 (migratie 0015, CLI `keuze` en `snapshot`, catalogusversie 5), gereviewd (FAIL, hersteld in `d133129`, daarna PASS), op de branch met de live-proef beproefd (AKKOORD) en op 10 november door Erwin geaccepteerd, gemerged en gereleased (`8ad9270`); zie het [verslag](../.ai/features/.archive/f2-9-keuze-snapshot/implementation/report.md). De live-proef toetst de F2.9-acceptatie uit het plan van aanpak via de CLI: ongeldige keuze geweigerd, eigen snapshot per selectie, herimport laat keuze en eerder snapshot intact. Deze afgevinkte taak beschrijft de toen gebouwde bronregel; de op 11 november aangescherpte ESEF-regel is gebouwd in run 117 en staat hieronder.
- [ ] Keuze en snapshot in het dossier (browser) en via HTTP bedienen; de volgende spec volgens [keuze en snapshot](../.ai/features/.archive/f2-9-keuze-snapshot/spec.md#buiten-deze-opdracht). Route in drie specs, volgorde op 10 november door Erwin vastgesteld. Eerst [bevestiging in het dossier](../.ai/features/.archive/f2-9-dossier-bevestiging/spec.md) (overzicht, waarneming en keuze): gebouwd in run 116 met browsercontrole op de branch, gereviewd (vijf rondes, drie keer FAIL met herstel, de laatste PASS), acceptatieproef ONVOLLEDIG omdat de live-proef niet draaide, op 10 november door Erwin geaccepteerd, gemerged en gereleased (`4a310e6`); zie het [verslag](../.ai/features/.archive/f2-9-dossier-bevestiging/implementation/report.md). Het [contractherstel](../.ai/features/.archive/f2-9-bevestiging-contract/spec.md), waarin Evidence zijn eigen bronwaarden leest, is in run 116 meegebouwd (`382729f`). Run 118 voegde de integratietests van acceptatie 5 en 7 toe; gereviewd (acht keer PASS, de laatste zonder bevindingen), op de branch met `verify-f2.9-live.sh` inclusief de API-stappen beproefd (AKKOORD na herziening van acceptatiestap 2 op de proef van ESEF leidend), op 11 november door Erwin geaccepteerd, gemerged en gereleased (`2bdeceb`); zie het [verslag](../.ai/features/.archive/f2-9-bevestiging-contract/implementation/report.md). Daarmee is ook de open live-proef uit run 116 uitgevoerd. Vervolg vanaf 11 november: eerst [ESEF leidend](../.ai/features/.archive/esef-leidend/spec.md), daarna [snapshots in het dossier](../.ai/features/.archive/f2-9-dossier-snapshot/spec.md). De richting staat na de strategische intake in besluit 8/9, het MVP en de [notitie](../.ai/features/.archive/esef-leidend/notitie.md); zie ook [triage en documentherstel](../.ai/features/.archive/esef-leidend/triage.md). ESEF leidend is gebouwd in run 117, gereviewd (twee keer FAIL met herstel, daarna PASS met één open bevinding middel), op de branch beproefd (AKKOORD) en op 11 november door Erwin geaccepteerd, gemerged en gereleased (`0ce7b94`); zie het [verslag](../.ai/features/.archive/esef-leidend/implementation/report.md). Het [herstel](../.ai/features/.archive/esef-leidend-herstel/spec.md) van B1–B7 uit een latere review van die run is gebouwd op `bugfix/esef-leidend-herstel`, gereviewd (FAIL, hersteld in `7925618`), afgerond met groene controles, gemerged en gepusht (`56a4707`, CI groen), op 11 november met `main` (`ad097d7`) naar aimm-dev gedeployd en dezelfde dag door Erwin geaccepteerd; zie het [verslag](aimm_implementation_report.md#esef-leidend-herstel-claude-11-november-2026). [Snapshots in het dossier](../.ai/features/.archive/f2-9-dossier-snapshot/spec.md) is door de auteur op de nieuwe bronregel aangesloten en wacht op beoordeling door Erwin; de bouw is niet gestart. De open browsercontrole van een ingetrokken document uit [run 113](../.ai/features/.archive/f2-9-waarneming/implementation/report.md#open) is opgenomen als stap 2.7 van de Acceptatietest eigenaar van die spec. Kalenderautomatisering blijft een mogelijk afzonderlijk vervolg, zonder opdracht in deze stap.
- [x] Eerste leveranciersadapter (EODHD) binnen Evidence bouwen: gerichte import, blijvende ruwe leveringen, genormaliseerde koersen/dividenden/splitsingen en herkomst. `fundamentals` wordt alleen ruw bewaard; financiële normalisatie staat hierboven open. Opdracht: [F2.6 EODHD-import](opdrachten/f2.6-eodhd-import.md). Gebouwd, geverifieerd, ook live; gereviewd (PASS), herstel verwerkt, gemerged en op aimm-dev gedeployd. Zie het [verslag](aimm_implementation_report.md#merge-ci-en-deploy-f26-claude-3-november-2026).
- [x] Fixture en echte import toetsen; lokale dataset met geblokkeerde leverancierstoegang lezen en herstellen. Geverifieerd met F2.6, gemerged en gedeployd.
- [x] F2.4: documentopslag per aandeel met back-up en herstel bouwen en verifiëren. Op 6 november geaccepteerd door Erwin (run 96); zie [bouw](../.ai/features/.archive/f2-4/implementation/report.md) en [herstel met herhaalbare back-upcontrole](../.ai/features/.archive/f2-4-herstel/implementation/report.md). Staat op `main`.
- [ ] F2.2: Tiptap-notities met opmaak, ondersteunde verwijzingen en consistente revisies bouwen; opslaan, heropenen en wijzigen aantonen volgens de techstack. De [spec voor notities](../.ai/features/f2-2-notities/spec.md) is op 11 november opgesteld en wacht op beoordeling door Erwin, met vier keuzes. Bouwvolgorde op 11 november door Erwin vastgesteld: na de merge van F2.8 zoeken starten vanaf de bijgewerkte `main`, met de dan volgende migratie.
- [ ] F2.3: zoeken in notities met afgeleide zoektekst en herbouw realiseren; gewijzigde/verwijderde tekst mag niet als actuele treffer blijven bestaan.
- [x] F2.8: verplicht, corrigeerbaar brontype per document bouwen en technisch verifiëren, inclusief reviewherstel. Staat op `main`; zie het [verslag](../.ai/features/.archive/f2-8-brontype/implementation/report.md).
- [x] F2.8: tekstextractie per fysieke PDF-pagina of tekstpassage met zichtbare foutstatussen bouwen en technisch verifiëren, inclusief reviewherstel. Staat op `main`; zie het [verslag](../.ai/features/.archive/f2-8-tekstextractie/implementation/report.md).
- [x] F2.8: leesweergave met navigatie, foutafhandeling en toetsenbordbediening bouwen en technisch verifiëren. Herstel R1 en R2 staat op `main`; zie het [verslag](../.ai/features/.archive/f2-8-leesweergave/implementation/report.md).
- [ ] F2.8 afronden: zoeken in passages (stap 3), met treffers onder de juiste bronrevisie en pagina/passage; daarna de aansluiting voor F2.7 (stap 4). De [spec voor zoeken in passages](../.ai/features/.archive/f2-8-zoeken/spec.md) is op 11 november na spec-review verduidelijkt; zie de [triage](aimm_implementation_report.md#triage-spec-f28-zoeken-codex-11-november-2026). Wacht op beoordeling door Erwin. Bouwvolgorde op 11 november door Erwin vastgesteld: eerst F2.8 zoeken, daarna F2.2 vanaf de bijgewerkte `main` met het dan volgende migratienummer. De spec staat los van snapshots in het dossier. Bladeren door tekst is nog geen zoekfunctie. Definitieve review- en eigenaaracceptatie van brontype, extractie en lezer zijn niet vastgelegd in de beschikbare verslagen; de proef met een echt jaarverslag blijft open.
- [x] Document toevoegen vanaf een URL volgens de [spec](../.ai/features/.archive/document-url/spec.md): herbruikbare poort `WebSource` met adresbeveiliging en grenzen, `html_passages` voor HTML-documenten, herkomst per document, HTTP-route en veld in het dossier. Gebouwd in run 114 (migratie 0014, `verify-document-url-live.sh`), gereviewd (acht keer FAIL met herstel, daarna PASS), op de branch beproefd (AKKOORD) en op 10 november door Erwin geaccepteerd, gemerged en gereleased (`234e597`); zie het [verslag](../.ai/features/.archive/document-url/implementation/report.md).
- [ ] UI in de huisstijl van aim_old volgens de [spec](../.ai/features/ui-huisstijl/spec.md), met het ontwerpcanvas "AIMM schermen" van 11 november; alleen vormgeving. Wacht op beoordeling door Erwin.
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
