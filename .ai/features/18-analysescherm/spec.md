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

## Resultaat

1. **Eén projectie.** Eén use-case levert voor een effect en een run wat `toon` nu toont: de
   kop, P0 en de openingswaarden met opgeslagen herkomst, de gewogen uitkomst, de scenario's,
   de historische multiples (`analyse_multiples`) en bij een variant de ouderrun, de
   gewijzigde opgeloste invoer (`invoerverschillen`, per zijde met alle opgeslagen herkomst en
   redenen) en het effect (oud, nieuw, verschil per maat en scenariorol). Een ontbrekend veld uit
   een oudere versie heet "niet in deze versie" en krijgt geen status of waarde. K(q) en K_s
   dragen alleen bij status bruikbaar een waarde. Het effectverschil bestaat alleen bij twee
   getallen en is nieuw min oud in de bestaande Decimal-context van `toon`. `toon` rendert
   deze projectie. Voor het scherm levert zij ook de opgeslagen scenariogewichten en `vaste_invoer`.
2. **Runs per effect.** De Analytics-adapter geeft de runs van één effect, nieuwste eerst; een
   tweede use-case maakt de lijst met volgnummer binnen het effect (oudste 1), tijdstip,
   snapshotpeildatum, P0 met koersdatum, q, verkoopmethode, gewogen K(q) en IRR volgens punt 1,
   en bij een variant het nummer van de ouder en de gewijzigde aannames (scenario en aanname,
   zonder jaar).
   Voor q bij P0 vergelijkt zij bruikbare K(q) vóór weergaveafronding (ja bij ≥ P0, nee daaronder)
   en geeft anders de status. De schermlijst toont deze velden met de koersdatum alleen in het
   detail. Lijst en detail noemen de soort verkoopaanname als alle scenario's die delen, anders
   "gemengd". Neem de eventuele valuta uit de opgeslagen P0-bron op in de lijstprojectie. Toon
   koers- en modelbedragen in lijst en detail met die valuta per run, zonder valutalabel als zij ontbreekt.
3. **API**, met de toegang en het patroon van de Snapshots-router:
   `GET /api/v1/securities/{security_id}/analyses` en `GET …/analyses/{run_id}`. Zonder
   ontgrendeling 401; onbekend effect, onbekende run of een run van een ander effect 404.
   Decimal-waarden zonder precisieverlies, volgens de bestaande conventie van de API;
   frontendtypen uit OpenAPI.
4. **Tabblad Analyse** in het dossier, na Snapshots, volgens de [UI-regels](../../../.claude/rules/ui.md)
   en het [ontwerp](design.md). Deze spec gaat voor bij verschil en is de enige norm voor de
   toestanden van oudere, geblokkeerde en conditionele maten.
   - Toon alles uit punt 1. De opgeslagen verkoopaanname staat bij de verkoopprijs op H van
     elk scenario en vervangt de algemene verkoopuitleg uit het ontwerp. Label omslagmultiples met
     hun maat (EV/EBITDA of P/FCFE). Voor de gewogen multiple geldt de bestaande berekening buiten
     het stresspad, met alleen status en reden uit `toon` bij gemengde multiplematen. Zet de
     EV/EBITDA bij P0 en de historische bandbreedte bij de EV/EBITDA-omslagmultiple.
   - Beschrijf in zinnen welke uniforme jaarlijkse omzetgroei in Basis V0 binnen de
     modeltolerantie gelijk maakt aan P0. Noem de vaste aannames uit de opgeslagen `vaste_invoer`
     en het zoekinterval. Toon de oplossing met terugrekening of de reden uit `toon`.
   - Licht het effectverschil toe als nieuw min oud volgens `toon`. Vat alleen scenariomaten
     met gelijke waarden, statussen en redenen én een aanwezig verschil van exact 0 samen
     als "ongewijzigd, verschil 0".
   - weergave: een invoerpad staat als "scenario · aanname · jaar" met Nederlandse namen via
     `conceptName`, herkomst als "bron · datum · vindplaats". Toon per zijde de gegevens uit punt 1,
     met een melding als herkomst en reden allebei ontbreken. Een maat met een andere status dan
     bruikbaar toont status en reden en behoudt haar eventuele getal uit `toon`, ook bij
     "conditioneel". Toon redenen letterlijk zoals in `toon`, als uitgelezen tekst.
     Voor K(q) en K_s geldt punt 1;
   - het adres is `#analyse/<run-id>`; `partOf` herkent het onderdeel vóór de slash. Herladen
     behoudt de selectie, Terug herstelt de selectie uit het vorige adres. Een onbekende run
     houdt het tabblad open met een melding;
   - het scherm rekent niets; weergaveafronding alleen met de formatteerfuncties uit `ui.tsx`,
     aangevuld met `formatPercent` en `formatMultiple`, die alleen schalen voor weergave. Een
     verschil tussen twee percentages staat in procentpunt ("−4,28 pp").
