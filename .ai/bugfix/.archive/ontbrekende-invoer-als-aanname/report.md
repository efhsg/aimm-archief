# Ontbrekende invoer als aanname, en een proef die doorgaat zoals de gebruiker

**Status:** uitgerold in run 550 op 14 december 2026. De eigenaar accepteerde de release na een afgekeurde ketenproef. [Vervolgpunten](../../../../project/aimm_todo.md#open).
**Methode met bron:** geen nieuw rekenwerk. Een ontbrekend gegeven wordt analistinvoer met reden en bron, door een
agent geschreven ([workflow.md](../../../../.claude/rules/workflow.md#samenwerking)); de rekenkern gebruikt dat mechanisme
al voor de opening (`analytics/_run_input.py`, `_vul_in`: "vereist een aanname met reden of een snapshotverwijzing").
**Doel:** elk aandeel binnen of buiten de modelvorm komt tot een eerste analyse, ook als een marktgegeven of een
EV-post in het snapshot ontbreekt. De ketenproef over de [proefset](../../../../project/evaluaties/proefset.md) stopt een
aandeel alleen waar de gebruiker ook niet verder kan.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes) (geen knellende poorten),
[codestandaard](../../../../.claude/rules/coding-standards.md) en [testing.md](../../../../.claude/rules/testing.md).
Hergebruik het aannamemechanisme met reden van de opening, de bestaande vraag van de eerste analyse en
`scripts/verify-proefset-live.sh`. Geen nieuw begrip, geen nieuwe bron, geen migratie.
**Vastgelegd:** 13 december 2026, derde acceptatieproef van run 519 (ketenproef over de proefset, 6 van 17 aandelen tot
rapport).

## Symptoom

| Aandeel | Eindstand in de proef |
|---|---|
| NN Group, Kendrion | analyse: "Marktgegevens ontbreken: Ongeleverde sectorbèta zonder kascorrectie" |
| Nestlé | importeren: marktimport deels mislukt, geen risicovrije rente in CHF |
| Diageo | analyse: "EV/EBITDA-verkoop vereist ev_posten; het snapshot mist minderheidsbelangen" |
| Novo Nordisk | importeren: 1 van 5 ESEF-jaarverslagen mislukt (registerfouten) |
| Rivian, JPMorgan, Realty Income | importeren: "Publicatiedag is niet nieuwer dan de bestaande waarneming" |
| Siemens | aanmaken: `/securities/search` vindt SIE.DE niet |

## Oorzaak

1. **Marktinvoer.** In `application/eerste_analyse.py:435-442` stopt `_invoer` bij een ontbrekend marktbegrip vóór
   de agentvraag, ook buiten de modelvorm. `_aannames` (209-211) weigert `markt` van de agent.
   `los_op` in `_run_input.py` accepteert die alleen als geheel.
2. **Poort op EV-posten.** `_run_input.py:1003-1007` weigert een EV/EBITDA-verkoop als `ev_posten` onvolledig is; de
   agent kan een ontbrekende post niet met reden aanvullen.
3. **De proef is strenger dan de gebruiker.** `scripts/proefset-proef.py` stopt een aandeel bij elke deels mislukte
   marktimport (regel 286-289) en bij één mislukt ESEF-jaarverslag (regel 264-275). In de UI gaat de gebruiker dan
   door: de andere jaarverslagen en marktwaarden staan er, en een bestaande waarneming geldt. Bij parallelle imports
   hangt het van de timing af welk aandeel "Publicatiedag is niet nieuwer" krijgt.
4. **Proefsetcode.** Siemens heet bij EODHD `SIE.XETRA`, niet `SIE.DE`.

## Gewenst gedrag

1. **Ontbrekende marktgegevens en EV-posten zijn een vraag aan de agent.** De eerste analyse weigert niet meer om een
   ontbrekend marktbegrip of een ontbrekende EV-post. De vraag aan de agent noemt per ontbrekend begrip dat het
   ontbreekt; de agent levert per begrip een waarde met reden en bron, zoals bij de opening. Begrippen die het
   snapshot wel heeft, blijven uit het snapshot komen. Levert de agent een begrip niet, dan weigert de rekenkern met
   de bestaande melding per begrip. Het rapport en de analyse tonen zo'n waarde als aanname met reden, zoals een
   openingsaanname.
2. **De proef gaat door zoals de gebruiker.** Een deels mislukte import, een mislukt jaarverslag of een bestaande
   waarneming wordt een melding bij het aandeel; het aandeel gaat door naar de volgende stap. Het stopt alleen als
   een stap zelf weigert. `scripts/proefset.tsv` noemt Siemens `SIE.XETRA`.
3. **Wat Erwin daarna ziet:** in de proef komen NN Group, Kendrion, Nestlé, Diageo, Novo Nordisk, Rivian, JPMorgan,
   Realty Income en Siemens minstens tot de stap analyse; de meldingen onderweg staan in dekking.md. Op aimm-dev kan
   hij een analyse maken waar een marktgegeven ontbreekt, en ziet hij de waarde van de agent als aanname met reden.

## Acceptatie

`sh scripts/verify-proefset-live.sh --acceptatie --alleen NN.AS,KENDR.AS,NESN.SW,DGE.LSE,NOVO-B.CO,RIVN.US,JPM.US,O.US,SIE.XETRA`
doorloopt de negen aandelen uit Gewenst gedrag 3; de steekproef dekt er maar drie. Vereist dat
[proef-door-de-proefagent](../proef-door-de-proefagent/report.md) eerst is gemerged, anders valt `--alleen` weg. Geen
aandeel stopt vóór de stap analyse
door een oorzaak uit Symptoom. Elk aandeel waarvoor de agent de ontbrekende invoer levert, heeft een analyse.
- Tests, per regel één normaal en één faalgeval:
  - **Regel 1:** ontbreekt `ongeleverde_sectorbeta` in het snapshot, dan meldt de eerste analyse dat aan de agent
    en vraagt om de waarde. Met waarde en reden volgt een run met beide in de herkomst, zonder waarde volgt
    de bestaande melding. Idem voor `minderheidsbelangen` bij EV/EBITDA-verkoop.
  - **Regel 2:** geen productcode; de proef zelf is het bewijs.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Een snapshot met alle marktbegrippen en EV-posten geeft dezelfde run als nu.
- De weigering zonder P0 in de rekenvaluta (`p0_weigering`) blijft vóór de vraag aan de agent.
- Geen snapshot, waarneming of analyse verandert.

## Buiten deze opdracht

- **Hoofdnotering en brutoschuld:** [dataset-voor-elk-aandeel](../dataset-voor-elk-aandeel/report.md).
- **Nvidia: "Afwijking van de modelzone vereist afwijking met bron"**, een validatie van de aanbeveling: pas een fix
  als de volgende proef het herhaalt.
- **Belastinglast met tegengesteld teken** bij Air Liquide en Kendrion: de bronvolgorde kiest al en meldt het
  conflict; pas een fix als de leidende waarde fout blijkt.
- **Het verslag na de lus bewaren:** dekking.md staat in de werkboom van de lus en verdwijnt bij het opruimen; draai
  de proef op main voor een blijvend verslag.

## Reparatie

- **Oorzaak.** De startversie vroeg ontbrekende marktbegrippen al per begrip op. De EV-posten
  ontbraken in `gevraagde_invoer` en het schema verborg EV/EBITDA zodra één post ontbrak.
  De proef behandelde deelresultaten en bestaande waarnemingen als reden om te stoppen.
- **Wijziging.** De bestaande EV-controle bepaalt welke posten de agent via
  `ontbrekende_invoer` met waarde, reden en bron kan aanvullen. De vraag gebruikt het laatste
  boekjaar en bij gebrek daaraan de peildatum. Alleen de rekenkopie krijgt de aanvullingen.
  De analyse toont de opgeslagen aannames onder Rekenversie en herkomst. Het rapport gebruikt
  de bestaande bronvermelding. De proef meldt mislukte jaarverslagen, deels mislukte
  marktimports en bestaande waarnemingen per aandeel. Siemens gebruikt `SIE.XETRA`.
- **Bewijs.** In `test_eerste_analyse_vraagt_ontbrekende_markt_of_ev_post` faalden eerst beide
  gevallen voor minderheidsbelangen op de ontbrekende vraag. Nu slagen alle vier gevallen.
  Met invoer controleert de test de herkomst, analyse en rapportbron. Zonder sectorbèta blijft
  de bestaande melding bij ‘Geen oordeel’ staan. Zonder minderheidsbelangen weigert de kern
  de EV/EBITDA-verkoop met de postnaam. Met gesimuleerde importantwoorden zijn de meldingen
  in het proefverslag en de stop bij een leveranciersfout gecontroleerd.

<!-- promptmanager-loop-run-trace run=550 -->
### Runspoor looprun #550

Dit runspoor vat het opgeslagen bewijs van looprun #550 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 550
- Keten: `Bugfix`
- Branch: `delivery/run-550-ontbrekende-invoer-als-aanname` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `7aad894dd5bf`, spec `20467331201d`

#### Release

- Releasecommit: `f5f05b4ac11c`
- Mergecommit: `dc3b5c0bf55c`
- Gedeployde commit: `dc3b5c0bf55c`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_kwartaalopening_document.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_tekstbegrippen.py`, `tests/test_waarneming_integration.py`
- Opdracht `sh scripts/check.sh 62f6a759d63f87e3d5bad834027635c3cb1e9cde`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `7aad894dd5bf`, spec `20467331201d`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `7aad894dd5bf`, spec `20467331201d`
- Eerdere controlerondes: 0

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel PASS, score 8, gecontroleerde versie inhoud `7aad894dd5bf`, spec `20467331201d`, bevindingen: 1
  - middel: Bij een kwartaalopening zonder kortlopende beleggingen in het kwartaal én het laatste boekjaar krijgt de door de agent aangeleverde aanname ten onrechte de bron ‘Snapshot, laatste boekjaareinde’ in het voorbehoud, waardoor analyse en rapport een tegenstrijdige herkomst tonen terwijl ook dit voorbeh…
  - Tegelijk met de controles (item #9387): controles green in 74 s, review in 63 s

#### Acceptatieproeven

- Versie `f5f05b4ac11c`: AFKEUREN

#### Eigenaarsbesluiten

- 2026-12-14 13:47:15: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
