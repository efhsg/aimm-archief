# SEC-leningen tellen als nul als het bericht ze onder een andere us-gaap-tag geeft

**Status:** open
**Methode met bron:** Bruto schuld is leningen plus leases (AF-14,
[eodhd-sec-schuld-en-rentebaten](../.archive/eodhd-sec-schuld-en-rentebaten/report.md)). Een deel telt alleen als nul
als de levering aantoont dat het afwezig is; ontbreken leningen, dan geen SEC-waarde (zelfde rapport, Wijziging).
Bij verschil beslist de bronvolgorde ESEF > SEC > document > EODHD (besluit D2); een verschil boven 0,5% is een melding.
**Doel:** Een 10-K of 10-Q waarvan de leningen onder een us-gaap-tag buiten de bekende lijsten staan, geeft geen
bruto schuld met leningen nul. De waarde komt dan uit de volgende bron, met melding.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes), [codestandaard](../../../.claude/rules/coding-standards.md)
en [testing.md](../../../.claude/rules/testing.md). Hergebruik `_sec_debt_total`, `_sec_loans`, `_sec_short_debt` en
het bestaande script `scripts/verify-kwartaal-uit-sec-10q-live.sh`. Geen nieuwe bron, geen nieuw begrip, geen UI-wijziging.
**Vastgelegd:** 14 december 2026. Gevonden bij twee onafhankelijke proefreviews van
[kwartaalschuld-uit-sec-10q](../.archive/kwartaalschuld-uit-sec-10q/report.md) (run 509) door de rol Kritische
beleggingsexpert.

## Symptoom

- Run 509 maakte regel 1 van kwartaalschuld-uit-sec-10q generiek voor 10-K en 10-Q: zonder tag uit `_SEC_LOAN_TAGS`
  of `_SEC_LONG_DEBT` tellen alleen `CommercialPaper` en `ShortTermBorrowings`, en de langlopende leningen zijn nul
  ("geen tag voor langlopende leningen in <bericht>").
- Een filer kan zijn leningen taggen met een andere standaard us-gaap-tag, zoals
  `LongTermDebtAndCapitalLeaseObligations`, `NotesPayable`, `LongTermLoansPayable`, `SecuredDebt` of
  `ConvertibleDebtNoncurrent`. Dan telt de SEC-bruto schuld alleen leases plus kortlopende schuld. SEC gaat vóór
  EODHD, dus de te lage waarde telt; regel 3 van run 509 meldt het verschil met EODHD, maar overschrijft niets.
- Gevolg: de EV-brug krijgt te weinig schuld; de waarde per aandeel en de koopgrens vallen te gunstig uit.
- Niet waargenomen bij een aandeel; de frequentie is onbekend. Het faalpad is in de code bevestigd.

## Oorzaak

`_sec_debt_total` (`backend/src/aimm/evidence/normalization.py:1147-1152`) kiest tussen `_sec_loans` en "leningen
nul" op basis van de vraag of een tag uit twee vaste lijsten voorkomt (`_SEC_LOAN_TAGS`, `:719`; `_SEC_LONG_DEBT`,
`:721`). Afwezigheid van die tags is geen bewijs dat leningen afwezig zijn: een lijst van leveranciersvelden is nooit
volledig. Daarmee draait run 509 de AF-14-regel om ("ontbreken leningen, dan geen SEC-waarde"); dat stond niet onder
Beschermde invarianten en de test `test_sec_feiten.py::test_ongemapt_bewijs_van_aanwezigheid_blokkeert_een_nul`
is in die run aangepast.

## Gewenst gedrag

1. **Nul alleen met afwezigheidsbewijs.** De langlopende leningen tellen alleen als nul als het bericht op de
   balansdatum geen enkele andere schuldpost met een positieve waarde heeft. Anders geeft het bericht geen SEC-bruto
   schuld en een reden die de gevonden tag noemt; de volgende bron telt, met melding (AF-14, D2).
2. **Bekende tags ongewijzigd.** Met een tag uit `_SEC_LOAN_TAGS` of `_SEC_LONG_DEBT` beslist `_sec_loans` zoals nu.
3. **Geen schijntreffers.** Toelichtingsposten die geen schuld op de balans zijn (bijvoorbeeld de maximale ruimte van
   een kredietfaciliteit of de nominale waarde van een obligatie) blokkeren de nul niet. Lululemon blijft openen zoals
   nu.