5. **`ui.md`**: in de woordenlijst *analyse* (een opgeslagen run) en *variant* (een analyse
   afgeleid van een andere, met gewijzigde invoer en reden); in de badgetabel `badge-ok` voor
   q gehaald, `badge-warn` voor q niet gehaald, conditioneel en geen oplossing in het
   interval, `badge-neutral` voor niet van toepassing ("niet in deze versie" is gewone
   tekst); Analyse bij de begripsnamen; de twee nieuwe formatteerfuncties.
6. **Live-proef** `scripts/verify-ahold-keten-live.sh`: na de bestaande stappen vergelijkt het
   script de API met `toon` (Meetbare acceptatie 4). Met `--keep` maakt het daarna in hetzelfde
   wegwerpproject een tweede dossier met USD-notering en daarin de proefruns voor
   eigenaarstest 4:
   - een run uit `backend/tests/fixtures/analytics-aannamebestand.json` met openingscash 25,
     buffers [25, 30, 30, 30] en cashcorrectie 35 in jaar 1 per scenario;
   - een variant met de kredietlacune uit Meetbare acceptatie 2 en een variant met
     openingsbuffer 30 per scenario en reden (tekort 5, herstel in jaar 1 volgens
     `test_tekort_op_opening_blijft_blokkeren_na_herstel`);
   - na het lokaal laden van de slotkoers uit de `FakeEodhd`-fixture van Meetbare acceptatie 1
     een nieuw snapshot en een variant met P0 als verwijzing naar die slotkoers, met reden;
   - als laatste de ouderrun op versie 2/2.0, met dezelfde simulatie als
     `test_vorige_runversies_blijven_ongewijzigd`. Dit raakt alleen die proefrun.

   Daarna start het `web`, controleert dat het dossier geserveerd wordt en bewaart het project,
   zoals `verify-rapporten-zoeken-nazorg-live.sh`. Het meldt beide dossier-URL's, de run-ID's
   van de proefruns, het env-bestand en als enige opruiminstructie het commando uit punt 7 met
   de projectnaam ingevuld.
7. **Opruimen per project:** `scripts/verify-cleanup.sh --apply --project <naam>` ruimt het
   genoemde wegwerpproject direct op met `remove_project`, alleen als het afgesloten log de
   `BEWAARD`-melding van `--keep` voor die naam bevat en het logslot vrij is. Ook bij `--project`
   gelden het bestaande naampatroon voor wegwerpprojecten en de weigering van de werkinstantie.
   Na volledige verwijdering verdwijnt het env-bestand. Zonder `--project` gelden de bestaande
   selectie en leeftijdsgrens.
8. **Kerntests** voor Meetbare acceptatie 1–3.
9. **Verslag** in `implementation/report.md`: proeven, de `toon`-diff en de screenshots.

## Buiten deze opdracht

