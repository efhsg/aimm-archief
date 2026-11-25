# Doorloop fase 6 — MVP §8 en F6.1–F6.5 (opdracht 20)

25 november 2026, Claude Code (Claude Opus 5.5). Eén oordeel per criterium uit
[MVP §8](../aimm_mvp.md#8-oplevercriteria) (1–9, 11, 12) en per acceptatie-ID uit het
[plan van aanpak](../aimm_plan_van_aanpak.md#9-fase-6--beslissen-en-herbeoordelen).
Criteria 10, 13 en 14 staan in [Na de MVP](../aimm_na_mvp.md#oplevercriteria-uit-mvp-8).

**Acceptatie:** op 25 november door Erwin geaccepteerd, met de beperking hieronder.

**Oordeel:** alle criteria voldaan, criterium 3 met een beperking (F3.1). Het gat in
criterium 8 (liquiditeit ontbrak in het variant-effect) is hersteld met
[bugfix 20a](../../.ai/bugfix/.archive/variant-liquiditeit/report.md) (run 196, merge `ff4a31d`).
F6.2 is live aangetoond met Ahold: aanbeveling en Erwins eigen beslissing bij de besluitenrun.

**Getoetste versie:** `main` op `c79d7f9`; code gelijk aan merge `6fd3246` (bugfix 19a),
de stand van `aimm-dev`. Rekenversie 3, contractversie 3.0, migratie 0027. Gemeenschappelijk
bewijs: `check.sh` (met `lint-imports`) en de integratiesuite groen op de releaseversie van
run 195 ([runspoor](../../.ai/features/.archive/19-beslissen/implementation/report.md)).
Voor deze doorloop gedraaid: alleen `sh scripts/verify-backup.sh` (zie 12 en F6.5). De stand
op `aimm-dev` is niet gelezen; de lezende query werd door de omgeving geweigerd.

| Criterium | Bewijs | Oordeel |
|---|---|---|
| 1 Identiteit en bron | F3.4 en F3.5 ([doorloop fase 3](fase-3-doorloop.md)): elke openingswaarde verwijst naar het snapshot of draagt een bronreden; een snapshot van een andere onderneming of een bedrag waar een aantal hoort geeft geen run. Een ontbrekend gegeven geeft een status met reden (K/W bij Ahold), nooit nul. | **Voldaan.** Gegevenslijst tegen de methode (F3.6) na de MVP. |
| 2 Reproduceerbaarheid | `test_herhaal_en_rechten` (herhaal 0 verschillen, rij byte-gelijk); live `herhaal` op `e3260913` 0 verschillen (24 november); `verify-backup.sh` stap 12: run en variant na herstel gelijk en herhaalbaar. | **Voldaan** |
| 3 Financiële aansluiting | `test_a12_voorbeeld_1_jaarbrug`, `test_capaciteit_telt_vrije_cash_eenmaal`, `test_sbc_budget_en_compensatie_naast_externe_emissie`, `test_a12_damodaran_fcfe` (run 178, A.12 en A.13). | **Voldaan met beperking:** de inhoud van methode en Ahold-dossier is niet door een mens beoordeeld (F3.1, niet geverifieerd). |
| 4 Horizon | `test_a12_voorbeeld_3_horizon_en_invarianten`: H=3 laat jaren en V0 gelijk; P[H] wordt herberekend. | **Voldaan** |
| 5 Prijsgevoeligheid | Dezelfde test met P0=30: jaren en V0 gelijk; controles `prijsinvariantie` voor V0, P[H], jaarbrug en liquiditeit. | **Voldaan** |
| 6 Financierbaarheid | `test_a12_voorbeeld_5_liquiditeit`, `test_financieringstekort_na_h_blokkeert_ook_bij_gewicht_nul`, `test_tekort_op_opening_blijft_blokkeren_na_herstel`: een tekort blokkeert K met reden. Scherm en `toon` tonen geen tussentijdse liquiditeit en presenteren die dus ook niet als bewezen. | **Voldaan** |
| 7 Besluitvorming | Normen (q) staan in het aannamebestand vóór de run; `toon` geeft maten en koopgrens, geen koopadvies (F3.4). Een KOPEN-advies faalt bij "q niet gehaald" of een geblokkeerde K(q) (`test_advies_en_beslissing_per_run`, run 195). Gefaseerd kopen bestaat niet in het MVP. | **Voldaan** |
| 8 Herleidbaarheid | Variant als aparte run met pad, oud, nieuw en reden (F3.3). Het variant-effect op scherm, API en `toon` toont IRR, K(q), V0 en P[H] met oud, nieuw en verschil (run 192), en sinds bugfix 20a per scenario de kleinste liquiditeitsruimte met toetsmoment en soort (run 196, gericht getest; op 25 november gereleased, `artifacts/release-20261125T132537Z.log`). | **Voldaan** (na bugfix 20a). |
| 9 Geheugen | Runs zijn onveranderlijk (`UPDATE`/`DELETE` geweigerd); aanbeveling en beslissing apart, alleen toevoegen, gekoppeld aan één run (`test_advies_en_beslissing_per_run`, `test_verwijderen_overlapt_met_advies`, run 195). "Latere uitkomst" is forecastevaluatie, na de MVP. | **Voldaan** |
| 11 Rapportage | Run 192: API en scherm exact gelijk aan `toon` voor K(q), IRR, stressverlies, V0, P[H], verkoop op H en K_s; `toon` byte-gelijk geëist in run 192 en 195. Scherm en CLI benoemen economische waarde (V0), koopgrens (K(q)) en verkoopwaarde (verkoop op H) apart. | **Voldaan** |
| 12 Architectuur en herstel | `lint-imports` in `check.sh` (groen, run 195). `sh scripts/verify-backup.sh` op `c79d7f9`: exit 0, "ALLE CONTROLES GESLAAGD" (`artifacts/verify-backup-20261125T122254Z.log`). | **Voldaan** |

| ID | Bewijs | Oordeel |
|---|---|---|
| F6.1 | Run 192, review 4 PASS, release `d334488`; bugfix 18a (run 193). Lusproef ONVOLLEDIG; Erwin accepteerde na eigen schermcontrole. | **Voldaan** |
| F6.2 | Run 195, review 2 PASS, release `1585034`: advies en beslissing apart, beslissing mag afwijken en verwijst naar de getoonde adviesversie; herbeoordeling als variant met "herbeoordeling van nr. X". Live op `aimm-dev`, 25 november: de agent legde bij besluitenrun `e3260913` aanbeveling `da0c1d0c` vast (VERKOPEN, beslisregel MVP A.10; CLI exit 0); Erwin legde daarna in tabblad Analyse zijn eigen beslissing vast (melding Erwin; niet door de agent gelezen). | **Voldaan** |
| F6.4 | Deze doorloop. | **Voldaan**, met de beperkingen hierboven zichtbaar. |
| F6.5 | `verify-backup.sh` (zie 12): na verwijdering en herstel komen advies, beslissing en koppeling identiek terug via de analyseroute (stap 12, regel 1185 van het log); een dump met een andere schemaversie wordt vóór wijziging geweigerd. | **Voldaan.** Getoetst via de API die het scherm leest, niet op het scherm zelf. |

## Beperkingen bij acceptatie

- **F3.1:** de menselijke beoordeling van methode en Ahold-dossier blijft open
  ([Na de MVP](../aimm_na_mvp.md)); de inhoud blijft niet geverifieerd.
- De achtergebleven wegwerpprojecten `aimm-verify-20261124t182107z-407b2d` en
  `aimm-verify-20261125t012324z-37d4d5` zijn op 25 november opgeruimd met
  `sh scripts/verify-cleanup.sh --apply` (`artifacts/verify-cleanup-20261125T134843Z.log`),
  `aimm-analyse-192-test` met de hand (container, volume en netwerk).
