# ESEF: getagde begrippen voor rente, schuld en beëindigde activiteiten

**Doel:** begrippen die een ESEF-onderneming met een standaardelement uit `ifrs-full` tagt,
komen automatisch uit de import, zonder handwerk en zonder ondernemingsspecifieke regel. Tagt een
onderneming zo'n element niet, dan blijft het begrip ontbrekend. **Aanleiding:** bij "Ahold tot
een snapshot" stonden "Resultaat beëindigde activiteiten", "Rentelasten naar soort" en "Opname en
aflossing van schuld" op `ontbrekend`. Het ESEF-bestand van Ahold over 2025 tagt ze wel met
standaardelementen uit `ifrs-full`, maar de mappingtabel `IFRS_ESEF` in
`backend/src/aimm/evidence/normalization.py` neemt ze niet op. Twee catalogusbegrippen vragen
bovendien twee grootheden in één waarde. Dit is stap 1 van de generieke aanvulling; tabellen in
toelichtingen en eigen maatstaven van de onderneming volgen later.
**Sluit:** geen acceptatie-ID.
**Status:** opgesteld en na de specreview (R01–R05) dezelfde dag door Erwin goedgekeurd, met de
aanbevelingen bij de keuzes.
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes (goedgekeurd)

1. **"Rentelasten naar soort" wordt het begrip `leaserente`.** Eén begrip heeft één waarde per
   periode (catalogus, docstring). `leaserente` is de rentelast op leaseverplichtingen; de
   overige rente is `rentelasten_totaal` min `leaserente` en wordt niet opgeslagen.
   Alternatief: twee begrippen, `leaserente` en `overige_rente`; dan is het tweede een afleiding
   zonder eigen bron. Aanbeveling: alleen `leaserente`.
2. **"Opname en aflossing van schuld" wordt twee begrippen: `opname_schuld` en
   `aflossing_schuld`.** Bruto zijn het twee bedragen. De netto mutatie van kortlopende schuld
   (`CashFlowsFromUsedInIncreaseDecreaseInCurrentBorrowings`, bij Ahold −1.278 in 2025) valt
   erbuiten. Alternatief: een derde begrip voor die netto mutatie. Aanbeveling: twee begrippen; een
   derde pas als een methode erom vraagt.
3. **De sleutels `rentelasten_splitsing` en `opname_aflossing_schuld_bruto` vervallen zonder
   conversie.** Geen mapping vult ze; alleen een handmatige waarneming of keuze kan eronder staan.
   Op 15 november heeft `aimm-dev` geen enkele onderneming, en `completeness.py` weigert een
   onbekend begrip, ook bij een ingetrokken waarneming of keuze. Op 15 november gecontroleerd op
   `aimm-dev`, alleen lezend: 0 rijen onder beide sleutels in `evidence.financial_observations`,
   `evidence.manual_observations` en `evidence.choices`, en 0 ondernemingen. Voorwaarde: tot de
   release legt niemand onder die sleutels handmatig iets vast. Alternatief: de sleutels houden en alleen de definitie wijzigen; dan klopt de naam niet
   meer. Aanbeveling: laten vervallen.

## Resultaat

- `CATALOG_VERSION` is 6. De catalogus heeft `leaserente`, `opname_schuld` en `aflossing_schuld`
  in plaats van `rentelasten_splitsing` en `opname_aflossing_schuld_bruto`, op dezelfde plek in de
  volgorde. Alle drie: eenheid bedrag in EUR, per boekjaar en kwartaal zoals de vervangen
  begrippen, bron D, verplichting O en niet-negatief. Bij `leaserente` is positief een last, bij
  `opname_schuld` ontvangen kas en bij `aflossing_schuld` betaalde kas.
- `IFRS_ESEF` mapt:
  - `resultaat_beeindigde_activiteiten` ← `ifrs-full:ProfitLossFromDiscontinuedOperations`;
  - `leaserente` ← `ifrs-full:InterestExpenseOnLeaseLiabilities`;
  - `opname_schuld` ← `ifrs-full:ProceedsFromBorrowingsClassifiedAsFinancingActivities`;
  - `aflossing_schuld` ← `ifrs-full:RepaymentsOfBorrowingsClassifiedAsFinancingActivities`.
  `rentelasten_totaal` blijft de som van `InterestExpense` en `InterestExpenseOnLeaseLiabilities`.
- `REPORT_NORMALIZATION_VERSION` is 2. Een bestaande rapportage krijgt de nieuwe begrippen via het
  bestaande gedrag: een import die de rapportage opnieuw ophaalt, normaliseert onder versie 2.
