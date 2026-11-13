# F2.6 importknop — Bedrijfsdata importeren vanuit het dossier

**Sluit:** het doel van fase 2 ("lokale bedrijfsdata van de leverancier") in gebruik; voorwaarde
voor opdracht 4 (afsluiting fase 2) in de [todo](../../../../project/aimm_todo.md).
**Status:** keuzes en uitbreiding na triage akkoord door de eigenaar; klaar voor de lus van PromptManager.
**Besluit:** Erwin, 13 november 2026: eerst een importknop, dan de afsluiting van fase 2. Dit
herziet het besluit "Geen importknop in de UI" uit de
[F2.6-opdracht](../../../../project/opdrachten/f2.6-eodhd-import.md) (Scope 7).
**Aanvullend besluit:** na de triage koos de eigenaar voor één hoofdactie met voortgang en
herstel, plus het bevestigen van bestaande ESEF-periodevoorstellen vanuit het dossier.
**Bronnen:** [README → Bedrijfsdata](../../../../README.md), [techstack → Leveranciersimport en lokale
opslag](../../../../project/aimm_techstack.md#leveranciersimport-en-lokale-opslag),
[ARCHITECTURE → Bedrijfsdata](../../../../ARCHITECTURE.md#bedrijfsdata-importeren-en-lokaal-analyseren),
[MVP → Lokale bedrijfsdata](../../../../project/aimm_mvp.md#lokale-bedrijfsdata-als-analysebron).
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Aanleiding

Fase 2 belooft lokale bedrijfsdata van de leverancier in het aandelendossier. Importeren kan
alleen via de CLI (`aimm import eodhd`, `aimm import esef`); de acceptatie gebeurde in
wegwerpprojecten. Op `aimm-dev` heeft het echte Ahold-dossier daardoor geen bedrijfsdata, en de
eigenaar kan die vanuit het dossier niet ophalen. De sectie **Bedrijfsdata** toont per dataset
alleen "Nog niet geïmporteerd".

## Strategische richting

De eigenaar vult een nieuw Ahold-dossier vanuit de webinterface: bevestig de rapportage-identiteit,
start één importreeks en bevestig daarna de benodigde boekjaarperioden in **Bevestiging**.
Losse knoppen blijven beschikbaar voor gericht bijwerken. Dit verbindt gegevens ophalen met feiten controleren,
binnen fase 2 en vóór de financiële analyse in fase 3. Een geslaagde import bewijst opslag,
niet dat alle benodigde financiële gegevens beschikbaar en gecontroleerd zijn.

Evidence bewaart de ruwe leveringen, feiten en herkomst volgens de bestaande importregels.
Deze bronhistorie ondersteunt later reproduceerbare analyses en herbeoordelingen. De knop
zelf vormt geen moat; de blijvende verbinding met aannames, beslissingen en uitkomsten
moet in latere bouwstappen ontstaan.

**Aanname:** de importstatus, korte uitleg en verwijzing helpen de eigenaar herkennen welke
gegevens verdere controle vragen. De acceptatietest controleert deze overgang; zij bewijst
geen financiële volledigheid. Het grootste risico is dat importsucces als analysegereedheid
wordt gelezen. Hergebruik daarom de bestaande gegevenscontrole en voeg geen nieuwe
validatieregels of controlescherm toe.

## Keuzes

De eerste vier importkeuzes zijn op 13 november 2026 goedgekeurd. De eigenaar koos daarna
voor gegevenscontrole en stemde na triage in met de hoofdactie, herstel en kalenderstap.
De keuzes hieronder beschrijven de gezamenlijk afgesproken eindtoestand.

1. **Welke imports.** De hoofdactie **Alle bedrijfsdata importeren** voert achtereenvolgens
   `eod`, `div`, `splits`, `fundamentals` en ESEF uit. Een knop per EODHD-dataset en voor ESEF
   blijft beschikbaar. Beide importpaden bestaan al in de CLI; hun regels blijven gelijk.
2. **Sleutel.** De API gebruikt de EODHD-sleutel die hij al heeft voor zoeken bij het aanmaken
   (F2.1) ook voor deze import. Geen nieuwe dienst krijgt de sleutel; hij komt nooit in de browser,
   logs of antwoorden. Zonder sleutel zijn de EODHD-knoppen uitgeschakeld met de reden; ESEF
   heeft geen sleutel nodig. De hoofdactie verwerkt beschikbare onderdelen en toont de overige
   als geblokkeerd, zonder een volledige geslaagde import te melden.
3. **Synchroon.** Het verzoek wacht op de import. **Aanname:** de begrensde imports zijn bruikbaar
   zonder achtergrondtaak; de live-proef registreert hun werkelijke looptijd. De bestaande lock
   houdt overlappende imports tegen; een tweede import tegelijk geeft `409` met "Er loopt al een
   import". De browser wacht op elk antwoord voordat hij de volgende import start. Geen
   achtergrondtaak, samengestelde serverjob of nieuwe opslag voor importreeksen.
4. **Geen geforceerde import in de UI.** De knop volgt de actualiteitsregel van de CLI. Een
   actuele EODHD-dataset haalt niets op en meldt dat. ESEF controleert altijd eerst het register,
   zodat een nieuwe rapportage wordt ontdekt, en downloadt alleen rapportages die niet actueel
   zijn. Geforceerd opnieuw ophalen blijft de CLI (`--force`).
5. **Van import naar gegevenscontrole.** Een link vanuit Bedrijfsdata leidt naar **Bevestiging**
   van hetzelfde dossier. Korte uitleg maakt duidelijk wat importsucces betekent; de bestaande
   controle bepaalt welke gegevens bruikbaar zijn, ontbreken of aandacht vragen.
6. **Kalender bevestigen.** De bestaande ESEF-periodevoorstellen worden lokaal gelezen en in
   Bevestiging aangeboden. De eigenaar geeft elk gekozen boekjaar een label en bevestigt het
   expliciet. Alleen dan wordt een periode toegevoegd; importeren vult geen kalender in.

## Datadekking

De interface toont bij elke import het onderstaande bereik, met de werkelijk opgeslagen
perioden voor zover de bestaande lokale gegevens die leveren. Ontbrekende historie blijft
zichtbaar in Bevestiging. De interface belooft geen volledige analyse-invoer.

| Onderdeel | Bestaande import en begrenzing |
|---|---|
| EODHD `eod` | Koerswaarnemingen over de laatste vijf jaar tot de importdatum. |
| EODHD `div` | Dividenden vanaf 1 januari 2016; geen uitbreiding van het bestaande request. |
| EODHD `splits` | De door de leverancier geleverde splitsingen, zonder periodefilter. Een geldige lege lijst betekent geen splitsingen. |
| EODHD `fundamentals` | De bestaande levering zonder periodefilter, met normalisatie van de ondersteunde financiële begrippen en aandelenstanden. De aanwezige jaar- en kwartaalperioden hangen af van de levering. |
| ESEF | De laatste vijf beschikbare afgesloten boekjaren binnen het bestaande registervenster van zes jaar tot gisteren, met de nieuwste rapportage per periode-einde. De adapter bewaart geselecteerde xBRL-JSON-inhoud en genormaliseerde feiten, niet het volledige rapportpakket. |

Dit bereik omvat geen automatische download van alle jaarverslagen of kwartaalrapporten.
Normalisatie van een ondersteund begrip garandeert niet dat elke vereiste periode aanwezig is.
Alleen Bevestiging beoordeelt de beschikbare invoer volgens de bestaande regels.

## Resultaat

1. **API.** Twee wijzigende routes onder het effect: import van één EODHD-dataset en import van
   de ESEF-rapportages. Ze roepen dezelfde use-cases aan als de CLI (`import_eodhd`,
   `import_reports`), met dezelfde lock, actualiteitsregel en foutvertaling: geen geldige
   identifier van de bron `422` met de reden, lopende import `409`, onbereikbare leverancier `503`
   zonder sleutel of payload, onbekend effect `404`, onbekende dataset `422`. Een misvormde
   levering eindigt als mislukte import met reden, nooit als HTTP 500; de laatste geldige
   levering blijft staan. Het EODHD-antwoord is de nieuwe status van de dataset. Het
   ESEF-antwoord geeft per rapportage de uitkomst: geslaagd, actueel of mislukt met reden.
   Geslaagde rapportages en de vorige geldige levering van een mislukte rapportage blijven
   staan; er komt geen transactie over alle rapportages en geen nieuwe statusopslag. Een lege
   selectie is geen geslaagde import maar een melding dat het register geen rapportages gaf.
   De dataset staat in het pad; de routes hebben geen body. Ze volgen het toegangscontract
   voor POST zonder body: zonder geldige toegang `401`, met sessiecookie zonder juiste Origin
   `403`. Elke afwijzing komt vóór lock, leveranciersrequest of schrijfactie.
   Een lokale `GET /api/v1/securities/{security_id}/reports` ontsluit de opgeslagen
   ESEF-selectie via `company_reports`, met de lokaal bekende laatste importpogingen per
   rapportage uit Evidence. Toon laatste geldige levering en laatste fout afzonderlijk.
   Dit ondersteunt herladen en herstel uit Resultaat 7; de route leest geen register en
   introduceert geen nieuwe selectieregel of statusopslag. Onbekende effecten geven `404`;
   een ontbrekende ESEF-identifier geeft `422` met reden, zonder externe request.
2. **Dossier en importreeks.** Bedrijfsdata toont als hoofdactie **Alle bedrijfsdata importeren**,
   de vijf onderdelen met hun bereik en een knop **Importeren** per onderdeel. De browser
   roept de twee routes uit Resultaat 1 achtereenvolgens aan, zonder extra batchroute. De
   bestaande serverlock geldt per import; er komt geen lock of transactie over de hele reeks.
   Tijdens de reeks zijn alle importknoppen in dit dossier uitgeschakeld. De actieve rij
   toont **Importeren…**; andere rijen wachten of tonen hun uitkomst. Toon **Afgehandeld: N van 5**,
   zonder tijdschatting of percentage dat succes suggereert.

   Elke rij toont daarna ophaaltijd, uitkomst, aantal feiten en actualiteit of de foutreden.
   ESEF toont bovendien de uitkomst per rapportage; gedeeltelijk succes blijft zichtbaar.
   Een lege ESEF-selectie krijgt de melding uit Resultaat 1 en telt niet als geslaagd.
   Na afloop vat de interface alle vijf uitkomsten samen als geslaagd, actueel, deels mislukt,
   mislukt of geblokkeerd. Onzekere uitkomsten volgen Resultaat 7. Alleen als alle onderdelen
   geslaagd of actueel zijn, mag de samenvatting melden dat de afgesproken import is afgerond.
   Geen melding stelt dat alle analyse-invoer of documenten daarmee beschikbaar zijn.

   Een onafhankelijke leveranciersfout, misvormde levering of ontbrekende voorwaarde voor één
   bron houdt de overige onderdelen niet tegen. Een ontbrekende sleutel of bronidentifier
   wordt als geblokkeerd met reden getoond, zonder importrequest voor dat onderdeel.
   Bevestig vooraf geen identiteit automatisch. Bij een ontbrekende ESEF-identifier opent
   **Rapportage-identiteit zoeken** de bestaande zoekactie onder **Gegevens** van hetzelfde
   dossier, zonder automatisch te zoeken of iets op te slaan. Na expliciet bevestigen worden
   de importmogelijkheden opnieuw bepaald. De hoofdactie is beschikbaar zodra minstens één
   onderdeel importeerbaar is; anders toont zij de benodigde voorbereiding.

   **Mislukte onderdelen opnieuw proberen** start alleen de mislukte of gedeeltelijk mislukte
   onderdelen uit de laatste reeks waarvoor de voorwaarden nu kloppen. Een inmiddels
   hersteld geblokkeerd onderdeel kan daarin ook worden meegenomen. De knop benoemt welke
   onderdelen zij gaat proberen. Geslaagde en actuele onderdelen worden niet opnieuw gestart.
   Los **Opnieuw proberen** blijft per rij beschikbaar. Herstel gebruikt nooit `force`;
   ESEF controleert opnieuw het register en downloadt alleen niet-actuele rapportages.
   Eerdere geldige leveringen en de uitkomsten van andere onderdelen blijven behouden.

   Een `401`, onbekend effect (`404`), lopende import (`409`) of onzekere afloop stopt de reeks;
   niet gestarte onderdelen blijven als niet uitgevoerd zichtbaar. Een `401` vraagt opnieuw
   ontgrendelen en herhaalt geen POST. Een `409` toont de reden en biedt een lokale
   statuslezing aan. De interface geeft leveranciersfouten als leveranciersfout weer; een
   import-`503` wordt niet standaard een databasefout. Na sluiten of herladen start de browser
   geen reeks opnieuw: hij leest eerst de lokale status en wacht op een nieuwe expliciete actie.
3. **Gegevenscontrole.** Bedrijfsdata toont de link **Gegevens controleren** naar het bestaande
   dossieronderdeel **Bevestiging** (`#bevestiging`), ook na een geslaagde import of een melding
   dat de dataset actueel is. De link blijft binnen hetzelfde aandeel. Toon daarbij deze uitleg:
   "Een geslaagde import betekent dat AIMM gegevens heeft opgeslagen. Controleer in Bevestiging
   welke gegevens bruikbaar zijn of aandacht vragen." Het label van `fundamentals` zegt niet
   langer **alleen ruwe levering**: de bestaande import normaliseert er financiële waarnemingen
   uit, die Bevestiging gebruikt. Bij het volgen van de link na een geslaagde import toont
   Bevestiging de opnieuw gelezen lokale gegevens, zonder de dossierpagina handmatig te
   herladen. De bestaande controle bepaalt de uitkomst; ontbrekende perioden krijgen de
   kalenderstap uit Resultaat 8, andere onvolledige invoer behoudt het bestaande gedrag.
   De link zelf slaat niets op, start geen import en maakt geen bronkeuze of snapshot.
4. **Gedrag blijft.** Lezen blijft lokaal en start nooit een import. De CLI blijft werken zoals nu.
5. **Documentatie.** README (Bedrijfsdata, ESEF-import en boekjaarkalender), ARCHITECTURE
   (Bedrijfsdata en Evidence) en de
   toelichting bij de sleutel in `compose.yaml` noemen de importknop. De README-rij van
   `fundamentals` noemt de normalisatie in plaats van "Alleen de ruwe levering". Zoek met `grep`
   in actuele documentatie andere plekken die "alleen via de CLI" of "geen importknop" zeggen
   en werk ze bij; historische besluiten en bewijsverslagen blijven ongewijzigd.
6. **Live-proef.** `scripts/verify-f2.6-live.sh` doorloopt de hoofdactie, voorbereiding en
   kalenderbevestiging via de browser en de HTTP-routes, niet via de CLI. Het behoudt de droge run tegen de
   nepleverancier, de telling van data-requests uit de importregistratie en de sleutelcontrole.
   Het rapporteert het quotumverbruik via `/api/user` afzonderlijk, met de tellerstanden en
   bijbehorende datums vóór en na de proef. De echte run maakt via de bestaande HTTP-route
   een nieuw Ahold-dossier met ISIN `NL0011794037` en alleen `eodhd: AD.AS` aan. Het script
   zet geen ESEF-identifier of kalender vooraf klaar en importeert nog geen waarden.
   De echte browserdoorloop volgt de Acceptatietest eigenaar, stappen 3–8. De vaste referenties
   zijn kandidaat LEI `724500C9GNBV20UYRX36`, boekjaarlabel `2025`, de ESEF-periode van
   `2024-12-30` tot en met `2025-12-28` en rapportage `23719` in de bronverwijzing.
   De EODHD-koppelsleutel blijft leeg. De verwachte `netto_omzet` uit die rapportage is
   `92352000000` EUR, gelijk aan de `92352` miljoen EUR uit `scripts/verify-esef-live.sh`.
   Bevestiging toont dit met de bestaande bedragweergave als `92.352.000.000 EUR`, eventueel
   met nuldecimalen. De proef vergelijkt de bronwaarde numeriek, zonder afronding of een
   nieuwe omzetting naar miljoenen. Het script bewaart de lokale toestand vóór en na de
   expliciete kalenderbevestiging.

   De droge browserrun hergebruikt de bestaande ESEF-fixtures uit de integratietests.
   Stel alleen in het geïsoleerde API-proces van die proef via de bestaande `Runtime`-injectie
   een rapportagebron met neptransport samen; voeg geen productieconfiguratie of testmodus toe.
   Zo bewijst de droge run dezelfde vijfdelige importreeks, identiteitsstap
   en kalenderstap zonder echte bronrequests. Een aanvullend leeg geval houdt geen kalender
   of voorstellen over en toont de verklaring uit Resultaat 8. Het script bewaart log en
   screenshots vóór de databasewissel naar de echte run. Voor de browser hergebruikt het
   de e2e-image en `scripts/browser-state.mjs`; er komt geen aparte browseromgeving.
7. **Wachten en onzekere afloop.** De importclient gebruikt afzonderlijke wachttijden:
   120 seconden voor één EODHD-import en 600 seconden voor één ESEF-import, in plaats van de
   standaard tien seconden. Stel in `frontend/next.config.ts` de bestaande optie
   `experimental.proxyTimeout` in op `660_000` milliseconden. Zo kan de Next.js-rewrite het
   langste importverzoek doorsturen zonder eerder af te breken dan de browser. De standaard
   wachttijd van andere clientrequests blijft tien seconden; er komt geen aparte proxyroute.
   Dit zijn wachttijden, geen gegarandeerde maximumlooptijden van de server. Het log van de
   live-proef vermeldt de looptijd per dataset en voor ESEF als geheel.
   Bij een time-out, verbroken verbinding of onleesbaar antwoord op een POST meldt de interface
   **Uitkomst onbekend**. Zij leest eerst de lokale dataset- of rapportagestatus opnieuw;
   een oude geslaagde import mag niet als succes van de nieuwe poging gelden. Toon de bekende
   ophaaltijd en uitkomst; onduidelijke onderdelen blijven onbekend. Een mislukte statuslezing
   blijft een fout met **Status opnieuw lezen**, zonder nieuwe POST. Pas na een geslaagde
   statuslezing kan de eigenaar expliciet opnieuw importeren. Als de server nog importeert,
   blijft `409` mogelijk: toon de reden en bied opnieuw de lokale statuslezing aan.
   De interface voert geen automatische POST-retry of voortdurende polling uit.
   De reeks stopt bij onzekere afloop volgens Resultaat 2; dit annuleert het serververzoek
   niet. De server kan de bestaande importlock nog vasthouden.
8. **Kalenderstap in Bevestiging.** Twee HTTP-routes onder het effect ontsluiten de bestaande
   use-cases: `GET /api/v1/securities/{security_id}/fiscal-calendar` leest `fiscal_calendar`
   (kalender, voorstellen en ontbrekende bron); `POST` op hetzelfde pad bevestigt één voorstel
   met de bestaande `record_fiscal_period`-logica. GET leest uitsluitend lokaal en schrijft niets.
   POST volgt het bestaande toegangscontract voor JSON: `401` zonder geldige toegang,
   `403` bij een sessiecookie zonder juiste Origin en `415` bij een onjuist mediatype.
   Een onbekend effect geeft `404`; ongeldige invoer geeft `422` met reden en schrijft niets.

   Bevestiging toont de nog niet vastgelegde ESEF-jaarperioden met begindatum, einddatum en
   rapportage-ID's uit `propose_fiscal_years`. Per voorstel is alleen het boekjaarlabel
   verplicht in te vullen, met **Periode bevestigen** als handeling. Leid dat label niet
   automatisch af uit een datum. De soort is `boekjaar`, de datums komen uit het gekozen
   voorstel en de bronverwijzing wordt uit de bijbehorende rapportage-ID's samengesteld.
   De POST ontvangt label en de gekozen begin- en einddatum; de server leest het actuele
   voorstel opnieuw en bepaalt zelf de bronverwijzing. De EODHD-koppelsleutel blijft leeg.
   Een verdwenen voorstel geeft `409`, zonder opslag, waarna de interface lokaal herlaadt.

   De bevestiging voegt alleen een nog niet bestaand boekjaarlabel toe. Een bestaand label
   met andere datums of een andere koppeling wordt niet vervangen: geef `409` met reden.
   Een herhaling van exact dezelfde bevestiging geeft de bestaande periode terug zonder
   nieuwe vastlegging; controleer die herhaling vóór afwijzing wegens een verdwenen voorstel.
   Evidence bewaakt dit samen met de bestaande kalendercontrole onder
   de bestaande kalenderlock; geen controle buiten de transactie gevolgd door blind schrijven.
   De bestaande regels voor duur, overlap, bron en labels blijven gelden. Een fout geeft de
   bestaande reden, zonder wijziging of gedeeltelijke opslag. Na succes worden kalender,
   voorstellen en Bevestiging lokaal opnieuw gelezen, zonder import of nieuw snapshot.

   Als de kalender leeg is, biedt de interface deze stap in plaats van uitsluitend een
   CLI-instructie. Als er geen voorstellen zijn, verklaart zij dat nog geen bruikbare
   ESEF-jaarperioden beschikbaar zijn en verwijst zij naar Bedrijfsdata of de ontbrekende
   rapportage-identiteit. Er is geen algemene kalendereditor, kwartaalinvoer of automatische
   koppeling van EODHD-perioden. De eigenaar hoeft voor het beschreven Ahold-geval geen CLI
   te gebruiken; overige lacunes blijven zichtbaar in de bestaande gegevenscontrole.

## Budget

Herstelrondes: 2

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0; `docker compose run --build --rm test` eindigt met
   exit 0.
2. Een integratietest met de bestaande nepleverancier bewijst via HTTP: een import van `eod`
   slaat feiten op en geeft de nieuwe status; een tweede aanroep op een actuele dataset haalt
   niets op; een import tijdens een lopende import geeft `409`; een effect zonder geldige
   `eodhd`-identifier geeft `422` zonder request; zonder sleutel geeft de EODHD-route een fout
   met reden en geen request; een misvormde levering geeft een mislukte import met reden, geen
   HTTP 500, en de vorige geldige levering blijft staan.
3. Een integratietest met de bestaande nepbron van de rapportagebron bewijst via HTTP: een
   ESEF-import slaat de selectie op en geeft de uitkomst per rapportage. Een herhaling met
   actuele rapportages doet één registerverzoek en geen download. Bij twee rapportages waarvan
   één faalt, toont het antwoord beide uitkomsten, zonder halve feiten van de mislukte. Een
   leeg register geeft de melding en geen geslaagde import.
4. Bestaande HTTP-grenscontroles dekken beide importroutes: zonder of met ongeldige toegang `401`;
   sessiecookie zonder of met verkeerde Origin `403`; onbekend effect `404`; onbekende dataset
   `422`. Telkens nul leveranciersrequests en nul schrijfacties. Geen aparte suite.
5. Een test bewijst dat geen antwoord, log of foutmelding de sleutel bevat.
6. Gebruik de bestaande nepleverancier om een geldige lege splitsingenlijst via HTTP te importeren.
   Verwacht: een geslaagde import met nul feiten; de levering blijft lokaal beschikbaar.
   Dit versoepelt geen validatie voor andere datasets of misvormde leveringen.
7. Een gerichte integratietest ontsluit de kalenderuse-cases via HTTP. GET levert op een nieuw
   dossier een lege kalender, na een fixture-import de ESEF-voorstellen en bij herhaald lezen
   nul leveranciersrequests en nul writes. POST bevestigt een voorstel met een expliciet label,
   bronverwijzing en lege EODHD-koppelsleutel. Herhaling geeft dezelfde vastlegging terug;
   ook twee gelijktijdige bevestigingen maken hoogstens één periode. Een ongeldig label of
   overlap geeft `422`, een bestaand afwijkend label of verdwenen voorstel `409`, zonder writes.
   Bestaande kalenderperioden en snapshots blijven bij een afwijzing ongewijzigd. Breid de
   bestaande toegangscontroles uit voor deze routes; alle afwijzingen gebeuren vóór een write.
8. De lokale rapportageroute toont de bewaarde selectie en laatste importpogingen, ook na
   een gedeeltelijke importfout en na opnieuw opbouwen van de runtime. Een geblokkeerde
   leverancier veroorzaakt geen request. De route presenteert een oude geldige levering
   niet als succes van een latere onzekere poging.

## Beoordeelbare acceptatie

- Routes alleen transport; de importregels staan op één plek, gedeeld met de CLI.
- Geen achtergrondtaak, geen nieuwe dependency, geen migratie.
- De hoofdactie, voortgang en het herstel volgen één browserflow volgens Resultaat 2;
  de losse knoppen gebruiken dezelfde importroutes en actualiteitsregels.
- Resultaat 3 en 8 hergebruiken Bevestiging en de bestaande kalenderregels. Geen tweede
  volledigheidscontrole, automatische kalenderinvoer of algemene kalendereditor.
- De wachttijden en het herstel bij onzekere afloop volgen Resultaat 7, zonder automatische
  POST-retry. De bestaande filters en bedragweergave blijven bruikbaar voor de acceptatieproef.

## Beschermde invarianten

- Een gewone leesactie roept de leverancier nooit aan.
- Eén import tegelijk; de lock en de actualiteitsregel blijven gelijk.
- De sleutel staat alleen in de omgeving van de API, nooit in web, browserbundel, logs of payload.
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd. Niet testen tegen `aimm-dev`.
- De verwijzing en gegevenscontrole doen geen leveranciersrequest en wijzigen geen bronkeuze
  of snapshot. Bestaande snapshots blijven ongewijzigd.
- Alleen **Periode bevestigen** schrijft een voorgestelde kalenderperiode; geen import,
  navigatie of leesactie schrijft automatisch perioden. Deze bevestiging vervangt geen
  bestaand label en koppelt geen EODHD-periode zonder een afzonderlijk expliciet besluit.

## Acceptatietest eigenaar

Echte bronnen lopen alleen via het live verify-script uit Resultaat 6, in een eigen
wegwerpproject, met `EODHD_API_KEY` in de omgeving. Het script doet hooguit vijf betaalde
EODHD-data-requests.

1. Draai in de worktree `sh scripts/verify-f2.6-live.sh`. Verwacht: exit 0.
2. Lees het log waarvan het script het pad meldt. Verwacht: de droge run doet nul requests
   naar de echte EODHD-leverancier. De echte run telt via de importregistratie hooguit vijf
   EODHD-data-requests. Het log vermeldt daarnaast het quotumverbruik uit `/api/user`, met
   tellerstanden en datums vóór en na; bij een dagwissel berekent het geen verschil.
3. Bekijk het begin van de echte browserrun. Verwacht: een nieuw Ahold-dossier bevat alleen
   de EODHD-identifier en nog geen imports, ESEF-identifier of kalender. Bevestiging toont
   die ontbrekende voorbereiding en is vóór de importreeks al geladen. Het script heeft
   geen verborgen kalender- of identiteitswrite gedaan.
4. Bekijk de identiteitsstap. Verwacht: **Rapportage-identiteit zoeken** opent de bestaande
   zoekactie van hetzelfde dossier. Alleen na **Zoeken** volgt bronverkeer; de browser kiest
   kandidaat `724500C9GNBV20UYRX36` en slaat die pas na **Bevestigen** op.
5. Bekijk de eerste hoofdactie **Alle bedrijfsdata importeren**. Verwacht:
   - Eén klik start `eod`, `div`, `splits`, `fundamentals` en ESEF achtereenvolgens.
     Het log en de screenshots tonen voortgang en daarna alle vijf uitkomsten.
   - Tijdens de hele reeks zijn alle importknoppen uitgeschakeld. Elke rij toont bereik,
     ophaaltijd, uitkomst en het werkelijke aantal feiten; ESEF toont ook de rapportages.
   - Een geldige lege splitsingenlijst slaagt met nul feiten. De Ahold-koersen en de
     gekozen ESEF-referentiewaarde zijn wel aanwezig. `fundamentals` heet niet meer
     "alleen ruwe levering". Geen succesmelding belooft volledige analyse-invoer.
   - Kalender en snapshots blijven door de importreeks ongewijzigd. De link
     **Gegevens controleren** en de uitleg uit Resultaat 3 zijn zichtbaar.
6. Bekijk **Gegevens controleren** en de kalenderstap. Verwacht: Bevestiging toont na de
   link de lokaal ingelezen ESEF-voorstellen binnen hetzelfde dossier, zonder paginaherlading.
   De kalender is nog leeg. De browser voert label `2025` in bij het voorstel van
   `2024-12-30` tot en met `2025-12-28` en klikt **Periode bevestigen**. Pas die handeling
   voegt het boekjaar toe, met rapportage `23719` in de bronverwijzing en zonder
   EODHD-koppelsleutel. Selecteer daarna bij **Toon** het bestaande filter **Periode 2025**;
   de standaard **Aandacht nodig** hoeft bruikbare omzet niet te tonen. Verwacht: de rij
   `netto_omzet` bevat de ESEF-bronwaarde uit Resultaat 6, in de bestaande EUR-weergave.
   Vergelijk die waarde numeriek, ook bij getoonde nuldecimalen. Navigeren, lokaal herladen
   en bevestigen veroorzaken geen leveranciersrequest,
   bronkeuze of snapshot. Controleer ook het lege fixturegeval: zonder voorstellen blijft
   de kalender leeg en toont Bevestiging de verklaring uit Resultaat 8.
7. Controleer de herhaling van **Alle bedrijfsdata importeren**. Verwacht: de vier
   EODHD-datasets zijn actueel, met ongewijzigde ophaaltijden en nul EODHD-requests. ESEF
   doet één registerverzoek en geen download. De interface toont alle uitkomsten; kalender,
   bronkeuzes en snapshots veranderen niet.
8. Controleer de herstart van `api` en `web`. Verwacht: het dossier toont dezelfde vijf
   onderdelen, rapportages en bevestigde kalender, zonder nieuwe import of leveranciersrequest.
9. Controleer het bewaarde log en de screenshots van de droge browserrun. Verwacht:
   - Een gecontroleerde fout bij `div` in de hoofdactie houdt `splits`, `fundamentals` en
     ESEF niet tegen. De samenvatting toont de fout naast de andere uitkomsten.
   - **Mislukte onderdelen opnieuw proberen** benoemt en herstelt alleen `div`. De andere
     geslaagde of actuele onderdelen krijgen geen nieuwe importrequest. Verzoekentellingen
     bewijzen dit; hun geldige leveringen blijven beschikbaar.
   - Een ontbrekende ESEF-identiteit blokkeert alleen ESEF en biedt de bestaande zoekactie.
     De hoofdactie kan beschikbare EODHD-onderdelen verwerken en meldt geen volledig succes.
   - De nepleverancier vertraagt één EODHD-importantwoord 35 seconden. Het verzoek loopt
     via de echte Next.js-rewrite; onderschep het antwoord niet alleen in de browser.
     Het log toont een geslaagd browserantwoord na meer dan dertig seconden, zonder
     voortijdige fout van browser of proxy. Gebruik de wachttijden uit Resultaat 7;
     de proef hoeft niet de volledige 120 of 600 seconden af te wachten.
   - Een nagebootste verbroken POST-verbinding geeft **Uitkomst onbekend** en eerst een
     lokale statuslezing. De reeks start geen volgende import; een oude import geldt niet
     als bewezen succes van de nieuwe poging. Het log toont geen automatische POST-retry.
     Een mislukte statuslezing biedt **Status opnieuw lezen**, zonder leveranciersrequest.
   - Een nagebootste `401` of `409` stopt de reeks. Niet gestarte onderdelen blijven
     herkenbaar als niet uitgevoerd. Na herladen begint geen reeks vanzelf opnieuw.
   Deze fout- en vertragingsgevallen gebruiken uitsluitend de nepleveranciers of
   gecontroleerd browsertransport; zij verbruiken geen echte leveranciersrequests.

Akkoord als elke stap de verwachte uitkomst heeft.

## Buiten deze opdracht

- Geforceerd opnieuw importeren en aanvullende datasets (fase 4).
- Een importknop voor fictieve effecten zonder leveranciersidentifier.
- Nieuwe validatieregels, een nieuw controlescherm, automatische bronkeuze en financiële
  berekeningen. Ook de verwijzing naar Bevestiging voegt deze functies niet toe.
- Een algemene kalendereditor, kwartaalinvoer, kalendercorrecties en automatische
  EODHD-periodekoppelingen. Alleen expliciete bevestiging van bestaande ESEF-jaarvoorstellen
  valt binnen deze opdracht.
- Achtergrondtaken, een serverjob voor de importreeks en automatisch hervatten na herladen.
- Het importeren van het echte Ahold-dossier op `aimm-dev`: dat doet Erwin na de release met de
  knop; zie de todo.
