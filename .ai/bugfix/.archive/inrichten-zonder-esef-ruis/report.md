# Inrichten: geen ESEF-zoektocht buiten de EER en geen "niets te doen"-teksten

**Status:** open
**Doel:** het inrichten roept alleen de bronnen aan die voor het aandeel gelden, en het overzicht zegt niets als er
niets is. Nu zoekt AIMM ook bij een aandeel van buiten de EU en de EER in het ESEF-register, en tonen drie teksten dat
de belegger niets hoeft te doen. Dat geeft onrust terwijl alles goed gaat.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes); KISS. Eén regel voor "ESEF van toepassing", in de
backend; het scherm leest haar uit de API en houdt geen eigen landenlijst. Het scherm volgt
[ui.md](../../../../.claude/rules/ui.md). Elk aandeel; Apple (`US0378331005`) en Novo Nordisk B (`DK0062498333`) zijn
proefgevallen. Ontwerp: [design.md](design.md).
**Vastgelegd:** 9 december 2026, na de live-test van Erwin op aimm-dev. Specreview 293 verwerkt (M1, L1, L2, L4).

## Symptoom

1. **ESEF wordt altijd geprobeerd.** Bij het inrichten van een aandeel met een ISIN van buiten de EER (Apple, Nvidia)
   toont Inrichten "AIMM zoekt in het ESEF-register" en vraagt AIMM het register. Pas daarna volgt "Zonder ESEF"; is
   het register onbereikbaar, dan volgt een foutmelding. De stap Rapportage-identiteit staat daarna `onvolledig`.
2. **"Niets te doen" in beeld.** Het dossieroverzicht toont "Jij hoeft nu niets te doen." tijdens een stap van
   Inrichten, "Niets vraagt nu een handeling." in een lege kaart Te doen, en "Niets bezig, niets mislukt" in de
   titelregel van Activiteit. De lege of rustige toestand is al zichtbaar zonder die tekst.

## Oorzaak

1. `establish_reporting_identity` in `backend/src/aimm/application/use_cases.py` zoekt altijd in het register. Het
   ISIN-land telt alleen achteraf, in de weergave (`EEA` en `esefNotApplicable` in
   `frontend/src/components/company-data.tsx`). `setupSteps` in `dossier-setup.tsx` maakt elke "zonder ESEF"
   `incomplete`.
2. `SetupTask` in `ui.tsx`, de kaart Te doen in `dossier-overview.tsx` en `ActivityCard` in `dossier-activity.tsx`
   tonen een vaste tekst voor de toestand zonder handeling.

## Gewenst gedrag

1. **ESEF alleen binnen de EER.** De backend bepaalt "ESEF van toepassing" uit het ISIN-land: de landen van de EER
   (de bestaande lijst `EEA` verhuist naar de backend, als één functie in de module Securities, die het ISIN bezit;
   `establish_reporting_identity` en de securityrespons gebruiken haar). Bij een ISIN van buiten de EER legt het vaststellen van de
   rapportage-identiteit direct "zonder ESEF" vast, zonder registerrequest. Zonder ISIN en binnen de EER blijft het
   zoeken zoals nu; de noteringsbeurs telt niet (Novo op XLON blijft ESEF zoeken).
2. **Het scherm volgt de API.** De securityrespons levert of ESEF van toepassing is; `esefNotApplicable` gebruikt dat
   in plaats van de eigen lijst. Is ESEF niet van toepassing, dan toont Inrichten geen zoekstap in het ESEF-register,
   is de stap Rapportage-identiteit `klaar` (niet `onvolledig`) en zegt zij "Zonder ESEF: ESEF geldt alleen voor de EU
   en de EER" met de bestaande link "Toch zoeken in Gegevens".
3. **Geen tekst voor niets.** Weg: "Jij hoeft nu niets te doen.", "Niets vraagt nu een handeling." en "Niets bezig,
   niets mislukt". Zonder punten verschijnt de kaart Te doen niet, ook tijdens Inrichten (de verwijzing "Voor het
   inrichten … ga je naar Inrichten" vervalt; het blok Inrichten staat al op het overzicht); wel tijdens laden en bij
   een leesfout. De zin
   "Dat zegt niets over volledigheid: …" verdwijnt mee, want Dekking toont de bruikbaarheid al. De
   ingeklapte titelregel van Activiteit noemt alleen feiten: onvolledige taken, nieuwe gegevens na het snapshot of
   de laatste taak met tijdstip.
4. **Wat Erwin daarna ziet:** bij een nieuw aandeel Apple gaat Inrichten zonder ESEF-zoektocht en zonder melding naar
   Bedrijfsdata importeren; de stap Rapportage-identiteit staat op `klaar`. Op het overzicht van een aandeel zonder
   open punten staat geen kaart Te doen en geen zin "niets"; Activiteit toont "laatste: …, {tijd}".

## Acceptatie

- `backend/tests/test_reporting_identity_integration.py`: een ISIN van buiten de EER legt "zonder ESEF" vast zonder
  registerrequest; een ISIN uit de EER zoekt zoals nu. Pas de bestaande gevallen aan; geen nieuwe testmodule.
- `sh scripts/check.sh` slaagt, net als de tests die `sh scripts/verify-select.sh main` noemt; bestaande proeven die
  de geschrapte teksten eisen (zoals `scripts/invoerbehoud.mjs`), volgen mee.

`sh scripts/verify-esef-niet-van-toepassing-live.sh --acceptatie`
Het script vervangt de aanroep van `without-esef` door `establish` en eist status `without_esef`. Erwin opent het
genoemde Apple-dossier en ziet resultaat 4: Rapportage-identiteit `klaar`, geen kaart Te doen zonder punten en geen
zin "niets".

