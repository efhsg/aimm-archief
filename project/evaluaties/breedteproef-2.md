# Tweede breedteproef — Novo Nordisk, Diageo, Air Liquide en Apple

Uitgevoerd op 8 december 2026 (7 december 23:51 tot 8 december 00:40 UTC) door Claude Code (Claude Opus 5.5).
Code: `main` op `f7d89d35`, in de wegwerp-worktree `aimm-spike-breedteproef-2`. Omgeving: eigen Compose-project
`aimm-aimm-spike-breedteproef-2-3eae` op de agent-engine, lege database, echte EODHD-, ESEF- en documentbronnen,
Codex (`gpt-6.1-sol`, CLI 0.172.0) voor zoeken, cijfers lezen, marktgegevens en de eerste analyse. Na afloop opgeruimd
met `down --volumes --remove-orphans`; het externe volume `aimm-codex` en de gebouwde images bleven staan. aimm-dev is
niet aangeraakt. Vergelijking: [eerste proef](breedteproef-europa.md) van 7 december op `36fddbc0`.

**Uitkomst:** Diageo en Air Liquide komen nu tot een eerste analyse (beide VERKOPEN). Novo Nordisk blokkeert op een
nieuwe plek: marktgegevens in DKK. Apple blokkeert omdat de vraag aan Codex te groot is.

## Aandelen en route

| Aandeel | Bijzonder | Notering |
|---|---|---|
| Novo Nordisk | DKK, aandelenklasse "Klasse B", ook kwartaalfilings in ESEF | NOVO-B.CO |
| Diageo | boekjaar tot 30 juni, rapporteert in USD, koers in pence | DGE.LSE |
| Air Liquide | halfjaar, ESEF loopt achter (geen 2025) | AI.PA |
| Apple | VS, geen ESEF, boekjaar eind september; alleen EODHD | AAPL.US |

Route via de API zoals de UI haar gebruikt: aandeel aanmaken uit `/securities/search` (MIC voor Apple via
`/securities/search/mic`), rapportage-identiteit vaststellen (Apple kreeg zelf `without_esef`), EODHD eod, div,
splits en fundamentals, ESEF waar er een LEI is, marktimport, Rapportages zoeken (ophalen, uitlezen en cijfers lezen
lopen daarna vanzelf), Bevestiging, snapshot op 8 december 2026 en de eerste analyse met horizon 5.

## Per stap

| Stap | Novo Nordisk | Diageo | Air Liquide | Apple |
|---|---|---|---|---|
| Aanmaken en rapportage-identiteit | werkt | werkt | werkt | werkt; zelf `without_esef` |
| EODHD en ESEF importeren | werkt; 4 filings, Q3 2026 geweigerd (register: 43 fouten) | werkt; 5 jaarfilings | werkt; laatste filing 2024 | EODHD werkt; 3.981 feiten |
| Boekjaren | 2023–2025 (ESEF); gat "3, nodig 5" | 2019–2025, label = beginjaar | 2020–2025; **2025 uit EODHD** | 1985–2026 (42, EODHD) |
| Rekenvaluta | **DKK** (jaarfiling 2025) | USD (ESEF) | EUR (EODHD 2025) | USD (EODHD) |
| Marktimport (≈6 min) | **deels mislukt, twee keer**: risicovrije rente, ERP, indexrendement | geslaagd, 5 begrippen | geslaagd, 5 begrippen | geslaagd, 5 begrippen |
| Rapportages zoeken | 11 kandidaten, 5 opgehaald; 6 SEC-filings HTTP 403 | 10 kandidaten, 9 opgehaald | 12 opgehaald, waarvan 2 Italiaans, 1 Frans | 12 opgehaald (10-K, 10-Q, persbijlagen) |
| Cijfers lezen | 7 aangenomen, 1 afgewezen; 6,5 min | 31 / 66; 21,9 min | 27 / 13; 27,3 min | **1 / 0; 23,5 min** |
| Bevestiging: verplicht bruikbaar | **21 van 21** | 20 van 21 (leasebetalingen) | 20 van 21 (aandelengebaseerde beloning) | 15 van 21 |
| Snapshot: verplicht beschikbaar | **23 van 23** | 22 van 23 | 22 van 23 | 17 van 23 |
| Eerste analyse | **mislukt**: "Marktgegevens ontbreken" | **gereed** in 4,3 min | **gereed** in 4,5 min, na 2 bijstelrondes | **mislukt**: Codex-invoer > 1.048.576 tekens |

