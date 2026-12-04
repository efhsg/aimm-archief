# ESEF-tags en grote jaarverslagen: ASML mist cijfers die er wel zijn

**Status:** open
**Vastgelegd:** 4 december 2026 (vraag Erwin: waarom mist ASML 9 gegevens na het downloaden van alles; besluit
Erwin: bugfix A en B, daarna twee keer "fix all" op de toets of de oplossing generiek is; specreview 293 review_1
verwerkt; besluit Erwin bij ETG-03: rentemapping schrappen)
**Herkomst:** aimm-dev alleen gelezen (bevestiging, ESEF- en EODHD-leveringen en figure-runs van ASML, Ahold en
Shell); geldt voor elk aandeel.
**Git-basis bij onderzoek:** `9089642`

## Symptoom

ASML heeft na ESEF-, EODHD- en documentimport 9 begrippen (37 combinaties) met "aandacht nodig". Vier staan getagd in
de ESEF-filings, vier staan alleen in de jaarverslagen, één rapporteert ASML niet (`underlying_bedrijfsresultaat`).

## Oorzaak

**A. Mapping en afleiding volgen de velden van Ahold.**
- Gewogen aantallen komen alleen uit de EPS-tabel (`normalization.py`); ASML tagt ze los (`WeightedAverageShares`,
  `AdjustedWeightedAverageShares`).
- `minderheidsbelangen`: ASML tagt alleen `ifrs-full:Equity`; de afleiding als restant mist een term.
- `with_gross_debt` (`completeness.py`) trekt EODHD-leases af van `shortLongTermDebtTotal` zonder te toetsen of dat
  totaal leases bevat. Bij ASML bevat het die niet (2024: 4.687,6 = `longTermDebt` 3.677,3 + `shortLongTermDebt`
  1.010,3); zodra EODHD `capitalLeaseObligations` vult, trekt de afleiding ze dubbel af.

**B. De figure-run (`figure_request`, `_figure_values` in `api.py`) mist de documenten.**
- Beide jaarverslagen (2,8 mln tekens) worden geweigerd: meer dan 300.000 tekens.
- Drie kwartaaldocumenten worden geweigerd: `names_company` vindt "ASML Holding" niet op pagina 1.
- Een waarde die het document alleen in delen toont (ASML: langlopende schuld en kortlopende leningen, geen totaal),
  kan het model niet geven: een voorstel is één cel.

## Gewenst gedrag

1. **Gewogen aantallen.** `WeightedAverageShares` en `AdjustedWeightedAverageShares` gaan vóór; de EPS-tabel blijft de
   terugval.
2. **Minderheidsbelangen.** Tagt een filing op een balansdatum `Equity` maar noch `NoncontrollingInterests` noch
   `EquityAttributableToOwnersOfParent`, dan is de waarde 0 (zoals de niet-getagde uitgifte bij netto inkoop).
3. **Afleiding bruto schuld.** `with_gross_debt` leidt alleen af als in dezelfde levering op dat jaareinde
   `shortLongTermDebtTotal` binnen 0,5% ligt van `longTermDebt` + `shortLongTermDebt` + `capitalLeaseObligations`:
   dan bevat het totaal de leases precies één keer (canonieke validatie §3). Anders geen afleiding, met een melding
   die de drie velden en de som noemt. Ahold 2025: 18.403 = 4.577 + 1.852 + 11.974. `bruto_schuld_totaal` blijft
   ongewijzigd.
4. Regels 1–2 verhogen `REPORT_NORMALIZATION_VERSION`; regel 3 verhoogt `NORMALIZATION_VERSION`, als de twee
   EODHD-velden daarvoor in de feiten moeten komen. De bestaande import normaliseert opgeslagen leveringen opnieuw.
5. **Onderneming.** De paginacontrole vóór de modelbeurt vervalt (`names_company` en wat alleen daarvoor bestaat).
   De modelvraag noemt de onderneming en vraagt of de tekst over een andere onderneming gaat. Zegt één deel "andere
   onderneming", dan telt geen enkel deel en is de run `mislukt` met die reden. Tekst die geen onderneming noemt,
   telt.
6. **Delen.** Boven 300.000 tekens leest de run opeenvolgende delen van hooguit 300.000 tekens op pagina- of
   passagegrenzen; een grotere pagina is een eigen deel. Elk deel is één modelbeurt met dezelfde open combinaties en
   alleen zijn eigen pagina's, genummerd zoals in het document; een positie buiten het deel wordt afgewezen. Een deel
   dat mislukt, wordt een afwijzing "deel N: <reden>" in de bestaande `rejections`, zodat het meetelt bij
   "afgewezen"; de andere delen tellen. Telt geen deel, dan is de run `mislukt`.
7. **Som van cellen.** Een voorstel mag een som van getoonde cellen zijn, elk met pagina, regellabel, kolomkop,
   getoonde tekst en schaal; elke cel gaat door `check_figure`. `FigureEvidence` bewaart alle cellen; de positie is
   de pagina van de eerste cel; de reden noemt elke cel met pagina. De modelvraag zegt dat dit mag als het document
   de waarde alleen in delen toont.
