# Uitvoeringsverslag — verify-versnelling

De eerste bouwronde hieronder is historisch. De review op `82c7172` vond een verloren
controle in de rode releaseproef; de eerdere claim dat alle controles behouden waren
was onjuist. Het herstel en actuele bewijs staan onder Herstelronde R1 en R2.

Datum: 17 november 2026. Opdracht: [spec](../spec.md).
Branch: `feature/verify-versnelling`. Geteste codecommit:
`aeb7e59b61a27653cae1e5f040e37d8fdab86d7d`; alle proeven met `source_commit` begonnen
en eindigden op die SHA met een schone werkboom. De nulmeting draaide op `4f0c517`.

## Implementatie

- `scripts/verify-live-lib.sh` laadt de gedeelde kern en levert `keep_project`.
  Alle zes `verify-*-live.sh` laden deze uitbreiding. De kern blijft eigenaar van
  opruimen en de bestaande bewaarvlag; claim, poorten en `source_commit` zijn ongewijzigd.
- `scripts/verify-select.sh` kent de live-bibliotheek als uitzondering op `--check`.
  Alleen dit bestand wijzigen selecteert Laag 1, de integratiesuite en de tonende
  opruimrun. De gedeelde kern blijft alle niet-live verify-scripts selecteren.
- `scripts/verify-release.sh` draait alleen bij de eerste geslaagde release de echte
  Laag 1. Hervatten en revert gebruiken een gecommitte groene stub in de clone.
  De rode proef gebruikt een gecommitte rode stub op de basis, zodat de proefbranch
  de lokale groene `check.sh` niet overschrijft. Daarna wordt de groene fixture hersteld.
  Deze eerste variant verzwakte de controle op het mergeresultaat; zie R1 hieronder.
- `scripts/verify-cleanup.sh` verwijst naar de nieuwe locatie van `keep_project`.
  README en `.claude/rules/testing.md` beschrijven de bibliotheek en selectie.

`scripts/release.sh`, `scripts/deploy.sh` en de echte `scripts/check.sh` zijn ongewijzigd.
Er is geen vlag of omgevingsvariabele toegevoegd om productiecontroles over te slaan.
Het genoemde `project/aimm_development_standards.md` bestaat niet; de codestandaard
uit `CLAUDE.md`, `.claude/rules/coding-standards.md`, is gevolgd.

## Uitvoering

Alle logpaden hieronder zijn relatief aan de worktree-root. De geselecteerde
niet-live proeven draaiden tegelijk, eenmaal na de codecommit.

| Commando | Exit | Beslissend resultaat | Log onder `artifacts/` |
|---|---:|---|---|
| `sh scripts/check.sh` | 0 | Laag 1 geslaagd; 432 tests geslaagd | `check-verify-versnelling.log` |
| `sh scripts/verify-select.sh --check` | 0 | Koppeling volledig: 7 verify-scripts | `check-verify-versnelling.log` |
| `sh scripts/verify-select.sh main` | 0 | Laag 1, integratiesuite en alle acht niet-live controles | `verify-selection.log` |
| `docker compose run --build --rm test` | 0 | 150 integratietests geslaagd | `integration-after.console.log` |
| `sh scripts/verify-1b.sh` | 0 | Alle controles geslaagd; 248 s | `verify-1b-20261117T170328Z.log` |
| `sh scripts/verify-deploy.sh` | 0 | Alle controles geslaagd; 599 s | `verify-deploy-20261117T170328Z.log` |
| `sh scripts/verify-release.sh` | 0 | Alle controles geslaagd; 500 s; één pytest-sessie | `verify-release-20261117T170328Z.log` |
| `sh scripts/verify-backup.sh` | 0 | Alle controles geslaagd; 307 s | `verify-backup-20261117T170328Z.log` |
| `sh scripts/verify-compose-setup.sh` | 0 | Alle controles geslaagd; 28 s | `verify-compose-setup-20261117T170328Z.log` |
| `sh scripts/verify-f2.6.sh` | 0 | Alle controles geslaagd; 181 s | `verify-f2.6-20261117T170328Z.log` |
| `sh scripts/verify-invoerbehoud.sh` | 0 | Invoerbehoud geslaagd; 139 s | `verify-invoerbehoud-20261117T170328Z.log` |
| `sh scripts/verify-cleanup.sh` | 0 | Alleen getoond; 2 s | `verify-cleanup-20261117T170328Z.log` |
| `sh scripts/verify-rapporten-zoeken-nazorg-live.sh --keep` | 0 | Echte Codex-zoekrun gereed; project en env-bestand bewaard; 220 s | `verify-rapporten-zoeken-nazorg-live-20261117T170329Z.log` |
| `sh scripts/verify-cleanup.sh --apply --max-age 0` | 0 | Bewaard project en env-bestand verwijderd; lopende proeven behouden | `verify-cleanup-20261117T170819Z.log` |
| `docker compose down --volumes --remove-orphans` | 0 | Eigen teststack opgeruimd | `integration-cleanup.log` |

