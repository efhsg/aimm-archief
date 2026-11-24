# Opdracht 18 — Analysescherm

**Doel:** Erwin ziet in het dossier van elk aandeel zijn opgeslagen analyses en varianten, met
dezelfde uitkomsten en definities als `aimm analyse toon`, zonder de CLI. Een variant toont
alleen de bedoelde invoerwijziging en haar effect.
**Vereiste kwaliteit:** scherm en CLI lezen één projectie: dezelfde run geeft op beide dezelfde
ongeronde waarden, statussen en redenen, ook voor oudere reken- en contractversies. Lezen
wijzigt geen run en doet geen webrequest.
**Sluit:** F6.1 ([plan van aanpak](../../../project/aimm_plan_van_aanpak.md#9-fase-6--beslissen-en-herbeoordelen)).
**Vereist:** opdracht 7 en 9 (runopslag, `toon`, omslagpunten).
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).
**Geraakt:** Analytics (adapter: runs per effect), Application (use-case, HTTP, CLI `toon`),
frontend (nieuw dossiertabblad), twee verify-scripts. Rekenkern, Evidence en Securities niet.
**Specreview:** ronde 1 (AS-01 tot en met AS-09) verwerkt.

## Resultaat

1. **Eén projectie.** Eén use-case levert voor een effect en een run wat `toon` nu toont: de
   kop, P0 en de openingswaarden met opgeslagen herkomst, de gewogen uitkomst, de scenario's,
   de historische multiples (`analyse_multiples`) en bij een variant de ouderrun, de
   gewijzigde opgeloste invoer (`invoerverschillen`, met herkomst of reden per zijde) en het
   effect (oud, nieuw, verschil per maat en scenariorol). Zij volgt `toon` ook waar die
   conditioneel is: een veld dat een oudere versie niet heeft, heet "niet in deze versie"
   en krijgt geen status of waarde; een K(q) of K_s met een status anders dan bruikbaar
   draagt geen waarde, en een effect met zo'n zijde geen numeriek verschil. `aimm analyse
   toon` rendert die projectie; zijn uitvoer blijft letterlijk gelijk.
2. **Runs per effect.** De Analytics-adapter geeft de runs van één effect, nieuwste eerst; een
   tweede use-case maakt daar een lijst van met per run tijdstip, peildatum, P0 met
   koersdatum, q, gewogen K(q) en IRR (volgens punt 1) en de ouderrun.
3. **API**, met de toegang en het patroon van de Snapshots-router:
   `GET /api/v1/securities/{security_id}/analyses` en `GET …/analyses/{run_id}`. Zonder
   ontgrendeling 401; onbekend effect, onbekende run of een run van een ander effect 404.
   Decimal-waarden zonder precisieverlies, volgens de bestaande conventie van de API;
   frontendtypen uit OpenAPI.
4. **Tabblad Analyse** in het dossier, na Snapshots, volgens de [UI-regels](../../../.claude/rules/ui.md):
   - lijst: tijdstip, peildatum, P0, q, K(q) en IRR; een variant noemt haar ouder; zonder
     analyses een leeg blok dat zegt dat analyses via de CLI ontstaan;
   - één analyse: alles uit punt 1, met q en rekenversie in de kop; een maat met een andere
     status dan bruikbaar toont status en reden, nooit nul of leeg;
   - het adres wijst de gekozen analyse aan; herladen en Terug tonen dezelfde analyse; een
     onbekende run houdt het tabblad open met een melding;
   - het scherm rekent niets; afronding alleen met de bestaande formatteerfuncties.
5. **Woordenlijst** in `ui.md`: *analyse* (een opgeslagen run) en *variant* (een analyse
   afgeleid van een andere, met gewijzigde invoer en reden).
6. **Live-proef** `scripts/verify-ahold-keten-live.sh`: na de bestaande stappen vergelijkt het
   script de API met `toon` (Meetbare acceptatie 4). Met `--keep` start het daarna `web`,
   controleert dat het dossier geserveerd wordt, meldt dossier-URL en env-bestand en bewaart
   het project, zoals `verify-rapporten-zoeken-nazorg-live.sh`.
7. **Opruimen per project:** `scripts/verify-cleanup.sh --apply --project <naam>` verwijdert
   alleen dat bewaarde project met `remove_project`; zonder `--project` blijft het gedrag gelijk.
8. **Kerntests** voor Meetbare acceptatie 1–3.
9. **Verslag** in `implementation/report.md`: proeven, de `toon`-diff en de screenshots.

## Buiten deze opdracht

Analyses of varianten maken vanuit het scherm (blijft CLI, door een agent); beslissing en
herbeoordeling (opdracht 19); grafieken, dashboard en export; twee willekeurige runs
vergelijken (alleen variant tegen ouder).

## Meetbare acceptatie

1. Integratietest met effect A (een run en een variant met één gewijzigd veld), effect B (één
   run) en effect C (geen runs): voor run en variant van A geeft de API exact de projectie van
   punt 1, met precies één gewijzigd invoerpad met oud, nieuw en herkomst of reden. De lijst
   van A bevat alleen de runs van A, nieuwste eerst; die van C is leeg. Faalgevallen: beide
   routes zonder toegang 401; onbekend effect, onbekende run en de run van B onder A 404.
2. De bestaande gevallen voor een oudere versie (`test_vorige_runversies_blijven_ongewijzigd`)
   en een geblokkeerde koopgrens ("Kredietvoorwaarden ontbreken") geven via de API: de
   ontbrekende velden als "niet in deze versie", en bij de geblokkeerde K(q) status en reden
   zonder waarde en in het variant-effect geen verschil.
3. Na het lezen van lijst en detail is de rij in `runs` byte-gelijk en is geen verbinding
   buiten PostgreSQL geopend (de bestaande netwerkblokkade).
4. `sh scripts/verify-ahold-keten-live.sh` eindigt met exit 0 en de runtelling blijft acht.
   Voor de run en de margevariant zijn via de API exact gelijk aan `toon` van dezelfde run
   (vindplaats: het log van het script): K(q), IRR en stressverlies; per scenario V0, P[H],
   verkoop op H en K_s; bandbreedte EV/EBITDA en multiple bij P0; de gewijzigde paden met oud,
   nieuw en reden; en het effect met oud, nieuw en ongerond verschil.
5. `toon` van dezelfde opgeslagen synthetische run is op `main` en op de branch byte-gelijk
   (lege diff in het verslag); de bestaande `toon`-controles blijven slagen.
6. `sh scripts/check.sh` slaagt, met de frontendtypen uit OpenAPI.

## Beoordeelbare acceptatie

- Erwin kan bij een analyse zonder CLI zeggen of de opgeslagen norm q bij P0 haalbaar is:
  K(q) naast P0, de IRR, het stressverlies en de omslagmultiple. Bij Ahold is q 10%.
- Bij een variant ziet hij welke aanname wijzigde, waarom, en wat dat deed met K(q) en IRR.
- Het tabblad volgt `ui.md`: 375 en 1280 px, licht en donker, geen UUID, ISO-tijd of Engelse
  status in de gewone weergave; cijfers rechts in mono; tabellen in een `table-box`.

## Beschermde invarianten

- Runs blijven onveranderlijk; geen route schrijft of verwijdert een run.
- Rekenkern, `CALCULATION_VERSION` en `CONTRACTVERSIE` ongewijzigd.
- De uitvoer van `aimm analyse toon` blijft letterlijk gelijk.
- Queries op `analytics.runs` alleen in de Analytics-adapter; geen tabel van een andere module.
- Geen lees- of analysepad doet een webrequest.

## Acceptatietest eigenaar

1. De agent draait `sh scripts/verify-ahold-keten-live.sh --keep` op de branchcode, met de
   sleutels uit de `.env` van de worktree. Verwacht: exit 0, `VERIFICATIE GESLAAGD`, een
   gemelde dossier-URL en een bewaard project.
2. Open die URL, ontgrendel met de `AIMM_API_KEY` uit het gemelde env-bestand en open tabblad
   Analyse. Open de run en de margevariant. Verwacht: q 10%; K(q), IRR en stressverlies zijn
   de waarden uit `toon` in het log, afgerond voor weergave; de variant toont alleen de
   gewijzigde EBIT-marge van de basis (één aanname, meerdere jaarpaden), met reden en effect.
3. Herlaad de variant en ga Terug. Verwacht: eerst dezelfde variant, daarna de run.
4. Maak screenshots van lijst en variant op 1280 en 375 px, licht en donker, en meet op 375 px
   `scrollWidth` tegen `innerWidth`. Verwacht: geen overloop.
5. Ruim op met `sh scripts/verify-cleanup.sh --apply --project <naam>`. Verwacht: alleen dit
   project en zijn env-bestand zijn weg.
