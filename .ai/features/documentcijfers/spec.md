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
live-proef.
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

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
  bruikbaar zijn. Die combinaties komen uit de catalogus en de actuele kalender. De invoer bevat:
  - per begrip de sleutel en de catalogusomschrijving, met de tekenafspraak;
  - de periodelabels met begin- en einddatum;
  - de paginateksten met hun nummer.
- **Antwoord van het model.** Per gevonden waarde levert het model:
  - begrip en periodelabel;
  - de getoonde tekst van het getal, zoals `1,234` of `(56)`;
  - de schaal: 1, duizend, miljoen of miljard;
  - het paginanummer.
- **Controle per waarde.** Evidence accepteert een waarde alleen als alles hieronder klopt:
  - begrip en periode zijn gevraagd;
  - de getoonde tekst staat op die pagina, na normalisatie van witruimte;
  - bij een schaal boven 1 staat het schaalwoord op die pagina, zoals `million`, `miljoen`,
    `mln`, `thousand`, `duizend`, `billion` of `miljard`;
  - de waarde past in het waarnemingscontract (`_check_observation`).
  De waarde is het getal uit de getoonde tekst maal de schaal, in de tekenafspraak van de
  catalogus. Een afgewezen waarde krijgt een korte reden in de run.
- **Opslag.** Een geaccepteerde waarde wordt een documentwaarneming met de pagina als vindplaats.
  De reden is "Automatisch uit document", met de run.
  - Een nieuwe migratie maakt de tabel voor figure-runs: document, status, start, einde, reden,
    CLI-versie, model en aantallen. De migratie geeft de waarneming ook een optionele run.
  - De modelaanroep loopt buiten een transactie. De run schrijft aan het einde in één transactie.
  - Alleen de laatst gestarte run van een document schrijft.
  - Een identieke actieve automatische waarneming (zelfde document, begrip, periode en waarde)
    blijft staan. Andere actieve automatische waarnemingen van dat document worden ingetrokken
    met de reden "vervangen".
- **Status.** Een run heeft de status `bezig`, `gereed` of `mislukt`; bij `mislukt` staat er een
  korte reden. Een mislukte run schrijft niets. Oorzaken zijn bijvoorbeeld een CLI-fout,
  ontbrekende login, time-out, ongeldige JSON of een document van meer dan 300.000 tekens. De run
  draait zoals de tekstextractie: als achtergrondtaak in het API-proces.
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
  wegwerpproject:
  1. Ahold aanmaken en importeren, met één betaalde EODHD-request.
  2. Het Q4 2025-persbericht van Ahold Delhaize toevoegen vanaf de URL in het script.
  3. Wachten op de figure-run.
  4. De regels van Meetbare acceptatie 7 tonen.

## Meetbare acceptatie

1. Een voorgestelde waarde waarvan de getoonde tekst niet op de genoemde pagina staat, wordt
   afgewezen. Dat geldt ook voor schaal miljoen zonder schaalwoord op die pagina. `1,234` met
   schaal miljoen op een pagina met "€ million" wordt 1234000000.
2. Een waarde voor een niet-gevraagd begrip of een periode buiten de kalender wordt afgewezen.
3. Een documentwaarde zonder andere bron telt als volgt:
   - vier documentkwartalen die binnen de marge optellen tot het ESEF-jaar, zijn `leidend`, ook
     als de EODHD-kwartalen afwijken;
   - een documentjaar zonder andere bron is `leidend`;
   - een documentkwartaal dat afwijkt van EODHD zonder sluitende jaarsom, blijft `conflict`.
4. Een tweede run met dezelfde uitkomst laat de bestaande waarnemingen staan. Een tweede run met
   een andere waarde trekt de oude waarneming in en voegt de nieuwe toe. Een run die is ingehaald
   door een nieuwere start, schrijft niets.
5. Een CLI-fout, time-out of ongeldige JSON geeft `mislukt` met reden. Er wordt niets geschreven,
   en de HTTP-route geeft geen 500.
6. De omgeving van het CLI-proces bevat geen database-URL, EODHD-sleutel of ander AIMM-geheim.
7. Live bij Ahold (Q4 2025-persbericht): het script toont geaccepteerde waarden met paginanummer
   voor ten minste `underlying_bedrijfsresultaat` 2025 en 2025-Q4, en voor
   `operationele_kasstroom` 2025-Q4. `underlying_bedrijfsresultaat` 2025 is bruikbaar.

## Beoordeelbare acceptatie

- Bij elke automatische waarde opent de vindplaats de juiste pagina in de lezer.

## Beschermde invarianten

- Een automatische documentwaarneming bestaat alleen als haar getoonde tekst (en bij een schaal
  boven 1 het schaalwoord) op haar vindplaatspagina staat. Uitgangen: een waarneming, of een
  afwijzing met reden.
- Per document, begrip en periode is er hooguit één actieve automatische waarneming. Dit dwingt de
  use-case af.
- De extractie roept geen leverancier en geen `WebSource` aan. Alleen de CLI spreekt de
  modelprovider aan.
- Een snapshot verandert nooit.
- Een handmatige keuze blijft boven automatische selectie gelden.

## Acceptatietest eigenaar

1. Erwin maakt eenmalig de login aan:
   `docker volume create aimm-codex`, daarna
   `docker compose run --rm -v aimm-codex:/home/app/.codex api codex login --device-auth`.
   Het pad en de servicenaam volgen de bouw; het verslag noemt het exacte commando. Verwacht: de
   CLI meldt een geslaagde login met het abonnement.
2. Draai `sh scripts/verify-documentcijfers-live.sh` op de branchcode. `EODHD_API_KEY` komt uit de
   bestaande omgeving. Verwacht: exit 0 en de regels van Meetbare acceptatie 7.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- Kwartaalberichten en jaarverslagen zelf zoeken via gericht webonderzoek (keuze 4).
- Bruto schuld zonder leases: een eigen opdracht.
- Chat, worker, sessiehervatting en annulering (opdracht 15); Claude als tweede provider
  (opdracht 17).
- Eenmalige posten, segmentcijfers en capex naar onderhoud en groei (V*).
- OCR van scans.
