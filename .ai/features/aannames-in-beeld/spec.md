# Aannames in beeld

**Doel** — De belegger ziet op de analysepagina in één sectie wat hij zelf koos, wat het model koos en waarop dat
steunt, en wat het tekort tot zijn rendementseis zou opheffen. Zo controleert hij een oordeel zonder door losse
tegels, ingeklapte blokken en ruwe gegevens te zoeken. Alleen bestaande aannames en ankers; geen nieuw rekenwerk aan
het oordeel. Ontwerp: [design.md](design.md).

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes), [testing.md](../../../.claude/rules/testing.md) en
[ui.md](../../../.claude/rules/ui.md). Het scherm rekent niets; elke waarde komt uit de API. Groei is
omzet(t) / omzet(t−1) − 1 over gelijke perioden. Middel verkoopmultiples naar kans × kasstroombasis per aandeel,
met selectie, maat en afwijsreden van `gewogen_omslagmultiple` (`analytics/returns.py:464`).
Bronnen: aannames met reden (`aannameredenen`, `application/analysis_read.py:181`), basislijn,
boekjaarhistorie en `historie.cyclus`, `historie.ev_band` en `bij_p0`, `eigenvermogenskosten`, `omslaggewicht`,
`samenvatting.irr`, normen met herkomst.

**Aanleiding.** ASML, analyse 11 december 2026 (HOUDEN, 7,61% tegen q 9%). Basis rekent in jaar 1 met 5% omzetgroei,
terwijl de omzet over de laatste twaalf maanden 22,5% groeide.

## Resultaat

1. **Kerncijfer.** De sectie Aannames opent met het gewogen rendement tegen de rendementseis en het verschil in
   procentpunt. *Erwin leest ‘7,6% gewogen rendement tegen jouw eis van 9,0%: 1,4 procentpunt tekort’.*
2. **Jouw beslissing.** De bestaande tabel Normen (Norm · Waarde (%) · Herkomst) verhuist naar deze sectie, met de
   horizon eronder.
3. **Groei tegen het huidige tempo.** Een lijngrafiek toont de omzetgroei jaar 1–5 per scenario met twee ankerlijnen:
   de groei over de laatste twaalf maanden ten opzichte van een jaar eerder, en de groei in het laatste boekjaar. Het
   snapshot draagt daarvoor naast de TTM-omzet ook de TTM-omzet een jaar eerder, uit dezelfde EODHD-kwartalen
   (`ttm_values`, `evidence/completeness.py:1823`). Zonder die waarde ontbreekt de lijn, met reden.
4. **Aannames per scenario.** Eén tabel met per scenario een rij met kans, omzetgroei, EBIT-marge, investeringen
   (Bedrijf), verkoopmultiple en kₑ in de eindwaarde (Prijs). Erboven ‘Anker nu’, ‘Anker boekjaren’ en ‘Let op’.
   Eronder ‘Gewogen’ en bij tekort ‘KOPEN als’ (omslaggewicht, gewogen omslagmultiple en
   `omslag_k_e` met label ‘bij verkoop op economische waarde’). ‘Let op’ volgt de API: kansen zonder bron, kₑ in de
   eindwaarde boven CAPM in elk scenario, gelijke investeringsratio bij verschillende groei en geen aandeleninkoop
   in de scenario’s bij bruto-inkoop in de boekjaren. Lege cellen noemen hun reden (‘geen bron’, ‘ontbreekt’,
   ‘niet van toepassing’), bij omslagen de API-reden. De kolomkop Kans linkt naar ‘Nieuwe analyse’.
5. **Wat het tekort zou opheffen.** Toon bij tekort het anker, de modelreden en wat het oordeel wijzigt per omslag
   in ‘KOPEN als’ en voor de omzetgroei van jaar 1 in Basis. Zonder tegenargument staat ‘ontbreekt in deze analyse’.
   Deze sectie vervangt ‘Afwijkingen van de basislijn’; rendement per scenario blijft alleen in ‘Scenario’s’.

## Buiten deze opdracht

Nieuwe omslagberekeningen voor groei, marge of kₑ, de omzetverwachting van het bedrijf als anker
(documentketen stap 4), ‘These en tegenbewijs’ en inkoop als aanname.

## Meetbare acceptatie

- Toets per regel één normaal en één faalgeval. Groei en TTM-groei met en zonder vorige periode, elke ‘Let op’-melding wel en niet.
  Gewogen verkoopmultiple met vaste stressverkoop en ongelijke kasstroombases bij gelijke en gemengde maten (EV/EBITDA, P/FCFE).
- Bestaande runs tonen de sectie zonder nieuwe rekenversie; zonder TTM een jaar eerder staat ‘ontbreekt’.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beoordeelbare acceptatie

Op 375 en 1280 px ziet Erwin zonder zoeken wat hij koos, wat het model koos tegen welk anker en bij tekort wat het opheft.

## Beschermde invarianten

- Bestaande runs, hun invoer en uitkomst blijven gelijk; geen nieuwe rekenversie.
- Met of zonder eerdere TTM-omzet behouden snapshots hun volledigheidstoets, opening en rekenuitkomst.

## Acceptatietest eigenaar

`sh scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh --acceptatie`. Erwin opent de eerste analyse van ASML
uit het log en ziet Aannames met kerncijfer, groeigrafiek met beide ankerlijnen, de tabel en bij tekort ‘Wat het tekort
zou opheffen’.
