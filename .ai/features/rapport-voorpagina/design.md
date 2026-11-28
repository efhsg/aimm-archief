# Design voorpagina

**Ontwerp:** het canvas ‘AIMM rapport p. 1’, artboard ‘Voorstel p. 1 (run 14)’
(https://claude.ai/artifact/RN8edL54PXP3zLpzvfNMeN).
- Bij een verschil met het canvas wint dit bestand; de [spec](spec.md) wint van beide.
- Het canvas heeft nog geen duidingsregel (#6b). De plaatsen hieronder zijn daarvoor 36 eenheden omlaag geschoven.
- De cijfers komen van Ahold-run 14 (`811126ba`) en zijn alleen voorbeelden.

## Raster en stijl

- **Pagina:** 900 × 1273 pagina-eenheden. De renderer schaalt met `A4[0] / 900`, dus 1 eenheid = 0,661 pt.
  Inhoud van x 40 tot 860. Alle maten hieronder zijn pagina-eenheden: (x, y) linksboven, b × h.
- **Lettertype:** Liberation Sans regular en bold (`report/fonts.py`). Minimum 11,5 (= 7,6 pt).
- **Kleuren:**

| Rol | Kleur | Rol | Kleur |
|---|---|---|---|
| Tekst | `#1a3540` | Tekst 2, labels | `#4d6c79` |
| Merk | `#1a4a55` | Merk licht (label op merk) | `#b5e2ee` |
| Rand | `#d0dce0` | Spoor, Houden-vlak | `#e6eef0` |
| Kopen tekst / vlak | `#3b755f` / `#e8f0ec` | Verkopen tekst / vlak | `#a5443f` / `#f5e8e7` |
| Historie | `#748e98` | Historieband | `#d0dce0` |
| Negatief | `#5c2f0e` | Tegenvaller vlak / tekst | `#e3a66c` / `#9a5a14` |
| Basis vlak / tekst | `#6c9bd2` / `#3a6fae` | Positief | `#17487f` |
| Inkoop | `#4ab8d5` | Gerapporteerde marge | `#b8c7cd` |

- **Kaart:** rand 1 `#d0dce0`, hoek 10, binnenmarge 16.
- **Chip F/M/O:** cirkel 20, vlak `#e6eef0`, tekst 11,5 bold.
- **Spoor:** hoogte 10, hoek 5. Een tick is 3 × 18 en staat 4 boven het spoor.
- **Bronnen:** een F-waarde draagt zijn bronmarkering uit het bestaande register, 11,5, direct na de waarde.
- **Bij een bron zonder waarde** toont het element zijn opgeslagen status en reden in 11,5 `#4d6c79`, of `[ontbreekt: …]`.
- **Verkoopmaatstaf:** de maatstaf van Basis: ‘EV/EBITDA’ of ‘koers/FCFE’. Wordt in #16a en #19b gebruikt waar
  hieronder {maatstaf} staat.

## Elementen

| # | Element | Plaats (x, y, b × h) | Inhoud en bron | Opmaak |
|---|---|---|---|---|
| 1 | Naam | 40, 26, 640 × 32 | `security.name` · ticker | 26 bold |
| 2 | Koers | 680, 26, 180 × 32, rechts | P0 met valutateken | 26 bold |
| 3 | Meta links | 40, 64, 520 × 16 | ‘horizon {H} jaar · eis {q} · houdgrens {houdgrens}’ | 12, tekst 2 |
| 4 | Meta rechts | 560, 64, 300 × 16, rechts | ‘slotkoers {koersdatum} [n]’; bij een O-advies ook ‘ · advies {adviesdatum}’ | 12, tekst 2 |
| 5 | Koplijn | 40, 92, 820 × 3 | — | merk |
| 6 | Adviestegel | 40, 112, 220 × 124 | label ‘ADVIES · O’, ‘ADVIES · M’ of ‘ADVIES’ (spec 3); advies Kopen, Houden, Afbouwen, Verkopen, Onvoldoende basis of ‘geen advies’ met zonestatus; grenslabel ‘op de grens met Verkopen’, ‘op de grens met Kopen’ of ‘op beide modelgrenzen’ (spec 3) | vlak merk; label 11,5 bold merk licht op (56, 126); advies 30 bold wit op (56, 146), bij twee woorden 22; ‘geen advies’ 18 bold met status 11,5; grenslabel 11,5 bold op (56, 194), hoogte 22, hoek 11, Verkopen-kleuren, Kopen-kleuren, of Houden-vlak met tekst bij beide |
| 6b | Duiding | 40, 244, 820 × 32 | alleen bij O-advies dat afwijkt van de modelzone of geen zonelabel heeft: ‘Modelzone {zone} (M) · these (O): {these}’, of de zonestatus en reden; volgens [R2](../.archive/r2-rapport/spec.md#resultaat) | 11,5, hoogstens 2 regels; overloop volgens spec 5 |
| 7 | Rendement | 272, 112, 188 × 124 | `gewogen.irr`; spoor van 0 tot max(12%, q + 2 pp): vulling tot IRR, tick houdgrens (Verkopen), tick q (Kopen); labels ‘houd {h}’ en ‘eis {q}’ onder de ticks | kaart; label 12 semibold tekst 2; waarde 26 bold + ‘p.j.’ 12; spoor op y 192; labels op y 208 |
| 8 | Kwaliteit | 472, 112, 188 × 124 | kop van `kwaliteitsoordeel` (spec 3) | kaart; chip O; kop 18 bold, hoogstens 3 regels op b 156 |
| 9 | Prijs | 672, 112, 188 × 124 | ‘Boven’ of ‘Onder’ ‘waarde bij kₑ {eigenvermogenskosten}’ (P0 tegenover `waardering.gewogen_v0`); spoor op de koersas (#11): stip V0 merk, stip P0 Verkopen-kleur bij P0 > V0, anders Kopen-kleur; labels onder de stippen. Ligt V0 buiten de as, dan staat de V0-stip op de rand van het spoor met een pijl naar buiten en het label ‘V0 {waarde}’ met het werkelijke bedrag; de as wijkt aan die kant 14 in, zodat P0 op zijn plaats op de as staat en de stippen elkaar niet raken. Overlappende labels schuiven uit elkaar binnen de kaart, met tussenruimte 6 en zo nodig 4 (de kleinste leesbare, ook voor #13) vóór de compacte weergave en vóór overloop (spec 2, 5); ‘omslag-kₑ {omslag_k_e}’ | kaart; chip M; titel 16 bold; spoor op y 192; labels op y 208; regel 11,5 op y 218 |
| 10 | Kop koersladder | 40, 292 | ‘Waar staat de koers?’ + chip M | 15 bold |
| 11 | Koersas | — | van een hele euro onder min(laag, K(q), P0) × 0,98 tot een hele euro boven max(hoog, houdprijs, P0) × 1,02; geldt ook voor #9 | — |
| 12 | Grenslabels | y 318, gecentreerd op de grens | K(q) in Kopen-kleur, houdprijs in Verkopen-kleur | 11,5 semibold |
| 13 | Zones | 40, 338, 820 × 34 | KOPEN t/m K(q), HOUDEN, VERKOPEN boven houdprijs; bij gelijke normen twee zones | vlakken en teksten Kopen/Houden/Verkopen; 11,5 bold; hoek 6. Het label staat gecentreerd in zijn eigen vlak als het daar leesbaar past en vrij blijft van de koersstreep (#14). Anders staat het direct boven (rij van #12, y 318) of onder de zonebalk (rij van ‘nu’, y 380, naast dat label), leesbaar en duidelijk gekoppeld aan zijn zone met een korte verbindingslijn in de zonekleur naar die zone. Past het ook daar niet, dan overloop volgens spec 5 |
| 14 | Koersstreep | x(P0), 334, 4 × 44 | label ‘nu {P0}’ op y 380 | tekst; label 12,5 bold |
| 15 | Slotbereik | x(laag) tot x(hoog), y 402, h 4 | eindticks 2 × 12; labels ‘laag {laag}’ links, ‘hoog {hoog}’ rechts, ‘slotbereik 12 maanden (F) [n]’ op 70%; bron en lacune volgens [Rapport-lacunes](../.archive/rapport-lacunes/spec.md#resultaat) | historie; labels 11,5 tekst 2 op y 408 |
| 16 | Kaart Prijs | 40, 438, 402 × 300 | titel ‘Prijs: wat betaal je?’ + chip F | kaart; titel 15 bold |
| 16a | Maatstaf | y 484–550 | regel ‘{maatstaf} · historie {eerste}–{laatste jaar}’ met rechts de maatstaf bij P0; spoor met de historische band, een stip per boekjaar, een streep voor nu; aslabels. Lacune volgens spec 4 | regel 12 semibold, waarde 18 bold; spoor op y 522; stippen 12 historie; streep 4 × 26 tekst |
| 16b | Uitkering | y 576–640 | ‘Terug aan aandeelhouders · {periode}’ met rechts `uitkeringsrendement.totaal`; gestapelde balk dividend + netto inkoop; legenda. Een negatieve netto inkoop staat met teken, zonder stapeling (R2) | balk h 18 op y 602: dividend merk, inkoop `#4ab8d5`; legenda 11,5 op y 626 |
| 17 | Kaart Kwaliteit | 458, 438, 402 × 300 | titel ‘Kwaliteit: wat koop je?’ + chip F | kaart; titel 15 bold |
| 17a | Marge | 474, 484, 176 × 130 | laatste 3 boekjaren: `underlying_marge` (merk) naast `ebitmarge` (‘gerapporteerd’); stippellijn op de EBIT-marge van Basis J1 uit de opgeloste invoer, label ‘model {x}’ | staven vanaf nul, b 16; waarden 11,5; stippellijn 2 Basis-tekstkleur |
| 17b | Netto-omzet | 660, 484, 184 × 130 | laatste 3 boekjaren `netto_omzet` [n] met daaronder `omzetgroei` (M), in Kopen-kleur bij groei en Verkopen-kleur bij krimp | staven vanaf nul, historie; groei 11,5 bold |
| 17c | Kerncijfers | 474, 636, 370 × 60, 2 kolommen | `kasrendement_j1` (‘kasrendement J1 · FCFE Basis op beurswaarde (M)’) en `nettoschuld_ebitda` van het laatste boekjaar (‘nettoschuld incl. leases / EBITDA {jaar} (M)’) | waarde 18 bold; label 11,5 tekst 2; lijn erboven `#e6eef0` |
| 18 | Kaart Scenario’s | 40, 754, 402 × 260 | titel ‘Scenario’s · % p.j.’ + chip M | kaart |
| 18a | Scenariorijen | vanaf y 800, stap 26 | per scenario: label ‘{naam} · {gewicht}%’ (b 104, scenariokleur) en een staaf vanaf nul tot `horizonrendement.irr` met de waarde; as van min(IRR) − 2 pp tot max(q, max IRR) + 2 pp; nullijn historie 1; eislijn Kopen-kleur 2 | staaf h 16, hoek 3, scenariokleur; waarde 11,5 bold, wit binnen donkere staven |
| 18b | Gewogen | na een lijn | ruit 12 tekst op `gewogen.irr` met de waarde | 12 bold |
| 18c | Stresspad | 56, 966, 370 × 30 | ‘Stresspad {pad}: {verlies of winst} {grootte van stress.verlies_p0}’, of ‘0%’, of de opgeslagen status (spec 2); rechts de positielimiet of haar status | vlak Verkopen bij verlies, anders Houden; tekst 12 bold; rechts 11,5 tekst 2 |
| 19 | Kaart Omslag | 458, 754, 402 × 260 | titel ‘Wat laat het advies omslaan?’ + chip M | kaart |
| 19a | Koersregel | 474, 800 | ‘Koers’ links; rechts ‘Verkopen boven {houdprijs} · Kopen t/m {K(q)}’ | 12; bedragen bold in zonekleur |
| 19b | Omslagmultiple | 474, 836, 370 × 90 | ‘{maatstaf} over {H} jaar’ met rechts ‘model {ankers.model}×’; labels ‘Verkopen onder {ankers.houdgrens}×’ en ‘Kopen vanaf {ankers.q}×’ boven hun tick; spoor met de historieband, vulling tot model, ticks Verkopen/Kopen, dunne streep ‘nu {maatstaf bij P0}×’; onderschrift ‘grijs = eigen historie {laag}–{hoog}×’, plus ‘· Negatief rekent met {x}×’ als Negatief een andere multiple heeft. Bij een afwijkende curvegrondslag dezelfde curvelacune als p. 3, zonder ankers (spec 4) | spoor op y 876; labels 11,5 semibold op y 858; ‘nu’ op y 892; onderschrift 11,5 op y 912; as van min(band, ankers) − 0,5 tot max + 0,5 |
| 20 | Oordeeltegels | y 1030, h 64; 3 × 265 met tussenruimte 12 | Kans, Risico, Volgmoment: label ‘KANS · O’ enz. en de kop (spec 3) | vlak Kopen / Verkopen / Houden; label 11,5 bold in Kopen-kleur / Verkopen-kleur / merk; kop 13 semibold |
| 21 | Voet | lijn op y 1233; tekst op y 1241 | ‘F feit · M model · O oordeel · verdieping en bronnen p. 2–5’; rechts ‘1’ | 11,5 tekst 2 |

## Toestanden

- **Zonder advies, of nieuwste advies zonder onderbouwing:** #6 toont de modelzone (M) of ‘geen advies’ met
  zonestatus. #6b vervalt. #8 en #20 tonen `[ontbreekt: kwaliteitsoordeel]` enz. in 11,5 tekst 2.
- **O-advies met afwijkende of ontbrekende modelzone:** #6b toont de duiding.
- **v5-run:** #17a (underlying), #17b (groei) en #17c tonen ‘niet in deze versie’.
- **Afwijkende curvegrondslag:** #16a en #19b tonen de lacune volgens spec 4.
- **Onbruikbare maat:** IRR, V0, ankers of stresspad tonen hun opgeslagen status. Het spoor, de stip of de staaf
  vervalt dan.
- **Niet op de grens:** #6 heeft geen grenslabel.
