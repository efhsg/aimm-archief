# Data-eisen naar gevoeligheid: omslagafstand per bronwaarde

**Doel** — Elke nieuwe analyse toont voor elk aandeel per bronwaarde uit de openingsbalans hoeveel die mag
afwijken voordat de modelzone omslaat. De kleinste afstand is de eerste broncontrole. Ahold Delhaize op
20 november 2026 is het proefgeval.

**Vereiste kwaliteit** — Rekenversie 9. Analytics rekent elke afstand volledig door met de bestaande
rekenkern en beslislogica (A.10), zoals het [gevoeligheidsraster](../.archive/gevoeligheidsraster/spec.md).
Adapter en rapport tonen opgeslagen waarden. Geen webrequest en geen AI.

## Resultaat

1. **Omslagafstand per run.** Voor `opening` (kas, bruto schuld, aandelen, werkkapitaal, omzet) en
   `ev_posten` (kortlopende beleggingen, minderheidsbelangen): de kleinste relatieve wijziging, in beide
   richtingen tot ±50%, waarbij de modelzone verandert. Geblokkeerd telt als zone. De overige invoer blijft
   vast. Vastgelegd: richting, afstand in procenten op 0,01 procentpunt, de waarde bij die afstand en de zone
   erna. Zonder omslag binnen ±50% ‘geen omslag binnen 50%’. Bij waarde nul ‘niet van toepassing’.
2. **Buffer apart.** Dezelfde afstand voor het bufferpad, in alle scenario’s en jaren tegelijk. Gemarkeerd
   als aanname, niet als bronwaarde.
3. **Rangorde.** Bronwaarden oplopend naar afstand. De eerste is de eerste broncontrole.
   Zonder bruikbare beginzone geldt de status met reden uit A.10 en volgt geen tabel.
4. **Rapport.** Op de pagina ‘Waar rust het advies op?’ staat bovenaan één regel:
   ‘Eerste broncontrole: <post> · <richting en afstand> · daarna <zone>’. Daaronder staat een tabel met per
   post de waarde, de bronmarkering die het rapport al voor die invoer gebruikt, de afstand, de waarde bij de
   afstand en de zone erna. De buffer staat onder de tabel. Eén regel vermeldt: ‘Per post, overige invoer
   vast.’ Zonder raster staat de pagina er met alleen deze tabel.

## Buiten deze opdracht

Het opzoeken van de bron en een voorstel voor analistinvoer door een achtergrondbeurt (fase 2).
Gelijktijdige wijziging van samenhangende posten, zoals kas en schuld in een cashpool.
Modelkeuzes zoals marge, verkoopmultiple en kₑ: die dekken het raster en omslag-kₑ al.

## Meetbare acceptatie

- **Rekentest op de [Ahold-fixture](../../../backend/tests/fixtures/ahold-raster-herkomst.md)** (invoerhash
  `907842b6…`, beginzone HOUDEN). Verwacht, ±0,02 procentpunt:
  - omzet +2,96% → KOPEN;
  - aandelen −4,43% → KOPEN;
  - bruto schuld −8,32% → KOPEN;
  - kas −29,04% → geblokkeerd;
  - kortlopende beleggingen ‘geen omslag binnen 50%’;
  - minderheidsbelangen ‘niet van toepassing’;
  - buffer +40,92% → geblokkeerd.

  Eerste broncontrole: omzet. Vindplaats: berekend met rekenversie 8 op deze fixture, 30 november 2026.
- **Faalgeval:** een invoer zonder bruikbare beginzone geeft de status met reden en geen tabel.
- `sh scripts/check.sh` slaagt. `aimm analyse herhaal` geeft 0 verschillen op v9 en weigert v8 zoals bij
  eerdere versies.
- **Ahold-stap `broncontrole`** in de ketenproef, met map `data-eisen-naar-gevoeligheid`. Een v9-run legt de
  afstanden vast en de PDF-pagina toont de regel en de tabel met omzet als eerste broncontrole.

## Beoordeelbare acceptatie

Erwin ziet in één regel welke bron hij eerst opent en wat er gebeurt als die bron afwijkt. De tabel laat
zien welke posten ruim staan.

## Beschermde invarianten

- Opgeslagen runs veranderen niet. Oudere runs houden hun rapport zonder deze tabel.
- Raster, omslaggewicht, omslag-kₑ en alle bestaande uitkomsten blijven gelijk.
- Snapshot en bronbevestigingsregels blijven intact. Geen webrequest in een lees- of analysepad.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie`
Erwin opent de run-URL van de stap `broncontrole`, klikt op **Rapport maken** en leest op ‘Waar rust het
advies op?’ de eerste broncontrole en de tabel.
