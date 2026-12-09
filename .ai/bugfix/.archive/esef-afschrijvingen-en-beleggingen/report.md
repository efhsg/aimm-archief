# ESEF: geen stille stelselmenging bij afschrijvingen en zuivere kortlopende beleggingen

**Status:** vervallen (review 9 december 2026). Niet bouwen:
- AF-15: de enige ESEF-tag voor afschrijvingen (`AdjustmentsForDepreciationAndAmortisationExpense`) bevat ook financieringsamortisatie ([Controle ASML M1](../../../../artifacts/controle/ASML-2026-12-08/verslag.md), correctie na run 387). De run noemt het stelselmengsel al als lacune; de structurele fix is de documentroute voor afschrijvingen (bestaand todo-item). Een extra melding die om handmatige bevestiging vraagt, voegt niets toe.
- AF-16: EODHD `shortTermInvestments` voor Ahold 2025 is ook €384 mln (`artifacts/eodhd-validatie/raw/fundamentals-AD.AS.json`); zonder de ESEF-mapping telt dus hetzelfde bedrag. De €100 mln staat alleen in Aholds toelichting, niet als ESEF-getal. Het verschil (€284 mln) is grofweg een half procent van Aholds EV: kosten boven baten.
**Methode met bron:** Componenten van EBITDA (`EBIT` en `D&A`) moeten uit hetzelfde verslaggevingsstelsel komen zonder stille vermenging van IFRS en US GAAP, en alleen direct verhandelbare, kasachtige kortlopende beleggingen horen in mindering op de ondernemingswaarde (`.claude/rules/workflow.md:41-42`; McKinsey *Valuation*, H. 9 en 16; CFA Institute, *Financial Reporting Standards*).
**Doel:** Bij ESEF-aandelen worden geen US-GAAP-afschrijvingen uit EODHD meer stil naast IFRS-EBIT gezet zonder zichtbare stelselwaarschuwing, en `kortlopende_beleggingen` uit ESEF telt alleen kasachtige beleggingen/deposito's in plaats van alle overige vlottende financiële activa. ASML en Ahold Delhaize zijn proefgevallen.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes) en [codestandaard](../../../../.claude/rules/coding-standards.md); bestaande mechanismen hergebruiken (`IFRS_ESEF` en `REPORT_NORMALIZATION_VERSION` in `evidence/normalization.py`, `_confirmation` en `beslissende_lacunes` / snapshot-notices in `evidence/completeness.py`); geen nieuwe poort die een aandeel blokkeert; geen UI-wijziging.
**Vastgelegd:** 9 december 2026, uit [Audit fundament (AF-15, AF-16)](../../../../artifacts/audit-fundament/2026-12-09/verslag.md), [Controle ASML (M1)](../../../../artifacts/controle/ASML-2026-12-08/verslag.md) en [Controle Ahold (L2)](../../../../artifacts/controle/AD-2026-12-08/verslag.md).

## Symptoom

1. **Stille stelselmenging op `afschrijvingen_amortisatie` (AF-15).** Bij ASML levert ESEF IFRS-EBIT (`€12.054,0 mln`), maar tagt de filing geen zuivere operationele afschrijvingen op de resultatenrekening. `completeness.py:777-787` maakt dan EODHD `depreciationAndAmortization` (`€1.025,9 mln`, US GAAP) automatisch `leidend` zonder melding, zodat EBITDA, EV/EBITDA en `afschrijvingsratio` stil IFRS en US GAAP mengen.
2. **Te ruime ESEF-mapping voor `kortlopende_beleggingen` (AF-16).** `IFRS_ESEF` (`normalization.py:1140`) mapt `ifrs-full:OtherCurrentFinancialAssets` rechtstreeks op `kortlopende_beleggingen`. Bij Ahold 2025 is die post `€384 mln` (inclusief vorderingen, herverzekering en derivaten), terwijl Aholds eigen nettoschuldtabel maar `€100 mln` als kasachtige deposito's en schuldinstrumenten telt (`€284 mln` te lage EV).

## Oorzaak

