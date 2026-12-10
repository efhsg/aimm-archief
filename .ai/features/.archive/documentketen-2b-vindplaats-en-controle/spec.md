# Documentketen 2b — vindplaats en controle

**Doel** — Elke nieuwe documentwaarde en notitiebron bewaart de tekst waarop ze rust. Een link wijst daarna naar
die tekst of zegt "citaat ontbreekt", nooit stil naar andere tekst. Stap 2b van de
[documentketen](../../../../ARCHITECTURE.md#documentketen) (B3.3–5), na [2a](../documentketen-2a-gelijkheid-en-keuze/spec.md);
de broncontrole (02) citeert hiermee uit het snapshot.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en [testing.md](../../../../.claude/rules/testing.md).
KISS en YAGNI: bestaande opslag hergebruiken, geen anker uit het bestand; een ontbrekend citaat is een melding,
geen weigering.

**Aanleiding.** Een automatische documentwaarde bewaart haar regel al (`FigureEvidence.line` per cel,
`evidence/contracts.py:1509`); een handmatige waarneming, een snapshotbron (`SnapshotSource`, `contracts.py:1806`)
en een notitiebron (`SourceReference`, `equity_intelligence/contracts.py:26`) alleen document en positie. Het
citaat (`Evidence.cite`, `evidence/api.py:4566`) bewaart al passagetekst en uitleesronde. De link in Bevestiging
opent de positie (`security-confirmation.tsx:126`); notities toetsen alleen of de positie bestaat
(`application/use_cases.py:2326`). Een cijferrun legt waarden vast zonder te weten of het document intussen opnieuw
is uitgelezen (`use_cases.py:1089`).

## Resultaat

1. **Tekst bij het vastleggen.** Een automatische documentwaarde gebruikt haar regel; een herlevering uit 2a legt
   ook de nieuwe regel vast. Een nieuwe handmatige waarneming en een nieuwe notitiebron krijgen een citaat
   (`Evidence.cite`). Een documentbron in een nieuw snapshot draagt die tekst. *Erwin ziet niets nieuws; het bewijs
   ligt vast.*
2. **Vinden op tekst.** Eén functie in Evidence zoekt de bewaarde tekst in de huidige passages van het document:
   eerst op de bewaarde positie, anders in de enige passage die haar bevat. Bij PDF geldt de pagina.
   *Links in Bevestiging, Notities en Snapshots openen de vindplaats. Zonder vindplaats staat er "citaat ontbreekt",
   zonder link ([design](design.md)).*
3. **Cijferrun op haar uitleesronde.** Een cijferrun legt vast welke uitleesronde hij las. Is het document voor het
   vastleggen opnieuw uitgelezen, dan eindigt hij `mislukt` met reden "document intussen opnieuw uitgelezen", zonder
   waarden erbij of eraf. Een afgewezen cijfer krijgt alleen een paginalink als zijn ronde nog de huidige is.
   *Erwin ziet in Documenten de mislukte run met reden; een nieuwe run leest de nieuwe tekst.*

Geen aanvulling achteraf. Zonder tekst toont een snapshotbron ook bij PDF "citaat ontbreekt". Bestaande handmatige
waarnemingen en notitiebronnen zonder tekst houden bij PDF hun paginalink en tonen bij HTML of tekst dezelfde melding.

## Buiten deze opdracht

Een anker uit het bestand, een fragmentveld, aanbevelingsbronnen (stap 4 vervangt `aanbevelingspassages`),
voorbewerking en opnieuw uitlezen van bestaande documenten (stap 3).

## Meetbare acceptatie

- Per regel één normaal en één faalgeval: vinden op tekst (verschoven passage gevonden; tekst weg geeft geen
  vindplaats) en de cijferrun (zelfde ronde legt vast; nieuwere ronde geeft `mislukt` zonder waarden).
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt. Frontendtypen uit OpenAPI.
- Map `documentketen-2b-vindplaats-en-controle` bij de ketenstap van 2a. Gebruik het nieuwe snapshot uit 2a.
  Maak een handmatige waarneming en notitie op de verschoven omzetpassage. Voeg twee passages samen zonder nieuwe
  cijferrun. Het log meldt per waarde en notitie de gevonden positie, "citaat ontbreekt" na het weghalen van de tekst,
  en `mislukt` met reden voor een cijferrun die vóór een nieuwe uitleesronde start.

## Beoordeelbare acceptatie

Wie wil weten waar een documentwaarde op rust, leest de tekst via de bestaande link in de leesweergave, zonder het
bronbestand te openen.

## Beschermde invarianten

- Geen UPDATE of DELETE op waarnemingen of citaten; oude snapshots houden inhoud en vingerafdruk. Alleen het
  bestaande definitief verwijderen van een document, dat zijn waarnemingen al wist, neemt ook zijn citaten mee; een
  citaat dat een aanbeveling of een bestaande notitiebron gebruikt, houdt het document tegen.
- Een link wijst nooit naar een passage zonder de bewaarde tekst.
- Geen HTTP of LLM binnen een open transactie.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie`. Bij Ahold openen de links in Bevestiging, Notities en Snapshots
de omzetpassage uit het log. De waarde zonder tekst toont "citaat ontbreekt". Documenten toont de mislukte cijferrun.
