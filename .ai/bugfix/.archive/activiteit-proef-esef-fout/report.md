# Activiteitproef stopt bij één mislukte ESEF-rapportage

**Status:** open
**Doel:** de live-proef van spec 52 bewijst met echte gegevens wat Erwin in Activiteit ziet. Nu stopt de proef vóór
de eerste eis zodra één ESEF-rapportage van Novo Nordisk B niet slaagt, en het log zegt niet welke of waarom.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes); KISS. Alleen
`scripts/verify-activiteit-live.sh`; geen productcode.
**Vastgelegd:** 8 december 2026, na de herhaalde proef (besluit Erwin: "Bugfixrapport schrijven"). Specreview 293
review_1 verwerkt (F1 optie A, F2, F3).

## Symptoom

Run 361 is geaccepteerd zonder live-bewijs: in de acceptatieomgeving gaf het register HTTP 503 bij het vaststellen.
De herhaling in een eigen proefproject (`artifacts/verify-activiteit-live-20261208T133434Z.log`) kwam verder:
identiteit bevestigd, koersen, dividenden en splitsingen `published`. Daarna stopte zij met "ESEF-import leverde geen
volledig geslaagde uitkomst op", zonder snapshot, marktimport of één `EIS`-regel.

## Oorzaak

`verify-activiteit-live.sh` (stap `inrichten`) eist dat élke uitkomst van `POST /imports/esef` slaagt en stopt bij één
`error` of `failed`. Novo heeft meerdere jaarverslagen; één mislukte rapportage breekt zo de hele proef. De spec vraagt
alleen dat het script ESEF importeert en daarna een snapshot maakt. Het script schrijft de fout van ESEF niet in het
log.

## Gewenst gedrag

1. **ESEF stopt de proef niet.** Het script schrijft per ESEF-uitkomst het boekjaar of de rapportage en de fout in het
   log, en gaat door met het snapshot; een lege ESEF-uitkomst wordt ook gelogd en stopt de proef niet. Het snapshot
   heeft geen geslaagde ESEF-rapportage nodig.
2. **Eisen volgen de tekst van spec 52.** De eis voor Bedrijfsdata toetst alleen `nieuwer_dan_snapshot`, niet de
   status; de eis voor de lijst toetst alleen dat Novo `mislukt` is, niet welke taak. Een mislukte ESEF-rapportage
   mag zo Bedrijfsdata `mislukt` maken zonder dat de proef faalt. De andere eisen blijven ongewijzigd.
3. **Wat Erwin daarna ziet:** het log van de proef noemt per eis GESLAAGD of MISLUKT, en bij een mislukte ESEF-rapportage
   welke en waarom.

## Acceptatie

`sh scripts/verify-activiteit-live.sh --acceptatie`
Het log bevat de `EIS`-regels uit spec 52, alle GESLAAGD, en bij een mislukte ESEF-rapportage een regel met de fout.
Erwin opent in de acceptatieomgeving **Aandelen** en **Novo Nordisk B** en ziet resultaat 6 van
[spec 52](../../../features/.archive/52-volgen-wat-aimm-doet/spec.md); noemt het log een mislukte ESEF-rapportage, dan
staat ook Bedrijfsdata importeren op `mislukt` met die reden, en kan de lijst bij Novo die taak noemen.

## Beschermde invarianten

- De proef draait nooit tegen aimm-dev; de opruiming na de proef blijft gelijk.
- De andere stappen (identiteit, EODHD-datasets, fundamentals na het snapshot, herstart tijdens de marktimport)
  stoppen de proef nog steeds bij een fout.

## Buiten deze opdracht

- Een register dat bij het vaststellen HTTP 503 geeft: dat blijft een externe storing; de proef opnieuw draaien.
- Waarom een ESEF-rapportage van Novo mislukt; volgt pas als het log van deze proef een vaste oorzaak toont.
- PromptManager staat geen tweede acceptatieproef op dezelfde versie toe na een externe storing (eigen punt in PM).

## Reparatie

- **Oorzaak.** Het script stopte bij een lege ESEF-uitkomst of één mislukte rapportage. De twee controles op
  Activiteit eisten bovendien `klaar` bij Bedrijfsdata en Marktgegevens aanvullen als taak in de lijst.
- **Wijziging.** Het script logt per rapportage het bron-ID, periode-einde en resultaat, met de fout uit
  de uitkomst of het importrecord. Ook een lege lijst krijgt een logregel. Daarna volgt het snapshot.
  Bedrijfsdata slaagt op `nieuwer_dan_snapshot` en de lijst slaagt op `mislukt` bij Novo.
- **Kleinste regressieproef.** Geef `inrichten` één ESEF-uitkomst met een `failed` importrecord met fouttekst
  en verder geslaagde API-antwoorden. Verwacht de rapportage en reden in het log, gevolgd door het snapshot
  en de fundamentals. Herhaal met een fout rechtstreeks in de uitkomst en met een lege lijst.
  Geef `stand` vervolgens Bedrijfsdata met `mislukt` en `nieuwer_dan_snapshot: true`, en een lijstregel met
  `mislukt` voor Bedrijfsdata. Met de overige eisen voldaan moeten alle `EIS`-regels `GESLAAGD` tonen.
  De oude versie strandt in elk van deze gevallen. De proef is niet uitgevoerd in deze stap.

<!-- promptmanager-loop-run-trace run=364 -->
### Runspoor looprun #364

Dit runspoor vat het opgeslagen bewijs van looprun #364 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 364
- Keten: `Bugfixlus`
- Branch: `delivery/run-364-activiteit-proef-esef-fout` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `ddd1c46eabe8`, spec `6efc35a3e0c6`

#### Release

- Releasecommit: `0e0b424a2590`
- Mergecommit: `8f160c22bcda`
- Gedeployde commit: `8f160c22bcda`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`
- Opdracht `sh scripts/check.sh f33f7cff8fd963a88dc15a995afa2a45b19754c5`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `ddd1c46eabe8`, spec `6efc35a3e0c6`
- Eerdere controlerondes: 0

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `ddd1c46eabe8`, spec `6efc35a3e0c6`, bevindingen: 2
  - middel: Als het rapportageregister na de bevestigde identiteit bij het ophalen van Novo’s rapportagelijst HTTP 503 geeft, vertaalt backend/src/aimm/application/http.py:1952 die storing naar HTTP 503 en stopt call() op regel 42 vóór het snapshot en alle EIS-regels, terwijl rapportregels 27–29 vereisen dat d…
  - laag: Bij een teruggedraaide opslag van één Novo-rapportage logt het script de fout terecht, maar backend/src/aimm/application/use\_cases.py:686–695 levert die fout zonder importrecord en Activiteit kan haar daardoor niet tonen zoals de acceptatie eist binnen de grens van alleen scriptwijzigingen op rappo…
  - Tegelijk met de controles (item #6820): controles green in 4 s, review in 108 s

#### Acceptatieproeven

- Versie `0e0b424a2590`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-12-08 15:26:39: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
