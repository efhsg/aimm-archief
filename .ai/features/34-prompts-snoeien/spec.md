# Prompts snoeien

**Doel** — Elke AI-beurt, voor elk aandeel, krijgt een korte prompt met rol, doel, invoer, uitvoer en grenzen. De kern
vult de rapportinvoer zelf uit het snapshot. De prompts zijn leesbare, versiebeheerde documenten die Erwin in Beheer
kan lezen.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes): eerst weghalen, dan pas toevoegen. Een
bevinding over AI-uitvoer gaat via doel of invoer, niet via een extra promptzin. Geen nieuwe weigering. Besluit Erwin,
3 december 2026 (optie A en transparantielaag 1). Bouw na [spec 33](../.archive/33-opening-op-de-peildatum/spec.md).
Specreview 293 verwerkt. Ontwerp: [design.md](design.md).

**Aanleiding.** De [aannameprompt](../../../backend/src/aimm/application/eerste_analyse_prompt.py) groeide van 7,6k
naar 14,5k tekens en de [adviesprompt](../../../backend/src/aimm/application/aanbeveling_prompt.py) van 4,7k naar
13,0k. Het Ahold-advies herhaalt één vergelijking. Het uitkeringsrendement mist een beschikbaarheidsdatum.

## Resultaat

1. **Beschikbaarheid in het snapshot.** Per bron telt één opgeslagen bewijs: bij ESEF en SEC het bestaande
   `SnapshotSource.available_on` (doorgegeven als `beschikbaar`), bij een document `DocumentOrigin.published_on` en
   anders zijn toevoegdatum. Evidence vult `available_on` daarom ook voor documenten; EODHD blijft zonder bewijs leeg.
   Beschikbaarheid staat los van de bronpeildatum `on_date`. De bestaande doorgifte neemt ook `SnapshotSource.reason`
   mee. Oudere snapshots blijven zoals ze zijn.
2. **Rapportinvoer uit de kern.** AIMM vult de volgende velden bij weglating in `aannames`, vóór de invoerhash, zodat
   de aanvulling meetelt in de identiteit van de run. Agentwaarden en expliciet lege velden blijven staan. Een gevuld
   veld noemt AIMM in zijn bronverwijzing:
   - `uitkeringen.dividend`: betaald dividend gedeeld door de beurswaarde bij P0, als bedrag per aandeel:
     `betaald_dividend` van het laatste boekjaar / dezelfde aandelen bij P0 als voor de beurswaarde. Zo deelt het
     dividend de basis van inkoop en uitgifte in het uitkeringsrendement; bij inkoop ligt het onder het per aandeel
     ontvangen dividend. Grondslag gerealiseerd, gedateerd op de vroegste bewezen beschikbaarheid van
     `betaald_dividend`;
   - `historische_kasbasis` per boekjaar: `leasebetalingen_buiten_cfo` volgt uit de bronclassificatie van precies de
     post `leasebetalingen` die de kasbrug aftrekt (ESEF `PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities`,
     SEC `FinanceLeasePrincipalPayments`), met die vindplaats. Zonder classificatie, zoals bij EODHD, blijft de
     kasbasis open;
   - `alternatieven`: beleggersvaluta van de notering en één rij ‘impliciet langetermijnrendement van de index’ uit
     het bestaande `markt.indexrendement`: bij een opgeslagen `impliciet_indexrendement` diens bron en peildatum,
     anders risicovrije rente plus ERP met beide bronnen en de laatste peildatum als `as_of`; role `index`,
     `return_kind` `cashflow_expected`, vóór kosten en belasting. Het rijlabel noemt de vergelijking met de
     scenario-IRR **beperkt vergelijkbaar** ([MVP A.8](../../../project/aimm_mvp.md)); `horizon_years` blijft alleen
     als contractveld. Wijkt de rekenvaluta af van de noteringsvaluta, dan blijft de rij open met reden.
   Zonder bronwaarde blijft een onderdeel open met reden. Dividend en kasbasis vragen bovendien bewezen
   beschikbaarheid uiterlijk op de koersdatum van P0; de indexrij volgt de A.8-regel van een peildatum uiterlijk op
   P0. Bruto-inkoop en uitgifte blijven open zolang het snapshot alleen netto-inkoop draagt.
3. **Prompts als documenten.** `backend/src/aimm/application/prompts/{aanname,herstel,advies}.md`, elk met een metakop
   (versienummer en ‘Wijzig via doel of invoer; een nieuwe zin vervangt een oude.’) en daaronder *Rol · Doel · Invoer
   · Uitvoer · Grenzen*. De code stript de metakop, voegt alleen JSON toe en bevat geen promptproza meer. `herstel.md`
   wordt, zoals nu, achter de aannamecontext gezet; de weigeringen, kasbrug en het pad zonder leesbare basis gaan als
   JSON mee, en de teksten van `_kasbrugherstel` en `K_E_ZOEKINTERVAL_INSTRUCTIE` verhuizen naar de bestanden.
