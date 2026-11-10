# F2.9 dossier: bevestiging — Waarneming en keuze in de browser

**Status:** opgesteld op 10 november 2026, ter beoordeling door Erwin. Eerste van twee specs
voor de bediening van F2.9 in het dossier; de tweede is
[snapshots in het dossier](../../f2-9-dossier-snapshot/spec.md) en start na de release van deze.
Gebouwd in run 116, vóór het [contractherstel](../../f2-9-bevestiging-contract/spec.md); dat
herstel neemt de nieuwe regels van deze spec daarna mee (besluit Erwin, 10 november).
**Plan:** [plan van aanpak §5, F2.9](../../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import).
**Aanleiding:** de drie specs van F2.9 ([bevestiging](../f2-9-bevestiging/spec.md),
[waarneming](../f2-9-waarneming/spec.md) en [keuze en snapshot](../f2-9-keuze-snapshot/spec.md))
leverden de regels en de CLI. De eigenaar ziet de bronnen nog niet in het dossier en kan
daar niets vastleggen of kiezen. De use-cases bestaan al in `application/use_cases.py`:
`confirmation`, `record_observation`, `withdraw_observation`, `record_choice` en
`withdraw_choice`.
**Bronnen:** [MVP → Minimale datadekking](../../../../project/aimm_mvp.md#minimale-datadekking-en-handmatige-aanvullingen);
[canonical-validatie §4](../../../../project/aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur)
(besluiten 8 en 9); [codestandaard](../../../../.claude/rules/coding-standards.md);
[testing](../../../../.claude/rules/testing.md).
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager);
de voortgang staat alleen in de todo.

## Keuzes ter beoordeling

1. **Ontbrekend volgt de volledigheidscontrole.** De bevestiging kent alleen `bevestigd`,
   `conflict` en `één bron`: ze toont alleen combinaties met een actieve bronwaarde. Het
   overzicht toont daarnaast de vereiste combinaties van bedragen en aantallen volgens de
   catalogus en de kalender op de datum van vandaag, zoals de controle van F2.7 ze afleidt.
   Heeft zo'n combinatie een periode in de kalender maar geen bronwaarde, dan krijgt ze de
   status `ontbrekend`. Een kalendertekort (een vereiste periode die de kalender nog mist)
   is geen combinatie: het overzicht noemt het apart, met de reden.
2. **Waarden exact.** Het scherm toont een waarde volledig, met cijfergroepering
   (`89.356.000.000 EUR`), niet afgerond in miljoenen. Zo zien twee bronnen die weinig
   verschillen er niet gelijk uit.
3. **Kiezen van ESEF of EODHD bij een conflict mag, met een waarschuwing.** Zo'n keuze telt in
   een snapshot alleen als een documentwaarde gelijk is (run 115). Het scherm zegt dat bij de
   knop, zodat de uitkomst van een snapshot niet verrast.
4. **Kalender en import blijven CLI.** `aimm kalender` en `aimm import` blijven de route; het
   dossier toont geen knop voor een leverancier of register. Zonder kalender verwijst het
   overzicht naar `aimm kalender`.
5. **Acceptatie via de bestaande live-proef.** `verify-f2.9-live.sh` doet de waarneming en de
   keuze voortaan deels via de API. De browsercontrole is stap 2 van de Acceptatietest
   eigenaar, in de acceptatieomgeving met gratis bronnen.
6. **Een keuze bindt aan de getoonde waarde.** Tussen laden en klikken kan een import de
   bronwaarde veranderen. De browser stuurt daarom oorsprong, bronpad en de getoonde waarde
   mee; Evidence kiest alleen precies die waarde en weigert anders. Dit is een kleine
   uitbreiding van `ChoiceInput` en `Evidence.record_choice`; de CLI blijft gelijk.

## Resultaat

In het dossier van een aandeel staat een nieuw onderdeel **Bevestiging**. Daar ziet de
eigenaar per begrip en periode wat de bronnen zeggen. Hij legt een documentwaarde vast,
trekt die in en kiest bij een verschil een waarde, met reden. Alles is lokaal: geen request
naar een leverancier of register.

### 1. HTTP

