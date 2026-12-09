# Laatste twaalf maanden

**Doel** — Elke analyse start op de peildatum met omzet en stromen over dezelfde periode als de openingsbalans: de
laatste twaalf maanden (TTM) tot die kwartaalbalans, anders het boekjaar. `overige_nietkas` draagt geen
niet-operationeel resultaat van één boekjaar door, en de EV-posten komen van dezelfde balans als kas en schuld.
Alphabet (`658d1b15`) mengde boekjaaromzet en -beleggingen met kwartaalschuld en trok jaarlijks $29,1 mrd
herwaarderingswinst af. Erwins TTM-besluit vervangt de boekjaaromzet uit [spec 33](../33-opening-op-de-peildatum/spec.md).
[Controle GOOGL, H1, H2, M1, M2](../../../../artifacts/controle/GOOGL-2026-12-09/verslag.md) (lokaal).

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en de
[codestandaard](../../../../.claude/rules/coding-standards.md). Bestaande mechanismen: de kwartaalopening van spec 33
(`opening_values`, `openingsdatum`, *één bron*, terugval met voorbehoud), de genormaliseerde EODHD-kwartaalrijen
(`_FINANCIAL_PERIODS`), `basislijn`, `historische_multiples`. Geen nieuwe kalenderperiode, geen wijziging van
`projection.py` of de rekenregels.

## Resultaat

1. **TTM in het snapshot.** Bij een kwartaalopening telt Evidence per begrip `netto_omzet`,
   `bedrijfsresultaat_ifrs`, `afschrijvingen_amortisatie`, `capex_totaal` en `aandelengebaseerde_beloning` de vier
   aantoonbaar aansluitende, niet-overlappende EODHD-kwartaalstromen tot de openingsdatum op. De rij ervoor ligt
   350–380 dagen vóór de openingsdatum. TTM telt als *één bron* op de peildatum, met de vier sleutels als vindplaats.
   Bij een ontbrekende rij, onbewezen periodegrondslag of >0,5% verschil tussen kwartaalsom en jaarwaarde van het
   laatste boekjaar in dezelfde levering geldt het boekjaar, met een voorbehoud per begrip dat de reden noemt.
2. **Basislijn.** `opening.omzet` volgt TTM met boekjaarterugval. Bij **Nieuwe analyse** op een ander snapshot kiest
   AIMM de automatische omzetgrondslag opnieuw. Een expliciete afwijking behoudt waarde en werkelijke periode.
   Een verhouding gebruikt TTM alleen als teller en noemer beide TTM zijn, anders het boekjaar. De prompt toont naast
   de boekjaren een kolom "twaalf maanden t/m {datum}" met omzet, EBIT, afschrijvingen, capex en SBC en hun
   verhouding tot de omzet. De agent ankert `capexratio` en `sbc_ratio` daar.
3. **`overige_nietkas`.** Gebruik boekjaren met alle posten en snapshotbewijs voor gelijke rente- en belastinggrondslag
   in CFO en modelwinst. r = (operationele_kasstroom − mutatie_werkkapitaal − SBC − afschrijvingen − betaalde rente
   buiten CFO − leaserente in leasebetalingen − NI) / netto_omzet. EBT = bedrijfsresultaat_ifrs − rentelasten_totaal +
   ontvangen rente in CFO (eventueel nul). NI = EBT − max(EBT, 0) × jaarbelastingtarief. EODHD-`rentebaten`
   bewijzen die aansluiting niet. Basislijn = mediaan(r) × `opening.omzet`. Zonder bruikbaar boekjaar open met reden.
4. **EV-posten op de openingsdatum.** Bij een kwartaalopening staat `kortlopende_beleggingen` op de peildatum, uit
   dezelfde kwartaalrij als de vijf openingsposten. De post is optioneel. `minderheidsbelangen` blijft het boekjaar.
