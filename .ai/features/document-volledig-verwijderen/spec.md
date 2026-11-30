# Document volledig verwijderen

**Doel** — Erwin kan een document echt verwijderen zodra niets blijvends het nog gebruikt, ook als er cijfers
uit zijn gelezen en ook als het eerder is ingetrokken. Zo krimpt de documentenlijst weer; nu groeit ze alleen.

**Vereiste kwaliteit** — Een document gaat met al zijn afgeleide gegevens weg, of er verandert niets. Een
keuze, snapshot of citaat verliest nooit zijn bron. Het blok noemt vooraf wat meegaat of wat het tegenhoudt.

Dit vervangt de regel "een waarneming die naar een document verwijst, maakt het onverwijderbaar"
([f2-4-verwijderen](../.archive/f2-4-verwijderen/spec.md), MVP "Documentinhoud"), en wijkt af van "Intrekken van
een keuze verwijdert geen historie" voor ingetrokken keuzes op de waarnemingen van dit document. De bouw werkt
die twee plekken in `project/aimm_mvp.md` bij. Bouw na
[snapshot-analyse-verwijderen](../snapshot-analyse-verwijderen/spec.md): daarmee haalt Erwin een
tegenhoudend snapshot eerst weg.

## Resultaat

1. **Wat het tegenhoudt.** Een document blijft (en wordt ingetrokken zoals nu) zolang:
   - een niet-ingetrokken keuze een waarneming van dit document als oorsprong heeft;
   - een snapshot een waarneming van dit document als bron bevat;
   - een citaat naar dit document verwijst.
2. **Wat meegaat.** Anders verdwijnen in één transactie: het document, zijn herkomst, extractie, passages en
   intrekking, zijn cijferruns met hun herleveringen, alle waarnemingen met dit document als vindplaats (ook
   handmatige en ingetrokken) met hun intrekkingen, en ingetrokken keuzes op die waarnemingen. Daarna ruimt
   Application het bestand op als geen ander document het gebruikt, zoals nu.
3. **Rechten en volgorde.** Evidence wist het hele document via één databasefunctie (`SECURITY DEFINER`, vaste
   `search_path`). Ze controleert zelf de tegenhouders en wist niets zolang er een is. `aimm_app` krijgt
   alleen `EXECUTE`, geen `DELETE`-recht op `manual_observations`, `observation_withdrawals`, `choices`,
   `choice_withdrawals` of `document_withdrawals`, en verliest het bestaande `DELETE`-recht op `documents`,
   `document_origins` en `figure_runs`: de functie is de enige route. Een lopende cijferrun van een gewist
   document schrijft daarna niets. Een waarneming, citaat, keuze of snapshot die een
   waarneming van het document gebruikt, neemt het gedeelde documentslot; het verwijderen neemt het exclusief.
   Wie later komt, ziet het document niet meer; er ontstaat geen keuze of snapshot met een verdwenen bron.
4. **API.** `DELETE /api/v1/securities/{security_id}/documents/{document_id}` blijft: `204` na verwijderen,
   `200` met het ingetrokken document en zijn tegenhouders als iets het tegenhoudt, `404` bij een onbekend of
   ander aandeel. Dat geldt ook voor een al ingetrokken document; dat blijft dan ongewijzigd. De
   documentenlijst geeft per document het aantal waarnemingen dat meegaat en de tegenhouders, in dezelfde vorm
   als de `200`: soort (`keuze`, `snapshot`, `citaat`) en label.
5. **Labels en modules.** Evidence levert de tegenhouders met hun ID's en het label van keuze ("keuze voor
   <begrip> <periode>") en snapshot ("snapshot van <peildatum>"). Voor een citaat zoekt Application via Equity
   Intelligence de aanbeveling en run en via Analytics het nummer: "citaat in analyse nr. <n>". De
   importgrenzen blijven gelijk; geraakt zijn Evidence, Application, Equity Intelligence en Analytics (lezen)
   en de frontend.
6. **Scherm.** Documenten toont "Verwijderen" ook bij een ingetrokken document. Het bevestigingsblok uit
   `ui.tsx` noemt uit de lijst het aantal waarnemingen dat meegaat, of de tegenhouders. Na intrekken of
   verwijderen toont de lijst een statusregel met dezelfde reden.

## Meetbare acceptatie

- **Integratietests** (`integration`, als `aimm_app`). Fixture met twee aandelen en per document een
  cijferrun met waarnemingen.
  - Document zonder gebruik: `DELETE` geeft `204`; document, herkomst, extractie, passages, cijferrun,
    herleveringen, waarnemingen met intrekkingen en het ongedeelde bestand zijn weg. Het tweede aandeel blijft
    gelijk; een met hem gedeeld bestand blijft.
  - Elk van de drie tegenhouders apart: `200` met die tegenhouder en zijn label, het document is ingetrokken
    en er verdwijnt niets. Na het wegnemen van de tegenhouder (keuze intrekken, snapshot of analyse
    verwijderen) geeft `DELETE` van het ingetrokken document `204`.
  - De documentenlijst geeft vooraf hetzelfde aantal en dezelfde tegenhouders als het `DELETE` daarna.
  - Een ingetrokken keuze op een waarneming van het document verdwijnt mee.
  - Een keuze die gelijktijdig met het verwijderen een waarneming van het document gebruikt: daarna bestaat
    er geen keuze met een verdwenen bron.
  - Een rechtstreekse aanroep van de functie met een tegenhouder wist niets; een opgewekte fout erin wist niets.
  - Een document van het andere aandeel geeft `404` en wijzigt niets.
  - Rechtstreeks `DELETE` op `documents` faalt als `aimm_app`.
- **Ketenproef.** Nieuwe stap `documentverwijderen`, achteraan in de tabel van
  `scripts/verify-ahold-keten-live.sh` (keep nee, map `document-volledig-verwijderen`, zonder afhankelijkheid).
  Ze gebruikt eigen data, niet de basis: ze voegt twee tekstdocumenten toe ("Proef verwijderen A" en "B"), legt
  op elk een waarneming vast en kiest die waarneming. Bij A verwacht ze na `DELETE` `200` met "keuze voor
  <begrip> <periode>", trekt de keuze in en verwacht daarna `204` en geen waarneming of keuze van A meer. B
  laat ze staan en logt de dossier-URL.
- Op 375 px is `scrollWidth` gelijk aan `innerWidth` met het open bevestigingsblok.
- `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

- Erwin ziet in het blok zonder uitleg wat meegaat, of waarom het document blijft en wat hij eerst moet
  weghalen.

## Beschermde invarianten

- Een keuze, snapshot, analyse of citaat wijzigt nooit en houdt haar bron.
- Een waarneming of keuze is los nog steeds niet te verwijderen; alleen met haar document.
- Aandeel verwijderen en Rapporten zoeken werken ongewijzigd; een verwijderd document mag later opnieuw
  worden gevonden en toegevoegd.
- Geen leveranciers- of AI-aanroep in het verwijderpad; geen nieuwe dependency.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie`

Erwin opent het gemelde dossier en kiest bij Documenten "Proef verwijderen B" en "Verwijderen". Verwacht: het
blok noemt "keuze voor <begrip> <periode>"; na bevestigen is B ingetrokken met die reden. Hij trekt bij
Bevestigen die keuze in en verwijdert B opnieuw. Verwacht: het blok noemt één waarneming die meegaat; daarna is
B uit de lijst verdwenen.

## Buiten deze opdracht

Losse waarnemingen of keuzes verwijderen; meerdere documenten tegelijk; een document automatisch verwijderen
na het wegnemen van zijn laatste tegenhouder.
