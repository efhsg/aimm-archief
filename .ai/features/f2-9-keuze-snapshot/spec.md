# F2.9 keuze en snapshot — Gekozen waarden en onveranderlijke snapshots

**Status:** opgesteld op 10 november 2026 en dezelfde dag door Erwin akkoord bevonden, met de
vijf keuzes hieronder. Derde van drie specs
voor F2.9 (zie [Route F2.9](../.archive/f2-9-bevestiging/spec.md#route-f29)).
**Plan:** [plan van aanpak §5, F2.9](../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import).
**Aanleiding:** [MVP → Minimale datadekking](../../../project/aimm_mvp.md#minimale-datadekking-en-handmatige-aanvullingen):
de gebruiker kiest expliciet welke waarneming een nieuw snapshot gebruikt; een import
overschrijft geen keuze; nieuw tegenbewijs wordt een zichtbaar conflict; opnieuw kiezen
maakt een nieuw snapshot; intrekken verwijdert geen historie. [Spec 1](../.archive/f2-9-bevestiging/spec.md)
bouwde kalender en bevestiging, [spec 2](../.archive/f2-9-waarneming/spec.md) de handmatige
waarneming met documentvindplaats. Er wordt nog niets gekozen en er bestaat geen snapshot,
dus de volledigheidscontrole van F2.7 draait nog nergens op echte gegevens.
**Bronnen:** [canonical-validatie §4](../../../project/aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur)
punt 10 (Snapshot) en besluiten 8 en 9; [§5 Volledigheidscontrole](../../../project/aimm_canonical_validatie.md#5-volledigheidscontrole-f27);
[codestandaard](../../../.claude/rules/coding-standards.md); [testing](../../../.claude/rules/testing.md).
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager);
de voortgang staat alleen in de todo.

## Keuzes ter beoordeling

1. **Bevestigd telt vanzelf.** Een combinatie van begrip en periode of datum met status
   `bevestigd` komt zonder keuze in een snapshot: alle bronnen geven dezelfde waarde. Een
   keuze is nodig bij `conflict` en bij `één bron`.
2. **Alleen een documentwaarde staat op zichzelf.** Bij één bron is alleen een
   documentwaarde te kiezen. Een waarde van alleen ESEF of alleen EODHD is niet te kiezen
   (besluit 8 en 9); leg eerst een waarneming met documentvindplaats vast, dan wordt de
   waarde bevestigd of een conflict.
3. **Een keuze bewaart de gekozen waarde zelf.** Een herimport verandert de keuze niet,
   ook niet als de bron daarna een andere waarde geeft. Een keuze voor een handmatige
   waarneming die later wordt ingetrokken, telt niet meer.
4. **Het snapshot bevat alleen bedragen en aantallen uit de bevestiging.** Tekst, reeksen
   (koersen, dividenden), per-aandeelwaarden en verhoudingen hebben nog geen invoer. De
   controle toont die als ontbrekend, dus een Ahold-snapshot blijft onvolledig tot hun
   invoer bestaat.
5. **Bediening via de CLI.** De weergave in het dossier is een eigen, volgende spec.

## Resultaat

De eigenaar kiest per begrip en periode een waarde, met reden, en maakt daarmee een
onveranderlijk snapshot. Het snapshot bewaart de opgenomen waarden met hun vindplaats en de
uitkomst van de volledigheidscontrole met de catalogusversie. Daarmee is F2.7 afgerond en
de F2.9-acceptatie uit het plan van aanpak te toetsen.

### 1. Keuze

- **Velden.** Onderneming, begrip, periode (label, soort, begin en einde zoals in de
  kalender op het moment van kiezen) of datum, de gekozen waarde met eenheid, valuta,
  bronsoort, oorsprong (filing-ID, leverings-ID of waarneming-ID) en bronpad, reden en
  vastlegmoment. Een ID per keuze.
- **Wat te kiezen is.** Een waarde die de actuele bevestiging voor die combinatie toont,
  met status `conflict`, of `één bron` met een documentwaarde. Heeft de bronsoort meer
  dan één verschillende waarde (bijvoorbeeld twee documenten), dan noemt de keuze de
  oorsprong.
- **Weigeren**, met reden en zonder opslag: onbekend effect of begrip; een periode die niet
  in de actuele kalender staat; een combinatie zonder waarde van die bronsoort; een
  bronsoort met meer dan één waarde zonder oorsprong; status `bevestigd` ("bevestigd; geen
  keuze nodig"); één bron ESEF of EODHD; een lege reden.
- **Actuele keuze.** Per combinatie geldt de laatste niet-ingetrokken keuze. Een nieuwe
  keuze vervangt de vorige; de vorige blijft bewaard.
- **Intrekken** legt reden en moment vast en wist niets. Daarna geldt weer de vorige
  keuze, of geen.
- **Herimport.** Een keuze verandert niet door een import. Geeft de bron daarna een andere
  waarde, dan toont de bevestiging die als conflict naast de keuze.
- **Vervallen.** Een keuze voor een ingetrokken handmatige waarneming telt niet; de
  bevestiging toont haar als vervallen.

### 2. Snapshot

- **Maken.** `snapshot maken` neemt per combinatie de actuele keuze, anders een bevestigde
  waarde. Een conflict zonder keuze en één bron zonder keuze komen er niet in.
- **Inhoud.** Onderneming, peildatum, catalogusversie, vastlegmoment, en per opgenomen
  combinatie: begrip, periode of datum, waarde, eenheid, valuta, herkomst (`bevestigd` met
  alle bronwaarden en hun vindplaats, of `keuze` met keuze-ID en reden). Daarnaast de
  uitkomst van de volledigheidscontrole: `volledig` of `onvolledig`, en per vereiste
  combinatie status, waarde en redenen.
- **Volledigheidscontrole.** De controle van F2.7 krijgt de opgenomen waarden als gekozen
  waarnemingen. Een bevestigde waarde en een gekozen documentwaarde tellen als bevestigd
  tegen het document; een gekozen ESEF- of EODHD-waarde bij een conflict telt alleen als
  een documentwaarde dezelfde waarde heeft. De peildatum bepaalt de vereiste perioden.
  Combinaties die niet in het snapshot zitten, krijgen de status die de controle nu al
  geeft (ontbrekend).
- **Onveranderlijk.** Een snapshot verandert na vastleggen niet. Dezelfde opgenomen
  combinaties (waarde, eenheid, valuta en herkomst), peildatum en catalogusversie geven het
  bestaande snapshot terug; anders ontstaat een nieuw snapshot. Een latere keuze, intrekking of import verandert geen bestaand
  snapshot.
- **Peildatum.** Optioneel; standaard de datum van vandaag. Een peildatum in de toekomst
  wordt geweigerd.
- **Opslag.** Een migratie voegt keuzes, intrekkingen van keuzes en snapshots toe in schema
  `evidence`. `aimm_app` mag deze tabellen alleen lezen en aanvullen.

### 3. Catalogus volgt besluit 8

- Elk begrip met eenheid `bedrag` en bron E wordt E→D: de dertien begrippen van versie 4,
  waaronder `netto_omzet`, `belastinglast` en `operationele_kasstroom`.
  `CATALOG_VERSION` wordt 5. E+D blijft E+D.
- De toelichting bovenaan `catalog.py` noemt besluit 8 als reden.

### 4. Bediening (CLI)

- `aimm keuze vastleggen <effect-id> --begrip <sleutel> --periode <label> --bron
  esef|eodhd|document [--oorsprong <id>] --reden <tekst>`: bij een stand is de periode het
  label van de periode waarvan het einde de datum is, zoals bij `waarneming`.
- `aimm keuze intrekken <effect-id> <keuze-id> --reden <tekst>`.
- `aimm bevestiging` toont onder elke combinatie met een keuze de regel
  `  gekozen: <bron> <waarde> <eenheid> — keuze <id>: <reden>`, of `  keuze <id> vervallen`.
- `aimm snapshot maken <effect-id> [--peildatum JJJJ-MM-DD]`: toont het snapshot-ID, of het
  nieuw of bestaand is, de uitkomst en de afwijkingen.
- `aimm snapshot toon <effect-id> [<snapshot-id>]`: zonder ID de lijst met ID, peildatum,
  catalogusversie, uitkomst en vastlegmoment; met ID de opgenomen waarden en de uitkomst.
- Fout of ongeldige invoer: een niet-nulle exitstatus met de reden. Geen leverancier- of
  registerrequest.

### 5. Documentatie

- De README beschrijft keuze en snapshot.
- De canonical-validatie §4, punt 10, noemt dat Evidence keuzes en snapshots opslaat; §5
  noemt waar de uitkomst wordt bewaard.
- ARCHITECTURE.md noemt keuze en snapshot bij Evidence.

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0 (`LAAG 1 GESLAAGD`);
   `docker compose run --build --rm test` eindigt met exit 0; de controles uit
   `sh scripts/verify-select.sh` eindigen met exit 0.
2. **Keuze** (integratie): bij een conflict tussen EODHD en een document wordt de
   documentwaarde gekozen en teruggelezen. Elk weigergeval uit §1 geeft een niet-nulle
   exitstatus met reden en schrijft niets. Een tweede keuze vervangt de eerste; na
   intrekken van de tweede geldt de eerste weer. Na intrekken van de gekozen waarneming is
   de keuze vervallen.
3. **Snapshot** (integratie, fixtures zonder netwerk):
   - een snapshot bevat de bevestigde waarden en de gekozen waarde, niet het conflict zonder
     keuze en niet de één bron zonder keuze;
   - opnieuw maken zonder wijziging geeft hetzelfde snapshot-ID;
   - een nieuwe keuze en daarna opnieuw maken geeft een nieuw snapshot; het eerste snapshot
     is daarna gelijk aan zijn eerdere uitlezing;
   - een herimport van de EODHD-fixture met een andere waarde voor de gekozen combinatie:
     de keuze blijft, de bevestiging toont het conflict, een nieuw snapshot gebruikt de
     gekozen waarde, het eerste snapshot is ongewijzigd en de oude leverancierswaarde staat
     nog in de opslag;
   - `UPDATE` of `DELETE` op de keuze- of snapshottabellen als `aimm_app` faalt.
4. **Volledigheidscontrole** (puur): een synthetisch snapshot met alle V-bedragen en
   -aantallen bevestigd geeft voor die combinaties `beschikbaar`; een gekozen EODHD-waarde
   zonder gelijke documentwaarde geeft `ongeldig` met "waarde niet bevestigd tegen het
   document"; de bestaande tests van F2.7 blijven groen, aangepast aan versie 5 waar ze een
   E-bedrag zonder bevestiging als beschikbaar verwachten.
5. **Leespad:** `aimm bevestiging`, `aimm snapshot maken` en `aimm snapshot toon` met
   geblokkeerd netwerk geven nul requests.
6. Import, normalisatie, bevestiging zonder keuzes en handmatige waarneming blijven
   ongewijzigd groen.

## Beoordeelbare acceptatie

- Keuzes en snapshots horen bij Evidence; de CLI delegeert aan use-cases
  (Securities-patroon). De volledigheidscontrole blijft een pure functie.
- Kiezen staat op één plek; een snapshot leest alleen keuzes en bevestiging en schrijft
  alleen zichzelf.
- Een snapshot bewaart de waarden zelf, niet alleen verwijzingen: het blijft leesbaar als
  een bron later verandert.
- Tests toetsen onderscheidend gedrag (wat te kiezen is, herimport, onveranderlijkheid,
  ontdubbeling), geen implementatiedetails.

## Beschermde invarianten

- Leveranciers-, ESEF- en handmatige waarnemingen veranderen niet door kiezen of een
  snapshot.
- Onbekend blijft onbekend: geen nul, standaardvaluta of afgeleide periode.
- Schema `evidence` krijgt geen nieuwe wijzig- of wishandeling; de migratie is uitsluitend
  vooruit.
- Lezen en een snapshot maken veroorzaken nul leverancier- en registerrequests.
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd.

## Acceptatietest eigenaar

1. Draai in de werkboom van de deliverybranch, met `EODHD_API_KEY` in de omgeving:

   ```bash
   sh scripts/verify-f2.9-live.sh
   ```

   Het script doet de bestaande stappen en daarna, in hetzelfde wegwerpproject:
   - probeert `keuze vastleggen` voor `resultaat_voor_belasting` 2025 met `--bron esef`
     (na de intrekking één bron ESEF): niet-nulle exitstatus, en de reden noemt dat een
     waarde van alleen ESEF niet te kiezen is;
   - kiest voor `netto_omzet` 2024 de documentwaarde, met reden "jaarverslag p. 3";
   - controleert in `bevestiging` de regel `netto_omzet boekjaar 2024: conflict` met daaronder
     `gekozen: document 89356000000 EUR`;
   - maakt een snapshot met peildatum 2026-03-31 en controleert dat het
     `netto_omzet boekjaar 2024` met 89356000000 EUR bevat, met de keuze als herkomst;
   - importeert dezelfde ESEF-filing opnieuw met `--force` (gratis), maakt opnieuw een
     snapshot met dezelfde peildatum en controleert hetzelfde snapshot-ID;
   - trekt de keuze in, maakt opnieuw een snapshot en controleert een nieuw snapshot-ID
     zonder `netto_omzet boekjaar 2024`; `snapshot toon` van het eerste snapshot geeft nog
     dezelfde regel als eerst.

   Verwacht: exit 0 en `VERIFICATIE GESLAAGD`. Het log bevat de bronversie (begin en einde
   gelijk, werkboom schoon), alle regels hierboven en "Sleutel niet gevonden".

Deze stap doet dezelfde ene betaalde EODHD-request als de bestaande proef; andere betaalde
aanroepen niet.

Akkoord als de stap exit 0 geeft. Ontbreekt de sleutel in de omgeving van de
acceptatieproef, dan blijft de stap open en draait Erwin dit ene commando zelf in de
werkboom van de branch.

## Buiten deze opdracht

- Keuze en snapshot in het dossier (browser) en via HTTP — de volgende spec.
- Invoer voor tekst, reeksen, per-aandeelwaarden en verhoudingen in het snapshot.
- Beschikbaarheid op de peildatum: een waarde die na de peildatum is gepubliceerd, wordt
  nog niet uitgesloten.
- Een snapshot gebruiken in een analyse (fase 3).
- Een waarneming zonder document (bron H) en de consolidatiekring (segmenten).
