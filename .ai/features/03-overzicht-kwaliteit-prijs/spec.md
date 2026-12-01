# Overzicht rond kwaliteit en prijs

**Doel** — Overzicht beantwoordt per aandeel eerst drie vragen, elk in een eigen kaart: hoe goed is het
bedrijf (Kwaliteit), wat vraagt de koers (Prijs) en past het bij mij (Persoonlijke beslissing). Het
[herontwerp](../../../project/price_quality_analysis/herontwerp_kwaliteit_prijs.md#1-de-uitkomst-voor-de-belegger)
houdt die oordelen gescheiden.

**Vereiste kwaliteit** — Alleen opgeslagen velden van de analyse en haar snapshot; geen nieuwe berekening,
rekenversie of run. Het scherm rekent niets ([ui.md](../../../.claude/rules/ui.md)). Elk getal staat op één plek.
Indeling, elementen, bronvelden en schalen: [design.md](design.md).
**Voorwaarde:** start pas na de release van [Eerste analyse opstellen](../.archive/02-eerste-analyse-opstellen/spec.md);
Overzicht hergebruikt haar POST, toelating en status.

## Resultaat

1. **Bron.** Overzicht leest de analyse met het hoogste nummer via `GET …/analyses` en `GET …/analyses/{run_id}`,
   met haar nieuwste aanbeveling en beslissing. Jaarcijfers komen uit het snapshot van die analyse (`snapshot_id`),
   niet uit het nieuwste dossiersnapshot. Is er een nieuwer toegelaten snapshot, dan zegt een regel dat, met een
   link naar Analyse. Zonder analyse: nieuwste snapshot en de toestand ‘vóór de eerste analyse’ uit design.md.
2. **Lees-API.** `Analyse` krijgt drie velden, alleen als projectie: `omzetgroei_historie` uit
   `historie.boekjaren[].maatstaven.omzetgroei` (runs zonder historie: status ‘niet in deze versie’);
   `beslissende_lacunes` uit de opgeloste invoer; `volgmoment` uit dezelfde functie als het rapport
   ([volgmoment-model](../.archive/volgmoment-model/spec.md#resultaat)), met periode, volgdatum en drempel met
   richting en gevolg, of de status met reden. Rapport en Overzicht delen die ene functie.
3. **Kwaliteitskop.** De kop van `kwaliteitsoordeel` (vóór ‘: ’, hoogstens 40 tekens) begint met Uitstekend,
   Goed, Redelijk, Zwak of Onzeker, gevolgd door het einde, een spatie of een komma. Instructie en schema van de
   aanbevelingsopdracht vragen dat; `geldigheid()` weigert een andere kop met reden, ook bij `aimm aanbeveling
   vastleggen`. Geen automatische herstelbeurt: de opdracht wordt ‘mislukt’ met reden en Analyse biedt de
   bestaande herpoging. Een opgeslagen vrije kop blijft leesbaar en verschijnt zoals hij is.
4. **Kaarten.** Kwaliteit, Prijs en Persoonlijke beslissing volgens design.md, daaronder Dragende aannames,
   Open punten, Volgmoment en Overige kerncijfers. Kerncijfers, Koers, Dividend, Te doen, Laatste notitie en
   Dekking vervallen van Overzicht; de Te doen-punten en hun mechanisme gaan op in Open punten.
5. **Toestanden.** Laden, fout en ‘niet bruikbaar’ per kaart volgens [ui.md](../../../.claude/rules/ui.md#schermen-en-huisstijl):
   een maat zonder waarde toont haar status en reden; een kaart toont nooit een oude stand.
6. **Grafieken.** HTML of inline SVG zonder bibliotheek; tekst in vaste grootte; op 375 px past elke grafiek
   zonder horizontaal scrollen. Elke referentielijn valt binnen de as. Nieuwe regel in ui.md onder **Grafiek**.
7. **Proefaanbeveling.** `scripts/aanbeveling-proef.py` legt een kwaliteitskop vast die aan 3 voldoet.

## Buiten deze opdracht

Prijsoordeel goedkoop/fair/duur, bewijskracht, oordeel per kwaliteitsonderwerp, effect per dragende
aanname en positie (stap 2, nieuwe velden). Donkere variant van het canvas. Wijzigingen aan tabblad Analyse.

## Meetbare acceptatie

- **Eenheidstests.** Kwaliteitskop: ‘Goed, sterke schaal: …’ geldig, ‘Sterke schaal: …’ geweigerd met reden;
  een opgeslagen vrije kop wordt teruggelezen. `omzetgroei_historie`: opgeslagen reeks één-op-één; run zonder
  historie geeft ‘niet in deze versie’. `volgmoment`: gelijk aan de rapportuitkomst voor dezelfde run.
- `sh scripts/check.sh` slaagt. Frontendtypen uit OpenAPI.
- **Ahold-ketenstap `overzicht`** (map `03-overzicht-kwaliteit-prijs`, na `advies`). Open Overzicht van Ahold met e2e
  op 1280 en 375 px, voor de analyse met het hoogste nummer. Toets na dezelfde afronding en eenheid als het
  scherm tegen `GET …/analyses/{run_id}`: gewogen IRR, omgekeerde omzetgroei, vier koopgrenzen, volgdatum en
  drempel. Toets dat de kwaliteitskop met een woord uit 3 begint, dat de jaarcijfers die van het runsnapshot
  zijn en dat `scrollWidth` = `innerWidth`. Schrijf screenshots naar `artifacts/acceptatie/`.

## Beoordeelbare acceptatie

Overzicht lijkt op de artboards uit design.md op 1280 en 375 px; het verslag noemt afwijkingen met reden.
In één blik zijn kwaliteit, prijs en persoonlijke uitkomst te onderscheiden.

## Beschermde invarianten

- Rekenkern, runs, rekenversie, snapshots en tabblad Analyse blijven gelijk; geen webrequest of LLM bij lezen.
- Jaarcijfers en verloop tonen alleen snapshotwaarden; het scherm leidt geen getal af.
- Rapport toont hetzelfde volgmoment als vóór de wijziging.
- Bevestiging en de Te doen-punten per oorzaak blijven gelden. Geen nieuwe dependency of grafiekbibliotheek.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `overzicht` met zijn afhankelijkheden.
Erwin opent in de acceptatieomgeving Overzicht van Ahold op desktop en telefoon, en van een aandeel zonder analyse.
