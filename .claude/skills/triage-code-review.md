---
name: triage-code-review
description: Beoordeel een externe codereview van een AIMM-branch kritisch tegen code en afspraken en herstel alle geldige punten
---

# Triage Code Review

Verwerk een externe codereview (`/review-changes` uit een andere sessie). Toets elk
punt aan de code en de AIMM-afspraken, lever een triageverslag en herstel daarna
alle geldige punten op de branch. Dit is stap 3 van `.claude/rules/workflow.md` →
Ontwikkelcyclus. De classificatie (stap 1–5) wijzigt nog geen code.

## Persona

Bouwer en senior Python/TypeScript-ontwikkelaar die kritisch leest. Neem geen
reviewpunt zonder bewijs over: de reviewer kan zich vergissen, een oudere commit
lezen of conventies van een ander project toepassen.

## Bronnen

Gebruik de brontabel in `.claude/skills/review-changes.md` → Bronnen voor de
gewijzigde paden. Bij strijd geldt de documenteigenaar uit
`project/aimm_implementation_plan.md` §1; kopieer geen regels in het verslag.

## Algoritme

### 1. Ontleden

1. Haal elk afzonderlijk punt uit de reviewtekst. Noteer per punt: bestand en regel,
   bewering, voorgestelde ernst, en of het een defect, ontbrekend bewijs,
   gebruikersbesluit of informatie is. Bij `/review-changes`: **Bevindingen** en
   **Kanttekeningen** zijn betwiste punten, **Open vóór merge** bekende open punten,
   **Gecontroleerd** context.
2. Noteer het eindoordeel (PASS/FAIL) en de commit waarop de review slaat ("t/m `<sha>`").
3. Is de tekst geen herkenbare review: zie Stoppunten. Een PASS zonder punten is
   geen lege review: ga door met status GEEN HERSTEL.

### 2. Context

1. Bepaal de branch en scope: `git branch --show-current`,
   `git merge-base main HEAD` en `git log --oneline <base>..HEAD`.
2. Vergelijk de gereviewde commit met `HEAD`. Is `HEAD` nieuwer, toets elk punt
   tegen de actuele code en noem dat verschil in het verslag.
3. Lees `project/aimm_todo.md` en het betrokken deel van
   `project/aimm_implementation_report.md`: een punt kan al als open punt bekend zijn.
4. Bij hervatting na onderbreking: controleer reviewtekst en `HEAD`; ga verder bij
   het eerste nog niet geclassificeerde punt. Tijdens Herstel toont `git log` welke
   punten al hersteld zijn.

### 3. Toetsen per punt

**VERPLICHT** voor elk punt, vóór de classificatie:

1. Lees het genoemde bestand volledig. Bestaat de code in de beschreven vorm?
2. Is de bewering technisch juist? Volg aanroepers en verwante code.
3. Past het voorstel bij de AIMM-afspraken, of botst het ermee?
4. Bij een geldig punt: bepaal ernst en moeite.

Een punt dat je niet kunt toetsen, zet je onder **Informatie en bekende open punten**
met wat ontbreekt; ga door met het volgende punt.

### 4. Classificeren

Elk betwist punt is **afgewezen** of **geldig**, nooit beide. Al bekende open
punten, gebruikersbesluiten en feitelijke notities staan apart onder
**Informatie en bekende open punten**, met bron en volgende eigenaar.

#### Redenen voor afwijzing

| Reden | Wanneer |
|---|---|
| **Feitelijk onjuist** | De reviewer leest de code verkeerd of doet een onjuiste technische bewering |
| **Al opgevangen** | Elders in de code geregeld (noem de plek) |
| **Strijdig met AIMM-afspraak** | Het voorstel botst met een eigenaardocument (noem document en paragraaf) |
| **Verouderde verwijzing** | De code is sinds de gereviewde commit gewijzigd of verdwenen |
| **Afgedwongen door laag 1** | ruff, mypy, import-linter, `tsc`, ESLint of de API-typecontrole in `scripts/check.sh` vangt dit al, en `check.sh` is groen op de actuele HEAD |
| **Door bibliotheek geregeld** | SQLAlchemy, Pydantic, FastAPI of React regelt dit al aantoonbaar |
| **Buiten scope of schaal** | Niet gevraagd door de taak, of extra infrastructuur zonder concreet risico (`CLAUDE.md` → Projectschaal: bouw alleen wat de taak vraagt) |

#### Voorbeelden van afwijzing

> Reviewer: "Maak per tabel een repositoryinterface en een Unit of Work."
> Toets: codestandaard → Houd de uitwerking klein; → Referentiepatroon: geen generiek
> repository- of Unit of Work-framework. Afwijzen: strijdig met AIMM-afspraak.

> Reviewer: "Voeg een `save()`-methode toe aan het model."
> Toets: codestandaard → Database-integratie: Data Mapper, geen Active Record-methoden. Afwijzen.

> Reviewer: "Schrijf voor elke nieuwe functie een unittest."
> Toets: `.claude/rules/testing.md` → Alleen de kern testen: geen test per functie; alleen bij een relevante fout
> die bestaande controles missen. Afwijzen, tenzij de reviewer zo'n concreet risico aantoont.

> Reviewer: "De query is kwetsbaar voor SQL-injectie."
> Toets: de code gebruikt gebonden parameters via SQLAlchemy. Afwijzen: door
> bibliotheek geregeld. Bevat de query geformatteerde SQL-tekst, dan is het punt geldig.

