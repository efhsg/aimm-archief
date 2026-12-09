# Splitsingsbasis

**Status:** open
**Review:** specreview 293 ronde 1 (1 Hoog, 3 Midden) verwerkt; lusreview run 385 en 389 (documentdatum,
multiples bij P0) verwerkt; de documentregel is vereenvoudigd tot de bestaande blokkade.
**Doel:** een aandelensplitsing of bonusuitgifte breekt voor geen enkel aandeel meer een koerslijn, dividendreeks of
jaarmultiple. Koers en aandelenaantal gelden altijd op dezelfde aandelenbasis, ook bij een aandeel dat later wordt
toegevoegd.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes); permanent, generiek (EU en VS, elke bron) en
robuust. Aandelenaantallen worden niet omgerekend: een stand met een splitsing tussen standdatum en publicatie telt
niet, zoals bij de peildatumstand ([aandelenstand-halfjaarrapporteerders](../aandelenstand-halfjaarrapporteerders/report.md),
Gewenst gedrag 2). Bestaande mechanismen: de splitsingen in `evidence.capital_actions`, `blocking_split`,
`price_summary`, `close_extremes`, `dividend_years`, `_sec_values` en `_snapshot_shares` (`evidence/api.py`). Geen
nieuwe bron, geen extra API-aanroep. Geen UI-wijziging: de schermen tonen dezelfde velden.
**Vastgelegd:** 9 december 2026, na de beoordeling van de GOOGL-import (besluit Erwin: "Rapport splitsingsbasis").

## Symptoom

GOOGL, Overzicht → koerslijn: tot 18 juli 2022 rond 2.200–2.900, daarna rond 110. Yahoo geeft op 13 juli 2022
slotkoers 111,35, AIMM 2.227,07 (20 × te hoog; splitsing 20:1 op 18 juli 2022). Novo Nordisk (0QIU, splitsing 2:1
op 13 september 2023): slotkoers 30 december 2022 is 938 in plaats van circa 469, en dividendjaar 2023 telt 8,15 en
6 DKK (beide vóór de splitsing betaald) als 14,15, naast latere jaren op de nieuwe basis.

## Oorzaak

1. **Ruwe koers zonder splitsing.** AIMM slaat de ruwe slotkoers (`close`, zoals verhandeld) en de splitsingen
   correct op. `price_summary`, `close_extremes` en `dividend_years` gebruiken de ruwe bedragen zonder de splitsingen.
2. **Jaarkoers en jaarstand op verschillende basis.** De jaarmultiple is ruwe jaarslotkoers × aandelen op het
   jaareinde. EODHD levert de jaarstand op de basis van de ophaaldag (GOOGL 2021: 13.449.853.900, na de splitsing);
   de ruwe slotkoers van 31 december 2021 (2.897,04) is van vóór de splitsing. Voor de peildatumstand blokkeert
   `blocking_split` zo'n stand al; voor de jaarstanden niet.

## Gewenst gedrag

1. **Koersreeksen op de basis van de laatste koersdag.** Eén functie in de evidence-module deelt een koers of een
   dividend per aandeel door het product van de splitsingsverhoudingen (teller/noemer) na de handelsdag of ex-datum
   tot en met de laatste koersdag, uit de nieuwste geslaagde `splits`-import. EODHD-verhoudingen zijn koersfactoren,
   dus passend voor koersen en dividenden. `price_summary` en `dividend_years` gebruiken haar; de laatste slotkoers
   blijft gelijk.
2. **Jaarmultiples zonder omrekening.** Een jaarstand `aandelen_uitstaand` telt bij het vastleggen van een snapshot
   alleen als er geen splitsing ligt na de standdatum tot en met de publicatie: de ophaaldag bij EODHD, `filed` bij SEC,
   de publicatiedatum bij ESEF (`blocking_split`). Een documentstand zonder publicatiedatum (zoals een PDF-upload)
   telt alleen als er geen splitsing ligt na de standdatum tot en met de peildatum, zoals de bestaande blokkade.
   Dan horen ruwe jaarslotkoers en stand bij dezelfde dag en dus dezelfde basis. Een geblokkeerde EODHD-stand telt
   als ontbrekend, zodat de bestaande aanvulling uit SEC, ESEF of document geldt; ontbreekt die ook, dan is de
   multiple van dat jaar onbeschikbaar met de splitsing als reden. Dezelfde regel geldt voor de multiples bij P0:
   de slotkoers op de peildatum gaat alleen samen met een stand zonder splitsing tussen standdatum en peildatum.
   Het snapshot bewaart de gekozen stand; `snapshot_year_end_closes` blijft de ruwe slotkoers uit de P0-levering
   lezen. Zo geeft hetzelfde snapshot na een herimport dezelfde multiples.
