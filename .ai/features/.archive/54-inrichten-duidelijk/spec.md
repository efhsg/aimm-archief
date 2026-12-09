# Inrichten duidelijk

**Doel** — Bij elk aandeel dat nog wordt ingericht, leest de belegger in de kaart Inrichten in één oogopslag welke
stappen klaar zijn, wat er nu gebeurt en of hij iets moet doen. Het overzicht herhaalt die status niet en toont geen
lege kaarten voor gegevens die pas na de import bestaan.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes): alleen frontend; de backend, de API en de stappen
zelf veranderen niet. Het scherm toont alleen waarden die de API of de onderdelen al doorgeven (`setupSteps`,
`CompanyFacts`, Bevestiging) en rekent niets nieuws uit. Bestaande blokken (rapportage-identiteit, import) blijven de
enige route. Het scherm volgt [ui.md](../../../../.claude/rules/ui.md). Ontwerp: [design.md](design.md).

**Aanleiding** (Erwin, 8 december 2026). Bij ASML op stap 1 staat alleen de badge "nu" met een zin; de stappen lijken op
elkaar. Stap 2 toont al bronuitleg terwijl hij wacht. Te doen zegt "Niets vraagt nu een handeling" naast een lopende
inrichting, en Koers, Dividend en Dekking melden elk dat er nog niets is geïmporteerd.

## Resultaat

1. **Stappen op een rail.** Een klare stap toont een vinkje, de actieve een gevulde cirkel met het nummer, een latere
   een omlijnde cirkel; een lijn verbindt ze. Een klare stap houdt één regel met zijn uitkomst.
2. **Taakblok bij vaststellen, kiezen en lopende import.** Onder de staptitel staat een omlijnd blok met een statusregel
   die begint met "AIMM …" of "Jij kiest". Bij automatisch vaststellen toont het bedrijfsnaam, ISIN en de uitkomsten
   (AIMM legt de LEI vast, jij kiest of AIMM gaat verder zonder ESEF). Bij import toont het per onderdeel de stand
   (`CompanyFacts.parts`) en het starttijdstip (`startedAt`). Anders volstaat de bestaande actie of melding.
3. **De status staat alleen in Inrichten.** Inrichten neemt de inrichtingsstatus over van Activiteit. Te doen
   verwijst voor inrichtingswerk naar Inrichten, vervangt daarmee de leegmelding en behoudt overige taken.
   De badge volgt `ui.md` en toont "bezig" tijdens zoeken of importeren.
4. **Geen lege kaarten tijdens het inrichten.** Vóór het eerste snapshot verschijnt elke kaart (Koers, Dividend en
   Dekking) zodra haar eigen bron een bruikbare uitkomst levert. Latere stap 2 zegt in één regel welke bronnen hij gebruikt.
5. **Wat Erwin ziet.** Bij een nieuw aandeel toont Overzicht alleen Inrichten, Te doen, Laatste notitie en Activiteit.

## Meetbare acceptatie

- `sh scripts/check.sh` slaagt.
- `sh scripts/verify-invoerbehoud.sh` slaagt volgens resultaat 3 en 4.

## Beoordeelbare acceptatie

Badge en tekst maken de uitkomsten van automatisch vaststellen en de overige toestanden op het canvas (zoeken, zoeken
mislukt, geblokkeerd, import bezig of onvolledig en stap 3 nu) zonder kleur begrijpelijk. Op Overzicht staat de
importvoortgang één keer, in Inrichten. Op 375 px past alles zonder horizontaal scrollen.

## Beschermde invarianten

- De volgorde en de klaar-regels van de vier stappen, de automatische start van stap 2 na stap 1, het blok
  rapportage-identiteit en de import van Bedrijfsdata blijven gelijk.
- Bestaande meldingen blijven letterlijk.
- Na het eerste snapshot verandert het overzicht niet.

## Buiten deze opdracht

Het zoeken in stap 1 als taak in Activiteit, een melding als een stap lang duurt, en de kandidatentabel zelf.

## Acceptatietest eigenaar

`sh scripts/verify-inrichten-in-de-kaart-live.sh --acceptatie`
Het script maakt ASML Holding N.V. aan zonder bevestiging. Erwin opent het dossier uit het log met `?inrichten=start`.
Hij ziet resultaat 5, AIMM zoeken en de importvoortgang in Inrichten. Tot en met stap 3 kijkt hij of de kaarten volgens
resultaat 4 verschijnen.
