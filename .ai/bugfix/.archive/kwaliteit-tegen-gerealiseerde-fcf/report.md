# Kwaliteit tegen de gerealiseerde vrije kasstroom

**Status:** open
**Doel:** het kwaliteitsoordeel weegt gebeurtenissen af tegen de kasstroom die het bedrijf echt genereert, voor elk
bedrijf op dezelfde manier. Nu zegt het Apple-advies "F-vrije kasstroom 2026 ontbreekt; de margeverbetering bewijst
daardoor geen structurele kasweerbaarheid", terwijl het rapport een gerealiseerde vrije kasstroom van 135,5 mrd
toont. Kans en Risico herhalen dat argument.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes); KISS, YAGNI en DRY. Alleen de adviesprompt
(`backend/src/aimm/application/aanbeveling_prompt.py`); de waarde staat al in de run. Geen herberekening, geen nieuw
begrip, geen nieuw scherm.
**Vastgelegd:** 8 december 2026, na het eerste Apple-rapport (besluit Erwin: "Ja, schrijven").

## Symptoom

Apple-rapport, run 6660cf02, p. 1 en p. 4: "Kwaliteit (O): Tariefteruggaven zijn onbecijferd en F-vrije kasstroom
2026 ontbreekt …"; p. 4 kasbrug: "Vrije kasstroom 135,5 … Gerealiseerd $135.493.000.000".

## Oorzaak

De gerealiseerde vrije kasstroom staat al in de prompt als `M.kasbrugtoets.gerealiseerd`, met waarde of reden,
valuta, boekjaar en definitie (`aanbeveling_prompt.py` r.118–146). De instructie (r.186–191) laat eenmalige
gebeurtenissen echter afwegen tegen `F.vrije_kasstroom_onderneming` (de eigen definitie van de onderneming) en
verbiedt de gerealiseerde waarde uit de kasbrug als noemer. Apple publiceert geen eigen cijfer; de schrijver vindt
dan geen noemer en leest dat als ontbrekende kasstroom. Waar een eigen cijfer er wel is, verschilt de definitie per
bedrijf.

## Gewenst gedrag

1. **Eén noemer.** De instructie laat eenmalige gebeurtenissen afwegen tegen de opgeslagen
   `M.kasbrugtoets.gerealiseerd`, met boekjaar, valuta en definitie. Het verbod op die waarde als noemer vervalt. De
   waarde staat één keer in de prompt; `_feiten` rekent niets opnieuw uit.
2. **Eigen cijfer alleen ter vergelijking.** `F.vrije_kasstroom_onderneming` (of de oude Ahold-naam) blijft in F
   zoals nu, als vergelijking met haar vindplaats; zij is geen noemer.
3. **Zonder gerealiseerde waarde** (status niet bruikbaar, of een run zonder kasbrugtoets) benoemt de schrijver die
   beperking met de opgeslagen reden, zonder een getal te verzinnen, zoals nu.
4. **Wat Erwin daarna ziet:** in een nieuw Apple-advies weegt Kwaliteit gebeurtenissen af tegen de gerealiseerde
   vrije kasstroom over 2026 (ongeveer 135,5 mrd), en noemt het advies die kasstroom niet meer ontbrekend.

## Acceptatie

- `backend/tests/test_aanbevelingsopdracht.py`, bij `test_adviesbeurt_toetst_opgeslagen_run_met_model_en_jaarfeiten`:
  - normaal geval: de prompt van een run zonder `vrije_kasstroom_onderneming` en met een bruikbare opgeslagen
    `kasbrugtoets.gerealiseerd` noemt die als noemer en bevat het oude verbod niet meer;
  - faalgeval: bij een onbruikbare `gerealiseerd` noemt de prompt de opgeslagen reden en geen getal.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- Geen live-proef: de prompt is met de test gedekt; een proefadvies kost een AI-run zonder extra bewijs. Na de
  release start Erwin (of Claude Code op zijn verzoek) een nieuw Apple-advies en leest het kwaliteitsoordeel.