3. **Koersbereik in het rapport.** Ligt er een splitsing in het venster van `close_range`, dan is het bereik
   onbeschikbaar met de splitsing als reden, net als bij een ontbrekende wisselkoers.
4. **Ontbrekende splitsing melden.** Verandert de verhouding `close` / `adjusted_close` tussen twee opeenvolgende
   handelsdagen met een factor ≥ 1,2 of ≤ 1/1,2 zonder splitsing op die dag, dan meldt `market_values` "mogelijke
   splitsing zonder splitsingsregel op <datum>". De koersen blijven bruikbaar.
5. **Wat Erwin daarna ziet:** bij GOOGL loopt de koerslijn zonder val in juli 2022. Bij Novo Nordisk staan de
   dividendjaren op de huidige basis. Een nieuw snapshot en een nieuwe analyse rekenen jaarmultiples met koers en
   aantal van dezelfde basis, of noemen de splitsing als reden.

## Acceptatie

- Eenheidstest koersreeks, vindplaats `evidence.price_observations` en `evidence.capital_actions` van GOOGL.US:
  slotkoers 13 juli 2022 2.227,07 met splitsing 20:1 op 18 juli 2022 geeft 111,35 (tolerantie 0,01; Yahoo: 111,35).
  Eenheidstest `dividend_years` met de Novo-uitkeringen van 2023 (8,15 en 6 DKK, ex-datum 24 maart en 18 augustus)
  en splitsing 2:1 op 13 september 2023: jaar 2023 is 7,08 DKK (tolerantie 0,01). Faalgeval: een reeks waarin
  `close` / `adjusted_close` op één dag met factor 20 verandert zonder splitsing geeft de melding met die datum.
- Eenheidstest jaarstand met GOOGL eind 2021: de EODHD-stand (opgehaald na de splitsing) telt niet; de SEC-stand
  662.121.000 (`filed` 2 februari 2022, vóór de splitsing) telt, met jaarslotkoers 2.897,04. Faalgeval: zonder
  SEC-stand is de multiple 2021 onbeschikbaar met de splitsing van 18 juli 2022 als reden; een documentstand zonder
  publicatiedatum verandert dat niet.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- Live: `sh scripts/verify-splitsingsbasis-live.sh --acceptatie`. Het script maakt GOOGL (XNAS, US02079K3059) aan,
  importeert de marktgegevens en toetst dat de koerslijn op 13 juli 2022 111,35 ± 0,01 geeft. Erwin opent
  **GOOGL → Overzicht** en ziet een koerslijn zonder val in juli 2022.

## Beschermde invarianten

- Opgeslagen leveringen, ruwe koersen, snapshots en runs veranderen niet; aandelenaantallen worden nooit omgerekend.
- Een aandeel zonder splitsing in zijn data (Apple, ASML, Ahold) geeft exact dezelfde koersen, dividenden, standen
  en rapporten als nu.

## Buiten deze opdracht

- De jaarregel `aandelen_uitstaand` voor boekjaar 2026 die EODHD levert terwijl dat boekjaar nog loopt.
- De K/W-route via `wpa_verwaterd_underlying` voor runs zonder opgeslagen historie (rekenversie 12 en eerder).
- Splitsingen aanvullen wanneer de melding afgaat: eerst zien of een gat in de splitsingsdata voorkomt.
- Een publicatiedatum voor geüploade documenten, de splitsingstoets in de documentvraag (`figure_request`) en
  jaarstanden uit ESEF-normalisatie: zonder publicatiedatum blokkeert een documentstand vóór een splitsing.
- Historische snapshots met een peildatum precies op een boekjaareinde.

## Reparatie

De koerslijn en dividendjaren gebruikten ruwe bedragen. Een na een splitsing opgehaalde
EODHD-jaarstand telde mee met de ruwe jaarslotkoers en hield de SEC-aanvulling tegen.
Ook de vergelijking bij P0 kon een koers en jaarstand van verschillende aandelenbases gebruiken.

De koerslijn en dividendjaren gebruiken dezelfde splitsingsfactor uit de laatste geslaagde
splitsingenimport, tot en met de laatste dag met een slotkoers. Bij een sprong in de verhouding
tussen ruwe en aangepaste slotkoers meldt `market_values` een mogelijke splitsing zonder splitsingsregel.
Het rapport noemt de splitsing als het koersvenster haar bevat. Voor een nieuw snapshot toetst
`blocking_split` de jaarstanden vóór de bronselectie. Een geblokkeerde stand maakt plaats voor
de bestaande aanvulling. Ontbreekt een bruikbare stand, dan gaat de splitsingsreden mee naar
de jaarmultiple. Het snapshot bewaart ook een blokkade van de gekozen jaarstand bij P0.
De analyse leest de ruwe jaarslotkoersen uit de vastgelegde P0-levering.

