# Basislijn uit de historie

**Doel** — Elke eerste analyse, voor elk aandeel, begint met jaarverhoudingen die AIMM zelf uit het laatste afgesloten
boekjaar in het snapshot afleidt. De agent wijkt daar alleen met reden van af. Hij levert oordelen, AIMM rekent.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes): één boekjaar, bestaande begrippen, bestaande
kasbrug. Geen nieuwe weigering, geen vraag vóór de beurt, geen extra AI-beurt. Vervangt de geparkeerde spec 22
(kernkeuzes), die een afleidingslaag met medianen, lacunevragen en een nieuwe herstelvorm werd.

**Aanleiding.** Ahold-run `947516b5`: zelfgekozen verhoudingen (capex 2,95% tegen 2,78% gerealiseerd, overige
niet-kas 0) gaven basis-J1 € 1,585 mrd tegen € 2,22 mrd gerealiseerd; advies VERKOPEN. Na spec 26 sluit run
`4ce334c5` aan, maar de agent rekent de verhoudingen met de hand na (afschrijvingen 3,88%, capex 2,78%, belasting
22,5%, rente 4,43%) en kiest overige niet-kas € 400 mln in alle scenario's. Dat rekenwerk hoort in de kern.

## Resultaat

1. **Basislijn.** Analytics leidt uit het laatste afgesloten boekjaar (FY) af; omzet is `netto_omzet`, balansposten
   staan op boekjaareinde, opening is de opgeloste opening van de run:
   - `ebitmarge`, `afschrijvingsratio`, `capexratio`, `sbc_ratio` = `bedrijfsresultaat_ifrs`,
     `afschrijvingen_amortisatie`, `capex_totaal`, `aandelengebaseerde_beloning` / omzet; `sbc` = cashbeloning;
   - `werkkapitaalratio` = (`voorraden` + `handelsvorderingen` − `schulden_aan_leveranciers`) / omzet; dat bedrag is
     ook `opening.werkkapitaal`;
   - `belastingtarief` = `belastinglast` / `resultaat_voor_belasting`; `schuldrentevoet` = `rentelasten_totaal` /
     `opening.bruto_schuld`; `cashrentevoet` = `rentebaten` / `opening.cash`;
   - `kasbasis` per jaar: `kascapex` = `capexratio` × modelomzet van dat jaar; `betaalde_rente_buiten_cfo` en
     `leasebetalingen_buiten_cfo` = hun FY-bedrag / omzet × modelomzet; `rentelast_in_cfo` = de modelschuldrente van
     dat jaar; vindplaats uit de snapshotherkomst;
   - `overige_nietkas` = (`operationele_kasstroom` − `mutatie_werkkapitaal`) − (nettowinst + afschrijvingen +
     `rentelast_in_cfo`) van basis-J1 op deze basislijn bij omzetgroei 0, één vast bedrag. Daarmee haalt basis-J1
     de gerealiseerde kasbasis zonder de werkkapitaalmutatie, die timing is.
   Is een noemer niet positief of valt een uitkomst buiten het domein van de rekenkern, dan blijft dat veld
   analistinvoer en noemt de basislijn de reden.
2. **Agent.** De prompt toont de basislijn met regel en boekjaar. De agent mag deze velden en
   `opening.werkkapitaal` weglaten; een afwijking levert hij met reden en bron. Bij `methode.leases = operationeel`
   geldt de basislijn niet. Een eigen waarde, ook zonder reden, blijft staan; AIMM herrekent de sluitpost dan niet.
3. **Invullen.** Bij het oplossen van de invoer vult AIMM elk weggelaten veld, in elk scenario en jaar. De herkomst is
   `{"bron": "basislijn", "boekjaar", "regel"}` zonder reden; de broncontrole toont `opening.werkkapitaal` als
   afgeleid. Een nieuwe analyse op een nieuwer snapshot leidt de weggelaten velden af uit het nieuwe boekjaar.
4. **Wat Erwin ziet.** Na **Eerste analyse opstellen** en **Rapport maken** toont p. 4 een kasbrugtoets waarin het
   verschil met gerealiseerd alleen uit omzetgroei, afwijkingen van de agent en de werkkapitaalmutatie komt. Het
   tabblad Analyse toont alleen redenen van afwijkingen, geen regels per basislijnveld. Het rapport verandert niet.

## Meetbare acceptatie

- **Rekenregel.** Eén eenheidstest met een volledig boekjaar geeft de waarden uit resultaat 1; één met
  `resultaat_voor_belasting` ≤ 0 laat `belastingtarief` open met reden.
- **Aansluiting.** De testprovider laat de velden weg, met omzetgroei 0. De run bevat de basislijn met herkomst
  `basislijn`; basis-J1 is gerealiseerd min `mutatie_werkkapitaal` van dat boekjaar (tolerantie 0,5%). Een veld
  dat de testprovider levert, houdt zijn waarde; bij `operationeel` vult AIMM niets.
- `sh scripts/check.sh` slaagt.
- Registreer `28-basislijn-uit-historie` bij de ketenstap `eersteanalyse`.

## Beoordeelbare acceptatie

In de Ahold-run is elk basisveld zonder afwijking gelijk aan het runsnapshot over 2025 (tolerantie 0,5%):
capexratio 2,564/92,352 = 2,78%, afschrijvingsratio 3,586/92,352 = 3,88%, belastingtarief 0,649/2,895 = 22,4%,
schuldrentevoet 0,815/18,403 = 4,43%. Elke afwijking heeft een reden met bron. De kasbrugtoets is aansluitend of
verklaard.

## Beschermde invarianten

- Rekenregels, rekenversie en opgeslagen runs blijven gelijk; een run is herhaalbaar uit haar opgeloste invoer.
- Eerste analyse leest alleen het snapshot; geen webrequest.
- Een waarde van de agent wint altijd; een ontbrekend begrip weigert de beurt niet.

## Buiten deze opdracht

Omzetgroei, gewichten, terminale waarden, verkoopaanname, financierings- en uitkeringsbeleid blijven oordeel van de
agent. Meerjarige medianen, een basislijn op operationele leasegrondslag, het rapport, de adviesprompt en het
aandelenaantal.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` zet Ahold klaar via de stap `eersteanalyse`.
Erwin klikt **Eerste analyse opstellen** en daarna **Rapport maken**, en ziet p. 4 en het tabblad Analyse uit resultaat 4.