Nieuwe routes onder `/api/v1/securities/{security_id}`. Ze delegeren aan de bestaande
use-cases; het effect uit het routepad gaat mee naar de use-case.

- **Toegang** zoals de bestaande routes ([implementatieplan §6](../../../../project/aimm_implementation_plan.md#6-single-user-toegang-fase-1b),
  `_Access.require`): een geldige Bearer-sleutel of sessiecookie, anders `401`. Bij een
  schrijvend request met sessiecookie geeft een verkeerde of ontbrekende Origin `403` en een
  body zonder `application/json` `415`. Een GET heeft geen body; een Bearer-client heeft geen
  Origin nodig.
- `GET /confirmation`: de kalenderperioden, ontbrekende bronnen (geen ESEF- of
  EODHD-identifier), de kalendertekorten met reden, en per combinatie:
  - begrip, periode (label, soort, begin, einde) of datum met het label van de periode
    waarvan die datum het einde is, en de status (`bevestigd`, `conflict`, `één bron` of
    `ontbrekend`), met de reden bij een conflict;
  - of de periode in de actuele kalender staat (dan is vastleggen mogelijk);
  - per bronwaarde de bronsoort, waarde, eenheid, valuta, oorsprong en bronpad. Bij een
    documentwaarde ook waarneming-ID, document-ID, het effect-ID van het document, positie,
    reden en een eventuele betwiste waarde;
  - de ingetrokken waarnemingen van die combinatie, met reden en moment;
  - de actuele keuze (met `vervallen` als die een ingetrokken waarneming kiest) en alle
    eerdere keuzes, ook ingetrokken, met reden en momenten, nieuwste eerst.
- **Historie blijft zichtbaar.** Een combinatie met een ingetrokken waarneming of een keuze
  staat in het antwoord, ook zonder actieve bronwaarde en ook buiten de vereiste
  combinaties. Zonder actieve bronwaarde is haar status `ontbrekend`.
- `POST /observations` met `concept`, `period`, `value`, `currency`, `document_id`,
  `position`, `reason` en optioneel `corrects` (`esef` of `eodhd`): `201` met de waarneming.
- `POST /observations/{observation_id}/withdrawal` met `reason`: `200` met de waarneming.
- `POST /choices` met `concept`, `period`, `source`, `reason` en optioneel `origin`,
  `source_path` en `value`: `201` met de keuze. Zijn `origin`, `source_path` en `value`
  gegeven, dan kiest Evidence alleen de bronwaarde met die oorsprong en dat bronpad, en
  weigert het als die er niet meer is of een andere waarde heeft ("de waarde is gewijzigd
  sinds het laden"). Zonder deze velden blijft het gedrag van run 115.
- `POST /choices/{choice_id}/withdrawal` met `reason`: `200` met de keuze.
- **Fouten.** Onbekend effect: `404`. Een weigering van de use-case
  (`InvalidObservationError`, `InvalidChoiceError`), ook een document van een ander effect of
  een waarneming of keuze van een andere onderneming: `422` met de melding van de use-case
  als `detail`; er is niets opgeslagen. Ongeldige transportinvoer: `422`.

### 2. Overzicht Bevestiging

- Een regel per combinatie: begrip, periode of datum, status, de waarden per bron (ESEF,
  EODHD, document) en de vindplaats van elke waarde. Waarden exact met cijfergroepering.
- **Filters:** alles; **Keuze nodig**; per periode. "Keuze nodig" toont de combinaties met
  `conflict` of `één bron` met een documentwaarde, zonder actuele keuze of met een vervallen
  keuze. Ontbrekende waarden vallen erbuiten: die vragen een waarneming, geen keuze.
- **Vindplaats.** Een klik op de vindplaats van een documentwaarde opent de leesweergave van
  dat document op die pagina of passage, in het dossier van het effect van het document (een
  ander effect van dezelfde onderneming kan het document hebben). De leesweergave krijgt
  daarvoor een beginpositie; verder verandert ze niet.
- **Één bron zonder document en ontbrekend** tonen de knop **Waarneming vastleggen**, met de
  uitleg dat een waarde van alleen ESEF of EODHD niet te kiezen is. De knop staat er alleen
  als de periode in de actuele kalender staat.
- **Kalendertekort:** het overzicht noemt per tekort de reden en verwijst naar
  `aimm kalender`, zonder invoerknop en zonder afgeleide datums.
- **Zonder kalender** toont het overzicht dat eerst `aimm kalender` nodig is.

### 3. Waarneming vastleggen en intrekken

- Bij een combinatie: een formulier met document (alleen niet-ingetrokken documenten van het
  aandeel), pagina of passage, waarde, valuta, reden en optioneel "corrigeert ESEF/EODHD".
  Begrip en periode staan vast; de eenheid volgt uit het begrip en is geen invoerveld.
- **Intrekken** met een verplichte reden. Een ingetrokken waarneming blijft zichtbaar als
  ingetrokken, met reden, en telt niet mee.

### 4. Kiezen

- **Kies deze waarde** staat bij elke bronwaarde van een combinatie met status `conflict`, en
  bij de documentwaarde van een combinatie met status `één bron`. Een reden is verplicht. De
  knop stuurt oorsprong, bronpad en de getoonde waarde van precies die bronwaarde mee.
  Is die intussen gewijzigd, dan volgt een melding met het verzoek opnieuw te laden.
- Bij een ESEF- of EODHD-waarde zegt de knop dat die in een snapshot alleen telt met een
  gelijke documentwaarde.
- **Actuele keuze** onder de regel: `gekozen: <bron> <waarde> <valuta> — <reden>`, of
  `keuze vervallen` als de gekozen waarneming is ingetrokken.
- **Geschiedenis:** eerdere keuzes, ook ingetrokken, met reden; inklapbaar.
- **Intrekken** met een verplichte reden; daarna geldt weer de vorige keuze, of geen.
- **Weigering:** de melding van de API staat bij het formulier, bijvoorbeeld "bevestigd; geen
  keuze nodig" of "Een waarde van alleen ESEF is niet te kiezen"; het overzicht blijft
  ongewijzigd.

### 5. Live-proef

`scripts/verify-f2.9-live.sh` doet de bestaande stappen, met deze wijzigingen in hetzelfde
wegwerpproject:

- De waarneming van `resultaat_voor_belasting` 2025 wordt via `POST /observations`
  vastgelegd (`201`) en via `POST …/withdrawal` ingetrokken (`200`), in plaats van via de CLI.
  De controles van `aimm bevestiging` erna blijven gelijk.
- Na de bestaande stappen, via de API:
  - `GET /confirmation` geeft voor `netto_omzet` 2024 status `conflict`, de documentwaarde
    89356000000 met positie 3 en het document-ID, en de eerder ingetrokken keuze met reden
    "Proef: keuze intrekken". Voor `resultaat_voor_belasting` 2025 geeft het `één bron` en
    de ingetrokken waarneming met haar reden;
  - `POST /choices` voor `resultaat_voor_belasting` 2025 met bron `esef` geeft `422` met
    "Een waarde van alleen ESEF is niet te kiezen";
  - `POST /choices` voor `netto_omzet` 2025 geeft `422` met "bevestigd; geen keuze nodig";
  - `POST /choices` voor `netto_omzet` 2024, bron `document` en een lege reden geeft `422`;
  - `POST /choices` voor `netto_omzet` 2024, bron `document`, met oorsprong en bronpad van
    de documentwaarde maar waarde 89357000000 geeft `422` met "gewijzigd sinds het laden";
  - na deze vier weigeringen is het aantal keuzes in `GET /confirmation` ongewijzigd;
  - `POST /choices` voor `netto_omzet` 2024, bron `document`, met oorsprong, bronpad en
    waarde 89356000000 uit `GET /confirmation` en reden "API-proef" geeft `201`;
    `GET /confirmation` toont die als actuele keuze en de CLI-keuze in de geschiedenis;
  - `POST /choices/{id}/withdrawal` geeft `200`; daarna is er geen actuele keuze.

### 6. Documentatie

- De README beschrijft het onderdeel Bevestiging in het dossier, naast de CLI.
- ARCHITECTURE.md noemt de nieuwe HTTP-routes bij Evidence.

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0 (`LAAG 1 GESLAAGD`), inclusief de
   OpenAPI-driftcontrole; `docker compose run --build --rm test` eindigt met exit 0; de
   controles uit `sh scripts/verify-select.sh` eindigen met exit 0.
2. **HTTP** (integratie, fixtures zonder netwerk). Toets de vertaling, niet opnieuw alle
   regels van run 113 en 115:
   - per route een geslaagde aanroep en een onbekend effect (`404`);
   - **toegang:** zonder geldige toegang `401` op elke route; een schrijvend request met
     sessiecookie en verkeerde of ontbrekende Origin `403`, zonder `application/json`
     `415`, telkens zonder opslag; een GET met sessiecookie en zonder body slaagt; een
     Bearer-request zonder Origin slaagt;
   - **vreemde ID's:** een document van een ander effect bij `POST /observations`, en een
     waarneming- of keuze-ID van een andere onderneming bij intrekken, geven `422` zonder
     wijziging;
   - **binding:** bij EODHD 100 naast document 99 een herimport van de fixture met EODHD 101;
     een keuze met de oorsprong, het bronpad en de waarde 100 van vóór de herimport geeft
     `422` en geen keuze. Een jaar- en een kwartaalstand uit één levering op dezelfde datum
     zijn elk te kiezen; de keuze bevat de aangeklikte waarde en haar bronpad;
   - **overzicht:** `GET /confirmation` toont `ontbrekend` voor een vereiste combinatie in
     een kalenderperiode zonder bronwaarde, en een kalender met twee boekjaren geeft
     kalendertekorten met reden, zonder combinatie met een afgeleide periode;
   - **historie:** voor een boekjaar in de kalender buiten de vereiste perioden, met één
     documentwaarneming en een keuze daarvoor: na intrekken van de waarneming blijft de
     combinatie staan (`ontbrekend`), met de ingetrokken waarneming en de keuze als
     `vervallen`; na intrekken van de keuze blijft de historie staan;
   - **gedeeld bewijs:** een waarneming via effect A met document A is zichtbaar in
     `GET /confirmation` van effect B van dezelfde onderneming, met het effect-ID van A.
3. **Leespad:** `GET /confirmation` met geblokkeerd netwerk geeft nul requests.
4. Bevestiging, waarneming, keuze en snapshot via de CLI blijven ongewijzigd groen.
5. **Korte browsercontrole** ([testing](../../../../.claude/rules/testing.md#proportioneel-testen)):
   de bouwer voert stap 2 van de Acceptatietest eigenaar uit in een wegwerpproject van de
   branch. Het verslag noemt per handeling de uitkomst.

## Beoordeelbare acceptatie

- De routes vertalen alleen: invoer, aanroep van de bestaande use-case, uitvoer en fouten.
  Geen regels voor kiezen, status of ontbrekend in HTTP of frontend; die blijven in Evidence
  en de pure functies. De controle op de getoonde waarde zit in `Evidence.record_choice`,
  binnen dezelfde transactie als het opslaan.
- Het overzicht berekent niets zelf: status, ontbrekend en vervallen komen uit de API.
- Waarden gaan als decimale tekst door API en browser; de weergave groepeert cijfers zonder
  omzetting naar een JavaScript-getal, zodat geen cijfer of decimaal wegvalt.
- Transporttypen in de frontend zijn gegenereerd uit OpenAPI.
- Tests toetsen de vertaling en de weigering zonder opslag, geen regels die de integratietests
  van run 113 en 115 al dekken.

## Beschermde invarianten

- Geen route of scherm doet een request naar een leverancier of register; importeren blijft
  een aparte handeling via de CLI.
- Geen bewerking van een bestaande waarneming of keuze: intrekken en opnieuw vastleggen is de
  route. Schema `evidence` krijgt geen migratie.
- Leverancierswaarnemingen, ESEF-waarden en bestaande snapshots veranderen niet door deze
  routes.
- Onbekend blijft onbekend: geen nul, standaardvaluta of afgeleide periode.
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd.

## Acceptatietest eigenaar

1. Draai in de werkboom van de deliverybranch, met `EODHD_API_KEY` in de omgeving:

   ```bash
   sh scripts/verify-f2.9-live.sh
   ```

   Verwacht: exit 0 en `VERIFICATIE GESLAAGD`. Het log bevat de bronversie (begin en einde
   gelijk, werkboom schoon), de API-stappen uit Resultaat §5 met hun status en meldingen, en
   "Sleutel niet gevonden".

   Deze stap doet dezelfde ene betaalde EODHD-request als de bestaande proef; andere betaalde
   aanroepen niet.

2. **Browsercontrole** in de acceptatieomgeving van de branch (`ACCEPTANCE_URL`, het
   Compose-project van de werkboom). Geen sleutel en geen betaalde request; ESEF, GLEIF en
   het jaarverslag zijn gratis. Voer de commando's uit in de werkboom van de branch.
   1. Maak in de browser het aandeel aan, handmatig: Koninklijke Ahold Delhaize N.V.,
      naam Ahold Delhaize, ISIN NL0011794037, aandelenklasse Gewoon, notering XAMS AD in EUR.
      Bevestig in het dossier de rapportage-identiteit met LEI 724500C9GNBV20UYRX36. Het
      effect-ID staat in de adresbalk (`/aandelen/<effect-id>`).
   2. `docker compose exec -T api aimm import esef <effect-id> --filing 23719`: de uitvoer
      bevat `gepubliceerd`.
   3. Leg de boekjaren vast:

      ```bash
      docker compose exec -T api aimm kalender vastleggen <effect-id> --soort boekjaar --label 2025 --begin 2024-12-30 --einde 2025-12-28 --bron "ESEF filing 23719"
      docker compose exec -T api aimm kalender vastleggen <effect-id> --soort boekjaar --label 2024 --begin 2024-01-01 --einde 2024-12-29 --bron "ESEF filing 23719"
      ```

   4. Voeg in het dossier het jaarverslag toe vanaf
      `https://media.aholddelhaize.com/media/xiknotj4/financial-statements-and-sustainability-notes.pdf`,
      brontype jaarverslag; wacht tot de extractie gereed is.
   5. Open Bevestiging. Verwacht: ESEF-waarden als `één bron`, `ontbrekend` voor combinaties
      zonder waarde, een kalendertekort met `aimm kalender` en zonder invoerknop, en een leeg
      filter "Keuze nodig".
   6. Leg bij `netto_omzet` 2024 een waarneming vast: 89356000000 EUR, pagina 3, reden
      "Resultatenrekening". Verwacht: `bevestigd`, waarde `89.356.000.000 EUR`. Een klik op de
      vindplaats opent de lezer op pagina 3.
   7. Leg bij `resultaat_voor_belasting` 2025 een waarneming vast: 2895000001 EUR, pagina 3,
      reden "Proef: afwijking". Verwacht: `conflict`, zichtbaar onder "Keuze nodig".
   8. Kies de documentwaarde zonder reden. Verwacht: een melding; het overzicht blijft gelijk.
   9. Kies de documentwaarde met reden "Proef". Verwacht: `gekozen: document
      2.895.000.001 EUR — Proef`; de combinatie verdwijnt uit "Keuze nodig".
   10. Trek de keuze in en kies opnieuw. Verwacht: de eerste keuze staat ingetrokken in de
       geschiedenis.
   11. Trek de waarneming van stap 7 in, met reden. Verwacht: de waarneming staat als
       ingetrokken, de keuze als vervallen, en de combinatie is weer `één bron`.

Akkoord als stap 1 exit 0 geeft en elke handeling van stap 2 de verwachte uitkomst heeft.
Ontbreekt de sleutel in de omgeving van de acceptatieproef, dan blijft stap 1 open en draait
Erwin dit ene commando zelf in de werkboom van de branch.

## Buiten deze opdracht

- Snapshots in het dossier en via HTTP: de [volgende spec](../../f2-9-dossier-snapshot/spec.md).
- Kalender vastleggen en importeren vanuit de browser.
- Waarden zonder kalenderperiode (`uncoupled`) in het overzicht.
- Een waarneming zonder document (bron H).
