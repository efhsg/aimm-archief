# Variant-effect toont geen liquiditeit

**Status:** open
**Vastgelegd:** 25 november 2026 (besluit Erwin na de [doorloop fase 6](../../../project/evaluaties/fase-6-doorloop.md), criterium 8)
**Herkomst:** opdracht 20; MVP §8.8 eist dat de gebruiker bij een variant "het effect op
waarde, rendement en liquiditeit" kan bekijken.
**Git-basis bij onderzoek:** `c79d7f9d6f473e5b51767488038789e35cb51554`
**Spec:** [analysescherm](../../features/.archive/18-analysescherm/spec.md), Resultaat 1 en 4
(projectie en weergave van het variant-effect); [MVP §8](../../../project/aimm_mvp.md#8-oplevercriteria), criterium 8;
[MVP A.6](../../../project/aimm_mvp.md#a6-liquiditeit-convenanten-en-blokkerende-uitkomsten).

## Symptoom

Een variant die alleen de liquiditeit verandert, bijvoorbeeld een hoger bufferpad of een
lagere kaspositie zonder tekort, toont in "Effect van de variant" (scherm, API en `toon`)
geen verschil. Het effect noemt alleen gewogen IRR, gewogen K(q) en per scenario V0 en P[H].
Een liquiditeitsverandering is alleen zichtbaar als ze K(q) blokkeert, via de reden.

## Oorzaak

`_variant_effect` in `backend/src/aimm/application/analysis_read.py` (regel 194) vergelijkt
alleen `gewogen.irr`, `gewogen.koopgrens` en per scenario `waardering.v0` en `waardering.p_h`.
Het liquiditeitspad staat wel in de opgeslagen uitvoer van elke run: per scenario
`liquiditeit`, met per toetsmoment `jaar`, `cash`, `buffer`, `ruimte`, `soort` en `tekort`
(`Liquiditeit` in `analytics/contracts.py`). Scherm en `toon` lezen hetzelfde effect, dus
beide missen het.

## Gewenst gedrag

- De **kleinste liquiditeitsruimte** per scenario is de laagste opgeslagen `ruimte`
  (cash min buffer) op de opening en alle jaarultimo’s tot en met prognosejaar N, ook na H.
  Het scherm benoemt dit bereik en toont het bestaande label “tussentijdse liquiditeit
  niet vastgesteld”. De eenheid is `bedrag`. Het scherm vermeldt dat het om een
  totaalbedrag in de eenheid van het aannamebestand gaat.
- Toon voor ouder en variant het bedrag en het toetsmoment (“Opening” of “Jaar 1”, enz.).
  Neem de opgeslagen `soort` van dat moment over en benoem elk buffertekort of
  financieringstekort bij de betreffende zijde. Delen meerdere momenten het minimum, kies
  dan eerst een moment met financieringstekort als dat ertussen zit. Kies bij gelijke
  soort het vroegste moment.
- Het verschil is nieuw min oud. Vat de scenariomaat alleen samen onder “Ongewijzigd,
  verschil 0” als bedrag, soort én toetsmoment gelijk zijn. Bij een andere soort of een
  verschoven minimum blijven beide zijden zichtbaar, ook bij verschil 0.
- De wijziging blijft in de leeslaag en de weergave. `_variant_effect` leest de
  opgeslagen uitvoer, ook voor oudere runs. API, scherm en `toon` gebruiken diezelfde
  vergelijking.

## Acceptatie

Breid `test_analyses_per_effect` of `test_varianten_en_identiteit` in
`backend/tests/test_runopslag_integration.py` uit. Maak de ouderrun met de
[bestaande fixture](../../../backend/tests/fixtures/analytics-aannamebestand.json),
openingscash 25 en alle buffers 0. Vergelijk de volgende varianten elk met diezelfde
ouder. API-detail en `toon` leveren per zijde hetzelfde bedrag, dezelfde soort en
hetzelfde toetsmoment, plus het exacte verschil.

| Enige wijziging in Basis | Kleinste ruimte oud → nieuw | Verschil | Gewogen K(q) |
|---|---|---|---|
| Openingsbuffer van 0 naar 5 | 25 → 20, beide op de opening en toereikend | −5 | Bruikbaar in beide runs |
| Openingsbuffer van 0 naar 30 | 25 → −5, beide op de opening, nieuw met buffertekort 5 | −30 | Geblokkeerd in de variant, met de bestaande reden voor het buffertekort van Basis op de opening |

- Beide varianten markeren de liquiditeitsmaat van de drie overige scenario’s als ongewijzigd.
- Controleer ook een overgang bij gelijk minimum. Cash 5 bij buffer 10 en cash −5 bij
  buffer 0 geven beide ruimte −5. De rij toont oud “buffertekort”, nieuw
  “financieringstekort” en verschil 0. Komen beide standen binnen één run als gedeeld
  minimum voor, dan vermeldt die zijde het toetsmoment met financieringstekort.
- `sh scripts/check.sh` slaagt, met de frontendtypen uit OpenAPI.
- Erwin ziet in tabblad Analyse bij de buffervariant voor Basis beide bedragen,
  toetsmomenten en het verschil. Hij herkent de eenheid, het bereik van de jaarlijkse toets
  en bij de variant met openingsbuffer 30 het buffertekort.
