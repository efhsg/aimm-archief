# Voorbehouden kort en één keer

**Doel** — Elke analyse, voor elk aandeel, heeft voorbehouden die kort zijn, een bron hebben en één keer in run,
Analyse en rapport staan, in plaats van achter elke uitkomst.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes): de kern kopieert minder in plaats van dat er
een controle bijkomt; geen nieuwe weigering; opgeslagen runs blijven leesbaar. Besluit Erwin, 3 december 2026
(optie A). Specreview 293 op de samengestelde spec verwerkt (S-03, S-05, S-06); het openingsdeel staat in
[spec 33](../../33-opening-op-de-peildatum/spec.md). Ontwerp: [design.md](design.md).

**Aanleiding.** De Ahold-run van 3 december 2026 heeft 14 voorbehouden van 300–700 tekens. De kern zet ze in de
redenen van koopgrens en gewogen uitkomst ([returns.py](../../../../backend/src/aimm/analytics/returns.py), `koopgrens`),
zodat ze bij elke broncontrolepost terugkomen; het rapport hangt ze ook aan de uitkering
([rapport_schema.py](../../../../backend/src/aimm/application/rapport_schema.py), `_uitkering`) en p. 5 toonde er twaalf als
‘De volledige toelichting past niet op deze pagina’.

## Resultaat

1. **Vorm.** Een voorbehoud is `{tekst, bron}`; `bron` is een leesbare vindplaats of leeg. De aannamevorm en de prompt
   vragen hooguit 8 voorbehouden met tekst van hooguit 200 tekens. De kern weigert er geen: meer of langere blijven
   bewaard.
2. **Oud.** Een aannamebestand of opgeslagen run met tekstvoorbehouden lost op en leest als items zonder bron;
   `Analyse.beslissende_lacunes` levert altijd items.
3. **Eén keer.** De kern zet voorbehouden niet meer in de redenen van koopgrens, gewogen uitkomst, modelzone of andere
   uitkomsten; ze staan alleen in de opgeloste invoer. Rekenversie 12; herhalen kan alleen op de huidige rekenversie,
   zoals bij spec 30.
4. **Rapport.** P. 5 toont één lijst ‘Voorbehouden’: hooguit 8 items, tekst afgekapt op 200 en bron op 80 tekens met
   ‘…’, en bij meer ‘en {n} meer in Analyse’. Geen ander element hangt voorbehouden aan zijn reden, ook de uitkering niet.
5. **Analyse.** *Onderbouwing → Voorbehouden* toont alle voorbehouden volledig, met bron.
6. **Wat Erwin ziet.** Na **Eerste analyse opstellen** en **Rapport maken**: op p. 5 hooguit acht korte voorbehouden met
   bron, zonder ‘past niet op deze pagina’; geen voorbehouden meer bij broncontroleposten of koopgrens; in Analyse de
   volledige lijst.

## Meetbare acceptatie

- **Kern.** Eén eenheidstest: een run met voorbehouden heeft ze niet in de redenen van koopgrens of modelzone. Eén
  test: een aannamebestand met tekstvoorbehouden lost op tot items zonder bron.
- `sh scripts/check.sh`, `sh scripts/api-types.sh` (zonder verschil) en `sh scripts/verify-invoerbehoud.sh` slagen;
  `scripts/invoerbehoud.mjs` kent de itemvorm.
- Registreer `32-voorbehouden-kort` bij de ketenstap `eersteanalyse`.

## Beoordeelbare acceptatie

De Ahold-run heeft hooguit 8 voorbehouden, elk met tekst van hooguit 200 tekens en een bron. Het rapport toont ze
volledig op p. 5; de broncontrole en de koopgrens noemen geen voorbehoud.

## Beschermde invarianten

- Opgeslagen runs en adviezen blijven bewaard en leesbaar; rekenregels buiten het kopiëren van voorbehouden blijven
  gelijk.
- Een ontbrekend of lang voorbehoud weigert de beurt niet; een waarde van de agent wint.

## Buiten deze opdracht

De opening op de peildatum (spec 33), het snoeien van de prompts en de opmaak van de rest van Analyse (spec 31).

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` zet Ahold klaar via de stap `eersteanalyse`.
Erwin klikt **Eerste analyse opstellen** en daarna **Rapport maken**, en ziet resultaat 6.
