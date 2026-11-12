# Opdracht — Afsluiting fase 2

**Sluit:** F2.1–F2.9. Opdracht 4 in de [todo](../aimm_todo.md).
**Status:** opgesteld op 12 november 2026; start na de merge van
[F2.1 twee echte aandelen](../../.ai/features/.archive/f2-1-twee-aandelen/spec.md) (opdracht 3).
**Cyclus:** documentatie op `main`, zonder worktree, zolang de afsluiting geen code wijzigt
([workflow](../../.claude/rules/workflow.md#branches-en-worktrees)). Een gerichte controle die
alleen een bestaand verify-script of een bestaande test draait, is geen codewijziging.
**Bronnen:** [plan van aanpak §2, §5 en §10](../aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import);
de afgevinkte taken van fase 2 in de todo en hun verslagen; de
[afsluiting van fase 1](../aimm_implementation_report_phase1.md#afsluiting-fase-1) als voorbeeld.

## Doel

Eén doorloop die per acceptatiecriterium van fase 2 vaststelt of het is voldaan, op bewijs van
een benoemde versie. Daarna besluit Erwin of fase 2 is geaccepteerd. Pas dan start fase 3.

## Werkwijze

1. Leg vooraf de getoetste versie vast: `git rev-parse HEAD` op `main`, gelijk aan
   `origin/main`.
2. Scan elke module met een moduleverslag onder [`project/onderhoud/`](../onderhoud/) met
   [`/module-review <module> scan`](../../.claude/skills/module-review.md), in een eigen sessie
   op dezelfde versie. Een concreet signaal dat een criterium van fase 2 raakt, weegt mee in
   het oordeel over dat criterium; een ander signaal wordt een todo-regel. Een module zonder
   verslag krijgt hier geen ronde: noem haar bij de beperkingen, met een voorgestelde
   volledige ronde.
   Toets daarnaast het doel van de fase in gebruik ([workflow](../../.claude/rules/workflow.md#ontwikkelcyclus)):
   kan Erwin op `aimm-dev` echte aandelen met notities, documenten, zoeken én lokale bedrijfsdata
   van de leverancier gebruiken, inclusief het ophalen van die data?
3. Zoek per criterium F2.1–F2.9 het bestaande bewijs in de verslagen: commando of
   browserstappen, versie, exitstatus en waarneming. Hergebruik bewijs dat de huidige code nog
   dekt; herhaal niets zonder reden ([plan §2](../aimm_plan_van_aanpak.md#bewijs-en-beoordelingsregel)).
4. Ontbreekt bewijs voor een deel van een criterium, of is het verouderd door een latere
   wijziging, voer dan één gerichte controle uit met een bestaande test of een bestaand
   verify-script. Draai niets tegen `aimm-dev`. Een live-script draait alleen als het
   criterium een echte bron vraagt en het bestaande bewijs ontbreekt.
5. Geef per criterium één oordeel: **voldaan**, **niet voldaan** of **niet geverifieerd**,
   met de reden. Een oordeel zonder uitgevoerde controle is **niet geverifieerd**.
6. Is een criterium niet voldaan of niet geverifieerd, beschrijf dan de kleinste opdracht die
   het sluit en zet die als opdracht vóór opdracht 5 in de todo. Fase 2 blijft dan open.

Let in elk geval op deze delen, waarvan het bewijs verspreid of ouder is:

- **F2.4:** een ontbrekend document en een referentie buiten de toegestane opslag geven een
  verklaarbare fout en geen bestand of gegevens uit een ander dossier.
- **F2.5:** herstel via het menu in een wegwerpinstantie, een back-up van de huidige stand
  vooraf, rotatie op 30 bestanden en de bestemming van main.
- **F2.6:** het live deel met echte leverancierstoegang en nul leveranciersrequests bij lezen,
  ook na herstel.
- **F2.7:** een volledig en een bewust onvolledig Ahold-snapshot; de lacune wordt gevonden en
  er worden geen nulwaarden verzonnen.
- **F2.8:** een tekst-PDF, aangeleverde tekst en een bestand zonder bruikbare tekst; een
  bekende passage wordt gevonden onder de juiste bronrevisie en pagina of passage.

## Eindtoestand

- [aimm_implementation_report.md](../aimm_implementation_report.md) heeft de sectie
  "Afsluiting fase 2" met de getoetste versie en een tabel met één rij per criterium:
  verificatie, bewijs (link en versie) en oordeel. Daaronder de resterende beperkingen en de
  volgende stap.
- Dezelfde sectie noemt per gescande module de uitkomst van de scan en de nieuwe bronversie
  van het moduleverslag.
- Erwin heeft fase 2 geaccepteerd of de open criteria benoemd; zijn besluit en de datum staan
  in de sectie.
- De todo heeft opdracht 4 afgevinkt met een verwijzing naar de sectie, en de statusregel
  bovenaan noemt fase 2 geaccepteerd. Bij een open criterium staat de nieuwe opdracht in de
  todo en blijft opdracht 4 open.

## Buiten deze opdracht

- Nieuwe functies of herstel van code; die worden een eigen opdracht.
- Fase 3, ook het documentwerk van opdracht 5, dat al parallel mag lopen.