Analyses of varianten maken vanuit het scherm (blijft CLI, door een agent); beslissing en
herbeoordeling (opdracht 19); grafieken, dashboard en export; twee willekeurige runs
vergelijken (alleen variant tegen ouder).

## Meetbare acceptatie

1. Integratietest met effect A (een run en een variant met één gewijzigd veld), effect B (één
   run) en effect C (geen runs): voor run en variant van A geeft de API exact de projectie van
   punt 1. Bij de bestaande EBIT-margevariant geeft zij precies één gewijzigd invoerpad met
   oud alleen de waarde en nieuw de waarde en reden. De lijst van A geeft uitsluitend zijn
   runs, nieuwste eerst, met de exacte samenvattingen uit punt 2. C geeft een lege lijst.
   Toets een bruikbare K(q) exact gelijk aan P0 en een net lagere K(q) met dezelfde prijs op centen.
   Verwacht respectievelijk "q gehaald" en "q niet gehaald".
   Controleer in `test_snapshotkeuze_en_ontbrekende_verwijzingen` ook de lijstsamenvatting met
   snapshotpeildatum 2026-11-03 en koersdatum 2026-11-02. Faalgevallen: beide routes zonder
   toegang 401; onbekend effect, onbekende run en de run van B onder A 404. Hergebruik voor de
   projectie het gemengde geval uit `test_gewogen_omslagmultiple_zonder_passende_maat`. Verwacht
   gewogen "niet van toepassing" met reden "Gemengde maten voor multipleverkoop.", zonder multiplemaat.
2. Toets via de API de ontbrekende velden uit `test_vorige_runversies_blijven_ongewijzigd` en
   de geblokkeerde K(q) door "Kredietvoorwaarden ontbreken" aan Resultaat 1 en 4. Bij die K(q)
   ontbreekt ook het verschil in het variant-effect.
3. Na het lezen van lijst en detail is de rij in `runs` byte-gelijk en is geen verbinding
   buiten PostgreSQL geopend (de bestaande netwerkblokkade).
4. `sh scripts/verify-ahold-keten-live.sh` eindigt met exit 0 en de runtelling blijft acht.
   Voor de run en de margevariant zijn via de API exact gelijk aan `toon` van dezelfde run
   (vindplaats: het log van het script): K(q), IRR en stressverlies; per scenario V0, P[H],
   verkoop op H en K_s; bandbreedte EV/EBITDA en multiple bij P0; de invoerverschillen uit punt 1;
   en het effect met oud, nieuw en het exacte verschil uit `toon` vóór weergaveafronding.
5. `toon` is op `main` en de branch byte voor byte gelijk voor dezelfde opgeslagen synthetische
   ouderrun en haar variant (een lege diff per run in het verslag). De bestaande `toon`-controles
   blijven slagen.
6. `sh scripts/check.sh` slaagt, met de frontendtypen uit OpenAPI.

## Beoordeelbare acceptatie

- Erwin kan bij een analyse zonder CLI zeggen of de opgeslagen norm q bij P0 haalbaar is:
  K(q) naast P0, de IRR, het stressverlies en de omslagmultiple. Bij Ahold is q 10%.
- Bij een variant ziet hij welke aanname wijzigde, waarom, en wat dat deed met K(q) en IRR.

## Beschermde invarianten

- Runs blijven onveranderlijk. De analyseroutes lezen alleen. De bestaande dossierverwijdering
  wist de bijbehorende runs in dezelfde transactie.
- Rekenkern, `CALCULATION_VERSION` en `CONTRACTVERSIE` ongewijzigd.
- De uitvoer van `aimm analyse toon` blijft letterlijk gelijk.
- Queries op `analytics.runs` alleen in de Analytics-adapter; geen tabel van een andere module.
- Geen lees- of analysepad doet een webrequest.

## Acceptatietest eigenaar

