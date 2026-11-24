# Opdracht 18 — Analysescherm

**Doel:** Erwin ziet in het dossier van elk aandeel zijn opgeslagen analyses en varianten, met
dezelfde uitkomsten en definities als `aimm analyse toon`, zonder de CLI. Een variant toont
alleen de bedoelde invoerwijziging en haar effect.
**Vereiste kwaliteit:** scherm en CLI lezen één bron: dezelfde run geeft op beide dezelfde
ongeronde waarden, statussen en redenen. Lezen wijzigt geen run en doet geen webrequest.
**Sluit:** F6.1 ([plan van aanpak](../../../project/aimm_plan_van_aanpak.md#9-fase-6--beslissen-en-herbeoordelen)).
**Vereist:** opdracht 7 en 9 (runopslag, `toon`, omslagpunten).
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).
**Geraakt:** Analytics (adapter: runs per effect), Application (use-case, HTTP, CLI `toon`),
frontend (nieuw dossiertabblad). Rekenkern, Evidence en Securities niet.

## Resultaat

1. **Eén leesmodel.** Eén use-case levert voor een effect en een run: de run, de
   historische multiples (`analyse_multiples`) en bij een variant de ouderrun, de
   gewijzigde opgeloste invoer (`invoerverschillen`) en het effect op gewogen K(q), gewogen
   IRR en per scenario V0 en P[H] (oud, nieuw, verschil). `aimm analyse toon` gebruikt die
   use-case; zijn uitvoer blijft letterlijk gelijk, omdat verify-scripts erop steunen.
2. **Runs per effect.** De Analytics-adapter geeft de runs van één effect, nieuwste eerst.
   Een tweede use-case geeft die lijst met per run: tijdstip, peildatum van het snapshot, P0
   met koersdatum, gewogen K(q), gewogen IRR en de ouderrun.
3. **API**, naar het patroon van Snapshots: `GET /api/v1/securities/{security_id}/analyses`
   (lijst) en `GET …/analyses/{run_id}` (het leesmodel). Onbekend effect, onbekende run of
   een run van een ander effect geeft 404. Bedragen en verhoudingen volgen de bestaande
   Decimal-conventie van de API; statussen en redenen gaan ongewijzigd mee. Frontendtypen
   komen uit OpenAPI.
4. **Tabblad Analyse** in het dossier, na Snapshots, volgens de [UI-regels](../../../.claude/rules/ui.md):
   - lijst van analyses: tijdstip, peildatum, P0, K(q) en IRR; een variant noemt haar
     ouder. Zonder analyses een leeg blok dat zegt dat analyses via de CLI ontstaan;
   - één analyse: kop (peildatum, koersdatum en P0, H, N, q, kₑ, rekenversie); uitkomst
     (K(q), IRR, stressverlies bij P0 en bij K(q), gewogen omslagmultiple, omslag-kₑ,
     omgekeerde toets, P/FCFE-toets); per scenario V0, economische P[H], verkoop op H met
     verkoopaanname, K_s, IRR en omslagmultiple; openingswaarden en marktgegevens met
     herkomst (bron en vindplaats, of reden); bandbreedte EV/EBITDA en multiple bij P0;
   - bij een variant: gewijzigde invoer (pad, oud, nieuw, reden) en het effect;
   - een maat met een andere status dan bruikbaar toont status en reden, nooit nul of leeg;
   - het adres wijst de gekozen analyse aan, zodat scherm en CLI dezelfde run noemen;
   - het scherm rekent niets: verschillen en afronding van weergave komen uit de API of uit
     de bestaande formatteerfuncties.
5. **Woordenlijst** in `ui.md`: *analyse* (een opgeslagen run) en *variant* (een analyse
   afgeleid van een andere, met gewijzigde invoer en reden).
6. **Live-proef** `scripts/verify-ahold-keten-live.sh`: na de bestaande stappen haalt het
   script het leesmodel van de run en van de margevariant via de API en vergelijkt het met
   `toon` van dezelfde run (zie Meetbare acceptatie 3). Met `--keep` blijft het
   wegwerpproject staan (`keep_project`), zoals bij de andere live-scripts.
7. **Kerntests** voor Meetbare acceptatie 1 en 2.
8. **Verslag** in `implementation/report.md`: uitkomst van de proeven en de screenshots.

## Buiten deze opdracht

Analyses of varianten maken vanuit het scherm (blijft CLI, door een agent); beslissing en
herbeoordeling (opdracht 19); grafieken, dashboard en export; twee willekeurige runs
vergelijken (alleen variant tegen ouder).

## Meetbare acceptatie

1. Integratietest op een synthetisch snapshot met een run en een variant met één gewijzigd
   veld: het leesmodel via de API heeft voor run en variant dezelfde ongeronde waarden,
   statussen en redenen als de use-case die `toon` gebruikt (K(q), IRR, stressverliezen,
   omslagpunten, per scenario V0, P[H], verkoop op H, K_s en IRR), en precies één gewijzigd
   invoerpad met oud, nieuw en reden. Faalgeval: een run van een ander effect en een
   onbekende run geven 404; een effect zonder runs geeft een lege lijst.
2. Na het lezen van lijst en leesmodel is de rij in `runs` byte-gelijk en is er geen
   verbinding buiten PostgreSQL geopend (de bestaande netwerkblokkade van de integratietests).
3. `sh scripts/verify-ahold-keten-live.sh` eindigt met exit 0. Voor de run en de margevariant
   zijn K(q), gewogen IRR, stressverlies bij P0 en de gewijzigde invoerpaden via de API exact
   gelijk aan de ongeronde waarden in `toon` van dezelfde run (vindplaats: het log van het
   script). De runtelling blijft acht.
4. `sh scripts/check.sh` slaagt, met de frontendtypen uit OpenAPI.

## Beoordeelbare acceptatie

- Erwin kan bij een analyse zonder CLI zeggen of 10% bij P0 haalbaar is: K(q) naast P0, de
  IRR, het stressverlies en de omslagmultiple.
- Bij een variant ziet hij welke aanname wijzigde, waarom, en wat dat deed met K(q) en IRR.
- Het tabblad volgt `ui.md`: 375 en 1280 px, licht en donker, geen UUID, ISO-tijd of Engelse
  status in de gewone weergave; cijfers rechts in mono; tabellen in een `table-box`.

## Beschermde invarianten

- Runs blijven onveranderlijk; geen route schrijft of verwijdert een run.
- Rekenkern, `CALCULATION_VERSION` en `CONTRACTVERSIE` ongewijzigd; de rekenkern kent geen
  database, FastAPI of netwerk.
- De uitvoer van `aimm analyse toon` blijft letterlijk gelijk.
- Queries op `analytics.runs` alleen in de Analytics-adapter; geen tabel van een andere module.
- Geen lees- of analysepad doet een webrequest.

## Acceptatietest eigenaar

1. De agent draait `sh scripts/verify-ahold-keten-live.sh --keep` op de branchcode, met de
   sleutels uit de `.env` van de worktree. Verwacht: exit 0, `VERIFICATIE GESLAAGD` en een
   bewaard project.
2. Open de web van het bewaarde project (`AIMM_HOSTNAME` en `AIMM_WEB_PORT` uit zijn
   env-bestand), ontgrendel met zijn `AIMM_API_KEY` en open het dossier Ahold Delhaize,
   tabblad Analyse. Open de run en de margevariant. Verwacht: K(q), IRR en stressverlies zijn
   de waarden uit `toon` in het log, afgerond voor weergave; de variant toont alleen de
   gewijzigde EBIT-marge van de basis, met reden en effect.
3. Maak screenshots van lijst en variant op 1280 en 375 px, licht en donker, en meet op 375 px
   `scrollWidth` tegen `innerWidth`. Verwacht: geen overloop.
4. Ruim op met `sh scripts/verify-cleanup.sh --apply --max-age 0`.
