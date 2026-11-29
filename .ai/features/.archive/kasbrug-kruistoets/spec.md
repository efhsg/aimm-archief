# Kasbrugtoets: modelkasstroom tegenover de werkelijkheid op één definitie

**Doel** — Voor elk aandeel op één kasbasis zien of Basis J1 aansluit op het laatste gerealiseerde
boekjaar en welke posten het verschil dragen.

**Vereiste kwaliteit** — Rekenversie 7. Alleen de rekenkern rekent. Rijverschillen tellen op tot het totaalverschil.
Status met reden bij onbruikbare invoer.

## Resultaat

1. **Catalogus v14.**
   - `betaalde_rente_buiten_cfo` is betaalde rente buiten CFO exclusief `leasebetalingen`.
     Bron E→D per boekjaar, 0 bij bewezen afwezigheid.
   - `vrije_kasstroom_onderneming` is gepubliceerde vrije kasstroom met definitie in de vindplaats.
     In oude snapshots `vrije_kasstroom_ahold`.
2. **Gerealiseerde vrije kasstroom** per boekjaar in `historie` is `operationele_kasstroom` min `capex_totaal`
   (kascapex), `betaalde_rente_buiten_cfo` en `leasebetalingen` voor zover buiten CFO.
3. **Kasbrugtoets per run.** Pas 2 toe op de bestaande jaarbrug bij bewezen gelijke kasbasis. Neem
   onderbouwde kascapex zonder geactiveerde leasevervanging en beide kasbetalingen als modelinvoer. Tel de
   al in model-CFO verwerkte rentelast voor die betalingen terug.
   - Per rij het laatste boekjaar, Basis J1 en Basis J1 min gerealiseerd. Nettowinst, afschrijvingen,
     werkkapitaal en sluitpost ‘Overige niet-kasposten’ vormen CFO vóór beide betalingen. Trek ‘Capex’ en de
     gebundelde betalingen onder ‘Rente en leases’ af.
   - Indien beschikbaar `vrije_kasstroom_onderneming` (F), definitieverschil (onderneming min gerealiseerd)
     en `core_fcfe_referentie` (M) ter duiding.
4. **Status.** Bij bruikbare vergelijking geldt ‘afwijkend’ voor `|Basis J1 − gerealiseerd| / |gerealiseerd| > 10%`,
   anders ‘aansluitend’. Een nulnoemer geeft status met reden. ‘Verklaard’ vereist een reden uit `kasbrugafwijking`.
   Een afwijkende run zonder die aanname wordt opgeslagen en als ‘onverklaard’ getoond.
5. **Rapport v7.** P. 2 toont historie en scenariopunten op H volgens 2–3, met de definitie in de titel.
   Scenariobedragen vereisen bewezen gelijke kasbasis. De kasbrugpagina toont toets, status en reden.

## Meetbare acceptatie

- **Eenheidstests (per regel een normaal en een faalgeval):**
  - 2–3 met gecombineerde leasebetaling en rentelast in model-CFO;
  - vaste fixture met vooraf bepaalde rijwaarden, verschillen, totaal en definitieverschil
    ([MVP A.13-tolerantie](../../../../project/aimm_mvp.md#a13-op-te-slaan-uitvoer-en-aansluitcontroles));
  - drie statussen uit 4 met opslag bij ‘onverklaard’ en status met reden bij nulnoemer,
    ontbrekend begrip of ongelijke of onbewezen kasbasis;
  - snapshot met catalogus v13 levert `vrije_kasstroom_onderneming`.
- `sh scripts/check.sh` slaagt. Herhalen geeft 0 verschillen op v7 en weigert v6.
- De PDF-proef voor v6 toont ‘niet in deze versie’ bij de toets.
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` krijgt stap `kasbrug` met een v7-Ahold-run.
  - Bruikbare vrije kasstroom 2025 en Basis J1 met vindplaatsen. Baseer J1-kascapex, betaalde leningrente
    en gecombineerde leasebetalingen op de [broncontrole](../../../../project/aimm_canonical_validatie.md#3-bevindingen-per-toetspunt).
  - Rijverschillen tellen op tot het verschil met Basis J1.
  - PDF-proef toetst op p. 2 titel en status bij onbewezen kasbasis. Beide pagina’s tonen dezelfde definitie
    en opgeslagen bedragen op weergaveprecisie.

## Beoordeelbare acceptatie

- Eén tabel toont welke posten het verschil dragen.

## Beschermde invarianten

- Opgeslagen runs en snapshots veranderen niet. V6 blijft rapporteerbaar, met ‘niet in deze versie’ bij de toets.
- Geen webrequest in een lees- of analysepad.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `kasbrug`. Erwin gaat naar de run-URL, kiest
**Rapport maken** en leest in het gedownloade PDF-rapport welke posten het verschil met 2025 dragen.

## Buiten deze opdracht

Toerekening aan aannames, splitsing van leasebetalingen, automatische aannamewijzigingen, guidance als
vergelijkingsregel, ROIC, sectorgenoten en ombouw van de v6-kasstroomgrafiek.
