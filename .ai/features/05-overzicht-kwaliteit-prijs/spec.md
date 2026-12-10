# Overzicht rond kwaliteit en prijs

**Doel** — Drie kaarten per aandeel tonen bedrijfskwaliteit (Kwaliteit), wat de koers vraagt (Prijs)
en of het aandeel bij mij past (Persoonlijke beslissing). [Herontwerp](../../../project/price_quality_analysis/herontwerp_kwaliteit_prijs.md#1-de-uitkomst-voor-de-belegger).

**Vereiste kwaliteit** — Lees opgeslagen gegevens zonder nieuwe berekening, rekenversie of run.
Elk getal staat op één plek. Volg [design.md](design.md) en [ui.md](../../../.claude/rules/ui.md).
Start na release van [Eerste analyse opstellen](../.archive/02-eerste-analyse-opstellen/spec.md#resultaat).

## Resultaat

1. **Bron.** Lees via `GET …/analyses` en `GET …/analyses/{run_id}` de analyse met het hoogste nummer, haar
   nieuwste aanbeveling en beslissing. Jaarcijfers uit het runsnapshot (`snapshot_id`). Meld een nieuwer toegelaten
   snapshot met link naar Analyse. De kop toont de laatste lokale slotkoers met datum uit Bedrijfsdata.
   Toon dividend per aandeel uit `market-summary` buiten de boekjaarcijfers, per kalenderjaar (ex-datum) en
   valuta, met bronlabel ‘Bedrijfsdata’. Zonder analyse: jaarcijfers uit het nieuwste snapshot en hergebruik van
   de eerste-analysestand met knop bij een snapshot, dezelfde POST, opdrachtstatus en herstelreden bij ontbrekende marktgegevens.
2. **Lees-API.** Drie projecties in `Analyse`: `omzetgroei_historie` uit
   `historie.boekjaren[].maatstaven.omzetgroei` (runs zonder historie: status ‘niet in deze versie’);
   `beslissende_lacunes` uit de opgeloste invoer; `volgmoment` via de gedeelde rapportfunctie op de lokale
   boekjaarkalender en run ([volgmoment-model](../.archive/volgmoment-model/spec.md#resultaat)), met periode,
   volgdatum en drempel met richting en gevolg, of status met reden.
3. **Kwaliteitskop.** De kop van `kwaliteitsoordeel` (vóór ‘: ’, maximaal 40 tekens) begint met Uitstekend,
   Goed, Redelijk, Zwak of Onzeker, gevolgd door het einde, een spatie of een komma. Opdrachtinstructie en schema
   vragen dit. `geldigheid()` weigert met reden, ook bij `aimm aanbeveling vastleggen`. Geen automatische
   herstelbeurt: ‘mislukt’ met reden en herpoging in Analyse. Toon opgeslagen vrije koppen letterlijk.
4. **Kaarten.** Toon `stress.verlies_p0` volgens de [rapportvoorpagina](../.archive/rapport-voorpagina/spec.md#resultaat), resultaat 2.
   Kerncijfers, Koers, Dividend, Te doen, Laatste notitie en Dekking vervallen als kaarten. Open punten hergebruikt
   ‘Te doen’ als groep voor alle punten uit Documenten, Bevestiging en Bedrijfsdata.
5. **Toestanden.** Per kaart laden en fouten volgens ui.md, status en reden bij een maat zonder waarde, nooit een oude stand.
6. **Grafieken.** Vaste tekstgrootte, geen horizontaal scrollen op 375 px en elke referentielijn binnen haar as.
7. **Proefaanbeveling.** `scripts/aanbeveling-proef.py` bewaart een kwaliteitskop volgens 3.

## Buiten deze opdracht

Prijsoordeel goedkoop/fair/duur, bewijskracht, oordeel per kwaliteitsonderwerp, effect per dragende
aanname en positie (stap 2, nieuwe velden). Donkere variant van het canvas. Wijzigingen aan tabblad Analyse.

## Meetbare acceptatie

- **Eenheidstests.** ‘Goed, sterke schaal: …’ geldig, ‘Sterke schaal: …’ geweigerd met reden, opgeslagen vrije kop teruggelezen.
  Omzetgroeireeks één-op-één, zonder historie ‘niet in deze versie’. Volgmoment komt per run overeen met het rapport.
- **Lacune.** Nieuwste proefrun bevat ‘Kredietvoorwaarden ontbreken.’, zichtbaar in lees-API en Open punten.
- **Browserproef.** Klik **Eerste analyse opstellen** in Overzicht met startsnapshot en testprovider.
  Toets één gestarte opdracht, ‘bezig’ en daarna de opgeslagen analyse in de drie kaarten.
- `sh scripts/check.sh` slaagt. Frontendtypen uit OpenAPI.
- **Ahold-ketenstap `overzicht`** (map `05-overzicht-kwaliteit-prijs`, na `advies`). Maak een nieuwer toegelaten
  snapshot met een zichtbaar afwijkend jaarcijfer. Open Overzicht met e2e op 1280 en 375 px bij het hoogste analysenummer.
  Vergelijk op weergaveprecisie gewogen IRR, omgekeerde omzetgroei, vier koopgrenzen, volgdatum en drempel met
  `GET …/analyses/{run_id}`, en jaarcijfers met het runsnapshot. Toets de melding met link naar Analyse,
  de kwaliteitskop volgens 3 en `scrollWidth` = `innerWidth`. Screenshots in `artifacts/acceptatie/`.

## Beoordeelbare acceptatie

Volg de artboards op 1280 en 375 px. Motiveer afwijkingen in het verslag. De drie oordelen zijn in één blik
te onderscheiden. Open punten toont een punt uit Documenten of Bedrijfsdata met reden en link. Dividend
staat apart met kalenderjaar, valuta en bronlabel.

## Beschermde invarianten

- Rekenkern, runs, rekenversie, snapshots en tabblad Analyse blijven gelijk; geen webrequest of LLM bij lezen.
- Jaarcijfers en verloop tonen alleen snapshotwaarden; het scherm leidt geen getal af.
- Rapport behoudt zijn volgmoment, getoetst met de onafhankelijke controle uit `voorpagina`.
- Bevestiging en de Te doen-punten per oorzaak blijven gelden. Geen nieuwe dependency of grafiekbibliotheek.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `overzicht` met afhankelijkheden en zet een dossier zonder analyse klaar.
Erwin bekijkt Overzicht voor Ahold op desktop en telefoon en voor het dossier zonder analyse.