`backend/tests/test_splitsingsbasis.py` legt vast dat 2.227,07 USD op 13 juli 2022 binnen
0,01 USD van 111,35 uitkomt en dat het Novo-dividendjaar 2023 binnen 0,01 DKK van 7,08
uitkomt. De regressietests dekken ook de melding bij een ontbrekende splitsingsregel en het
koersbereik over de splitsing. Voor GOOGL 2021 koppelen ze de ruwe koers van 2.897,04 USD
aan de SEC-stand van 662.121.000, toetsen ze de splitsingsreden bij P0 en controleren ze de
reden voor de jaarmultiple als SEC ontbreekt of op de splitsingsdag indient, ook met een
gekozen documentstand zonder publicatiedatum. Het live-proefscript controleert het
GOOGL-koerspunt via dezelfde API als Overzicht.

De GOOGL-testlevering miste `totalAssets`. Daardoor leidde de kalender geen boekjaar
af en bereikten de drie testvarianten de standselectie en multipleberekening niet. De
testlevering bevat nu het vereiste balanstotaal voor 2021.

De eerste analyse verloor bij ontbrekende peildatumaandelen de splitsingsreden uit de
volledigheidscontrole. De analyse-invoer geeft de vastgelegde reden nu door aan de
marktinvoerweigering. De regressietest in `backend/tests/test_eerste_analyse.py` controleert
dat de mislukte opdracht op peildatum 15 juni 2026 de splitsing van 8 juni noemt.

De OpenAPI-export nam de aangepaste beschrijving van `ClosingPrice` over, terwijl de
gegenereerde bestanden nog alleen ruwe slotkoersen beschreven. De OpenAPI-export en de
TypeScript-typen zijn opnieuw gegenereerd. `sh scripts/api-types.sh --check` vergelijkt
de opgeslagen bestanden met een verse export.

De gedeelde verify-bibliotheek verwijderde de EODHD-sleutel uit de omgeving voordat
Compose de API startte. De GOOGL-proef bewaart de sleutel nu vóór het laden van de
bibliotheek en exporteert hem daarna, volgens het bestaande patroon van de live-proeven.
De bestaande proef vereist twee geslaagde EODHD-imports vóór de koerscontrole van
111,35 USD op 13 juli 2022.

<!-- promptmanager-loop-run-trace run=390 -->
### Runspoor looprun #390

Dit runspoor vat het opgeslagen bewijs van looprun #390 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 390
- Keten: `Bugfixlus`
- Branch: `delivery/run-390-splitsingsbasis` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `241f307adb52`, spec `849923096ac5`

#### Release

- Releasecommit: `2dfc9753f19d`
- Mergecommit: `652ff79626b0`
- Gedeployde commit: `652ff79626b0`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`
- Testdienst hergebruikt van item #7243 (basis `1827f6eb1cf7`): `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_bevestiging_http_integration.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_herstel.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_notes_integration.py`, `tests/test_onderbouwing_integration.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Opdracht `sh scripts/check.sh 1827f6eb1cf79bdc8faa67a4a5cceae30057b5f1`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `241f307adb52`, spec `849923096ac5`
- Eerdere controlerondes: 3

#### Hoofdbranch

- Hoofdbranch `d98840887c88` samengevoegd vóór de review: merge `2dfc9753f19d`
- Controles op het samengevoegde resultaat (item #7251): uitkomst green

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `8534037b2b01`, spec `849923096ac5`, bevindingen: 1
  - middel: Tussen een splitsing en de eerstvolgende bruikbare aandelenstand moet de eerste analyse bij weigering de splitsingsdatum noemen, maar bij Air Liquide op 15 juni 2026 bereikt de vastgelegde reden over de bonusuitgifte van 8 juni de gebruiker alleen in het snapshot, omdat '\_run\_input.py:627' de analy…
  - Tegelijk met de controles (item #7229): controles red in 87 s, review in 262 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `4dc009712492`, spec `849923096ac5`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #7236): controles red in 86 s, review in 74 s
- Reviewronde 3: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `67e60b90dcd5`, spec `849923096ac5`, bevindingen: 1
  - hoog: De verplichte GOOGL-liveproef met '--acceptatie' stopt bij de eerste EODHD-import met HTTP 422 vóór de toets op 111,35 USD voor 13 juli 2022, doordat 'scripts/verify-lib.sh:36' de geëxporteerde leverancierssleutel verwijdert en 'scripts/verify-live-lib.sh:28' die sleutel ook uit het Compose-env-bes…
  - Tegelijk met de controles (item #7243): controles green in 70 s, review in 175 s
- Reviewronde 4: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `241f307adb52`, spec `849923096ac5`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #7251): controles green in 7 s, review in 78 s

#### Acceptatieproeven

- Versie `2dfc9753f19d`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-12-09 03:42:27: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
