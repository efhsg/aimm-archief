# F2.8 brontype — Elk document krijgt een brontype

**Status:** klaar voor de lus van PromptManager (6 november 2026).
**Plan:** [plan van aanpak §5](../../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import), eerste van vier stappen naar F2.8 en de afronding van F2.7.
**Bronnen:** [canonical-validatie §6](../../../../project/aimm_canonical_validatie.md#6-eis-voor-f24f28-brontype-en-spreker), [codestandaard](../../../../.claude/rules/coding-standards.md), [testing](../../../../.claude/rules/testing.md). [plan.md](plan.md) werkt dit uit.

## Resultaat

Canonical-validatie §6 eist bij elk document precies één brontype, verplicht bij opslag. F2.4 heeft dit niet gebouwd. Zonder brontype is een gerapporteerd feit uit een jaarverslag niet te onderscheiden van een verwachting uit een presentatie.

- **Vaste lijst.** `jaarverslag`, `kwartaalbericht`, `transcript`, `presentatie`, `toezichthouder`, `statistiek`, `overig`. De lijst wijzigt alleen met een besluit.
- **Verplicht bij toevoegen.** Het documentformulier en de API weigeren een document zonder geldig brontype. Bij `overig` is een korte omschrijving verplicht; bij een ander type is die leeg.
- **Zichtbaar.** De documentenlijst toont het brontype.
- **Te corrigeren.** De eigenaar kan het brontype van een bestaand document wijzigen. Het bestand en de hash veranderen daarbij niet.
- **Bestaande documenten.** De migratie zet ze op `overig` met de omschrijving `Nog niet ingedeeld`. De eigenaar deelt ze daarna in.

## Meetbare acceptatie

- `sh scripts/check.sh` eindigt met exit 0 (`LAAG 1 GESLAAGD`).
- `docker compose run --build --rm test` eindigt met exit 0.
- `sh scripts/verify-backup.sh` eindigt met exit 0.
- Een test bewijst per brontype dat toevoegen slaagt en het type wordt bewaard.
- Een test bewijst dat een ontbrekend of onbekend brontype, en `overig` zonder omschrijving, 422 geeft en geen bestand of metadata achterlaat.
- Een test bewijst dat wijzigen alleen brontype en omschrijving raakt, en dat een onbekend document of een document van een ander aandeel 404 geeft.
- Een test bewijst dat hetzelfde bestand opnieuw toevoegen het bestaande document met zijn bewaarde brontype teruggeeft.
- De migratie is getest op een database met een bestaand document: het krijgt `overig` en `Nog niet ingedeeld`, en de database weigert daarna een onbekend type.

## Beoordeelbare acceptatie

- De code volgt het bestaande patroon: Application is eigenaar van de transactie, Evidence biedt publieke operaties, en het type staat op één plek in `contracts.py`.
- Het formulier begint zonder gekozen brontype, zodat de eigenaar bewust kiest.
- De README beschrijft de lijst, de correctie en de eerste indeling van bestaande documenten.

## Beschermde invarianten

- **Afgesproken uitzondering op de beschermde paden (besluit eigenaar):** deze opdracht mag in `scripts/verify-backup.sh` uitsluitend `&source_type=jaarverslag` toevoegen aan de twee upload-URL's (r305 en r359). De server vraagt de eigenaar dit te bevestigen; dat is verwacht en geen reden om te stoppen. Alle andere beschermde paden blijven ongewijzigd.
- De bestaande controles in `verify-backup.sh` worden niet verzwakt of verwijderd.
- Bestand, hash, naam, grootte en toevoegdatum blijven onveranderlijk; alleen brontype en omschrijving zijn te wijzigen.
- De migratie is alleen vooruit, zoals `0006`: een merge is daarna niet meer met `release.sh --revert` terug te zetten zonder passende back-up.
- Sprekers per transcriptpassage horen hier niet bij: er bestaan nog geen passages.
- Geen nieuwe dependency, geen echte documenten in Git, en niet testen tegen `aimm-dev`.

## Acceptatietest eigenaar

Erwin voert na de release op `aimm-dev` uit en beoordeelt:

1. Opent een dossier en ziet de bestaande documenten als `Overig: Nog niet ingedeeld`.
2. Deelt ze elk in bij het juiste brontype en controleert dat de download ongewijzigd werkt.
3. Probeert een document toe te voegen zonder keuze: dat kan niet. Voegt er een toe met een gekozen brontype en ziet dat in de lijst.

## Buiten deze opdracht

- Tekstextractie en passages — stap 2, [F2.8 tekstextractie](../../f2-8-tekstextractie/spec.md).
- Filteren of zoeken op brontype — pas zinvol bij de zoekfunctie.
- De grondslag van een waarneming afleiden uit het brontype — hoort bij de afleiding van waarnemingen.