5. **EV/EBITDA bij P0.** Met P0, de aandelen op de peildatum, schuld, kas en kortlopende beleggingen van de opening,
   minderheidsbelangen van het boekjaar en EBITDA uit TTM-EBIT plus TTM-afschrijvingen. Ontbreekt een van beide
   TTM-stromen of een geldige kwartaalwaarde voor beleggingen, dan komen EBITDA en balansposten uit het boekjaar.
   De maat draagt haar periode. K/W bij P0 blijft het boekjaar.
6. **Wat Erwin ziet** ([design](design.md)). In **Analyse** en het rapport dragen omzet en EV/EBITDA bij P0 hun
   werkelijke periode. Op rapportpagina 4 staat de omzetbasis naast de historie.

## Meetbare acceptatie

- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- Per regel één normaal en één faalgeval. [Fictieve EODHD-proef](../../../../backend/tests/test_opening_peildatum.py)
  met begin en einde per kalenderkwartaal en stroom. Per kwartaal 20% van TTM (2025 Q1 t/m 2026 Q2), 40% in 2026 Q3
  en 80% in boekjaar 2025.
  - TTM-omzet exact $471,098 mrd. Boekjaar met voorbehoud bij onbewezen periode, ontbrekende rij of >0,5% jaarafwijking.
  - EV/EBITDA bij P0: P0 $284,55, aandelen 12,368 mrd, schuld $141,917 mrd, kas $56,334 mrd, kortlopende beleggingen
    $208,764 mrd, minderheidsbelangen $3,4 mrd, TTM-EBIT $156,976 mrd en TTM-afschrijvingen $27,995 mrd geven 18,379×
    (tolerantie 0,001). Zonder TTM-afschrijvingen volgt de boekjaarmaat.
  - Kortlopende beleggingen: een kwartaalwaarde telt op de peildatum. Zonder geldige kwartaalwaarde volgt ook bij
    geldige TTM-stromen de boekjaarmaat voor EV/EBITDA, met behoud van de kwartaalopening.
- `overige_nietkas` in [de basislijntest](../../../../backend/tests/test_basislijn.py). Vijf fictieve boekjaren ($ mln)
  met omzet 1.000, EBIT 30/30/0/30/30 en CFO 27/29/9/33/35 met bruto rente 4 en belasting volgens 3. Werkkapitaalmutatie 2,
  SBC 3, afschrijvingen 5, betaalde rente buiten CFO 1, leasebetalingen 2, leaserente 1, rentelasten 10, gerapporteerd
  EBT 20 en belastinglast 5. Bij openingsomzet 2.000 is de mediaan 0,3% en de basislijn exact 6, ook met 29.800 overig
  resultaat in leveranciersrentebaten. Zonder bewijs van aansluiting blijft het veld open met reden.

## Beoordeelbare acceptatie

Eén TTM-regel in Evidence naast `opening_values`. De basislijn en de multiple bij P0 lezen dezelfde snapshotwaarden;
nergens een tweede som.

## Beschermde invarianten

- Opgeslagen runs en snapshots veranderen niet; rekenregels en `herhaal()` geven nul verschillen. Zonder
  kwartaalopening blijven omzet, verhoudingen en multiple het boekjaar. Boekjaren, bevestiging en rekenvaluta
  veranderen niet.

## Buiten deze opdracht

- TTM voor belasting, rente, leases, werkkapitaal en de kasbrugreferentie; K/W op TTM; langlopende beleggingen in de
  EV; rentebaten uit de 10-K.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie`
De bouw zet `57-laatste-twaalf-maanden` bij de stappen `eersteanalyse` en `apitoon` in de stappentabel. Ahold valt
zonder periodebewijs per stroom met voorbehoud terug op 2025. Het runsnapshot toont (tolerantie 0,5%) €92,352 mrd
omzet en €3,542 mrd EBIT (ESEF 2025) en €0,407 mrd kortlopende beleggingen (`Balance_Sheet.quarterly.2026-09-30`).
Het acceptatielog toont voor `overige_nietkas` bedrag, mediaan en bronjaren of de reden waarom het veld openblijft.
In **Ahold → Analyse** staat "boekjaar 2025" bij omzet en EV/EBITDA bij P0, op p. 4 bij de omzetbasis.
