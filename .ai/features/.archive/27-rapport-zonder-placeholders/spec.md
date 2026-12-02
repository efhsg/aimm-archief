# Rapport zonder placeholders

**Doel** — Het rapport van elke run, voor elk aandeel, toont de belegger alleen leesbare inhoud. Ontbreekt een
onderdeel, dan staat er één gewone zin met de reden: geen ‘[ontbreekt: …]’, geen groot leeg vlak en geen zin die
halverwege afbreekt.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en [ui.md](../../../../.claude/rules/ui.md). Het
rapport blijft er altijd komen (spec 24); niets nieuws blokkeert.

**Aanleiding.** Rapport van Ahold-run `74e843ff` (2 december 2026): ‘[ontbreekt: kwaliteitsoordeel]’ als paginatitel
(p. 4), ‘[ontbreekt: maatstaf]’ in grote lege vakken (p. 1–3), ‘[ontbreekt: kans]’ en ‘[ontbreekt: risico]’ (p. 1, 5),
acht voorbehouden die midden in de zin eindigen op ‘…’ terwijl p. 5 half leeg is, en een overlappende kolomkop
‘Modelzone dan’ (p. 6). De tekst komt uit `ontbreekt()` (`application/rapport_schema.py:72`, 44 aanroepen) en
`report/audit.py`; het afkappen uit `report/canvas.py:129`.

## Resultaat

1. **Gewone taal.** Een ontbrekende waarde of oordeel toont een korte zin in de vorm ‘Nog geen kwaliteitsoordeel:
   de aanbeveling is niet opgesteld.’. Een titel of tegel toont nooit een lacune, maar haar neutrale naam (p. 4:
   ‘Het bedrijf’).
2. **Geen leeg vlak.** Een vak zonder inhoud toont alleen die zin en houdt geen vaste hoogte vast; de pagina
   gebruikt de ruimte voor de rest, zoals [design.md](design.md) beschrijft.
3. **Hele zinnen.** Voorbehouden en redenen lopen door zolang de pagina ruimte heeft. Inkorten gebeurt alleen bij
   een vol vak, en dan op een zinsgrens.
4. **Kolomkoppen passen.** Geen kop overlapt een regel (p. 6).
5. **Wat Erwin ziet.** **Rapport maken** op een bestaande run, ook `74e843ff`, geeft hetzelfde rapport zonder
   ‘[ontbreekt’, zonder lege vlakken en met volledige voorbehouden. Analyse blijft gelijk.

## Meetbare acceptatie

- Bestaande rapporttests aangepast aan de nieuwe tekst; geen nieuwe teksttests.
- `sh scripts/check.sh` slaagt.
- Registreer `27-rapport-zonder-placeholders` bij de bestaande rapportstap `tekstruimte`.

## Beoordeelbare acceptatie

Een belegger leest elke pagina zonder intern jargon of lege ruimte en ziet per ontbrekend onderdeel waarom.

## Beschermde invarianten

- Het rapport komt er altijd; cijfers, bronnen en F/M/O-labels veranderen niet.
- Rapportgeneratie behoudt de bestaande lokale bronselectie voor de run, het aandeel, het gekoppelde snapshot,
  de aanbeveling, citaten, documenten, boekjaren en het koersbereik. Ze doet geen webrequest.

## Buiten deze opdracht

Het vullen van de ontbrekende onderdelen (specs 25 en 26) en een nieuwe pagina-indeling.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` zet via `tekstruimte` een opgeslagen Ahold-proefrun met vaste invoer klaar.
De run heeft geen aanbeveling of verkoopmaatstaf, mist de historische kasbasis en bevat acht lange voorbehouden
zoals bij `74e843ff`. Er loopt geen aanbevelingsopdracht voor deze run.
Erwin opent de runlink uit `artifacts/acceptatie/verify-ahold-keten-live.log` en kiest **Rapport maken**.
Hij ziet op p. 1–3 hoe de inhoud onder lege vakken opschuift, op p. 4 ‘Het bedrijf’ en de ingekorte kasbrugkaart,
op p. 5 de voorbehouden op hele zinnen en op p. 6 de kolomkop ‘Modelzone dan’ binnen de kolom.
