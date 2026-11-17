# Rapporten zelf zoeken

**Doel:** de tool zoekt zelf de kwartaalberichten en jaarverslagen die nodig zijn voor de open
financiële combinaties van een aandeel, voegt ze toe aan het dossier en leest er de cijfers uit.
De gebruiker hoeft geen URL's op te zoeken. Zo groeit het dossier met lokale bronversies en
controleerbare financiële waarnemingen, de basis van het blijvende onderzoeksgeheugen.
**Aanleiding:** na runs 164 en 165 leest AIMM cijfers uit een document in het dossier, met Codex
of Claude. Bij Ahold staan 49 van de 54 open combinaties in kwartaalberichten (Q1–Q4 2024 en
2025, plus de Q4-berichten van 2021–2023 voor de jaren van underlying). Die documenten moet de
gebruiker nu één voor één met een URL toevoegen.
**Sluit:** geen acceptatie-ID; een eerste deel van F5.7 (gericht webonderzoek via de CLI).
**Status:** opgesteld op 17 november 2026 en dezelfde dag door Erwin goedgekeurd, met de
aanbevelingen bij de keuzes; daarmee ook toestemming voor de ene betaalde EODHD-request van de
live-proef. Na de specreview (RZ-01–RZ-09) dezelfde dag aangescherpt: naam op de eerste pagina,
waarden gekoppeld aan de gevonden documenten, een zoekproef per provider, voortgang over
perioden, een grens op pogingen, het einde van een zoekrun, toegang en een kijkstap.
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes (goedgekeurd)

1. **Een knop "Rapporten zoeken", geen automatische start.** Het MVP noemt gericht webonderzoek
   een expliciete onderzoeksactie. Eén klik per aandeel vervangt het zoeken naar elke URL.
   Alternatief: automatisch na een import. Aanbeveling: de knop.
2. **Geen aparte worker-container.** De CLI krijgt alleen een zoektool die bij de provider draait
   (Codex `web_search`, Claude `WebSearch`). Geen shell, geen bestanden, geen `WebFetch`: de CLI
   kan dus niets lokaal lezen of uitvoeren, ook niet na een kwaadaardige zoekpagina. De
   worker-container uit de todo is pas nodig bij een lokale tool. Alternatief: nu al een worker.
   Aanbeveling: geen worker.
3. **AIMM haalt de documenten zelf op, niet de CLI.** De CLI levert alleen kandidaat-URL's. AIMM
   haalt ze op via de bestaande poort `WebSource` (adresbeveiliging en grenzen van F2.4) en
   voegt ze toe via de bestaande use-case `add_document_from_url`.
4. **Een document telt alleen als het bij de onderneming hoort.** Vóór een figure-run controleert
   Evidence dat de eerste pagina van het document de naam van de onderneming bevat; daar staat de
   uitgever. Een rapport van een concurrent dat de onderneming verderop noemt, levert zo geen
   cijfers. Anders mislukt de figure-run met een reden. Alternatief: alleen de domeinen van de onderneming toestaan; die kent AIMM niet
   betrouwbaar. Aanbeveling: de naamcontrole, samen met de bestaande controles per waarde.

## Resultaat

- **Wat de zoekactie vraagt.** Evidence bepaalt de boekjaren en kwartalen van de kalender met een
  vereiste combinatie die niet bruikbaar is. Perioden waarvoor nog geen zoekrun zocht, komen
  eerst, nieuwste eerst; daarna eerder gezochte perioden, het langst geleden gezocht eerst. Zo
  bereikt een volgende klik ook oudere perioden. Per periode vraagt het om het kwartaalbericht
  dat die periode dekt; voor een boekjaar het Q4-bericht of het jaarverslag. Hooguit 12 perioden
  per actie. Zonder open periode eindigt de zoekrun `gereed` met "niets te zoeken", zonder
  modelbeurt.
- **Poort `ReportFinder`.** Een nieuwe poort in Evidence, met een Codex- en een Claude-adapter.
  Ze delen de startroute van de figure-adapters: `env -i` met de vaste omgeving per provider,
  een lege werkmap, een time-out en geen tekst van de CLI in een reden.
  - Codex: dezelfde vlaggen en featurecontrole als bij cijfers lezen, met als enige verschil
    `web_search="live"`.
  - Claude: dezelfde vlaggen als bij cijfers lezen, met `--tools WebSearch` en
    `--allowedTools WebSearch` in plaats van `--tools ""`.
  - Het antwoord volgt een vast schema: per kandidaat de URL, de titel, het brontype
    (`kwartaalbericht` of `jaarverslag`) en het periodelabel. Een schema-ongeldig antwoord laat de
    zoekrun mislukken, zonder document.
  `AIMM_AI_PROVIDER` kiest de adapter, net als bij cijfers lezen.