8. **Afgerond en exact.** Alle voorstellen van een run gaan samen door `_figure_values`. De preciezste waarde telt als
   elke andere waarde binnen haar eigen afrondingsafstand ervan ligt (een halve eenheid van het laatste getoonde
   cijfer maal de schaal; bij een som opgeteld over de cellen); anders wijzen alle voorstellen elkaar af, zoals nu.
9. **Modules.** Evidence (normalisatie, volledigheid, figure-run met opslag van cellen in `manual_observations`, een
   migratie) en Application (`run_figure_run`: een beurt per deel onder de bestaande lock; `FigureEvidenceResponse`
   met cellen). Geen importgrens wijzigt.
10. **Wat Erwin ziet.** Na een nieuwe ESEF-import bij ASML staan in Bevestiging, zonder schermwijziging, de gewogen
    aantallen over 2021–2025 en minderheidsbelangen 0, uit ESEF. Bij Documenten zijn de jaarverslagen en
    kwartaaloverzichten gelezen in plaats van geweigerd; een mislukt deel staat bij de afgewezen voorstellen. Na
    **Cijfers opnieuw lezen** komen bruto schuld zonder leases (2025: som van twee balansregels),
    `leaseverplichtingen` en, waar het jaarverslag ze toont, `betaalde_rente_buiten_cfo`, `leasebetalingen` en
    `pensioenverplichtingen` uit de jaarverslagen 2024 en 2025 met hun vergelijkende cijfers. Open blijven
    `underlying_bedrijfsresultaat` en de posten uit het jaarverslag voor jaren zonder jaarverslag (2021–2022).

## Acceptatie

- `test_esef_normalization.py`: getagde aantallen tellen, zonder tag de EPS-tabel; alleen `Equity` geeft
  minderheidsbelangen 0, met `EquityAttributableToOwnersOfParent` het restant.
- `with_gross_debt`: Ahold 2025 (18.403; 4.577 + 1.852 + 11.974) geeft 6.429; ASML 2024 (4.687,6; 3.677,3 + 1.010,3
  met leases 306,0) geeft geen afleiding en een melding. `bruto_schuld_totaal` blijft in beide gevallen staan.
- Figure-run met een neplezer, 700.000 tekens: drie modelbeurten; een voorstel uit deel 3 krijgt die documentpagina;
  een positie buiten het deel wordt afgewezen; faalt deel 2, dan tellen 1 en 3 en staat "deel 2: …" bij de
  afwijzingen; zegt deel 3 "andere onderneming", dan is de run `mislukt` zonder waarneming. Een som van twee echte
  cellen telt; met één niet-bestaande cel niet.
- `_figure_values`: "2.7" miljard en "2,743.1" miljoen geven 2.743,1 miljoen; "2.7", "2,743.1" en "2,712.0" geven
  geen waarde.
- `sh scripts/check.sh` slaagt.
- `sh scripts/verify-esef-tags-en-grote-jaarverslagen-live.sh --acceptatie` zet ASML op (ESEF-identifier
  `724500Y6DUVHQD6OXN27`, filing 23718; geen EODHD) en controleert exact uit ESEF: gewogen aantallen 2025
  388.500.000 en 388.900.000 en minderheidsbelangen 31-12-2025 0. Daarna voegt het via de URL-route toe, met
  SHA-256-controle,
  `https://ourbrand.asml.com/asset/3f4235e1-ad38-4af8-a39b-de0d39cb71d1/Financial-statements-US-GAAP-Q1-2026.pdf`
  (`2ae13ad34e9044295a2b766d0985f00981f0766fe7e55f5120ffbf3cdd483e2a`; niet geweigerd op de onderneming) en
  `https://ourbrand.asml.com/m/6ea363f69344ebd4/original/asml-2025-annual-report-based-on-ifrs.pdf`
  (`96f8d536307b38ca2da624810b2314cf74798be976ad82655e0e0b7cfe5b7f1a`; run `gereed`; `leaseverplichtingen`
  31-12-2025 251,4 mln EUR van p. 291 of 292; bruto schuld zonder leases 31-12-2025 4.390,9 mln EUR als som van
  p. 272, 2.709,0 + 1.681,9; tolerantie 0,5%). Claude-modelbeurten zijn toegestaan. Erwin opent ASML → Bevestiging
  en Documenten.

## Buiten deze opdracht

- `betaalde_rente_buiten_cfo` uit ESEF (`InterestPaidClassifiedAsFinancingActivities`): de tag zegt niet of er
  leaserente in zit, en de kasbrug trekt rente én leasebetalingen af; bij Shell telt leaserente dan dubbel
  (specreview 293, ETG-03). De waarde blijft uit documenten komen.
- Een ESEF-som van leningentags (niet beslisbaar: bij Shell bevat `LongtermBorrowings` de leases, Ahold tagt alleen
  het langlopende deel).
- ASML's EODHD-`bruto_schuld_totaal` 2025 (2.709,0) mist het kortlopende deel (1.681,9) en voedt bèta en opening;
  een controle op leveranciersvelden volgt bij herhaling.
- `underlying_bedrijfsresultaat` bij ASML (analistinvoer door een agent); jaarverslagen 2021–2022 van ASML zoeken;
  eigen tags zoals `asml:RepaymentOfDebtAndLeaseObligations`; witruimte in PDF-tekst inkorten.
