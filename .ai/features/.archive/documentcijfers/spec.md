# Cijfers uit kwartaalberichten en jaarverslagen

**Doel:** de tool haalt vereiste financiële waarden zelf uit een kwartaalbericht of jaarverslag in
het dossier, met de pagina als vindplaats, zodat de gebruiker geen tabellen hoeft over te nemen.
De route is generiek: een taalmodel herkent de tabelregel, en vaste regels controleren elke waarde
tegen de paginatekst en tegen het jaar.
**Aanleiding:** bij Ahold op `aimm-dev` (16 november 2026, na run 163) zijn 191 van de 245
vereiste combinaties bruikbaar. Van de 54 open combinaties staan er 49 in de kwartaalberichten:
- kwartalen van operationele kasstroom (8), resultaat vóór belasting (8), leasebetalingen (8),
  capex 2025 (4) en afschrijvingen (8);
- underlying bedrijfsresultaat: 5 jaren en 8 kwartalen.
ESEF en EODHD leveren deze waarden niet of niet sluitend. Tabelheuristiek in de ESEF-adapter bleek
in run 163 te broos (besluit Erwin).
**Sluit:** geen acceptatie-ID; dit is het eerste deel van F5.3 (een headless opdracht) en vervangt
voor tabellen de MVP-regel "geen automatische interpretatie van tabellen".
**Status:** opgesteld op 16 november 2026 en dezelfde dag door Erwin goedgekeurd, met de
aanbevelingen bij de keuzes; daarmee ook toestemming voor de ene betaalde EODHD-request van de
live-proef. Na de specreview (DC-01–DC-07) dezelfde dag aangescherpt:
- herlezen trekt alleen een waarde in die de run vervangt;
- een waarde is gebonden aan haar regel en kolomkop;
- getalnotatie, teken, valuta en afrondingsmarge liggen vast;
- het bewijs per waarde wordt bewaard;
- de live-proef heeft vaste bedragen.
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes (goedgekeurd)

1. **Deze spec bouwt de kleinste headless Codex-aanroep zelf.** AIMM heeft nog geen AI-uitvoering.
   De aanroep is één beurt van een gepinde Codex CLI in de backendimage, met Erwins
   abonnementslogin in een eigen volume. De CLI draait read-only en zonder tools. Ze krijgt alleen
   paginatekst als invoer en levert JSON volgens een schema. Er komt geen chat, worker of
   sessiehervatting; die volgen in opdracht 15. Daarmee dekt deze spec ook de stappen login, beurt
   en rechten van de CLI-proef (opdracht 14).
   Alternatieven:
   - eerst opdracht 14 als eigen spec: dat kost een extra run voor dezelfde stappen;
   - deterministische tabelherkenning: die is te broos, zoals run 163 liet zien.
   Aanbeveling: de kleinste aanroep in deze spec.
2. **De extractie start vanzelf.** Ze start na een geslaagde tekstextractie van een document met
   brontype `jaarverslag` of `kwartaalbericht`. Een knop "Cijfers opnieuw lezen" start een nieuwe
   run. Alternatief: alleen de knop. Aanbeveling: vanzelf, want dan is er niets te doen.
3. **Een documentwaarde zonder andere bron telt, net als een EODHD-waarde.**
   - Een documentjaar zonder ESEF- of EODHD-waarde is `leidend`.
   - Documentkwartalen tellen via de jaarsom (`esef-leidend-3` en `-4`).
   - Sluiten documentkwartalen binnen de marge op het ESEF- of documentjaar, dan leiden ze ook
     boven afwijkende EODHD-kwartalen. Het EODHD-verschil is dan informatief.
   Deze nieuwe bronregel heet `esef-leidend-5`. Ze geldt ook voor een handmatige documentwaarde.
   Alternatief: alleen tellen bij gelijkheid met EODHD. Dan blijven underlying,
   leasebetalingen en resultaat vóór belasting `één bron`, en moet de gebruiker kiezen.
   Aanbeveling: tellen, omdat de paginacontrole en de jaarsom de waarde bewijzen.
4. **Het vinden van documenten valt buiten deze spec.** Een document komt binnen via uploaden of
   via "document toevoegen vanaf URL". De volgende spec laat de tool kwartaalberichten zelf zoeken,
   via gericht webonderzoek met de CLI (F5.7). De live-proef gebruikt een vaste URL in het script.
   Alternatief: zoeken nu meebouwen. Dat maakt deze spec twee keer zo groot. Aanbeveling: een
   volgende spec.

## Resultaat

- **Codex CLI.** De backendimage bevat een gepinde Codex CLI. De login staat in het externe volume
  `aimm-codex`. Erwin maakt die login eenmalig aan (Acceptatietest stap 1).
  - Het proces krijgt een minimale omgeving: `PATH`, `HOME` en de loginmap. Er gaan geen
    AIMM-geheimen mee, geen database-URL en geen EODHD-sleutel.
  - De CLI draait in een read-only sandbox, zonder tools en met een time-out.
  - Er is geen API-sleutelroute en geen fallback naar een andere provider.
