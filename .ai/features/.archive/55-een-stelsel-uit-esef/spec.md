# Eén stelsel uit ESEF

**Doel** — Capex en nettowinst van een ESEF-aandeel komen uit hetzelfde IFRS-verslag als de EBIT. Bij ASML telt capex
2025 nu alleen materiële vaste activa (1.573,6 mln) terwijl IFRS de ontwikkeling activeert (`PurchaseOfIntangibleAssets…`
1.136,8 mln): de gerealiseerde FCF is €12,05 in plaats van €10,91 mrd. ASML gebruikt de gemapte nettowinsttag niet,
waardoor €9.609,4 mln uit EODHD (US GAAP) telt. IFRS geeft €10.213,0 mln. Een analyse op een nieuw snapshot gebruikt
de getelde IFRS-waarden voor de kasbrug en de nettowinst ook voor de historische K/W.
[Controle ASML, H2 en M1](../../../../artifacts/controle/ASML-2026-12-08/verslag.md) (lokaal).

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en de
[codestandaard](../../../../.claude/rules/coding-standards.md). De codewijziging blijft bij de mappingtabel `IFRS_ESEF` in
`evidence/normalization.py` en de normalisatieversie. Gebruik de bestaande combinaties (`som`, `aftrek`, eerste regel die
een waarneming geeft). De bestaande [ESEF-bronregel](../../../../project/aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur)
blijft gelden. Geen nieuwe bronregel, poort of begrip.

## Resultaat

1. **Capex.** `capex_totaal` is eerst de som van `PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities`
   en `PurchaseOfIntangibleAssetsClassifiedAsInvestingActivities`; zonder immateriële tag telt de huidige regel
   (alleen materieel). Zo blijft Ahold, dat beide in de eerste tag rapporteert, gelijk.
2. **Nettowinst.** Na `ProfitLossAttributableToOwnersOfParent` telt `ProfitLoss` min
   `ProfitLossAttributableToNoncontrollingInterests` (`aftrek`); zonder die tag is het minderheidsaandeel nul, zoals
   bij netto inkoop (ESEF tagt elk getal van de primaire overzichten).
3. **Versie.** Verhoog `REPORT_NORMALIZATION_VERSION` één stap, zodat de eerstvolgende geslaagde ESEF-herimport de nieuwe
   mapping toepast.
4. **Wat Erwin ziet.** Na een ESEF-import bij ASML staan in **Bevestiging** voor 2025 capex 2.710,4 mln en nettowinst
   10.213,0 mln uit ESEF.

## Meetbare acceptatie

- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- In `test_esef_normalization.py`, per regel één normaal en één faalgeval:
  - capex: met beide tags de som; zonder immateriële tag alleen materieel;
  - nettowinst: zonder toerekeningstag `ProfitLoss` min het minderheidsaandeel, ook zonder minderheidstag;
    met `ProfitLossAttributableToOwnersOfParent` telt die.

## Beoordeelbare acceptatie

Twee mappingregels en een versiestap. Elke regel noemt in commentaar waarom ze er staat (IFRS-activering, geen toerekening).

## Beschermde invarianten

- Ahold houdt capex 2025 2.564 mln en nettowinst 2.264 mln; afschrijvingen blijven ongemapt. Een filing die de
  bestaande tags gebruikt, houdt haar waarde. EODHD- en SEC-normalisatie veranderen niet. Bestaande snapshots en runs
  veranderen niet.

## Buiten deze opdracht

- US GAAP: onderzoek komt direct ten laste van het resultaat; geactiveerde software bij EODHD-capex pas na een controle
  die het verschil toont. Afschrijvingen van Ahold (bestaand todo-item). Herberekenen van bestaande analyses.
- Open punten zijn lokale hernormalisatie zonder leveranciersaanroep, de terugval op afschrijvingen uit het
  ESEF-kasstroomoverzicht en de IFRS-correctie van EV/EBITDA voor ASML.

## Acceptatietest eigenaar

`sh scripts/verify-een-stelsel-uit-esef-live.sh --acceptatie`
Het script maakt ASML (ESEF 724500Y6DUVHQD6OXN27) en Ahold (ESEF 724500C9GNBV20UYRX36), importeert alleen ESEF-filings
23718 en 23719 (gratis, geen EODHD of model) en controleert per begrip de getelde waarde uit ESEF, tolerantie 0.
Vindplaats: de xBRL-JSON van de filing op filings.xbrl.org. ASML 2025 heeft `capex_totaal` 2.710.400.000 (1.573.600.000 +
1.136.800.000) en `nettowinst_gewone_aandeelhouders` 10.213.000.000. Voor 2024 zijn die waarden 3.205.600.000 en
8.349.000.000. Ahold 2025: `capex_totaal` 2.564.000.000 en `nettowinst_gewone_aandeelhouders` 2.264.000.000,
`afschrijvingen_amortisatie` niet uit ESEF. Erwin opent in de acceptatieomgeving **ASML → Bevestiging** en ziet beide
ASML-waarden van 2025 met bron ESEF.