#### Geldige punten

| Veld | Inhoud |
|---|---|
| **Bestand** | Klikbare `pad:regel` |
| **Soort** | Defect of nieuw vastgesteld ontbrekend bewijs |
| **Probleem** | Bevestigd tegen de bron |
| **Herstel** | Concrete aanpak, inclusief de controle die het herstel aantoont |
| **Moeite** | S / M / L |
| **Ernst** | kritiek / hoog / middel / laag, volgens `.claude/skills/review-changes.md` → Oordeel |

Ontbrekend bewijs is meestal een uit te voeren controle (`check.sh`, een
`verify-*.sh`), geen codewijziging.

#### Moeite

| Niveau | Tijd | Signalen |
|---|---|---|
| **S** | < 30 min | Tekst, naam, één validatie, één foutvertaling |
| **M** | 30 min – 2 uur | Use-case of adapterfunctie, gerichte test, frontendcomponent, verify-stap |
| **L** | > 2 uur | Alembic-migratie, nieuwe module of contract, Compose- of imagewijziging, wijziging over meerdere modules |

### 5. Verslag

1. Bepaal de status: **ALLES AFGEWEZEN** (minstens één betwist punt, geen geldig),
   **GEEN HERSTEL** (geen betwiste punten; alleen informatie of bekende open punten,
   of niets), **HERSTEL NODIG** (geldige punten, hoogste ernst middel of laag) of
   **HERSTEL VÓÓR MERGE** (minstens één kritiek of hoog geldig punt).
2. Sorteer geldige punten op ernst, en binnen een ernst in de volgorde van de review.
3. Schrijf in de taal van de gebruiker volgens Uitvoer.

## Uitvoer

```markdown
## Triage

**Review:** {reviewer}, {PASS|FAIL} t/m `{sha}`; actuele HEAD `{sha}`
**Punten:** N | **Afgewezen:** N | **Geldig:** N (kritiek N, hoog N, middel N, laag N) | **Informatie:** N
**Status:** ALLES AFGEWEZEN | GEEN HERSTEL | HERSTEL NODIG | HERSTEL VÓÓR MERGE

## Afgewezen
### 1. {kort}
- **Reviewer:** {parafrase}
- **Reden:** {reden uit de tabel}
- **Bewijs:** {pad:regel of document en paragraaf}

## Geldig
### 1. {kort}
- **Bestand:** [{pad}:{regel}]({pad}:{regel})
- **Soort / Ernst / Moeite:** {defect|ontbrekend bewijs} / {ernst} / {S|M|L}
- **Probleem:** ...
- **Herstel:** ...

## Informatie en bekende open punten
- {punt} — bron: {review, todo of verslag}; volgende stap: {wie, wat}

## Volgorde van herstel
1. ...
```

Laat lege kopjes weg.

## Herstel

Zonder geldige punten: sla deze stap over. Anders, zonder nieuwe keuzevraag:

1. Herstel alle geldige punten op de branch, in de volgorde van herstel.
2. Doe de zelfcontrole uit `.claude/rules/workflow.md` → Ontwikkelcyclus op de
   herstel-diff; er volgt geen tweede review die het vangt.
3. Selecteer vanaf de HEAD vóór het herstel, niet opnieuw vanaf `main`. Draai alleen
   de gefaalde en door herstel geraakte controles, volgens
   [Bestaand bewijs eerst](../rules/testing.md#bestaand-bewijs-eerst).
   Ongewijzigde delen behouden hun bewijs; in de lus draait de server zijn controles.
4. Leg in het implementatieverslag vast: de review letterlijk met reviewer en bron,
   deze triage, het herstel met commando, exitstatus en logpad, en de zelfcontrole.
5. Commit het herstel op de branch volgens `.claude/rules/commits.md`. Er volgt
   geen tweede review; de volgende stap is `/finalize-changes`.

Een geldig punt dat buiten de opdracht valt en niet wordt hersteld, wordt een
todo-punt met reden.

## Stoppunten

Stel bij een stoppunt deze ene vraag en beëindig de beurt.

- De tekst is geen herkenbare review:

  ```text
  Uit deze tekst zijn geen reviewpunten te halen. Plak de review opnieuw of stop.

  Review plakken / Stoppen?
  ```

- Een voorstel vraagt een afspraak zelf te wijzigen (scope, risico of iets
  onomkeerbaars, `.claude/rules/workflow.md` → Samenwerking). Wijs het af onder de
  huidige afspraak, herstel de rest en stel de vraag na afloop. Technische keuzes
  binnen de afgesproken richting beslis je zelf.

  ```text
  Dit reviewpunt vraagt om een andere afspraak in {document §}. Dat is een besluit voor Erwin.

  Afspraak volgen / Afspraak laten wijzigen?
  ```

## Klaar

- Elk punt is getoetst en geclassificeerd, of staat als niet te toetsen onder
  Informatie; informatie telt niet mee als herstel.
- Elke afwijzing heeft bewijs; elk geldig punt heeft bestand, ernst, moeite en herstel.
- De status volgt de geldige punten.
- Geen code gewijzigd vóór de classificatie af was.
- Alle geldige punten zijn hersteld en gecommit, of staan met reden als todo-punt.
- Review, triage en herstelbewijs staan in het implementatieverslag.