4. **Wat Erwin daarna ziet:** bij een VS-aandeel met leningen onder zo'n tag komt de bruto schuld uit de volgende bron,
   met een melding die de SEC-tag noemt; bij Lululemon verandert niets.

## Acceptatie

- `sh scripts/verify-kwartaal-uit-sec-10q-live.sh --acceptatie`, met ongewijzigde uitkomst: Lululemon opent op
  2026-11-01 uit `sec` met bruto schuld 2.177.518.000 (10-Q `0001397187-26-000150`, ±0,5%).
- Tests in `backend/tests/test_kwartaal_uit_sec_10q.py`:
  - **Regel 1:** een 10-Q met leases en positieve `NotesPayable` geeft geen SEC-bruto schuld.
    De kwartaalopening telt de EODHD-schuld en meldt `NotesPayable`.
  - **Regel 3:** een bericht met leases, `ShortTermBorrowings` 0 en een positieve
    `LineOfCreditFacilityMaximumBorrowingCapacity` geeft bruto schuld = leases, zoals nu.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Bestaande snapshots en analyses veranderen niet.
- Een 10-K of 10-Q met een tag uit `_SEC_LOAN_TAGS` of `_SEC_LONG_DEBT` geeft dezelfde bruto schuld als nu.
- Leasesoorten zonder tag tellen als nul zoals nu.
- Mislukt ophalen of lezen, dan komt er toch een snapshot (run 490).

## Buiten deze opdracht

- **Leningen onder een bedrijfseigen tag** (extensie-taxonomie): zoals in kwartaalschuld-uit-sec-10q.
- **Leases dubbel in EV en EBIT** onder US GAAP: een vraag over de methode, niet over deze bronregel.

## Reparatie

- **Oorzaak.** Zonder bekende leningtag nam `_sec_debt_total` nul aan voor langlopende leningen.
  De 10-Q-route liet bovendien de reden voor een ontbrekende SEC-schuld weg.
- **Wijziging.** Alleen in die nultak controleert de berekening nu positieve standen op de
  balansdatum in de balansvaluta. Ze herkent andere leningposten aan het einde van de us-gaap-tag
  en slaat de al getelde kortlopende posten over. Bij een treffer vervalt de SEC-schuld.
  De jaarmelding en de kwartaalopening noemen de tag. De bestaande bronvolgorde blijft gelden.
- **Bewijs.** In `test_kwartaal_uit_sec_10q.py` faalde de nieuwe proef vóór de wijziging op
  `NotesPayable`. Voor alle vijf voorbeelden telt nu EODHD met de tag in de melding.
  De uitgebreide leaseproef houdt de schuld gelijk bij positieve kredietruimte en nominale waarde.
  De 55 gerichte tests in dat bestand, `test_bruto_schuld.py` en `test_sec_feiten.py` slaagden.
  Een losse 10-K-proef met `NotesPayable` gaf de reden en geen SEC-schuld. Met daarnaast
  `LongTermDebt` 50 en leases 10 bleef de SEC-schuld 60.

### R1-F1 — Kredietlijnen in het meervoud

- **Oorzaak.** Het patroon herkende alleen `LineOfCredit`. Daardoor kon een positieve
  stand onder `LinesOfCreditCurrent` toch samengaan met nul voor leningen (regel 1).
- **Wijziging.** De gedeelde controle voor 10-K en 10-Q herkent nu ook `LinesOfCredit`,
  met en zonder `Current` of `Noncurrent`. De controle op opgenomen schuld blijft gelijk.
- **Bewijs.** De bestaande kwartaaltest faalde vóór de wijziging voor zowel
  `LinesOfCreditCurrent` als `LinesOfCreditNoncurrent`. Nu telt in beide gevallen EODHD
  met de tag in de melding. Bij een nulstand en positieve kredietruimte blijft de SEC-schuld
  gelijk aan de leases. Alle 21 tests in `test_kwartaal_uit_sec_10q.py` slaagden.
