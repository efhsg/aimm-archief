# Normen per analyse

**Doel** — Voor elk aandeel rekent een analyse met normen die vastliggen. De belegger heeft standaardnormen op
app-niveau. Die past hij aan in Beheer of bij de eerste analyse. Eigen normen voor één analyse geeft hij via een
variant. Een opgeslagen analyse, en elke variant daarvan, rekent met de normen die bij haar zijn vastgelegd. Een
latere wijziging van de standaard verandert die normen niet. Op het scherm ziet hij met welke normen een uitkomst
tot stand kwam.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en `coding-standards.md`. Bestaande routes
blijven in gebruik: `PUT beslisprofiel` en het variantverzoek. Er komt geen tweede route voor eigen normen, geen
nieuwe tabel en geen migratie. Het scherm volgt [ui.md](../../../../.claude/rules/ui.md). Ontwerp: [design.md](design.md).
Ahold Delhaize (`NL0011794037`) is proefgeval.

**Aanleiding** (Erwin, 8 december 2026). Normen zijn nu alleen in Beheer aan te passen. Een variant vult een
ongewijzigde norm aan uit het **actuele** beslisprofiel (`snapshotvariant.py`, `uitgangspunten` en de docstring).
Daardoor rekent een variant zonder melding met een andere norm dan zijn ouder als de standaard intussen veranderde.
**Besluit Erwin, 8 december 2026:** een variant legt de normen van de ouder vast.

## Resultaat

1. **Variant legt oudernormen vast.** Via **Nieuwe analyse** en `aimm analyse variant` geldt op hetzelfde of
   een ander snapshot per norm (`q`, `houdgrens`, `verliesbudget`, `concentratiegrens`):
   - Gaf de belegger een andere waarde dan de ouder, dan rekent de variant met die waarde. De herkomst is
     eigenaar, met de reden van de variant.
   - Anders rekent de variant met de opgeloste waarde van de ouder (`opgeloste_invoer.waarden`). De herkomst is
     die van de ouder (`opgeloste_invoer.herkomst`).

   Een ongewijzigde houdgrens die uit stond, blijft uit. Het actuele beslisprofiel speelt bij een variant geen rol
   meer. De docstring van `snapshotvariant.py` zegt dat ook.
2. **Samenvatting.** `AnalyseSamenvatting` krijgt `houdgrens` (Decimal of null), naast de bestaande `q`.
   Frontendtypen via `api-types.sh`.
3. **Eerste analyse.** In de kaart *Nog geen analyse* opent **Wijzigen** het blok *Standaardnormen wijzigen*,
   zoals in design.md. Het blok bewaart via `PUT beslisprofiel`, met dezelfde controles als Beheer. Zolang het
   blok open is, staat **Eerste analyse opstellen** uit. De eerste analyse leest daarna het profiel, zoals nu.
4. **Nieuwe analyse.** Wijkt de standaard af van de normen van de ouder, dan staan de regel ‘Standaard nu: …’ en
   de knop **Standaard overnemen** naast de kop Persoonlijke normen. De knop vult *Nieuw*. Elke overgenomen
   afwijking gaat met de verplichte reden mee in het variantverzoek, met expliciet `null` voor houdgrens ‘uit’.
5. **Gekozen analyse en Alle analyses.**
   - De uitkomstzin noemt een norm met herkomst eigenaar als ‘de koopnorm van deze analyse’, en zo ook voor de
     houdgrens.
   - Onder *Waarom deze uitkomst* staat de tabel *Norm · Waarde (%) · Herkomst*.
   - Alle analyses krijgt de kolom **Normen (q · houdgrens, %)**.
   - Alles volgens design.md.
6. **Wat Erwin ziet.** Bij de Ahold-ouder toont **Nieuwe analyse** ‘Standaard nu: …’ en **Standaard overnemen**.
   De ouder en de klaargezette variant tonen dezelfde q en houdgrens in **Alle analyses**. Bij de variant staat
   onder *Waarom deze uitkomst* bij elke norm ‘standaard’. Op het tweede dossier toont **Wijzigen** in
   *Nog geen analyse* de normen uit Beheer.

## Meetbare acceptatie

- `backend/tests/test_nieuwe_analyse_integration.py`:
  - Normaal geval: de ouder rekende met q 10% uit het profiel. Daarna wordt het profiel q 12%. Een variant zonder
    gewijzigde norm rekent met q 10%, met de herkomst van de ouder.
  - Faalgeval: een variant met q 11% en een reden rekent met 11%, met de herkomst eigenaar.
- `sh scripts/check.sh` slaagt, met de controle op frontendtypen.

## Beoordeelbare acceptatie

De kaart *Nog geen analyse*, het paneel Nieuwe analyse, de gekozen analyse en Alle analyses volgen design.md en
het canvas. Controle op 375 en 1280 px, licht en donker.
Na **Standaard bewaren** toont de kaart de nieuwe waarden en staan die ook in Beheer.

## Beschermde invarianten

- Een opgeslagen analyse rekent niet opnieuw en verandert niet. Een gewijzigde standaard raakt alleen analyses
  die daarna als eerste analyse ontstaan.
- De eerste analyse leest de normen uit het beslisprofiel, zoals nu. Het variantverzoek en `PUT beslisprofiel`
  houden hun vorm.
- Het blijft verboden dat de agent normen invult (`eerste_analyse.py`).

## Buiten deze opdracht

Eigen normen bij de eerste analyse zelf (die lopen via een variant), een geschiedenis van de standaard, en de
standaard wijzigen vanuit een variant.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie`

De stappentabel noemt `53-normen-per-analyse` bij `eersteanalyse` en `nieuweanalyse`. `nieuweanalyse` toetst
beide nieuwe varianten aan de actieve `CALCULATION_VERSION`. Na die stap gebruikt de proef een Ahold-ouder
met normen uit het profiel en zet via `PUT beslisprofiel` de standaard-q op de q van de ouderrun plus 0,02.
Daarna eist ze via de API:

- de samenvatting van de ouderrun geeft `q` en `houdgrens`;
- een variant zonder gewijzigde norm, met één gewijzigde kans en een reden, rekent met de `q` van de ouder,
  met de herkomst van de ouder.

De proef zet ook een tweede dossier zonder analyse klaar, met snapshot. Het log noemt per eis de uitkomst en
linkt naar de ouderrun, de variant en dat dossier. Erwin opent die links en ziet resultaat 6.
