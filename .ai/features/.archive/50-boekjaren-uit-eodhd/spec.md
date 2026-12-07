# Boekjaren en rekenvaluta uit EODHD als ESEF ontbreekt

**Doel** — Elk Europees of Amerikaans aandeel krijgt boekjaren en een rekenvaluta, ook zonder ESEF of met een
register dat achterloopt. Zonder boekjaar telt geen jaarcijfer en zonder rekenvaluta geen bedrag, dus is er geen
kwaliteits- of prijsoordeel. ESEF blijft leidend; EODHD vult alleen aan na het nieuwste ESEF-boekjaar, of overal
als ESEF ontbreekt. Dat geldt voor elk aandeel, ook een Amerikaans, tot SEC-XBRL er is (opdracht 13).

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en de
[codestandaard](../../../../.claude/rules/coding-standards.md). Bestaande mechanismen: `derive_fiscal_years` en
`_calculation` in `backend/src/aimm/evidence/api.py`; het lezen van een opgeslagen levering zoals `debt_parts` en
`calculation_currencies`; de EODHD-koppeling `_eodhd_links` (`completeness.py`); de normalisatie `_fundamentals`
met `NORMALIZATION_VERSION` en `Evidence.renormalize`. Eén afleiding van de boekjaren voor alle lezers; geen tweede
kalender, geen opgeslagen kalender, geen nieuw scherm. Specreview 293 review_1 en review_2 verwerkt, net als de review van run 346 (R1-F2 tot en met F4).

**Aanleiding.** [Breedteproef Europa](../../../../project/evaluaties/breedteproef-europa.md), bevinding 3: Air Liquide
heeft in filings.xbrl.org geen filing over 2025, dus is 2024 het laatste boekjaar. Een Zwitsers aandeel heeft geen
ESEF en dus geen boekjaren. EODHD heeft beide wel. Daarbij bleek dat EODHD de valuta per rij geeft, niet per sectie:
bij Diageo (DGE.LSE) zegt de sectie `USD`, maar staan de jaren tot en met 2022 in `GBP`. AIMM neemt nu de
sectievaluta en geeft die GBP-bedragen dus de verkeerde valuta.

## Resultaat

1. **Valuta per rij.** Een EODHD-waarde krijgt de `currency_symbol` van haar eigen rij. Een rij zonder valuta levert
   geen waarde. De normalisatieversie gaat omhoog. Het maken van een snapshot normaliseert een opgeslagen
   EODHD-levering onder een oudere versie eerst opnieuw, zonder request, zoals de import dat al doet
   (`Evidence.renormalize`). Zo telt in geen snapshot een waarde met de oude sectievaluta. Bij Diageo staat
   `totalRevenue` van 2022-06-30 daarna in GBP.
2. **Boekjaren uit EODHD.** Een EODHD-jaareinde is een sleutel van de jaarsectie waarvan de rij van de balans
   (`totalAssets`) en van de resultatenrekening (`netIncome`) in de opgeslagen levering een waarde en een valuta hebben.
   Zonder ESEF-boekjaar telt elk EODHD-jaareinde. Met ESEF telt een EODHD-jaareinde alleen als het meer dan 7 dagen
   na het einde van het nieuwste ESEF-boekjaar ligt. Het boekjaar eindigt op de sleutel en begint de dag na het vorige
   boekjaar; het oudste begint de dag na dezelfde datum een jaar eerder. Krijgt een EODHD-boekjaar zo hetzelfde label
   als het boekjaar ervoor, dan krijgt het het label van dat boekjaar plus één. Volgen bij Diageo op ESEF-boekjaar
   2024 (tot 30 juni 2024) twee EODHD-jaren, dan heten die 2025 en 2026. De bron van het boekjaar noemt EODHD en de jaarsleutel. EODHD-waarden koppelen via de bestaande koppeling; een EODHD-jaarwaarde zonder andere bron is
   `leidend` (esef-leidend-2).
3. **Rekenvaluta uit de bron van het nieuwste boekjaar.** Komt het nieuwste boekjaar tot en met de peildatum uit
   EODHD, dan is de rekenvaluta de ene valuta van die twee rijen; verschillen ze, dan is zij onbekend. De bron van de
   rekenvaluta is `EODHD`. Komt het nieuwste boekjaar uit ESEF, dan blijft de regel van nu.
4. **Besluiten en architectuur bijgewerkt.** In
   [canonical-validatie](../../../../project/aimm_canonical_validatie.md) noemen de tabelrij "Boekjaren", §Boekjaren en
   verslagperioden en de tabel van het besluit valuta EODHD als bron voor een boekjaar zonder ESEF, met de regel uit
   punt 2. Elke andere tekst die zegt dat boekjaren alleen uit ESEF komen (documentatie, docstrings, meldingen en de
   woordenlijst in `.claude/rules/ui.md`), noemt EODHD op dezelfde manier.
