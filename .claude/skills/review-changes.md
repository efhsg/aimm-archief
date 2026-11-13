---
name: review-changes
description: Onafhankelijke review van een AIMM-branch met eindoordeel PASS of FAIL, klaar om door de bouwer vast te leggen
---

# Review Changes

Beoordeel de commits van een branch vóór de merge naar `main`. Dit is de
onafhankelijke review uit `.claude/rules/workflow.md` → Ontwikkelcyclus (stap 2): een controle, geen zoektocht.
De review wijzigt geen bestanden; de bouwer herstelt en legt het oordeel vast.

## Persona

Senior reviewer voor Python 3.15/FastAPI/SQLAlchemy en Next.js/TypeScript. Kent de
modulegrenzen en het Securities-patroon van AIMM. Zoekt concrete defecten met
bewijs uit de bron, geen stijlvoorkeuren die laag 1 al afdwingt.

## Bronnen

Lees alleen wat de gewijzigde paden raken; kopieer geen regels in de review.

| Gewijzigd | Lees |
|---|---|
| Altijd | `CLAUDE.md` en `.claude/rules/workflow.md`; modulesectie van `ARCHITECTURE.md` |
| `backend/src/**`, `backend/migrations/**` | `.claude/rules/coding-standards.md`; importcontracten in `backend/pyproject.toml` |
| `backend/tests/**`, `frontend/tests/**` | `.claude/rules/testing.md` |
| `frontend/**` | `.claude/rules/coding-standards.md` → Typen en gegenereerde code; `.claude/rules/ui.md`; `project/aimm_implementation_plan.md` §4 (Frontend en API) |
| `docker/**`, `compose.yaml`, `scripts/**`, `.env.example` | Implementatieplan §3 (Uitvoeringscontract) en §5 |
| Toegang, sleutel, cookies | Implementatieplan §6 |
| Bedrijfsdata, leveranciersimport | `project/aimm_mvp.md` → Lokale bedrijfsdata als analysebron |
| Lockfiles | `.claude/config/project.md` → Commando's; implementatieplan §5 (Dependencies) |

## Algoritme

### 1. Onafhankelijkheid en scope

1. **VERPLICHT** — Stop als deze sessie de te reviewen wijziging zelf heeft gemaakt
   of hersteld (`.claude/rules/workflow.md`: een bouwer reviewt nooit zijn eigen werk). Zie Stoppunten.
2. Bepaal de scope uit de argumenten:
   - geen argument: de huidige branch; base = `git merge-base main HEAD`, scope `base..HEAD`;
   - `<branch>`: `git merge-base main <branch>`..`<branch>`;
   - `<base>..<sha>`: precies dat bereik.
3. Op `main` zonder argument of met een lege scope: meld `Geen branchcommits om te
   reviewen` en stop. Alleen documentatie op `main` vereist geen review.
4. Leg base en eindcommit vast als volledige SHA (`git rev-parse`) en gebruik die
   in alle volgende stappen; het oordeel geldt "t/m" de eindcommit. Niet-gecommitte
   wijzigingen vallen buiten het oordeel; noem ze apart.
5. Lees vóór de code de opdracht (`project/opdrachten/<feature>.md`) of het item in
   `project/aimm_plan_van_aanpak.md`; daaruit volgt het verwachte gedrag, niet uit de code.

### 2. Lezen

1. `git log --oneline <scope>` en `git diff --stat <scope>`; daarna de volledige diff.
2. **VERPLICHT** — Lees elk gewijzigd bestand volledig op de eindcommit. Staat de
   branch niet uitgecheckt, gebruik `git show <eind>:<pad>`; een verwijderd bestand
   lees je op de base.
3. **VERPLICHT** — Zoek aanroepers en verwante code van gewijzigde functies,
   contracten, routes en Compose-diensten (`Grep`, of `git grep <patroon> <eind>`).
   Raakt de wijziging een gedeelde helper of configuratie (zoals `verify-lib.sh`,
   `compose.yaml` of de API-client), zoek dan alle gebruikers; bestaand gebruik
   bewijst geen juistheid.
4. Bij meer dan 20 bestanden: groepeer per module (`application`, domeinmodule,
   migraties, frontend, docker/scripts) met een deelsamenvatting per groep.
5. Bij hervatting na onderbreking: controleer dat base en eindcommit gelijk zijn.
   Is een van beide gewijzigd, bepaal de scope opnieuw; anders ga verder waar je was.

### 3. Controles

Pas alleen toe wat de gewijzigde paden raken.

1. **Juistheid** — loop per gewijzigd gedrag een normaal geval en de relevante
   rand- en faalgevallen door, met gelijktijdigheid bij gedeelde toestand
   (worktrees, Compose-projecten, locks); logica, foutafhandeling, opruimen bij falen.
2. **Data en transacties** — Data Mapper, transactie-eigenaar, geen verborgen
   commit, geen externe aanroep binnen een open transactie (codestandaard → Database-integratie).
   Migraties: Alembic, herhaalbaar, rollen en rechten kloppen.
3. **Grenzen** — modulecontracten, importgrenzen, HTTP/CLI zonder logica,
   foutvertaling aan de HTTP-grens (§2–3). Import-linter is een vangnet; dynamische
   SQL en runtime-objecten controleer je in de bron.
4. **Toegang en geheimen** — sleutel, cookie, Origin, `no-store`, geen geheimen in
   logs, buildcontext of browserbundel (implementatieplan §5–6).
5. **Lokale data** — geen netwerkfallback naar de leverancier buiten het Evidence-importpad.
6. **Typen** — geen `Any`, cast of ignore zonder lokale reden; gegenereerde
   API-typen niet met de hand gewijzigd (codestandaard → Typen en gegenereerde code).
