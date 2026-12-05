# Verplicht volgt de rekenkern, per begrip en periode; betaalde rente uit ESEF

**Doel** — Voor elk aandeel betekent "onvolledig" in een snapshot dat de rekenkern iets mist dat ze leest. De
rekenkern declareert één keer welke bedrijfsdata ze leest en voor welke periode; daaruit volgt wat verplicht is, zodat
die lijst niet meer kan afdrijven. Betaalde rente buiten CFO komt uit ESEF, ook als bewezen 0.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en het MVP-principe "alleen ontbrekende invoer
die een concrete berekening nodig heeft blokkeert die berekening" ([MVP](../../../../project/aimm_mvp.md)). Eén bron voor
de verplichting, op de modulegrens Analytics → Application → Evidence; Evidence en Analytics importeren elkaar niet.
Bestaande mechanismen: `PeriodRequirement`, `IFRS_ESEF` met zijn combinatietypen, de ESEF-import, de bronregel van
Bevestiging. ASML is proefgeval.

**Aanleiding.** Erwin, 5 december 2026: AIMM moet een betrouwbare tool worden; verplichte velden volgen uit de analyse
die AIMM draait, voor elk aandeel gelijk. De catalogus kwam uit de minimale Ahold-gegevenslijst
([canonical-validatie §2](../../../../project/aimm_canonical_validatie.md)) met "vijf afgesloten boekjaren" per begrip en
is nooit afgeleid uit de rekenkern, die alleen het laatste afgesloten boekjaar, zijn jaareinde en de peildatum leest.
Een breedteproef over tien AEX-aandelen gaf bij elk een onvolledig snapshot (git-basis `16e64bda`). **Besluiten Erwin, 5 december 2026:** verplicht
volgt de rekenkern per begrip én periode, strikt; één declaratie; ESEF-rente variant A (resultaat 4).

## Resultaat

1. **Declaratie in Analytics.** Eén nieuw puur bestand in `backend/src/aimm/analytics/` (zonder import van
   `run_contracts`) bevat één vaste lijst: per regel begrip, periode (`laatste_boekjaar`, `laatste_jaareinde` of
   `peildatum`) en `verplicht` (ja/nee). Verplicht is een regel die de rekenkern leest voor waardering, opening of
   kasbrug; een begrip dat ze alleen als alternatief, ter vergelijking of als tussentijdse opening leest (zoals
   `leaserente`, `leaseaflossingen`, `vrije_kasstroom_onderneming` en de vijf openingsposten op de peildatum) staat
   erin met `verplicht` nee. `slotkoers` staat erin (peildatum, verplicht); de andere marktbegrippen en hun bestaande
   weigering blijven buiten de lijst. Een hulpfunctie toetst alleen begrip en periode tegen de lijst en weigert een
   niet-gedeclareerde combinatie met een fout; elk leespunt zoekt de waarde daarna zelf zoals nu (de kasbrug in haar
   jaarwaarden). Deze leespunten roepen haar aan: `basislijn.vind` en `openingsdatum`, `_run_input._jaaromzet` en
   `_los_ev_posten_op`, `marktinvoer.vind` voor `bruto_schuld_totaal`, `slotkoers` en `aandelen_uitstaand`, de
   peildatumwaarden in `snapshotvariant` (`slotkoers`, `aandelen_uitstaand`) en `kasbrug.toets` voor het laatste
   boekjaar. `run_output`, `kasbrug.gerealiseerd` per historisch jaar en agentverwijzingen buiten `ev_posten` blijven
   ongewijzigd.
2. **Evidence volgt de declaratie.** `bootstrap` vertaalt de lijst naar een verplichting per begrip
   (`PeriodRequirement`: `laatste_boekjaar` → `fiscal_years=1`, `laatste_jaareinde` → `year_ends=1`, `peildatum` →
   `reference_date`) en geeft die aan Evidence bij het opbouwen. De volledigheid (`check_completeness`) en het
   overzicht van Bevestiging (`overview`) lezen de verplichting daaruit in plaats van uit `required_periods`; dat veld
   vervalt uit de catalogus. `periods`, bron en definitie blijven, dus documenten en ESEF leveren dezelfde perioden als
   nu. "Laatste afgesloten boekjaar" is het boekjaar dat vóór de peildatum eindigt, zoals de volledigheid nu rekent.
   `CATALOG_VERSION` blijft 19: documenten lezen alleen `periods`, dus een hogere versie zou elk document zonder nut
   opnieuw door het model laten lezen. De regel in de docstring van de catalogus wordt: verhoog de versie bij een
   wijziging van begrip, `periods`, bron of definitie.
3. **Uitkomst.** De verplichting die daaruit volgt, is precies deze tabel:

   | Verplicht voor | Begrippen |
   |---|---|
   | laatste afgesloten boekjaar | `netto_omzet`, `bedrijfsresultaat_ifrs`, `afschrijvingen_amortisatie`, `aandelengebaseerde_beloning`, `rentelasten_totaal`, `rentebaten`, `resultaat_voor_belasting`, `belastinglast`, `nettowinst_gewone_aandeelhouders`, `betaalde_rente_buiten_cfo`, `operationele_kasstroom`, `capex_totaal`, `leasebetalingen`, `mutatie_werkkapitaal` |
   | laatste jaareinde | `liquide_middelen`, `voorraden`, `handelsvorderingen`, `schulden_aan_leveranciers`, `bruto_schuld_totaal`, `minderheidsbelangen`, `kortlopende_beleggingen` |
   | peildatum | `aandelen_uitstaand`, `slotkoers` |
   | niet (optioneel) | elk ander begrip, waaronder `pensioenverplichtingen`, `brutomarge`, `gewogen_gemiddeld_aantal_aandelen`(`_verwaterd`), `underlying_bedrijfsresultaat`, `bruto_schuld_zonder_leases`, `leaseverplichtingen`, `betaald_dividend`, `inkoop_eigen_aandelen` en oudere boekjaren |

   De andere marktbegrippen zijn niet verplicht in de volledigheid, zoals nu; de marktinvoer weigert ze zoals nu.
