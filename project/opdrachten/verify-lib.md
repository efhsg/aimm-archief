# Opdracht — Verify-scripts structureel gelijktrekken

**Status:** klaar om te bouwen na de merge van F2.6 (3 november 2026).
**Cyclus:** [Ontwikkelcyclus](../../.claude/rules/workflow.md#ontwikkelcyclus), stap 1.
**Branch:** `feature/verify-lib`, in een eigen worktree.
**Volgorde:** start pas als `feature/f2.6-eodhd-import` op `main` staat; F2.6 wijzigt
`verify-lib.sh` en voegt `verify-f2.6.sh` toe.

## Doel

De verify-scripts zijn correct en compleet, maar drie dingen hangen af van discipline
per script. Leg ze één keer vast in `scripts/verify-lib.sh` of in een klein eigen
script, zodat een nieuw verify-script ze vanzelf goed doet.

## Scope

1. **Opruimen.** `cleanup` in `verify-lib.sh` verwijdert vóór de images alle containers
   met het label `com.docker.compose.project=$project`, ook containers die met
   `dc run -d` zijn gestart; `down` doet dat niet. Haal daarna de losse oplossing met
   het label `nl.aimm.verify` voor de nepleverancier uit `verify-f2.6.sh`. De claims
   behouden hun eigen label.
2. **Broncommit.** Eén functie in `verify-lib.sh` legt aan het begin de SHA vast en
   weigert een vuile werkboom; aan het eind controleert ze dat HEAD en werkboom
   ongewijzigd zijn. Alle verify-scripts gebruiken die functie. Verwijder de kopieën
   in `verify-f2.1.sh`, `verify-f2.6.sh` en `verify-compose-setup.sh`, en vervang de
   losse `git log`/`git status`-regels in `verify-1b.sh`, `verify-backup.sh` en
   `verify-deploy.sh`. Dit is geen uitbreiding van `verify-1b.sh`: de controle bestaat
   al en verhuist naar de bibliotheek.
3. **Keuze van controles.** Nieuw `scripts/verify-select.sh [<base>]`: leidt uit
   `git diff --name-only <base>...HEAD` (standaard `main`) af welke controles nodig
   zijn en drukt ze af als commando's, één per regel, altijd beginnend met
   `sh scripts/check.sh`. Het script is de eigenaar van de koppeling tussen paden en
   controles; neem de regels over uit `.claude/rules/testing.md` → Welke controles bij
   welke wijziging en vervang die tabel door een korte verwijzing naar het script.
   `verify-f2.6-live.sh` staat er nooit in.
4. **Drift voorkomen.** `verify-select.sh --check` faalt als een `scripts/verify-*.sh`
   in de koppeling ontbreekt (behalve `verify-lib.sh` en `verify-f2.6-live.sh`).
   `scripts/check.sh` draait die controle, zodat CI een vergeten rij vangt.
5. **Gebruik.** `.claude/skills/finalize-changes.md` stap 3 gebruikt
   `sh scripts/verify-select.sh`. Werk de README bij in de tabel met scripts.
6. **Geen AI-attributie.** Een `commit-msg`-hook in `.githooks/` weigert een bericht
   met een regel `Co-Authored-By:` (hoofdletterongevoelig), met een korte melding die
   naar `.claude/rules/commits.md` verwijst. De hook geldt in alle worktrees via
   `core.hooksPath`. Vangnet voor commits van buiten die hook: `/merge-deploy` stap 1
   weigert een branch waarvan een commitbericht zo'n regel bevat. Noem de hook in
   `commits.md`.

Buiten scope: een opruimer voor resten van hard gestopte sessies, en het
samenvoegen of inkorten van verify-scripts.

## Verificatie

- `sh scripts/check.sh`, inclusief `verify-select.sh --check`.
- `verify-select.sh` op drie voorbeelden, met de uitvoer in het verslag: alleen
  `*.md`, alleen `backend/src/aimm/evidence/**`, en `compose.yaml` plus
  `scripts/deploy.sh`.
- Alle verify-scripts één keer op de eindcommit: deze wijziging raakt
  `verify-lib.sh`. Elk log begint en eindigt met dezelfde SHA en een schone werkboom.
- Bewijs voor punt 1: een verify-run waarin een met `dc run -d` gestarte container na
  een bewust veroorzaakte afwijking toch wordt opgeruimd, met `Geen containers,
  volumes, netwerken of images` in het log.
- Bewijs voor punt 6: een proefcommit met `Co-Authored-By:` wordt geweigerd, dezelfde
  commit zonder die regel slaagt; maak beide in een wegwerpclone, niet op de branch.

## Eindtoestand

- [ ] `cleanup` ruimt ook `dc run -d`-containers op; `verify-f2.6.sh` heeft geen eigen oplossing meer.
- [ ] Eén functie voor de broncommit, gebruikt door alle verify-scripts; geen kopieën meer.
- [ ] `verify-select.sh` is de enige koppeling tussen paden en controles; `testing.md` en `finalize-changes.md` verwijzen ernaar.
- [ ] `check.sh` faalt bij een verify-script dat niet in de koppeling staat.
- [ ] De `commit-msg`-hook weigert `Co-Authored-By:`; `/merge-deploy` weigert een branch met zo'n bericht.
- [ ] `check.sh` en alle verify-scripts groen op de eindcommit; de drie voorbeelden en het opruimbewijs staan in het verslag.
- [ ] Verslag en todo bijgewerkt; daarna review, triage, `/finalize-changes` en `/commit-push` volgens de cyclus.
