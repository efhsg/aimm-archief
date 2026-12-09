# Release zet main te ver terug

**Status:** open
**Doel:** een mislukte release laat `main` staan zoals hij vóór de merge stond. Nu zet `scripts/release.sh` na een
rode `check.sh` of een geweigerde push `main` terug op de `origin/main` van vóór de merge. Een lokale commit die
nog niet gepusht was, valt dan van `main` af, zonder melding.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes); KISS en YAGNI; de kleinste wijziging in
`undo` van `scripts/release.sh`. Bestaande mechanismen: `undo`, `git reset --keep` en het geval "Andere code op
main zonder conflict" in `scripts/verify-release.sh`. Geen nieuwe exitcode, geen force-push, geen nieuw script.
**Vastgelegd:** 8 december 2026, na de release van looprun 377 (`aanbeveling-tekstregel`; besluit Erwin:
"Write the report").

## Symptoom

Release van `delivery/run-377-aanbeveling-tekstregel`, log `artifacts/release-20261208T215326Z.log`:

- Lokaal stond `main` op `5635082f` (todo-commit van 22:42), één commit vóór `origin/main` (`42980156`).
- Tussen de fetch (21:53:27Z) en de push (21:53:30Z) kwam `5635082f` ook op GitHub. De push faalde met
  `cannot lock ref 'refs/heads/main': is at 5635082f… but expected 42980156…`.
- Het script meldde "main staat weer op origin/main (42980156)". De reflog toont
  `reset: moving to 42980156` vanaf de merge `fa520eac`, waarvan de eerste ouder `5635082f` is.
- De herhaalde release weigerde terecht: "main loopt achter op origin/main; pull eerst".

Er ging niets verloren, omdat `5635082f` al op GitHub stond. Had die commit alleen lokaal gestaan, dan was hij
alleen nog via de reflog terug te vinden.

## Oorzaak

`undo` (`scripts/release.sh:92-95`) doet `git reset --keep "$remote"`. `$remote` is `origin/main` na de fetch
in stap 1. Stap 1 laat bewust een `main` toe die vóór `origin/main` loopt (kop, regel 5; `merge-base
--is-ancestor "$remote" HEAD`). In dat geval ligt `$remote` vóór de lokale commits, en de reset gooit ze van
`main` af. De kop (regel 14) en de exitcodes (regel 20: "een lokale merge is ongedaan gemaakt") beloven alleen
het ongedaan maken van de merge.

Het bestaande geval "Andere code op main zonder conflict" in `scripts/verify-release.sh` begint met `main` gelijk
aan `origin/main` (`main_commit` pusht en fast-forwardt). Daardoor ziet de verificatie dit verschil niet.

## Gewenst gedrag

1. **Terug naar de stand vóór de merge.** `release.sh` bewaart `HEAD` na de voorwaarden van stap 1 en vóór de
   merge. `undo` zet `main` met `git reset --keep` terug op die commit, niet op `$remote`.
2. **Tekst klopt.** De kop (regel 14) en de melding van `undo` zeggen "main staat weer op de stand van vóór de
   release (<sha>)" in plaats van "op origin/main".
3. **Wat Erwin daarna ziet:** na een mislukte release staat `main` op dezelfde commit als ervoor, met eigen
   niet-gepushte commits erin. De herhaalde release weigert alleen als `origin/main` echt verder is.

## Acceptatie

- `scripts/verify-release.sh`: het geval "Andere code op main zonder conflict" krijgt vóór de release één lokale,
  niet-gepushte Markdown-commit op `main`. Na exit 1 staat `main` op die commit en is `origin/main` ongewijzigd.
  `state` vergelijkt dit al; het geval eist het. Geen nieuw geval.
- `sh scripts/check.sh` slaagt, net als de controles die `sh scripts/verify-select.sh main` noemt.
- Review: `undo` verwijst niet meer naar `$remote`; kop en melding noemen de stand van vóór de release.

Erwin leest na de servercontroles in het log van `verify-release.sh` het geval met rode `check.sh`: `main` staat
weer op de lokale commit.

## Beschermde invarianten

- Nooit force-push; een gepushte commit wordt niet teruggedraaid.
- Een geweigerde release (exit 2) en een mergeconflict (exit 3) laten Git, origin en de deploylogs ongewijzigd.
- Lokaal werk dat de merge niet raakt, blijft staan (`reset --keep`).
- De exitcodes en de herhaalbaarheid van `release.sh` blijven gelijk.

## Buiten deze opdracht

- Opnieuw fetchen en rebasen na een geweigerde push. Een tweede release na een pull werkt al; automatisch
  bijwerken van `main` tijdens een release voegt een route toe zonder bewezen behoefte.
- Wie `5635082f` tijdens de release pushte, is onbekend; het script moet daar tegen kunnen, niet het voorkomen.

## Reparatie

**Oorzaak:** `undo` in `scripts/release.sh` deed `git reset --keep "$remote"`. Stap 1 laat een `main` toe die
vóór `origin/main` loopt; dan lag `$remote` vóór die lokale commits en viel de reset ze van `main` af.

**Wijziging:** `release.sh` bewaart `before=$(git rev-parse HEAD)` na de voorwaarden van stap 1, vlak vóór
de merge. `undo` zet `main` met `git reset --keep "$before"` terug en meldt "main staat weer op de stand van
vóór de release (<sha>)". De kop zegt nu ook "terug naar de stand van vóór de release". Exitcodes, weigeringen
en het herhaalbare pad zijn ongewijzigd; `$remote` dient alleen nog stap 1 en de push-voorwaarde.

**Bewijs:** in `scripts/verify-release.sh` krijgt het geval "Andere code op main zonder conflict" na
`main_commit` een lokale, niet-gepushte commit `lokaal.md` op `main`, vóór `before=$(state)`. `state`
vergelijkt `HEAD` en `origin/main`; met de oude `undo` stond `HEAD` na exit 1 op `origin/main` en faalde die
vergelijking, nu staat `main` weer op de lokale commit.

<!-- promptmanager-loop-run-trace run=425 -->
### Runspoor looprun #425

Dit runspoor vat het opgeslagen bewijs van looprun #425 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 425
- Keten: `Bugfix`
- Branch: `delivery/run-425-release-terugzet-lokale-commit` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `8edd7ccf8713`, spec `46e2050523ee`

#### Release

- Releasecommit: `770415ae5001`
- Mergecommit: `fac689b9314e`
- Gedeployde commit: `fac689b9314e`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `sh scripts/verify-release.sh`
- Opdracht `sh scripts/check.sh 601a52a301ea9badea3bfed79a34e9f558b427f3`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `8edd7ccf8713`, spec `46e2050523ee`
- Opdracht `sh scripts/verify-release.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `8edd7ccf8713`, spec `46e2050523ee`
- Eerdere controlerondes: 0

#### Hoofdbranch

- Hoofdbranch `75e09fa34bb1` samengevoegd vóór de review: merge `770415ae5001`
- Controles op het samengevoegde resultaat (item #7792): uitkomst green

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `8edd7ccf8713`, spec `46e2050523ee`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #7792): controles green in 120 s, review in 41 s

#### Acceptatieproeven

- Versie `770415ae5001`: AKKOORD

#### Eigenaarsbesluiten

- 2026-12-10 00:10:43: beschermde paden geaccepteerd: `scripts/release.sh`
- 2026-12-10 00:33:13: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