4. **Betaalde rente uit ESEF (variant A).** `IFRS_ESEF` in `backend/src/aimm/evidence/normalization.py` levert per
   filing en boekjaar `betaalde_rente_buiten_cfo` uit `ifrs-full:InterestPaidClassifiedAsFinancingActivities`, en 0 bij
   alleen `ifrs-full:InterestPaidClassifiedAsOperatingActivities` in die filing: met de bestaande combinatietypen één
   regel `een` op de financieringstag, daarna één regel `nul` op de operationele tag gevolgd door de financieringstag.
   `REPORT_NORMALIZATION_VERSION` gaat omhoog. Het commentaar zegt waarom er geen dubbeltelling is: ESEF-rente en
   ESEF-leasebetalingen zijn regels van één kasstroomoverzicht, en een overzicht toont elke betaling één keer. Daarna
   geldt de bestaande bronregel: de ESEF-waarde telt; een gelijke documentwaarde bevestigt; een afwijkende geeft een
   conflict dat Erwin in Bevestiging met een keuze oplost.
5. **Wat Erwin ziet.** Na de release importeert hij per aandeel in Bedrijfsdata de ESEF-gegevens opnieuw (bestaande
   knop); documenten worden niet opnieuw gelezen. Dan staan in Bevestiging onder "Nodig voor fundamentele analyse"
   alleen de stromen van het laatste boekjaar en de balans per het laatste jaareinde; oudere jaren en optionele
   begrippen staan onder "Aanvullende gegevens" (bestaande groepering; geen UI-wijziging). Betaalde rente buiten CFO
   komt uit ESEF (ASML 2025: 114,5 mln EUR; Heineken: 0). Een nieuw snapshot noemt alleen nog combinaties uit
   resultaat 3 als ontbrekend verplicht.

## Meetbare acceptatie

- Pure test in Analytics: een gedeclareerde combinatie slaagt; een niet-gedeclareerde geeft een fout.
- Pure test van de volledigheid met een verplichting voor het laatste boekjaar: alleen een waarde voor dat boekjaar
  geeft `beschikbaar` als `V` en een ontbrekend ouder jaar `O`; zonder die waarde is het `ontbrekend` als `V`.
- Pure test van resultaat 4 met synthetische feiten: de financieringstag van 114.500.000 EUR over 2025 geeft die rente;
  alleen de operationele tag geeft 0.
- `sh scripts/check.sh` slaagt, inclusief de importgrenzen.

## Beoordeelbare acceptatie

De declaratie staat op één plek; de commentaarregel erbij zegt wat `verplicht` betekent (resultaat 1).

## Beschermde invarianten

- Wat de rekenkern berekent, het rapport, de AI-vraag, de kasbrugtoets en haar grens van 10% veranderen niet.
- Documenten lezen dezelfde begrippen en perioden: `open_requirements` volgt `periods`.
- Bestaande snapshots, handmatige waarnemingen en keuzes op niet-vervangen waarden blijven bewaard.
- De bronregels van Bevestiging veranderen niet: een documentwaarde of analistinvoer telt voor elk begrip zoals nu;
  alleen de ESEF-mapping van resultaat 4 komt erbij.
- Geen migratie.

## Buiten deze opdracht

Uit de breedteproef: de rekenvaluta als een filing `ifrs-full:ProfitLoss` niet tagt; afronding binnen 0,5% en een
tegengesteld teken tussen bronnen; de aandelenstand bij halfjaarrapporteerders; weigeringen (HTTP 403, 404, groter
dan 50 MB) bij Documenten ophalen; leasebetalingen zonder IFRS-tag; 0 bewijzen voor voorraden of andere posten die een
onderneming niet heeft. Verder: een peildatum precies op een boekjaareinde; een ESEF-som van leningen (ETG-03).

## Acceptatietest eigenaar

`sh scripts/verify-verplicht-volgt-rekenkern-live.sh --acceptatie`
Zonder EODHD en zonder modelbeurt, met gratis ESEF-filings:
- ASML (`724500Y6DUVHQD6OXN27`, filing 23718): via Bevestiging `betaalde_rente_buiten_cfo` uit ESEF 2023 137,8, 2024
  160,0 en 2025 114,5 mln EUR (tolerantie 0,5%), met `required` waar alleen voor 2025; elke rij van een begrip uit de
  laatste tabelregel en elk boekjaar vóór 2025 met `required` onwaar. Daarna een ASML-snapshot: de verzameling
  (begrip, periode) met verplichting `V` is precies die uit resultaat 3 (ook zonder waarde).
- Heineken (`724500K5PTPSST86UQ23`, filing 23635): `betaalde_rente_buiten_cfo` 2025 is 0 uit ESEF.
Het log noemt per controle de uitkomst. Erwin opent ASML → Bevestiging en ziet onder "Nodig voor fundamentele analyse"
alleen de stromen van 2025 en de balans per 31-12-2025, en bij Heineken betaalde rente buiten CFO 0 met ESEF als bron.