## Beschermde invarianten

- Een aandeel met ISIN uit de EER, of zonder ISIN, zoekt en bevestigt de rapportage-identiteit zoals nu; "Toch zoeken
  in Gegevens" blijft werken voor elk aandeel.
- Een opgeslagen ESEF-identifier en de import van ESEF veranderen niet.
- De volgorde, badges en rijen van Activiteit bij `bezig`, `mislukt` en `onvolledig` blijven zoals in de
  [vorige bugfix](../activiteit-rust-en-ernst/report.md); alleen de titelregel volgt dit ontwerp.

## Buiten deze opdracht

- Bestaande dossiers met "zonder ESEF" krijgen geen nieuwe datum; alleen de weergave volgt de API.
- Een niet-EER-onderneming met een notering op een EU-beurs (zeldzaam): ESEF via "Toch zoeken in Gegevens".

## Reparatie

- **Oorzaak.** `establish_reporting_identity` zocht vóór de landregel in beeld kwam. Inrichten behandelde elke
  uitkomst `without_esef` als onvolledig. De rustige teksten stonden vast in de schermonderdelen.
- **Wijziging.** Securities bepaalt `esef_applicable` op basis van het ISIN en geeft het resultaat via de
  securityrespons door. `establish` gebruikt buiten de EER direct de bestaande opslagroute voor `without_esef`.
  Inrichten slaat dan de zoekweergave over, toont de opgeslagen uitkomst als `klaar` en houdt de link naar Gegevens.
  Bij een ontbrekende EODHD-identifier blokkeert de melding de importstap zodra deze aan de beurt is.
  Te doen blijft zichtbaar bij punten, laden of leesfouten. Activiteit telt een afgeronde import mee voor het laatste
  tijdstip tijdens Inrichten, waar de importrij zelf staat.
- **Proef.** De bestaande integratiegevallen eisen `without_esef` met opgeslagen datum en nul bronrequests voor het
  Apple-ISIN en bevestiging via het register voor een Nederlands ISIN met een doelnotering op XLON. De browserproef
  houdt het antwoord voor de ADR vast en controleert de weergave tijdens en na het vaststellen, ook zonder
  EODHD-identifier. Het Apple-script gebruikt nu `establish` en controleert `without_esef`.
- **Controles.** Ruff, mypy, ESLint, TypeScript, de importgrenzen, de OpenAPI-driftcontrole en de scriptsyntaxis
  zijn gecontroleerd. De gedragstests zijn in deze stap niet uitgevoerd.

- **Herstel R1-F1.** Bij het verbergen van de lege kaart Te doen was ook de volgordecontrole voor een gevulde kaart
  geschrapt. De importherpoging laat de open documentperiode in de fixture staan. De bestaande browserproef
  controleert opnieuw dat op 375 px na de geslaagde herpoging het documentpunt zichtbaar is en Te doen boven
  Dekking staat. De proef zonder open punten controleert al dat de kaart verdwijnt.

<!-- promptmanager-loop-run-trace run=386 -->
### Runspoor looprun #386

Dit runspoor vat het opgeslagen bewijs van looprun #386 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 386
- Keten: `Bugfixlus`
- Branch: `delivery/run-386-inrichten-zonder-esef-ruis` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `cdc5c6b25c55`, spec `64317357cf99`

#### Release

- Releasecommit: `cd5dea37a730`
- Mergecommit: `bca066279be8`
- Gedeployde commit: `bca066279be8`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `sh scripts/verify-invoerbehoud.sh`
- Testdienst hergebruikt van item #7179 (basis `6be2297e0814`): `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Opdracht `sh scripts/check.sh 6be2297e0814e8c3dc9097d51b038289649a0c1a`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `cdc5c6b25c55`, spec `64317357cf99`
- Opdracht `sh scripts/verify-invoerbehoud.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `cdc5c6b25c55`, spec `64317357cf99`
- Eerdere controlerondes: 1

#### Hoofdbranch

- Hoofdbranch `c996143d3316` samengevoegd na de acceptatie: merge `cd5dea37a730`
- Controles op het samengevoegde resultaat (item #7200): overgenomen van item #7190, de hoofdbranch bracht alleen Markdown

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `106da8c75174`, spec `64317357cf99`, bevindingen: 2
  - hoog: Na de geslaagde herpoging op 375 px moet Te doen met het nog open documentpunt boven Dekking blijven staan, maar de reparatie verwijdert die volgordecontrole terwijl de fixture op regel 585 nog steeds een open periode levert.
  - middel: Krijgt Novo vóór het eerste snapshot naast geslaagde ESEF-rapportages één mislukte rapportage, dan hoort de ingeklapte titelregel ‘Bedrijfsdata importeren onvolledig’ te tonen, maar 'localTasks' filtert de import weg en de titelregel neemt tijdens Inrichten alleen een import met status 'klaar' teru…
  - Tegelijk met de controles (item #7179): controles green in 112 s, review in 126 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `cdc5c6b25c55`, spec `64317357cf99`, bevindingen: 1
  - middel: Wanneer bij Novo Nordisk B vóór het eerste snapshot één ESEF-rapportage faalt naast geslaagde rapportages, hoort de ingeklapte titelregel ‘Bedrijfsdata importeren onvolledig’ te tonen, maar de reparatie laat de bestaande importfilter op regel 81 ook voor de titelregel gelden en neemt op regel 217 a…
  - Tegelijk met de controles (item #7190): controles green in 75 s, review in 46 s

#### Acceptatieproeven

- Versie `8f2a025c1ecb`: AKKOORD

#### Eigenaarsbesluiten

- 2026-12-09 02:26:20: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