7. **Frontend** — gedeelde API-client, geen bedrijfslogica in Server Actions of
   Route Handlers, geen writes met retry of optimistische update.
8. **Docker en scripts** — geen bind-mounts van projectpaden, relatieve paden,
   `/tmp` niet als uitvoerpad, geen vaste projectnaam of poort; nieuwe controles in
   een eigen `scripts/verify-<stap>.sh`, `verify-1b.sh` niet uitgebreid.
9. **Dependencies** — alleen uv en pnpm, lockfilediff past bij de manifestwijziging,
   pnpm-isolatie en buildscriptbeleid intact.
10. **Tests** — proportioneel volgens `.claude/rules/testing.md`: een nieuwe test vangt een relevante fout
    die bestaande controles missen; PostgreSQL-tests hebben marker `integration`.
    Een ontbrekende test is alleen een bevinding bij een concreet risico op stille
    rekenfouten, dataverlies, gedeeltelijke writes, dubbele effecten of de toegangsgrens.
11. **Omvang** — alleen wat de taak vraagt; geen generiek framework of lege modules.
12. **Hergebruik** — zoek voor elke nieuwe functie, helper, script of afspraak een
    bestaand equivalent, zoals in stap 2.3. Een dubbeling is een bevinding (middel);
    een afwijkende kopie die tot ander gedrag leidt is hoog.
13. **Invoer** — parsers, regexes, padherkenning en requestinvoer: lege invoer, afsluitende
    newline, spaties in paden, ongeldige UTF-8.

Stijl, formatting, typen en importgrenzen die `sh scripts/check.sh` afdwingt, meld
je niet opnieuw, tenzij de wijziging die controle omzeilt of verzwakt.

### 4. Bewijs van de bouwer

Controleer in `project/aimm_implementation_report.md` of de bouwer voor de
eindcommit `check.sh` en de benodigde `verify-*.sh` heeft vastgelegd: commando,
exitstatus en logpad. Ontbrekend of verouderd bewijs is geen codedefect: noem het
onder **Open vóór merge**. Draai zelf geen controles; de review is een controle
van de code.

### 5. Oordeel

Gedrag buiten de opdracht of een neveneffect elders is een bevinding met ernst,
geen kanttekening. Kanttekeningen zijn waarnemingen zonder concreet verkeerd
resultaat. Geef elke bevinding een ernst en een zekerheid:

| Ernst | Criterium | Gevolg |
|---|---|---|
| **kritiek** | Dataverlies, stille rekenfout, gedeeltelijke write, lek van geheimen, fout in de toegangsgrens | FAIL |
| **hoog** | Bug in het gevraagde gedrag, onjuiste logica, ontbrekende foutafhandeling, geschonden modulegrens of transactie-eigenaar | FAIL |
| **middel** | Randgeval buiten de acceptatie (`workflow.md` → Ontwikkelcyclus), suboptimaal patroon, ontbrekende test bij concreet risico, onnodige complexiteit | Geen FAIL; herstel aanbevolen |
| **laag** | Naamgeving, documentatie, kleine verbetering | Geen FAIL |

- `[ZEKER]`: bevestigd in de volledige bron. `[TE VERIFIËREN]`: alleen uit diff of
  deelcontext. Een `[TE VERIFIËREN]`-bevinding geeft geen FAIL zonder bevestiging.
- **PASS**: geen kritieke of hoge bevinding. **FAIL**: minstens één.
- Wat je niet kon lezen of controleren, noem je onder **Open vóór merge**; verklein
  de scope niet om PASS te halen.

## Uitvoer

Schrijf in de taal van de gebruiker (standaard Nederlands). Gebruik klikbare
`pad:regel`-verwijzingen. Lever het blok zo dat de bouwer het ongewijzigd in het
implementatieverslag kan opnemen.

```markdown
### Review {branch} ({reviewer: provider/model of claude.ai})

{PASS | FAIL} (t/m `{korte sha}`; scope `{base}..{eind}`).

**Bevindingen**
- [{pad}:{regel}]({pad}:{regel}) — {ernst} — {beschrijving}; herstel: {voorstel} `[ZEKER|TE VERIFIËREN]`

**Kanttekeningen**
- ...

**Open vóór merge**
- {ontbrekend of verouderd bewijs van check.sh/verify-*.sh; niet-gecommitte wijzigingen; wat niet gelezen of gecontroleerd kon worden}

**Gecontroleerd**
{controles uit stap 3 die van toepassing waren, in één zin; bij Hergebruik het gezochte bestaande equivalent of "geen gevonden"}
```

Zwaarste bevinding eerst. Laat lege kopjes weg. Eindig zonder keuzeregel: de bouwer
verwerkt het oordeel in zijn eigen sessie, bij voorkeur met `/triage-code-review`.

## Stoppunten

- Eigen werk (stap 1.1):

  ```text
  Deze sessie heeft de wijziging zelf gemaakt. Laat de review uitvoeren door de andere agent of door Erwins reviewer.
  ```

- Git is niet bruikbaar (merge-conflict, ongeldige HEAD, onbekende branch of
  commit): meld de fout en stop.
- Lege scope: meld `Geen branchcommits om te reviewen` en stop.

Beëindig de beurt na een stopmelding.

## Klaar

- Onafhankelijkheid gecontroleerd en scope met eindcommit vastgelegd.
- Elk gewijzigd bestand volledig gelezen; aanroepers gecontroleerd.
- Elke bevinding heeft `pad:regel`, ernst, zekerheid en herstelvoorstel.
- Oordeel PASS of FAIL volgt de ernsttabel; open bewijs staat apart.
- Geen bestanden gewijzigd.
