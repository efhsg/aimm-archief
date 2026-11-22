# Ahold door de hele keten (opdracht 8)

**Doel:** de eerste echte waardering in AIMM: Ahold Delhaize van een snapshot op een vaste
peildatum tot een bewaarde run met vier scenario's, V0, rendement, koopgrens en de omgekeerde
toets. Daarna kan de inhoudelijke beoordeling naar een echte uitkomst kijken.
**Vereiste kwaliteit:** hoogstens drie kernaannames dragen het oordeel. Elke kernaanname heeft
een anker, een economische verbinding, een bereik, een keuze, tegenbewijs en een
omslagvoorwaarde (A.3). Elke andere invoer komt uit het snapshot of is een aanname waarvan
de reden de bron noemt. Een gegeven wordt nooit stilzwijgend nul en er komt nooit een
koopadvies.
**Aanleiding:** na opdracht 5–7 bestaan contract, rekenkern en runopslag; Ahold heeft sinds
20 november een snapshot.
**Vereist:** opdracht 7. **Sluit:** F3.4 en F3.5.
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Resultaat

1. **Ahold-aannamebestand** `ahold-aannames.json` in deze featuremap, in het formaat van
   opdracht 7 met de velden van Resultaat 2, met P0 uit het snapshot op de vaste peildatum
   20 november 2026. Daarnaast `aannames.md` (één pagina):
   - per kernaanname de zes onderdelen van A.3, met bron en vindplaats (snapshot, jaarverslag,
     kwartaalbericht, guidance);
   - de **leasebehandeling** als expliciete keuze (financiering of operationeel), eenmaal
     verwerkt in schuld, rente en kasstroom (A.7);
   - **k_e** volgens [rekenprotocol §1.1](../../../../project/price_quality_analysis/skill/rekenprotocol.md#11-ke-bepalen):
     Rf, bèta en ERP elk met bron en peildatum;
   - het **alternatief**: het impliciete langetermijnrendement van een benoemde index op de
     handelsdatum van P0, met bron;
   - het beslisprofiel: q 10%, de vier scenariogewichten met motivatie en welk scenario het
     ernstige stresspad is. Verliesbudget en concentratiegrens alleen zoals Erwin ze opgeeft.
2. **Stress en P/FCFE-toets in de run** (A.9, A.10). De invoer van de rekenkern krijgt het
   stresspad (een van de vier scenariorollen), verliesbudget en concentratiegrens (beide
   optioneel) en de core-FCFE-referentie, elk met reden; `CALCULATION_VERSION` stijgt.
   Overtollige cash volgt de bestaande regel van de rekenkern, cash min buffer en nooit onder
   nul: op de peildatum uit de openingsstand, op H uit de stand van jaar H in de basis.
   De run bevat daarna:
   - stressverlies bij P0 en bij een bruikbare K(q), ook bij gewicht nul, en de positielimiet
     (A.10). Ontbreekt verliesbudget of concentratiegrens, dan heet de limiet "niet
     vastgesteld"; de bouw verzint geen norm;
   - P/FCFE op H zonder herwaardering (A.9): M_huidig = (P0 × aandelen − overtollige cash) ÷
     core-FCFE-referentie; verkoopprijs op H = (M_huidig × FCFE van jaar H + overtollige cash
     op H) ÷ aandelen op H, uit de basis, met het bijbehorende rendement naast de economische
     P[H].
3. **Historische multiples bij het tonen** (opdracht 5, A.7). Een zuivere functie in de
   rekenkern van `aimm.analytics`, binnen haar zuiverheidscontract (opdracht 7), rekent per
   afgesloten boekjaar met de slotkoers op de laatste handelsdag tot en met het boekjaareinde.
   Application geeft haar de jaarwaarden uit het snapshot en leest die koersen via een nieuwe
   publieke leesfunctie van Evidence uit de EOD-levering die het snapshot voor P0 vastlegde,
   met bron en handelsdatum per koers, zonder import- of catalogwijziging (besluit Erwin,
   22 november). `aimm analyse toon` berekent en toont ze; ze horen niet bij de run.
   - K/W = slotkoers ÷ `wpa_verwaterd_underlying`; bij een noemer ≤ 0 geen K/W, met reden;
   - EV/EBITDA met leaseschuld in EV: (slotkoers × `aandelen_uitstaand` +
     `bruto_schuld_totaal` − `liquide_middelen` − `kortlopende_beleggingen` +
     `minderheidsbelangen`) ÷ (`bedrijfsresultaat_ifrs` + `afschrijvingen_amortisatie`);
   - **vergelijking op H:** dezelfde twee bij P0 op het laatste boekjaar en de impliciete
     multiples van P[H] in de basis. K/W op H gebruikt de modelnettowinst per aandeel als
     underlying. EV op H houdt kortlopende beleggingen en minderheidsbelangen op hun
     snapshotwaarde van het laatste boekjaar en zegt dat. Past de historische formule niet op
     de leasekeuze van Resultaat 1 (A.7), dan heet EV/EBITDA "beperkt vergelijkbaar", met reden.
   Ontbreekt een gegeven of een koers, dan krijgt dat jaar geen multiple en noemt de uitvoer
   het begrip of de koers; nooit nul. De bandbreedte noemt de jaren waarop ze rust.
4. **Live-proef** `scripts/verify-ahold-keten-live.sh`. Ze volgt `verify-ahold-aanvullen-live.sh`
   tot en met de imports in een leeg wegwerpproject, maakt het snapshot op de peildatum van
   Resultaat 1 en zet direct daarna de leverancierstoegang dicht (api zonder `EODHD_API_KEY` en
   zonder AI-provider). Met dichte toegang voert ze uit:
   - `aimm analyse run` met het Ahold-aannamebestand, gevolgd door `aimm analyse toon`;
   - `herhaal`, en één variant op een kernaanname met een reden die de bron noemt, met `toon`;
   - een aannamebestand dat naar een begrip zonder snapshotwaarde verwijst (bijvoorbeeld een
     open conflict);
   - het aantal imports en leveranciersleveringen in Evidence bij het dichtzetten en aan het eind.
5. **Verslag** in `implementation/report.md`: de `toon`-uitvoer van run en variant, de
   kernaannames in één tabel, de omgekeerde toets, stressverlies en positielimiet, het
   rendement naast het indexrendement met dezelfde maat (of het label "beperkt vergelijkbaar",
   opdracht 5), de P/FCFE-toets op H, de multiples van P[H] tegenover de eigen bandbreedte, en
   een lijst van invoer die nu een aanname is maar uit een bron zou moeten komen. Die lijst is
   de invoer voor de gegevenslijst van opdracht 10.

## Buiten deze opdracht

Schermen, rapport-PDF en presentatie (A.13), AI-chat, een beslissing of these vastleggen,
Micron, catalogus- of importwijzigingen. Herinvesteringsdiagnose (A.5), eindwaardegewicht
(A.8), eindfasemultiples (A.12-2) en gevoeligheden (A.11; hier alleen de variant) volgen
later; de bouw zet hun bouwmoment in de statustabel van bijlage A op later (besluit Erwin,
22 november). Een gevonden datatekort wordt een todo-regel.

## Meetbare acceptatie

1. De live-proef eindigt met exit 0 en een run op het Ahold-snapshot van de peildatum. Elke
   openingswaarde in de opgeloste invoer verwijst naar dat snapshot of draagt een reden die de
   bron noemt.
2. Met dichte leverancierstoegang slagen run, `toon`, `herhaal` (verschil 0) en de variant, en
   blijft het aantal imports en leveringen gelijk.
3. `toon` laat de peildatum van het snapshot en de koersdatum van P0 zien.
4. Het aannamebestand met de ontbrekende verwijzing geeft geen run, noemt de verwijzing en
   eindigt niet met een nul of een uitkomst.
5. Het verslag bevat alle onderdelen van Resultaat 5.
6. Handberekende gevallen geven de verwachte uitkomst:
   - koers 20, wpa 2, tien aandelen, schuld 60, kas 10, beleggingen 5, minderheidsbelang 5,
     EBIT 30, afschrijvingen 10: K/W 10 en EV/EBITDA 6,25; zonder minderheidsbelang blijft K/W
     10 en geeft EV/EBITDA geen multiple en noemt de post; bij wpa 0 of zonder koers geen multiple;
   - P0 20, tien aandelen, overtollige cash 20, referentie 30, FCFE op H 40, overtollige cash
     op H 10, H 1, geen dividend: M_huidig 6, verkoopprijs 25, rendement 25%;
   - P0 100, stressverkoop 60, geen dividend, gewicht 0: verlies 40%; budget 2% en grens 10%:
     limiet 5%; zonder budget: limiet "niet vastgesteld".
7. Na een nieuwere koersimport met een gecorrigeerde slotkoers toont `toon` van dezelfde run
   dezelfde historische multiples. Een integratietest met `scripts/eodhd-fake.mjs` bewijst dit.

## Beoordeelbare acceptatie

- Een analist kan per kernaanname zien waarop ze rust en wanneer ze omslaat, zonder het
  gesprek van de bouwsessie.
- Geen kernaanname leunt alleen op guidance of consensus; die zijn een anker, geen keuze.
- Wijkt een multiple van P[H] buiten de eigen bandbreedte af, dan noemt `aannames.md` de
  reden; multiples worden nooit met V0 gemiddeld.

## Beschermde invarianten

- Geen leesrun of analyse doet een webrequest.
- Snapshots en bewaarde runs veranderen niet.
- Test nooit tegen `aimm-dev`.

## Acceptatietest eigenaar

1. De agent draait `scripts/verify-ahold-keten-live.sh` op de branchcode, met de sleutels uit
   de `.env` van de worktree. Verwacht: exit 0 en het verslag van Resultaat 5.
2. Erwin leest `aannames.md` en de `toon`-uitvoer van run en variant. Verwacht: hij kan per
   kernaanname zeggen of hij het ermee eens is en ziet het effect van de variant op rendement
   en koopgrens.
