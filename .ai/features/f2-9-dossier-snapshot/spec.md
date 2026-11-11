# F2.9 dossier: snapshot — Snapshots maken en lezen in de browser

**Status:** opgesteld op 10 november 2026, door de auteur herzien op 11 november na triage
van ESEF leidend; ter beoordeling door Erwin. Start na de release van
[ESEF leidend](../.archive/esef-leidend/spec.md). [Bevestiging in het dossier](../.archive/f2-9-dossier-bevestiging/spec.md)
is al gereleased. De [todo](../../../project/aimm_todo.md) beheert de bouwvolgorde.
**Plan:** [plan van aanpak §5, F2.9](../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import).
**Aanleiding:** [keuze en snapshot](../.archive/f2-9-keuze-snapshot/spec.md) leverde
onveranderlijke snapshots via de CLI. De use-cases `make_snapshot`, `snapshots` en `snapshot`
bestaan in `application/use_cases.py`. Met deze spec zijn waarneming, keuze en snapshot in het
dossier te bedienen; import en kalender blijven via de CLI lopen.
**Bronnen:** [canonical-validatie §4](../../../project/aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur)
punt 10 (Snapshot); [§5 Volledigheidscontrole](../../../project/aimm_canonical_validatie.md#5-volledigheidscontrole-f27);
[codestandaard](../../../.claude/rules/coding-standards.md); [testing](../../../.claude/rules/testing.md).
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager);
de voortgang staat alleen in de todo.

## Keuzes ter beoordeling

1. **Vindplaats als tekst.** Het detail van een snapshot toont de vindplaats zoals die bij het
   vastleggen werd bewaard (bronpad), zonder link naar de lezer. Een document kan sindsdien
   zijn gewist; het snapshot blijft dan toch leesbaar.
2. **Nieuwste eerst** gebeurt in de route; de use-case blijft oudste eerst leveren.
3. **Acceptatie via de bestaande live-proef**, aangevuld met de snapshotroutes, en een
   browsercontrole als stap 2 van de Acceptatietest eigenaar.
4. **Snapshots horen bij de onderneming**, zoals de opslag en `Evidence.snapshot` nu al
   doen. Elk effect van dezelfde onderneming toont dezelfde snapshots; isolatie per effect
   vraagt een eigen productbesluit.
5. **De bronregel staat vast.** Gebruik de door ESEF leidend gebouwde inhoud, inclusief
   controles en bronregelversie. Deze spec wijzigt bronselectie of opslagbetekenis niet.

## Resultaat

In het dossier staat een onderdeel **Snapshots**. De eigenaar maakt daar een snapshot met een
peildatum, ziet de lijst en opent een snapshot met zijn waarden, herkomst en
volledigheidscontrole. Alles is lokaal en een snapshot verandert nooit.

### 1. HTTP

Nieuwe routes onder `/api/v1/securities/{security_id}/snapshots`, met dezelfde toegang als de
bestaande routes. Ze delegeren aan de bestaande use-cases.

- `POST` met optioneel `reference_date` (standaard vandaag): `201` met het snapshot als het
  nieuw is, `200` met het bestaande snapshot bij dezelfde inhoud. Een peildatum in de toekomst
  geeft `422` met de melding van de use-case; er is niets opgeslagen.
- `GET`: de snapshots van het aandeel, nieuwste eerst, met ID, peildatum, catalogusversie,
  uitkomst (`volledig` of `onvolledig`), aantal afwijkingen en vastlegmoment.
- `GET /{snapshot_id}`: het snapshot met:
  - per opgenomen waarde: begrip, periode of datum, waarde, eenheid, valuta, herkomst
    (`bevestigd` voor automatische opname met de dragende bronwaarden en hun vindplaats,
    of `keuze` met keuze-ID en reden) en
    of een documentwaarde de waarde draagt;
  - de opgeslagen bronregelversie en controle-uitkomsten, indien aanwezig; oude snapshots
    zonder deze metadata blijven leesbaar zonder herberekening;
  - de volledigheidscontrole: uitkomst en per vereiste combinatie begrip, verplichting,
    status, periode of datum, waarde en redenen.
