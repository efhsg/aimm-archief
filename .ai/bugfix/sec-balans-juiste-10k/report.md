# SEC-balansposten uit de juiste 10-K

**Status:** open
**Doel:** de SEC-aanvulling vult per boekjaar de verplichte posten die EODHD mist, zodat elk Amerikaans aandeel
zonder handwerk de analysestap haalt (opdracht 51). Een balanspost hoort uit een 10-K te komen die die balans bevat.
Nu komt zij uit een latere 10-K zonder die balans. Gezien bij Fiserv: minderheidsbelangen ontbreken voor 2021–2023,
terwijl de SEC ze heeft. Daardoor heeft de EV/EBITDA-band maar twee jaren. Voorraden en kortlopende beleggingen van
2022 en 2023 zijn "bewezen 0" op grond van de 10-K over 2025, die geen balans van 2022 of 2023 bevat.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes); KISS en YAGNI. Eén selectieregel in
`sec_financials` (`backend/src/aimm/evidence/normalization.py`). Geen nieuwe bron, geen nieuw begrip, geen nieuw
scherm. Geldt voor elk aandeel met SEC-feiten.
**Vastgelegd:** 8 december 2026, na de Apple- en Fiserv-proef (besluit Erwin: "Beide").

## Symptoom

Bevestigingsoverzicht van Fiserv:
- `minderheidsbelangen` 2021–2023 staat op "ontbrekend";
- `voorraden` en `kortlopende_beleggingen` 2022 en 2023 hebben bronpad "10-K 0000798354-26-000009 · geen … op
  balansdatum". Dat is de 10-K over 2025.

## Oorzaak

`_sec_filing` kiest de nieuwste 10-K met een jaarfeit rond het boekjaareinde. Een 10-K bevat balansen van twee
jaren, maar stromen over drie jaren en een mutatieoverzicht van het eigen vermogen met standen tot vier jaar terug
(beginsaldo van `StockholdersEquity`). Voor boekjaar X wint dus een 10-K van X+2 of later, zonder balans van X: bij
Fiserv 2022 de 10-K over 2025, via het beginsaldo op 2022-12-31. `sec_financials` vindt in die 10-K geen balanspost.
De nulregel (`_SEC_ZEROS`) ziet geen tag op balansdatum en neemt 0 op.

## Gewenst gedrag

1. **Standen uit een 10-K met die balans.** Voor een stand kiest `sec_financials` de nieuwste 10-K waarvan de eigen
   balansdatum (het laatste `end` van haar standfeiten) hooguit één boekjaar na de balansdatum ligt en die een
   standfeit op de balansdatum heeft: de 10-K over X of X+1. De datummarge is die van `_SEC_END_DAYS`. De nulregel
   voor standen kijkt naar dezelfde 10-K. Is er geen zo'n 10-K, dan neemt AIMM voor die stand niets op, ook geen 0.
2. **Stromen blijven zoals ze zijn:** de nieuwste 10-K met een jaarfeit rond het einde, dus de laatste presentatie.
3. Het bronpad noemt de 10-K waaruit de stand komt.
4. **Wat Erwin daarna ziet:** na de release toont het bevestigingsoverzicht van Fiserv minderheidsbelangen voor
   2021–2023 met een SEC-bronpad. Voorraden en kortlopende beleggingen noemen de 10-K van dat jaar of het jaar erna.
   In een nieuwe eerste analyse telt de EV/EBITDA-band meer dan twee jaren.

## Acceptatie

- Eén test in `backend/tests/test_sec_feiten.py`, naast `test_ongemapt_bewijs_van_aanwezigheid_blokkeert_een_nul`:
  - normaal geval: boekjaar 2023. De 10-K over 2024 heeft `MinorityInterest` op 31 december 2023. De 10-K over
    2025 heeft een stroom over 2023 en een `StockholdersEquity`-stand op 31 december 2023. Minderheidsbelangen komen
    uit de 10-K over 2024;
  - faalgeval: met alleen de 10-K over 2025 komt er geen nul voor voorraden.
- `sh scripts/verify-sec-feiten-live.sh --acceptatie` controleert daarnaast in het bevestigingsoverzicht van Fiserv
  minderheidsbelangen op 2023-12-31: gelijk aan `us-gaap:MinorityInterest` op 2023-12-31 in 10-K 0000798354-25-000047
  (SEC companyfacts, tolerantie 0), met die 10-K in het bronpad. De bestaande controles voor 2025 blijven.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Resultaat vóór belasting en andere stromen komen uit dezelfde 10-K als nu.
- Leaseafleiding uit het plan van de vorige 10-K blijft zoals zij is.
- Een EODHD- of ESEF-waarde gaat nog steeds voor; SEC vult alleen aan.
- Bestaande snapshots en analyses veranderen niet.

## Buiten deze opdracht

- De aandelenstand bij een gebroken boekjaar (eigen bugfix `aandelenstand-gebroken-boekjaar`).
- De live-proef SEC en haar filter op `ontbreekt` (todo, trigger: de volgende wijziging aan dat script).
- De trage marktimport van Fiserv (17,4 min) en de 503 van het register (waarnemingen in de todo).

## Reparatie

- Een oud beginsaldo van `StockholdersEquity` liet een 10-K zonder de gevraagde balans winnen. De nulregel gebruikte vervolgens de tags uit diezelfde 10-K.
- `sec_financials` selecteert voor balansposten en hun nulwaarden de nieuwste 10-K met een stand binnen `_SEC_END_DAYS` van de doeldatum en een eigen balansdatum hooguit één boekjaar plus die marge later. Zonder zo'n 10-K vervalt de balansaanvulling. Het bronpad vermeldt de geselecteerde 10-K. Stroomfeiten en leaseafleiding volgen hun bestaande selectie.
- `test_standen_komen_uit_een_10k_met_de_balans` legt voor 2023 vast dat minderheidsbelangen en de voorraadnul uit de 10-K over 2024 komen, dat het resultaat vóór belasting uit de 10-K over 2025 komt en dat die laatste 10-K alleen geen voorraadnul oplevert.
- De live-proef controleert in het bevestigingsoverzicht van Fiserv het SEC-bedrag van 651.000.000 USD op 31 december 2023, met bronpad `10-K 0000798354-25-000047 · us-gaap:MinorityInterest · 2023-12-31`.
