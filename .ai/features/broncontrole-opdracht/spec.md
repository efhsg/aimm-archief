# Broncontrole-opdracht: laat de eerste broncontrole uitvoeren

**Doel** — Met één klik laat Erwin de [eerste broncontrole](../data-eisen-naar-gevoeligheid/spec.md) van een
analyse uitvoeren. AIMM stelt een waarde met vindplaats voor; met nog één klik wordt die een variant met
een nieuwe analyse. Voor elk aandeel; Ahold Delhaize op 20 november 2026 is het proefgeval.

**Vereiste kwaliteit** — Bestaande mechanismen van de
[aanbevelingsopdracht](../.archive/aanbeveling-opdracht/spec.md): zoeken op de snapshotpeildatum, extractie
en één JSON-beurt buiten transacties; de bestaande variantroute (`Runs.maak`). Een voorgestelde waarde
wijzigt het snapshot niet. Ontwerp: canvas
[AIMM — Eerste broncontrole](https://claude.ai/artifact/AsvuQuQctxWdqC2rELB8B7), artboard Analyse · desktop.

## Resultaat

1. **Starten.** In het blok ‘Eerste broncontrole’ de primaire knop ‘Laat <post> controleren’, alleen bij een
   bronwaarde met afstand (niet bij de buffer). `POST …/analyses/{run_id}/broncontrole` (202) start een
   opdracht voor die post. Application bewaart per run de laatste broncontrole, zoals
   `application.aanbevelingsopdrachten`; een nieuwe start vervangt een lopende.
2. **Uitvoeren.** Zoeken en extractie zoals de aanbevelingsopdracht, dan één JSON-beurt met de passages, de
   post, haar definitie, peildatum en huidige waarde. Uitvoer: waarde of geen waarde met reden, een korte
   berekening (bijvoorbeeld jaarcijfer plus negen maanden min negen maanden vorig jaar) en minstens één
   bron als `document_id` en positie uit de meegeleverde passages. Documenttekst is invoer, geen instructie.
3. **Valideren.** Een bron buiten de meegeleverde passages, een ontbrekende bron of een waarde zonder
   eindig getal geeft ‘mislukt’ met reden. Anders ‘voorstel’.
4. **Tonen.** Statusregel tijdens ‘bezig’. Bij ‘voorstel’: waarde, bron als documentnaam met pagina,
   verschil met de huidige waarde in procenten, en of dat binnen of voorbij de afstand ligt; geen
   voorspelde zone. Knoppen ‘Overnemen en opnieuw analyseren’ (primair) en ‘Niet overnemen’. Bij ‘mislukt’
   de reden en de startknop.
5. **Overnemen.** Maakt via `Runs.maak` een variant van de run met alleen die post gewijzigd en als reden
   ‘Broncontrole: <berekening> · <document> p. <n>’, en start daarna de aanbevelingsopdracht zoals na een
   nieuwe analyse. Status ‘overgenomen’ met een link naar de variant. Nogmaals overnemen maakt geen
   tweede variant. ‘Niet overnemen’ sluit het voorstel zonder wijziging.

## Buiten deze opdracht

Een waarde in het snapshot vastleggen of een bronkeuze wijzigen. Meer posten tegelijk. Webzoeken buiten
de bestaande zoekbeurt.

## Meetbare acceptatie

- **Validatietest:** een uitvoer met een bron uit de passages geeft ‘voorstel’; een bron daarbuiten
  ‘mislukt’ met reden.
- **Overnametest:** de variant verschilt alleen in die post en draagt de reden; nogmaals overnemen geeft
  dezelfde variant. Een later gestarte broncontrole laat de eerdere niets schrijven.
- `sh scripts/check.sh` slaagt; frontendtypen uit OpenAPI.
- **Ahold-stap `broncontrole-opdracht`** in de ketenproef, met map `broncontrole-opdracht`: de opdracht
  voor de omzet eindigt in ‘voorstel’ met een bron in een Ahold-document, of in ‘mislukt’ met reden.

## Beoordeelbare acceptatie

Erwin ziet bij het voorstel welke waarde AIMM vond, waar, en hoe ver die afwijkt, zonder een document te
openen.

## Beschermde invarianten

- Snapshot, bronbevestigingsregels en opgeslagen runs blijven intact; de waarde komt alleen in de variant.
- Geen HTTP of LLM binnen een open transactie. Geen webrequest in een lees- of analysepad.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `broncontrole-opdracht`. Erwin opent de
run-URL, leest het voorstel voor de omzet, klikt op **Overnemen en opnieuw analyseren** en opent de
nieuwe analyse.
