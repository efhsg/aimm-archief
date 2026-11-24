# Opdracht 19 — Beslissen en herbeoordelen

**Doel:** Erwin ziet bij een analyse de aanbeveling van een agent en legt daar zijn eigen
beslissing met reden naast. Een herbeoordeling is een nieuwe run naast de oude, met een nieuwe
aanbeveling en de verschillen in feiten, aannames en uitkomst.
**Vereiste kwaliteit:** aanbeveling en beslissing zijn afzonderlijk herkenbaar, hangen
onveranderlijk aan één run van hetzelfde effect en overleven een herstel van de database.
Niets overschrijft een eerdere aanbeveling of beslissing; een nieuwe komt ernaast. Een
geblokkeerde koopcase wordt nooit KOPEN (MVP A.10 en §8.7).
**Sluit:** F6.2 ([plan van aanpak](../../../project/aimm_plan_van_aanpak.md#9-fase-6--beslissen-en-herbeoordelen));
met de herstelproef ook het deel "besluiten" van F6.5.
**Vereist:** opdracht 18 (analysescherm) en bugfix 18a.
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).
**Geraakt:** Equity Intelligence (twee tabellen, adapter, api), Application (use-cases, HTTP,
CLI, dossierverwijdering), frontend (tabblad Analyse), `verify-backup.sh` en
`verify-ahold-keten-live.sh`. Rekenkern, Analytics-opslag, Evidence en Securities niet.

## Resultaat

1. **Aanbeveling** (MVP §2 "Volledige analyse", A.10): per run een of meer, door een agent
   geschreven met `aimm aanbeveling vastleggen <run>` en één JSON-object op stdin: `uitkomst`
   (KOPEN, HOUDEN, AFBOUWEN, VERKOPEN of ONVOLDOENDE BASIS), `these`, één tot drie
   `dragende_aannames`, `tegenbewijs`, `auteur` (model of naam) en optioneel `herbeoordeelt`
   (Resultaat 5). Elke tekst is niet leeg, zonder stuurtekens en hooguit 2.000 tekens.
   **KOPEN** kan alleen bij "q gehaald" van die run, zoals de lijst van opdracht 18 het
   bepaalt; anders weigert de CLI met de status. De hulptekst van de opdracht noemt de
   schrijfeisen voor de agent: de these in hooguit drie zinnen; dragende aannames met hun
   getallen uit de run; tegenbewijs dat aanwezig bewijs tegen de these bespreekt en zegt wat
   haar ontkracht; ONVOLDOENDE BASIS bij een beslissend informatiegat (A.10). De CLI meldt
   het ID; een ongeldige invoer of een onbekende run geeft exit 1 met de reden.
2. **Beslissing:** per run een of meer, door Erwin op het scherm: `keuze` (KOPEN, NIET KOPEN,
   HOUDEN, AFBOUWEN of VERKOPEN) en `reden` (zelfde tekstregel), met de ID van de aanbeveling
   van die run die hij zag, of zonder als de run er geen heeft. Erwins keuze heeft geen
   blokkade.
3. **Opslag** in twee tabellen van `equity_intelligence`: effect, run, tijdstip, de velden
   hierboven en bij een beslissing de aanbeveling. `aimm_app` krijgt alleen `SELECT` en
   `INSERT`. De run is een uitgestelde verwijzende sleutel naar `analytics.runs`, zoals 0025
   naar `securities.securities` verwijst; aanbeveling en `herbeoordeelt` verwijzen binnen het
   schema. Een schrijfactie die overlapt met dossierverwijdering faalt daardoor in plaats van
   een wees achter te laten. Dossierverwijdering wist beide via
   `equity_intelligence.delete_dossier`, volgens het patroon van `analytics.delete_dossier`.
   Application controleert vóór het schrijven via publieke contracten dat de run bij het effect
   hoort en dat een verwezen aanbeveling bij de juiste run hoort.
4. **API**, met de toegang van de analyseroutes:
   `POST /api/v1/securities/{id}/analyses/{run_id}/decisions`; lijst en detail van opdracht 18
   geven per run de aanbevelingen en beslissingen, nieuwste eerst, en per beslissing haar eigen
   aanbeveling. Zonder ontgrendeling 401; onbekend effect, onbekende run, een run van een ander
   effect of een aanbeveling van een andere run 404; ongeldige tekst of keuze 422.
5. **Herbeoordelen** maakt een run met het bestaande `aimm analyse variant <run>`, met of zonder
   nieuw `--snapshot`, en legt daar een aanbeveling vast met `herbeoordeelt` = een aanbeveling
   van de ouderrun. Lijst en detail noemen zo'n run "herbeoordeling van nr. X"; de vergelijking
   van opdracht 18 toont de gewijzigde feiten, aannames met reden, en de uitkomst.
6. **Tabblad Analyse** volgens [ui.md](../../../.claude/rules/ui.md): in het detail een blok
   Aanbeveling en een blok Beslissing. Elke beslissing toont de uitkomst en het tijdstip van
   haar eigen aanbeveling. Het formulier legt een beslissing vast bij de nieuwste aanbeveling.
   Oudere aanbevelingen en beslissingen staan eronder. De lijst toont per run de nieuwste
   aanbeveling en de nieuwste beslissing met de uitkomst waarop die berustte. Nieuwe parsers
   gebruiken de gedeelde helpers. `ui.md` krijgt *aanbeveling*, *beslissing* en
   *herbeoordeling* in de woordenlijst.
7. **`verify-backup.sh`:** bij de bestaande run een aanbeveling (CLI) en een beslissing (API)
   die ernaar verwijst. Vóór herstel stelt het script vast dat beide weg zijn; na herstel
   controleert het via de analyseroute inhoud, ID's, de run en de koppeling van beslissing naar
   aanbeveling.
8. **`verify-ahold-keten-live.sh --keep`:** legt proefdata vast, met teksten die zeggen dat het
   een proef is: bij de Ahold-ouderrun een aanbeveling HOUDEN en een afwijkende beslissing NIET
   KOPEN; bij de Ahold-margevariant (gewijzigde aanname) en de USD-koersvariant (nieuw snapshot)
   een herbeoordeling van de aanbeveling van hun ouder, die daarvoor een aanbeveling krijgt. Het
   meldt de ID's bij de bestaande run-ID's.
9. **Kerntests** voor Meetbare acceptatie 1–3.

## Buiten deze opdracht

Een aanbeveling vanaf het scherm of door de rekenkern afgeleid; een beslissing wijzigen of
verwijderen; events zoals `DecisionRecorded`; forecastevaluatie; notities als analysebron;
`$aandeel`; `aimm analyse toon` uitbreiden.

## Meetbare acceptatie

1. Integratietest: aanbeveling A en een beslissing die ernaar verwijst staan via de API bij de
   run, nieuwste eerst. Daarna komt aanbeveling B ernaast; A en de beslissing blijven
   byte-gelijk en de beslissing verwijst nog naar A. Een herbeoordeling van A bij een variant
   staat als zodanig in lijst en detail. Faalgevallen: zonder toegang 401; de run van B onder
   effect A, een aanbeveling van een andere run en `herbeoordeelt` van een niet-ouderrun 404 of
   exit 1; een lege reden, een vierde dragende aanname en een onbekende keuze 422 of exit 1.
2. KOPEN bij de geblokkeerde K(q) door "Kredietvoorwaarden ontbreken" (opdracht 18) en bij "q
   niet gehaald" geeft exit 1; HOUDEN en ONVOLDOENDE BASIS bij diezelfde run slagen.
3. `UPDATE` en `DELETE` als `aimm_app` op beide tabellen worden geweigerd. Dossierverwijdering
   wist ze in dezelfde transactie. Een aanbeveling die via Application wordt geschreven terwijl
   een tweede verbinding het dossier verwijdert en eerst commit, faalt en laat geen rij achter.
4. `sh scripts/verify-backup.sh` en `sh scripts/verify-ahold-keten-live.sh` eindigen met exit 0.
5. `aimm analyse toon` blijft byte-gelijk; `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

- Erwin ziet bij een run zonder CLI wat de agent aanbeval en waarom, en wat hij zelf besloot en
  op welke aanbeveling; een afwijking tussen die twee valt op.
- Bij een herbeoordeling ziet hij welke feiten of aannames veranderden, waarom, en wat dat deed.

## Beschermde invarianten

- Runs, rekenkern, `CALCULATION_VERSION`, `CONTRACTVERSIE` en `toon` ongewijzigd.
- Queries op de nieuwe tabellen alleen in de adapter van Equity Intelligence; geen tabel van een
  andere module. Geen pad doet een webrequest.

## Acceptatietest eigenaar

1. De agent draait `sh scripts/verify-backup.sh` en `sh scripts/verify-ahold-keten-live.sh
   --keep` op de branchcode. Verwacht: beide exit 0 en de gemelde dossier-URL's en ID's.
2. Erwin opent het Ahold-dossier, tabblad Analyse, de ouderrun: aanbeveling HOUDEN en beslissing
   NIET KOPEN staan apart, elk met tekst en tijdstip, en de beslissing noemt HOUDEN als basis.
3. Hij opent de margevariant en in het USD-dossier de USD-koersvariant: beide heten
   "herbeoordeling van nr. 1", met de gewijzigde EBIT-marge en reden, respectievelijk de
   gewijzigde P0, het effect en een eigen aanbeveling.
4. Ruim op met het gemelde commando.
