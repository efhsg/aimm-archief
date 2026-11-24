# Analysescherm toont ruwe sleutels en opent een analyse buiten beeld

**Status:** open
**Vastgelegd:** 24 november 2026 (besluit Erwin na de schermcontrole van Loop #192)
**Herkomst:** Loop #192 (opdracht 18, analysescherm); de acceptatieagent kon het scherm niet
openen. Daarna gecontroleerd met `sh scripts/verify-ahold-keten-live.sh --keep` op `94e625c`
(project `aimm-verify-20261124t192900z-f88214`).
**Git-basis bij onderzoek:** `94e625ccebd4b692e268c27ce3fc45174d128bdb`
**Spec:** [analysescherm](../../../features/.archive/18-analysescherm/spec.md), Resultaat 4;
[UI-regels](../../../../.claude/rules/ui.md), "Geen ruwe API-waarden op het scherm" en
"Begripsnamen in het Nederlands".

## Symptoom

Gezien in tabblad Analyse van het Ahold-dossier (margevariant, nr. 2) en het USD-dossier
(oudere versie, nr. 1):

1. **P/FCFE op H zonder herwaardering** toont de sleutels `irr`, `fcfe h`, `multiple`,
   `referentie`, `verkoopprijs`, `economische prijs`, `overtollige cash h` en
   `overtollige cash p0` als labels.
2. **Ontbrekende velden** staan als `wpa_verwaterd_underlying ontbreekt` (Historische
   multiples, K/W) en `aandelen_uitstaand ontbreekt`, `bruto_schuld_totaal ontbreekt` enz.
   (EV/EBITDA bij P0 in "Uitkomst bij P0").
3. **Koersbron** in Historische multiples staat als `eodhd · 24 dec 2025 · 2025-12-24.close`.
4. **Kopregel** zegt "Geen k_e-zoekinterval opgegeven.".
5. **Scenario's in redenen** staan klein: "negatief: Opening: buffertekort van 5." bij een
   geblokkeerde K(q) in de lijst.
6. **Mintekens verschillen:** in het effect staat "−4,29 pp" bij de IRR, maar "-4,39 EUR" bij
   K(q), V0 en P[H].
7. **kₑ zonder label:** de kopregel zegt "q 10% eigen rendementseis" maar alleen "kₑ 5,97%".
   Resultaat 4 eist dat de labels zeggen dat kₑ de kapitaalkosten zijn.
8. **Een gekozen analyse opent buiten beeld.** Erwin klikte in aimm-dev op een van de acht
   analyses en zag niets gebeuren. Het detail verschijnt onder de lijst van acht rijen; hij
   moest omlaag scrollen om het te vinden. Op 375 px staat het detail onder acht gestapelde
   lijstitems.

## Oorzaak

- 1: `nameOf` in `frontend/src/components/security-analyses.tsx` (regel 26) valt terug op de
  sleutel met spaties als `conceptName` geen naam kent; zo lijkt een onbekende sleutel een
  label, tegen de UI-regel in. De velden van `p_fcfe_toets` staan niet in `conceptName`.
- 2, 3, 4 en 5: dit zijn redenen en bronteksten uit de projectie. Resultaat 4 zegt: "Toon
  redenen letterlijk zoals in `toon`, als uitgelezen tekst." Die zin botst hier met de
  UI-regel tegen ruwe API-waarden. Bij 3 komt `vindplaats` uit de opgeslagen koersbron.
- 6: geldbedragen gaan via `formatAmount` (`frontend/src/components/ui.tsx`, regel 121). Die
  gebruikt `toLocaleString` en geeft een koppelteken. `formatPercent` zet de min om naar `−`.
- 7: de kopregel (`security-analyses.tsx`, regel 253) heeft geen label na kₑ.
- 8: `SecurityAnalyses` zet het detail na `AnalysisList` (`security-analyses.tsx`, regels
  400–401). De klikhandler `follow` in `security-dossier.tsx` (regels 146–156) roept
  `preventDefault` aan en zet alleen de hash. Blijft het onderdeel gelijk, zoals bij een
  analyse binnen Analyse, dan volgt geen focus en geen scroll.

## Gewenst gedrag

- Elk veld van de P/FCFE-toets heeft een Nederlandse naam via `conceptName`, zoals
  "IRR", "FCFE in jaar H", "Overtollige cash op H". `nameOf` valt terug op de sleutel zelf,
  zonder spaties: een onbekende sleutel blijft zichtbaar als sleutel, zoals de UI-regel zegt.
- Een ontbrekend begrip in een reden of bron verschijnt met zijn Nederlandse naam uit
  `conceptName`: "Winst per aandeel, verwaterd underlying ontbreekt". In vrije tekst vertaalt
  het scherm alleen sleutels met een underscore, `k_e` en de rolnaam vóór de dubbele punt;
  gewone woorden zoals "referentie" blijven staan.
- De koersbron toont bron, handelsdatum en een leesbare vindplaats ("slotkoers"), zonder
  `2025-12-24.close`.
- "k_e" staat als "kₑ"; een scenario in een reden heeft dezelfde naam als in de tabel
  ("Negatief").
- Een negatief bedrag staat met hetzelfde minteken als een percentage, via `formatAmount` in
  `ui.tsx`; dat geldt dus op elk scherm, ook voor multiples.
- De kopregel zegt "kₑ 5,97% kapitaalkosten".
- Na het kiezen van een analyse staat de kop van het detail bovenaan in beeld en heeft hij de
  focus. Herladen en Terug brengen het detail ook in beeld. De lijst blijft erboven staan.

`toon` blijft letterlijk gelijk. Alleen de weergave op het scherm vertaalt.

## Besluit

Punten 2–5 vertalen tekst die Resultaat 4 "letterlijk zoals in `toon`" wil tonen. Erwin koos
op 24 november de UI-regel: het scherm vertaalt bekende sleutels via `conceptName`, rolnamen
via `roleNames` en de vindplaats van de koersbron naar leesbare tekst; de rest van de reden
blijft letterlijk. Opgeslagen runs en `toon` blijven
ongewijzigd.

## Acceptatie

1. `sh scripts/verify-ahold-keten-live.sh --keep` eindigt met exit 0. In het gemelde
   Ahold-dossier tonen nr. 2 en het USD-dossier nr. 1 geen van de sleutels uit Symptoom 1–5.
   Het effect van nr. 2 toont "−4,39 EUR" en "−4,29 pp", en de kopregel "kₑ 5,97%
   kapitaalkosten". Een klik op nr. 2 in de lijst brengt de kop "Analyse nr. 2" bovenaan in
   beeld met de focus erop, op 1280 en 375 px; Terug doet dat voor de vorige keuze.
2. `aimm analyse toon` van nr. 2 is byte-gelijk aan die op `94e625c`.
3. `sh scripts/check.sh` slaagt. De frontend heeft geen eigen testsuite; punt 1 is het bewijs
   op het scherm.
4. De agent die de acceptatie draait, opent het `--keep`-project zelf in de ingebouwde browser
   op 1280 en 375 px, controleert punt 1 en meldt per punt wat hij zag, met de link. Kan hij
   het scherm niet openen, dan is de acceptatie onvolledig.

## Buiten deze reparatie

- De lange kolom "Variant van" bij varianten met veel gewijzigde paden (nr. 3, 5 en 8).
  Resultaat 2 vraagt alle gewijzigde aannames; inkorten is een specwijziging.
- Niet gecontroleerd: het lege blok in een nieuw dossier, de donkere modus en de inhoud van
  "Vaste aannames" en "Meer gegevens".

## Reparatie

- **R1-F1.** Elke keuze van een analyse moet de detailkop bovenaan in beeld brengen en
  focussen. Bij een herhaalde keuze bleef de hash gelijk en draaide het focuseffect
  alleen bij de eerste weergave. Het dossier geeft een herhaalde keuze nu door aan
  hetzelfde focuseffect voor de al geladen detailkop. De herhaalde keuze maakt geen
  nieuw geschiedenisitem en vraagt de analyse niet opnieuw op.
- **R1-F2.** Negatieve bedragen moeten op elk scherm hetzelfde minteken gebruiken als
  percentages. De exacte bedragweergave nam het ASCII-koppelteken over uit de decimale
  tekst. `groupDigits` staat nu bij de bedragformatters in `ui.tsx` en gebruikt dezelfde
  omzetting naar `−` als `formatAmount`. De cijfergroepering en de precisie van de
  decimale tekst blijven behouden.

### Controles

- `pnpm exec tsc --noEmit`, ESLint op de zeven gewijzigde componentbestanden en
  `git diff --check` eindigden met exit 0.
- De Chromium-proef met een nagebootste API en acht analyses eindigde met exit 0 op
  1280 en 375 px. De detailkop stond bovenaan en had focus na eerste en herhaalde keuzes
  met muis en toetsenbord, bij Terug en Vooruit en na herladen. Een herhaalde keuze
  voegde geen geschiedenisitem toe en deed geen nieuw detailverzoek.
- Dezelfde proef zag `−4,39 EUR` en `−2,40×` in Analyse en controleerde negatieve
  bedragen, grote waarden met exacte decimalen, exponentnotatie, positieve waarden
  en miljoenen in Kerncijfers, Bevestiging en Snapshots. Ook de bronwaarden in
  Snapshots gebruikten `−`.
- Log van de Chromium-proef: `artifacts/verify-analyse-reparatie-20261124T234622Z.log`.

<!-- promptmanager-loop-run-trace run=193 -->
### Runspoor looprun #193

Dit runspoor vat het opgeslagen bewijs van looprun #193 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 193
- Keten: `Bugfixlus`
- Branch: `delivery/run-193-analysescherm-ruwe-weergave` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `37be1fba6116`, spec `1eb064ddce98`

#### Release

- Releasecommit: `b7077478933b`
- Mergecommit: `3609532d0b8e`
- Gedeployde commit: `3609532d0b8e`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `37be1fba6116`, spec `1eb064ddce98`
- Eerdere controlerondes: 1

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `ecfc8e5d26f7`, spec `1eb064ddce98`, bevindingen: 3
  - hoog: Wie na het openen van analyse nr. 2 terug naar de lijst scrolt en opnieuw op nr. 2 klikt, hoort de detailkop bovenaan en met focus te krijgen, maar de hash en 'key={runId}' blijven gelijk, waardoor het focuseffect met '\[\]' niet opnieuw draait.
  - hoog: Negatieve bedragen moeten op elk scherm '−' tonen, maar Kerncijfers, Bevestiging en Snapshots geven '-4.39' nog als '-4,39' weer doordat hun gedeelde 'groupDigits' het ASCII-koppelteken letterlijk overneemt.
  - middel: Een documentvindplaats moet de opgeslagen bestandsnaam behouden, maar 'sourceLocation' stuurt ook documentvindplaatsen door 'reasonText', waardoor bijvoorbeeld 'bruto\_schuld\_totaal.pdf p. 15' verschijnt als 'Bruto schuld inclusief leases.pdf p. 15'.
  - Tegelijk met de controles (item #2867): controles green in 101 s, review in 135 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `37be1fba6116`, spec `1eb064ddce98`, bevindingen: 2
  - middel: Bij een documentbron moet de opgeslagen vindplaats herkenbaar blijven, maar 'sourceLocation' past 'reasonText' ook toe op bestandsnamen, waardoor 'bruto\_schuld\_totaal.pdf p. 15' verschijnt als 'Bruto schuld inclusief leases.pdf p. 15'.
  - middel: Bij negatieve slotkoersen die de import accepteert, toont de koersgrafiek op Overzicht een aslabel als '-75' terwijl het bedrag '−75' moet tonen, doordat 'axisText' rechtstreeks 'toLocaleString' aanroept en daarmee de omzetting in 'formatAmount' overslaat.
  - Tegelijk met de controles (item #2874): controles green in 67 s, review in 120 s

#### Acceptatieproeven

- Versie `b7077478933b`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-11-25 00:52:05: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