- **Poort en adapter.** Evidence krijgt een poort `FigureReader`. De Codex-adapter is de concrete
  implementatie; `bootstrap.py` stelt haar samen. Tests gebruiken een testprovider.
- **Vraag aan het model.** Per run vraagt Evidence alleen naar de vereiste combinaties die nu niet
  bruikbaar zijn. Die combinaties komen uit de catalogus en de actuele kalender. Bij die
  selectie telt een actieve automatische waarneming van hetzelfde document niet mee; handmatige
  keuzes en andere bronnen tellen wel mee. Zo kan een volgende run een eigen automatische waarde
  vervangen (Meetbare acceptatie 5). De invoer bevat:
  - per begrip de sleutel en de catalogusomschrijving, met de tekenafspraak;
  - de periodelabels met begin- en einddatum;
  - de paginateksten met hun nummer.
  Bij een tekst- of HTML-document geldt overal "passage" waar deze spec "pagina" zegt; de
  vindplaats is dan het passagenummer.
- **Antwoord van het model.** Per gevonden waarde levert het model:
  - begrip en periodelabel;
  - het paginanummer;
  - het regellabel zoals getoond, zoals `Underlying operating income`;
  - de kolomkop zoals getoond, zoals `Q4 2025` of `2025`;
  - de getoonde tekst van het getal, zoals `1,234` of `(56)`;
  - de schaal: 1, duizend, miljoen of miljard;
  - de valuta als ISO-code.
  De vraag zegt dat een kwartaal alleen uit een kwartaalkolom komt, nooit uit een
  jaar-tot-datumkolom.
- **Controle per waarde.** Evidence accepteert een waarde alleen als alles hieronder klopt
  (vergelijking na normalisatie van witruimte; een voetnootcijfer direct achter het regellabel
  telt niet mee):
  - begrip en periode zijn gevraagd;
  - regellabel en getoonde tekst staan samen op één tekstregel van die pagina;
  - elk woord van de kolomkop staat op die pagina; een kop over twee regels, zoals `Q4` boven
    `2025`, telt dus ook;
  - bij een schaal boven 1 staat een schaalwoord van die schaal op die pagina, als los woord en
    zonder onderscheid tussen hoofd- en kleine letters:
    - duizend: `thousand`, `thousands`, `duizend`, `Tsd.`, `TEUR`, `k€`, `€k`, `€000`, `milliers`;
    - miljoen: `million`, `millions`, `miljoen`, `mln`, `m€`, `€m`, `£m`, `$m`, `Mio.`, `MEUR`,
      `mEUR`, `MSEK`, `MDKK`, `MNOK`, `MCHF`;
    - miljard: `billion`, `billions`, `miljard`, `mrd`, `Mrd.`, `bn`, `€bn`, `£bn`, `$bn`,
      `milliards`;
  - de ISO-code van de valuta staat op die pagina, of een symbool van die valuta: `€` (EUR),
    `£` (GBP), `$` (USD), `kr` (SEK, DKK of NOK), `zł` (PLN), `Fr.` (CHF);
  - de getoonde tekst volgt de getalnotatie hieronder;
  - de waarde past in het waarnemingscontract (`_check_observation`).
  Een afgewezen waarde krijgt een korte reden in de run.
- **Getalnotatie en teken.** Evidence leest het getal zelf uit de getoonde tekst:
  - toegestaan zijn cijfers, één min-teken of haakjes eromheen, de scheidingstekens `,` en `.`,
    en als duizendtalscheiding ook een spatie (gewoon, vast of smal) en een apostrof (`'` of `’`);
  - een spatie of apostrof is altijd een duizendtalscheiding en moet door precies drie cijfers
    worden gevolgd;
  - staan `,` en `.` er beide in, dan is het laatste het decimaalteken;
  - staat er één van beide in, gevolgd door precies drie cijfers, dan is het een duizendtal-
    scheiding; anders is het een decimaalteken;
  - elke andere vorm wordt afgewezen.
  De waarde is dat getal maal de schaal. Bij een niet-negatief begrip telt de absolute waarde,
  omdat de catalogus "positief is last of uitgave" afspreekt. Bij een begrip met vrij teken maken
  haakjes of een min-teken de waarde negatief.
- **Afrondingsmarge.** De halve afrondingseenheid van een automatische documentwaarde is de helft
  van het laatste getoonde cijfer maal de schaal. `994` in miljoenen geeft 0,5 miljoen, en `0.65`
  in eenheden geeft 0,005. De jaarsom gebruikt deze waarde in `source_rounding`. Een handmatige
  documentwaarde houdt nul.