- **Fouten.** Onbekend effect, onbekend snapshot of een snapshot van een andere onderneming:
  `404`. Een snapshot van een ander effect van dezelfde onderneming is gewoon leesbaar.

### 2. Onderdeel Snapshots

- **Maken:** een datumveld (standaard vandaag) en de knop **Snapshot maken**. Bij het
  datumveld staat dat de peildatum bepaalt welke perioden de volledigheidscontrole vraagt; het
  snapshot gebruikt de huidige bevestiging en keuzes, ook bij een eerdere peildatum. Het resultaat
  zegt "nieuw" of "bestond al", met de uitkomst en het aantal afwijkingen. Een weigering staat
  als melding bij het formulier.
- **Lijst:** peildatum, catalogusversie, uitkomst, aantal afwijkingen en vastlegmoment;
  nieuwste eerst. Een klik opent het detail.
- **Detail:**
  - de opgenomen waarden, exact met cijfergroepering, met herkomst: bij `bevestigd` de
    dragende bronwaarden met vindplaats, bij `keuze` de reden. Toon bij bronregelversie
    `esef-leidend-1` en automatische ESEF-opname **ESEF automatisch**. De opslagcode
    `bevestigd` beweert geen onafhankelijke tweede bron;
  - documentonderbouwing zoals opgeslagen; ESEF zonder document is daarmee niet ongeldig;
  - bronregelversie en controles met uitkomst, verschil, tolerantie en reden. Een mislukte
    broncontrole met een bruikbare documentgedragen waarde blijft herkenbaar;
  - de volledigheidscontrole, gegroepeerd per status (`beschikbaar`, `ontbrekend`,
    `conflicterend`, `ongeldig`), ingeklapt behalve de afwijkingen, met de redenen.
- Een snapshot heeft geen bewerk- of verwijderknop.

### 3. Live-proef

`scripts/verify-f2.9-live.sh` bouwt voort op de gereleasete ESEF-proef. Gebruik dezelfde
peildatum 2026-03-31 en hetzelfde wegwerpproject, zonder extra leveranciersrequest.
Na de bestaande CLI-stappen, via de API:

- `POST` geeft `200` en het ID van het laatste CLI-snapshot met dezelfde inhoud;
- `GET` geeft dezelfde snapshots als de CLI, nieuwste eerst; gebruik geen vast aantal dat
  van de eerdere correctiestappen afhangt;
- het detail van het laatste snapshot bevat automatische `netto_omzet` 2024 van
  89356000000 EUR, opslagherkomst `bevestigd` en ESEF als dragende bron. Het EODHD-verschil
  maakt geen documentkeuze nodig. Resultaat vóór belasting 2025 is na intrekken van de
  afwijkende waarneming weer 2895000000 EUR uit ESEF, zonder documentonderbouwing;
- het eerdere correctiesnapshot houdt `resultaat_voor_belasting` 2025 = 2895000001 EUR,
  herkomst `keuze` en reden "Proef: documentcorrectie". De uitkomst en metadata komen exact
  overeen met de CLI-uitlezing; de snapshots blijven `onvolledig` door resterende lacunes;
- `POST` met een peildatum in de toekomst geeft `422`; de lijst verandert niet;
- `GET /{id}` met een onbekend ID geeft `404`.

### 4. Documentatie

- De README beschrijft het onderdeel Snapshots in het dossier, naast de CLI.
- ARCHITECTURE.md noemt de snapshotroutes bij Evidence.

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0 (`LAAG 1 GESLAAGD`), inclusief de
   OpenAPI-driftcontrole; `docker compose run --build --rm test` eindigt met exit 0; de
   controles uit `sh scripts/verify-select.sh` eindigen met exit 0.