De integratiesuite meldt één Pydantic `UnsupportedFieldAttributeWarning` over de
alias `security_id`; geen gefaalde tests. Geen nieuwe permanente tests toegevoegd:
de bestaande releaseproef bewaakt de gewijzigde kern. Shellsyntaxis is gecontroleerd
met `sh -n` voor alle verify-bestanden (exit 0; `artifacts/verify-script-syntax.log`).

## Selectie en bewaren

Eenmalige proeven in een losse repository onder `artifacts/`, met de gewijzigde scripts:
`python3 artifacts/verify-selector-cases.py`, exit 0; `artifacts/verify-selector-cases.log`.

- Alleen `verify-live-lib.sh`: `check.sh`, `docker compose run --build --rm test`,
  `verify-cleanup.sh`; geen andere verify-proef.
- Alleen `verify-lib.sh`: `check.sh` en alle acht niet-live controles.
- Alleen een live-script: uitsluitend `check.sh`.
- Een onbekend niet-live verify-script laat `--check` terecht falen met exit 1.

De live-proef gebruikte Codex 0.169.0, zonder EODHD-sleutel of Claude-token.
De zoekrun eindigde `gereed` met vijf kandidaten. Beslissende uitvoer:

```text
BEWAARD: wegwerpproject aimm-verify-20261117t170329z-ac5229;
Geen containers, volumes, netwerken of images van aimm-verify-20261117t170329z-ac5229 meer
Env-bestand .../.verify-rapporten-zoeken-nazorg-live-20261117T170329Z.env verwijderd
```

Vóór opruimen bestonden drie Compose-containers en het env-bestand met modus `600`.
Daarna ontbraken env-bestand, containers, claims, volumes, netwerken en images.
Dit is apart teruggelezen: `artifacts/verify-keep-state-before.log` en
`artifacts/verify-keep-state-after.log`, beide exit 0.

## Duur releaseproef

| Versie | Begin–einde (UTC), inclusief opruimen | Duur | Pytest-sessies | Exit |
|---|---|---:|---:|---:|
| Vóór, `4f0c517` | 16:40:11–16:59:11 | 1140 s (19:00) | 3 | 0 |
| Na, `aeb7e59` | 17:03:28–17:11:48 | 500 s (8:20) | 1 | 0 |

De waargenomen afname is 10 minuten 40 seconden. Dit is geen geïsoleerde benchmark:
de Docker-cache was warmer en de nieuwe proef draaide tegelijk met de andere controles.
De reductie van drie naar één echte Laag 1 staat los daarvan vast in de logs.
Nulmeting: `artifacts/verify-release-20261117T164011Z.log`.
Vergelijking met exitstatus en sessietelling: `artifacts/verify-release-comparison.log`.

## Zelfcontrole en overdracht

