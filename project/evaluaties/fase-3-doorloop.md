# Doorloop fase 3 — F3.1–F3.6

24 november 2026, Claude Code (Claude Opus 5.5). Eén oordeel per criterium uit het
[plan van aanpak](../aimm_plan_van_aanpak.md#6-fase-3--eerste-financiële-analyse).

**Oordeel:** vier criteria voldaan, F3.1 voldaan met een beperking, F3.6 deels. Er is geen
bouw nodig om fase 3 af te sluiten; beide gaten liggen buiten het MVP of bij een mens.

**Getoetste versie:** `main` op `20e4667`. De code is sinds merge `9808834` (run 186)
ongewijzigd; daarna volgden alleen `*.md`-commits. Rekenversie 3, contractversie 3.0.
Gemeenschappelijk bewijs op die code: `sh scripts/check.sh` en de integratiesuite
(`docker compose run --build --rm test`, met `test_analytics.py` en
`test_runopslag_integration.py`) groen op inhoud `94a3471c4799`
([runspoor run 186](../../.ai/features/.archive/backup-herstelbaar/implementation/report.md)).
Voor deze doorloop zijn geen tests of verify-scripts gedraaid; het live-bewijs van vandaag zijn
de Ahold-runs op `aimm-dev`
([vastlegging](beoordeling-methode-ahold.md#analyse-met-de-besluiten-op-24-november-2026)).

| ID | Bewijs | Oordeel |
|---|---|---|
| F3.1 | Methode en acceptatiegevallen in [bijlage A](../aimm_mvp.md#statustabel), met per regel status en bron; Damodaran leidend ([opdracht 5](../../.ai/features/.archive/05-financieel-contract/spec.md), run 177, AKKOORD). LLM-beoordeling van methode en Ahold-dossier met materialiteit per bevinding ([evaluatie](beoordeling-methode-ahold.md#bevindingen)); BMA-01 tot en met -07 besloten door Erwin en op 24 november verwerkt met run-ID; BMA-08 tot en met -12 niet materieel. De open reviewbevinding van run 180 (bètavergelijking zonder kas, schuld en leases) vervalt: de centrale bèta is nu de herleverde sectorbèta, de regressie alleen kruistoets (BMA-01). | **Voldaan met beperking.** De [menselijke beoordeling](../opdrachten/beoordeling-methode-ahold.md) ontbreekt; het inhoudelijke deel blijft **niet geverifieerd**. |
| F3.2 | [Rekenkern](../../.ai/features/.archive/06-rekenkern/implementation/report.md#verwacht-en-berekend) (run 178, AKKOORD): A.12-voorbeelden 1–5 en het Damodaran-werkblad `fcfest.xls` met verwacht, berekend en tolerantie (A.13). Grenssituaties: buffer- en financieringstekort blokkeren K, ook bij gewicht nul; ongeldige eindfase; omgekeerde toets aan de intervalgrens. Opdracht 8 en 9 voegden handberekende multiples, P/FCFE en stressverlies toe (`test_historische_multiples`, `test_vaste_p_fcfe`, `test_stresspad_met_nulgewicht`). | **Voldaan** |
| F3.3 | [Runopslag](../../.ai/features/.archive/07-runopslag/spec.md#meetbare-acceptatie) (run 179, AKKOORD; bugfix methodereden `afbd1ba`): `test_herhaal_en_rechten` (herhaal 0 verschillen, rij byte-gelijk, `UPDATE`/`DELETE` geweigerd) en `test_varianten_en_identiteit`. Live op 24 november: `herhaal` op de besluitenrun `e3260913` gaf 0 verschillen; de ouderrun gaf op een nieuw snapshot exact de waarden van opdracht 8; elke variant toont pad, oud, nieuw en reden. | **Voldaan** |
| F3.4 | [Ahold-keten](../../.ai/features/.archive/08-ahold-keten/implementation/report.md#uitgevoerde-controles) (run 180): live-proef exit 0; elke openingswaarde verwijst naar het snapshot of draagt een bronreden. Onvolledig: een ontbrekende verwijzing geeft exit 1 en geen run. Tegenstrijdig: een snapshot van een andere onderneming of een bedrag waar een aantal hoort geeft geen run (`test_snapshotkeuze_en_ontbrekende_verwijzingen`). Een onbruikbare multiple geeft een status met reden, nooit nul (opdracht 9). `toon` geeft maten en koopgrens, geen koopadvies. | **Voldaan.** De acceptatieproef van run 180 staat op ONVOLLEDIG zonder reden in het runspoor; Erwin accepteerde de release. |
| F3.5 | Run 180: met dichte leverancierstoegang slaagden run, `toon`, `herhaal` en variant, met 7 imports en 7 leveringen vooraf en achteraf. `test_snapshotkeuze_en_ontbrekende_verwijzingen` faalt bij elke netwerkverbinding buiten PostgreSQL. Een gecorrigeerde koerslevering verandert `toon` van een bestaande run niet (`verify-f2.6.sh`). Ouderdom zichtbaar: `toon` toont peildatum en koersdatum van P0; op 24 november liet run `6b9adc2e` zo een verouderde koers zien (koersdatum 19 november bij peildatum 20 november). Zeven analyses en scenario's op één snapshot (`fd7afd8b`). | **Voldaan** |
| F3.6 | Handmatige correctie: in `test_snapshotkeuze_en_ontbrekende_verwijzingen` gebruikt een variant na een nieuwe keuze en een nieuw snapshot de gekozen waarde; ouderrun en oud snapshot blijven gelijk. Een ontbrekend gegeven blokkeert alleen de afhankelijke berekening: een lacune in een niet-gebruikt begrip blokkeert niet (run 179), en bij Ahold blijft K/W onbeschikbaar (WPA underlying ontbreekt) terwijl EV/EBITDA rekent. De bevestiging van de gegevenslijst tegen de methode is verschoven naar opdracht 10, sinds 22 november [na de MVP](../aimm_na_mvp.md#opdrachten-uit-de-todo). | **Deels.** Gegevenslijst geparkeerd. |

## Beperkingen bij acceptatie

- **F3.1:** zonder menselijke beoordeling blijft de inhoud niet geverifieerd; F6.4 houdt dit
  zichtbaar.
- **F3.6:** de bevestiging van de gegevenslijst volgt met opdracht 10, na de MVP.
- **Ahold-analyse:** de acceptatie door Erwin van de [vastlegging](beoordeling-methode-ahold.md#analyse-met-de-besluiten-op-24-november-2026)
  staat open.
