# Prompts snoeien

**Doel** — Elke AI-beurt, voor elk aandeel, krijgt een korte prompt met rol, doel, invoer, uitvoer en grenzen. De kern
vult de rapportinvoer zelf uit het snapshot. De prompts zijn leesbare, versiebeheerde documenten die Erwin in Beheer
kan lezen.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes): eerst weghalen, dan pas toevoegen. Een
bevinding over AI-uitvoer gaat via doel of invoer, niet via een extra promptzin. Geen nieuwe weigering. Besluit Erwin,
3 december 2026 (optie A en transparantielaag 1). Bouw na [spec 33](../33-opening-op-de-peildatum/spec.md).
Specreview 293 verwerkt. Ontwerp: [design.md](design.md).

**Aanleiding.** De [aannameprompt](../../../../backend/src/aimm/application/eerste_analyse_prompt.py) groeide van 7,6k
naar 14,5k tekens en de [adviesprompt](../../../../backend/src/aimm/application/aanbeveling_prompt.py) van 4,7k naar
13,0k. Het Ahold-advies herhaalt één vergelijking. Het uitkeringsrendement mist een beschikbaarheidsdatum.

## Resultaat

1. **Beschikbaarheid.** Per bron telt één opgeslagen bewijs: bij ESEF en SEC het bestaande `available_on`, bij een
   document `DocumentOrigin.published_on`, anders zijn toevoegdatum. Evidence vult `available_on` daarom ook voor
   documenten; EODHD blijft zonder bewijs leeg. Beschikbaarheid staat los van de bronpeildatum `on_date`. Oudere
   snapshots blijven zoals ze zijn.
2. **Rapportinvoer uit de kern.** AIMM vult weggelaten velden in `aannames` vóór de invoerhash, zodat de aanvulling
   meetelt in de identiteit van de run. Agentwaarden en expliciet lege velden blijven staan; expliciet leeg is het
   veld zelf met een lege waarde (`"dividend": null`, `"historische_kasbasis": {}`), een `uitkeringen` zonder
   `dividend` laat dat veld weg. Een gevuld veld
   verwijst naar de snapshotwaarden waaruit het komt; het rapport noemt die via de bestaande `Bronnen.snapshotwaarde`
   met hun ESEF-, SEC-, EODHD- of documentherkomst, niet als analistinvoer.
   - `uitkeringen.dividend`: betaald dividend / beurswaarde bij P0, als bedrag per aandeel (`betaald_dividend` van
     het laatste boekjaar / de aandelen bij P0 van de beurswaarde), dezelfde basis als inkoop. Grondslag gerealiseerd,
     gedateerd op de vroegste bewezen beschikbaarheid van `betaald_dividend`.
   - `historische_kasbasis` per boekjaar: `leasebetalingen_buiten_cfo` volgt uit de bronclassificatie van de post
     `leasebetalingen` die de kasbrug aftrekt (ESEF `PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities`, SEC
     `FinanceLeasePrincipalPayments`), met die vindplaats.
   - `alternatieven`: beleggersvaluta van de notering en één rij ‘impliciet langetermijnrendement van de
     index’ uit `markt.indexrendement`, met de bron(nen) en peildatum van zijn route (opgeslagen
     `impliciet_indexrendement`, of risicovrije rente plus ERP met de laatste peildatum als `as_of`); role `index`,
     `return_kind` `cashflow_expected`, vóór kosten en belasting. Het label noemt de vergelijking met de scenario-IRR **beperkt
     vergelijkbaar** ([MVP A.8](../../../../project/aimm_mvp.md)).

   Open met reden blijft in wat AIMM vult (een agentwaarde volgt de bestaande toetsen): een onderdeel zonder
   bronwaarde; dividend of kasbasis zonder bewezen beschikbaarheid
   uiterlijk op de koersdatum van P0; een kasbasis zonder classificatie (zoals bij EODHD); een indexrij met peildatum
   na P0 of een rekenvaluta die afwijkt van de noteringsvaluta; bruto-inkoop en uitgifte zolang het snapshot alleen
   netto-inkoop draagt.
3. **Prompts als documenten.** `backend/src/aimm/application/prompts/{aanname,herstel,advies}.md`, elk met een metakop
   (versienummer en ‘Wijzig via doel of invoer; een nieuwe zin vervangt een oude.’) en daaronder *Rol · Doel · Invoer
   · Uitvoer · Grenzen*. De code stript de metakop en voegt alleen JSON toe. Alle promptproza verhuist uit de code
   naar de bestanden, ook `_kasbrugherstel` en `K_E_ZOEKINTERVAL_INSTRUCTIE`; `herstel.md` volgt zoals nu de
   aannamecontext.
