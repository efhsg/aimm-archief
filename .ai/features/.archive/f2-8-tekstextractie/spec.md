# F2.8 tekstextractie — Tekst per pagina en passage

**Status:** klaar voor de lus van PromptManager, ná [F2.8 brontype](../f2-8-brontype/spec.md) (6 november 2026).
**Plan:** [plan van aanpak §5, F2.8](../../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import), tweede van vier stappen.
**Bronnen:** [MVP → Documentinhoud](../../../../project/aimm_mvp.md#documentinhoud-en-kwalitatief-onderzoek), [techstack](../../../../project/aimm_techstack.md), [codestandaard](../../../../.claude/rules/coding-standards.md), [security](../../../../.claude/rules/security.md), [testing](../../../../.claude/rules/testing.md). [plan.md](plan.md) werkt dit uit.

## Resultaat

AIMM leest de tekst van een document uit en bewaart die per fysieke PDF-pagina of passage, gekoppeld aan de bronrevisie. Dit is het fundament voor zoeken, de aansluiting van F2.7 en latere AI-invoer. Daarom is de extractie afgeschermd, herhaalbaar en eerlijk over wat niet gelukt is.

- **Automatisch.** Na het toevoegen van een document start de extractie op de achtergrond. Het toevoegen zelf wacht daar niet op en slaagt ook als de extractie mislukt.
- **PDF.** `pdftotext` uit `poppler-utils` levert de tekst per fysieke pagina. Een pagina zonder tekst blijft herkenbaar als pagina zonder tekst.
- **Aangeleverde tekst.** Een tekstbestand wordt gesplitst op lege regels in passages met een vast volgnummer.
- **Status per document.** `bezig`, `gereed`, `geen_tekst` of `mislukt`, met de naam en versie van de extractor, het aantal pagina's of passages, het aantal zonder tekst en bij mislukking een korte reden. Een document zonder extractie is `niet uitgelezen`.
- **Een scan telt niet als gelezen.** Een PDF zonder enige tekst krijgt `geen_tekst`, nooit `gereed`.
- **Herhaalbaar.** De eigenaar kan de extractie opnieuw starten, bijvoorbeeld na een fout of voor een document van vóór deze opdracht. Dat vervangt de eerdere uitkomst van dat document in één transactie.
- **Opvraagbaar.** De API geeft de tekst van één pagina of passage van een document. De dossierlijst toont de status en een knop om opnieuw te starten.

## Meetbare acceptatie

- `sh scripts/check.sh` eindigt met exit 0 (`LAAG 1 GESLAAGD`).
- `docker compose run --build --rm test` eindigt met exit 0, met de echte `pdftotext` in de testimage.
- `sh scripts/verify-deploy.sh` en de overige controles die `sh scripts/verify-select.sh` noemt, eindigen met exit 0.
- Integratietests met synthetische bestanden bewijzen:
  - een tekst-PDF van meerdere pagina's: elke bekende zin staat op de juiste fysieke pagina, ook als een tussenliggende pagina leeg is;
  - een PDF zonder tekst: `geen_tekst`;
  - een PDF die wel `%PDF-` heeft maar kapot is: `mislukt` met een reden, en het document blijft te downloaden;
  - een PDF met een wachtwoord: `mislukt` met een reden;
  - een tekstbestand: de passages staan in volgorde met de juiste nummers;
  - een overschreden tijdlimiet of uitvoerlimiet: `mislukt`, en het proces is gestopt;
  - opnieuw starten vervangt de eerdere uitkomst, ook na `mislukt`;
  - een pagina of document van een ander aandeel geeft 404.
- Een test bewijst dat tijdens de extractie geen databasetransactie open is, op een manier die faalt als dat wel zo is.
- Het verslag noemt de gemeten duur en het geheugengebruik van het grootste beschikbare PDF-bestand.

## Beoordeelbare acceptatie

- Alle aanroepen van `pdftotext` zitten in één adapter achter een poort van Evidence, zonder shell, met een vaste argumentenlijst.
- De tekst van documenten komt niet in logs of foutmeldingen.
- De statusweergave in het dossier is duidelijk en eerlijk: een gedeeltelijk gelezen PDF noemt hoeveel pagina's geen tekst hebben.
- De README beschrijft de statussen, de limieten en wat opnieuw starten doet.

## Beschermde invarianten

- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd. Maak dus geen nieuw `scripts/verify-*`-script: de bewijslast ligt in de integratietests. Eenmalige proeven horen onder `artifacts/`.
- Het oorspronkelijke bestand en de hash blijven onaangeroerd; de tekst is afgeleid en altijd opnieuw te maken.
- Een PDF is onbetrouwbare invoer: tijdlimiet, geheugenlimiet, uitvoerlimiet, geen shell en geen eigen netwerkgebruik.
- Geen OCR, geen tabelinterpretatie, geen afleiding van cijfers en geen AI.
- Geen worker of jobtabel; dit blijft binnen het API-proces. Blijkt uit de meting dat dit niet volstaat, meld dat dan in het verslag in plaats van een worker te bouwen.
- De migratie is alleen vooruit. Geen echte documenten in Git, en niet testen tegen `aimm-dev`.
- De back-up blijft werken; de nieuwe tabellen vallen onder de bestaande databasedump.

## Acceptatietest eigenaar

Erwin voert na de release op `aimm-dev` uit en beoordeelt:

1. Start bij een bestaand document de extractie en ziet de status en het aantal pagina's.
2. Voegt een echt Ahold-jaarverslag toe en ziet zonder te herladen dat het klaar is.
3. Vergelijkt voor drie pagina's, waaronder een met cijfers, de API-tekst met de PDF op hetzelfde paginanummer.
4. Voegt een scan zonder tekst toe en ziet dat die niet als gelezen wordt getoond.

## Buiten deze opdracht

- Zoeken in passages — stap 3, met PostgreSQL full-text search.
- De aansluiting van F2.7 op het jaarverslag — stap 4.
- Sprekers per transcriptpassage — bij het eerste echte transcript; tot die tijd vult niets een spreker in.
- Een leesscherm voor pagina's in het dossier — pas bij de zoekfunctie nodig.