## Beschermde invarianten

- Het advies blijft oordeel (O); de modeluitkomst (M) verandert niet.
- Opgeslagen aanbevelingen blijven ongewijzigd.

## Buiten deze opdracht

- De takken voor `vrije_kasstroom_ahold` in `kasbrug.py`, `rapport_schema.py` en `use_cases.py`: blijven, zodat
  oude runs en rapporten gelijk blijven.
- De waarderingscurve en de impliciete groei (eigen bugfix `waarderingscurve-uit-de-run`).
- Afgekapte toelichtingen op p. 5 en bedragen tot op de cent: todo-item.

## Reparatie

De adviesprompt vroeg om het eigen bedrijfscijfer in F en verbood de al opgenomen realisatie uit de kasbrug
als noemer. Daardoor meldde de schrijver bij Apple een ontbrekende kasstroom.

De prompt gebruikt voor Kwaliteit, Kans en Risico de opgeslagen `M.kasbrugtoets.gerealiseerd` als enige noemer,
met boekjaar, valuta en definitie. Een eigen bedrijfscijfer dient alleen ter vergelijking. Als de realisatie
onbruikbaar is of de kasbrugtoets ontbreekt, laat de prompt de beperking benoemen met de opgeslagen reden
indien beschikbaar. De samenstelling van de promptgegevens is gelijk gebleven.

De bestaande test van de adviesbeurt controleert nu ook een run zonder eigen bedrijfscijfer. Zij vereist de
opgeslagen realisatie als enige noemer, één vermelding van het bedrag en afwezigheid van het oude verbod.
De test voor ontbrekende beoordelingsinvoer controleert de opgeslagen reden en een lege waarde bij een
onbruikbare realisatie, plus de invoer voor een run zonder kasbrugtoets.

<!-- promptmanager-loop-run-trace run=375 -->
### Runspoor looprun #375

Dit runspoor vat het opgeslagen bewijs van looprun #375 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 375
- Keten: `Bugfixlus`
- Branch: `delivery/run-375-kwaliteit-tegen-gerealiseerde-fcf` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `c961324b5f4c`, spec `fd40d8163195`

#### Release

- Releasecommit: `fde7aa311d55`
- Mergecommit: `84b13ba92a9a`
- Gedeployde commit: `84b13ba92a9a`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_market_integration.py`, `tests/test_onderbouwing_integration.py`
- Opdracht `sh scripts/check.sh 6183caf357cd35bf62454e151fbeed80c7853da5`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `c961324b5f4c`, spec `fd40d8163195`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_document_delete_integration.py tests/test_document_volledig_verwijderen_integration.py tests/test_eerste_analyse_integration.py tests/test_market_integrat…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `c961324b5f4c`, spec `fd40d8163195`
- Eerdere controlerondes: 0

#### Hoofdbranch

- Hoofdbranch `0a89961a39ab` samengevoegd vóór de review: merge `7d823cc395c3`
- Controles op het samengevoegde resultaat (item #6996): uitkomst green
- Hoofdbranch `2d750c201d0d` samengevoegd na de acceptatie: merge `fde7aa311d55`
- Controles op het samengevoegde resultaat (item #7015): overgenomen van item #6996, de hoofdbranch bracht alleen Markdown

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `c961324b5f4c`, spec `fd40d8163195`, bevindingen: 1
  - middel: Bij een run met Aholds gepubliceerde vrije kasstroom van € 2,6 mrd over 2025 hoort de opgeslagen vindplaats mee te gaan naar de schrijver, maar '\_feiten' geeft alleen het bedrag en de valuta door en laat 'herkomst.bronnen\[\].vindplaats' weg, waardoor de vergelijking haar bronverwijzing verliest.
  - Tegelijk met de controles (item #6996): controles green in 79 s, review in 85 s

#### Acceptatieproeven

- Versie `7d823cc395c3`: geen gevraagde controles

#### Eigenaarsbesluiten

- 2026-12-08 20:06:54: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
