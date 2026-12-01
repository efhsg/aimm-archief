# Data-eisen naar gevoeligheid: eerste broncontrole

**Doel** — Elke nieuwe analyse toont per bronwaarde de afstand tot een andere modelzone en de zekerheid.
Proef: Ahold Delhaize, 20 november 2026.

**Vereiste kwaliteit** — V9. Analytics herrekent met de rekenkern en A.10 zoals het
[gevoeligheidsraster](../.archive/gevoeligheidsraster/spec.md). API, scherm en rapport tonen opgeslagen
waarden. Geen AI. Synchroon in de nieuwe analyse.
Ontwerp volgens [canvas](https://claude.ai/artifact/AsvuQuQctxWdqC2rELB8B7) en
[ui.md](../../../.claude/rules/ui.md); bij verschil met het canvas geldt deze spec.

## Resultaat

1. **Afstand per run.** Per aanwezige post uit `opening` (kas, bruto schuld, aandelen, werkkapitaal, omzet)
   en `ev_posten` (kortlopende beleggingen, minderheidsbelangen) telt de kleinste relatieve wijziging
   tot ±50% in stappen van 0,01 procentpunt die de modelzone wijzigt. Overige invoer blijft vast.
   Zoek per richting met bisectie op die stappen naar de grens van de beginzone; dat neemt aan dat
   de beginzone na een wissel niet terugkeert. Bepaal de zone per stap alleen uit scenario’s, weging
   en A.10, zonder omslag-kₑ en omgekeerde toets.
   Geblokkeerd telt als eindzone. Bewaar afstand, waarde bij omslag, eindzone en richting volgens
   de bedragen. Toon afstand op 0,01 procentpunt. Zonder omslag ‘geen omslag binnen 50%’.
   Vastgelegde nul: toon de rij met afstand ‘niet van toepassing’.
   Onbruikbare beginzone: A.10-status met reden en geen afstanden.
2. **Buffer apart.** Dezelfde afstand voor het bufferpad, in alle scenario’s en jaren tegelijk, als aanname.
3. **Zekerheid.** ‘analistinvoer’ bij reden zonder snapshotverwijzing. Uit snapshot: ‘keuze’ of ‘afgeleid’
   volgens opgeslagen herkomst, anders ‘bevestigd’ vanaf twee bronnen en ‘één bron’ bij één.
4. **Rangorde.** Bronposten alleen op oplopende afstand. Bij gelijke afstand de volgorde uit 1. Posten zonder afstand
   onderaan, in de volgorde uit 1. De eerste met afstand is de eerste broncontrole.
5. **Analyse.** Neutraal blok ‘Eerste broncontrole’ onder de uitkomst:
   - kop ‘`<Post>` ligt het dichtst bij een omslag.’
   - ‘Is `<post>` `<afstand>` hoger|lager, `<waarde dan>` in plaats van `<waarde>`, dan wordt de modelzone `<zone>`.’
   - ‘Waarom deze eerst: de kleinste afstand van alle posten, en de waarde is `<zekerheid>`.’
   - vervang kop en uitleg bij onbruikbare beginzone door A.10-status met reden, anders als geen post
     omslaat door ‘Geen bronpost verandert de modelzone binnen 50%.’
   - ingeklapt ‘Alle posten (n)’, n = aantal getoonde bronposten: post, waarde, zekerheid,
     herkomst, afstand met richting en balk (0–50%), modelzone dan. Buffer apart.
   - één regel: samenhangende posten, zoals kas en schuld in een cashpool, toetst deze controle niet.
6. **Rapport.** Vanaf v9 slotpagina ‘Welke bron eerst?’ met dezelfde omslagzin of melding, tabel en buffer.

## Buiten deze opdracht

De knop ‘Laat <post> controleren’ en het voorstel: [broncontrole-opdracht](../broncontrole-opdracht/spec.md).
Samenhangende posten tegelijk wijzigen. Marge, verkoopmultiple en kₑ: die dekken raster en omslag-kₑ.

## Meetbare acceptatie

- **Rekentest v9.** Vier ongewijzigde Ahold-EV/EBITDA-paden uit [Rasterinvoer](../../../backend/tests/fixtures/ahold-raster-herkomst.md#rasterinvoer) (`907842b6…`, beginzone HOUDEN).
  V8-referentie (±0,02 procentpunt) uit [bisectie](../../../scripts/omslagafstand-v8-proef.py) op die invoer naar de eerste modelzone-omslag per post en buffer
  in beide richtingen tot ±50%. KOPEN bij omzet 2,97% hoger, aandelen 4,44% lager, bruto schuld 8,33% lager of
  werkkapitaal 38,50% hoger. Geblokkeerd bij kas 29,04% lager of buffer 40,93% hoger. Kortlopende beleggingen
  ‘geen omslag binnen 50%’. Minderheidsbelangen ‘niet van toepassing’. KOPEN op getoonde omzetafstand, HOUDEN één stap dichterbij.
  De afstanden kosten hoogstens 10 s.
- **Faalgevallen (1 en 5).** Ahold-P/FCFE, houdgrens uit, geen blokkade: Analyse en PDF tonen
  ‘niet van toepassing’ met ‘Houdgrens uitgeschakeld.’ en de vijf `opening`-posten zonder afstanden,
  buffer apart. Analyse toont ‘Alle posten (5)’. Een unittest met bruikbare beginzone en geen omslag binnen 50%
  geeft in Analysedata en PDF-tekst de melding uit 5.
- **Zekerheid:** reden zonder snapshotverwijzing ‘analistinvoer’, twee bevestigende bronnen ‘bevestigd’,
  één bron ‘één bron’, afgeleide bruto schuld met twee bronnen ‘afgeleid’, opgeslagen keuze ‘keuze’.
- `sh scripts/check.sh` slaagt; frontendtypen uit OpenAPI. `aimm analyse herhaal` geeft 0 verschillen
  op v9 en weigert v8 zoals bij eerdere versies.
- **Ahold-ketenstap `broncontrole`** (map `data-eisen-naar-gevoeligheid`): v9 met omzet als eerste
  broncontrole in API en rapport.

## Beoordeelbare acceptatie

Erwin ziet vóór uitklappen welke post eerst telt, waarom en welke modelzone volgt.

## Beschermde invarianten

- Opgeslagen runs veranderen niet. Raster, omslaggewicht, omslag-kₑ en bestaande uitkomsten blijven gelijk.
- Snapshot en bronbevestigingsregels blijven intact. Geen webrequest in een lees- of analysepad.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `broncontrole`. Op de run-URL leest Erwin Analyse,
klapt ‘Alle posten’ uit en kijkt via **Rapport maken** of ‘Welke bron eerst?’ de slotpagina is.