- Schermteksten noemen de nieuwe begrippen "Leaserente", "Opname van schuld" en "Aflossing van
  schuld" (`frontend/src/components/dossier-overview.tsx`).
- De eigenaar van de catalogus volgt: de rijen "Rentelasten, gesplitst …" en "Opname en aflossing
  van schuld, bruto" in [canonieke validatie §2](../../../../project/aimm_canonical_validatie.md),
  de docstring van `catalog.py` en de toelichtingen bij beide mappingtabellen in
  `normalization.py`.
- `scripts/verify-esef-live.sh` verwacht normalisatieversie 2, 23 begrippen voor 2025-12-28 en de
  vier waarden uit Meetbare acceptatie 1.

## Meetbare acceptatie

1. Normalisatie van het ESEF-bestand van Ahold met boekjaareinde 2025-12-28 geeft voor dat
   boekjaar: `resultaat_beeindigde_activiteiten` 0, `leaserente` 465000000, `opname_schuld`
   499000000 en `aflossing_schuld` 623000000. Voor boekjaar 2024 (einde 2024-12-29): 0,
   422000000, 1594000000 en 782000000. `rentelasten_totaal` blijft 815000000 voor 2025.
2. Een levering met alleen `CashFlowsFromUsedInIncreaseDecreaseInCurrentBorrowings` geeft geen
   waarneming voor `opname_schuld` of `aflossing_schuld`.
3. De catalogus bevat `rentelasten_splitsing` en `opname_aflossing_schuld_bruto` niet meer; een
   handmatige waarneming onder een van die sleutels wordt geweigerd als onbekend begrip.
4. In de bevestiging van een boekjaar met alleen een ESEF-waarde voor `leaserente` is de status
   `leidend`, en een nieuw snapshot neemt de waarde op met catalogusversie 6.
5. Een snapshot van vóór de wijziging houdt catalogusversie 5 en zijn inhoud.
6. Overgang van normalisatieversie 1 naar 2: een filing die onder versie 1 is gepubliceerd, levert
   na een import met `force` de vier waarden uit criterium 1, ook als de levering `unchanged` is.
   Een tweede import met `force` geeft geen dubbele waarnemingen. Een import zonder `force`
   binnen de actualiteitsregel mag overslaan.
7. Invoer volgt het bestaande xBRL-JSON-contract van `_esef_fact`, ook voor de vier nieuwe tags.
   Geen feit of een nil-feit geeft geen waarneming; alleen een expliciete 0 geeft een
   nulwaarneming. Een niet-numerieke waarde of een ongeldige geldeenheid bij
   `InterestExpenseOnLeaseLiabilities` laat de import mislukken met reden en vindplaats, zonder
   HTTP 500; de vorige geldige levering van die rapportage blijft actueel.

## Beoordeelbare acceptatie

- De labels en catalogusdefinities maken zonder uitleg duidelijk dat "Leaserente" een rentelast
  is (geen betaalde rente) en dat "Opname van schuld" en "Aflossing van schuld" bruto kasstromen
  zijn, zonder de netto mutatie van kortlopende schuld.

## Beschermde invarianten

- Een snapshot verandert nooit; alleen een nieuw snapshot volgt de nieuwe catalogus.
- Een ESEF-waarde komt alleen uit een standaardelement uit `ifrs-full`, nooit uit een
  ondernemingsextensie.
- Geen migratie en geen nieuwe dependency.

## Acceptatietest eigenaar

1. Draai `sh scripts/verify-esef-live.sh` op de branchcode; de bron is gratis en vraagt geen
   sleutel. Verwacht: exit 0, met de regels `normalisatieversie 2`, en voor 2025-12-28 de
   waarden `leaserente 465`, `opname_schuld 499` en `aflossing_schuld 623`, plus een regel
   `WAARDE` voor `resultaat_beeindigde_activiteiten` met waarde nul.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- `leaseaflossingen`: Ahold's tag `PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities`
  bevat ook rente (canonieke validatie §3, Leasehoofdsom); de mapping naar `leasebetalingen` blijft.
- Tabellen uit ESEF-toelichtingen (gewogen gemiddeld aantal aandelen, segmentcijfers) en eigen
  maatstaven van de onderneming (underlying resultaat, eenmalige posten, eigen vrije kasstroom).
- Automatisch hernormaliseren van bestaande rapportages zonder nieuwe import.
- Generieke namen voor begrippen met "Ahold" in de naam; dat hoort bij opdracht 5.
