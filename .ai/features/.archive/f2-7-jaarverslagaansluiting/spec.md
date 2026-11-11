# F2.7 — Jaarverslagaansluiting voor Ahold

**Status:** gespecificeerd op 7 november 2026; brononderzoek voor 2025/2024 uitgevoerd
en op 7 november aangevuld met het lokale PDF-bronpakket en de visuele controle.
Eigenaarcontroles op 7 november akkoord; de voorwaarde is vervuld voor 2025/2024.
Zie het [verslag](implementation/report.md). Besluit 7 november: voor
leases is de betaling inclusief rente verplicht en de afzonderlijke hoofdsom V*; zie de
[canonical-validatie](../../../../project/aimm_canonical_validatie.md#jaarverslagaansluiting-7-november-2026).
Volledige F2.7-acceptatie is niet geclaimd.
**Plan:** [plan van aanpak §5, F2.7](../../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import).
**Bronnen:** [canonical-validatie §2–§4](../../../../project/aimm_canonical_validatie.md),
[MVP: lokale bedrijfsdata](../../../../project/aimm_mvp.md#lokale-bedrijfsdata-als-analysebron)
en [F2.7-proef](../f2-7/spec.md).

## Resultaat

De vier open mappings voor Ahold zijn onderzocht tegen het officiële jaarverslag:
D&A, schuld met/zonder leases, capex en leaseaflossingen. Per begrip staat vast
welke bron en definitie bruikbaar zijn, welke omzetting nodig is en welke perioden
daadwerkelijk zijn gecontroleerd. Een niet-passend leveranciersveld mag worden
afgewezen; een aantoonbare documentbron is een geldige uitkomst.

Dit is een onderzoeks- en documentatieopdracht. De uitkomst wordt bij de bestaande
eigenaar vastgelegd: `project/aimm_canonical_validatie.md`. Er komt geen tweede
veldcatalogus. Het resultaat vormt de bouwbasis voor de latere normalisatie van
`fundamentals`; deze opdracht bouwt die normalisatie niet.

## Afbakening en bronpakket

- Onderwerp: Ahold Delhaize, `AD.AS`, ISIN `NL0011794037`. Verifieer deze identiteit
  in beide bronnen voordat waarden worden vergeleken.
- Sluit eerst boekjaar 2025 aan, het jaar van de open bevindingen in de
  canonical-validatie. Controleer dezelfde mappings ook voor boekjaar 2024 om een
  toevallige getalsmatige overeenkomst te herkennen. Gebruik geconsolideerde,
  gerapporteerde cijfers en de werkelijke 52/53-wekenperioden en balansdatums.
- Gebruik het officiële jaarverslag over 2025, inclusief de toelichtingen en
  vergelijkende cijfers. Raadpleeg het verslag over 2024 wanneer dat nodig is om
  oorspronkelijke cijfers, herwerkingen of een definitiewijziging te onderscheiden.
  Een persbericht of zoekresultaat is geen vervanging voor de vereiste toelichting.
- Hergebruik het bewaarde EODHD-antwoord uit de canonical-validatie
  (`artifacts/eodhd-validatie/raw/`) of een herleidbare F2.6-levering. Controleer eerst
  of het bestand beschikbaar is en welke revisie het bevat; een oud pad bewijst
  geen beschikbare bron. Verwijs naar import-ID indien aanwezig, ophaaltijd,
  inhoudshash en exact JSON-pad inclusief periode.
- Ontbreekt de levering, gebruik dan één gerichte `fundamentals`-import via het
  bestaande Evidence-importpad in een geïsoleerde instantie. Leg requests en
  kosten vast. Geen brede herimport of nieuwe leveranciersadapter nodig voor deze
  opdracht. Een nieuw antwoord is een nieuwe revisie; verschillen met de eerdere
  bevindingen blijven herkenbaar.
- Download ontbrekende jaarverslagen van de officiële bedrijfswebsite. Leg URL,
  titel, verslagjaar, bekende publicatiedatum, ophaaltijd en SHA-256 vast. Lees via
  de bestaande tekstextractie of `pdftotext`; controleer bij onduidelijke tabellen
  ook de visuele PDF. Noteer fysieke PDF-pagina én gedrukt paginanummer indien aanwezig.

Zoeken in passages is geen voorwaarde: de beschikbare leesweergave of lokale
tekstextractie volstaat. Deze proef valideert twee boekjaren, niet automatisch de
vijf boekjaren en acht kwartalen uit de minimale gegevenslijst. Leg het nog niet
onderzochte bereik expliciet vast; extrapoleer geen bevestiging naar dat bereik.

## Te beantwoorden aansluitvragen

De veldnamen hieronder zijn kandidaten uit de eerdere bevindingen, geen goedgekeurde
mapping. Gebruik in het resultaat de werkelijk aangetroffen volledige JSON-paden.

| Begrip | Vereiste aansluiting |
|---|---|
| D&A (`afschrijvingen_amortisatie`) | Onderscheid afschrijvingen op materiële activa, amortisatie en gebruiksrechten. Controleer of bijzondere waardeverminderingen of andere correcties in het leveranciersveld zitten. Verklaar het verschil tussen `depreciationAndAmortization`, `reconciledDepreciation` en kasstroomveld `depreciation`; kies op definitie én bedragen. |
| Schuld (`bruto_schuld_zonder_leases`, `leaseverplichtingen`) | Sluit kortlopende en langlopende financiële schuld en leaseverplichtingen afzonderlijk aan. Beoordeel `shortTermDebt`, `longTermDebt`, `shortLongTermDebtTotal` en `capitalLeaseObligations`. Toon de opbouw met/zonder leases; trek geen leases af van een bedrag dat ze al uitsluit. Nettoschuld is geen vervanging voor bruto schuld. |
| Capex (`capex_totaal`) | Sluit de kasuitgaven voor materiële en immateriële activa aan op `capitalExpenditures`. Onderscheid bruto/netto kasuitgaven, opbrengsten uit desinvesteringen, overnames en niet-contante toevoegingen zoals nieuwe leases. Leg het teken en de omzetting naar volle euro's vast. |
| Leasebetalingen (besluit 7 november) | Verplicht (V): sluit de betalingen op leaseverplichtingen inclusief rente aan op de financieringskasstroompost. Gebruik niet het ruimere totaal van alle leasekasuitgaven; daarin zitten uitgaven die al in de operationele kasstroom zijn verwerkt. Verplicht voor berekeningen die de splitsing nodig hebben (V*): identificeer de aflossing van de leasehoofdsom (`leaseaflossingen`) afzonderlijk van leaserente en nieuwe leaseverplichtingen. Bewijs een eventueel leveranciersveld; `otherCashflowsFromFinancingActivities` is zonder uitsplitsing geen leasebetaling of -aflossing. Als EODHD geen passende post levert, wijs de exacte documentpost aan. |

## Op te leveren vastlegging

Werk de bestaande bevindingen en de open voorwaarde in de canonical-validatie bij.
Bewaar eerdere waarnemingen als gedateerde historie wanneer een nieuwe bronrevisie
iets corrigeert. Bewaar de numerieke aansluitingstabel met leverancierswaarden in
`artifacts/f2-7-jaarverslagaansluiting/`; verwijs vanuit de canonical-validatie naar
dit bewijs. De tabel bevat per begrip en boekjaar:

| Vastleggen | Inhoud |
|---|---|
| Identiteit en periode | Catalogussleutel, boekjaar en echte begin/einddatum of balansdatum |
| Documentbewijs | Bronrevisie, pagina, toelichting/tabel, postnaam, gerapporteerde waarde, schaal en valuta |
| Leveranciersbewijs | Leveringsrevisie, volledig JSON-pad, ruwe waarde en de beweerde periode; expliciet ontbrekend waar van toepassing |
| Aansluiting | Economische definitie, betrokken componenten, rekenregel, teken-/schaalomzetting, uitkomst en verschil |
| Verschilverklaring | Definitie, periode, herwerking of afronding; onverklaard blijft onverklaard |
| Mappingbesluit | Direct bruikbaar, bruikbaar na expliciete afleiding, documentbron nodig, of onopgelost; met reden en geldigheidsbereik |

Reken met decimalen. Bepaal afrondingstoleranties vanuit de precisie van de bron;
een tolerantie mag geen definitieverschil verbergen. Gelijke bedragen zonder
gelijke betekenis bewijzen geen mapping. Een afleiding heeft bronverwijzingen voor
alle componenten; bepaal geen onbekende post als onverklaarde sluitpost.

Een kort `implementation/report.md` in deze feature-map verwijst naar de inhoudelijke
uitkomst en registreert bronversies, uitgevoerde controles, commando's, exitstatussen,
logpaden en open punten. Maak dat verslag bij uitvoering, niet als vooraf ingevuld bewijs.
De [todo](../../../../project/aimm_todo.md) blijft de enige afvinkbare voortgangslijst.

## Meetbare acceptatie

1. Alle vier groepen zijn voor 2025 én 2024 onderzocht. Elke aansluiting heeft de
   bronlocaties, periode, eenheid, definitie, vergelijking en een gemotiveerd besluit.
2. Een andere lezer kan vanuit de aangewezen PDF-pagina's en lokale JSON-paden de
   vergelijking narekenen. Bronrevisies en afrondingsverschillen zijn expliciet.
3. Links en verwijzingen zijn gecontroleerd. Alleen Markdown gewijzigd betekent volgens
   de [testafspraak](../../../../.claude/rules/testing.md) geen producttestruns. Geslaagde
   tests van de bestaande volledigheidscontrole vervangen deze broncontrole niet.

## Beoordeelbare acceptatie

4. Voor ieder verplicht (V) begrip bestaat een bewezen leveranciersmapping/afleiding
   of een exact aangewezen documentbron. Een onderbouwde afwijzing van een EODHD-veld is
   toegestaan; een onopgelost verschil of ontbrekend noodzakelijk documentbewijs sluit
   het punt niet. Na het leasebesluit van 7 november is de afzonderlijke leasehoofdsom
   V\*: blijft die onbekend, dan blokkeert dat alleen de berekeningen die de hoofdsom
   nodig hebben, niet dit punt. De hoofdsom krijgt geen nulwaarde of afgeleide waarde.
5. De canonical-validatie benoemt welke open mappings zijn opgelost en voor welk
   bereik. Niet onderzochte kwartalen/jaren blijven onbevestigd. `E→D` en
   `document_confirmed` worden niet algemeen opgeheven door deze beperkte proef.
6. Eventuele gevolgen voor catalogus, periodemapping en normalisatie zijn concreet
   beschreven voor de volgende bouwopdracht, zonder ze alvast in productcode toe te passen.

## Beschermde invarianten

- Ontbreekt toegang of is een noodzakelijke passage niet leesbaar, leg de precieze
  lacune vast. Geen verzonnen bron, nulwaarde of bevestiging. De betrokken aansluiting
  blijft dan open.
- Ruwe leveranciersantwoorden, echte bronbestanden, extracties en numerieke vergelijkingen
  met leverancierswaarden blijven buiten Git, onder `artifacts/`. In de bijgehouden
  canonical-validatie staan de mappingbesluiten, herkomstverwijzingen en uit openbare
  jaarverslagen afgeleide toelichting; geen gekopieerde leveranciersdataset. Leg in het
  verslag vast waar het bronpakket behouden is voor de inhoudelijke beoordeling.
- Geheimen komen niet in documenten, URL's of logs.
- De bestaande import- en leespaden blijven ongewijzigd. De werkinstantie wordt niet
  gewijzigd; toegang tot `aimm-dev` is niet nodig voor deze opdracht.
- Geen migraties, dependencies of beschermde paden uit `.ai/loop.json` wijzigen.

## Acceptatietest eigenaar

Erwin beoordeelt de vier mappingbesluiten en de resterende beperkingen aan de hand
van de tabel en de bronlocaties. Daarbij voert hij twee dossiercontroles uit:

- **Narekening:** kies één bestaande aansluiting met PDF-revisie en pagina, betrokken
  JSON-paden, ruwe waarden en componenten. Reken de vastgelegde teken- en schaalomzetting
  en rekenregel na. Verwacht: dezelfde uitkomst en hetzelfde verschil; een resterend
  verschil heeft een verklaring vanuit de aangewezen bronnen.
- **Afwijzing of bronlacune:** kies één afgewezen kandidaat of een aansluiting met een
  ontbrekende noodzakelijke passage. Gebruik bestaand dossierbewijs of een expliciet
  als controle gemarkeerde kopie; wijzig het bronbewijs niet. Verwacht: de afgewezen
  kandidaat krijgt geen bevestigde mapping. Zonder noodzakelijk documentbewijs blijft
  de aansluiting open en de voorwaarde onvervuld voor dat begrip en bereik.

Leg de gekozen controles en zijn uitkomst vast in het bestaande verslag wanneer die
er zijn; neem acceptatie niet aan op grond van een merge. Pas daarna kan de betreffende
jaarverslagvoorwaarde als vervuld worden vastgelegd, met het gecontroleerde bereik.
De overige F2.7- en fase-2-criteria worden daarmee niet automatisch afgevinkt.

## Buiten deze opdracht

- Financiële normalisatie implementeren, cataloguscode wijzigen of import-linter uitbreiden.
- Snapshots, bronselecties, handmatige correcties, API-routes of schermen bouwen.
- Alle historische perioden of andere ondernemingen aansluiten; nieuwe analyseberekeningen maken.
- Zoekfunctionaliteit, OCR, automatische tabelinterpretatie of een onderzoeksframework bouwen.

Deze documentatieopdracht vraagt geen applicatierelease of deploy.