2. **HTTP** (integratie, fixtures zonder netwerk): maken geeft `201`, opnieuw maken zonder
   wijziging `200` met hetzelfde ID; een peildatum in de toekomst geeft `422` zonder nieuw
   snapshot; de lijst staat nieuwste eerst; het detail bevat waarden, herkomst en
   volledigheidscontrole, bronregelversie en controles. Een oud snapshot zonder nieuwe metadata
   blijft leesbaar; een automatisch ESEF-snapshot krijgt geen extra documenteis.
   Een snapshot gemaakt via effect A is via effect B van dezelfde
   onderneming te lezen, met hetzelfde ID en detail; via effect C van een andere onderneming
   geeft het `404`, net als een onbekend ID. Een gekozen documentwaarde 9007199254740993.25 EUR
   staat in het detail met alle cijfers, ook als bronwaarde. Toegang zoals in [bevestiging in het dossier](../.archive/f2-9-dossier-bevestiging/spec.md#1-http):
   zonder geldige toegang `401` op elke route; `POST` met sessiecookie en verkeerde of
   ontbrekende Origin `403`, zonder `application/json` `415`, telkens zonder snapshot; een
   GET met sessiecookie en een Bearer-request zonder Origin slagen.
3. **Leespad:** de drie routes met geblokkeerd netwerk geven nul requests.
4. Keuze en snapshot via de CLI en de bevestigingsroutes behouden het in ESEF leidend
   vastgelegde gedrag; deze spec voegt alleen bediening en uitlezing toe.
5. **Korte browsercontrole** ([testing](../../../.claude/rules/testing.md#proportioneel-testen)):
   de bouwer voert stap 2 van de Acceptatietest eigenaar uit in een wegwerpproject van de
   branch. Het verslag noemt per handeling de uitkomst.

## Beoordeelbare acceptatie

- De routes vertalen alleen; snapshotinhoud, ontdubbeling en uitkomst komen uit Evidence.
- Het scherm berekent geen uitkomst, controle of bronselectie zelf. Het presenteert de
  opgeslagen gegevens en maakt `bevestigd` niet gelijk aan documentonderbouwing.
- Waarden gaan als decimale tekst door API en browser; de weergave groepeert cijfers zonder
  omzetting naar een JavaScript-getal, zodat geen cijfer of decimaal wegvalt.
- Transporttypen in de frontend zijn gegenereerd uit OpenAPI.
- Tests toetsen de vertaling en de weigering zonder opslag, geen regels die de integratietests
  van run 115 al dekken.

## Beschermde invarianten

- Een snapshot verandert nooit; er komt geen bewerk- of wisroute. Schema `evidence` krijgt
  geen migratie.
- Geen route of scherm doet een request naar een leverancier of register.
- Onbekend blijft onbekend: geen nul, standaardvaluta of afgeleide periode.
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd.

## Acceptatietest eigenaar

1. Draai in de werkboom van de deliverybranch, met `EODHD_API_KEY` in de omgeving:

   ```bash
   sh scripts/verify-f2.9-live.sh
   ```

   Verwacht: exit 0 en `VERIFICATIE GESLAAGD`. Het log bevat de bronversie (begin en einde
   gelijk, werkboom schoon), de stappen uit Resultaat §3 met hun status, en "Sleutel niet
   gevonden".

   Deze stap doet dezelfde ene betaalde EODHD-request als de bestaande proef; andere betaalde
   aanroepen niet.

2. **Browsercontrole** in de acceptatieomgeving van de branch (`ACCEPTANCE_URL`, het
   Compose-project van de werkboom). Geen sleutel en geen betaalde request.
   1. Bereid het dossier voor met het live verify-script, in de werkboom van de branch en
      in een schone acceptatieomgeving (na `.promptmanager/acceptance-start.sh`):

      ```bash
      sh scripts/verify-f2.9-acceptance-live.sh
      ```

      Verwacht: exit 0, `INRICHTING GESLAAGD` en `DOSSIER=<ACCEPTANCE_URL>/aandelen/<effect-id>`.
      Het script richt in het Compose-project van de werkboom, uit gratis openbare bronnen,
      Ahold Delhaize in met LEI 724500C9GNBV20UYRX36 (bevestigd via de rapportage-identiteit),
      ESEF-filing 23719, boekjaren 2025 en 2024, en het jaarverslag vanaf de URL van
      [bevestiging in het dossier](../.archive/f2-9-dossier-bevestiging/spec.md#acceptatietest-eigenaar)
      stap 2.4 (extractie gereed). Het weigert in de hoofdmap en voor aimm-dev, en maakt
      geen waarneming, keuze of snapshot. Open daarna de `DOSSIER`-URL in de browser.
   2. Leg in Bevestiging de waarneming `resultaat_voor_belasting` 2025 vast
      (2895000001 EUR, pagina 3) en kies de documentwaarde met reden "Proef".
      Leg voor `netto_omzet` geen waarneming of keuze vast; ESEF telt automatisch.
   3. Open Snapshots en maak een snapshot met de peildatum van vandaag. Verwacht: "nieuw",
      uitkomst `onvolledig` met het aantal afwijkingen, en de uitleg bij het datumveld.
   4. Maak opnieuw een snapshot met dezelfde peildatum. Verwacht: "bestond al", hetzelfde
      snapshot; de lijst heeft één regel.
   5. Open het detail. Verwacht: `netto_omzet` 2024 `89.356.000.000 EUR` met herkomst
      `bevestigd`, de aanduiding **ESEF automatisch**, ESEF als dragende bron en geen
      documentonderbouwing; `resultaat_voor_belasting` 2025
      `2.895.000.001 EUR` met herkomst `keuze` en reden "Proef"; de volledigheidscontrole
      gegroepeerd per status, met alleen de afwijkingen open. Bronregelversie en
      controle-uitkomsten zijn terug te lezen.
   6. Maak een snapshot met een peildatum in de toekomst. Verwacht: een melding; de lijst
      heeft nog één regel.
   7. Verwijder in Documenten het jaarverslag met **Verwijderen** en daarna **Definitief
      verwijderen**. De waarneming uit 2.2 verwijst ernaar, dus de API trekt het document in.
      Verwacht: de melding "… is ingetrokken: een waarneming verwijst ernaar. Het blijft in
      het dossier en te lezen."; het document staat nog in de lijst met "Ingetrokken op …",
      zonder knop **Verwijderen**, en de leesweergave opent nog. Dit is de open browsercontrole
      uit [handmatige waarneming](../.archive/f2-9-waarneming/implementation/report.md#open).
   8. Open opnieuw het detail van het snapshot uit 2.3. Verwacht: dezelfde inhoud als in 2.5,
      met de vindplaats van `resultaat_voor_belasting` 2025 als tekst (keuze 1).

Akkoord als stap 1 exit 0 geeft en elke handeling van stap 2 de verwachte uitkomst heeft.
Ontbreekt de sleutel in de omgeving van de acceptatieproef, dan blijft stap 1 open en draait
Erwin dit ene commando zelf in de werkboom van de branch.

## Buiten deze opdracht

- Een snapshot gebruiken in een analyse (fase 3).
- Twee snapshots vergelijken.
- Beschikbaarheid op de peildatum: een waarde die na de peildatum is gepubliceerd of
  vastgelegd, telt nog mee (zie [keuze en snapshot](../.archive/f2-9-keuze-snapshot/spec.md#buiten-deze-opdracht)).
- Een link van een vindplaats in een snapshot naar de lezer.
- Invoer voor tekst, reeksen, per-aandeelwaarden en verhoudingen in het snapshot.
