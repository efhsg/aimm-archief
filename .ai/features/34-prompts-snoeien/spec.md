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

1. **Beschikbaarheid in het snapshot.** Evidence bewaart de bewezen beschikbaarheidsdatum naast
   `SnapshotSource.on_date`. ESEF gebruikt `registered_at` (lokale datum), SEC `filed`, documenten hun bewezen
   publicatiedatum voor de waarde of anders de toevoegdatum. Bij EODHD blijft beschikbaarheid zonder bewijs leeg.
   `SnapshotInvoer` neemt beschikbaarheid en `reason` mee. Oudere snapshots blijven zoals ze zijn.
2. **Rapportinvoer uit de kern.** Laat de agent een veld weg (niet: expliciet leeg), dan vult AIMM bij het oplossen:
   - `uitkeringen.dividend`: `betaald_dividend` van het laatste boekjaar / `aandelen_uitstaand` op dat boekjaareinde,
     grondslag gerealiseerd, gedateerd op de eerste dag waarop beide waarden aantoonbaar beschikbaar waren;
   - `uitkeringen.beurswaarde`: P0 maal de aandelen op de peildatum, peildatum de koersdatum van P0;
   - `ev_posten`: bij EV/EBITDA-verkoop, met beide begrippen op het laatste boekjaareinde;
   - `historische_kasbasis` per boekjaar: uit snapshotherkomst die de plaats van leasebetalingen ten opzichte van CFO
     bewijst, met vindplaats;
   - `alternatieven`: beleggersvaluta van de notering en één rij met `impliciet_indexrendement`: role `index`,
     `return_kind` `cashflow_expected`, bronlabel, vindplaats en bronpeildatum als `as_of`, vóór kosten en belasting
     over H jaar.
   Zonder bronwaarde of bewezen beschikbaarheid uiterlijk op de koersdatum van P0 blijft het onderdeel open met de
   bestaande reden. Bruto-inkoop en uitgifte blijven open zolang het snapshot alleen netto-inkoop draagt.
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
   KOPEN alleen bij q gehaald — en de rol en invoer van spec 29. Omvang van de modeltekst zonder metakop en JSON:
   aanname hooguit 7.000, herstel hooguit 1.500, advies hooguit 5.000 tekens.
5. **Beheer.** *Beheer → Prompts* toont de drie actuele prompts met naam, versie en tekst, alleen lezen.
6. **Wat Erwin ziet.** In Beheer de drie prompts; na **Eerste analyse opstellen** en **Rapport maken** een
   dividendrendement op p. 1 en een advies waarvan kwaliteit, kans en risico elk een eigen afweging maken.

## Meetbare acceptatie

- **Kern.** Eén eenheidstest toetst dividend per aandeel met de latere van twee beschikbaarheidsdatums vóór P0.
  Is alleen de aandelenstand pas na P0 beschikbaar, dan blijft het dividend open. Eén test toetst dat AIMM
  weggelaten velden vult en een expliciet lege `historische_kasbasis` en een agentwaarde laat staan.
- `stap_kasbrug` toetst de onbewezen kasbrug met een expliciet lege `historische_kasbasis`. Prompttests in
  `test_eerste_analyse.py` en `test_aanbevelingsopdracht.py` volgen de nieuwe bestanden.
- `wc -m` op de modeltekst zonder metakop: hooguit 7.000, 1.500 en 5.000.
- `sh scripts/check.sh` en `sh scripts/api-types.sh` (zonder verschil) slagen.
- Registreer `34-prompts-snoeien` bij de ketenstap `eersteanalyse`.

## Beoordeelbare acceptatie

€ 1,070 mrd `betaald_dividend` / 893 mln `aandelen_uitstaand` (boekjaar 2025) = € 1,198 per aandeel (±0,5%).
Aholds runsnapshot staaft hun beschikbaarheid uiterlijk op P0, met `project/aimm_canonical_validatie.md:342–350` bij de stand.
P. 1 toont 3,4% dividendrendement bij € 35,30. De kasbrug sluit aan of is verklaard. Kwaliteit duidt bedrijfskwaliteit,
Kans opwaarts potentieel en Risico blootstelling. Elk trekt een eigen economische conclusie, ook bij dezelfde bron.

## Beschermde invarianten

- Rekenregels, adviesschema, validatie en opgeslagen runs blijven gelijk; een waarde van de agent wint.
- De aannamebeurt leest alleen het snapshot; de adviesbeurt voegt geen webrequest toe.

## Buiten deze opdracht

Promptversie en invoer per beurt bewaren en tonen (*AI-beurten zichtbaar*), bruto-inkoop en uitgifte als
snapshotbegrip, en de keuze van model en redeneerniveau.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` zet Ahold klaar (`eersteanalyse`).
Erwin opent *Beheer → Prompts*, klikt in Ahold **Eerste analyse opstellen** en daarna **Rapport maken**, en ziet
resultaat 6.