Uitkomst van de twee analyses:

| | Diageo | Air Liquide |
|---|---|---|
| Modelzone | VERKOPEN | VERKOPEN |
| P0 | 26,51 USD (2.040 GBX × 1,2993) | 195 EUR |
| Koopgrens | 15,31 USD | 141,57 EUR |
| IRR bij P0 (q = 10%) | −1,9% | 3,0% |
| Eigenvermogenskosten | 7,9% | 8,1% |
| Historische K/W | geen enkel jaar | 2021–2025: 25,1–31,1 |

## Vergelijking met de eerste proef

| Eerste proef | Nu |
|---|---|
| Novo: "Rekenvaluta onbekend", 2 van 23 verplicht | **weg**: DKK uit de jaarfiling, 23 van 23 |
| Diageo en Air Liquide: aandelen_uitstaand ontbreekt bij de eerste analyse | **weg**: beide analyses gereed |
| Air Liquide: geen boekjaar 2025 | **weg**: 2025 uit EODHD |
| Diageo: omzet inclusief accijns (27,8 mld) | **weg**: netto-omzet 19,643 mld uit ESEF; EODHD 19,525 mld |
| Air Liquide: "in millions of euros" afgewezen (83 keer) | **weg**: 13 afwijzingen in totaal (redenen niet uitgesplitst) |
| Segmentcijfers: 435 van 700 afwijzingen | **weg** bij Diageo en Novo: geen segmentafwijzing meer |
| Diageo: boekjaar tot juni 2026 heet "2025" | **blijft** |
| Diageo: trading statements zonder cijfers | **blijft** |
| Air Liquide: Italiaanse persberichten | **blijft** |
| — | **nieuw**: marktgegevens buiten EUR en USD (Novo) |
| — | **nieuw**: te grote vraag bij lange EODHD-historie (Apple) |
| — | **nieuw**: aandelen_uitstaand per boekjaar ontbreekt als het boekjaar niet op 31 december eindigt |
| — | **nieuw**: resultaat vóór belasting uit de enkelvoudige jaarrekening (Air Liquide) |

## Bevindingen, op gewicht

### Blokkerend: geen analyse mogelijk

