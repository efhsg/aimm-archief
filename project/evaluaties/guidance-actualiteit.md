# Actualiteit en verslagperiode van guidance

**Datum:** 14 december 2026.
**Status:** open vervolg, gekozen door Erwin bij de worktreecontrole; geen bouwopdracht gestart.

Het [MVP](../aimm_mvp.md#a2-notatie-gegevens-en-tijdas) vraagt per input om periode en
herkomst. Een oude vooruitblik als actueel anker kan groei, waarde en advies veranderen.
Daarom staat dit punt op de [todo](../aimm_todo.md#open).

## Vastgesteld in code en Git

- Run 462 bouwde de controle uit het [guidancerapport](../../.ai/bugfix/.archive/guidance-verslagperiode/report.md):
  een nieuwer periodiek bericht zonder vooruitblik laat oudere guidance niet meetellen.
- Commit `eb69ea59640209576fe8e080a7c7f42b1e789e53` uit run 464 verwijderde
  `_outdated_guidance`, `_report_end` en de bijbehorende integratietest.
- Op gecontroleerde `main` (`9baf6741`) zegt `_text_confirmation` in
  [completeness.py](../../backend/src/aimm/evidence/completeness.py) expliciet dat een
  nieuwer bericht zonder citaat de keuze niet verandert.
- [SnapshotSource](../../backend/src/aimm/evidence/contracts.py) draagt geen
  `period_end` voor het citaat. De ongecommitteerde patch van run 461 voegt dat veld,
  opslag, API-doorgifte, promptinstructie en een test toe. Zij herstelt de selectiecontrole niet.

Dit is een statische bevinding; het effect op een actuele analyse is nog niet live beproefd.

## Gericht vervolg

Reproduceer oudere guidance naast een nieuwer bericht zonder vooruitblik en bepaal welke
verwachting op de peildatum geldig is. Herstel de bronregel waar nodig en behoud de
verslagperiode van het gekozen citaat in het snapshot en de analyse. Kapitaalbeleid en
hoofdrisico’s vragen hun eigen geldigheidsbeoordeling. Behoud bestaande snapshots en runs.
Gebruik de patch van run 461 als referentie; neem de oude branch niet integraal over.

## Veiliggesteld werk

De lokale back-up `artifacts/worktree-backups/20261214T133933Z/` bevat een zelfstandige
Git-bundle, de tien gewijzigde bestanden van run 461 met patches en twaalf proeflogs van
runs 352, 461 en 531. Herstellen en SHA-256-controles slaagden. Deze back-up staat buiten Git.
De vier achtergebleven worktrees, inclusief `docs/overzicht-prototype`, zijn op verzoek
van Erwin via het PromptManager-paneel verwijderd, met hun testomgevingen. PromptManager
bewaarde daarnaast de proeflogs buiten de verwijderde worktrees.

Run 352 behoeft geen herintegratie: run 353 nam de bruikbare SEC-keten over en liet de
afwezigheidsregels expliciet weg. Run 531 is opgevolgd door het nieuwere
aanvullingsmechanisme en run 550; de open bevindingen daarvan staan al op de todo.