Zelfcontrole: 1 punt hersteld (Correct: rode stub eerst op de gecommitte basis;
anders weigert de overlapcontrole de lokale groene `check.sh` vóór de rollbackproef).
Normale afloop, falen, opruimen, verwijzingen en de beschermde invarianten zijn doorgelopen.

De meetbare acceptatie is uitgevoerd. Acceptatietest eigenaar, stap 1, bevat één
tegenstrijdigheid: de eerste splitsing wijzigt noodzakelijk `verify-lib.sh`, terwijl
die stap vraagt om niet alle acht controles te selecteren. Resultaat 2 en de
beschermde invariant eisen juist de brede selectie voor deze kern. Die selectie is
behouden en alle acht controles zijn uitgevoerd. De smallere selectie bij alleen
een wijziging aan de nieuwe live-bibliotheek is afzonderlijk aangetoond. De tekst
van acceptatiestap 1 is niet stilzwijgend aangepast; die formulering blijft open.

De onafhankelijke review is ontvangen (FAIL t/m `82c7172`); zie R1 hieronder.
Eigenaarakkoord staat nog open.

## Herstelronde R1 — triage van de externe review

**Review:** Claude Code / claude-opus-5-5, FAIL t/m
`82c71722976d47c3125bb9f296192a3d535f27c7`; actuele HEAD bij triage dezelfde SHA.
Scope: `4f0c517101e3cf7e5752060c8172288417a45f27..82c71722976d47c3125bb9f296192a3d535f27c7`.
Bron: de door Erwin geplakte review in deze chat. Classificatie vóór codewijziging.

**Punten:** 3 | **Afgewezen:** 1 voorstel onder het huidige contract |
**Geldig:** 2 (hoog 1, laag 1) | **Informatie:** 4 bekende open punten |
**Status bij triage:** HERSTEL VÓÓR MERGE.

### Geldig

