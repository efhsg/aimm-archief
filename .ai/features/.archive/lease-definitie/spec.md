# Leasebetalingen en leaseaflossingen uit één kasstroomregel

**Doel:** de leasekwartalen tellen, doordat de tool de leaseregel uit de kasstroom aan het juiste
begrip koppelt. Na een aanscherping van de definities leest de tool bestaande documenten met
één klik opnieuw.
**Aanleiding:** bij Ahold op `aimm-dev` (17 november 2026) staan de 8 kwartalen van
`leasebetalingen` open. De oorzaak is geen ontbrekende afleiding maar een verkeerde koppeling:
- Ahold toont één regel "Repayment of lease liabilities", met hoofdsom én rente. Het jaarverslag
  2025 zegt: "Lease payments are not split between interest and principal portions but are
  shown as one line". ESEF tagt die regel als `PaymentsOfLeaseLiabilities…` (1.944 in 2025,
  1.743 in 2024); AIMM mapt dat terecht op `leasebetalingen`;
- het model koppelde dezelfde regel per kwartaal soms aan `leasebetalingen` en soms aan
  `leaseaflossingen` (alleen hoofdsom). Samen sluiten ze wel: 2025 514 + 470 + 477 + 482 = 1.943
  (jaar 1.944) en 2024 462 + 462 + 348 + 471 = 1.743 (jaar 1.743);
- `leaseaflossingen` heeft bij Ahold dus vier onjuiste automatische waarden.
**Sluit:** geen acceptatie-ID.
**Status:** opgesteld op 17 november 2026 en dezelfde dag door Erwin goedgekeurd, met de
aanbevelingen bij de keuzes; daarmee ook toestemming voor de ene betaalde EODHD-request van de
live-proef. Bouwen na esef-leidend-6 (zelfde live-script).
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes (goedgekeurd)

1. **De definitie beslist, geen nieuwe rekenregel.** De omschrijving van beide begrippen wordt
   scherper, zodat het model één gecombineerde regel altijd aan `leasebetalingen` koppelt. Een
   afleiding `leasebetalingen` = aflossing + rente is nu niet nodig: Ahold splitst niet. Die komt
   pas bij een onderneming die hoofdsom en rente apart toont. Aanbeveling: zo.
2. **Een nieuwe catalogusversie maakt oude automatische waarden van hetzelfde document
   vervangbaar.** Een figure-run onder een nieuwere catalogusversie trekt de automatische
   waarnemingen van dat document die onder een oudere versie zijn vastgelegd en die hij niet
   opnieuw levert, in. Zo verdwijnen de onjuiste `leaseaflossingen` zonder handwerk. Onder
   dezelfde versie blijft de regel van de documentcijfers-spec gelden: herlezen trekt alleen in
   wat het vervangt. Alternatief: Erwin trekt de vier waarden met de hand in. Aanbeveling: de
   versieregel.
3. **Een knop "Alle cijfers opnieuw lezen"** in Documenten start een figure-run voor elk document
   met brontype `jaarverslag` of `kwartaalbericht`. Nodig na een nieuwe catalogusversie; anders
   zijn tien klikken nodig. Aanbeveling: de knop.

## Resultaat

- **Catalogus** (`catalog.py`), `CATALOG_VERSION` + 1:
  - `leasebetalingen`: "Alle betalingen op leaseverplichtingen in de kasstroom (IFRS 16), hoofdsom
    en rente samen, positief is uitgave. Toont de onderneming één regel zoals 'Repayment of lease
    liabilities' of 'Payments of lease liabilities', dan is dat deze waarde, ook als rente erin
    zit."
  - `leaseaflossingen`: "Alleen de hoofdsom van leasebetalingen, positief is uitgave. Alleen als
    de onderneming hoofdsom en rente als aparte regels of in een toelichting apart toont; een
    regel die beide bevat, is `leasebetalingen`."
- **Versieregel bij herlezen.** Een figure-run legt de catalogusversie vast. Herlezen werkt zoals
  nu, plus: een actieve automatische waarneming van hetzelfde document onder een oudere
  catalogusversie die de nieuwe run niet opnieuw levert, wordt ingetrokken met de reden
  "vervangen na nieuwe catalogusversie". Handmatige waarnemingen en keuzes blijven staan.
- **Knop "Alle cijfers opnieuw lezen"** in Documenten. Hij start per document met brontype
  `jaarverslag` of `kwartaalbericht` een figure-run, na elkaar, en toont per document de status
  zoals nu.
- **Live-proef.** `scripts/verify-rapporten-zoeken-live.sh` controleert na de figure-runs dat
  `leasebetalingen` 2024-Q1 tot en met 2025-Q4 bruikbaar zijn en dat geen actieve automatische
  `leaseaflossingen` gelijk is aan de `leasebetalingen` van hetzelfde kwartaal.

## Meetbare acceptatie

1. Een document onder catalogusversie N met een automatische `leaseaflossingen` 2025-Q1; een
   figure-run onder versie N+1 levert die combinatie niet: de oude waarneming wordt ingetrokken.
   Onder dezelfde versie blijft ze staan.
2. Een handmatige waarneming van hetzelfde document blijft bij die run staan.
3. "Alle cijfers opnieuw lezen" start één figure-run per document met brontype `jaarverslag` of
   `kwartaalbericht`, en geen voor andere documenten.
4. Live bij Ahold: `leasebetalingen` 2024-Q1 tot en met 2025-Q4 zijn bruikbaar, via de jaarsom op
   het ESEF-jaar; geen actieve automatische `leaseaflossingen` is gelijk aan `leasebetalingen` van
   hetzelfde kwartaal.

## Beoordeelbare acceptatie

- Documenten toont de knop "Alle cijfers opnieuw lezen" en daarna per document de status.

## Beschermde invarianten

- Een automatische waarneming wordt alleen ingetrokken door een figure-run van hetzelfde document;
  onder dezelfde catalogusversie alleen als die run haar vervangt.
- Een handmatige waarneming of een keuze wordt nooit automatisch ingetrokken.
- Een snapshot verandert nooit.

## Acceptatietest eigenaar

1. De agent draait `DOCKER_HOST=unix:///run/pma-docker/docker.sock sh scripts/verify-rapporten-zoeken-live.sh`
   op de branchcode, met `EODHD_API_KEY` en `CLAUDE_CODE_OAUTH_TOKEN` uit de `.env` van de
   worktree, in de achtergrond zonder tijdslimiet. Verwacht: exit 0 en de regels van Meetbare
   acceptatie 4.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- `leasebetalingen` als som van aflossing en rente, bij een onderneming die ze apart toont.
- Lease-uitgaven voor kortlopende en kleine leases (bij Ahold in de operationele kasstroom).
