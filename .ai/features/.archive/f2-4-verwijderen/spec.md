# F2.4 verwijderen — Een document uit het dossier verwijderen

**Status:** klaar voor de lus van PromptManager (7 november 2026).
**Plan:** [plan van aanpak §5, F2.4](../../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import). F2.4 bouwde toevoegen, downloaden en herstel, maar geen verwijderen. Een vergist document blijft daardoor in het dossier en straks in zoeken, bronselectie en AI-invoer.
**Bronnen:** [MVP, Documentinhoud](../../../../project/aimm_mvp.md#documentinhoud-en-kwalitatief-onderzoek), [codestandaard](../../../../.claude/rules/coding-standards.md), [testing](../../../../.claude/rules/testing.md). Richting vastgesteld in een strategische intake met de eigenaar op 7 november 2026.

## Resultaat

De eigenaar kan een document echt verwijderen, zolang niets ernaar verwijst. Op dit moment verwijst nog niets buiten Evidence naar een document: analyses, snapshots en bronselectie bestaan nog niet. Een bron met een verwijzing wordt later ingetrokken en niet gewist; dat legt het MVP nu vast.

- **Verwijderactie.** Het dossier toont per document de actie `Verwijderen`. Na bevestiging verdwijnt het document uit de lijst. De bevestiging noemt de bestandsnaam en zegt dat verwijderen niet ongedaan te maken is.
- **Volledig weg.** Het document, zijn extractie en zijn passages verdwijnen in één transactie. Een daarna opgevraagde download, passage of extractie geeft niet-gevonden.
- **Gedeeld bestand blijft.** De opslag is inhoudsgeadresseerd (`evidence/adapters/files.py`): hetzelfde bestand bij twee aandelen is één fysiek bestand. Het bestand verdwijnt alleen als geen enkel ander document dezelfde `sha256` heeft.
- **Bestand na de transactie.** Het bestand wordt pas na de commit verwijderd, buiten de transactie. Mislukt dat, dan blijft het verwijderen van het document geslaagd en blijft een wees-bestand achter. Een wees-bestand is aanvaardbaar; een document zonder bestand niet.
- **Opnieuw toevoegen.** Hetzelfde bestand kan daarna opnieuw worden toegevoegd. Het krijgt een nieuwe identiteit en een nieuwe extractie.
- **HTTP.** `DELETE /api/v1/securities/{security_id}/documents/{document_id}` geeft `204`. Een onbekend document of een document van een ander aandeel geeft `404` en wijzigt niets.
- **MVP-regel.** Voeg in [MVP, Documentinhoud](../../../../project/aimm_mvp.md#documentinhoud-en-kwalitatief-onderzoek) direct na de zin die eindigt op "met een bronrevisie;" deze tekst toe, als nieuwe alinea na die alinea:

  > Een document waarnaar nog geen analyse, snapshot of andere vastlegging verwijst, mag de eigenaar echt verwijderen. Zodra er een verwijzing bestaat, wordt het document ingetrokken en niet gewist. De bouwstap die de eerste verwijzing naar een document invoert, bouwt die blokkade mee.

## Meetbare acceptatie

- `sh scripts/check.sh` eindigt met exit 0 (`LAAG 1 GESLAAGD`).
- `docker compose run --build --rm test` eindigt met exit 0.
- De controles die `sh scripts/verify-select.sh` voor deze branch afdrukt, eindigen met exit 0.
- Een integratietest bewijst dat verwijderen het document, de extractie en de passages weghaalt, en het bestand als geen ander document het gebruikt. Download en passage geven daarna `404`.
- Een integratietest bewijst dat hetzelfde bestand bij twee aandelen na verwijderen bij het ene aandeel bij het andere aandeel nog te downloaden is.
- Een integratietest bewijst dat een onbekend document, een al verwijderd document en een document van een ander aandeel `404` geven en niets wijzigen.
- Een test bewijst dat hetzelfde bestand na verwijderen opnieuw toe te voegen is als nieuw document (`created` is waar, nieuwe ID).
- Een test bewijst dat een extractie die na het verwijderen eindigt, geen extractie of passages achterlaat.

## Beoordeelbare acceptatie

- De code volgt het bestaande patroon: de route delegeert aan een use-case in `application/use_cases.py`, Evidence biedt de publieke operatie, de adapter doet geen commit.
- `plan.md` legt uit waarom een gelijktijdige toevoeging van hetzelfde bestand bij een ander aandeel nooit een document zonder bestand oplevert. De gekozen volgorde of vergrendeling staat in de code als korte toelichting.
- Na verwijderen sluit een open leesweergave van dat document en ververst de lijst.
- De README beschrijft verwijderen, de regel voor gedeelde bestanden en het gedrag na herstel van een oudere back-up.

## Beschermde invarianten

- Geen beschermd pad uit `.ai/loop.json` wijzigt.
- Geen schemawijziging: verwijder passages, extractie en document expliciet in één transactie, zonder `ON DELETE CASCADE`.
- Documenten van andere aandelen en hun bestanden blijven onaangeroerd.
- Back-ups worden niet aangepast. Een herstel van een back-up van vóór het verwijderen brengt het document terug; dat is verwacht gedrag.
- Geen intrekstatus, geen prullenbak en geen filter op een status in leespaden.
- Geen nieuwe dependency, geen echte documenten in Git, en niet testen tegen `aimm-dev`.

## Acceptatietest eigenaar

Erwin voert na de release op `aimm-dev` uit en beoordeelt:

1. Opent het dossier van een aandeel met een vergist of overbodig document.
2. Kiest `Verwijderen`, leest de bevestiging en bevestigt. Het document verdwijnt uit de lijst en blijft weg na herladen.
3. Annuleert bij een ander document de bevestiging. Dat document blijft staan.
4. Voegt het verwijderde bestand opnieuw toe en ziet het als nieuw document met een nieuwe extractie.

## Buiten deze opdracht

- Intrekken van een document met behoud van historie — volgt met de eerste verwijzing naar een document (fase 3), volgens de nieuwe MVP-regel.
- Verwijderen ongedaan maken of een prullenbak.
- Meerdere documenten tegelijk verwijderen.
- Een document uit bestaande back-ups wissen.
- Bestaande wees-bestanden in de documentmap opsporen of opruimen.