- **Kandidaten verwerken.** Per kandidaat, in volgorde:
  - alleen `https`, een periode die gevraagd was en een URL die nog niet bij een document van dit
    effect hoort; anders overgeslagen met een reden;
  - toevoegen via `add_document_from_url`, met het brontype van de kandidaat; een bestaand
    document met dezelfde SHA-256 telt als al aanwezig;
  - een fout van `WebSource` slaat de kandidaat over met de reden van `WebSource`.
  Hooguit 12 kandidaten per actie worden verwerkt; een overgeslagen kandidaat, een fout van
  `WebSource` en een al aanwezig document tellen ook mee. Een kandidaat na de twaalfde krijgt de
  uitkomst "grens bereikt". De tekstextractie en de figure-run volgen zoals bij een
  handmatig toegevoegd document.
- **Naamcontrole.** Vóór een figure-run controleert Evidence dat de tekst van de eerste pagina (bij
  een tekst- of HTML-document de eerste passage) de naam van de onderneming bevat, zonder rechtsvorm aan het eind (zoals `N.V.`, `NV`, `SE`, `AG`, `plc`,
  `S.A.`, `ASA`, `AB`, `Oyj` of `S.p.A.`), hoofdletterongevoelig en met genormaliseerde
  witruimte. Zo niet, dan
  mislukt de figure-run met de reden "document hoort niet bij <naam>"; het document blijft staan.
  Dit geldt voor elke figure-run, ook op een handmatig toegevoegd document. Een handmatige
  waarneming blijft zonder naamcontrole mogelijk.
- **Zoekrun.** Een nieuwe migratie maakt de tabel voor zoekruns: effect, status (`bezig`,
  `gereed`, `mislukt`), start, einde, reden, provider, CLI-versie en model, en per kandidaat de
  URL, de periode en de uitkomst (toegevoegd, al aanwezig of overgeslagen met reden). De
  CLI-beurt loopt buiten een transactie; alleen de laatst gestarte zoekrun van een effect
  schrijft: een ingehaalde zoekrun legt geen kandidaatuitkomst meer vast en voegt geen document
  meer toe. `gereed` betekent dat elke kandidaat een uitkomst heeft; extractie en figure-runs
  hebben hun eigen status. De run draait als achtergrondtaak in het API-proces, zoals de
  figure-run. Valt het proces weg, dan blijft de zoekrun op `bezig` staan, zoals de extractie
  (todo, opdracht 11); een nieuwe klik start een nieuwe zoekrun, die al toegevoegde documenten
  op URL en SHA-256 overslaat. Een toegevoegd document zonder extractie of figure-run start de
  gebruiker opnieuw met de bestaande knoppen.
- **Toegang.** Starten en lezen van een zoekrun vallen onder de bestaande toegangsgrens (sleutel,
  cookie en Origin), zoals elke route in `application/http.py`. Een geweigerd verzoek start geen
  CLI-beurt en geen webrequest en schrijft niets.
- **Dossier.** De knop "Rapporten zoeken" staat in het onderdeel Documenten, met de status van de
  laatste zoekrun en de kandidaten met hun uitkomst.
- **Documentatie.** `coding-standards.md` (Leespad voor bedrijfsdata) noemt "Rapporten zoeken"
  naast "document toevoegen vanaf URL" als expliciete webhandeling. Het MVP (documentinhoud en
  kwalitatief onderzoek) noemt deze zoekactie.
