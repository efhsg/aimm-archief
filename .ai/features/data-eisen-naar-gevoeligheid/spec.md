# Data-eisen naar gevoeligheid: eerste broncontrole

**Doel** — Elke nieuwe analyse toont voor elk aandeel per bronwaarde uit de openingsbalans hoeveel die mag
afwijken voordat het advies omslaat, en hoe zeker die waarde is. De kleinste afstand is de eerste
broncontrole. Ahold Delhaize op 20 november 2026 is het proefgeval.

**Vereiste kwaliteit** — Rekenversie 9. Analytics rekent elke afstand volledig door met de bestaande
rekenkern en beslislogica (A.10), zoals het [gevoeligheidsraster](../.archive/gevoeligheidsraster/spec.md).
API, scherm en rapport tonen opgeslagen waarden. Geen webrequest en geen AI. Ontwerp: canvas
[AIMM — Eerste broncontrole](https://claude.ai/artifact/AsvuQuQctxWdqC2rELB8B7); bij verschil gelden
deze spec en [ui.md](../../../.claude/rules/ui.md).

## Resultaat

1. **Afstand per run.** Voor `opening` (kas, bruto schuld, aandelen, werkkapitaal, omzet) en `ev_posten`
   (kortlopende beleggingen, minderheidsbelangen): de kleinste relatieve wijziging, in beide richtingen tot
   ±50%, waarbij de modelzone verandert. Geblokkeerd telt als zone; de overige invoer blijft vast.
   Vastgelegd: richting, afstand op 0,01 procentpunt, de waarde bij die afstand en de zone erna. Zonder
   omslag ‘geen omslag binnen 50%’, bij waarde nul ‘niet van toepassing’. Zonder bruikbare beginzone de
   status met reden uit A.10 en geen afstanden.
2. **Buffer apart.** Dezelfde afstand voor het bufferpad, in alle scenario’s en jaren tegelijk, als aanname.
3. **Zekerheid per post** uit de opgeslagen herkomst van de run: ‘analistinvoer’ (waarde met reden, zonder
   snapshotverwijzing), ‘bevestigd’ (twee of meer bronnen), ‘één bron’, ‘keuze’ of ‘afgeleid’.
4. **Rangorde.** Bronwaarden oplopend naar afstand; de eerste is de eerste broncontrole. Zekerheid
   verklaart, maar weegt niet mee.
5. **Tabblad Analyse.** Blok ‘Eerste broncontrole’ onder de uitkomst, zoals op het canvas:
   - kop ‘<Post> ligt het dichtst bij een omslag.’;
   - ‘Is <post> <afstand> hoger|lager, <waarde dan> in plaats van <waarde>, dan wordt het advies <zone>.’;
   - ‘Waarom deze eerst: de kleinste afstand van alle posten, en de waarde is <zekerheid>.’;
   - ingeklapt ‘Alle posten (7)’: post, waarde, zekerheid met herkomst, afstand met richting en balk
     (schaal 0–50%), advies dan; daaronder de buffer;
   - één regel: samenhangende posten, zoals kas en schuld in een cashpool, toetst deze controle niet.

   Neutrale stijl; ‘geblokkeerd’ en ‘niet van toepassing’ als badge, de rest gewone tekst.
6. **Rapport.** Een eigen pagina ‘Welke bron eerst?’ na ‘Waar rust het advies op?’, met dezelfde zin en
   tabel. Oudere runs houden hun rapport zonder deze pagina.

## Buiten deze opdracht

De knop ‘Laat <post> controleren’ en het voorstel: [broncontrole-opdracht](../broncontrole-opdracht/spec.md).
Samenhangende posten tegelijk wijzigen. Marge, verkoopmultiple en kₑ: die dekken raster en omslag-kₑ.

## Meetbare acceptatie

- **Rekentest op de [Ahold-fixture](../../../backend/tests/fixtures/ahold-raster-herkomst.md)** (invoerhash
  `907842b6…`, beginzone HOUDEN), ±0,02 procentpunt: omzet 2,96% hoger → KOPEN; aandelen 4,43% lager →
  KOPEN; bruto schuld 8,32% lager → KOPEN; kas 29,04% lager → geblokkeerd; kortlopende beleggingen ‘geen
  omslag binnen 50%’; minderheidsbelangen ‘niet van toepassing’; buffer 40,92% hoger → geblokkeerd.
  Vindplaats: berekend met rekenversie 8 op deze fixture, 30 november 2026.
- **Faalgeval:** zonder bruikbare beginzone de status met reden en geen afstanden.
- **Zekerheid:** een post met reden zonder snapshotverwijzing heet ‘analistinvoer’; een bevestigde
  snapshotwaarde met twee bronnen ‘bevestigd’.
- `sh scripts/check.sh` slaagt; frontendtypen uit OpenAPI. `aimm analyse herhaal` geeft 0 verschillen
  op v9 en weigert v8 zoals bij eerdere versies.
- **Ahold-stap `broncontrole`** in de ketenproef, met map `data-eisen-naar-gevoeligheid`: een v9-run met
  omzet als eerste broncontrole in API en rapportpagina.

## Beoordeelbare acceptatie

Erwin leest in het blok zonder de tabel te openen welke waarde het eerst telt, waarom, en wat er gebeurt
als die afwijkt.

## Beschermde invarianten

- Opgeslagen runs veranderen niet. Raster, omslaggewicht, omslag-kₑ en bestaande uitkomsten blijven gelijk.
- Snapshot en bronbevestigingsregels blijven intact. Geen webrequest in een lees- of analysepad.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `broncontrole`. Erwin opent de run-URL, leest
het blok in tabblad Analyse, klapt ‘Alle posten’ open, klikt op **Rapport maken** en vindt de pagina
‘Welke bron eerst?’.
