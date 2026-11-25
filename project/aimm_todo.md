# AIMM — Todo

**Datum:** 25 november 2026

**Status:** fase 1, 2 en 3 geaccepteerd; fase 6 loopt (opdracht 18, 19 en bugfixes 18a, 19a en 20a opgeleverd). Sinds 22 november
is het MVP de centrale vraag voor één aandeel ([besluit](evaluaties/mvp-versnellen.md)); fase 4
en 5, Micron, forecastevaluatie, export en "Opschonen" staan in [Na de MVP](aimm_na_mvp.md).
Resterend: afsluiting (opdracht 20).

**Volgende opdracht:** afronding van opdracht 20; de [doorloop](evaluaties/fase-6-doorloop.md) is gedaan, open: Erwins eigen beslissing bij de Ahold-aanbeveling en acceptatie.

**Stand op `main` (`ff4a31d`, 25 november):** aimm-dev draait op `ff4a31d` (bugfix 20a,
`artifacts/release-20261125T132537Z.log`). Migratie 0027, catalogusversie 13,
ESEF-normalisatieversie 6, rekenversie 3, contractversie 3.0. Modules: Securities, Evidence,
Equity Intelligence, Backups en Analytics. Analyses staan in de CLI (`aimm analyse`) en in
tabblad Analyse van het dossier; aanbevelingen via `aimm aanbeveling vastleggen`, beslissingen
via het Analyse-formulier. Vastgesteld uit Git, code,
verslagen en logs; geen tests of controles tegen `aimm-dev`.

