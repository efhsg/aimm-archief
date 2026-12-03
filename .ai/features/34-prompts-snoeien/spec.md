# Prompts snoeien

**Doel** — Elke AI-beurt, voor elk aandeel, krijgt een korte prompt met rol, doel, invoer, uitvoer en grenzen. De kern
vult de rapportinvoer zelf uit het snapshot. De prompts zijn leesbare, versiebeheerde documenten die Erwin in Beheer
kan lezen.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes): eerst weghalen, dan pas toevoegen. Een
bevinding over AI-uitvoer gaat via doel of invoer, niet via een extra promptzin. Geen nieuwe weigering. Besluit Erwin,
3 december 2026 (optie A en transparantielaag 1). Bouw na [spec 33](../.archive/33-opening-op-de-peildatum/spec.md).
Specreview 293 verwerkt. Ontwerp: [design.md](design.md).

**Aanleiding.** De aannameprompt groeide van 7,6k naar 14,5k tekens en de adviesprompt van 4,7k naar 13,0k
([eerste_analyse_prompt.py](../../../backend/src/aimm/application/eerste_analyse_prompt.py),
[aanbeveling_prompt.py](../../../backend/src/aimm/application/aanbeveling_prompt.py)). Kwaliteit, kans en risico van het
Ahold-advies vergelijken alle drie een bedrag met ‘€ 2,6 mrd vrije kasstroom 2025’; het uitkeringsrendement ontbreekt
omdat de agent geen beschikbaarheidsdatum kon geven.

## Resultaat

1. **Beschikbaarheid in het snapshot.** Een nieuw snapshot zet bij elke bron de datum waarop ze beschikbaar was
   (`SnapshotSource.on_date`): bij ESEF de registratiedatum (`registered_at`, als datum in de lokale tijdzone), bij een
   document de datum van toevoegen, bij EODHD zoals nu. `SnapshotInvoer` neemt die mee, met de `reason` van de bron.
   Oudere snapshots zonder datum blijven zoals ze zijn.
2. **Rapportinvoer uit de kern.** Laat de agent een veld weg (niet: expliciet leeg), dan vult AIMM bij het oplossen:
   - `uitkeringen.dividend`: `betaald_dividend` van het laatste boekjaar / `aandelen_uitstaand` op dat boekjaareinde,
     grondslag gerealiseerd, peildatum de vroegste beschikbaarheid van de getelde bronnen;
   - `uitkeringen.beurswaarde`: P0 maal de aandelen op de peildatum, peildatum de koersdatum van P0;
   - `ev_posten`: alleen als een scenario EV/EBITDA als verkoop gebruikt en beide begrippen op het laatste
     boekjaareinde in het snapshot staan;
   - `historische_kasbasis` per boekjaar: leasebetalingen buiten CFO als `leasebetalingen` uit
     `PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities` komt, met die vindplaats;
   - `alternatieven`: beleggersvaluta van de notering en één rij met `impliciet_indexrendement`: role `index`,
     `return_kind` `cashflow_expected`, label en vindplaats uit de bron, `as_of` haar datum, vergelijking vóór kosten en
     belasting over H jaar.
   Ontbreekt een bronwaarde, of is de beschikbaarheid later dan de koersdatum, dan blijft het onderdeel open met de
   bestaande reden. Bruto-inkoop en uitgifte blijven open zolang het snapshot alleen netto-inkoop draagt.
3. **Prompts als documenten.** `backend/src/aimm/application/prompts/{aanname,herstel,advies}.md`, elk met een metakop
   (versienummer en ‘Wijzig via doel of invoer; een nieuwe zin vervangt een oude.’) en daaronder *Rol · Doel · Invoer
   · Uitvoer · Grenzen*. De code stript de metakop, voegt alleen JSON toe en bevat geen promptproza meer. `herstel.md`
   wordt, zoals nu, achter de aannamecontext gezet; de weigeringen, kasbrug en het pad zonder leesbare basis gaan als
   JSON mee, en de teksten van `_kasbrugherstel` en `K_E_ZOEKINTERVAL_INSTRUCTIE` verhuizen naar de bestanden.
4. **Inhoud.** Weg: instructies voor de velden uit resultaat 2, dividendformule, schaalcontrole, regels wanneer een
   rentevoet weg mag, en in de adviesprompt stijl- en herhalingsvoorschriften (tekenrichtlijnen, verplichte
   vergelijking per kaart). Blijft, onder *Uitvoer* en *Grenzen*: het afgedwongen uitvoercontract — kop van 1–40 tekens
   gevolgd door ‘: ’, hooguit 300 tekens, afwijking met bron bij een andere uitkomst dan de modelzone, KOPEN alleen bij
   q gehaald — en de rol en invoer van spec 29. Omvang van de modeltekst zonder metakop en JSON: aanname hooguit
   7.000, herstel hooguit 1.500, advies hooguit 5.000 tekens.
5. **Beheer.** *Beheer → Prompts* toont de drie actuele prompts met naam, versie en tekst, alleen lezen.
6. **Wat Erwin ziet.** In Beheer de drie prompts; na **Eerste analyse opstellen** en **Rapport maken** een
   dividendrendement op p. 1 en een advies waarvan kwaliteit, kans en risico elk een eigen afweging maken.

## Meetbare acceptatie

- **Kern.** Eén eenheidstest: een snapshot met `betaald_dividend`, aandelen en beschikbaarheid vóór de koersdatum geeft
  dividend per aandeel met die peildatum; één met beschikbaarheid na de koersdatum laat het dividend open. Eén test:
  weggelaten velden worden gevuld, een expliciet lege `historische_kasbasis` en een agentwaarde blijven staan.
- `stap_kasbrug` toetst de onbewezen kasbrug met een expliciet lege `historische_kasbasis`. Prompttests in
  `test_eerste_analyse.py` en `test_aanbevelingsopdracht.py` volgen de nieuwe bestanden.
- `wc -m` op de modeltekst zonder metakop: hooguit 7.000, 1.500 en 5.000.
- `sh scripts/check.sh` en `sh scripts/api-types.sh` (zonder verschil) slagen.
- Registreer `34-prompts-snoeien` bij de ketenstap `eersteanalyse`.

## Beoordeelbare acceptatie

De Ahold-run heeft dividend per aandeel € 1,070 mrd / 893 mln = € 1,198 (`betaald_dividend` en `aandelen_uitstaand`
over boekjaar 2025 in het runsnapshot, tolerantie 0,5%); p. 1 toont het dividendrendement (bij € 35,30: 3,4%). De
kasbrug sluit aan of is verklaard, en kwaliteit, kans en risico maken niet alle drie dezelfde vergelijking.

## Beschermde invarianten

- Rekenregels, adviesschema, validatie en opgeslagen runs blijven gelijk; een waarde van de agent wint.
- De aannamebeurt leest alleen het snapshot; de adviesbeurt voegt geen webrequest toe.

## Buiten deze opdracht

Promptversie en invoer per beurt bewaren en tonen (*AI-beurten zichtbaar*), bruto-inkoop en uitgifte als
snapshotbegrip, en de keuze van model en redeneerniveau.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` zet Ahold klaar via de stap `eersteanalyse`.
Erwin opent *Beheer → Prompts*, klikt in Ahold **Eerste analyse opstellen** en daarna **Rapport maken**, en ziet
resultaat 6.