1. **R1-F1 — controle op het mergeresultaat verloren.** Bestand:
   [`scripts/verify-release.sh:249`](../../../../../scripts/verify-release.sh#L249)
   op de gereviewde commit. Defect / hoog / S.
   De rode stub stond al op `main` en `origin/main`; daardoor was de basis ook rood.
   Een verkeerde export van de basis in `release.sh:253` zou de proef dus laten slagen.
   Herstel: één gecommitte stub die vanaf zijn eigen bronboom op afwezigheid van
   `backend/src/aimm/verify_release_rood.py` toetst. Alleen `feature/rood` voegt dat bestand toe.
   Verificatie: de bestaande releaseproef, inclusief rollback, lokale groene override,
   hervatten, revert en precies één pytest-sessie.
2. **R1-F3 — todo te vroeg afgevinkt.** Bestand:
   [`project/aimm_todo.md:134`](../../../../../project/aimm_todo.md#L134)
   op de gereviewde commit. Defect / laag / S.
   Herstel: `[ ]`, actuele status en verwijzing; verplaatsen naar de lopende opdrachten,
   zonder de extra lege regel tussen de bestaande afgeronde items.

### Afgewezen onder de huidige afspraak

**R1-F2 — de integratieregel nu schrappen.** Bestand:
[`scripts/verify-select.sh:23`](../../../../../scripts/verify-select.sh#L23).
De technische constatering klopt: de integratietests laden deze shellbibliotheek niet.
Het voorstel is echter strijdig met de expliciete eis `check.sh`, `test`, `verify-cleanup`
onder Meetbare acceptatie van de [spec](../spec.md#meetbare-acceptatie).
Daarom blijven selector en testregel in deze ronde ongewijzigd. Dit is geen afwijzing
van de doelmatigheidsbevinding: de afspraak wijzigen vraagt een besluit van Erwin.
Advies: schrap deze integratieregel en corrigeer de spec en `.claude/rules/testing.md` samen.

### Informatie en bekende open punten

1. **Selectiecontract:** Resultaat 2 en Meetbare acceptatie spreken elkaar tegen over
   `test` bij alleen de live-bibliotheek. Bron: R1-F2; volgende eigenaar: Erwin.
2. **Acceptatietest eigenaar, stap 1:** de eenmalige splitsing wijzigt de kern en
   selecteert conform het contract alle acht controles. Bron: review en bouwverslag;
   volgende eigenaar: Erwin. Advies: maak de verwachting voor deze branch breed en
   behoud de afzonderlijke proef op alleen de live-bibliotheek.
3. **Bewijs:** de bestaande metingen gelden voor ongewijzigde onderdelen; voor het
   herstel volgen Laag 1 en `verify-release.sh` op een schone codecommit, geselecteerd
   vanaf de vastgelegde herstelbasis `82c7172`. Bron: review; volgende eigenaar: bouwer.
4. **Verslag en overdracht:** het featureverslag blijft de bron voor review, triage en
   bewijs. `project/aimm_implementation_report.md` krijgt een verwijzing hierheen.
   Na herstel en de specificatiebesluiten volgt `/finalize-changes`; geen tweede review.

### Volgorde en uitvoering van herstel

1. De voorwaardelijke stub staat nu bij hervatten. Hij wisselt naar de map van het
   geëxporteerde script, zodat een controle vanuit de werkmap de export niet vervangt.
   De rode proef voegt weer het oorspronkelijke bestand met opmaakfout toe.
   De rode/groene fixturebranches, hun pushes en de eenmalige helper zijn verwijderd.
2. Todo teruggezet naar open en verplaatst; projectverslag verwijst naar dit verslag.
3. Selector en specbesluiten blijven open. De herstel-selectie is uitsluitend
   `sh scripts/check.sh` en `sh scripts/verify-release.sh`.

Controles en zelfcontrole: zie het bewijs na de letterlijke review hieronder.

### Letterlijke review

```markdown
### Review feature/verify-versnelling (Claude Code / claude-opus-5-5)

FAIL (t/m `82c7172`; scope `4f0c517101e3cf7e5752060c8172288417a45f27..82c71722976d47c3125bb9f296192a3d535f27c7`).

**Bevindingen**

- [scripts/verify-release.sh:249](scripts/verify-release.sh:249) — hoog — In het scenario "check.sh rood" staat de rode stub nu op de basis: `fixture/rode-check` wordt naar `main` en `origin/main` gemerged en gepusht (r. 251–256). Daarom maakt de inhoud van de branch het resultaat niet meer rood.

- Vroeger maakte een opmaakfout in `feature/rood` het mergeresultaat rood, terwijl `main` groen bleef. Zo ving het scenario een `release.sh` die `check.sh` vóór de merge draait of de verkeerde boom exporteert. Zo'n `release.sh` zou de branch dan pushen en deployen.

- Nu is `check.sh` al rood vóór de merge. Zo'n fout geeft dan ook exit 1 met een ongewijzigde toestand, dus de proef slaagt toch.

- Geen ander scenario vangt dit nog. "Geslaagde release" is groen op de basis en op het mergeresultaat. Hervatten en revert gebruiken alleen de groene stub.

- Het rode scenario draaide geen pytest-sessie (Resultaat 3 noemt alleen de drie scenario's met Laag 1). Toch verloor het zijn kerncontrole: dat `release.sh` stap 4 op het mergeresultaat draait (`scripts/release.sh:14`, `:249–256`). Dat botst met "De bestaande scenario's en controles blijven behouden" in het verslag en met de geest van de invariant "Geen … scenario verliezen". Releaseproeven horen bij de kern van [testing.md](.claude/rules/testing.md#alleen-de-kern-testen).

- Herstel: commit in "Herhaalde aanroep na een merge zonder push" één voorwaardelijke stub die van de inhoud van de merge afhangt. Bijvoorbeeld: `#!/bin/sh` + `cd "$(dirname "$0")/.." && [ ! -e backend/src/aimm/verify_release_rood.py ]`. Zet daarna het rode scenario terug naar de vorige vorm: de branch voegt dat bestand toe, de basis blijft groen.

- Dan vervallen ook `fixture/rode-check` en `fixture/groene-check` met hun pushes (r. 251–256 en 267–272). De overlapcontrole raakt de lokale groene `check.sh` niet, want de branch schrijft `scripts/check.sh` niet. `[ZEKER]`

- [scripts/verify-select.sh:23](scripts/verify-select.sh:23) — laag — De regel `scripts/verify-live-lib.sh test` laat een wijziging aan de live-bibliotheek de hele integratiesuite selecteren. Geen integratietest laadt die bibliotheek; de pytest-suite raakt `scripts/` niet.

- De regel volgt Meetbare acceptatie ("drukt `check.sh`, `test` en `verify-cleanup` af"). Resultaat 2 zegt juist "alleen `verify-cleanup`". De spec spreekt zichzelf dus tegen, en `testing.md:56` legt de dure variant nu vast.

- Herstel: laat Erwin kiezen. De aanbeveling is de regel te schrappen, samen met de zinsdelen in `testing.md` en Meetbare acceptatie. `[ZEKER]`

- [project/aimm_todo.md:134](project/aimm_todo.md:134) — laag — Het item staat al op `[x]`, terwijl review, merge en deploy nog openstaan. Elders in de lijst betekent `[x]` gemerged en gedeployd. Ook breekt de lege regel 135 de lijst, en het item staat tussen items van 4 en 8 november.

- Herstel: zet het item op `[ ]` met de status, of pas het bij `/finalize-changes` en `/merge-deploy` bij. Verwijder de lege regel. `[ZEKER]`

**Kanttekeningen**

- Ook na het herstel bewijst "Geslaagde release" niet zelf dat `check.sh` op het mergeresultaat draait: de basis is daar ook groen. Na het herstel van de eerste bevinding doet het rode scenario dat weer.

- Het verslag noemt terecht de tegenstrijdigheid in Acceptatietest eigenaar, stap 1. Een wijziging aan `verify-lib.sh` selecteert volgens Resultaat 2 en de invariant alle acht scripts. Die stap kan op deze branch dus niet "niet alle acht" opleveren.

**Open vóór merge**

- Het bewijs van de bouwer betreft codecommit `aeb7e59`: `check.sh` exit 0, de acht niet-live verify-scripts exit 0, een live-proef met `--keep` en daarna `verify-cleanup.sh --apply`. Eindcommit `82c7172` wijzigt alleen Markdown, dus dat bewijs geldt nog. Na het herstel zijn opnieuw `verify-release.sh` en de selectie op de herstel-diff nodig.

- Het verslag staat in `.ai/features/verify-versnelling/implementation/report.md`, niet in `project/aimm_implementation_report.md`. Bij de merge moet blijken waar het hoort.

- Erwin moet nog beslissen over acceptatiestap 1 en de keuze in de tweede bevinding.

- Er zijn geen ongecommitte wijzigingen.

**Gecontroleerd**

Juistheid (laden van `verify-live-lib.sh` via `$0`, `keep_project`/`kept` in `cleanup`, selectie per pad en `--check`, elk scenario van `verify-release.sh` tegen `release.sh`, pre-commit-hook bij stubcommits op branches), Docker en scripts (geen vaste namen of poorten, opruimen via `scratch`), Tests (kern: release), Omvang en Hergebruik. Alle zes live-scripts en `verify-cleanup.sh` gebruiken de nieuwe bibliotheek of verwijzen ernaar. Daarbuiten zijn er geen gebruikers van `keep_project`. Voor de stub in `commit_check_stub` is geen bestaand equivalent gevonden.
```

### Bewijs en zelfcontrole R1

Herstelbasis vastgelegd vóór de codecommit: `82c71722976d47c3125bb9f296192a3d535f27c7`.

| Commando | Exit | Log / uitkomst |
|---|---:|---|
| `sh scripts/verify-select.sh 82c7172` | 0 | `artifacts/triage-verify-selection.log`: uitsluitend `check.sh` en `verify-release.sh` |
| `sh scripts/check.sh` | 0 | `artifacts/check-verify-versnelling-r1.log`: `LAAG 1 GESLAAGD` |
| `sh -n scripts/verify-release.sh` | 0 | `artifacts/triage-verify-release-syntax.log` |
| Controle Markdown-verwijzingen | 0 | `artifacts/triage-document-links.log` |

Zelfcontrole R1 op de herstel-diff: geen aanvullende punten. Normaal: de stub is groen
zonder het markerbestand, ook bij hervatten en revert. Falen: alleen de rode branch voegt
dat bestand toe; een export van de basis zou groen zijn en daardoor de verwachte exit 1
missen. De lokale groene `check.sh` is geen geschreven mergepad en komt niet in de export.
Rollback en opruimen blijven bij de bestaande eigenaar; de overbodige helper is verwijderd.

De releaseproef is daarna uitgevoerd op codecommit
`176c4864f06b10316cedae6ba4a4a9d95e0f32d1`:

| Commando | Exit | Log / uitkomst |
|---|---:|---|
| `sh scripts/verify-release.sh` | 0 | `artifacts/verify-release-20261117T172748Z.log`: alle controles geslaagd; 423 s (7:03); precies één pytest-sessie |
| Sessietelling en bronversie teruglezen | 0 | `artifacts/verify-release-r1-summary.log`: dezelfde SHA en schone werkboom bij start en einde |

De hervatting met de voorwaardelijke stub was groen. De rode branch leverde exit 1
met rollback, zonder push of deploy en met behoud van de lokale groene `check.sh`.
Revert en herhaalde revert zijn geslaagd. Het log eindigt met:

```text
Bronversie 176c4864f06b10316cedae6ba4a4a9d95e0f32d1, werkboom schoon
ALLE CONTROLES GESLAAGD
Geen containers, volumes, netwerken of images van aimm-verify-20261117t172748z-bf95bb meer
```

Eerder bewijs voor de bibliotheeksplitsing, integratiesuite en live-proef blijft geldig:
deze herstelronde verandert die code niet. R1-F1 en R1-F3 zijn hersteld; R1-F2 en de
tekst van acceptatiestap 1 wachten op het gebruikersbesluit. Er volgt geen tweede review.

## Herstelronde R2 — beide specificatiebesluiten verwerkt

Erwin koos in deze chat **"Beide corrigeren"**. Daarmee vervalt de eerdere afwijzing
van het voorstel bij R1-F2 onder het oude contract. Beide tegenstrijdigheden zijn opgelost:

- `scripts/verify-select.sh` bevat geen integratieregel meer voor `verify-live-lib.sh`.
  Meetbare acceptatie en `.claude/rules/testing.md` noemen hiervoor alleen Laag 1 en
  de tonende opruimrun, in overeenstemming met Resultaat 2.
- Acceptatietest eigenaar, stap 1, verwacht voor deze eenmalige splitsing Laag 1 en
  alle acht niet-live controles. De afzonderlijke proef op alleen de live-bibliotheek
  bewijst de smallere selectie voor latere wijzigingen.
- Spec, todo en projectverslag melden dat de specificatiebesluiten verwerkt zijn.
  Het todo-item blijft open tot afronding, merge en deploy.

Zelfcontrole R2: 1 punt hersteld (Consistent: bij acceptatiestap 3 staat nu expliciet
`--max-age 0`, zoals in het bestaande bewijs; anders laat de standaardgrens van twee uur
het net bewaarde project staan). Resultaat, meetbare acceptatie, eigenaarstest en testregel
zijn samen nagelopen. Het faalgeval van een onbekend verify-script blijft afgedekt.

Herstelbasis: `caa824d`, vastgelegd in `artifacts/verify-versnelling-r2-base-sha`.
De herstel-selectie bevat uitsluitend `sh scripts/check.sh`.

| Commando | Exit | Log / uitkomst |
|---|---:|---|
| `sh scripts/verify-select.sh caa824d` | 0 | `artifacts/verify-versnelling-r2-selection.log`: alleen `check.sh` |
| `sh scripts/verify-select.sh main` | 0 | `artifacts/verify-versnelling-r2-owner-selection.log`: `check.sh` en alle acht niet-live controles |
| `python3 artifacts/verify-selector-cases-r2.py` | 0 | `artifacts/verify-selector-cases-r2.log`: alleen live-bibliotheek → `check.sh` en `verify-cleanup.sh`; kern → alle acht; live-script → alleen `check.sh`; onbekend script laat `--check` terecht falen |

`scripts/verify-release.sh`, de gedeelde kern, de live-bibliotheek, de live-proeven en
de opruimer zijn ongewijzigd sinds het geteste herstel in `176c486`. De eerdere
release-, integratie- en live-resultaten blijven geldig. Geen laag-2-proef geselecteerd
of opnieuw gedraaid.

Het bestaande resultaat van Laag 1 is teruggelezen, zonder nieuwe uitvoering:
`artifacts/check-verify-versnelling-r2.result` bevat `exit=0` en
`artifacts/check-verify-versnelling-r2.log` eindigt met `LAAG 1 GESLAAGD`.

## Minder herhaling bij bouwen en afronden

Op verzoek van Erwin zijn de instructies voor bouwen, triage, review en afronden
gelijkgetrokken met `testing.md` → Bestaand bewijs eerst. Tussencommits en alleen
Markdown vragen geen testrun. Afronden controleert eerst bestaande logs; triage
selecteert vanaf de herstelbasis. Het vaste `check.sh` in de selectoruitvoer is
geen opdracht om een geslaagde controle opnieuw te draaien. De servercontroles,
CI en de controle van het mergeresultaat blijven gelden.

Alle wijzigingen in deze beurt zijn Markdown. Geen tests of verify-proeven gestart.

## Afronding op de branch

Erwin gaf na de melding over het chateigenaarschap expliciet opdracht om de wijzigingen
hier af te ronden. Daarmee is voor deze afronding afgeweken van de lokale eis om de
oorspronkelijke chat te gebruiken. De registratie van de worktree is niet gewijzigd.

De open selectorcorrectie is vastgelegd in codecommit
`fb6d4ab552c1fda9a076b473733a043fff11f25b` (`git commit`, exit 0, normale hooks).
R2 testte deze selector vóór de commit; er is sindsdien geen code gewijzigd.
Het vastleggen van dezelfde code vraagt geen herhaling. De vervolgwijzigingen
zijn uitsluitend Markdown.

| Bestaand bewijs | Geteste versie | Exit | Log onder `artifacts/` |
|---|---|---:|---|
| `sh scripts/check.sh` | R2-werkboom na `caa824d`, selector nu vastgelegd in `fb6d4ab` | 0 | `check-verify-versnelling-r2.log`, exitstatus in `check-verify-versnelling-r2.result` |
| `python3 artifacts/verify-selector-cases-r2.py` | Dezelfde R2-selector | 0 | `verify-selector-cases-r2.log` |
| `sh scripts/verify-release.sh` | `176c486`, releasecode ongewijzigd | 0 | `verify-release-20261117T172748Z.log`, samenvatting in `verify-release-r1-summary.log` |

De overige geselecteerde controles en de eigenaarstest met `--keep` en opruimen
zijn al bewezen onder Uitvoering en Selectie en bewaren. De betreffende code is
ongewijzigd; deze resultaten blijven geldig. Geen tests, builds of live-proeven
gestart bij afronding. De Markdown-verwijzingen en de diff worden gecontroleerd;
de uitkomst staat in `artifacts/finalize-verify-versnelling.log`.

Zelfcontrole: geen aanvullende codepunten; de selectorspecificatie en de
instructies voor bewijshergebruik zijn consistent met het herstel. De externe
review en triage zijn verwerkt; er volgt geen tweede review.
Eigenaarakkoord, merge, push en deploy staan open. Het todo-item blijft daarom open.