1. `completeness.py:777-787` controleert niet of een zelfstandig `leidend` EODHD-jaarcijfer naast ESEF-jaarcijfers uit hetzelfde boekjaar staat wanneer ESEF voor andere kernposten (zoals `bedrijfsresultaat_ifrs`) wél een afwijkende EODHD-waarde (ander stelsel) toont.
2. `evidence/normalization.py:1140` gebruikt de verzameltag `ifrs-full:OtherCurrentFinancialAssets` in plaats van specifieke kasachtige deposito-/beleggingstags (`ifrs-full:ShorttermDepositsNotClassifiedAsCashEquivalents`, `ifrs-full:CurrentFinancialAssetsAtFairValueThroughProfitOrLoss`).

## Gewenst gedrag

1. **Stelselwaarschuwing bij EODHD-D&A naast ESEF-stelselverschil (AF-15).** Wanneer in een ESEF-boekjaar `bedrijfsresultaat_ifrs` of `nettowinst_gewone_aandeelhouders` uit ESEF meer dan 0,5% afwijkt van de EODHD-waarde voor datzelfde boekjaar (signaal van een ander verslaggevingsstelsel bij EODHD, zoals US GAAP bij ASML), en `afschrijvingen_amortisatie` in dat jaar alleen uit EODHD komt (zonder ESEF- of documentwaarde), dan krijgt die combinatie een zichtbare `notice` (`"EODHD-afschrijvingen mogelijk ander verslaggevingsstelsel dan ESEF-EBIT; bevestig operationele IFRS-afschrijvingen uit het jaarverslag"`). De analyse blokkeert niet (`CLAUDE.md:16-17`), maar neemt de melding over als voorbehoud in het snapshot/analyse zolang geen documentwaarde uit de toelichting is bevestigd.
2. **Zuivere ESEF-mapping voor `kortlopende_beleggingen` (AF-16).** Vervang `ifrs-full:OtherCurrentFinancialAssets` in `IFRS_ESEF` (`normalization.py:1140`) door `ifrs-full:ShorttermDepositsNotClassifiedAsCashEquivalents` (zoals bij ASML 2025: `€405,9 mln`), met als volgende regel `ifrs-full:CurrentInvestments` indien aanwezig; `OtherCurrentFinancialAssets` vervalt als automatische mapping omdat het vorderingen en derivaten omvat. Verhoog `REPORT_NORMALIZATION_VERSION` één stap.

## Acceptatie

- In `backend/tests/test_esef_normalization.py` en `backend/tests/test_esef_leidend.py`, per regel één normaal en één faalgeval:
  - `kortlopende_beleggingen`: `ifrs-full:ShorttermDepositsNotClassifiedAsCashEquivalents` (ASML €405,9 mln) wordt gemapt; een filing met alleen `ifrs-full:OtherCurrentFinancialAssets` (Ahold €384 mln) levert geen automatische ESEF-beleggingswaarde op;
  - stelselwaarschuwing: bij een ESEF-boekjaar waar ESEF-nettowinst meer dan 0,5% afwijkt van EODHD en `afschrijvingen_amortisatie` alleen uit EODHD komt, staat de stelsel-`notice` op de combinatie; bij een boekjaar waar ESEF en EODHD op winst en EBIT binnen 0,5% overeenkomen (of waar een documentwaarde voor D&A aanwezig is) ontbreekt de melding.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-een-stelsel-uit-esef-live.sh --acceptatie` uitbreiden met controle dat ASML `kortlopende_beleggingen` 2025 `405.900.000` uit ESEF behoudt en Ahold 2025 geen `384.000.000` uit `OtherCurrentFinancialAssets` meer mapt.

## Beschermde invarianten

- Bestaande snapshots en runs blijven ongewijzigd; Ahold behoudt zijn overige ESEF-waarden (omzet, EBIT, capex, nettowinst). De analyse blokkeert nooit door de stelselwaarschuwing.

## Buiten deze opdracht

- Automatisch uitlezen van operationele IFRS-afschrijvingen uit jaarverslagtoelichtingen via de documentroute (bestaand todo-item in `project/aimm_todo.md:259`).
