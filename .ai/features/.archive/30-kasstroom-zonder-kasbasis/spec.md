# Kasstroom zonder kasbasis

**Doel** — Elke analyse, voor elk aandeel, rekent de kasstroom voor aandeelhouders uit de eigen modeltoestand: rente
één keer via de nettowinst, capex met de omzet mee en de leaseaflossing als verhouding. De agent levert geen bedragen
meer die het model zelf berekent, dus kan geen jaar meer weigeren of stil dubbel tellen.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes): de jaar-kasbasis en haar begrenzing
verdwijnen in plaats van dat er een controle bij komt. Hergebruik de basislijn van spec 28, de catalogus en de
kasbrug. Geen nieuwe weigering. Rekenversie 11.

**Aanleiding.** Op 3 december 2026 mislukte Eerste analyse voor Ahold met
‘negatief.jaren[2].kasbasis.rentelast_in_cfo overschrijdt de modelrentelast’. De jaar-kasbasis
([projection.py](../../../../backend/src/aimm/analytics/projection.py), `_jaarbrug`) trekt rente af in de nettowinst,
telt een rentelast van de agent weer op en trekt betaalde rente en leasebetalingen van de agent af; `kascapex`
vervangt `capexratio`. Te hoog weigerde, te laag telt rente dubbel, en vaste capex groeit niet met de omzet.

## Resultaat

1. **Kasstroom.** De kern rekent per jaar `cash_fcf` = nettowinst + afschrijvingen + SBC-terugtelling +
   `overige_nietkas` + `cashcorrectie` − werkkapitaalmutatie − `capexratio` × omzet − `leaseaflossingsratio` ×
   omzet; nieuwe leases houden de leaseschuld gelijk. `leaseaflossingsratio` ≥ 0 is verplicht, behalve bij
   `methode.leases = operationeel`: dan rekent de kern met 0 en negeert hij een opgegeven waarde. `brugcontroles` en
   [MVP Bijlage A.4](../../../../project/aimm_mvp.md) volgen. De eindwaarde blijft gelijk.
2. **Leaserente in leasebetalingen.** Eén regel voor basislijn en kasbrug: gebruikt de leaseaflossing
   `leasebetalingen` − `leaserente`, dan zit `leaserente` in de leasebetalingen; bij `leaseaflossingen` of zonder
   `leaserente` is dat deel 0.
3. **Basislijn.** Spec 28 krijgt uit het laatste boekjaar (FY):
   - `leaseaflossingsratio` = `leaseaflossingen` / omzet, anders (`leasebetalingen` − `leaserente`) / omzet, anders
     (`leasebetalingen` zonder `leaserente`) `leasebetalingen` / omzet; zonder beide open met reden;
   - `overige_nietkas` = `operationele_kasstroom` − `mutatie_werkkapitaal` − `aandelengebaseerde_beloning` −
     `afschrijvingen_amortisatie` − `betaalde_rente_buiten_cfo` − leaserente in leasebetalingen − NI, met
     NI = ebt − max(ebt, 0) × `belastingtarief` en ebt = `bedrijfsresultaat_ifrs` − `rentelasten_totaal` +
     `rentebaten`. SBC telt zo alleen via de SBC-vorm van de agent.
   Domein, weglaten, afwijken met reden en herkomst gaan zoals in spec 28.
4. **Oude invoer.** `aannamevorm()` en de prompt bieden geen `kasbasis` meer; de prompt legt de kasdefinitie uit.
   Bij het oplossen (`los_op`) haalt AIMM `jaren[*].kasbasis` uit een aannamebestand zonder de subvelden te
   valideren en meldt dat in de herkomst. Runs op rekenversie 10 blijven bewaard en leesbaar; herhalen kan alleen
   op 11, zoals nu voor 6–8.
5. **Kasbrug.** Zes rijen die aan beide kanten optellen tot het totaal, zonder modelkasbasis: nettowinst,
   afschrijvingen, werkkapitaal, overige niet-kasposten, capex en leaseaflossing. Gerealiseerd is de
   leaseaflossing `leasebetalingen` min de leaserente uit resultaat 2 (0 bij `leasebetalingen_buiten_cfo = false`);
   overige niet-kasposten sluiten het totaal `cfo − capex − rente buiten CFO − leasebetalingen` zoals nu. Het
   model toont `overige_nietkas` + SBC-terugtelling + `cashcorrectie`. `scenario_op_h` geeft altijd de
   `cash_fcf` op H van alle vier scenario's; definitie- en bronregel noemen geen modelvindplaats meer.
6. **Wat Erwin ziet.** Na **Eerste analyse opstellen** en **Rapport maken** staat de vrije kasstroom per scenario op
   p. 2 tot het einde van de prognose en toont p. 4 de kasbrug met de rij leaseaflossing. Geen analyse mislukt meer
   op rentelast of kasbasis.

## Meetbare acceptatie

- **Kasstroom.** Eén eenheidstest geeft `cash_fcf` uit resultaat 1; één aannamebestand met `jaren.kasbasis` lost
  op, rekent hetzelfde en noemt het weggehaalde veld.
- **Basislijn.** Eén test met een volledig boekjaar geeft beide velden uit resultaat 3; één zonder `leasebetalingen`
  en `leaseaflossingen` laat `leaseaflossingsratio` open met reden.
- **Aansluiting.** De testprovider laat de basislijnvelden weg en zet EBIT-marge en capexratio op het boekjaar,
  groei 0, `cashcorrectie` 0 en SBC als cashbeloning: basis-J1 is gerealiseerd min `mutatie_werkkapitaal` min
  `aandelengebaseerde_beloning` (tolerantie 0,5%), en de zes rijen sluiten op het verschil.
- `sh scripts/check.sh` slaagt. `stap_kasbrug` in de keten toetst rekenversie 11 en een gevulde `scenario_op_h`.
  Registreer `30-kasstroom-zonder-kasbasis` bij de ketenstap `eersteanalyse`.

## Beoordeelbare acceptatie

De Ahold-analyse slaagt. Zonder afwijking geldt uit het runsnapshot over 2025 (tolerantie 0,5%): leaseaflossingsratio
(1,944 − 0,465)/92,352 = 1,60% en overige_nietkas 6,989 − 0,163 − 0,070 − 3,586 − 0,261 − 0,465 − 2,239 = € 0,205 mrd,
met NI = (3,542 − 0,815 + 0,159) × (1 − 0,649/2,895). De kasbrugtoets is aansluitend of verklaard.

## Beschermde invarianten

- Opgeslagen runs en hun uitkomsten blijven bewaard en leesbaar; de eindwaarde blijft gelijk.
- De gerealiseerde kasbasis en `historische_kasbasis` blijven gelijk.
- Eerste analyse leest alleen het snapshot; een waarde van de agent wint; geen nieuwe weigering.

## Buiten deze opdracht

Schuldbeleid, EBIT-marge, omzetgroei en de opmaak van het rapport.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` zet Ahold klaar via de stap `eersteanalyse`.
Erwin klikt **Eerste analyse opstellen** en daarna **Rapport maken**, en ziet resultaat 6.