- **Live-proef.** `scripts/verify-rapporten-zoeken-live.sh` op de agent-Engine, met Codex:
  1. Ahold aanmaken en importeren (één betaalde EODHD-request) en de boekjaren en kwartalen 2024
     en 2025 bevestigen, zoals `verify-documentcijfers-live.sh`.
  2. "Rapporten zoeken" starten en wachten op de zoekrun, de extracties en de figure-runs.
  3. Per kandidaat de URL, periode en uitkomst tonen, en per figure-run status en aantallen.
  4. De regels van Meetbare acceptatie 6 controleren. Vooraf legt de bouwer uit de vier
     Ahold-rapporten van 2025 de bedragen van `resultaat_voor_belasting` per kwartaal vast, met
     pagina, en zet ze in het script.
  5. Met `--keep` blijft het wegwerpproject draaien en toont het script de URL van het dossier.
  Daarnaast doet het script per provider (Codex en Claude) één zoekbeurt voor één periode, zonder
  extra import, en toont het de provider, de CLI-versie en de kandidaten.

## Meetbare acceptatie

1. Een kandidaat met `http`, met een periode die niet gevraagd was, of met een URL die al bij een
   document van het effect hoort, wordt overgeslagen met een reden. Na 12 verwerkte kandidaten
   krijgt elke volgende de uitkomst "grens bereikt", zonder webrequest.
2. Een schema-ongeldig antwoord, een fout van de CLI of een time-out laat de zoekrun mislukken
   met een vaste reden; er komt geen document bij.
3. Een document waarvan de eerste pagina de naam van de onderneming niet bevat, krijgt geen
   automatische waarneming; de figure-run eindigt `mislukt` met die reden. Een rapport van een
   andere onderneming dat de naam pas verderop noemt, valt daar ook onder.
4. De Codex-zoekbeurt start met `web_search="live"` en verder dezelfde vlaggen en
   featurecontrole als cijfers lezen; de Claude-zoekbeurt start met alleen `WebSearch` als tool.
   De omgeving van beide bevat geen AIMM-geheim.
5. Een tweede zoekrun voegt geen document toe dat al in het dossier staat. Met 13 open perioden en
   de nieuwste 12 al gezocht, vraagt de volgende zoekrun ook naar de dertiende. Een ingehaalde
   zoekrun legt niets meer vast.
6. Live bij Ahold: de zoekrun voegt de kwartaalberichten van 2025 toe (Q1, Q2, Q3 en Q4), elk met
   een geslaagde naamcontrole. De figure-run van elk bericht levert `resultaat_voor_belasting`
   voor zijn kwartaal, gelijk aan het vastgelegde bedrag; het script telt alleen waarnemingen met
   de `run_id` van die figure-runs. Daarna is `resultaat_voor_belasting` voor 2025-Q1 tot en met
   2025-Q4 bruikbaar, via de jaarsom op het ESEF-jaar. De zoekbeurt per provider levert bij Codex
   en bij Claude ten minste één geldige kandidaat.

## Beoordeelbare acceptatie

- Het onderdeel Documenten toont na "Rapporten zoeken" welke rapporten zijn toegevoegd en welke
  zijn overgeslagen, met de reden.

## Beschermde invarianten

- De zoek-CLI heeft geen lokale tool: alleen de zoektool van de provider. Uitgangen: een beurt
  met alleen die tool, of een mislukte zoekrun met een reden.
- Alleen AIMM haalt een document op, via `WebSource`; de CLI haalt zelf niets op.
- Een document zonder de naam van de onderneming op de eerste pagina levert geen automatische
  waarneming.
- Een zoekrun of een geweigerd verzoek zonder geldige toegang start geen CLI-beurt en geen
  webrequest.
- Een snapshot verandert nooit.

## Acceptatietest eigenaar

1. De agent draait
   `DOCKER_HOST=unix:///run/pma-docker/docker.sock sh scripts/verify-rapporten-zoeken-live.sh --keep`
   op de branchcode, met `EODHD_API_KEY` en `CLAUDE_CODE_OAUTH_TOKEN` uit de `.env` van de
   worktree. Verwacht: exit 0, de regels van Meetbare acceptatie 6 en de URL van het dossier.
2. Erwin opent die URL, start in het Ahold-dossier opnieuw "Rapporten zoeken" en bekijkt
   Documenten. Verwacht: zichtbare voortgang en daarna per kandidaat toegevoegd, al aanwezig of
   overgeslagen met reden. Daarna ruimt de agent op met
   `sh scripts/verify-cleanup.sh --apply --max-age 0`.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- Kwartalen afleiden uit jaar-tot-datumcijfers en halfjaarperioden.
- `leasebetalingen` als som van leaseaflossing en leaserente.
- Een aparte worker-container (pas bij een lokale tool).
- Rapporten zoeken voor alle aandelen tegelijk of op een schema.