1. De agent draait `sh scripts/verify-ahold-keten-live.sh --keep` op de branchcode, met de
   sleutels uit de `.env` van de worktree. Verwacht: exit 0, `VERIFICATIE GESLAAGD`, de
   gemelde dossier-URL's en run-ID's en een bewaard project.
2. Open de URL in een browser op de host van de Docker-daemon. Ontgrendel met de `AIMM_API_KEY`
   uit het gemelde env-bestand. Vergelijk de lijst voor ouderrun en margevariant met de API-lijst
   volgens Resultaat 2. Open beide in die volgorde. Vergelijk gewichten met de API, vaste aannames
   met de opgeslagen `vaste_invoer` en de overige onderdelen uit Resultaat 1 met `toon` in het log
   op weergaveprecisie, inclusief omgekeerde toets en eventuele statusreden. Verwacht q 10% en bij
   de variant alleen de gewijzigde EBIT-marge van Basis (één aanname, meerdere jaarpaden), met
   reden en effect. Controleer V0 van Negatief in "ongewijzigd" (exact 0) en het minteken van het
   verschil in K(q) tegen de verschillen in het log.
3. Herlaad de variant en ga Terug. Verwacht eerst dezelfde variant, daarna de ouderrun. Open
   vervolgens de EV/EBITDA-variant van 6,36× uit dezelfde proef en vergelijk de numerieke
   omslagmultiples met haar `toon`-uitvoer, met dezelfde afronding. Verwacht in de lijst bij
   deze variant "q niet gehaald" en bij de ouderrun "q gehaald". Open ook de P/FCFE-run uit die
   proef. Verwacht 17,24× gewogen op weergaveprecisie volgens het
   [verslag van opdracht 9](../.archive/09-verkoop-omslag/implementation/report.md#regressie-en-varianten-uit-toon),
   met P/FCFE als maat bij de gewogen en de scenario-omslagmultiples. Controleer in de stressvariant
   uit dat verslag bij Negatief de aanname 5,54× EV/EBITDA bij de verkoopprijs 17,35 op weergaveprecisie.
4. Maak screenshots van lijst en variant op 1280 en 375 px, licht en donker, en meet op 375 px
   `scrollWidth` tegen `innerWidth`. Verwacht op 375 px geen overloop en controleer daar de
   snapshotpeildatum in de lijst en M(q), IRR en omslagmultiple per scenario in de EV/EBITDA-variant.
   Verwacht bij een onbekende Ahold-run de melding binnen Analyse. Maak via Nieuw aandeel een
   derde dossier in hetzelfde wegwerpproject en verwacht het lege blok met CLI-melding.
   Open in het USD-dossier de gemelde proefruns uit Resultaat 6. Toets de oudere velden, de
   geblokkeerde K(q) en bij het buffertekort de conditionele V0, M(q) en IRR aan Resultaat 1
   en 4. In de buffervariant blijft V0 met verschil 0 en gewijzigde status of reden apart
   zichtbaar. Controleer in lijst en
   detail bedragen zonder valutalabel bij handmatige P0 en bedragen in USD bij de USD-variant.
   Bij de gewijzigde P0 toont de nieuwe zijde zowel de snapshotbron als de reden.
5. Ruim de zojuist bewaarde proef op met het gemelde commando uit Resultaat 7. Verwacht direct
   alleen dit project en zijn env-bestand weg. Controleer met dezelfde gerichte opdracht dat
   projectresources en env-bestand aanwezig blijven bij een afgesloten log zonder passende
   `BEWAARD`-melding, bij een afgesloten log met passende melding en bezet logslot en bij een
   open log met passende melding en vrij slot. Simuleer een geldige wegwerpnaam als naam van de
   werkinstantie met een afgesloten log, passende melding en vrij slot. Verwacht weigering met
   behoud van resources en env-bestand. Bij achtergebleven resources na een verwijderfout blijft
   het env-bestand aanwezig.