1. **Marktgegevens buiten EUR en USD.** De marktimport laat Codex een bron voorstellen en haalt die URL zelf op. Voor
   Novo (DKK) mislukte dat twee keer voor risicovrije rente en aandelenrisicopremie ("Bronfout bij ophalen
   (WebSourceUnavailableError)") en kwam er geen indexrendement ("Geen waarde met bron geleverd"). De eerste analyse
   weigert dan: "Marktgegevens ontbreken: Risicovrije rente, Aandelenrisicopremie, Impliciet indexrendement".
   `application/marktgegevens.py` geeft alleen voor EUR een bronvoorbeeld (ValueTrust); USD lukte zonder voorbeeld.
   Raakt waarschijnlijk elk aandeel met rekenvaluta DKK, SEK, NOK, CHF, JPY en dergelijke; alleen DKK is getoetst.
   Welke URL Codex voorstelde: onbekend, de reden logt hem niet.
2. **Vraag aan Codex te groot bij lange historie.** Apple heeft 42 boekjaren uit EODHD (1985–2026). Het snapshot telt
   784 waarden (479 kB JSON, tegen 207 kB bij Diageo en 113 kB bij Novo). De aannamestap stuurt snapshot,
   boekjaarhistorie en tot 300.000 tekens passages mee; Codex weigert: "Input exceeds the maximum length of 1048576
   characters". De passages zijn begrensd, het snapshot en de historie niet. Raakt elk aandeel waarvan de boekjaren uit
   EODHD komen met een lange historie: alle aandelen zonder ESEF.

### Onjuiste of botsende waarden

3. **Aandelen_uitstaand per boekjaar ontbreekt bij een boekjaar dat niet op 31 december eindigt.** EODHD zet
   `outstandingShares.annual` altijd op 31 december (Diageo: 2025-12-31, 2024-12-31 …; per kwartaal wel 30 juni).
   AIMM koppelt die alleen aan een boekjaar met hetzelfde einde. Bij Diageo ontbreekt de stand daardoor in elk jaar:
   de K/W en EV/EBITDA zijn voor geen enkel jaar en ook bij P0 niet berekenbaar ("aandelen_uitstaand ontbreekt"),
   terwijl de opening wel 2.222.460.000 aandelen heeft. Apple heeft hetzelfde gat (2024–2026). Raakt elk boekjaar
   dat niet op 31 december eindigt.
4. **Resultaat vóór belasting uit de enkelvoudige jaarrekening.** Air Liquide: 619,2 mln EUR (2025) en 1.897 mln
   (2024) uit het URD 2025, p. 265, de tabel "Statutory accounts on the parent company". Het geconsolideerde resultaat
   is veel hoger; de belastinglast in hetzelfde boekjaar is 1.230,5 mln en de nettowinst 3.517,9 mln. Geen controle
   hield dit tegen; de analyse gebruikte de waarde niet zichtbaar (belastingtarief 25–28%). Raakt elk jaarverslag met
   zowel geconsolideerde als enkelvoudige cijfers, zoals Franse URD's.
5. **K/W bij P0 na een bonusuitgifte.** Air Liquide gaf op 8 juni 2026 een bonusaandeel (11 voor 10). De K/W bij P0
   (31,98) deelt P0 na de uitgifte (195 EUR) door de winst per aandeel met de stand van eind 2025 (577.017.000):
   195 / (3.517,9 mln / 577,0 mln) = 31,98. Met de aangepaste stand is het ongeveer 35. De opening gebruikt wel de
   nieuwe stand (636.605.000). Raakt elk aandeel met een splitsing of bonusuitgifte tussen het laatste boekjaar en de
   peildatum.
6. **Boekjaarlabel blijft.** Diageo's boekjaar tot 30 juni 2026 heet "2025", ook in Rapportages zoeken. Apple's
   boekjaar tot september 2026 heet wel "2026", naar het eindjaar. Een boekjaar dat precies half in twee
   kalenderjaren valt, krijgt dus het beginjaar.
7. **Uitkeringsrendement en indexvergelijking ontbreken bij beide analyses.** "Dividend: de bron moet uiterlijk op de
   koersdatum van P0 beschikbaar zijn" en "De peildata van indexrendement en P0 verschillen". Oorzaak onbekend; mogelijk
   telt de importdatum (8 december lokale tijd) na de koersdatum (7 december).
8. **Diageo: leasebetalingen ontbreken.** Cijfers lezen wees 114, 104 en 126 af: "regellabel en getal staan niet samen
   op één regel van die pagina". Daardoor is de kasbrugtoets niet van toepassing. Raakt PDF's waarin een label over
   twee regels loopt.

### Kosten zonder baat

9. **Apple: 12 figure-runs, 23,5 minuten, één aangenomen waarde.** Elf runs leverden niets. Het 10-K 2026 bevat
   "Income before provision for income taxes" (de passages zijn leesbaar), maar resultaat vóór belasting bleef
   ontbrekend. Oorzaak onbekend.
10. **Kwartalen bij halfjaarrapporteerders en persberichten.** Diageo: vier trading statements en twee
    halfjaarberichten zonder cijfers (6 runs, 6,7 min). Air Liquide: 5 runs zonder cijfers (10,6 min).
11. **Taal.** Air Liquide: twee persberichten van it.airliquide.com en één Frans halfjaarbericht. Het Italiaanse
    bericht over 2025 leverde wel leasebetalingen en betaalde rente.
12. **Diageo: 30 van 66 afwijzingen** op opname en aflossing van schuld ("meer dan één waarde"). Of een berekening die
    begrippen leest: niet nagekeken.

## Apple: is EODHD alleen goed genoeg?

Niet voor een eerste analyse. Zes verplichte posten voor boekjaar 2026 ontbreken:

| Post | Waarom het ontbreekt | SEC-XBRL zou helpen |
|---|---|---|
| resultaat vóór belasting | EODHD heeft `incomeBeforeTax` (159.237 mln), maar AIMM mapt het bewust niet; uit het 10-K kwam niets | ja (verwachting) |
| rentelasten | EODHD `interestExpense` leeg sinds FY2024 | onbekend; Apple toont de post niet apart |
| rentebaten | EODHD `interestIncome` leeg | onbekend |
| betaalde rente buiten CFO | geen EODHD-veld; onder US GAAP zit betaalde rente in de operationele kasstroom (0) | nee, een regel |
| leasebetalingen | geen EODHD-veld | ja (verwachting) |
| minderheidsbelangen | geen EODHD-waarde; Apple heeft er geen (0) | nee, een regel |

Daarnaast ontbreken aandelen_uitstaand per boekjaar (bevinding 3) en het gewogen gemiddelde aantal aandelen in elk
jaar; alleen 2023 kwam uit het 10-K. Wat EODHD wel goed geeft: omzet, bedrijfsresultaat, afschrijvingen,
aandelengebaseerde beloning, belasting, nettowinst, kasstromen, capex, balansposten, koersen, dividend en splitsingen,
en een sluitende boekjaarkalender. Documenten vulden het gat niet aan (bevinding 9).

Oordeel: SEC-XBRL is nodig voor de posten die het jaarverslag gestructureerd heeft (resultaat vóór belasting,
leasebetalingen, aandelenstand op het boekjaareinde, gewogen gemiddelde). Of XBRL ook rente dekt: onbekend. Nul voor
minderheidsbelangen en betaalde rente buiten CFO is een regel, geen bron. Ook met XBRL blijft bevinding 2 Apple
blokkeren.

## Wat werkte

- Alle vier: aanmaken, rapportage-identiteit (ook zonder ESEF), EODHD- en ESEF-import.
- De vier herstelde punten uit de eerste proef (zie Vergelijking).
- Diageo en Air Liquide: volledige keten tot een eerste analyse; de controle stuurde Air Liquide twee keer bij
  (snapshotverwijzing voor de aandelen, kasbrug) en sloot daarna af.
- Diageo: P0 in USD uit pence en GBP met de wisselkoers van de koersdatum.
- Air Liquide: historische K/W voor 2021–2025, het eerste aandeel buiten ASML en Ahold waarbij die werkt.
- Cijfers lezen wijst veel minder af dan in de eerste proef: 80 tegen 700 afwijzingen voor de drie Europese aandelen.

## Niet getoetst

- Of Novo met drie boekjaren (gat "nodig 5") door de analyse komt: de marktgegevens blokkeerden eerder.
- De SEC-6-K's van Novo: zes kandidaten gaven HTTP 403. De `.env` van deze worktree had geen `AIMM_CONTACT`, de
  hoofdinstantie wel; dit is een eigenschap van de proefomgeving.
- Codex-kosten in tokens: niet zichtbaar in AIMM; alleen de duur staat hierboven.
- De juistheid van de getallen in de analyses buiten bevindingen 4 en 5.
- Apple na een kleinere vraag, en wat SEC-XBRL werkelijk levert.

## Aanbevolen volgorde

1. **Begrens de vraag van de eerste analyse** (bevinding 2): alleen de boekjaren die de analyse leest. Klein;
   deblokkeert Apple en elk aandeel zonder ESEF.
2. **Marktgegevens buiten EUR en USD** (bevinding 1): een bronvoorbeeld of vaste bron per valuta; deblokkeert Novo.
3. **Aandelen_uitstaand bij een boekjaar dat niet in december eindigt** (bevinding 3): neem de kwartaalstand op het
   boekjaareinde. Dit herstelt de K/W voor Diageo en Apple.
4. **Enkelvoudige jaarrekening weren** (bevinding 4) en **K/W bij P0 na een splitsing** (bevinding 5).
5. **SEC-XBRL** voor Apple en andere Amerikaanse aandelen, samen met het boekjaarlabel (bevinding 6).
6. Daarna een derde proef op dezelfde vier aandelen, met `AIMM_CONTACT` in de `.env`.
