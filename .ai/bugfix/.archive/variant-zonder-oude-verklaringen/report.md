# Variant zonder verouderde verklaringen

**Status:** open
**Methode met bron:** Een verklaring hoort bij de berekening die zij verklaart. AIMM past die regel al toe bij een
herziening met agent: "Een bevestigde verklaring, ook die van het vertrekpunt, blijft alleen bij dezelfde berekening
staan" (`_KasbrugContext` in `application/eerste_analyse.py`, vergelijking via `_kasbrugbasis`). Een variant zonder
agent volgt dezelfde regel.
**Doel:** Een nieuwe analyse als variant (zonder agent) neemt geen kasbrugverklaring en geen beslissende lacunes van
haar ouder over die bij een andere berekening of een ander snapshot horen. Zo leest de aanbeveling geen tegenstrijdigheid
die niet bestaat. Dat geldt voor elk aandeel.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes), [codestandaard](../../../../.claude/rules/coding-standards.md)
en [testing.md](../../../../.claude/rules/testing.md); het bestaande mechanisme hergebruiken (`snapshotvariant` in
`analytics/snapshotvariant.py`, `Runs.nieuwe_analyse`, de vergelijking `_kasbrugbasis` en de kasbrugtoets in
`analytics/kasbrug.py`); één regel voor herziening en variant; geen nieuw veld, geen UI-wijziging.
**Vastgelegd:** 12 december 2026, uit bevinding H2 van de controle van Lululemon (analyse nr. 3, `944d2b1f`,
snapshot `367f81b0`; [verslag](../../../../artifacts/controle/LULU-2026-12-12/verslag.md), lokaal) en M2 van de controle
van ASML (analyse nr. 2, `7e4d29b6`; [verslag](../../../../artifacts/controle/ASML-2026-12-12/verslag.md), lokaal).

## Symptoom

Lululemon, analyse nr. 3 (variant van nr. 2 op een nieuw snapshot): de kasbrugtoets rekent Basis-J1 USD 1.086,34 mln
tegen USD 921,68 mln gerealiseerd, status afwijkend. De verklaring daarbij komt woordelijk uit nr. 1 en 2 en noemt
"basis-J1 USD 610,32 mln". De aanbeveling leest dat als "intern tegenstrijdige kasbrug" en adviseert HOUDEN tegen de
modelzone KOPEN in. Ook de lacune "P0 gebruikt slot 8 december 2026" kwam mee, terwijl P0 de slotkoers van
11 december is. Bij ASML nam analyse nr. 2 de negen lacunes van nr. 1 woordelijk over, waaronder "Werkkapitaal
combineert verschillende peildata" (opgelost door run 471) en "TTM-EBIT uit US GAAP" (opgelost door run 477).

## Oorzaak

`snapshotvariant` kopieert alle aannames van de ouder behalve de normen, dus ook `kasbrugafwijking` en
`beslissende_lacunes`. De kasbrugtoets telt een overgenomen verklaring als "verklaard", ook als de berekening die zij
verklaarde veranderde. Bij een herziening met agent bewaakt `_KasbrugContext` dit wel; bij een variant zonder agent
niet.

## Gewenst gedrag

1. **Kasbrugverklaring alleen bij dezelfde berekening.** Een variant behoudt `kasbrugafwijking` van de ouder alleen
   als haar kasbrugberekening gelijk is aan die van de ouder (`_kasbrugbasis`, dezelfde vergelijking als bij een
   herziening). Anders vervalt de verklaring: de kasbrugtoets meldt dan bij een verschil boven 10% "afwijkend ·
   onverklaard" met de bestaande reden. Herziening en variant gebruiken daarvoor één gedeelde vergelijking.
2. **Lacunes horen bij hun snapshot.** Een variant op een ander snapshot dan de ouder neemt de beslissende lacunes van
   de agent niet over. Lacunes die AIMM zelf per run toevoegt (zoals het indexvoorbehoud) blijven. Een variant op
   hetzelfde snapshot (alleen andere kansen of normen) houdt de lacunes van de ouder.

*Erwin ziet bij een nieuwe analyse van Lululemon een kasbrug "afwijkend · onverklaard" zonder de USD 610,32 mln van
analyse nr. 2, en geen lacune over P0 van 8 december; de aanbeveling noemt geen kasbrugconflict meer.*

## Acceptatie

- `backend/tests/test_nieuwe_analyse.py` of `backend/tests/test_nieuwe_analyse_integration.py`, door bestaande tests
  aan te passen of aan te vullen, per regel één normaal en één faalgeval: een variant met dezelfde kasbrugberekening
  houdt de verklaring; een variant met een andere berekening verliest haar en toont "onverklaard"; een variant op een
  ander snapshot heeft geen lacunes van de ouder maar wel het eigen voorbehoud; een variant op hetzelfde snapshot met
  andere kansen houdt de lacunes.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Bestaande runs, aanbevelingen en hun uitkomst blijven gelijk.
