# Opening op de peildatum

**Doel** — Elke analyse, voor elk aandeel, opent met kas, schuld en werkkapitaal van één datum dicht bij de koers: de
laatste EODHD-kwartaalbalans na het laatste boekjaareinde. Zonder die balans opent ze op het boekjaareinde en zegt
ze dat.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes): bestaande EODHD-koppeling, normalisatie en
voorbehouden hergebruiken; geen nieuwe weigering. Besluiten Erwin, 3 december 2026: herziet het besluit van
15 november (catalogus versie 8) voor balansposten op de openingsdatum; de EODHD-kwartaalbalans telt daar als één bron
zonder documentbevestiging, zoals de aandelenstand (19 november); de omzet blijft het boekjaar. Bouw na
[spec 32](../.archive/32-voorbehouden-kort/spec.md). Specreview 293 verwerkt. Ontwerp: [design.md](design.md).

**Aanleiding.** De Ahold-run van 3 december 2026 combineert koers van 2 december, aandelen van 30 september en kas,
schuld en werkkapitaal van 28 december 2025. EODHD geeft voor 30 september 2026 € 19,747 mrd bruto schuld inclusief
leases tegen € 18,403 mrd in de run.

## Resultaat

1. **Openingsdatum.** Evidence neemt de nieuwste EODHD-kwartaalsleutel na het laatste boekjaareinde en uiterlijk op de
   peildatum. Hebben `liquide_middelen`, `bruto_schuld_totaal`, `voorraden`, `handelsvorderingen` en
   `schulden_aan_leveranciers` daar alle vijf een geldige waarde (bestaande geldigheidsregels: teken, leveranciersnul),
   dan is dat de openingsdatum en tellen ze als *één bron*; anders volgt de terugval. Het snapshot draagt datum en
   waarden; de catalogus (versie 18) vraagt ze als gewenste, niet vereiste combinatie.
2. **Normalisatie.** `bruto_schuld_totaal` wordt ook per kwartaal bewaard (`NORMALIZATION_VERSION` 4, zodat bestaande
   leveringen opnieuw normaliseren) en alleen op de openingsdatum gebruikt. Op de vijf jaareinden blijven R4, de
   jaarsectie voor `bruto_schuld_totaal` en `with_gross_debt` ongewijzigd.
3. **Terugval.** Zonder openingsdatum na het boekjaar is het laatste boekjaareinde de openingsdatum en zet AIMM één
   voorbehoud (vorm van spec 32) vooraan de lijst, met de reden.
4. **Opening.** Bij het oplossen vult AIMM `opening.cash`, `opening.bruto_schuld` en `opening.werkkapitaal`
   (voorraden + handelsvorderingen − leveranciersschulden) uit de openingsdatum als de agent ze weglaat; een eigen
   waarde van de agent wint. Bij `methode.leases = operationeel` vult AIMM de schuld niet. `opening.omzet` blijft
   `netto_omzet` van het laatste boekjaar; het aandelenaantal volgt het besluit van 19 november. Aannamevorm en
   basislijn tonen de opening van deze datum; de basislijn rekent rentevoeten ertegen, haar verhoudingen en de kasbrug
   blijven op het boekjaar.
5. **Nieuwe analyse.** Op een nieuwer snapshot verwijzen `opening.cash`, `opening.bruto_schuld` en
   `opening.werkkapitaal` die AIMM vulde of die naar het oude snapshot verwezen, naar de openingsdatum van het nieuwe
   snapshot, zoals nu `p0` en `opening.aandelen`; getallen van de agent blijven staan. Is werkkapitaal bij terugval op
   het boekjaareinde onberekenbaar en is de bestaande expliciete verwijzing nog geldig op het nieuwe snapshot, dan
   behoudt AIMM die verwijzing met haar werkelijke herkomst en vermeldt het behoud in het terugvalvoorbehoud.
6. **Zichtbaar.** De analyse levert in `openingsdatum` de datum, soort (`kwartaal` of `boekjaareinde`) en welke posten
   AIMM daaruit vulde. Analyse en rapport tonen ‘per {datum}’ alleen bij die posten, in de weergave;
   `broncontrole.py` en de uitvoer veranderen niet.
7. **Wat Erwin ziet.** Na **Eerste analyse opstellen** en **Rapport maken** staan kas, schuld en werkkapitaal per de
   laatste kwartaaldatum (Ahold: 30 sep 2026) in broncontrole en openingswaarden, en geen voorbehoud over gemengde
   openingsdatums.

## Meetbare acceptatie

- **Bronregel.** Eén test: een geldige kwartaalbalans na het boekjaareinde geeft die datum en vijf waarden als
  *één bron*; één met een ongeldige post geeft het boekjaareinde met voorbehoud vooraan.
- **Opening.** Eén test: weggelaten posten krijgen de kwartaalwaarden en een agentwaarde blijft; bij `operationeel`
  blijft de schuld open. Eén test: een nieuwe analyse op een nieuwer snapshot verwijst naar de nieuwe openingsdatum.
- Bestaande tests voor jaareinden en `with_gross_debt` blijven groen. `sh scripts/check.sh`, `sh scripts/api-types.sh`
  (zonder verschil) en `sh scripts/verify-invoerbehoud.sh` slagen.
- Registreer `33-opening-op-de-peildatum` bij de ketenstap `eersteanalyse`.

## Beoordeelbare acceptatie

In de Ahold-run is de openingsdatum 30 september 2026, met uit `Balance_Sheet.quarterly.2026-09-30` van de
EODHD-levering in het runsnapshot (tolerantie 0,5%): kas € 3,559 mrd, bruto schuld € 19,747 mrd en werkkapitaal
4,935 + 2,659 − 8,643 = −€ 1,049 mrd. Omzet is € 92,352 mrd (boekjaar 2025, ESEF). Geen voorbehoud noemt gemengde
openingsdatums.

## Beschermde invarianten

- Opgeslagen runs blijven bewaard en leesbaar; rekenregels en rekenversie blijven gelijk; `herhaal()` geeft nul
  verschillen.
- De vijf jaareinden, R4 daar, het besluit over de aandelenstand, basislijnverhoudingen en kasbrug blijven gelijk.
- Eerste analyse leest alleen het snapshot; een ontbrekende kwartaalbalans weigert niets.

## Buiten deze opdracht

Documentbevestiging op de kwartaaldatum, omzet over de laatste vier kwartalen (geparkeerd) en
`bruto_schuld_zonder_leases` per kwartaal.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` zet Ahold klaar via de stap `eersteanalyse`, met de live
EODHD-import van de basis.
Erwin klikt **Eerste analyse opstellen** en daarna **Rapport maken**, en ziet resultaat 7.
