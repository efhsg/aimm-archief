# Ahold door de hele keten (opdracht 8)

**Doel:** de eerste echte waardering in AIMM: Ahold Delhaize van een vers snapshot tot een
bewaarde run met vier scenario's, V0, rendement, koopgrens en de omgekeerde toets. Daarna kan
de inhoudelijke beoordeling naar een echte uitkomst kijken.
**Vereiste kwaliteit:** hoogstens drie kernaannames dragen het oordeel. Elke kernaanname heeft
een anker, een economische verbinding, een bereik, een keuze, tegenbewijs en een
omslagvoorwaarde (A.3). Elke andere invoer komt uit het snapshot of is een aanname met bron
en reden. Een gegeven wordt nooit stilzwijgend nul en er komt nooit een koopadvies.
**Aanleiding:** na opdracht 5–7 bestaan contract, rekenkern en runopslag; Ahold heeft sinds
20 november een snapshot.
**Vereist:** opdracht 7. **Sluit:** F3.4 en F3.5.
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Resultaat

1. **Ahold-aannamebestand** `ahold-aannames.json` in deze featuremap, in het formaat van
   opdracht 7, met peildatum en P0 uit het snapshot. Daarnaast `aannames.md` (één pagina):
   - per kernaanname de zes onderdelen van A.3, met bron en vindplaats (snapshot, jaarverslag,
     kwartaalbericht, guidance);
   - de **leasebehandeling** als expliciete keuze (financiering of operationeel), eenmaal
     verwerkt in schuld, rente en kasstroom (A.7);
   - **k_e** volgens [rekenprotocol §1.1](../../../project/price_quality_analysis/skill/rekenprotocol.md#11-ke-bepalen):
     Rf, bèta en ERP elk met bron en peildatum;
   - het **alternatief**: het impliciete langetermijnrendement van een benoemde index op
     dezelfde peildatum, met bron;
   - het beslisprofiel: q_basis 10%, q_mild met motivatie en het ernstige stresspad.
2. **Live-proef** `scripts/verify-ahold-keten-live.sh`, opgenomen in `verify-select.sh`. Ze
   volgt `verify-ahold-aanvullen-live.sh` tot en met het snapshot in een leeg wegwerpproject
   en voert daarna uit:
   - `aimm analyse run` met het Ahold-aannamebestand, gevolgd door `aimm analyse toon`;
   - de leverancierstoegang dicht (api zonder `EODHD_API_KEY` en zonder AI-provider), daarna
     `herhaal` en één variant (q_mild of de kernaanname met de grootste invloed);
   - het aantal imports en leveranciersleveringen in Evidence vóór en na die stap;
   - een aannamebestand dat naar een begrip zonder snapshotwaarde verwijst (bijvoorbeeld een
     open conflict).
3. **Verslag** in `implementation/report.md`: de `toon`-uitvoer, de kernaannames in één tabel,
   de omgekeerde toets, IRR basis naast het indexrendement, de kruistoets zonder
   multiple-expansie, en een lijst van invoer die nu een aanname is maar uit een bron zou
   moeten komen. Die lijst is de invoer voor de gegevenslijst van opdracht 10.

## Buiten deze opdracht

Schermen, rapport-PDF, AI-chat, een beslissing of these vastleggen, Micron, catalogus- of
importwijzigingen. Een gevonden datatekort wordt een todo-regel.

## Meetbare acceptatie

1. De live-proef eindigt met exit 0 en een run op het verse Ahold-snapshot. Elke openingswaarde
   in de opgeloste invoer verwijst naar dat snapshot of draagt een reden.
2. Na het dichtzetten van de leverancierstoegang slagen `herhaal` (verschil 0) en de variant,
   en blijft het aantal imports en leveringen gelijk.
3. `toon` laat de peildatum van het snapshot en de koersdatum van P0 zien.
4. Het aannamebestand met de ontbrekende verwijzing geeft geen run, noemt de verwijzing en
   eindigt niet met een nul of een uitkomst.
5. Het verslag bevat de vijf onderdelen van Resultaat 3.

## Beoordeelbare acceptatie

- Een analist kan per kernaanname zien waarop ze rust en wanneer ze omslaat, zonder het
  gesprek van de bouwsessie.
- Geen kernaanname leunt alleen op guidance of consensus; die zijn een anker, geen keuze.

## Beschermde invarianten

- Geen leesrun of analyse doet een webrequest.
- Snapshots en bewaarde runs veranderen niet.
- Test nooit tegen `aimm-dev`.

## Acceptatietest eigenaar

1. De agent draait `scripts/verify-ahold-keten-live.sh` op de branchcode, met de sleutels uit
   de `.env` van de worktree. Verwacht: exit 0 en het verslag van Resultaat 3.
2. Erwin leest `aannames.md` en de `toon`-uitvoer. Verwacht: hij kan per kernaanname zeggen of
   hij het ermee eens is.