Dit is de enige afvinkbare voortgangslijst: één regel per item met een link naar het verslag;
afvinken pas als resultaat en controle bewijs hebben. Het [plan van aanpak](aimm_plan_van_aanpak.md)
beheert fasen en acceptatie, de [werkwijze](../.claude/rules/workflow.md#ontwikkelcyclus) de
cyclus. Afgeronde fasen en de volledige tekst van oudere items staan in het
[archief](aimm_todo_archief.md).

## Fase 1 — Werkend fundament

- [x] Geaccepteerd; zie het [archief](aimm_todo_archief.md#fase-1--werkend-fundament) en het [verslag fase 1](aimm_implementation_report_phase1.md).

## Fase 2 — Aandelendossier en eerste data-import

- [x] Op 13 november door Erwin geaccepteerd; zie de [afsluiting](aimm_implementation_report.md#afsluiting-fase-2) en het [archief](aimm_todo_archief.md#fase-2--aandelendossier-en-eerste-data-import). Nog open: spreker per transcriptpassage (zie Nice-to-have).

## Fase 3 — Eerste financiële analyse

- [x] Op 24 november door Erwin geaccepteerd, met twee beperkingen: F3.1 zonder menselijke
  beoordeling (niet geverifieerd) en F3.6 deels (gegevenslijst na de MVP). Zie de
  [doorloop](evaluaties/fase-3-doorloop.md) en het [archief](aimm_todo_archief.md#fase-3--eerste-financiële-analyse-geaccepteerd-24-november).

## Fase 4 en 5 — geparkeerd

Opdracht 10–17 staan sinds 22 november in [Na de MVP](aimm_na_mvp.md#opdrachten-uit-de-todo).

## Fase 6 — Beslissen en herbeoordelen

Acceptatie: F6.1, F6.2, F6.4 en F6.5 in het plan van aanpak.

- [x] **18. Analysescherm** — F6.1. Runs en varianten in tabblad Analyse, met dezelfde definities als `aimm analyse toon`. Run 192, review 4 PASS, op 24 november gereleased (merge `d334488`, `artifacts/release-20261124T192457Z.log`) en door Erwin geaccepteerd; de acceptatieproef van de lus was ONVOLLEDIG, omdat de agent het scherm niet kon openen. [Verslag](../.ai/features/.archive/18-analysescherm/implementation/report.md).
- [x] **18a. Ruwe weergave op het analysescherm** — bugfix na de schermcontrole van run 192: ruwe sleutels, ongelijke mintekens, kₑ zonder label en een gekozen analyse buiten beeld; het scherm vertaalt sleutels in redenen (besluit Erwin, 24 november). Run 193, review 2 PASS, op 25 november gereleased (merge `3609532`, `artifacts/release-20261124T235208Z.log`) en door Erwin geaccepteerd; de acceptatieproef van de lus was ONVOLLEDIG. Twee bevindingen Midden van review 2 staan onder Nice-to-have. [Bugfix](../.ai/bugfix/.archive/analysescherm-ruwe-weergave/report.md).
- [x] **19. Beslissen en herbeoordelen** — F6.2 en beslisherstel uit F6.5. Aanbeveling per run via `aimm aanbeveling vastleggen` (agent), eigen beslissing met reden via het Analyse-formulier, herbeoordeling als variant; nooit overschrijven, eigenaar Equity Intelligence, migratie 0027. Run 195, review 2 PASS, op 25 november gereleased (merge `1585034`, `artifacts/release-20261125T014351Z.log`) en door Erwin geaccepteerd; de acceptatieproef van de lus was ONVOLLEDIG (4 van 5 stappen open, geen proefdata), hersteld in 19a. [Verslag](../.ai/features/.archive/19-beslissen/implementation/report.md).
- [x] **19a. Live-proefdata in de acceptatieomgeving** — bugfix na run 195: de vier live-scripts met `--keep` kennen `--acceptatie` en laden proefdata in de acceptatieomgeving van de worktree; weigert hoofdmap en `aimm-dev`. Drie reviews FAIL, alles hersteld zonder vierde review (besluit Erwin); op 25 november gereleased (merge `6fd3246`, `artifacts/release-20261125T120308Z.log`). [Verslag](aimm_implementation_report.md#bugfix-live-proefdata-in-de-acceptatieomgeving-25-november-2026).
- [ ] **20. MVP-criteria en herstel** — sluit F6.4 en F6.5. [Doorloop](evaluaties/fase-6-doorloop.md) op 25 november: alle criteria voldaan, twee met beperking (3, F6.2); `verify-backup.sh` exit 0 met advies en beslissing (`artifacts/verify-backup-20261125T122254Z.log`). Aanbeveling VERKOPEN (beslisregel MVP A.10) op 25 november door de agent vastgelegd bij besluitenrun `e3260913` (aanbeveling `da0c1d0c`). Open: Erwins eigen beslissing in tabblad Analyse (F6.2 live), daarna acceptatie door Erwin.
- [x] **20a. Liquiditeit in het variant-effect** — bugfix uit de doorloop (criterium 8, besluit Erwin 25 november): per scenario de kleinste liquiditeitsruimte met toetsmoment en soort, in API, scherm en `toon`. Run 196, op 25 november gereleased (merge `ff4a31d`, `artifacts/release-20261125T132537Z.log`). [Bugfix](../.ai/bugfix/.archive/variant-liquiditeit/report.md).

## Na de MVP

Geparkeerde MVP-functionaliteit, met haar oorspronkelijke eisen en triggers: [Na de MVP](aimm_na_mvp.md).

- [ ] **Beoordeling door een beleggingsexpert** (20 november 2026) — de punten met status open
  in de [beoordeling](evaluaties/beleggingsexpert.md): data-eisen naar gevoeligheid, catalogus
  los van Ahold, methode terugschalen per geval, kasposten en aandelenaantallen, ROIC,
  positionering (de beslislog ging mee in opdracht 19). Trigger: afsluiting van fase 6; de catalogus uiterlijk bij
  opdracht 13, de kasposten zo mogelijk in opdracht 10 (beide geparkeerd).
- [ ] Herstel van een dump met een oudere schemaversie na verlies van de host. [Spec](../.ai/features/herstel-oudere-dump/spec.md), nog niet door specreview 293. Na de MVP (besluit Erwin, 24 november); F6.5 vraagt herstel op dezelfde schemaversie.

## Nice-to-have — geen oplevervoorwaarde

- [ ] Director leest bewijs (PromptManager, na run 174): onafhankelijke herreview van het herstel. Zie het [archief](aimm_todo_archief.md#opdrachten).
- [ ] Rf, impliciete ERP en sectorbèta uit de datasets van Damodaran (NYU Stern) als automatische bron importeren, met peildatum, zodat k_e en het indexrendement geen handmatige invoer zijn (besluit vakbron, 21 november). Na de MVP (besluit Erwin, 24 november): opdracht 8 gebruikte k_e 5,97% als analistinvoer met bron en peildatum, en dat volstaat. Trigger: k_e voor een tweede aandeel.
- [ ] Tolerantie tussen bronnen: de conflictlogica past de materialiteitsgrens uit `.claude/rules/workflow.md` toe, zodat een verschil tussen bronnen binnen de grens geen conflict geeft (bij Ahold: Q4 2025-bericht 18.404 tegenover EODHD 18.403 mln). Trigger: een volgend begrip met een document- en een EODHD-bron.
- [ ] Grote documenten in delen lezen (meer dan 300.000 tekens), met het werk van looprun 170 als naslag. Trigger: een benodigde waarde die alleen in een groot jaarverslag staat.

- [x] Laag 2 in de PromptManager-runner beschikbaar; zie het [archief fase 1](aimm_implementation_report_phase1.md#gebruiksketen-31-oktober).
- [ ] Beperkt containerbeheer vanuit PromptManager (status, logs, starten/stoppen) later specificeren; nog geen beheervoorziening bouwen.
- [ ] Private HTTPS-ingang inrichten zodra AIMM vanaf een ander apparaat wordt gebruikt.
- [ ] Productie op de Mac Mini, zonder PromptManager (notitie Erwin, 16 november 2026; nog geen spec). Route: Docker Desktop of OrbStack, clone, `docker/setup-env.sh`, `scripts/deploy.sh` op de standaard-Engine, data via back-up van aimm-dev en herstel, Codex-login en Claude-token op de Mac; updates met `git pull` en `deploy.sh`. Nodig: arm64-images (de Codex CLI is nu vast `x86_64` in `docker/backend.Dockerfile`; de Claude CLI uit ai-providers idem), de private HTTPS-ingang hierboven, `AIMM_BACKUP_DIR` op macOS, en een proef met een verse clone als eerste bewijs van zelfstandigheid op een andere host. Trigger: Erwin besluit tot een productieomgeving.
- [ ] Zichtbaarheid van `efhsg/aimm` heroverwegen (AIMM is ook een werkproef): leveranciersdata alleen synthetisch in Git, geen persoonlijke dossiers, secret-scan, en de geschiedenis controleren vóór openbaar maken.
- [x] Ontwerp van het notitiescherm verbeteren: lijst, actieve notitie, knoppen, lange notities en werkbalk. [Spec](../.ai/features/.archive/f2-2-notities-ontwerp/spec.md). Gebouwd in run 125; acceptatie AKKOORD, op 12 november gereleased (merge `60c553e`, `artifacts/release-20261112T151050Z.log`). De lus sloeg het archiveren en het runspoor over, omdat de hoofdmap toen ongecommitte wijzigingen had; op 12 november met de hand gearchiveerd, met een kort [verslag](../.ai/features/.archive/f2-2-notities-ontwerp/implementation/report.md).
- [x] SEC-2026-02: eigenaar van het actuele Securities-contract is [ARCHITECTURE → Securities](../ARCHITECTURE.md#securities), met de details in de specs (besluit Erwin, 12 november). Codestandaard, implementatieplan en de statusregel van ARCHITECTURE verwijzen ernaar. Zie het [moduleverslag Securities](onderhoud/securities.md#herstelpakket).
- [ ] SEC-2026-03: bepaal welke "relevante wijzigingen" Securities volgens het [MVP](aimm_mvp.md) moet bewaren, en in welke fase. Niet in het MVP; opdracht 19 heeft het niet nodig (besluit Erwin, 24 november). Trigger: het eerste echte aandeel met een naam- of tickerwijziging.
- [ ] SEC-2026-04, -05 en -06: leg de tekstregels voor effectidentiteit vast in de README of verwerp ze: 1–200 tekens, stuurtekens ook bij hernoemen, hoofdletters voor ISIN, MIC en ticker. Trigger: de volgende wijziging aan de tekst- of normalisatieregels in `securities/api.py` (`_text`, `rename_security`, de normalisatie van ISIN, MIC en ticker); voor -06 uiterlijk vóór het eerste aandeel dat handmatig met een ticker in kleine letters wordt ingevoerd.
- [ ] SEC-2026-07: laat de OpenAPI-beschrijving van 409 bij het bevestigen van de rapportage-identiteit (`application/http.py`) de regel per effect noemen, zoals sinds run 126. Trigger: de volgende wijziging aan de route `/reporting-identity`, of samen met SEC-2026-02. Zie het [moduleverslag Securities](onderhoud/securities.md).
- [ ] EVI-2026-02: weiger een NUL-teken in de redenvelden van waarneming en keuze met 422 in plaats van 500. Trigger: de volgende wijziging aan de validatie in `evidence/api.py`. Zie het [moduleverslag Evidence](onderhoud/evidence.md).
- [ ] EVI-2026-03: bepaal of een vindplaats van een handmatige waarneming een broncitaat is, en pas techstack of waarneming daarop aan. Trigger: de specificatie van fase 5 (broncitaten) of een nieuwe extractorversie voor tekst of HTML.
- [ ] EVI-2026-04: werk de identifierregel in ARCHITECTURE.md (Evidence, rapportagebron) bij naar één per effect, zoals sinds run 126. Trigger: de volgende wijziging aan ARCHITECTURE.md.
- [ ] BAK-2026-02 en -03: laat techstack → PDF-tekstextractie en het chatontwerp naar de back-upsectie verwijzen; documenten gaan sinds F2.4 als kopie mee. Trigger: de volgende wijziging aan techstack of chatontwerp. Zie het [moduleverslag Backups](onderhoud/backups.md).
- [ ] EI-2026-01: laat een `documentId` in hoofdletters de verwijzing niet breken (weigeren of normaliseren), zodat label en lezer werken zoals de F2.2-spec vraagt. Trigger: de volgende wijziging aan `equity_intelligence/content.py` of `note-editor.tsx`. Zie het [moduleverslag Equity Intelligence](onderhoud/equity_intelligence.md).
- [ ] EI-2026-02: neem bij een strengere notitievalidator of een nieuw notitieschema een migratie van bestaande notities op, en laat lezen van een ongeldige notitie niet met 500 eindigen. Trigger: zo'n wijziging aan `content.py`, een hogere `NOTE_SCHEMA_VERSION` of de herbouw in F2.3.
- [ ] Een ontbrekende EODHD-identifier bij een bestaand aandeel in de browser invullen (formulier in Gegevens), zodat zo'n dossier niet blijft steken bij stap 1 van Inrichten ([redesign open vraag 5](opdrachten/redesign-ui.md#open-vragen), geval ASML). Trigger: het eerste aandeel dat Erwin wil inrichten zonder EODHD-identifier.
- [ ] Volledige ronde Equity Intelligence (evaluatie voorstel 8). Trigger: EI-2026-02 gaat af.
- [ ] Een notering toevoegen na het aanmaken van een aandeel (evaluatie voorstel 11, F6). Trigger: het eerste aandeel dat een notering mist.
- [ ] Zoeken over alle dossiers (evaluatie voorstel 11, F5). Trigger: het vijfde dossier.
- [x] Kwartaalperioden in de browser vastleggen; nu alleen via `aimm kalender vastleggen --soort kwartaal` (evaluatie voorstel 11, F4). Trigger: de eerste opdracht die kwartalen nodig heeft. Wordt gedekt door de [spec kwartalen-automatisch](../.ai/features/.archive/kwartalen-automatisch/spec.md) (kwartaalvoorstellen op het scherm Kalender).
- [ ] **Restpunten bugfix 18a** (review 2 van run 193, Midden): een documentvindplaats met een underscore wordt vertaald (`bruto_schuld_totaal.pdf p. 15` wordt "Bruto schuld inclusief leases.pdf p. 15"), en de koersas op Overzicht toont een negatief getal met een koppelteken (`axisText` in `dossier-market.tsx`). Trigger: een document met zo'n bestandsnaam als bron van een run, of een negatieve koers.
- [ ] **Technische schuld** (CQ-07, evaluatie voorstel 11): de bestaande frontend-parsers in `api-client.ts` gebruiken de gedeelde helpers (`pick`, `text`, `list`, `record`) nog niet. Nieuwe parsers, zoals die van opdracht 19, gebruiken ze wel; de oude blijven tot na de MVP (besluit Erwin, 24 november). Trigger: na de MVP, of een fout in een oude parser.
- [ ] Spreker per transcriptpassage vastleggen volgens [canonical-validatie §6](aimm_canonical_validatie.md#6-eis-voor-f24f28-brontype-en-spreker). Passages bestaan inmiddels, maar naam, functie en organisatie van de spreker ontbreken nog.
- [ ] Eenmalige posten en segmentcijfers (V*) uit de ESEF-toelichtingen halen. Underlying bedrijfsresultaat (V) komt sinds run 176 (merge `7d9ac34`) zonder LLM uit het segmenttekstblok, via het getagde bedrijfsresultaat en een somcontrole; alleen met Ahold onderbouwd. Uitgesteld in de [spec gewogen aantal aandelen](../.ai/features/.archive/esef-gewogen-aandelen/spec.md), keuze 1. Trigger: fase 5, of eerder als Erwin het besluit.
- [x] Bruto schuld zonder leases (V) generiek afleiden: ESEF tagt bij Ahold `LongtermBorrowings`, maar het kortlopende deel niet apart. Afgeleid uit EODHD-totaal min leaseverplichtingen uit één levering in run 172 (merge `fde259f`); alleen voor Ahold onderbouwd.
- [ ] Minderheidsbelangen (V) generiek afleiden, bijvoorbeeld eigen vermogen totaal min het deel van de aandeelhouders; Ahold tagt geen balanspost (het resultaat is 0). Trigger: idem.
- [ ] Kwartaalwaarden voor begrippen zonder EODHD-mapping (resultaat vóór belasting, leasebetalingen; beide V) blijven ontbreken na de [spec kwartalen-automatisch](../.ai/features/.archive/kwartalen-automatisch/spec.md). Trigger: na de release van die spec, bij de volgende telling van Ahold.
- [ ] Bruto schuld zonder leases uit ESEF: leningen, bankoverdrafts en overige kortlopende financiering (Notes 22, 23 en 26; canonieke validatie §3: 6.430/8.062 bij Ahold). Uit de [spec esef-toelichtingen](../.ai/features/.archive/esef-toelichtingen/spec.md) gehaald na R01 (te smalle definitie). Sinds run 172 komt de waarde uit EODHD. Trigger: de EODHD-afleiding wijkt bij een ander aandeel meer dan 0,5% af van de publicatie.
- [ ] Afschrijvingen zonder getagd concept (zoals Ahold) uit de toelichting of het jaarverslag halen via de documentroute met tabelherkenning, niet met tabelheuristiek in de ESEF-adapter (besluit Erwin na run 163). Trigger: de spec voor kwartaalberichten en toelichtingen als publieke bron.
- [ ] Documentcijfers vervolg: Meetbare acceptatie 7 en `verify-documentcijfers-live.sh` laten p. 6 en p. 30 toestaan voor underlying (run 164); kwartalen afleiden uit jaar-tot-datumcijfers; halfjaarperioden; `leasebetalingen` als som van leaseaflossing en leaserente; kwartaalberichten en jaarverslagen zelf laten zoeken (gericht webonderzoek, F5.7). Zodra een CLI een tool krijgt (webzoeken), in die zoek- of workerspec: de CLI's in een eigen worker-container zonder `AIMM_API_KEY` en databasebeheerrechten (chatontwerp §1 en §5); een expliciete lijst van toegestane Codex-features in plaats van uitgezette, want `unified_exec` blijft aan ondanks `--disable` en o.a. `browser_use_external`, `in_app_local_automation`, `worktrees` en `remote_plugin` staan niet in de lijst (controle 16 november, CLI 0.169.0); de korte melding van een geaccepteerd `error`-item bij de run vastleggen, zonder documenttekst (run 164 had er één). Trigger: de volgende spec op de documentroute.
- [ ] Leaseaflossingen (V*, alleen hoofdsom): Ahold splitst rente en hoofdsom niet in een openbare bron ([canonieke validatie §3](aimm_canonical_validatie.md), Leasehoofdsom). Trigger: een methode die de hoofdsom apart nodig heeft.
- [ ] Capex naar onderhoud en groei als aanname van de analist vastleggen; niet openbaar gepubliceerd. Het begrip `capex_onderhoud_groei` is met run 174 uit de catalogus gehaald. Trigger: opdracht 10 (opdracht 5 verschoof de gegevenslijst daarheen).
- [ ] Kwartalen van het lopende boekjaar en tussentijdse balansstanden opnieuw eisen als een methode ze nodig heeft; de [spec kwartalen-automatisch](../.ai/features/.archive/kwartalen-automatisch/spec.md) liet die eis vervallen. Trigger: opdracht 10 (de brug van kwartaalultimo naar peildatum uit opdracht 8).
- [ ] De marge van de jaarsom telt ook ESEF-nil-feiten zonder `decimals` mee (`esef_rounding`), waardoor de marge te klein kan worden en kwartalen onnodig `één bron` blijven; nooit te ruim. Open bevinding R5-F1 (middel) uit run 156. Trigger: een jaarsom die bij Ahold of een ander aandeel onterecht niet sluit.
- [x] `verify-f2.9-live.sh` telt afgeleide nullen ten onrechte onder "RESTEREND ontbrekend" (selecteert op lege `values` in plaats van status `ontbrekend`). Open bevinding R1-F1 (laag) uit run 158. Trigger: de spec verify-kern, die dit script toch ombouwt. Vervallen met de [spec verify-kern](../.ai/features/.archive/verify-kern/spec.md): het script telt geen ontbrekende waarden meer.
- [ ] Bevestiging → Nodig: Toon biedt ook boekjaren zonder verplichte combinaties (bij Ahold 2020) en meldt dan "Geen combinaties bij dit filter", wat leest als ontbrekende gegevens. Toon daar alleen boekjaren met een V-eis, of zeg dat dit boekjaar niet nodig is. Gemeld door Erwin op 19 november. Trigger: de volgende wijziging aan `security-confirmation.tsx`.
- [ ] Env-bestanden van wegwerpprojecten (`verify-lib.sh`, met `AIMM_API_KEY` en databasewachtwoorden) staan in `artifacts/`, wat `rules/security.md` uitsluit; `--acceptatie` gebruikt al een `mktemp`-bestand ([verslag](aimm_implementation_report.md#bugfix-live-proefdata-in-de-acceptatieomgeving-25-november-2026)). Trigger: de volgende wijziging aan `verify-lib.sh`.
- [ ] Begrippen met "Ahold" in de naam (zoals `vrije_kasstroom_ahold`) generiek benoemen, bijvoorbeeld "volgens de definitie van de onderneming". Trigger: opdracht 10, uiterlijk opdracht 13 (catalogus los van Ahold).

Productiedeployment valt buiten deze oplevering. Aanvullende infrastructuur wordt
pas toegevoegd wanneer een concrete behoefte dat rechtvaardigt.