4. **Inhoud.** Weg: instructies voor de velden uit resultaat 2, dividendformule, schaalcontrole, regels wanneer een
   rentevoet weg mag, en in de adviesprompt stijl- en herhalingsvoorschriften (tekenrichtlijnen, verplichte
   vergelijking per kaart). De aanname-invoer biedt EV/EBITDA alleen met beide bruikbare posten, anders kiest het
   model een bestaande verkoopgrondslag. Blijft, onder *Uitvoer* en *Grenzen*: het afgedwongen uitvoercontract (kop
   van 1–40 tekens gevolgd door ‘: ’, hooguit 300 tekens, afwijking met bron bij een andere uitkomst dan de modelzone,
   KOPEN alleen bij q gehaald) en de rol en invoer van spec 29. Het *Doel* van `advies.md` houdt de inhoudelijke
   toets: Kwaliteit duidt een bedrijfsmaatstaf over de beschikbare jaren, het advies toetst de dragende aanname met
   tegenbewijs, en een opgeslagen beperking B werkt door in these en tegenbewijs. Modeltekst zonder metakop en JSON:
   aanname hooguit 7.000, herstel hooguit 1.500, advies hooguit 5.000 tekens.
5. **Beheer.** *Beheer → Prompts* toont de drie actuele prompts met naam, versie en tekst, alleen lezen. Onder *Meer
   gegevens* in het tabblad *Analyse* leidt de link **Gebruikte prompts** daarheen.
6. **Wat Erwin ziet.** Via **Gebruikte prompts** de drie prompts in Beheer; na **Eerste analyse opstellen** en **Rapport maken** een
   dividendrendement op p. 1 (betaald dividend / beurswaarde bij P0) en een advies waarvan kwaliteit, kans en risico
   elk een eigen afweging maken.

## Meetbare acceptatie

- **Dividend.** Eén eenheidstest: de P0-deler bij een afwijkende jaarultimostand, de datering op `betaald_dividend`,
  en open met reden zonder tijdig bewijs.
- **Aanvullen.** Eén test: AIMM vult weggelaten velden; een expliciet lege `historische_kasbasis` en een agentwaarde
  blijven staan; financieringstag geeft buiten CFO, geen classificatie open; indexrij gevuld bij gelijke valuta,
  open bij afwijkende rekenvaluta; een aanvraag gelijk aan een bestaande run zonder die velden geeft een nieuwe run.
- `stap_kasbrug` toetst de onbewezen kasbrug met een expliciet lege `historische_kasbasis`. Prompttests in
  `test_eerste_analyse.py` en `test_aanbevelingsopdracht.py` volgen de nieuwe bestanden.
- `wc -m` op de modeltekst zonder metakop: hooguit 7.000, 1.500 en 5.000.
- `sh scripts/check.sh` en `sh scripts/api-types.sh` (zonder verschil) slagen.
- Registreer `34-prompts-snoeien` bij de ketenstap `eersteanalyse`.

## Beoordeelbare acceptatie

- € 1,070 mrd `betaald_dividend` (boekjaar 2025) / 881 mln aandelen bij P0
  (`project/aimm_canonical_validatie.md:342–350`) = € 1,2145 per aandeel (±0,5%), beschikbaar uiterlijk op de
  koersdatum van P0. P. 1 toont € 1,2145 / P0 (±0,5%), met P0 de `slotkoers` van het proefsnapshot op 28 november
  2026 (EODHD); bij € 35,99 is dat 3,37%.
- De kasbasis 2025 draagt de aftrek op `PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities`; de kasbrug
  sluit aan of is verklaard. De indexrij toont de route van het snapshot met bronnen en peildatum, als beperkt
  vergelijkbaar. De bronnenlijst noemt voor dividend, kasbasis en indexrij
  de snapshotwaarden met herkomst, niet ‘Aannamebestand’.
- Kwaliteit, Kans en Risico noemen elk een andere maatstaf of bron en beginnen niet met dezelfde vergelijking;
  Kwaliteit noemt over hoeveel jaren. Het advies noemt de dragende aanname met tegenbewijs.

## Beschermde invarianten

- Rekenregels, adviesschema, validatie en opgeslagen runs blijven gelijk.
- De aannamebeurt leest alleen het snapshot; de adviesbeurt voegt geen webrequest toe.

## Buiten deze opdracht

Promptversie en invoer per beurt bewaren en tonen (*AI-beurten zichtbaar*), bruto-inkoop en uitgifte als
snapshotbegrip, en de keuze van model en redeneerniveau.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` zet Ahold klaar (`eersteanalyse`).
Erwin klikt in Ahold **Eerste analyse opstellen**, opent onder *Meer gegevens* **Gebruikte prompts**, keert terug,
klikt **Rapport maken** en ziet resultaat 6.
