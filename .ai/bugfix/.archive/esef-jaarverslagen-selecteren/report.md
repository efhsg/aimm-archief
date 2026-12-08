# ESEF: jaarverslagen selecteren, geen kwartaalberichten

**Status:** open
**Doel:** de kwaliteitsanalyse krijgt vijf boekjaren uit ESEF, ook bij een onderneming die tussentijdse rapportages in
ESEF deponeert. Nu krijgt zo'n onderneming maar één jaarverslag en drie boekjaren, en blijft het snapshot onvolledig.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes); KISS. Eén regel in de bestaande selectie
(`select_reports` in `backend/src/aimm/evidence/api.py`); geen nieuwe bron, geen nieuwe opslag. Elk aandeel;
Novo Nordisk B (`DK0062498333`, LEI `549300DAQ1CVT6CXN342`) is proefgeval.
**Vastgelegd:** 8 december 2026, na de live-test van Novo op aimm-dev (besluit Erwin: "Bugfixrapport schrijven voor de
ESEF-selectie"). Specreview 293 review_1
verwerkt (F1 optie a, F2–F6).

## Symptoom

Novo op aimm-dev: Bevestiging meldt "boekjaren uit ESEF of EODHD: 3 afgesloten boekjaarperioden vóór 2026-12-08,
nodig 5"; het snapshot is onvolledig. AIMM haalde de ESEF-rapportages met periode-einde 2025-09-30, 2025-12-31,
2026-03-31, 2026-06-30 en 2026-09-30: vier kwartaalberichten en één jaarverslag (24266, met 2023–2025).

## Oorzaak

`select_reports` neemt per periode-einde de nieuwste rapportage en houdt de laatste vijf periode-eindes over, alsof
elk periode-einde een boekjaar is. Het register noemt alleen het periode-einde, niet of het een jaarverslag is. Bij een
onderneming met tussentijdse ESEF-rapportages zijn de vijf nieuwste periode-eindes dus vooral kwartalen. De
boekjaarafleiding zelf is juist: zij telt alleen jaarstromen van 364 tot 371 dagen.

## Gewenst gedrag

1. **Alleen jaarverslagen.** `select_reports` kiest per boekjaar het jaarverslag: een rapportage waarvan het
   periode-einde binnen 7 dagen van het boekjaareinde valt, ook over de jaargrens (52/53 weken). Het boekjaareinde (maand en dag) volgt uit wat Evidence
   al heeft: de jaarsleutels van de EODHD-fundamentals, of de jaarstromen uit eerder gelezen ESEF-rapportages. Een
   tussentijdse rapportage wordt niet geselecteerd. Kent AIMM geen boekjaareinde, dan blijft de huidige selectie.
   Dezelfde regel geldt waar Evidence de actuele selectie leest (`Evidence.reports` en de importpogingen voor
   Activiteit), zodat een eerder geïmporteerd kwartaalbericht niet meer meetelt in snapshot en Activiteit.
2. **Vijf boekjaren.** De selectie bevat de jaarverslagen van de laatste vijf afgesloten boekjaren binnen het
   bestaande zoekvenster (`report_window`).
3. **Wat Erwin daarna ziet:** na de release kiest hij bij Novo Nordisk B **Bedrijfsdata importeren**. Bevestiging
   toont ten minste vijf afgesloten boekjaren uit ESEF, waaronder 2021–2025, zonder de melding "3 afgesloten
   boekjaarperioden … nodig 5". Activiteit toont alleen ESEF-rapportages met een jaareinde.

## Acceptatie

- `backend/tests/test_boekjaren.py`: een lijst met kwartaalberichten en jaarverslagen, waarvan één jaarverslag op
  1 januari eindigt, en een bekend boekjaareinde 31 december geeft precies de vijf jaarverslagen (normaal geval); een
  eerder geïmporteerd kwartaalbericht binnen het importbereik telt niet in de actuele selectie (faalgeval). Geen
  nieuwe testmodule.
- `sh scripts/check.sh` slaagt.

`sh scripts/verify-esef-jaarverslagen-live.sh --acceptatie`
Het script maakt Novo Nordisk B (`NOVO-B.CO`) via de API, stelt de identiteit vast, importeert de fundamentals en
daarna ESEF (EODHD en het ESEF-register, live), en eist via de API: elke geselecteerde ESEF-rapportage heeft een
periode-einde op 31 december, en Bevestiging telt ten minste vijf afgesloten boekjaren, waaronder 2021–2025, zonder
die gap-melding. Het log noemt per
eis de uitkomst. Erwin opent in de acceptatieomgeving **Novo Nordisk B → Bevestiging** en ziet resultaat 3.

## Beschermde invarianten

- De boekjaarafleiding, de EODHD-aanvulling uit spec 50 en het zoekvenster blijven gelijk.
- Een onderneming die alleen jaarverslagen deponeert (Ahold, Air Liquide) krijgt dezelfde selectie als nu.

## Buiten deze opdracht

- Bestaande dossiers krijgen de nieuwe selectie bij hun volgende import; geen migratie.
- Een wijziging van boekjaareinde: oudere jaarverslagen met het vorige einde vallen dan weg.
- Een eerste import zonder EODHD-fundamentals en zonder eerder gelezen ESEF kiest nog de huidige selectie; de volgende
  import herstelt dat.
- Waarom de ESEF-rapportage van Novo van 30-09-2026 faalt.
- De vier echte gaten van Novo in 2025 (afschrijvingen, aandelengebaseerde beloning, leasebetalingen, bruto schuld);
  die volgen pas als de jaarverslagen goed zijn ingelezen.

## Reparatie

- De vijf nieuwste periode-eindes konden vooral kwartaalberichten zijn. Het leespad liet ieder eerder
  geïmporteerd periode-einde binnen het importbereik meetellen, ook in Activiteit.
- Evidence gebruikt het nieuwste EODHD-jaareinde of, als dat ontbreekt, een jaareinde uit al ingelezen
  ESEF-jaarstromen. De import en de actuele selectie gebruiken dezelfde marge van zeven dagen over de
  jaargrens en kiezen de nieuwste deponering per boekjaar. Activiteit gebruikt diezelfde boekjaargrens.
  Zonder bekend jaareinde blijft selectie per periode-einde gelden. Een jaarverslag dat buiten het
  vorige importbereik viel, kan bij de volgende import weer meetellen.
- `backend/tests/test_boekjaren.py` bevat een selectieproef met vijf jaarverslagen, een jaarverslag
  op 1 januari en kwartaalberichten. Een tweede proef controleert dat een eerder geïmporteerd
  kwartaalbericht binnen het importbereik uit de actuele selectie en Activiteit valt, met het
  jaareinde uit zowel EODHD als eerder ingelezen ESEF.
- `scripts/verify-esef-jaarverslagen-live.sh` maakt Novo Nordisk B en controleert via de API de
  geselecteerde ESEF-jaareinden en de afgesloten boekjaren in Bevestiging.

<!-- promptmanager-loop-run-trace run=366 -->
### Runspoor looprun #366

Dit runspoor vat het opgeslagen bewijs van looprun #366 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 366
- Keten: `Bugfixlus`
- Branch: `delivery/run-366-esef-jaarverslagen-selecteren` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `095948754869`, spec `227557bbf779`

#### Release

- Releasecommit: `ae7d2ae5d58f`
- Mergecommit: `e127807a1f5b`
- Gedeployde commit: `e127807a1f5b`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_bevestiging_http_integration.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_herstel.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_notes_integration.py`, `tests/test_onderbouwing_integration.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Opdracht `sh scripts/check.sh 3409aa0508511fb24e9a8a3bef508b34a3a00092`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `095948754869`, spec `227557bbf779`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_bevestiging_http_integration.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `095948754869`, spec `227557bbf779`
- Eerdere controlerondes: 0

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `095948754869`, spec `227557bbf779`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #6854): controles green in 93 s, review in 276 s

#### Acceptatieproeven

- Versie `ae7d2ae5d58f`: AKKOORD

#### Eigenaarsbesluiten

- 2026-12-08 16:15:04: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
