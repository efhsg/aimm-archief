# Bouwverslag — Resultaat 4: eigen gebeurtenisafweging per onderbouwing

## Gecontroleerde uitgangssituatie van proef #5101

Deze stap las de huidige proefdata van de gebonden worktree (`pm36-wt311-d7eade`):
run `9bd6bcd1-de5c-413e-af89-f459247d2fe0`, opgeslagen op 3 december 2026 om
05:12:45 UTC. De drie opgeslagen onderbouwingen zijn gelezen via Runtime en de publieke
dossier-ingangen. Vervolgens is het bestaande rapport vanuit diezelfde opgeslagen gegevens
opgebouwd en met `pdftotext -layout` als tekst gelezen, zonder een nieuwe analyse of
adviesbeurt te starten.

| Veld | Opgeslagen inhoud | Gevonden rapporttekst |
|---|---|---|
| Kwaliteitsoordeel | Onverklaard verschil tussen modelkasbrug EUR 1,90 miljard en realisatie EUR 2,22 miljard; zwakke analyse | Zichtbaar op p. 5, maar geen gebeurtenisafweging tegenover F |
| Kans | IRR 7,2%, houdgrens 5%, q 10%, k_e 8,1% en kasrendement J1 6,0% | Zichtbaar op p. 3 en 5, maar geen gebeurtenisafweging tegenover F |
| Risico | Cyberincident EUR 75–100 miljoen tegenover EUR 2,6 miljard FCF 2025, plus Tesco-overname | Zichtbaar op p. 3 en 5, maar maatstaf bedrijfsresultaatimpact onvoldoende onderscheiden van kasstroom |

Alle drie teksten zijn dus aanwezig in de gelezen pagina 5; het tekort voor resultaat 4
zit hier in de eigen economische afweging per veld. Dit is geen bewijs dat alle overige
rapportteksten passen: een voorbehoud heeft daar wel een plaatsgebrekmelding.

De meegeleverde passages uit document `39c8996e-73d4-4d89-b064-432455e56d51`,
posities 2, 9 en 30, beschrijven EUR 75–100 miljoen verwachte impact op het onderliggende
en IFRS-bedrijfsresultaat in Q4. Zij beschrijven geen gelijk kasstroomverlies.
De snapshothistorie van de run geeft EUR 2.600.000.000 vrije kasstroom over 2025.
Het omslaggewicht ontbreekt: status `geblokkeerd`, met onder meer buffertekorten als redenen.
Het zichtbare rendement en de uitleg over dit ontbrekende omslaggewicht staan al in het advies.

Leesuitvoering, telkens `docker compose exec -T api python -`, exitstatus **0**.
Bewijs onder `artifacts/29-advies-als-beoordeling/resultaat4/`:
`opgeslagen-advies.json`, `rapport-p3-p5-voor-herstel.txt` en `bronpassages.txt`.
Er zijn geen opgeslagen runs of adviezen gewijzigd.

## Herstel per vereiste

Alleen de instructietekst van de bestaande adviesvraag is gewijzigd:

- **Resultaat 4, alle drie velden:** kwaliteit, kans en risico moeten elk zelf een relevante
  gebeurtenis afwegen tegenover de gerealiseerde jaarlijkse vrije kasstroom uit F, met
  boekjaar, valuta, beschikbaar passagebedrag en passende bron.
- **Kwaliteit:** de eigen betekenis is structurele kasgeneratie en weerbaarheid; alleen de
  kasbrug bespreken is onvoldoende. Analysezwakte kan aanvullend worden benoemd.
- **Kans:** de eigen betekenis is ruimte voor herstel, verbetering of uitkeringen op die
  kasstroomschaal; alleen rendementen of q noemen is onvoldoende. Herstel mag niet zonder
  onderbouwing worden voorgesteld.
- **Risico:** de eigen betekenis is de zwaarte en tijdelijke of structurele aard van de
  blootstelling tegenover de jaarlijkse kasstroom.
- **Resultaat 1 en 4, begrippen:** de passage bepaalt de maatstaf. Bedrijfsresultaatimpact
  is geen kasuitstroom of berekende daling van vrije kasstroom. De vergelijking met F is
  een schaalvergelijking. Een overnameprijs wordt evenmin een jaarlijkse last.
