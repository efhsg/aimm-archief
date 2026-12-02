# Eerste analyse uit kernkeuzes

**Doel** — **Eerste analyse opstellen** verkort de beurt, vermindert weigeringen en toont bronredenen
bij hooguit drie kernaannames en de gewichten.

**Vereiste kwaliteit** — [Principes](../../../../CLAUDE.md#principes) en [MVP A.3–A.5](../../../../project/aimm_mvp.md#statustabel).
Hergebruik bronnen en controles. Bewaar expliciete jaarwaarden.

## Resultaat

1. **Kernkeuzes.** De agent kiest per scenario gewicht, verkoop, bufferpad, terminale groei,
   rendement op nieuw eigen vermogen en eigenvermogenskosten. Per jaar omzetgroei, EBIT-marge,
   payout en dividendvloer per aandeel. Verder methode, stresspad, zoekintervallen voor omzetgroei
   en k_e, veiligheidsmarges, gemotiveerde core-FCFE-referentie en beslissende lacunes.
   De agent kan [gelijke kasbasis](../../.archive/kasbrug-kruistoets/spec.md#resultaat) onderbouwen, met een gemotiveerde
   vervangende schuldrentevoet als de mediaan onvoldoende schuldrente voor model-CFO oplevert.
2. **Aanvullen.** AIMM vult het aannamebestand voor `analyse_run` aan ([rekencontract](../../../../backend/src/aimm/analytics/contracts.py)).
   H = 5, N = jaarpadlengte (N ≥ H), opening en P0 uit het snapshot, beide EV/EBITDA-verwijzingen
   uit het laatste boekjaar. Markt en normen via het bestaande pad.
   - Mediaan over de laatste drie boekjaren. D&A, kascapex, SBC en werkkapitaal ultimo
     (voorraden + handelsvorderingen − leveranciersschulden) gedeeld door netto-omzet. Totale rentelasten
     en rentebaten gedeeld door bruto openingsschuld respectievelijk openingskas op gelijke grondslag.
     Overige niet-kas volgt de sluitpost uit `kasbrug.toets` min de in het snapshot als CFO-correctie
     onderbouwde `aandelengebaseerde_beloning`.
   - Wettelijk belastingtarief, constante schuld, cashbeleid ‘vasthouden’, nul cashcorrectie,
     geen emissie of inkoop, SBC als cashbeloning. Laatste SBC-ratio ook terminaal.
   - Regel en eventuele bronjaren per veld herleidbaar, eventueel via gedeelde reden.
3. **Lacunes.** AIMM vraagt vóór de beurt gemotiveerde vervangwaarden voor ontbrekende openingswaarden
   waar toegestaan en bij minder dan drie bruikbare jaarwaarden (ook bij nulnoemers of onbewezen
   SBC-terugtelling). De vraag noemt ontbrekende EV/EBITDA-bronposten die deze verkoopmethode uitsluiten.
4. **Herstel.** De agent krijgt de weigeringsreden en levert hooguit tweemaal alleen kernkeuzes.

## Buiten deze opdracht

Nieuwe analyse en varianten, rekenregels, schrappen van passages of `Jaarinvoer`-velden. Bufferwijziging blijft open.

## Meetbare acceptatie

- **Eenheidstests.** Breid [`bron()`](../../../../backend/tests/test_eerste_analyse.py) uit tot vijf boekjaren en toets medianen en bronjaren
  (capexratio’s 1/2/5/10/3%, verwacht 5%, [A.13-tolerantie](../../../../project/aimm_mvp.md#a13-op-te-slaan-uitvoer-en-aansluitcontroles)).
  Bij twee bruikbare capexjaren vraagt AIMM de ratio en bewaart vervangwaarde en reden in het jaarpad.
  Herstel met alleen kernkeuzes geeft in de testproviderproef één run met een bruikbare kasbrug
  (boekjaar en model onderbouwd, rentemediaan te laag). Drie weigeringen geven ‘mislukt’, laatste reden en nul runs.
- `sh scripts/check.sh` slaagt.
- Ahold-stap `marktaanvulling` (voeg map `22-eerste-analyse-kernkeuzes` toe) geeft een opgeslagen run.

## Beoordeelbare acceptatie

De vraag laat jaarvelden met bruikbare afleiding weg.

## Beschermde invarianten

- Opgeslagen runs, rekenversie, rekenkern en het rapport blijven gelijk; een run is herhaalbaar uit haar aannames.
- Financiële brondata komen uit het startsnapshot. Bestaande passages blijven broncontext.
  Bij ontbrekende marktbegrippen volgt de bestaande weigering vóór de AI-beurt.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `marktaanvulling` met afhankelijkheden.
Erwin ziet in Analyse keuzes, afleidingsredenen en bronredenen met document en vindplaats.
