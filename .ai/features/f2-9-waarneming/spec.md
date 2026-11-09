# F2.9 waarneming — Handmatige waarneming met documentvindplaats

**Status:** opgesteld op 9 november 2026 en dezelfde dag door Erwin akkoord bevonden, met de
vier keuzes hieronder. Tweede van drie specs
voor F2.9 (zie [Route F2.9](../.archive/f2-9-bevestiging/spec.md#route-f29)).
**Plan:** [plan van aanpak §5, F2.9](../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import).
**Aanleiding:** [MVP → Minimale datadekking](../../../project/aimm_mvp.md#minimale-datadekking-en-handmatige-aanvullingen)
(aanvullen en corrigeren als afzonderlijke handmatige waarneming; de leverancierswaarde
blijft bestaan) en [besluiten 8 en 9](../../../project/aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur)
(een bedrag telt pas met vindplaats: document, pagina of passage, en waarde; ESEF, EODHD en
documentpassage zijn onafhankelijke bronnen). [Spec 1](../.archive/f2-9-bevestiging/spec.md)
bouwde de kalender en de bevestiging met ESEF en EODHD. Een document als derde bron ontbreekt
nog, en daarmee ook de bevestiging van kwartalen, want ESEF heeft geen kwartalen.
**Bronnen:** [MVP → Documentinhoud](../../../project/aimm_mvp.md#documentinhoud-en-kwalitatief-onderzoek)
(blokkade bij een verwijzing); [canonical-validatie §4](../../../project/aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur)
punt 7 (Waarneming); [F2.4 verwijderen](../.archive/f2-4-verwijderen/spec.md);
[F2.8 tekstextractie](../.archive/f2-8-tekstextractie/spec.md);
[codestandaard](../../../.claude/rules/coding-standards.md); [testing](../../../.claude/rules/testing.md).
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager);
de voortgang staat alleen in de todo. Deze spec en [de sleutelcontrole](../.archive/verify-live-sleutelcontrole/spec.md)
wijzigen allebei `scripts/verify-f2.9-live.sh`; wie later bouwt, gaat uit van de versie op `main`.

## Keuzes ter beoordeling

1. **Elke handmatige waarneming heeft een documentvindplaats.** Een bron buiten een PDF
   (website, persbericht) wordt eerst een document: als aangeleverde tekst (F2.8) of, na de
   [URL-import](../document-url/spec.md), rechtstreeks vanaf de URL. Zo voldoet
   elke waarneming aan besluit 8 en is er één bronsoort `document`. Een waarneming zonder
   document (bron H, zoals eigen schattingen) komt pas als fase 3 haar nodig heeft.
2. **Alleen begrippen met eenheid `bedrag` of `aantal`**, dezelfde als de bestaande
   leverancierswaarnemingen. Per aandeel, verhoudingen, tekst en segmenten volgen later.
3. **Een correctie verandert de status niet.** Ze verwijst naar de betwiste waarde, die
   blijft bestaan; een verschil blijft een conflict. Kiezen gebeurt in spec 3.
4. **Een handmatige waarneming kan worden ingetrokken**, met reden, zodat een tikfout geen
   blijvend conflict geeft. Intrekken wist niets.

## Resultaat

Evidence bewaart handmatige waarnemingen per onderneming, elk met een vindplaats in een
document van het effect. De bevestiging telt het document als derde bronsoort, ook voor
kwartalen. Een document waarnaar een waarneming verwijst, wordt bij verwijderen ingetrokken
en niet gewist. De CLI legt waarnemingen vast en trekt ze in, zonder netwerk.

### 1. Handmatige waarneming

- **Velden.** Onderneming, begrip, periode uit de actuele kalender, waarde, eenheid, valuta,
  document, positie (fysieke PDF-pagina of tekstpassage, vanaf 1), reden, vastlegmoment en
  optioneel de betwiste waarde. Een ID per waarneming.
- **Periode.** Het label van een actuele kalenderperiode van de onderneming: `2025` is een
  boekjaar, `2025-Q1` een kwartaal. Bij een stroom bewaart de waarneming begin en einde van
  die periode, bij een stand alleen het einde, zoals een ESEF-waarneming. Wordt de periode
  later in de kalender gecorrigeerd, dan verschuift de waarneming niet mee; zonder passende
  periode staat ze bij de niet-gekoppelde waarden.
- **Eenheid en valuta.** De eenheid komt uit de catalogus. Bij `bedrag` is de valuta
  verplicht (drie hoofdletters); bij `aantal` is ze verboden. De waarde is het volledige
  getal, zonder schaalfactor.
- **Correctie.** `--corrigeert esef|eodhd` verwijst naar de waarde van die bronsoort voor
  hetzelfde begrip en dezelfde periode of datum in de actuele bevestiging. De waarneming
  bewaart die waarde met haar vindplaats (bronsoort, filing- of leverings-ID, bronpad en
  waarde). Geen waarde van die bron, of meer dan één verschillende: geweigerd met reden.
- **Validatie vóór opslag**, met reden en zonder opslag bij een fout: onbekend begrip of een
  begrip met een andere eenheid dan `bedrag` of `aantal`; geen getal; een negatieve waarde
  bij teken `niet-negatief`; ontbrekende, ongeldige of verboden valuta; een label dat niet in
  de actuele kalender staat; een document dat niet bij het effect hoort of is ingetrokken;
  een positie onder 1, of boven het aantal pagina's of passages als de extractie dat kent;
  een lege reden.
- **Intrekken.** Een ingetrokken waarneming telt niet meer mee in de bevestiging. Intrekken
  legt reden en moment vast; de waarneming zelf blijft bewaard. Een waarneming van een
  andere onderneming dan die van het effect, of een al ingetrokken waarneming: geweigerd met
  reden.
- **Opslag.** Een migratie voegt de tabellen voor waarnemingen en intrekkingen toe. Een
  waarneming verwijst naar haar document met een verwijzende sleutel zonder cascade, zodat
  de database het wissen van zo'n document weigert. `aimm_app` mag alleen lezen en
  toevoegen. Vastleggen vergrendelt het document, zodat een gelijktijdige verwijdering de
  verwijzing ziet.

### 2. Document als derde bron

- De bronsoorten zijn `esef`, `eodhd` en `document`. Alle documentwaarden zijn één
  bronsoort, ook uit verschillende documenten.
- **Koppelen.** Een documentstroom koppelt aan de periode met dezelfde soort, begin en einde;
  zo kunnen ook kwartalen bevestigd worden. Een documentstand koppelt aan het einde van een
  vastgelegde periode. ESEF en EODHD koppelen zoals in spec 1.
- **Status.** De volgorde van spec 1 blijft: conflict, bevestigd, één bron. Bevestigd wordt:
  minstens twee bronsoorten hebben een waarde en alle waarden zijn gelijk. Een verschil
  tussen twee documentwaarden is een conflict binnen de bron.
- **Vindplaats per documentwaarde:** bestandsnaam, `p. <n>` bij een PDF of `passage <n>` bij
  tekst, en het waarneming-ID. Bij een correctie ook de betwiste waarde met haar vindplaats.
- **Reden bij een conflict tussen bronnen:** de waarde per bronsoort, in de volgorde esef,
  eodhd, document. Zonder documentwaarde blijft de uitvoer van spec 1 letterlijk gelijk.
- De bevestiging gebruikt de niet-ingetrokken waarnemingen van de onderneming van het effect.
  Ze blijft een pure functie zonder opslag; er wordt niets gekozen.

### 3. Verwijderen wordt intrekken bij een verwijzing

- Verwijst geen enkele waarneming (ook geen ingetrokken) naar het document, dan blijft het
  gedrag van F2.4: wissen met extractie, passages en zo nodig het bestand.
- Anders wordt het document ingetrokken: bestand, extractie en passages blijven, het document
  krijgt een intrekmoment. Het staat nog in het dossier, met de status ingetrokken, en blijft
  te openen en te lezen. Opnieuw verwijderen verandert niets.
- Hetzelfde bestand opnieuw toevoegen aan hetzelfde aandeel geeft het bestaande, ingetrokken
  document terug (zoals nu bij een dubbel bestand).
- HTTP: `DELETE` geeft `204` bij wissen en `200` met het document bij intrekken.
  `DocumentResponse` krijgt het intrekmoment (leeg bij een actief document). OpenAPI en de
  gegenereerde typen volgen.
- Frontend: de bevestigingsvraag noemt dat een document met verwijzingen wordt ingetrokken.
  Na intrekken meldt het dossier dat, en toont het document als ingetrokken, zonder knop
  Verwijderen.

### 4. Bediening (CLI)

- `aimm waarneming vastleggen <effect-id> --begrip <sleutel> --periode <label> --waarde
  <getal> [--valuta <code>] --document <document-id> --positie <n> --reden <tekst>
  [--corrigeert esef|eodhd]`: toont het ID en de vastgelegde waarneming.
- `aimm waarneming intrekken <effect-id> <waarneming-id> --reden <tekst>`.
- `aimm bevestiging` toont de documentwaarden zoals in §2.
- Onbekend effect of ongeldige invoer: een niet-nulle exitstatus met de reden. Geen
  leverancier- of registerrequest.

### 5. Documentatie

- De README beschrijft de twee nieuwe commando's.
- De canonical-validatie §4, punt 7, noemt dat Evidence handmatige waarnemingen met
  documentvindplaats opslaat.

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0 (`LAAG 1 GESLAAGD`);
   `docker compose run --build --rm test` eindigt met exit 0; de controles uit
   `sh scripts/verify-select.sh` eindigen met exit 0.
2. **Vastleggen** (integratie): een stroom over een boekjaar, een stroom over een kwartaal en
   een stand worden opgeslagen en teruggelezen, met document, positie en reden. Elk
   weigergeval uit §1 geeft een niet-nulle exitstatus met reden en schrijft niets; ook
   `--corrigeert eodhd` zonder EODHD-waarde voor die periode.
3. **Bevestiging** (puur, synthetische waarden):
   - EODHD 100 en document 100 voor een kwartaal geeft bevestigd;
   - alleen een documentwaarde geeft één bron;
   - ESEF 100, EODHD 101 en document 100 geeft conflict, met de drie waarden in de reden;
   - twee documentwaarden 100 en 99 geeft conflict binnen de bron;
   - een ingetrokken waarneming telt niet mee;
   - een documentstroom over 1 januari tot en met 31 december 2025, met boekjaar 2025 tot en
     met 28 december in de kalender, is niet gekoppeld;
   - de bestaande gevallen van spec 1 geven dezelfde uitkomst en dezelfde redentekst.
4. **Verwijderen** (integratie):
   - een document zonder verwijzing wordt gewist, zoals in F2.4;
   - een document met een (ook ingetrokken) waarneming wordt ingetrokken: `DELETE` geeft
     `200`, document, passages en bestand blijven, de lijst toont het intrekmoment;
   - `DELETE` op de documenttabel als `aimm_app` faalt bij een verwijzing;
   - gelijktijdig vastleggen en verwijderen van hetzelfde document: er bestaat nooit een
     waarneming zonder document.
5. **Leespad:** `aimm bevestiging` met geblokkeerd netwerk geeft dezelfde uitvoer en nul
   requests, ook met documentwaarden.
6. Import, normalisatie en de volledigheidscontrole blijven ongewijzigd groen;
   `CATALOG_VERSION` blijft 4.
7. **Live-proef:** `scripts/verify-f2.9-live.sh` is uitgebreid volgens de Acceptatietest
   eigenaar hieronder. Zonder `EODHD_API_KEY` weigert het nog steeds met exit 2 zonder iets te
   starten.

## Beoordeelbare acceptatie

- Waarnemingen, intrekkingen en de verwijderblokkade horen bij Evidence; Securities levert
  alleen het effect en de onderneming. De CLI delegeert aan use-cases (Securities-patroon).
- Er wordt geen periode uit datums afgeleid: een waarneming krijgt haar periode uit de
  kalender, en koppelen gebeurt op exacte datums.
- De verwijderblokkade staat op één plek in de use-case, met de verwijzende sleutel als
  vangnet in de database.
- Tests toetsen onderscheidend gedrag (validatie, koppeling, status, blokkade,
  gelijktijdigheid), geen implementatiedetails.

## Beschermde invarianten

- Leveranciers- en ESEF-waarnemingen veranderen niet; een correctie wijzigt geen bronwaarde.
- Onbekend blijft onbekend: geen nul, standaardvaluta of afgeleide periode.
- Geen keuze, snapshot of wijziging van de volledigheidscontrole.
- Schema `evidence` blijft alleen toevoegen, behalve het bestaande wissen van een document
  zonder verwijzing (F2.4); de migratie is uitsluitend vooruit.
- Lezen veroorzaakt nul leverancier- en registerrequests.
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd.

## Acceptatietest eigenaar

1. Draai in de werkboom van de deliverybranch, met `EODHD_API_KEY` in de omgeving:

   ```bash
   sh scripts/verify-f2.9-live.sh
   ```

   Het script doet de bestaande stappen en daarna, in hetzelfde wegwerpproject:
   - downloadt het officiële Ahold-jaarverslag *Financial statements and sustainability
     notes* 2025 (`https://media.aholddelhaize.com/media/xiknotj4/financial-statements-and-sustainability-notes.pdf`,
     gratis), controleert SHA-256 `b4f2e280c883925ef8f6650f40832d53bb51363a495fcc40198ffe5d90fdae91`
     en voegt het via de API toe als `jaarverslag`; wacht tot de extractie `gereed` is;
   - legt vast, met fysieke pagina 3 (resultatenrekening) als vindplaats:
     `netto_omzet` 2024 met waarde 89356000000 EUR en `--corrigeert eodhd`, en
     `resultaat_voor_belasting` 2025 met waarde 2895000000 EUR;
   - draait `bevestiging` en controleert met letterlijke regels:
     `netto_omzet boekjaar 2024: conflict` met in de reden esef 89356000000.0, eodhd
     89357000000.00 en document 89356000000, met de betwiste EODHD-waarde bij de
     documentwaarde; `resultaat_voor_belasting boekjaar 2025: bevestigd`; de overige regels
     van de bestaande proef ongewijzigd;
   - verwijdert het document via de API: status `200`, en de documentlijst toont het met
     een intrekmoment;
   - trekt de waarneming van `resultaat_voor_belasting` in en toont dat die regel weer
     `één bron` is.

   Verwacht: exit 0 en `VERIFICATIE GESLAAGD`. Het log bevat de bronversie (begin en einde
   gelijk, werkboom schoon), de hash van de PDF, alle regels hierboven en "Sleutel niet
   gevonden".

Deze stap mag één betaalde EODHD-request doen (`fundamentals` voor `AD.AS`); andere betaalde
aanroepen niet.

Akkoord als de stap exit 0 geeft. Ontbreekt de sleutel in de omgeving van de
acceptatieproef, dan blijft de stap open en draait Erwin dit ene commando zelf in de
werkboom van de branch. Wijkt de hash van de PDF af, dan faalt de proef; Erwin beoordeelt
dan of de verwachting moet worden bijgewerkt.

## Buiten deze opdracht

- Keuze, snapshot, catalogus E→D voor bedragen, koppeling aan de volledigheidscontrole en de
  weergave van waarnemingen en bevestiging in het dossier — spec 3.
- Een waarneming zonder document (bron H), begrippen met een andere eenheid dan `bedrag` of
  `aantal`, en de consolidatiekring (segmenten).
- Een ingetrokken document weer actief maken.
- Een correctie op een ESEF-waarde die tussen filings verschilt (herpresentatie).
- Schaalfactoren bij invoer, zoals "in miljoenen".
- Handmatige waarnemingen invoeren via HTTP of de browser.