- De herziening met agent (`_KasbrugContext`) gedraagt zich als nu.
- Aannames en hun redenen, behalve `kasbrugafwijking` en `beslissende_lacunes`, gaan zoals nu mee naar de variant.

## Buiten deze opdracht

- Redenen van andere aannames met getallen uit de ouder (zoals de methodereden "omzet valt terug op boekjaar 2025").
- P0 in de invoer van de aanbeveling (todo, controle ASML 12 december M1).
- Een agentbeurt na elke variant.

## Reparatie

**Oorzaak.** `Runs.nieuwe_analyse` gaf de aannames uit `snapshotvariant` ongewijzigd aan `maak`, dus ook
`kasbrugafwijking` en `beslissende_lacunes` van de agent. Alleen de herziening met agent (`_KasbrugContext`) toetste
of de verklaring bij dezelfde berekening hoort.

**Wijziging.**
- `_kasbrugbasis` verhuist als `kasbrugbasis` naar `analytics/run_output.py`, naast `bereken_kasbrug`. Herziening
  (`application/eerste_analyse.py`) en variant gebruiken nu dezelfde vergelijking; de herziening werkt verder als nu.
- `Runs.nieuwe_analyse` (`analytics/runs.py`) laat na `snapshotvariant` en `uitgangspunten` twee dingen vervallen:
  `beslissende_lacunes` bij een ander snapshot dan de ouder, en `kasbrugafwijking` als `_zelfde_kasbrug` een andere
  kasbrugberekening vindt dan de `kasbrugtoets` van de ouder (of de ouder er geen heeft). `_zelfde_kasbrug` lost de
  variant op zonder de verklaring, net als `_KasbrugContext`. Voorbehouden van AIMM, zoals het terugval- of
  indexvoorbehoud, zet `los_op` per run in de opgeloste invoer; die blijven dus. Een variant op hetzelfde snapshot
  houdt de lacunes.
- `maak` krijgt `vervallen`. `_valideer_variant` telt die velden als verklaard, net als de aanvulling door AIMM.
  Zonder deze parameter weigert `maak` de variant met "Gewijzigde variantvelden vereisen een reden:
  beslissende_lacunes…". De bestaande aanvulstap van `maak` staat nu in `_gevuld`, zodat `_zelfde_kasbrug` hem
  hergebruikt. `snapshotvariant` zelf is niet gewijzigd: de vraag aan de agent bij een herziening blijft gelijk.

**Bewijs.** `backend/tests/test_nieuwe_analyse.py::test_variant_houdt_verklaring_en_lacunes_alleen_bij_hun_berekening_en_snapshot`
maakt een ouder met een afwijkende, verklaarde kasbrug en een lacune van de agent. Daarna controleert de test vier
gevallen:
1. Een variant op een ander snapshot met dezelfde kasbrugberekening houdt de verklaring. De lacune van de ouder is
   weg en het voorbehoud "Geen kwartaalopening" van AIMM staat er wel.
2. Een variant met een andere operationele kasstroom krijgt "onverklaard" met de bestaande reden.
3. Een variant op hetzelfde snapshot met andere kansen houdt de lacune.
4. Die variant houdt ook de verklaring.

Zonder de wijziging in `runs.py` faalt de test op de lacune. Met alleen de lacuneregel faalt hij op "verklaard" ≠
"onverklaard". `sh scripts/check.sh` gaf exit 0 (LAAG 1 GESLAAGD). `test_nieuwe_analyse_integration.py`,
`test_eerste_analyse_integration.py` en `test_runopslag_integration.py` gaven samen 17 passed. De overige
integratietests uit `verify-select.sh main` heb ik niet zelf gedraaid.

<!-- promptmanager-loop-run-trace run=483 -->
### Runspoor looprun #483

Dit runspoor vat het opgeslagen bewijs van looprun #483 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 483
- Keten: `Bugfix`
- Branch: `delivery/run-483-variant-zonder-oude-verklaringen` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `8aff986cb556`, spec `a6d4c9ac5c99`

#### Release

- Releasecommit: `964351a7868c`
- Mergecommit: `0e62c6a4cd87`
- Gedeployde commit: `0e62c6a4cd87`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_kwartaalopening_document.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_tekstbegrippen.py`, `tests/test_waarneming_integration.py`
- Opdracht `sh scripts/check.sh a9f2337e0ba92f1bdeb759ed521f5dad81909ad2`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `8aff986cb556`, spec `a6d4c9ac5c99`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `8aff986cb556`, spec `a6d4c9ac5c99`
- Eerdere controlerondes: 0

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel PASS, score 10, gecontroleerde versie inhoud `8aff986cb556`, spec `a6d4c9ac5c99`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #8625): controles green in 83 s, review in 35 s

#### Acceptatieproeven

- Versie `964351a7868c`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-12-12 03:02:52: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