- **Ontbrekende gegevens en gewichtstoets:** ontbrekende gebeurtenis, bedrag of F-gegeven
  moet het betreffende veld zelf melden. Bij ontbrekend omslaggewicht moet het advies de
  opgeslagen status en redenen uitleggen en toch de gewichtsredenen kritisch beoordelen,
  zonder een omslag te verzinnen.

De instructies voor zichtbaar rendement, afzonderlijk feitenblok F, het onderscheid
kasbrugrealisatie/prognose, korte zelfstandige zinnen en passende bronnen zijn behouden.
Er is geen Ahold-bedrag in de productprompt gezet. Schema, validatie, rapportindeling, UI,
rekenregels, runopslag en de eerste-analysebeurt zijn niet gewijzigd.

## Dekking en uitgevoerde controles

De bestaande `test_adviesbeurt_toetst_opgeslagen_run_met_model_en_jaarfeiten` bewaakt al
de afzonderlijke doorgifte van kasbrug, F, rendement, gewichtsredenen en gebeurtenispassage;
`test_adviesbeurt_gaat_door_met_ontbrekende_beoordelingsinvoer` bewaakt ontbrekende invoer.
Deze tests zijn behouden. Zij bewijzen de interpretatie van de nieuwe instructie door een
echte schrijver niet. Voor deze tekstwijziging zijn geen tests op letterlijke tekst toegevoegd.

Vanuit `backend/`, alle exitstatus **0**, logs onder
`artifacts/29-advies-als-beoordeling/resultaat4/`:

| Commando | Log |
|---|---|
| `uv run --locked ruff check src/aimm/application/aanbeveling_prompt.py` | `ruff-check.log` |
| `uv run --locked ruff format --check src/aimm/application/aanbeveling_prompt.py` | `ruff-format.log` |
| `uv run --locked mypy src/aimm/application/aanbeveling_prompt.py` | `mypy.log` |

Tests en `sh scripts/check.sh` zijn conform de bouwopdracht niet gestart. Er is geen nieuwe
Ahold-proef op deze herstelversie uitgevoerd; de nieuwe opgeslagen onderbouwingen en hun
rendering blijven daarmee onbekend.

## Te beoordelen in de Ahold-herproef

Lees eerst de drie opgeslagen onderbouwingen, vervolgens hun tekst op p. 3 (kans en risico)
en p. 5 (alle drie). Elk veld moet een eigen korte economische duiding bevatten, met een
relevante gebeurtenis tegenover de gerealiseerde jaarlijkse F-kasstroom. Controleer bron,
boekjaar en valuta en dat EUR 75–100 miljoen bedrijfsresultaatimpact bij een vergelijking
met EUR 2,6 miljard FCF over 2025 geen bewezen kasstroomverlies wordt. De schaalverhouding
is ongeveer 2,9–3,8%; deze verhouding alleen vormt nog geen eigen oordeel voor elk veld.

Controleer tevens het zichtbare rendement en, als omslaggewicht ontbreekt, de reden daarvan
plus de kritische gewichtstoets. De [veldpadbevinding](veldpadbevinding.md) staat afzonderlijk;
leg een volgende fouttekst vast vóór Opnieuw opstellen en beoordeel het advies van de
geslaagde poging. Deze stap heeft de eerste-analysefout niet hersteld.

**Afzonderlijke rapportvalutabevinding R4-F1, te vermelden bij het proefaanbod:** de bestaande
rapportkasbrug kan bij een USD-slotkoers een EUR-realisatie als USD tonen. Deze rapportcode
is volgens opdracht ongewijzigd; de bevinding blijft afzonderlijk open.

## Bestanden

Gewijzigd: `backend/src/aimm/application/aanbeveling_prompt.py`,
`project/aimm_todo.md`, dit verslag en `implementation/veldpadbevinding.md` in deze featuremap.
De spec is niet gewijzigd; SHA-256:
`bf24564e8d966cb44a822054b61e2b082393b7aa8872db57aab16b7aca71bfdd`.