- **Opslag.** Een geaccepteerde waarde wordt een documentwaarneming met de pagina als vindplaats.
  De reden is "Automatisch uit document", met de run.
  - Een nieuwe migratie maakt de tabel voor figure-runs: document, status, start, einde, reden,
    CLI-versie, model en aantallen.
  - Dezelfde migratie geeft de waarneming optioneel het bewijs: de run, de tekstregel waarop
    regellabel en getal staan, de kolomkop, de getoonde tekst en de schaal. Dit bewijs blijft
    staan, ook als de tekst van het document later opnieuw wordt geëxtraheerd.
  - De modelaanroep loopt buiten een transactie. De run schrijft aan het einde in één transactie.
  - Alleen de laatst gestarte run van een document schrijft.
- **Herlezen.** Een run raakt alleen de combinaties waarvoor ze een geaccepteerde waarde levert:
  - een identieke actieve automatische waarneming van dat document blijft staan;
  - een andere waarde trekt de oude automatische waarneming van die combinatie in, met de reden
    "vervangen", en voegt de nieuwe toe;
  - een combinatie zonder geaccepteerde waarde in de run blijft ongewijzigd.
- **Status.** Een run heeft de status `bezig`, `gereed` of `mislukt`; bij `mislukt` staat er een
  korte reden. Een mislukte run schrijft geen waarnemingen; de status en de reden worden wel
  opgeslagen. Oorzaken zijn bijvoorbeeld een CLI-fout, ontbrekende login, time-out, ongeldige
  JSON of een document van meer dan 300.000 tekens. De run draait zoals de tekstextractie: als
  achtergrondtaak in het API-proces.
- **Toegang.** De HTTP-route voor "Cijfers opnieuw lezen" valt onder de bestaande toegangsgrens
  (sleutel, cookie en Origin). Ze werkt alleen op een document van het effect in het pad.
- **Dossier.** De documentlijst toont per document de status van de run en het aantal
  geaccepteerde en afgewezen waarden. De knop "Cijfers opnieuw lezen" staat bij een document met
  het brontype `jaarverslag` of `kwartaalbericht`.
- **Bronregel.** `esef-leidend-5` volgens keuze 3, in `completeness.py`. Daarbij horen een nieuwe
  catalogusversie en een verhoogde `REPORT_NORMALIZATION_VERSION` als de normalisatie verandert.
- **Documentatie.**
  - Het MVP (§3, documentinhoud en minimale datadekking) noemt de automatische tabelroute en
    `esef-leidend-5`.
  - Het chatontwerp noemt deze headless aanroep als eerste AI-opdracht. Opdracht 14 en 15 houden
    sessiehervatting, annulering, worker en chat.
  - `.env.example` en de README noemen het volume `aimm-codex` en de login.
