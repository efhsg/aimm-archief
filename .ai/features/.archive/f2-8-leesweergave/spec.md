# F2.8 leesweergave — Uitgelezen tekst lezen in het dossier

**Status:** klaar voor de lus van PromptManager, na de acceptatie van [F2.8 tekstextractie](../f2-8-tekstextractie/spec.md) (6 november 2026).
**Plan:** [plan van aanpak §5, F2.8](../../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import). De extractie zette een leesscherm nog buiten de opdracht; de eigenaar wil de uitgelezen tekst nu al kunnen controleren.
**Bronnen:** [codestandaard](../../../../.claude/rules/coding-standards.md), [security](../../../../.claude/rules/security.md), [testing](../../../../.claude/rules/testing.md).
**Ontwerp:** board "AIMM: tekst lezen in dossier" op de [ontwerpcanvas](https://claude.ai/artifact/2ddDysYdxJH9ke2MC927bC) van de eigenaar. Het bord staat niet in de repository; de schets hieronder en deze spec zijn leidend.

## Resultaat

De eigenaar leest de uitgelezen tekst van een document in het dossier, per fysieke PDF-pagina of per passage. Zo controleert hij zonder API-adressen of de tekst overeenkomt met de PDF.

```text
jaarverslag-2025.pdf · Jaarverslag · 240 pagina's, 12 zonder tekst · [Tekst sluiten]
┌──────────────────────────────────────────────────────────────┐
│ [Vorige]  Pagina [ 12 ] van 240  [Volgende]  Fysieke pagina  │
├──────────────────────────────────────────────────────────────┤
│ (x € 1 miljoen)            Toelichting      2025      2024   │
│ Netto-omzet                          4    12.345    11.987   │
│ Kostprijs van de omzet               5    (9.876)   (9.654)  │
└──────────────────────────────────────────────────────────────┘
```

- **Tekst lezen.** Een document met status `gereed` krijgt op zijn rij de actie `Tekst lezen`. Die klapt de lezer direct onder dat document open en wordt `Tekst sluiten`. Er staat één lezer tegelijk open; bij het openen begint die op pagina of passage 1.
- **Bladeren.** De lezer toont `Vorige`, `Volgende` en een invoerveld: "Pagina 12 van 240" bij een PDF en "Passage 3 van 18" bij een tekstbestand. Een ingevoerd nummer buiten het bereik wordt het dichtstbijzijnde geldige nummer. `Vorige` en `Volgende` zijn uitgeschakeld aan het begin en het einde.
- **Fysieke pagina.** Bij een PDF staat "Fysieke pagina in de PDF" bij de lezer. Het nummer kan afwijken van het nummer dat op de pagina gedrukt staat.
- **PDF-tekst.** De tekst staat in vaste letterbreedte, met alle spaties en regeleinden, zodat kolommen uit `pdftotext -layout` op één lijn blijven. Een brede regel schuift binnen de lezer; de pagina zelf schuift niet horizontaal.
- **Tekstbestand.** Een passage staat in dezelfde lezer, maar lange regels lopen door.
- **Pagina zonder zichtbare tekst.** De lezer meldt: "Op deze pagina is geen tekst gevonden. Controleer de PDF: het kan een afbeelding of een lege pagina zijn."
- **Andere statussen.** Zonder extractie, bij `bezig`, `geen_tekst` en `mislukt` staat er geen `Tekst lezen`. De bestaande acties `Tekst uitlezen` en `Opnieuw uitlezen` blijven.
- **Opnieuw uitlezen.** Start de eigenaar een nieuwe extractie van het open document, of staat dat document na een verversing op `bezig`, dan sluit de lezer. Is het document daarna weer `gereed`, dan kan hij opnieuw openen.
- **Fouten.** Tijdens het laden meldt de lezer "Pagina laden…" of "Passage laden…". Bij een fout toont hij de foutmelding en blijft bladeren mogelijk. Een verlopen sessie brengt de eigenaar naar het ontgrendelen, zoals elders in het dossier. Geeft de API 404 terwijl de lijst nog `gereed` zegt, dan vraagt de lezer om de lijst te verversen door opnieuw te openen.

## Meetbare acceptatie

- `sh scripts/check.sh` eindigt met exit 0 (`LAAG 1 GESLAAGD`).
- `docker compose run --build --rm test` eindigt met exit 0.
- De controles die `sh scripts/verify-select.sh` noemt voor deze wijziging, eindigen met exit 0.
- De driftcontrole van de API-typen slaagt zonder gewijzigd API-contract.
- Eén browsertest met een nagebootste API bewijst:
  - `Tekst lezen` staat alleen bij een document met status `gereed`;
  - bladeren en een ingevoerd nummer tonen de tekst van de juiste pagina, en een nummer buiten het bereik wordt het dichtstbijzijnde geldige nummer;
  - een pagina met alleen witruimte toont de melding zonder tekst;
  - bij snel bladeren overschrijft een laat antwoord van een eerdere pagina de getoonde pagina niet;
  - tekst met HTML of scripttekst verschijnt als tekst en wordt niet uitgevoerd.

## Beoordeelbare acceptatie

- De lezer past bij het dossier en werkt in lichte en donkere weergave; tekst en knoppen blijven leesbaar.
- Op telefoonbreedte is de lezer bruikbaar: de bediening loopt door op een volgende regel en de pagina schuift niet horizontaal.
- De bediening werkt met het toetsenbord, met zichtbare labels, en de statusmeldingen zijn voor een schermlezer beschikbaar.
- Lezen staat los van andere acties in het dossier: bladeren breekt geen lopende upload of andere actie af, en de automatische verversing van de lijst wijzigt de open pagina niet.
- De wijziging is klein: de bestaande API-client krijgt één aanroep, en het dossieronderdeel krijgt één lezer.

## Beschermde invarianten

- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd. Maak dus geen nieuw `scripts/verify-*`-script.
- Geen backendwijziging, geen migratie en geen nieuwe API-route: de bestaande route voor één pagina of passage en de bestaande extractievelden volstaan. Blijkt dat niet zo, meld dat in het verslag in plaats van het contract te verruimen.
- `src/lib/api-client.ts` blijft de enige API-client.
- Documenttekst is onbetrouwbare invoer: de lezer toont die alleen als tekst en gebruikt nooit `dangerouslySetInnerHTML`. De tekst komt niet in logs of foutmeldingen.
- De lezer bewaart geen documenttekst in `localStorage`, `sessionStorage` of de URL.
- Een document opent nog steeds nooit in de pagina: de lezer toont de uitgelezen tekst, en het oorspronkelijke bestand blijft alleen te downloaden.
- De eigenaarscontrole op aandeel en document blijft bij de API; de lezer maakt die niet ruimer.
- Geen echte documenten in Git, en niet testen tegen `aimm-dev`.

## Acceptatietest eigenaar

Erwin voert na de release op `aimm-dev` uit en beoordeelt:

1. Opent bij het Ahold-jaarverslag `Tekst lezen` en ziet pagina 1 met het totaal aantal pagina's.
2. Gaat naar drie pagina's, waaronder een met cijfers, en vergelijkt de tekst met de PDF op hetzelfde paginanummer. De kolommen zijn leesbaar.
3. Gaat naar een pagina zonder tekst en ziet de melding.
4. Opent een scan zonder tekst en ziet daar geen `Tekst lezen`.
5. Opent een tekstbestand en bladert door de passages.

## Buiten deze opdracht

- Zoeken in de tekst — stap 3, met PostgreSQL full-text search.
- De PDF naast de tekst tonen — een document opent bewust niet in de pagina.
- Tekst kopiëren of exporteren als eigen functie — de browser kan selecteren en kopiëren.
- Een eigen adres per pagina — de lezer hoort bij het dossier en er is nog geen behoefte aan links naar een pagina.
- Tabellen of cijfers interpreteren — de lezer toont wat de extractie heeft opgeslagen.