4. **Inhoud.** Weg: instructies voor de velden uit resultaat 2, dividendformule, schaalcontrole, regels wanneer een
   rentevoet weg mag, en in de adviesprompt stijl- en herhalingsvoorschriften (tekenrichtlijnen, verplichte
   vergelijking per kaart). De aanname-invoer biedt EV/EBITDA alleen met beide bruikbare posten. Anders kiest het model
   een bestaande verkoopgrondslag. Blijft, onder *Uitvoer* en *Grenzen*: het afgedwongen uitvoercontract — kop van
   1–40 tekens gevolgd door ‘: ’, hooguit 300 tekens, afwijking met bron bij een andere uitkomst dan de modelzone,
   KOPEN alleen bij q gehaald — en de rol en invoer van spec 29. Het *Doel* van `advies.md` houdt de inhoudelijke
   toets: Kwaliteit duidt een bedrijfsmaatstaf over de beschikbare jaren, het advies toetst de dragende aanname met
   tegenbewijs, en een opgeslagen beperking B werkt door in these en tegenbewijs (die zin verhuist uit de code).
   Omvang van de modeltekst zonder metakop en JSON: aanname hooguit 7.000, herstel hooguit 1.500, advies hooguit
   5.000 tekens.
5. **Beheer.** *Beheer → Prompts* toont de drie actuele prompts met naam, versie en tekst, alleen lezen.
6. **Wat Erwin ziet.** In Beheer de drie prompts; na **Eerste analyse opstellen** en **Rapport maken** een
   dividendrendement op p. 1 (betaald dividend / beurswaarde bij P0) en een advies waarvan kwaliteit, kans en risico
   elk een eigen afweging maken.

## Meetbare acceptatie

- **Kern.** Eén eenheidstest toetst de P0-deler bij een afwijkende jaarultimostand en de datering op `betaald_dividend`.
  Zonder tijdig bewijs blijft het dividend open met reden. Eén test toetst dat AIMM
  weggelaten velden vult en een expliciet lege `historische_kasbasis` en een agentwaarde laat staan. Dezelfde test
  toetst de leaseclassificatie (financieringstag: buiten CFO; geen classificatie: open) en de indexrij (gevuld bij
  gelijke valuta; open bij afwijkende rekenvaluta), en dat een aanvraag gelijk aan een bestaande run zonder die
  velden een nieuwe run geeft.
- `stap_kasbrug` toetst de onbewezen kasbrug met een expliciet lege `historische_kasbasis`. Prompttests in
  `test_eerste_analyse.py` en `test_aanbevelingsopdracht.py` volgen de nieuwe bestanden.
- `wc -m` op de modeltekst zonder metakop: hooguit 7.000, 1.500 en 5.000.
- `sh scripts/check.sh` en `sh scripts/api-types.sh` (zonder verschil) slagen.
- Registreer `34-prompts-snoeien` bij de ketenstap `eersteanalyse`.

## Beoordeelbare acceptatie

€ 1,070 mrd `betaald_dividend` (boekjaar 2025) / 881 mln aandelen bij P0
(`project/aimm_canonical_validatie.md:342–350`) = € 1,2145 per aandeel (±0,5%).
Aholds runsnapshot staaft de beschikbaarheid van `betaald_dividend` uiterlijk op de koersdatum van P0.
P. 1 toont als dividendrendement (betaald dividend / beurswaarde) € 1,2145 / P0 (±0,5%), met P0 de `slotkoers` van
het proefsnapshot op 28 november 2026 (EODHD); bij € 35,99 is dat 3,37%. De kasbasis 2025 draagt de aftrek op de
ESEF-classificatie `PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities`; de kasbrug sluit aan of is
verklaard. De indexrij toont de route die het snapshot draagt, met haar bronnen en peildatum, als beperkt
vergelijkbaar. Dividend, kasbasis en indexrij noemen AIMM als bron, zodat de kern ze aantoonbaar vulde. Kwaliteit
duidt een bedrijfsmaatstaf over de beschikbare jaren, Kans opwaarts potentieel en Risico blootstelling; elk trekt een
eigen economische conclusie, ook bij dezelfde bron. Het advies noemt de dragende aanname met tegenbewijs.

## Beschermde invarianten

- Rekenregels, adviesschema, validatie en opgeslagen runs blijven gelijk.
- De aannamebeurt leest alleen het snapshot; de adviesbeurt voegt geen webrequest toe.

## Buiten deze opdracht

Promptversie en invoer per beurt bewaren en tonen (*AI-beurten zichtbaar*), bruto-inkoop en uitgifte als
snapshotbegrip, en de keuze van model en redeneerniveau.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` zet Ahold klaar (`eersteanalyse`).
Erwin opent *Beheer → Prompts*, klikt in Ahold **Eerste analyse opstellen** en daarna **Rapport maken**, en ziet
resultaat 6.
