# Aannames in beeld

**Doel** — De belegger ziet op de analysepagina in een paar grafieken hoe de uitkomst verdeeld is, welke aanname het
oordeel het dichtst bij een omslag brengt, waar het model van het anker afwijkt en wat het tekort tot zijn rendementseis opheft.
Overzicht eerst: de kern staat open, onderbouwing en verdieping komen met één klik. Alleen bestaande aannames, ankers
en gevoeligheden; geen nieuw rekenwerk aan het oordeel. Ontwerp: [design.md](design.md).

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes), [testing.md](../../../../.claude/rules/testing.md) en
[ui.md](../../../../.claude/rules/ui.md). Het scherm rekent niets; elke waarde komt uit de API. Groei is
omzet(t) / omzet(t−1) − 1 over gelijke perioden. Middel verkoopmultiples naar kans × kasstroombasis per aandeel,
met selectie, maat en afwijsreden van `gewogen_omslagmultiple` (`analytics/returns.py:464`).
Bronnen: aannames met reden (`aannameredenen`, `application/analysis_read.py:181`), basislijn,
boekjaarhistorie en `historie.cyclus`, `historie.ev_band` en `bij_p0`, `eigenvermogenskosten`, `omslaggewicht`,
`samenvatting.irr`, normen met herkomst.

**Aanleiding.** ASML, analyse 11 december 2026 (HOUDEN, 7,61% tegen q 9%). Basis rekent in jaar 1 met 5% omzetgroei,
terwijl de omzet over de laatste twaalf maanden 22,5% groeide.

## Resultaat

1. **Uitkomst in één grafiek.** De sectie Aannames opent met het gewogen rendement en het verschil met de
   rendementseis in procentpunt. Daaronder één schaal met VERKOPEN, HOUDEN en KOPEN (houdgrens en eis) en de vier
   scenario’s als stippen op hun rendement, groot naar hun kans, met een pijl op het gewogen rendement. Deze grafiek
   vervangt de rendementsbalk. *Erwin ziet ‘7,6%: 1,4 pp onder jouw eis’, Negatief op −13,6 en Positief op 23,4.*
2. **Eén strook per kernaanname, dichtst bij een omslag eerst.** Verkoopmultiple, EBIT-marge jaar 1, kans, omzet in
   jaar 5, investeringen en kₑ in de eindwaarde. Elke strook toont de scenario’s als stippen, het anker nu als lijn, de eigen
   historie als vlak (`historie.cyclus`, `historie.ev_band`, boekjaarhistorie) en bij tekort een ruit voor KOPEN
   (gewogen omslagmultiple, `omslag_k_e` met label ‘bij verkoop op economische waarde’, omslaggewicht ten koste van
   de andere scenario’s). De volgorde volgt de relatieve afstand tot KOPEN uit die omslagen, zoals ‘Dichtst bij
   omslag’ in de broncontrole; het gevoeligheidsraster meldt ‘geen omslag binnen ±1 pp’; zonder omslag staat
   ‘omslag nog niet gerekend’ en sluit de strook achteraan aan. De omzetstrook toont de omzet in
   jaar 5 per scenario tegen de omzet nu, met de groei per jaar en de groei over de laatste twaalf maanden; het
   snapshot draagt daarvoor ook de TTM-omzet een jaar eerder, uit dezelfde EODHD-kwartalen (`ttm_values`,
   `evidence/completeness.py:1823`); zonder die waarde staat de reden. Onder de stippen van de verkoopstrook staat de
   omzetgroei in jaar 5. ⚠ volgt de API: kansen zonder bron, kₑ in de eindwaarde boven CAPM in elk scenario, gelijke
   investeringsratio bij verschillende groei, en geen aandeleninkoop in de scenario’s bij bruto-inkoop in de
   boekjaren. *Erwin ziet de verkoopmultiple bovenaan (≈ +7% tot KOPEN) en alle groeistippen onder het huidige tempo.*
3. **Onderbouwing op klik.** Een klik op een stip opent eronder het anker, de modelreden, wat het oordeel wijzigt en
   het tegenargument; zonder tegenargument staat ‘ontbreekt in deze analyse’. Dit vervangt ‘Afwijkingen van de
   basislijn’. De kansstrook linkt naar ‘Nieuwe analyse’.
4. **De rest ingeklapt.** ‘Groei per jaar’ (lijngrafiek jaar 1–5 per scenario met de ankerlijnen), ‘Overige
   aannames’ (kasbuffer, uitkering, inkoop) en ‘Jouw beslissing’ (de bestaande tabel Normen, met de horizon) staan
   dicht; hun titelregel noemt de kern. Rendement per scenario blijft alleen in ‘Scenario’s’.

## Buiten deze opdracht

Nieuwe omslag- of gevoeligheidsberekeningen voor groei, investeringen of kₑ, de omzetverwachting van het bedrijf als anker
(documentketen stap 4), ‘These en tegenbewijs’ en inkoop als aanname.

## Meetbare acceptatie

- Toets per regel één normaal en één faalgeval. Groei, TTM-groei en omzet in jaar 5 met en zonder vorige periode; afstand tot KOPEN per strook met en zonder omslag; elke ⚠ wel en niet.
  Gewogen verkoopmultiple met vaste stressverkoop en ongelijke kasstroombases bij gelijke en gemengde maten (EV/EBITDA, P/FCFE).
- Bestaande runs tonen de sectie zonder nieuwe rekenversie; zonder TTM een jaar eerder staat ‘ontbreekt’.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beoordeelbare acceptatie

Op 375 en 1280 px ziet Erwin in de grafieken zonder te lezen hoe de uitkomst verdeeld is, welke aanname het dichtst bij een omslag ligt en waar het model van het anker afwijkt.

## Beschermde invarianten

- Bestaande runs, hun invoer en uitkomst blijven gelijk; geen nieuwe rekenversie.
- Met of zonder eerdere TTM-omzet behouden snapshots hun volledigheidstoets, opening en rekenuitkomst.

## Acceptatietest eigenaar

`sh scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh --acceptatie`. Erwin opent de eerste analyse van ASML
uit het log en ziet Aannames met de uitkomstschaal, de stroken op volgorde van afstand tot de omslag en, na een klik op een stip, de
onderbouwing.
