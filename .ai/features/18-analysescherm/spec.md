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
**Specreview:** ronde 1 (AS-01 tot en met AS-09) en de ontwerpreview in het canvas
["Analysescherm review"](https://claude.ai/artifact/EGwYD2gvhDq45JFg1HA6tp) (R1–R7) en een
beleggersreview van dat ontwerp verwerkt.

## Resultaat

1. **Eén projectie.** Eén use-case levert voor een effect en een run wat `toon` nu toont: de
   kop, P0 en de openingswaarden met opgeslagen herkomst, de gewogen uitkomst, de scenario's,
   de historische multiples (`analyse_multiples`) en bij een variant de ouderrun, de
   gewijzigde opgeloste invoer (`invoerverschillen`, met de opgeslagen herkomst of reden
   waar aanwezig) en het effect (oud, nieuw, verschil per maat en scenariorol). Een veld
   dat een oudere versie mist, heet "niet in deze versie" en krijgt geen status of waarde.
   Een K(q) of K_s met een status anders dan bruikbaar draagt geen waarde. Het verschil is
   nieuw min oud en bestaat alleen bij twee getallen. `aimm analyse toon` rendert die projectie.
   Daarnaast levert de projectie per scenario het opgeslagen gewicht en de kernaannames:
   omzetgroei en EBIT-marge per jaar, terminale groei en verkoopaanname. `toon` drukt die
   niet af, want de gewogen uitkomst is zonder gewichten niet te controleren.
2. **Runs per effect.** De Analytics-adapter geeft de runs van één effect, nieuwste eerst; een
   tweede use-case maakt daar een lijst van met per run een volgnummer binnen het effect (oudste
   1), tijdstip, snapshotpeildatum, P0 met koersdatum, q, verkoopmethode, gewogen K(q) en IRR
   (volgens punt 1), of q bij P0 gehaald is (ja bij een bruikbare K(q) van minstens P0, nee
   daaronder, anders de status van K(q)), en bij een variant het volgnummer van de ouder en de gewijzigde aannames (scenario en
   aanname, zonder jaar). Het tijdstip alleen onderscheidt runs niet: een script maakt er
   meerdere in één minuut.
3. **API**, met de toegang en het patroon van de Snapshots-router:
   `GET /api/v1/securities/{security_id}/analyses` en `GET …/analyses/{run_id}`. Zonder
   ontgrendeling 401; onbekend effect, onbekende run of een run van een ander effect 404.
   Decimal-waarden zonder precisieverlies, volgens de bestaande conventie van de API;
   frontendtypen uit OpenAPI.
4. **Tabblad Analyse** in het dossier, na Snapshots, volgens de [UI-regels](../../../.claude/rules/ui.md):
   - lijst: de velden uit punt 2 zonder koersdatum; een variant noemt het volgnummer van haar
     ouder en haar gewijzigde aannames; zonder analyses een leeg blok dat zegt dat analyses
     via de CLI ontstaan;
   - één analyse: alles uit punt 1, met q en methode in de kop; de labels zeggen dat q de eigen
     rendementseis is en kₑ de kapitaalkosten. Bovenaan staat "Uitkomst bij P0" met K(q), P0,
     IRR, stressverlies en de omslagmultiple naast de EV/EBITDA bij P0 en de historische
     bandbreedte; daarna variant, scenario's met gewicht en kernaannames, de P/FCFE-toets,
     de omgekeerde toets in zinnen in plaats van JSON, en de multiples. Een getal staat één
     keer. Ingeklapt staan reken- en contractversie, kₑ-zoekinterval, jaar-H-brug, de
     multiples van P[H] en de openingsposten. In het effect vat één regel de scenario's
     zonder verschil samen ("ongewijzigd, verschil 0"). Een invoerpad staat als "scenario · aanname · jaar" met Nederlandse
     namen via `conceptName`, herkomst als "bron · datum · vindplaats". Bij gewijzigde invoer
     staat per zijde de opgeslagen herkomst of reden, of een melding dat die ontbreekt.
     Een maat met een andere status dan bruikbaar toont status en reden en behoudt haar
     eventuele getal uit `toon`, ook bij "conditioneel". Een reden staat letterlijk zoals in
     `toon`, als uitgelezen tekst. Voor K(q) en K_s geldt punt 1;
   - het adres is `#analyse/<run-id>`; `partOf` herkent het onderdeel vóór de slash. Herladen
     behoudt de selectie, Terug herstelt de selectie uit het vorige adres. Een onbekende run
     houdt het tabblad open met een melding;
   - het scherm rekent niets; afronding alleen met de formatteerfuncties uit `ui.tsx`,
     aangevuld met `formatPercent` en `formatMultiple`, die alleen schalen voor weergave. Een
     verschil tussen twee percentages staat in procentpunt ("−4,28 pp").
5. **`ui.md`**: in de woordenlijst *analyse* (een opgeslagen run) en *variant* (een analyse
   afgeleid van een andere, met gewijzigde invoer en reden); in de badgetabel `badge-ok` voor
   q gehaald, `badge-warn` voor q niet gehaald, conditioneel en geen oplossing in het
   interval, `badge-neutral` voor niet van
   toepassing ("niet in deze versie" is gewone tekst); Analyse bij de begripsnamen; de twee
   nieuwe formatteerfuncties.
6. **Live-proef** `scripts/verify-ahold-keten-live.sh`: na de bestaande stappen vergelijkt het
   script de API met `toon` (Meetbare acceptatie 4). Met `--keep` start het daarna `web`,
   controleert dat het dossier geserveerd wordt en bewaart het project, zoals
   `verify-rapporten-zoeken-nazorg-live.sh`. Het meldt dossier-URL en env-bestand en als enige
   opruiminstructie het commando uit punt 7 met de projectnaam ingevuld.
7. **Opruimen per project:** `scripts/verify-cleanup.sh --apply --project <naam>` ruimt het
   genoemde wegwerpproject direct op met `remove_project`, alleen als het afgesloten log de
   `BEWAARD`-melding van `--keep` voor die naam bevat en het logslot vrij is. Na volledige
   verwijdering verdwijnt het bijbehorende env-bestand. Zonder `--project` gelden de bestaande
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
   runs, nieuwste eerst, met de exacte samenvattingen uit punt 2. De lijst van C is leeg.
   Controleer in `test_snapshotkeuze_en_ontbrekende_verwijzingen` ook de lijstsamenvatting met
   snapshotpeildatum 2026-11-03 en koersdatum 2026-11-02. Faalgevallen: beide routes zonder
   toegang 401; onbekend effect, onbekende run en de run van B onder A 404.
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
   nieuw en eventuele opgeslagen herkomst of reden; en het effect met oud, nieuw en ongerond verschil.
5. `toon` van dezelfde opgeslagen synthetische run is op `main` en op de branch byte-gelijk
   (lege diff in het verslag); de bestaande `toon`-controles blijven slagen.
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
   sleutels uit de `.env` van de worktree. Verwacht: exit 0, `VERIFICATIE GESLAAGD`, een
   gemelde dossier-URL en een bewaard project.
2. Open die URL, ontgrendel met de `AIMM_API_KEY` uit het gemelde env-bestand en open tabblad
   Analyse. Vergelijk de lijstvelden uit Resultaat 4 voor de ouderrun en de margevariant met
   de API-lijst. Open eerst de ouderrun en daarna de margevariant. Vergelijk voor beide alle
   onderdelen uit Resultaat 1 met `toon` van die run in het log, en gewichten en kernaannames
   met de API, met de gebruikelijke afronding voor weergave. Verwacht q 10% en bij de variant alleen de gewijzigde EBIT-marge
   van de basis (één aanname, meerdere jaarpaden), met reden en effect. Controleer bij het
   effect exact nul voor V0 van het scenario Negatief (in de regel "ongewijzigd") en het minteken bij het verschil in K(q),
   met de ongeronde verschillen uit hetzelfde log als referentie.
3. Herlaad de variant en ga Terug. Verwacht eerst dezelfde variant, daarna de ouderrun. Open
   vervolgens de EV/EBITDA-variant van 6,36× uit dezelfde proef en vergelijk de numerieke
   omslagmultiples met haar `toon`-uitvoer, met dezelfde afronding. Verwacht in de lijst bij
   deze variant "q niet gehaald" en bij de ouderrun "q gehaald".
4. Maak screenshots van lijst en variant op 1280 en 375 px, licht en donker, en meet op 375 px
   `scrollWidth` tegen `innerWidth`. Verwacht: geen overloop. Open een Ahold-adres met een
   onbekende run-ID en verwacht de melding binnen Analyse. Maak via Nieuw aandeel een tweede
   dossier in hetzelfde wegwerpproject en verwacht in Analyse het lege blok met de CLI-melding.
   Open ook de synthetische analyses uit Meetbare acceptatie 2 en een run met het buffertekort
   uit `test_tekort_op_opening_blijft_blokkeren_na_herstel`. Een ontbrekend veld toont "niet in
   deze versie" zonder waarde of status. Een geblokkeerde K(q) toont status en reden zonder
   getal. Bij het buffertekort staan V0, M(q) en IRR uit `toon` met status "conditioneel" en reden.
5. Ruim de zojuist bewaarde proef op met het gemelde commando uit Resultaat 7. Verwacht direct
   alleen dit project en zijn env-bestand weg. Controleer met dezelfde gerichte opdracht dat
   projectresources en env-bestand aanwezig blijven bij een afgesloten log zonder passende
   `BEWAARD`-melding en apart bij een afgesloten log met passende melding en bezet logslot.
