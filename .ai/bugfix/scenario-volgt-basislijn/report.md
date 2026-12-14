# Scenario volgt de basislijn: de agent geeft alleen op waar hij afwijkt

**Status:** open
**Doel:** een eerste analyse mislukt niet omdat de agent een basislijnwaarde niet herhaalt of er geen reden bij geeft.
Elk scenarioveld is herkenbaar als bewuste aanname van de agent of als aanname "volgt de basislijn" met de feiten als
bron; nooit een getal zonder herkomst.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes), de
[codestandaard](../../../.claude/rules/coding-standards.md) en [testing.md](../../../.claude/rules/testing.md).
Hergebruik `basislijn` ([basislijn.py](../../../backend/src/aimm/analytics/basislijn.py)), de herkomst per invoerpost in
[_run_input.py](../../../backend/src/aimm/analytics/_run_input.py), de herstelronde van de eerste analyse
([eerste_analyse.py](../../../backend/src/aimm/application/eerste_analyse.py) rond regel 587) en de weergave
"volgt de basislijn" ([aannames_beeld.py](../../../backend/src/aimm/application/aannames_beeld.py)). Geen migratie,
geen nieuwe bron.
**Methode met bron:** geen nieuw rekenwerk; de basislijn blijft teller / netto_omzet over het laatste boekjaar of TTM.
**Vastgelegd:** 14 december 2026, Ahold Delhaize op aimm-dev.

## Symptoom

Eerste analyse `119b1080` van Ahold Delhaize (13 december) mislukte met
`scenarios[bescheiden tegenvaller].jaren[1].sbc_ratio vereist een waarde met een reden`.

- Poging 1: de agent liet `sbc_ratio` weg in elk scenariojaar; de controle meldde alle velden als "ontbreekt".
- Poging 2: de agent vulde ze in zonder reden; de controle meldde alleen `scenarios[negatief].jaren[1]`.
- Poging 3: de agent herstelde dat ene veld; de controle meldde het volgende. Geen pogingen meer.

De data was goed: het snapshot heeft `aandelengebaseerde_beloning` voor 2020–2025 en de basislijn gaf `sbc_ratio`
0,076% (2025: €70 mln / €92.352 mln), nagerekend met `basislijn` op het snapshot.

## Oorzaak

1. Een scenariojaar moet elk veld zelf opgeven, ook als het de basislijn volgt; een weggelaten veld valt niet terug op
   de basislijn.
2. `_aanname` in `_run_input.py` (regel 312) stopt bij het eerste veld zonder reden; de agent ziet per poging één
   fout, terwijl "ontbreekt" alle velden tegelijk meldt.

## Gewenst gedrag

1. **Weggelaten volgt de basislijn.** Laat de agent een scenarioveld weg en heeft de basislijn een waarde, dan krijgt
   het die waarde als aanname met vaste reden "volgt de basislijn: <regel>, <periode>" en de gebruikte feiten als
   bron. Zonder basislijnwaarde blijft het veld verplicht.
2. **Alle fouten tegelijk.** De controle verzamelt elk veld zonder waarde of reden en geeft ze in één melding terug.
3. **Doel van de agent.** De prompt zegt: scenario's verschillen op de drivers die het oordeel bepalen; geef die met
   reden op en laat de rest de basislijn volgen. Geen nieuwe regel.
4. **Rapport.** Toon per scenarioveld de herkomst (agentaanname of "volgt de basislijn"), ook bij gelijke waarden.

## Meetbare acceptatie

- `sh scripts/verify-select.sh` groen.
- Per regel één normaal en één faalgeval: een weggelaten veld met basislijnwaarde krijgt die waarde en reden; zonder
  basislijnwaarde volgt een fout. Twee velden zonder reden geven één melding met beide paden.

## Beschermde invarianten

- Een getal zonder feitverwijzing, berekening of reden komt nooit in de run.
- Een bewust opgegeven waarde van de agent gaat vóór de basislijn.
- Rekenversie en bestaande runs blijven gelijk.

## Acceptatie

`sh scripts/verify-proefset-live.sh --acceptatie --alleen AD.AS`

De eigenaar ziet een eerste analyse van Ahold Delhaize met advies of **geen oordeel** met reden, en in het rapport
`sbc_ratio` als "volgt de basislijn". Draai deze lus na [proef-door-de-proefagent](../proef-door-de-proefagent/report.md),
anders negeert de hook `--alleen` en draait de volle proefset.

## Reparatie

De basislijn berekende `sbc_ratio`, `ebitmarge` en `capexratio` al. Ze ontbraken in de gedeelde lijst voor het
invoerschema en het aanvullen van scenariojaren. De controle stopte bij de eerste onvolledige aanname. Het
rapport leidde de herkomst af uit gelijke getallen.

De drie velden volgen nu bij weglaten de bestaande basislijn. De run bewaart per ingevuld jaarveld de regel
en periode als reden en bij de omzetverhoudingen de gebruikte teller en omzet met hun snapshotbronnen.
De herstelronde krijgt ontbrekende scenariovelden en onvolledige aannames samen. De prompt benoemt de
bepalende drivers. De scenariotabel gebruikt de opgeslagen herkomst en houdt gelijke waarden met verschillende
bronnen apart.

De regressietest in `test_basislijn.py` kreeg vóór de wijziging één van drie foutpaden en nu alle drie.
`test_eerste_analyse.py` bewijst met €70 mln en €92.352 mln dat een eigen SBC-raming en dezelfde basislijnwaarde
elk hun herkomst houden. `test_opening_peildatum.py` controleert de TTM-periode in de reden.
