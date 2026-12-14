# Ontbrekende invoer verantwoorden

**Status:** open · 14 december 2026

**Doel** — Erwin kan per gevraagd tekort nagaan waarom de agent wel of geen waarde
kon leveren, wat AIMM ermee deed en welk deel van het oordeel daarvan afhangt.
Volg het [MVP-besluit](../../../project/aimm_mvp.md#minimale-datadekking-en-handmatige-aanvullingen).
Geen nieuwe rekenmethode of externe bron.

## Symptoom

In [run 550](../.archive/ontbrekende-invoer-als-aanname/report.md) waren de aanvullingen
bij alle zeven opgeslagen analyses leeg. De [acceptatieproef](http://localhost:8503/ai-chat/index?p=36&run=26779)
laat per aandeel niet zien wat gevraagd is en waarom een waarde ontbreekt.
Of de agent destijds iets had kunnen aanvullen, is onbekend.

## Oorzaak

De prompt vraagt de agent onbewezen posten weg te laten. Het schema in
`application/eerste_analyse_prompt.py` vereist voor elk antwoord een waarde, reden
en bron. In `analytics/_run_input.py` slaat `_aanvullen` posten zonder reden of bron
stil over. Aan de verwerkte aanvullingen alleen is daardoor niet te zien of iets
gevraagd, gemotiveerd opengelaten of genegeerd is.

## Gewenst gedrag

De agent beantwoordt elk begrip uit `gevraagde_invoer` in het bestaande veld
`ontbrekende_invoer`. Prompt en schema bieden dezelfde twee mogelijkheden.

- **Schatting.** Geef `waarde`, `reden` en `bron`. Leg uit hoe de waarde volgt uit
  de aangewezen gegevens in het snapshot, voor de gevraagde periode, eenheid en valuta.
- **Waarde open.** Geef alleen `reden`. Benoem welk bewijs ontbreekt of waarom de
  beschikbare gegevens onbruikbaar zijn.

Vergelijk de antwoorden één keer met de werkelijk gevraagde begrippen.
Bewaar de uitleg bij de analyse of toon haar bij de definitieve weigering.
AIMM meldt zelf welk antwoord ontbreekt of waarom het onbruikbaar is.
Een opgegeven waarde zonder bruikbare bron is een onvolledig antwoord,
ook als er een reden bij staat.
Schrijf de agent geen verklaring toe die hij niet gaf.

Alleen een bruikbare schatting telt als aanvulling in de rekenkopie en de herkomst.
De rekenkern bepaalt welke berekeningen mogelijk zijn en wat dit voor het oordeel
betekent. De dossierweergave, het rapport en de ketenproef lezen dezelfde opgeslagen
uitkomst via hun bestaande interfaces. Ze tonen per gevraagd begrip de uitleg of
melding en het werkelijke gevolg, ook als het oordeel mogelijk blijft.

## Beschermde invarianten

- Werk uitsluitend op het snapshot. Geen extra agentbeurt of wachttijd op bronnen.
- Een open post blijft onbekend. Behoud feiten, geldige nulwaarden, de P0-controle
  en de bestaande rekenregels. Een ontbrekende toelichting blokkeert op zichzelf niets.
- Zonder gevraagde tekorten blijven invoer, berekeningen en oordeel gelijk.
  Oude analyses blijven leesbaar zonder achteraf toegevoegde verklaringen.

## Acceptatie

Gebruik de bestaande analyseproef met vaste invoer. Controleer na opnieuw openen
de opgeslagen uitkomst en de weergave in analyse en rapport.

- Vraag in één analyse twee posten. Een onderbouwde schatting van minderheidsbelangen
  telt mee met bron. De sectorbèta blijft met uitleg open. De vermogenskosten blijven
  onbekend en de onafhankelijke kasstroomprojectie blijft beschikbaar.
- Laat een gevraagd antwoord weg of lever een waarde met alleen `...` als bron.
  AIMM meldt wat misging. De post telt niet mee en de geldige aanvulling blijft staan.
- Vergelijk een volledig snapshot vóór en na de wijziging. Dezelfde invoer levert
  dezelfde bedragen en hetzelfde oordeel zonder nieuwe meldingen.

## Reparatie

De prompt liet onbewezen posten weg en het schema kende alleen schattingen.
De verwerking bewaarde uitsluitend aanvullingen en accepteerde ook leestekens
als bron. Daardoor ontbrak de uitleg bij open en onvolledige antwoorden.

Prompt en schema vragen nu per begrip een schatting met reden en bron of alleen
een reden. AIMM vergelijkt de antwoorden met de gevraagde begrippen en bewaart
de uitleg of eigen melding met de gevolgen uit de berekening. Alleen bruikbare
schattingen komen in de rekenkopie en herkomst. Bij een definitieve weigering
staat de uitleg bij de fout. Dossier, rapport en proefverslag lezen de opgeslagen
verantwoording. De proef vermeldt ook wanneer er geen gevraagde tekorten zijn.

In `test_verantwoording_per_gevraagde_post` bleef na heropenen de schatting van
€ 12.000 voor minderheidsbelangen met bron staan. Bij een gemotiveerd open
sectorbèta, een ontbrekend antwoord en bron `...` bleven de eigenvermogenskosten
onbekend en de kasstroomprojectie beschikbaar. De test vergelijkt de gevraagde
posten met de dossierweergave en de rapportnoten. Ook de uitleg bij weigering
is getoetst. In de uitgelezen pdf stond de uitleg op pagina 5. Het volledige
proefsnapshot gaf vóór en na de wijziging dezelfde gewogen koopgrens van
€ 28,4906702272 en modelzone KOPEN, zonder nieuwe meldingen.

### Bronvermelding en definitieve weigering

De broncontrole liet vrijwel iedere tekst met een letter of cijfer door. Daardoor
telde ook `onbekend` als vindplaats. AIMM herkent nu vermeldingen die alleen
aangeven dat een bron ontbreekt, ongeacht hoofdletters en leestekens. Een
vindplaats met een kanttekening zoals `Verslag p. 8 (datum onbekend)` blijft geldig.

In `test_verantwoording_per_gevraagde_post` telde de bèta vóór de correctie
ten onrechte mee bij `onbekend`, `Bron: ONBEKEND.` en `n.v.t.`. Na de correctie
bleef bij deze bronnen en `geen bron beschikbaar` alleen de € 12.000 voor
minderheidsbelangen staan. De eigenvermogenskosten bleven onbekend.

De integratieproef `test_replay_promptinterval_via_eerste_analyse` verwachtte
uitsluitend de intervalfout. Ze controleert nu de ongewijzigde hoofdfout én
de meldingen voor precies de begrippen in de vraag. De gerichte proef slaagde.

### Beslispunt over een bruikbare bron

Ik heb `test_verantwoording_per_gevraagde_post` uitgevoerd met `geen bron in het
snapshot` en `niet gevonden`. In beide gevallen telden na heropenen beide
schattingen mee. De eigenvermogenskosten waren 11,88% en er was geen blokkade
van het oordeel. De woordfilter ziet elk overgebleven woord als vindplaats.

Het veld `bron` is vrije tekst. Een lijst met afwijzingen kan niet voor elke
formulering vaststellen of de tekst een vindplaats aanwijst. Tegelijk verwacht
de vaste proef dat `Verslag p. 8 (datum onbekend)` meetelt voor € 12.000. De
bronpaden van de overgebleven snapshotwaarden bevatten alleen verwijzingen
naar tekstpassages en `Proefjaarverslag p. 10`. Een exacte vergelijking zou
dus ook die verwachte aanvulling afwijzen.

Voorstel voor de eigenaar — laat de agent in `bron` minstens één bestaande
vindplaats uit het meegegeven snapshot letterlijk overnemen. Laat de uitleg in
`reden`. Zonder zo'n verwijzing blijft de post open. Geef de vaste proef de
bijbehorende vindplaats en onderliggende gegevens voor de € 12.000. Daarmee
kan AIMM de verwijzing controleren en kan Erwin de afleiding beoordelen.
Ik heb de woordfilter en de proef ongewijzigd gelaten.

### Ontkenning in een bronmelding

De eerdere controle schrapte de ontkenning en zag de resterende woorden als
vindplaats. Daardoor telden zowel `geen bron in het snapshot` als `niet gevonden`
mee. Voor deze fout is de eerder voorgestelde exacte vergelijking met een
bronpad niet nodig. AIMM beoordeelt de ontkenning nu in de hele bronmelding.
Een toelichting tussen haakjes achter de vindplaats mag nog steeds melden dat
bijvoorbeeld de datum onbekend is.

Ik heb `test_verantwoording_per_gevraagde_post` uitgebreid met beide meldingen
en een zin met de ontkenning middenin. Alle drie telden vóór de wijziging de
bèta van 0,71 mee. Na heropenen bleef bij alle drie alleen de schatting van
€ 12.000 staan. Dossier en rapport meldden de onbruikbare bron, onbekende
eigenvermogenskosten en beschikbare kasstroomprojectie. De 18 gerichte
gevallen slaagden.

### Vindplaats en kanttekening

De broncontrole liet tekst tussen haakjes weg en wees de hele vermelding af
bij één ontkenning. Daardoor kon alleen het woord `Snapshot` overblijven en
telde `No.` in een nootnummer als ontkenning. Ook een eigen aanname gold als
vindplaats. AIMM beoordeelt de delen van de bronvermelding nu afzonderlijk.
Een algemene aanduiding of eigen schatting volstaat op zichzelf niet.
Een nummeraanduiding en een kanttekening over een onbekende datum laten de
concrete verwijzing intact.

Ik heb de vier gevallen in `test_verantwoording_per_gevraagde_post` gereproduceerd.
Na de wijziging bleven `Snapshot (geen bron beschikbaar)` en `Eigen aanname`
zonder aanvulling voor de sectorbèta. Zowel de pagina met onbekende datum als
de Engelstalige noot behield na heropenen de € 12.000 aan minderheidsbelangen.
De proef controleert ook het bedrag en de rapportuitkomst GEEN OORDEEL.
Alle twaalf varianten slaagden, evenals de gerichte lint- en typecontrole.

### Grens van de controle op vrije brontekst

Ik heb de bestaande proef `test_verantwoording_per_gevraagde_post` met drie
nieuwe invoerparen uitgevoerd. Met `Geen bron in het snapshot, analistenaanname`
en `Eigen inschatting` telde de bèta van 0,71 na heropenen mee. Het rapport
toonde beide keren KOPEN bij 11,88% eigenvermogenskosten. Met
`Verslag p. 8 – datum onbekend` weigerde AIMM de analyse wegens ontbrekende
minderheidsbelangen.

Dezelfde fout werkt twee kanten op. De controle aanvaardt elk tekstdeel dat
na het wegfilteren van woorden overblijft. Ze kan daardoor een mening als
vindplaats lezen en een verwijzing samen met de kanttekening weggooien.
Extra woorden of scheidingstekens lossen dat onderscheid niet op. Een controle
tegen de werkelijke bronpaden botst met de vaste proef. Daar moet pagina 8
meetellen, terwijl ik in het snapshot alleen `Proefjaarverslag p. 10` en
tekstpassages vond.

Mijn voorstel is om `bron` te laten verwijzen naar een vindplaats die AIMM
bij de vraag uit het snapshot meegeeft. De agent zet kanttekeningen in
`reden`. Een ontbrekende of onbekende verwijzing laat de waarde open.
Neem in de vaste proef de onderbouwing van € 12.000 met de bijbehorende
vindplaats op. Dit beperkt de nu vrije bronkeuze en vraagt een besluit van
de eigenaar. Ik heb de controle en de proef daarom ongewijzigd gelaten.

### Een herkenbare verwijzing in de bron

De woordfilter keurde een schatting goed zodra een onbekend woord overbleef.
Ook bepaalde het leesteken of een kanttekening de pagina ongeldig maakte.
Ik heb de filter vervangen door een controle op wat de bron aanwijst. AIMM
herkent een genummerde vindplaats, een documentverwijzing en een begripsnaam
of bronpad uit het snapshot. De prompt vraagt de agent die verwijzing te
geven. De inhoudelijke afleiding blijft in de reden staan. Een leesbare
paginaverwijzing hoeft niet letterlijk gelijk te zijn aan een bronpad.

Ik heb drie gevallen toegevoegd aan `test_verantwoording_per_gevraagde_post`.
Alle drie faalden vóór de wijziging. Na heropenen telden `Eigen inschatting`
en `Geen bron in het snapshot, analistenaanname` niet mee als bron voor de
bèta. Met `Verslag p. 8 – datum onbekend` bleef de € 12.000 behouden.
De eigenvermogenskosten bleven onbekend, de kasstroomprojectie beschikbaar
en het rapport toonde GEEN OORDEEL. De 31 gerichte gevallen slaagden.
Ik heb ook gecontroleerd dat een begripsnaam en een bronpad zonder nummer
meetellen en dat een deel van een langer woord daarvoor niet volstaat.

### Bron koppelen aan de opgeslagen vindplaats

De vorige controle nam de vorm van een verwijzing als bewijs. Een titel met
een jaar of een willekeurig paginanummer was al voldoende. Tegelijk moest
de afkorting voor pagina in een vaste lijst staan. Daardoor kon een melding
over ontbrekend bewijs meetellen en kon dezelfde pagina met een andere
schrijfwijze uitvallen.

AIMM vergelijkt de verwijzing nu met de begrippen en bronpaden van het
snapshot. Voor documenten vergelijkt het de documentnaam en de positie.
Het leest de pagina, passage of noot aan beide kanten op dezelfde manier,
los van een kanttekening na het nummer. Een losse positie moet naar één
document wijzen. Alleen de naam volstaat niet. De prompt vraagt expliciet
om de vindplaats. De controle gebruikt geen lijst van mogelijke formuleringen
van een eigen inschatting. Ze stelt vast waar de agent naar verwijst.
De reden maakt de inhoudelijke afleiding controleerbaar voor de lezer.

De vaste proef bevat nu het balansfragment met 12 duizend euro op de
aangehaalde vindplaatsen. De andere proeven met schattingen gebruiken ook
vindplaatsen die in hun snapshot staan. Ik heb de bestaande proef uitgebreid
met de melding over de ontbrekende sectorbèta in het jaarverslag, de variant
`blz. 10`, een losse documentnaam, een fout paginanummer, een ander document
en een zin die de onderbouwing ontkent. De eerste vijf toevoegingen faalden
vóór de wijziging.

De varianten van `test_verantwoording_per_gevraagde_post` (na de triage tien) controleren na
heropenen de aanvulling, de dossierweergave en de rapportnoten. Daaronder
vallen ook de eigen inschatting, de analistenaanname en de kanttekening met
gedachtestreepje. Alleen € 12.000 telde mee. De eigenvermogenskosten bleven
onbekend en de kasstroomprojectie beschikbaar. Ik heb ook de gecombineerde
proef met `Proefjaarverslag blz. 10` in de pdf nagelezen. Het advies was
GEEN OORDEEL. De 37 gerichte gevallen, de integratieproef met een opgeslagen
tekstpassage, lint en typecontrole slaagden.

## Triage code review

**Review:** Antigravity / Gemini 4 Neon, PASS t/m `613e4b3`; actuele HEAD bij triage `613e4b3`.

> ### Review delivery/run-552-ontbrekende-invoer-verantwoorden (Antigravity / Gemini 4 Neon)
>
> PASS (t/m `613e4b3`; scope `1c94d81..613e4b3`).
>
> **Bevindingen**
> - [backend/tests/test_eerste_analyse.py:1357](file:///projects/aim/aimm-delivery-run-552-ontbrekende-invoer-verantwoorden/backend/tests/test_eerste_analyse.py#L1357-L1382) — laag — `test_verantwoording_per_gevraagde_post` bevat 21 geparametriseerde varianten waarvan ruim een dozijn tekstvarianten (`onbekend`, `n.v.t.`, `geen bron beschikbaar`, `Eigen aanname`, enz.) restanten zijn van de eerdere woordfilter en in de uiteindelijke implementatie van `_bruikbare_bron` allemaal hetzelfde pad raken; dit overschrijdt [Alleen de kern testen](file:///projects/aim/aimm-delivery-run-552-ontbrekende-invoer-verantwoorden/.claude/rules/testing.md#L14-L18); herstel: beperk de parametrisatie tot één normaal en één faalgeval per bronregel (open, ontbrekend, ongeldige/niet-bestaande bron, fout paginanummer/document, geldige documentverwijzing met alias/noot/kanttekening) `[ZEKER]`
> - [backend/src/aimm/analytics/runs.py:328](file:///projects/aim/aimm-delivery-run-552-ontbrekende-invoer-verantwoorden/backend/src/aimm/analytics/runs.py#L328-L335) — laag — `_invoergevolgen` kiest via `if begrip in _EV_POSTEN: ... else:` voor elk niet-EV-begrip de tekst `Eigenvermogenskosten {kosten}. Kasstroomprojectie beschikbaar.`, ook voor begrippen als `aandelen_uitstaand` of `capex_totaal` die geen CAPM-invoer zijn; herstel: beperk de eigenvermogenskosten-regel tot de marktbegrippen (`risicovrije_rente`, `erp`, `ongeleverde_sectorbeta`) `[ZEKER]`
>
> **Open vóór merge**
> - Volledige laag-1-controle (`sh scripts/check.sh`) op eindcommit `613e4b3` ontbreekt in het verslag (alleen gerichte unit-tests, lint en typecontrole zijn genoemd; frontend-build en OpenAPI-controle vallen onder `check.sh`).
> - Integratietestselectie uit `sh scripts/verify-select.sh` (`docker compose run --build --rm test ...` voor de geraakte `backend/*`-paden) is niet volledig gerapporteerd op eindcommit `613e4b3`.
> - Acceptatieproef `sh scripts/verify-proefset-live.sh --acceptatie --alleen NN.AS,DGE.LSE` uit [report.md](file:///projects/aim/aimm-delivery-run-552-ontbrekende-invoer-verantwoorden/.ai/bugfix/ontbrekende-invoer-verantwoorden/report.md#L69) bij de afgesproken acceptatie.

**Geldig:** 2 (laag 2) | **Afgewezen:** 1

### Afgewezen

- Acceptatieproef met `verify-proefset-live.sh` — Erwin besloot op 14 december 2026 de ketenproef
  en alle live-proeven te verwijderen; bewijs: `.ai/features/ketenproef-verwijderen/spec.md` en
  `.ai/features/live-proeven-verwijderen/spec.md` op `main`. De regel is uit de Acceptatie gehaald.

### Geldig

- [backend/tests/test_eerste_analyse.py](../../../backend/tests/test_eerste_analyse.py) — laag — elf
  tekstvarianten zonder pagina of noot volgen in `_documentplaats` hetzelfde afwijspad; herstel:
  weggehaald. Er blijven tien gevallen, elk met een eigen pad: open, ontbrekend, alleen
  leestekens, losse noot, kanttekening met gedachtestreepje, `blz.`, documentnaam zonder pagina,
  fout paginanummer, ander document en tekst na de pagina.
- [backend/src/aimm/analytics/runs.py](../../../backend/src/aimm/analytics/runs.py) — laag — het
  gevolg noemde de eigenvermogenskosten ook bij posten die er niet in meetellen, zoals
  `capex_totaal`. Het voorgestelde herstel is te smal: de herleverde bèta gebruikt ook
  `wettelijk_belastingtarief`, `bruto_schuld_totaal` en de beurswaarde (`slotkoers`,
  `aandelen_uitstaand`), dus voor `aandelen_uitstaand` klopte de regel. Herstel: de invoerlijst
  staat als `KOSTENINVOER` op één plek in `analytics/marktinvoer.py`; `_invoergevolgen` noemt de
  eigenvermogenskosten alleen bij die begrippen. Nieuwe test
  `test_gevolg_noemt_eigenvermogenskosten_alleen_bij_hun_invoer` (normaal en faalgeval).

### Herstel en controles

Herstel in `95f4001c` ("FIX: Noem eigenvermogenskosten alleen bij hun invoer"). Selectie met
`sh scripts/verify-select.sh 613e4b35`: `check.sh` en de integratietests.

| Commando | Exit | Log |
|---|---|---|
| `pytest -m "not integration" tests/test_eerste_analyse.py -k "verantwoording_per_gevraagde_post or gevolg_noemt or ontbrekende_markt_of_ev"` | 0 (15 geslaagd) | — |
| `sh scripts/check.sh` (in `pma_yii`, als uid 1000) | 0, `LAAG 1 GESLAAGD` | `artifacts/triage-check-95f4001c.log` |
| `docker compose run --build --rm test` (project `pm36-wt489-eccc0a`) | 0, 138 geslaagd | `artifacts/triage-test-95f4001c.log` |

De eerste `check.sh` faalde op een typefout in de nieuwe test (`dict-item`); hersteld in dezelfde
commit en opnieuw gedraaid. Een eerste integratierun startte per vergissing vanuit de hoofdmap;
de compose-weigering voor `aimm-dev` hield hem tegen vóór enige databasetoegang.

**Zelfcontrole.** Normaal geval: de sectorbèta houdt "Eigenvermogenskosten onbekend" en de
kasstroomregel. Faalgeval: `capex_totaal` krijgt alleen de kasstroomregel. Aanroepers:
`_invoergevolgen` heeft één aanroeper in `runs.py`; `markt_uit_snapshot` leest dezelfde zeven
begrippen in dezelfde volgorde. `scripts/proefset-proef.py` uit deze branch verdwijnt met de
ketenproef; bij de merge na `chore/live-proeven-weg` volgt een conflict wijzigen/verwijderen dat
met verwijderen wordt opgelost.