5. **Wat Erwin ziet.** Bij Air Liquide staat onder het snapshot "Rekenvaluta EUR · boekjaar 2025 · EODHD" en telt de
   omzet over 2025. Bij Nestlé, zonder ESEF, staat "Rekenvaluta CHF · boekjaar 2025 · EODHD" en tellen de jaarcijfers.
   De boekjarenregel van Bevestiging noemt de werkelijke bron: "uit EODHD" bij Nestlé, "uit ESEF en EODHD" bij Air
   Liquide ([design](design.md)). Verplichte begrippen die EODHD niet levert, zoals `resultaat_voor_belasting` of
   `leasebetalingen`, staan voor een EODHD-boekjaar open; ze komen via de bestaande route uit het jaarverslag of als
   analistinvoer.

## Meetbare acceptatie

- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- Per regel één normaal en één faalgeval, als rekenkerntest met een ingekorte EODHD-levering:
  - valuta per rij: rij `GBP` in een sectie `USD` geeft GBP; een rij zonder valuta geeft geen waarde;
  - boekjaar: zonder ESEF wordt een EODHD-jaareinde een boekjaar; met ESEF wordt een EODHD-jaareinde op of vóór het
    nieuwste ESEF-boekjaar het niet;
  - label: twee opeenvolgende EODHD-boekjaren na een ESEF-boekjaar met hetzelfde label krijgen elk het vorige label
    plus één; een EODHD-boekjaar met een eigen label houdt het;
  - snapshot: een opgeslagen EODHD-levering onder de vorige normalisatieversie met een GBP-rij in een USD-sectie geeft
    in een nieuw snapshot een GBP-waarde (integratietest);
  - rekenvaluta: gelijke rijvaluta geeft die valuta met bron EODHD; ongelijke geeft onbekend.

## Beoordeelbare acceptatie

Eén afleiding van de boekjaren en één regel voor de rekenvaluta, met de bron als enig verschil. De bijgewerkte
teksten uit punt 4 zeggen hetzelfde als de code; een lezer ziet bij `derive_fiscal_years` waarom ESEF voorgaat.

## Beschermde invarianten

- Een aandeel waarvan het nieuwste ESEF-boekjaar ook het nieuwste EODHD-jaar is, zoals Ahold, houdt dezelfde
  boekjaren, rekenvaluta en snapshotwaarden.
- Een ESEF-boekjaar houdt zijn bron. Een bruikbare ESEF-waarde houdt voorrang boven EODHD.
  Bij rekenvaluta uit ESEF geldt het bestaande valutabesluit: valt een ESEF-bedrag buiten de rekenvaluta,
  dan kan een EODHD-bedrag in de rekenvaluta meetellen volgens de bestaande bronregel.
  Bij rekenvaluta uit EODHD mag die nieuwe rekenvaluta geen aanwezig ESEF-bedrag door een EODHD-bedrag verdringen.
- Geen databasemigratie, geen wijziging aan de catalogus, geen nieuw scherm.
- ESEF-boekjaren houden hun label.

## Buiten deze opdracht

- De algemene correctie van het label van een boekjaar dat niet op 31 december eindigt (bevinding 6); dat gaat mee
  met SEC-XBRL. Deze opdracht voorkomt alleen een dubbel label (punt 2).
- Het einde van een EODHD-boekjaar is de kalenderdatum van EODHD; bij een boekjaar van 52 of 53 weken wijkt het
  hooguit 7 dagen af van de echte einddatum.
- EODHD-jaren vóór de ESEF-selectie van een aandeel met ESEF; een historische peildatum vóór de publicatie van een
  EODHD-jaar; een verkort of verlengd boekjaar zonder ESEF.
- SEC-XBRL als rapportagebron voor Amerikaanse aandelen (opdracht 13).

## Acceptatietest eigenaar

`sh scripts/verify-boekjaren-uit-eodhd-live.sh --acceptatie`
Het script maakt Air Liquide (ISIN FR0000120073, ESEF en EODHD) en Nestlé (NESN.SW, alleen EODHD). Het importeert
EODHD-fundamentals en bij Air Liquide de ESEF-filings tot en met boekjaar 2024, zodat de proef niet afhangt van een
latere filing over 2025. Per aandeel maakt het een snapshot op 2026-12-01. Het toetst bij Air Liquide rekenvaluta EUR,
boekjaar 2025, bron EODHD en `netto_omzet` 2025 = 26.940.200.000 EUR; bij Nestlé rekenvaluta CHF, boekjaar 2025,
bron EODHD en `netto_omzet` 2025 = 89.885.000.000 CHF. Beide getallen staan in de EODHD-jaarrij 2025-12-31
(`Income_Statement.yearly.totalRevenue`, opgehaald 7 december 2026); tolerantie 0,5%. Erwin opent in de
acceptatieomgeving **Nestlé → Snapshots** en ziet onder het snapshot "Rekenvaluta CHF · boekjaar 2025 · EODHD" en
de omzet over 2025 opgenomen; onder **Nestlé → Bevestiging** eindigt de boekjarenregel op "uit EODHD".
