# ESEF-tags en grote jaarverslagen: ASML mist cijfers die er wel zijn

**Status:** open
**Vastgelegd:** 4 december 2026 (vraag Erwin: waarom mist ASML 9 gegevens na het downloaden van alles; besluit
Erwin: bugfix A en B)
**Herkomst:** aimm-dev alleen gelezen (bevestiging, ESEF-leveringen en figure-runs van ASML); geldt voor elk aandeel.
**Git-basis bij onderzoek:** `9089642`

## Symptoom

ASML heeft na ESEF-, EODHD- en documentimport 9 begrippen met "aandacht nodig". Vier staan getagd in de ESEF-filings,
drie staan alleen in het jaarverslag en worden niet gelezen, twee rapporteert ASML zelf niet (buiten deze opdracht).

## Oorzaak

**A. Mapping (`IFRS_ESEF`, `_EPS_FACTS` in `backend/src/aimm/evidence/normalization.py`) volgt alleen de tags van Ahold.**
- `gewogen_gemiddeld_aantal_aandelen` en `…_verwaterd` komen alleen uit de EPS-tabel van het tekstblok; ASML tagt
  ze los als `ifrs-full:WeightedAverageShares` en `ifrs-full:AdjustedWeightedAverageShares` (filings 2666–23718).
- `betaalde_rente_buiten_cfo` heeft geen mapping; ASML, Ahold en Shell tagen
  `ifrs-full:InterestPaidClassifiedAsFinancingActivities`.
- `minderheidsbelangen`: ASML tagt geen `NoncontrollingInterests` en geen `EquityAttributableToOwnersOfParent`, alleen
  `ifrs-full:Equity`; de afleiding als restant mist daardoor een term.

**B. De figure-run weigert de documenten** (`figure_request` in `backend/src/aimm/evidence/api.py`).
- Beide jaarverslagen (2,8 mln tekens): "het document heeft meer dan 300.000 tekens". Alleen daar staan
  `leaseverplichtingen`, `leasebetalingen` en `bruto_schuld_zonder_leases`; ESEF heeft alleen de gecombineerde eigen
  tag `asml:RepaymentOfDebtAndLeaseObligations`, EODHD geen `capitalLeaseObligations`.
- US-GAAP Q1 2026, Q3 2025 en Statutory Interim Report 2025: "document hoort niet bij ASML Holding". `names_company`
  (`figures.py`) leest alleen pagina 1; die is leeg of noemt "ASML" zonder "Holding".

## Gewenst gedrag

1. **Gewogen aantallen.** `WeightedAverageShares` → `gewogen_gemiddeld_aantal_aandelen`,
   `AdjustedWeightedAverageShares` → `…_verwaterd`. Een getagde waarde gaat vóór; de EPS-tabel blijft de terugval.
2. **Betaalde rente.** `InterestPaidClassifiedAsFinancingActivities` → `betaalde_rente_buiten_cfo`, zonder omrekening.
3. **Minderheidsbelangen.** Tagt een filing op een balansdatum `ifrs-full:Equity` maar noch `NoncontrollingInterests`
   noch `EquityAttributableToOwnersOfParent`, dan is de waarde 0: de balans toont geen minderheidsbelang (dezelfde
   regel als de niet-getagde uitgifte bij netto inkoop). Het bronpad noemt `ifrs-full:Equity`.
4. Regels 1–3 verhogen `REPORT_NORMALIZATION_VERSION`; de bestaande import normaliseert opgeslagen filings opnieuw.
5. **Naamcontrole.** De naam mag op de eerste drie pagina's of passages staan. `company_core` laat naast de
   rechtsvorm ook een slotwoord `Holding`, `Holdings` of `Group` weg ("ASML Holding N.V." → "ASML").
6. **Grote documenten in delen.** Boven 300.000 tekens leest de run opeenvolgende delen van hooguit 300.000 tekens,
   op pagina- of passagegrenzen; een grotere pagina is een eigen deel. Elk deel is één modelbeurt met dezelfde open
   combinaties en alleen zijn eigen pagina's, genummerd zoals in het document; een positie buiten het deel wordt
   afgewezen. Alle voorstellen samen gaan door de bestaande toets (`_figure_values`): per combinatie één waarde,
   verschillende waarden wijzen elkaar af. Mislukt een deel, dan tellen de andere en noemt de reden van de run dat
   deel; mislukken alle delen, dan is de run `mislukt`.
7. **Wat Erwin ziet.** Na een nieuwe ESEF-import bij ASML staan in Bevestiging de gewogen aantallen en de betaalde
   rente over 2021–2025 en minderheidsbelangen 0 op 31-12-2025, uit ESEF; van de 9 begrippen blijven er 5. Bij
   Documenten zijn de jaarverslagen en kwartaaloverzichten gelezen in plaats van geweigerd; na **Cijfers opnieuw
   lezen** komen de lease- en schuldposten uit het jaarverslag van elk jaar waarvoor er een is. Bij Ahold wordt
   betaalde rente bevestigd (ESEF gelijk aan het document); Shell krijgt haar betaalde rente uit ESEF.

## Acceptatie

- `test_esef_normalization.py`: getagde aantallen tellen; zonder tag blijft de EPS-tabel de bron. Alleen `Equity`
  geeft minderheidsbelangen 0; met `EquityAttributableToOwnersOfParent` blijft het restant. De rentetag geeft
  `betaalde_rente_buiten_cfo`; zonder tag geen waarneming.
- `test_rapporten_zoeken.py`: "ASML Holding N.V." met "ASML" op pagina 2 telt; de naam alleen op pagina 4 niet.
- Figure-run met een neplezer, 700.000 tekens: drie modelbeurten; een voorstel uit deel 3 wordt een waarneming met
  die documentpagina; een positie buiten het deel wordt afgewezen; faalt deel 2, dan tellen 1 en 3 en noemt de
  reden deel 2.
- `sh scripts/check.sh` slaagt.
- `sh scripts/verify-esef-tags-en-grote-jaarverslagen-live.sh --acceptatie` zet ASML op (ESEF-identifier
  `724500Y6DUVHQD6OXN27`, filing 23718, geen EODHD) en controleert exact uit ESEF: gewogen aantallen 2025
  388.500.000 en 388.900.000, betaalde rente 2025 114,5 mln EUR, minderheidsbelangen 31-12-2025 0. Daarna voegt het
  via de URL-route toe, met SHA-256-controle, `https://ourbrand.asml.com/asset/3f4235e1-ad38-4af8-a39b-de0d39cb71d1/Financial-statements-US-GAAP-Q1-2026.pdf`
  (`2ae13ad34e9044295a2b766d0985f00981f0766fe7e55f5120ffbf3cdd483e2a`; run niet geweigerd op naam) en
  `https://ourbrand.asml.com/m/6ea363f69344ebd4/original/asml-2025-annual-report-based-on-ifrs.pdf`
  (`96f8d536307b38ca2da624810b2314cf74798be976ad82655e0e0b7cfe5b7f1a`; run `gereed`, `leaseverplichtingen` 31-12-2025 251,4 mln EUR van p. 291 of 292, tolerantie
  0,5%). Claude-modelbeurten zijn toegestaan. Erwin opent ASML → Bevestiging en Documenten.

## Buiten deze opdracht

`underlying_bedrijfsresultaat` en `pensioenverplichtingen` bij ASML (analistinvoer met reden en bron, door een agent);
eigen tags zoals `asml:RepaymentOfDebtAndLeaseObligations` en `LongtermBorrowings`; witruimte in PDF-tekst inkorten;
jaarverslagen 2021–2022 van ASML zoeken.
