# ESEF leidend — Jaarcijfers gebruiken zonder overtypen

**Status:** herzien op 11 november 2026 na triage; implementatie en acceptatie staan open.
**Feature-slug:** esef-leidend
**Plan:** [fase 2, F2.7/F2.9](../../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import).
**Grondslag:** [besluiten 8/9](../../../../project/aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur),
[MVP](../../../../project/aimm_mvp.md#minimale-datadekking-en-handmatige-aanvullingen) en
[besluitnotitie](notitie.md); de richting is vóór implementatie vastgelegd.
**Triage:** [afhandeling F-01 t/m F-14](triage.md).

## 1. Doel en context

**Kernbericht:** de eigenaar gebruikt geldige ESEF-jaarwaarden zonder overtypen en behandelt uitzonderingen.

Dit versterkt feitencontrole vóór financiële analyse. Bronregelversie, controles en correcties
maken latere analyses en beslissingen herleidbaar. **Aanname:** de stap vermindert handwerk;
AC10 meet de winst op dezelfde lokale dataset. Niet-getagde gegevens blijven ontbreken.

## 2. Actoren

| Actor | Verantwoordelijkheid |
|---|---|
| Eigenaar | Maakt snapshots en onderzoekt of corrigeert uitzonderingen |
| AIMM | Beheert bronnen en snapshots in Evidence; ontsluit ze via Application |

## 3. Scope

### In scope

Automatische toepassing van geïmporteerde ESEF-jaarwaarden, één rekencontrole op opgeslagen
filings en een uitzonderingsweergave. Gebruik de bestaande correctieroute en opslag.

### Niet in scope

**Buiten deze opdracht:** documentextractie en haar bronregel zonder EODHD, kalenderautomatisering,
balanscontroles, bredere tagmapping, nieuwe leveranciers, Analytics en browserbediening voor
snapshots. De peildatum blijft vereiste perioden kiezen, niet wat AIMM destijds al kende.

## 4. Happy path

1. De eigenaar importeert ESEF en legt de kalender vast.
2. Evidence toont automatische toepassing en uitzonderingen.
3. De eigenaar maakt via de bestaande CLI een onveranderlijk snapshot.

## 5. Edge cases

Deze matrix geldt zonder actuele keuze; Resultaat beschrijft keuzes en controle-uitkomsten.
Vergelijk steeds dezelfde combinatie van begrip, kalenderperiode of datum, eenheid en valuta.

| Geval | Uitkomst |
|---|---|
| Eenduidig ESEF; controles slagen of zijn niet uitvoerbaar | Automatisch bruikbaar; status `leidend` zonder gelijke tweede bron, anders `bevestigd` |
| EODHD wijkt af van ESEF | Informatief verschil; ESEF telt, zonder keuze of conflict door alleen EODHD |
| Geldige actieve documentwaarde is gelijk aan eenduidig ESEF | `bevestigd`, automatisch bruikbaar, ook bij een mislukte ESEF-controle; de bevinding blijft bewaard |
| Actieve documentwaarde wijkt af van ESEF | `conflict`; geen automatisch bruikbare waarde totdat het conflict is afgehandeld |
| Verschillende ESEF-waarden uit relevante filings | `conflict`; geen automatische keuze tussen herpresentaties |
| Eén relevante filing heeft een mislukte controle, zonder documentonderbouwing | De combinatie is onbruikbaar, ook als een andere filing dezelfde waarde geeft en haar controle slaagt |
| ESEF ontbreekt | Bestaande regels voor EODHD, document en keuze blijven gelden; geen automatische EODHD-terugval |

## Resultaat

### 1. Eén afleiding in Evidence

Bevestiging, overzicht, keuze en snapshot volgen dezelfde lokaal gelezen invoer. Application
levert de bronnoteringen; frontend en transport kopiëren de regel niet. Het
[Evidence-contract](../../f2-9-bevestiging-contract/spec.md) is het bestaande vertrekpunt.
Kalenderkoppeling, definities en rapportageselectie veranderen niet. Vergelijk bronwaarden
exact, zonder afrondingsmarge; maak verschillende perioden, eenheden of valuta niet stil gelijk.

Een bestaande keuze gaat vóór automatische selectie en behoudt waarde, bron, ID en reden.
Een nieuwe import overschrijft haar niet; een afwijking met de keuze blijft zichtbaar.
Een oude of nieuwe ESEF-keuze telt in een nieuw snapshot als haar controles niet mislukken
of een geldige actieve documentwaarde dezelfde gekozen waarde draagt, ongeacht de aanleiding
van de keuze. De eisen aan een gekozen EODHD-waarde veranderen niet.
Intrekken en vervallen houden hun bestaande werking; zonder geldige keuze geldt de matrix.

De eigenaar handelt een documentconflict af met een gebonden keuze en reden, of trekt een
foutieve waarneming in. Alleen opnieuw kiezen omzeilt een mislukte controle niet. Een
actieve geldige documentwaarde kan de betrokken waarde dragen: bij overeenstemming met
ESEF is de combinatie `bevestigd` en bruikbaar zonder keuze. Kiezen blijft bij die status
geweigerd. Een afwijkende documentcorrectie wordt via de bestaande keuze bruikbaar.
Een opgeloste combinatie heft fouten op andere combinaties niet op.
Bij `leidend` zonder conflict is kiezen eveneens overbodig en wordt het zonder opslag geweigerd.
De waarnemings-/correctieroute blijft vanuit `leidend` en `bevestigd` bereikbaar.

### 2. Gerichte controle op opgeslagen gegevens

- Hergebruik eindigheid, teken, eenheid, valuta, kalender- en mappingcontroles. Een geldige
  gerapporteerde ESEF-nul telt; nil en ontbrekend blijven onderscheiden. De bestaande
  regel voor een onbevestigde EODHD-nul blijft gelden.
- Behoud de mappingbesluiten, waaronder Ahold-capex. Een geslaagde rekencontrole bewijst
  geen juiste tagbetekenis en geeft geen algemene vrijgave voor andere ondernemingen.
- Voeg één relatie toe: `Revenue − CostOfSales = GrossProfit`, uitsluitend met
  niet-dimensionale IFRS-feiten uit dezelfde opgeslagen filing, onderneming, jaarperiode
  en valuta. Kostprijs blijft controle-invoer, geen nieuw catalogusbegrip.
- De controle draait tijdens de lokale Evidence-afleiding, ook voor bestaande leveringen,
  vóór bevestiging en snapshot. Zij verandert de importnormalisatie niet en doet geen netwerkrequest.
  Noteer per filing/periode `geslaagd`, `mislukt`, `fout` of `niet uitvoerbaar`, met bronpaden en reden.
- Numerieke afrondingsafstand bij `decimals = d` is `0,5 × 10^(-d)` per feit; zonder
  `decimals` is zij nul. Het absolute verschil mag hoogstens de som van de drie afstanden
  zijn. Volg voor precisie [xBRL-JSON 2021](https://www.xbrl.org/Specification/xbrl-json/REC-2021-10-13/xbrl-json-REC-2021-10-13.html).
  Ongeldige precisie is bijvoorbeeld een niet-geheel getal of tekst in dit numerieke veld.
- Een ontbrekend, nil of niet vergelijkbaar controlefeit geeft `niet uitvoerbaar`, zonder
  blokkade op zichzelf. Een parse-/precisiefout in een vergelijkbaar opgeslagen controlefeit
  geeft `fout` met vindplaats; vang die binnen de controle af. Ook bij vijandige/misvormde
  controle-invoer geeft `GET /confirmation` een normale respons met de bevinding, geen HTTP 500.
  Er verdwijnt geen filing en er wordt geen mislukte import van gemaakt.
- `mislukt` of `fout` in één van de relevante geselecteerde filings blokkeert de automatische
  combinaties `netto_omzet` en `brutomarge` voor die periode. Een tweede filing met gelijke
  waarden neemt die blokkade niet weg. Documentonderbouwing volgens §1 kan één combinatie
  alsnog bruikbaar maken; de andere blijft geblokkeerd. Andere perioden en begrippen blijven bruikbaar.
  Gebruik EODHD nooit om deze controle te laten slagen. Dit is geen volledige XBRL-validatie.

### 3. Snapshot en compatibiliteit

- Behoud `SnapshotOrigin` met uitsluitend `bevestigd` en `keuze`. Iedere automatische
  ESEF-opname gebruikt consequent `bevestigd`; dit is de bestaande opslagcode voor automatische
  opname, geen bewijs van een tweede bron. De actuele bevestigingsstatus blijft apart.
  Bewaar alle ESEF-bronwaarden die de geselecteerde waarde dragen en alle gelijke bevestigende
  bronwaarden, in vaste volgorde. Geen afwijkende EODHD-waarde in die dragende bronnen.
  De bronsoorten, filing-ID's, tags, perioden, eenheden en valuta blijven herleidbaar.
- Bij een keuze blijven ID en reden bewaard. `document_confirmed` is bij nieuwe snapshots
  alleen waar als een geldige actieve documentwaarde de opgenomen waarde draagt.
  Laat ESEF via haar eigen bronregel meetellen, ook bij catalogusbron D of E→D; misbruik
  de documentvlag niet. Verruim de eisen aan EODHD niet.
- Bewaar `esef-leidend-1`, controle-uitkomsten, betrokken bronverwijzingen, verschil, tolerantie
  en reden in de bestaande JSON voor volledigheid. Een onopgelost conflict wordt
  `conflicterend`; een afgekeurde combinatie zonder documentonderbouwing `ongeldig` met reden.
  Een documentgedragen combinatie wordt `beschikbaar`, met de mislukte broncontrole nog bewaard.
  Het snapshot mag `onvolledig` blijven; blokkeer nooit het hele dossier.
- Neem deze metadata en de volledigheidsuitkomst mee in de vingerafdruk. Gelijke inhoud
  geeft hetzelfde ID; een gewijzigde controle-uitkomst geeft een nieuw snapshot. Volgorde
  en vastlegmoment tellen niet mee.
- Oude snapshots houden hun opgeslagen inhoud en uitkomst, ook zonder nieuwe metadata.
  Herbereken of migreer hen niet bij lezen. Nieuwe snapshots blijven leesbaar met de
  oude decoder: geen nieuwe herkomst-, bronsoort-, volledigheidsstatus- of verplichtingscodes
  in de bestaande velden. Extra JSON-metadata mag die decoder negeren. Na terugdraaien
  ontbreken de nieuwe toelichtingen, maar waarden, herkomst en opgeslagen uitkomst blijven leesbaar.

### 4. Bediening

`aimm bevestiging` en `GET /confirmation` tonen dezelfde status, toepassing en controles.
De CLI vermeldt dat `leidend` automatisch telt. Automatische selectie schrijft geen keuze.
Het dossier opent met **Aandacht nodig**: onopgeloste conflicten/controleblokkades, vervallen
keuzes, bestaande `blocked_calculation` en kalendertekorten. Evidence levert deze indeling.
**Alles** toont ook overige ontbrekende waarden, informatieve EODHD-verschillen en opgeloste
controlebevindingen. Geen nieuw afhankelijkhedenregister voor toekomstige Analytics.
**Geen aandachtspunten** beweert geen volledigheid; toon totale onvolledigheid afzonderlijk.
Geldbedragen blijven decimale tekst; de browser rekent geen eigen bronregel uit.

### 5. Opleveringen en live-proef

Pas README, ARCHITECTURE en de beschrijving van gebouwd gedrag in canonical-validatie §4
punt 10 en §5 aan. De productbesluiten in MVP, besluiten 8/9 en notitie staan al vast.
Wijzig geen andere spec, historische acceptatie of fasevolgorde als onderdeel van de bouw.

Werk `scripts/verify-f2.9-live.sh` bij op de regels van deze spec. Behoud de controles op
gebonden keuzes, weigeringen zonder opslag, herimport, sleutelafscherming en onveranderlijke
snapshots. Een echte documentafwijking beproeft de correctieroute. Intrekken daarvan geeft
weer automatische ESEF; omzet verdwijnt niet meer door alleen een ingetrokken keuze.
De letterlijke bewijsregels staan bij de Acceptatietest eigenaar.

## 6. Acceptatiecriteria

Alle bedragen in AC1–AC9 zijn synthetisch; gebruik geen echte leveranciersdata als fixture.

- AC-esef-leidend1 — Evidence produceert bij alleen ESEF `resultaat_voor_belasting` 2024 = 300 EUR
  zonder handmatige waarneming/keuze: status `leidend`, snapshotorigin `bevestigd`, bron `esef`,
  `document_confirmed=false` en combinatie `beschikbaar`. Aantallen keuzes/waarnemingen blijven gelijk.
- AC-esef-leidend2 — Het snapshot bevat ESEF-omzet 2024 = 100 EUR tegenover EODHD = 101 EUR.
  EODHD is informatief. Document = 100 geeft `bevestigd`; document = 99 geeft `conflict`
  totdat een gebonden keuze met reden het afhandelt. Zonder keuze is alleen die combinatie onbruikbaar.
- AC-esef-leidend3 — Evidence meldt verkeerde eenheden, valuta, perioden en herpresentaties;
  geen stille conversie. Alleen EODHD geeft geen automatische opname. ESEF-nul telt na geldige
  controles. Een opgeslagen kostprijs met niet-numerieke inhoud of ongeldige `decimals` geeft
  controle-uitkomst `fout`, HTTP 200 op bevestiging en alleen de bedoelde controleblokkades.
- AC-esef-leidend4 — De controle passeert bij omzet 100, kostprijs 60 en brutomarge 40 EUR,
  alle drie met `decimals=0`. Voor de grens hebben omzet/kostprijs `decimals=0` en ontbreekt
  `decimals` bij de brutomarge: tolerantie 1 EUR, brutomarge 41 slaagt en 42 faalt.
  Bij alle drie ontbrekende `decimals` slaagt 40 en faalt 40,01. Ontbrekende kostprijs geeft
  `niet uitvoerbaar`. Andere periode, valuta, dimensie of namespace geeft geen fictieve aansluiting.
- AC-esef-leidend5 — Een falende relatie blokkeert omzet/brutomarge van die periode; kasstroom
  en een ander jaar blijven beschikbaar. Dit geldt ook bij gelijke omzet/brutomarge in
  twee filings waarvan maar één controle faalt. Een actieve documentwaarde gelijk aan
  omzet maakt alleen omzet `bevestigd` en bruikbaar, zonder keuze; kiezen wordt geweigerd.
  Brutomarge blijft geblokkeerd en de mislukte controle blijft opgeslagen. Zonder document
  omzeilt opnieuw kiezen van dezelfde ESEF-waarde de blokkade niet.
- AC-esef-leidend6 — Evidence toont na herimport een bestaande keuze met dezelfde waarde,
  herkomst, ID en reden. Een oude ESEF-keuze uit een ESEF/EODHD-conflict telt in een nieuw
  snapshot zonder document als de controles slagen. Nieuwe snapshots volgen intrekken/vervallen
  zoals nu; een nieuwe automatische selectie overschrijft geen geldige keuze.
- AC-esef-leidend7 — Evidence levert oude snapshots inhoudelijk gelijk terug. Gelijke nieuwe
  invoer geeft hetzelfde ID; ook een gewijzigde blokkadereden bij gelijke opgenomen waarden
  geeft een nieuw ID. Automatische ESEF-opname heeft altijd origin `bevestigd`, ook met een
  gelijke tweede bron. Lees zo'n nieuw snapshot met de decoder van main vóór deze feature;
  waarden, bronnen en opgeslagen uitkomst blijven leesbaar zonder fout of herberekening.
- AC-esef-leidend8 — De CLI toont dezelfde bronregel als HTTP; lokale lees-/snapshotacties
  doen nul leveranciersrequests. Een keuze bij `leidend` wordt met reden geweigerd: CLI
  niet-nul, HTTP 422, nul nieuwe keuzerijen. Een achterhaalde of ongebonden keuze schrijft evenmin.
- AC-esef-leidend9 — De browser toont standaard **Aandacht nodig**, daarnaast **Alles**,
  informatieve EODHD-verschillen zonder keuzeplicht en de bestaande correctieroute.
  Een documentgedragen waarde met opgeloste blokkade staat niet als onopgelost aandachtspunt.
  De weergave behoudt decimalen en maakt geen volledigheidsclaim uit nul aandachtspunten.
- AC-esef-leidend10 — De live-proef registreert aantallen per status vóór en na op dezelfde
  lokaal ingelezen bronwaarden en kalender, zonder correcties of keuzes toe te voegen.
  De voor-telling heet expliciet `oude regel, herleid`: groepeer dezelfde waarden volgens
  de oude drie statussen, alleen binnen de proef, zonder producttoggle of uitvoering van
  oude code. Log de na-telling, aantal bruikbare combinaties en de lijst geldige ESEF-only
  combinaties over 2024. Alle daarvan tellen zonder overtypen; de netto winst is positief.
  De 18 uit de historische notitie zijn een referentie, geen ongecontroleerde actuele claim;
  rapporteer verschillen met reden, plus resterende ontbrekende gegevens en kalendertekorten.

## Meetbare acceptatie

Voer AC1–AC10 uit met de controles volgens [testing.md](../../../../.claude/rules/testing.md).
De korte browsercontrole behoeft geen nieuwe componenttests; de live-acceptatie volgt hieronder.

## Beoordeelbare acceptatie

- Eén bronregel in Evidence, één rekenrelatie; geen nieuw validatie-, veldcatalogus- of AI-platform.
- Een bekende fout of onopgelost documentconflict krijgt geen stille vrijgave door EODHD.
- Bronsoort, automatische opname, documentonderbouwing en keuze blijven afzonderlijk herkenbaar.
- De bouwer wijzigt geen andere spec of productbesluit om de implementatie passend te maken.

## Beschermde invarianten

- Geen overschrijving of verwijdering van ruwe levering, bronwaarneming, keuze of oud snapshot.
- Identiteit, periode/datum, eenheid, valuta en bronrevisie blijven herleidbaar.
- Geen verzonnen nul, tweede bron, kalenderperiode of geslaagde controle; uitsluitend lokale leesacties.
- Bestaande toegang en modulegrenzen blijven gelden; beschermde paden uit `.ai/loop.json` blijven gelijk.

## Acceptatietest eigenaar

Draai vóór merge in de deliveryworktree, met `EODHD_API_KEY` uit de omgeving:

```bash
sh scripts/verify-f2.9-live.sh
```

Verwacht exit 0 en `VERIFICATIE GESLAAGD`, op de branchcode in het eigen wegwerpproject,
nooit op `aimm-dev`. De proef gebruikt Ahold-filing 23719 en behoudt haar ene betaalde
EODHD-request. Controleer onderstaande letterlijke regels; deze komen pas na inhoudelijke
asserties op CLI/API/snapshotresultaten in het log, niet als onvoorwaardelijke succesmeldingen.

```text
AUTO resultaat_voor_belasting 2025: 2895000000 EUR; geen waarneming of keuze
AUTO netto_omzet 2024: 89356000000 EUR; EODHD-verschil informatief
CONTROLE omzet_kostprijs_brutomarge 2024: geslaagd
CONTROLE omzet_kostprijs_brutomarge 2025: geslaagd
BLOKKADE resultaat_voor_belasting 2025: documentconflict
KEUZE resultaat_voor_belasting 2025: 2895000001 EUR; document; Proef: documentcorrectie
HERSTEL resultaat_voor_belasting 2025: 2895000000 EUR; ESEF automatisch
HISTORIE: eerder snapshot ongewijzigd
HERIMPORT: zelfde snapshot-ID
WEIGERING leidend: geen keuze nodig; niets opgeslagen
Sleutel niet gevonden
```

De controlelog vermeldt ook filing, verschil en tolerantie. De conflictproef legt een
waarneming van 2895000001 EUR voor resultaat vóór belasting 2025 vast, kiest die met de
getoonde reden, en trekt vervolgens keuze én afwijkende waarneming in. Bewijs dat andere
waarden beschikbaar blijven en het eerdere snapshot zijn gekozen waarde behoudt.

AC10 staat vóór deze correctiehandelingen in de proef. Gebruik de vaste logkoppen
`TELLING VOOR (oude regel, herleid)`, `TELLING NA` en `WAARDEWINST ESEF-only 2024`.
Daaronder komen de gemeten aantallen en lijst; verzin geen vaste actuele aantallen.
Zonder sleutel of bij afwijkende externe gegevens blijft live-acceptatie open met concrete
reden. Het schrijven van de spec voert deze proef niet uit.

## 7. Impact op bestaande flows en data

**Raakt:** Evidence, bestaande snapshot-JSON en vingerafdruk, CLI/HTTP-bevestiging, dossier en live-proef.
Geen nieuwe tabellen of opgeslagen enumwaarden; oude inhoud blijft gelijk.
De [todo](../../../../project/aimm_todo.md) bepaalt de volgorde met dossier-snapshot.
