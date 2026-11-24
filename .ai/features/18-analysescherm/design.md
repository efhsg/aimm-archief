# Ontwerp — Analysescherm

Dit bestand legt de opbouw vast van het canvas
["Analysescherm review"](https://claude.ai/artifact/EGwYD2gvhDq45JFg1HA6tp). Het canvas is privé;
een agent volgt dit bestand. Bij verschil gaan [spec.md](spec.md) en de
[UI-regels](../../../.claude/rules/ui.md) voor.

De getallen komen uit het [verslag van opdracht 9](../.archive/09-verkoop-omslag/implementation/report.md)
(Ahold, P0 €34,58, q 10%). Tijdstippen, peildata, herkomstteksten, EBIT-margewaarden en
gewichten zijn illustratief. `[blokhaken]` markeren een onbekende waarde.

## Lijst

Kaart **Analyses**, rechts in de kop "8 analyses · nieuwste eerst · bedragen in EUR". De
gekozen analyse heeft een gemarkeerde rij. Onder de tabel: "Analyses en varianten ontstaan via
de CLI. Dit scherm leest alleen."

| Nr. | Tijdstip | Peildatum snapshot | P0 | q | Verkoopmethode | K(q) | IRR | q bij P0 | Variant van |
|---:|---|---|---:|---:|---|---:|---:|---|---|
| 8 | 22 nov 2026, 23:12 | 21 nov 2026 | 34,58 | 10% | economisch | 34,58 | 10,00% | [uit ongeronde K(q)] | nr. 1 · Markt · kₑ |
| 7 | 22 nov 2026, 23:12 | 21 nov 2026 | 34,58 | 10% | EV/EBITDA | 34,58 | 10,00% | [uit ongeronde K(q)] | nr. 4 · 3 scenario's · verkoop op H |
| 6 | 22 nov 2026, 23:11 | 21 nov 2026 | 34,58 | 10% | P/FCFE | 29,45 | 3,79% | q niet gehaald | nr. 1 · Alle scenario's · verkoop op H |
| 5 | 22 nov 2026, 23:11 | 21 nov 2026 | 34,58 | 10% | EV/EBITDA | 32,64 | 7,74% | q niet gehaald | nr. 4 · Markt · bèta, D/E, belasting |
| 4 | 22 nov 2026, 23:11 | 21 nov 2026 | 34,58 | 10% | EV/EBITDA | 32,64 | 7,74% | q niet gehaald | nr. 3 · Negatief · verkoop op H |
| 3 | 22 nov 2026, 23:11 | 21 nov 2026 | 34,58 | 10% | EV/EBITDA | 33,05 | 8,22% | q niet gehaald | nr. 1 · Alle scenario's · verkoop op H |
| 2 | 22 nov 2026, 23:10 | 21 nov 2026 | 34,58 | 10% | economisch | 40,88 | 16,72% | q gehaald | nr. 1 · Basis · EBIT-marge |
| 1 | 22 nov 2026, 23:10 | 21 nov 2026 | 34,58 | 10% | economisch | 45,27 | 21,00% | q gehaald | — |

Het tijdstip is de link naar de analyse. "q gehaald" en "q niet gehaald" zijn badges. De
ouders en gewijzigde aannames zijn afgeleid uit het verslag; de live-proef bevestigt ze.

## Eén analyse

Een kaart onder de lijst met de kop "Analyse nr. 2 · 22 nov 2026, 23:10 · variant" en de knop
**Sluiten**. De blokken staan in deze volgorde:

1. **Kopregel:** q 10% eigen rendementseis · Verkoopmethode economisch · H 3 jaar · N [n] jaar ·
   kₑ 5,97% kapitaalkosten · Peildatum snapshot 21 nov 2026. Bij multipleverkoop staat na kₑ
   ook de omslag-kₑ (7,64% bij nr. 3).
2. **Uitkomst bij P0**, vijf tegels naast elkaar:
   - P0 €34,58, met "slotkoers 21 nov 2026";
   - Gewogen K(q) €40,88, met de badge voor q en "koopgrens bij q 10%";
   - Gewogen IRR 16,72%, met "bij P0";
   - Stressverlies bij P0 19,62%, met "stresspad negatief";
   - Gewogen omslagmultiple, met "nu 6,36× bij P0 · historisch [laag]–[hoog]". Bij
     economische verkoop staat in de tegel de badge "niet van toepassing"; bij nr. 3 6,62×.
3. **Variant van analyse nr. 1** met de link "ouder openen". Tabel Gewijzigde invoer | Oud |
   Nieuw. Per zijde staat de waarde met daaronder de herkomst, de reden of "Geen opgeslagen
   herkomst of reden.":
   - nr. 2: drie rijen "Basis · EBIT-marge · 2026", "· 2027" en "· 2028";
   - nr. 3: één rij "Alle scenario's · verkoop op H", oud "economisch", nieuw "6,36× EV/EBITDA"
     met "Herkomst: EV/EBITDA bij P0, boekjaar 2025".
4. **Effect van de variant**, tabel Maat | Oud | Nieuw | Verschil:

   | Maat | Oud | Nieuw | Verschil |
   |---|---:|---:|---:|
   | Gewogen K(q) | 45,27 | 40,88 | −4,39 |
   | Gewogen IRR | 21,00% | 16,72% | −4,28 pp |
   | Basis · V0 | 54,13 | 44,35 | −9,78 |
   | Basis · P[H] | 55,92 | 45,61 | −10,31 |
   | Negatief, Bescheiden tegenvaller en Positief · V0 en P[H] | ongewijzigd | | 0 |

   Eronder: "Verschil is nieuw min oud, zoals opgeslagen; alleen afgerond voor weergave."
5. **Scenario's**, tabel Scenario | Gewicht | V0 | P[H] | Verkoop op H | M(q) | IRR | K_s |
   Omslagmultiple. Voorbeeld nr. 3:

   | Scenario | Gewicht | V0 | P[H] | Verkoop op H | M(q) | IRR | K_s | Omslagmultiple |
   |---|---:|---:|---:|---:|---:|---:|---:|---:|
   | Negatief | [%] | 23,59 | 24,27 | 22,75 | [M(q)] | [IRR] | 20,09 | 9,29× |
   | Bescheiden tegenvaller | [%] | 44,49 | 45,84 | 33,39 | [M(q)] | [IRR] | 30,67 | 6,99× |
   | Basis | [%] | 54,13 | 55,92 | 37,81 | [M(q)] | [IRR] | 35,07 | 6,29× |
   | Positief | [%] | 65,28 | 68,02 | 41,69 | [M(q)] | [IRR] | 38,90 | 5,76× |

   Bij multipleverkoop staat eronder: "P[H] is de economische waarde op H, Verkoop op H de
   prijs bij 6,36× EV/EBITDA. Het verschil is de herwaardering die de economische methode
   veronderstelt." Bij economische verkoop vervalt de kolom Omslagmultiple; één zin zegt dan
   dat die niet van toepassing is.
6. **Stress en toetsen** links, **Omgekeerde toets** rechts:
   - Stressverlies bij K(q), Positielimiet (met "concentratiegrens bindt: ja/nee") en P/FCFE op
     H zonder herwaardering;
   - de omgekeerde toets als één of twee zinnen: welke groei of marge de koers inprijst, met
     de vaste invoer genoemd.
7. **Historische multiples**, tabel Boekjaar | Slotkoers | K/W | EV/EBITDA | Koersbron, met
   een rij per boekjaar, de rij Bandbreedte ("alleen jaren met bruikbare waarde") en de rij
   "Bij P0 · boekjaar 2025" (34,58 en 6,36×).
8. **Meer gegevens**, ingeklapt: reken- en contractversie, koersdatum P0 met bron,
   kₑ-zoekinterval met herkomst, per scenario impliciet LT-rendement, indexvergelijking en
   jaar-H-brug, multiples van P[H] in de basis en de openingsposten (aandelen 881.000.000,
   omzet, cash, bruto schuld, werkkapitaal) met herkomst.

Licht en donker hebben dezelfde opbouw; alleen de tokens verschillen.

## Telefoon (375 px)

- **Lijst:** gestapelde items. Regel 1: "Nr. 6 · 22 nov 2026, 23:11" als link, rechts
  "K(q) €29,45". Regel 2: de badge voor q, dan methode, IRR, P0 en q. Regel 3 bij een variant:
  "Variant van nr. 1 · Alle scenario's · verkoop op H". Tabbladen schuiven horizontaal; de
  pagina niet.
- **Detail:** de kopregel loopt door over meerdere regels. De tegels staan twee aan twee; de
  omslagmultiple krijgt de volle breedte. Gewijzigde invoer is een lijst met per pad een regel
  Oud en een regel Nieuw. Het effect is een compact raster van vier kolommen. Scenario's zijn
  een lijst met K_s rechts, daaronder het gewicht en "V0 · P[H] · verkoop op H".

## Toestanden

| Toestand | Weergave |
|---|---|
| Geen analyses | Blok met kop "Nog geen analyses" en de zin "Analyses en varianten ontstaan via de CLI met `aimm analyse run`. Daarna verschijnen ze hier." |
| Onbekende run in het adres | Alert binnen Analyse: "Deze analyse bestaat niet bij Ahold Delhaize. Het adres wijst naar een onbekende run.", met de knop **Naar alle analyses**. De lijst blijft zichtbaar. |
| Oudere versie | Een ontbrekend veld toont "niet in deze versie" als gewone tekst, zonder getal of badge. |
| Geblokkeerde K(q) | Badge "geblokkeerd" met de reden ("Kredietvoorwaarden ontbreken."), geen getal. In het effect "geen verschil"; in de lijst dezelfde badge bij "q bij P0". |
| Conditioneel | Het getal uit `toon` blijft staan, met de badge "conditioneel" en de reden letterlijk uit `toon`. |
| Laden | `role="status"` met grijze regels, alleen binnen Analyse. |
| Fout | Alert binnen Analyse met de oorzaak en de knop **Opnieuw proberen**. |