- **Live-proef.** `scripts/verify-documentcijfers-live.sh` doet de volgende stappen in een
  wegwerpproject, met het volume `aimm-codex` gekoppeld:
  1. Ahold aanmaken en importeren, met één betaalde EODHD-request.
  2. Boekjaren en kwartalen 2024 en 2025 bevestigen, zoals `verify-f2.9-live.sh` dat doet.
  3. Het Q4 2025-rapport van Ahold Delhaize toevoegen vanaf de vaste URL
     `https://www.vfb.be/Media/Default/pdf/aholddelhaizeq42025summaryreport.pdf` (een kopie van
     het "Summary report, fourth quarter and full year 2025", 36 pagina's), met brontype
     `kwartaalbericht`. Het script controleert de SHA-256
     `175a4dce4ebf29a5ad50467077cfa7bab53be47db1d31c6e36f431d93959abbd`. Wijkt die af, dan stopt het
     script met een reden.
  4. Wachten op de figure-run.
  5. De waarden van Meetbare acceptatie 7 controleren en tonen.
  6. Controleren dat de JSON-uitvoer van de CLI geen toolaanroep bevat.
  Met `--keep` laat het script het wegwerpproject draaien en toont het de URL van het dossier.
  Met `--login` doet het script alleen dit: de image bouwen en `codex login --device-auth`
  interactief draaien met het volume `aimm-codex`.

## Meetbare acceptatie

1. Paginabinding:
   - een waarde wordt afgewezen als regellabel en getoonde tekst niet samen op één tekstregel
     van de genoemde pagina staan;
   - ze wordt ook afgewezen als de kolomkop, het schaalwoord (bij een schaal boven 1) of de
     valuta op die pagina ontbreekt.
   Voorbeeld: een pagina met "Net sales 100 120" en "Operating income 10". Het voorstel
   `Operating income` = `100` wordt afgewezen.
   Een pagina met "€m" en "Operating profit 120" levert met schaal miljoen 120000000 EUR. Een
   pagina met "CHF" en "Mio." levert een CHF-bedrag in miljoenen.
2. Getalnotatie:
   - `1,234` en schaal miljoen op een pagina met "€ million" wordt 1234000000;
   - `1.234,5` wordt 1234,5 maal de schaal;
   - `1,23` wordt 1,23 maal de schaal;
   - `(56)` is 56 bij een niet-negatief begrip en −56 bij een begrip met vrij teken;
   - `1 234,5` (ook met een vaste of smalle spatie) wordt 1234,5 maal de schaal;
   - `1'234` wordt 1234 maal de schaal;
   - `1,2,3` en `1 23` worden afgewezen.
3. Een waarde voor een niet-gevraagd begrip of een periode buiten de kalender wordt afgewezen.
4. Een documentwaarde zonder andere bron telt als volgt:
   - vier documentkwartalen die binnen hun marge (de som van hun halve afrondingseenheden en die
     van het jaar) optellen tot het ESEF-jaar, zijn `leidend`, ook als de EODHD-kwartalen afwijken;
   - een som die net buiten die marge valt, telt niet;
   - een documentjaar zonder andere bron is `leidend`;
   - een documentkwartaal dat afwijkt van EODHD zonder sluitende jaarsom, blijft `conflict`.
5. Herlezen:
   - run A maakt documentjaar X bruikbaar; run B levert niets voor X; X blijft dan dezelfde
     actieve waarneming;
   - een tweede run met een andere waarde voor X trekt de oude waarneming in en voegt de nieuwe
     toe, in één transactie;
   - een run die is ingehaald door een nieuwere start, wijzigt geen waarneming.
   Het bewaarde bewijs van een waarneming verandert niet door een nieuwe tekstextractie.
6. Een CLI-fout, time-out of ongeldige JSON geeft `mislukt` met reden. Er komt geen waarneming
   bij of af, en de HTTP-route geeft geen 500.
7. Live bij Ahold toont het script deze geaccepteerde waarden, met deze pagina's:
   - `underlying_bedrijfsresultaat` 2025-Q4 = 994000000 EUR, p. 6;
   - `underlying_bedrijfsresultaat` 2025 = 3734000000 EUR, p. 6;
   - `resultaat_voor_belasting` 2025-Q4 = 733000000 EUR, p. 13;
   - `operationele_kasstroom` 2025-Q4 = 2701000000 EUR, p. 17.
   `underlying_bedrijfsresultaat` 2025 is bruikbaar. Een andere waarde, periode of pagina laat
   het script falen.
8. De omgeving van het CLI-proces bevat geen database-URL, EODHD-sleutel, `AIMM_API_KEY` of ander
   AIMM-geheim. De CLI start read-only en zonder tools.

## Beoordeelbare acceptatie

- Bij elke automatische waarde opent de vindplaats de juiste pagina in de lezer, en die pagina
  toont de tabelregel.

## Beschermde invarianten

- Een automatische documentwaarneming bestaat alleen als op haar vindplaatspagina regellabel en
  getoonde tekst samen op één regel staan, met kolomkop, valuta en (bij een schaal boven 1) het
  schaalwoord. Uitgangen: een waarneming met haar bewijs, of een afwijzing met reden.
- Per document, begrip en periode is er hooguit één actieve automatische waarneming. Dit dwingt de
  use-case af.
- Een run trekt alleen een automatische waarneming in die ze door een andere waarde vervangt.
- De extractie roept geen leverancier en geen `WebSource` aan. Alleen de CLI spreekt de
  modelprovider aan.
- Een snapshot verandert nooit.
- Een handmatige keuze blijft boven automatische selectie gelden.

## Acceptatietest eigenaar

1. Erwin maakt eenmalig de login aan met `sh scripts/verify-documentcijfers-live.sh --login` op de
   branchcode. Verwacht: de CLI meldt een geslaagde login met het abonnement.
2. Draai `sh scripts/verify-documentcijfers-live.sh` op de branchcode. `EODHD_API_KEY` komt uit de
   bestaande omgeving. Verwacht: exit 0 en de waarden van Meetbare acceptatie 7.
3. Draai `sh scripts/verify-documentcijfers-live.sh --keep` en open de URL die het script toont.
   Open de vindplaats van `underlying_bedrijfsresultaat` 2025. Verwacht: de lezer toont p. 6 met
   de regel "Underlying operating income". Ruim daarna op met `sh scripts/verify-cleanup.sh --apply --max-age 0`.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- Kwartaalberichten en jaarverslagen zelf zoeken via gericht webonderzoek (keuze 4).
- Bruto schuld zonder leases: een eigen opdracht.
- Chat, worker, sessiehervatting en annulering (opdracht 15); Claude als tweede provider
  (opdracht 17).
- Eenmalige posten, segmentcijfers en capex naar onderhoud en groei (V*).
- OCR van scans.
