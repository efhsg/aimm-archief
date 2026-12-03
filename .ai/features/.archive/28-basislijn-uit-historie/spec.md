# Basislijn uit de historie

**Doel** — Elke eerste analyse, voor elk aandeel, krijgt de jaarverhoudingen die de agent nu met de hand uit het
laatste afgesloten boekjaar narekent, van AIMM. De agent wijkt alleen met reden af. Hij levert oordelen, AIMM rekent.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes): één boekjaar, bestaande begrippen, alleen
verhoudingen zonder oordeel. Geen nieuwe weigering, geen vraag vóór de beurt, geen extra AI-beurt. Vervangt de
geparkeerde spec 22 (kernkeuzes), die een afleidingslaag met medianen, lacunevragen en een nieuwe herstelvorm werd.

**Aanleiding.** In Ahold-run `4ce334c5` rekent de agent de verhoudingen uit 2025 na (afschrijvingen 3,88%, belasting
22,5%, rente 4,43%, werkkapitaal −1,58%) en zet ze in alle scenario's en jaren. In run `947516b5` week hij daar
zonder reden van af. Dat rekenwerk hoort in de kern.

## Resultaat

1. **Basislijn.** Analytics leidt uit het laatste afgesloten boekjaar van het snapshot af; omzet is `netto_omzet`,
   balansposten staan op boekjaareinde, opening is de opgeloste opening van de run:
   - `afschrijvingsratio` = `afschrijvingen_amortisatie` / omzet;
   - `werkkapitaalratio` = (`voorraden` + `handelsvorderingen` − `schulden_aan_leveranciers`) / omzet; dat bedrag
     is ook `opening.werkkapitaal`;
   - `belastingtarief` = `belastinglast` / `resultaat_voor_belasting`;
   - `schuldrentevoet` = `rentelasten_totaal` / `opening.bruto_schuld`; `cashrentevoet` = `rentebaten` /
     `opening.cash`.
   Is een noemer niet positief of valt een uitkomst buiten het domein van de rekenkern, dan blijft dat veld
   analistinvoer en noemt de basislijn de reden.
2. **Agent.** De prompt toont de basislijn met regel en boekjaar. De agent mag deze velden en `opening.werkkapitaal`
   weglaten; een afwijking levert hij met reden en bron. De basislijn geldt niet bij `methode.leases =
   operationeel` (rentelasten en schuld bevatten dan niet dezelfde leases). Een eigen waarde blijft staan, ook
   zonder reden.
3. **Invullen.** Bij het oplossen van de invoer vult AIMM elk weggelaten veld, in elk scenario en jaar. De herkomst is
   `{"bron": "basislijn", "boekjaar", "regel"}` zonder reden; de broncontrole toont `opening.werkkapitaal` als
   afgeleid. Een nieuwe analyse op een nieuwer snapshot leidt de weggelaten velden af uit het nieuwe boekjaar.
4. **Wat Erwin ziet.** Na **Eerste analyse opstellen** toont het tabblad Analyse alleen redenen bij afwijkingen van
   de basislijn, geen regels per basislijnveld. Het rapport verandert niet.

## Meetbare acceptatie

- **Rekenregel.** Eén eenheidstest met een volledig boekjaar geeft de waarden uit resultaat 1; één met
  `resultaat_voor_belasting` ≤ 0 laat `belastingtarief` open met reden.
- **Invullen.** De testprovider laat de velden weg: de run bevat de basislijn met herkomst `basislijn`. Een veld dat
  de testprovider levert, houdt zijn waarde; bij `operationeel` vult AIMM niets.
- `sh scripts/check.sh` slaagt.
- Registreer `28-basislijn-uit-historie` bij de ketenstap `eersteanalyse`.

## Beoordeelbare acceptatie

In de Ahold-run is elk basislijnveld zonder afwijking gelijk aan het runsnapshot over 2025 (tolerantie 0,5%):
afschrijvingsratio 3,586/92,352 = 3,88%, werkkapitaalratio (4,794 + 2,758 − 9,009)/92,352 = −1,58%,
belastingtarief 0,649/2,895 = 22,4%, schuldrentevoet 0,815/18,403 = 4,43%, cashrentevoet 0,159/3,547 = 4,48%.
Elke afwijking heeft een reden met bron.

## Beschermde invarianten

- Rekenregels, rekenversie en opgeslagen runs blijven gelijk; een run is herhaalbaar uit haar opgeloste invoer.
- Eerste analyse leest alleen het snapshot; geen webrequest.
- Een waarde van de agent wint altijd; een ontbrekend begrip weigert de beurt niet.

## Buiten deze opdracht

EBIT-marge, omzetgroei, capex (die loopt via de jaar-kasbasis van spec 26), kasbasis, overige niet-kas, SBC,
gewichten, terminale waarden, verkoopaanname en financierings- en uitkeringsbeleid blijven bij de agent. Ook
meerjarige medianen, een basislijn op operationele leasegrondslag en het rapport.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` zet Ahold klaar via de stap `eersteanalyse`.
Erwin klikt **Eerste analyse opstellen** en ziet in Analyse resultaat 4.
