# F2.4 — Documenten per aandeel

**Status:** klaar voor de lus van PromptManager (6 november 2026).
**Plan:** [plan van aanpak §5, F2.4](../../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import); ook het documentdeel van F2.1.
**Bronnen:** [techstack → Bestandsopslag en Back-up](../../../../project/aimm_techstack.md#bestandsopslag--vastgesteld),
[MVP → Documentinhoud](../../../../project/aimm_mvp.md#documentinhoud-en-kwalitatief-onderzoek),
[codestandaard](../../../../.claude/rules/coding-standards.md). Lees ze; deze spec neemt over
wat hiervoor nodig is. [plan.md](plan.md) werkt dit uit.

## Resultaat

De eigenaar voegt in het dossier van een aandeel een document toe, ziet het in de lijst
van dat aandeel en opent het weer. Het bestand gaat mee in de back-up.

- **Toevoegen.** In het aandelendossier kiest de eigenaar een bestand: een teksthoudende
  of gescande PDF, of platte tekst, tot 50 MB. AIMM bewaart het oorspronkelijke bestand
  ongewijzigd, met de oorspronkelijke bestandsnaam, het mediatype, de grootte, de
  SHA-256 als bronrevisie en het tijdstip van toevoegen.
- **Lijst.** Het dossier toont de documenten van dat aandeel, nieuwste bovenaan, met naam,
  type, grootte en datum. Zonder documenten toont het dossier een korte lege melding.
- **Openen.** De eigenaar haalt een document op als download, byte-voor-byte gelijk aan
  het origineel.
- **Hetzelfde bestand opnieuw.** Hetzelfde bestand bij hetzelfde aandeel geeft het
  bestaande document terug en maakt geen tweede regel. Bij een ander aandeel is het een
  eigen document van dat dossier.
- **Opslag.** Evidence is eigenaar. Het bestand staat in een eigen named Docker-volume;
  PostgreSQL bewaart de metadata en een relatieve verwijzing, nooit een hostpad.
- **Back-up.** Elke back-up neemt ook de documenten mee, zoals de techstack voor deze
  stap vastlegt. Documenten worden in deze versie niet gewijzigd of verwijderd, dus een
  hersteld dossier verwijst alleen naar bestanden die er nog staan.

## Meetbare acceptatie

- `sh scripts/check.sh` eindigt met exit 0 (`LAAG 1 GESLAAGD`).
- `docker compose run --build --rm test` eindigt met exit 0.
- Twee aandelen met elk een eigen document: elk dossier toont uitsluitend zijn eigen
  document (F2.1, documentdeel).
- Een toegevoegd bestand komt byte-voor-byte terug, met de juiste SHA-256.
- Een onbekend document geeft 404 met een verklaarbare melding. Een document van een
  ander aandeel opvragen via dit aandeel geeft ook 404, zonder inhoud van dat document
  (F2.4).
- Een opgeslagen verwijzing die buiten de documentmap wijst, bijvoorbeeld met `..` of een
  absoluut pad, levert geen bestand op maar een fout, ook als dat pad bestaat (F2.4).
- Een document waarvan het bestand ontbreekt, geeft een verklaarbare melding, geen
  stacktrace en geen 200.
- Een leeg bestand, een bestand boven 50 MB en een ander type dan PDF of tekst worden
  geweigerd met een duidelijke melding, en laten niets achter in de metadata. Een bestand
  dat zich als PDF aandient maar niet met `%PDF-` begint, of tekst die geen geldige
  UTF-8 is, telt als ander type.
- Een bestandsnaam met paddelen of besturingstekens kan het opslagpad niet beïnvloeden en
  verschijnt veilig in de lijst en de download.
- Een document toevoegen aan een onbekend aandeel geeft 404 en slaat niets op.
- Zonder geldige sessie of met een verkeerde Origin zijn toevoegen en opvragen niet
  mogelijk, zoals bij de andere routes.
- Tweemaal hetzelfde bestand toevoegen, ook gelijktijdig, geeft één document.
- Na een back-up staat elk documentbestand in de back-upbestemming, met dezelfde
  SHA-256. Na herstel van een oudere database-back-up zijn de documenten uit die back-up
  gewoon te openen.
- Een bestand van 50 MB komt via de web-ingang heel binnen en weer terug.

## Beoordeelbare acceptatie

- De code volgt de codestandaard en het Securities-patroon: publieke typen in de
  contracten van Evidence, opslag achter adapters, geen tabellen of bestanden van een
  andere module lezen, geen generiek framework.
- Het dossier blijft rustig en begrijpelijk: toevoegen, lijst en foutmeldingen zijn zonder
  uitleg te gebruiken, ook op telefoonbreedte.
- De tests zijn kort en toetsen onderscheidend gedrag, geen implementatiedetails.

## Beschermde invarianten

- De migratie voegt alleen toe: geen wijziging of verwijdering van bestaande tabellen.
  `aimm_app` mag documenten lezen en toevoegen, niet wijzigen of verwijderen.
  `release.sh --revert` weigert een merge met migratie; databaseherstel blijft handmatig.
- De werking van F2.1, F2.5, F2.6 en F2.7 blijft ongewijzigd: bestaande tests en
  `sh scripts/verify-backup.sh` blijven groen.
- De databaseback-up zelf, de rotatie tot 30 bestanden en het herstel via het beheermenu
  veranderen niet. Een mislukte documentkopie meldt de back-updienst zichtbaar in zijn log
  en de eerstvolgende back-up kopieert de ontbrekende bestanden alsnog.
- Geen nieuwe dependency: `backend/pyproject.toml` en de andere beschermde paden uit
  `.ai/loop.json` blijven ongewijzigd.
  Uitzondering met toestemming van de eigenaar: de mountcontroles in `scripts/verify-1b.sh`
  en `scripts/verify-backup.sh` kennen het documentvolume (zie het
  [verslag](implementation/report.md#reparatieronde-mountcontroles)).
- Geen echte documenten in Git; tests gebruiken kleine synthetische bestanden.
- Niet testen tegen `aimm-dev`; alleen de release raakt die instantie.
- Geen tekstextractie, geen leveranciersaanroep en geen uitvoering van bestandsinhoud:
  een opgehaald bestand komt als download, nooit als HTML in de pagina.

## Acceptatietest eigenaar

Erwin voert na de release op `aimm-dev` uit en beoordeelt:

1. Voegt een echt jaarverslag toe aan het dossier van Ahold en een ander document aan een
   tweede aandeel. Elk dossier toont alleen het eigen document.
2. Downloadt het jaarverslag en controleert dat het opent en compleet is.
3. Start een back-up via het beheermenu en controleert dat het document in
   `/srv/aimm-backups/documents` staat.
4. Controleert dat de bedrijfsdata van F2.6 en het beheermenu onveranderd werken.

Dit vinkt F2.4 af. F2.1 blijft open tot elk aandeel ook een notitie heeft (F2.2).

## Buiten deze opdracht

- Tekstextractie, PDF-pagina's en passages — F2.8 bouwt daarop.
- Notities en zoeken — F2.2 en F2.3.
- Document verwijderen of vervangen — pas nodig als het gebruik erom vraagt; alleen
  toevoegen houdt opslag en back-up eenvoudig.
- Document bekijken in de pagina en documentsoorten of labels — de download is genoeg
  voor de volgende stap.
- Herstel van verloren documenten via het beheermenu — bij verlies van het volume geldt
  de handmatige stap uit de README.
- De aansluiting op het jaarverslag voor F2.7 — volgt op F2.8.
