# Aanbeveling faalt op tekstregel

**Status:** open
**Doel:** elk aandeel krijgt een advies met Kwaliteit, Kans en Risico, ongeacht provider of model. Nu mislukt de
aanbevelingsopdracht op één tekstveld, zonder te zeggen welk veld of welke regel: Ahold Delhaize (run `0cc1c376`,
8 december 2026, codex gpt-6.1-sol) heeft daardoor geen kwaliteitsoordeel. Apple slaagde met dezelfde code.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes); KISS en YAGNI; permanent, generiek (elk aandeel,
elke provider) en robuust. Bestaande mechanismen: `SCHEMA` (`application/aanbeveling_prompt.py`), `lees_aanbeveling`
(`application/aanbeveling_invoer.py`), `recommend` en `_onderbouwingstekst` (`equity_intelligence/api.py`). Geen
nieuwe herstelbeurt, geen nieuwe status, geen nieuw scherm.
**Vastgelegd:** 8 december 2026, na de onafhankelijke controle van de Ahold-analyse (`/controleer-analyse`,
bevinding H1; besluit Erwin: "Diagnose en bugfixrapport").

## Symptoom

Aanbevelingsopdracht van run `0cc1c376`: status `mislukt`, reden "Gebruik per tekst 1 tot 2.000 tekens zonder
stuurtekens". Het rapport toont Kwaliteit, Kans en Risico als "het advies is mislukt: Gebruik per tekst …".

## Oorzaak

1. **Twee waarheden.** `recommend` (`api.py:353-359`) eist voor `these`, `tegenbewijs` en de vijf teksten per
   dragende aanname 1 tot 2.000 tekens zonder tekens uit categorie `Cc` of `Cs`. Het `SCHEMA` dat het model krijgt,
   geeft die velden alleen `{"type": "string"}`: geen lengte, geen tekenregel. Het model kent de grens niet. De
   onderbouwingsvelden kennen dit probleem niet: daar zijn schema (`maxLength` 300) en regel gelijk.
2. **Witruimte telt als fout.** Een regeleinde of tab valt in `Cc` en weigert de hele opdracht, terwijl het in lopende
   tekst onschuldig is.
3. **Niet te herleiden.** De melding dekt drie regels (lengte, leeg, stuurteken) en noemt geen veld. AIMM bewaart de
   ruwe uitvoer bewust niet (`--ephemeral` in `evidence/adapters/codex.py:190`; geen ruwe uitvoer in de reden,
   `aanbevelingsopdracht.py:96`), dus welk veld en welke regel bij Ahold
   faalde, is niet meer vast te stellen. Zeker is alleen dat het een van de zeven velden uit punt 1 was: de melding
   is letterlijk die van `recommend`, niet die van `_onderbouwingstekst`.

## Gewenst gedrag

1. **Eén tekstregel, één bron.** `equity_intelligence` legt de grenzen vast als constanten naast
   `ONDERBOUWING_MAX_LENGTH` en heeft één tekstcontrole voor `recommend` en `_onderbouwingstekst`. `SCHEMA` neemt
   `minLength` en `maxLength` voor elk tekstveld uit diezelfde constanten, net als de CLI-hulptekst
   (`application/cli.py:147`).
2. **Witruimte normaliseren aan de grens.** `lees_aanbeveling` vervangt in elk tekstveld van de modeluitvoer
   regeleinden, tabs en reeksen witruimte door één spatie en trimt, vóór de controle. Andere stuurtekens blijven
   geweigerd.
3. **Melding noemt veld en regel.** Een weigering op de tekstregel (lengte, leeg, stuurteken) zegt welk veld en
   welke regel, bijvoorbeeld
   `dragende_aannames[1].tegenbewijs: langer dan 2.000 tekens`; zonder de tekst zelf, zodat er geen ruwe uitvoer in
   opslag of rapport komt.
4. **Wat Erwin daarna ziet:** een nieuw advies voor Ahold toont Kwaliteit, Kans en Risico. Mislukt een advies toch,
   dan noemt het rapport het veld en de regel in plaats van de algemene melding.

## Acceptatie

`sh scripts/verify-ahold-keten-live.sh --acceptatie`

- Eenheidstests bij de bestaande aanbevelingstests:
  - normaal geval: een `these` met een regeleinde en een tab wordt vastgelegd, met één spatie op die plekken;
  - faalgeval: een `tegenbewijs` van 2.001 tekens wordt geweigerd met een melding die `tegenbewijs` en de lengteregel
    noemt.
- Ketenproef: de stap `aanbeveling` krijgt de map `aanbeveling-tekstregel` en blijft een vastgelegd advies met
  Kwaliteit, Kans en Risico eisen (Claude). Een nieuwe stap `codexadvies` (keep nee, alleen deze map, zelfde
  afhankelijkheden als `aanbeveling`) stelt hetzelfde advies op met Codex, via het login-volume `aimm-codex` zoals
  `scripts/verify-rapporten-zoeken-nazorg-live.sh`, en eist hetzelfde. Ontbreekt het volume, dan faalt de stap met
  die reden.
- Review: elk tekstveld in `SCHEMA` heeft `minLength` en `maxLength` uit dezelfde constante als de controle;
  `_TEXT` zonder grens bestaat niet meer.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

Erwin opent na de proef het gemelde Ahold-dossier, tab Analyse: Kwaliteit, Kans en Risico hebben tekst met bronnen.

## Beschermde invarianten

- Bestaande aanbevelingen, runs en rapporten veranderen niet.
- Ruwe modeluitvoer komt niet in opslag, logs of rapport.
- Een tekst binnen de regels wordt inhoudelijk niet gewijzigd, behalve witruimte.
- De onderbouwingsgrens van 300 tekens blijft.

## Buiten deze opdracht

- Een herstelbeurt bij een geweigerd veld. Met de grens in het schema en genormaliseerde witruimte is er geen bewijs
  dat zij nodig is; de nieuwe melding laat zien of een model de grens toch overschrijdt.
- Afkappen van te lange tekst: dat verliest onderbouwing zonder dat iemand het ziet.
- Het rapport toont de reden per oordeelveld; één keer tonen is een weergavekeuze, geen fout.

## Reparatie

- Het providerschema gaf de lengtegrens van de vrije adviesvelden niet mee. De opslagcontrole weigerde ook tabs en
  regeleinden en gaf voor verschillende tekstfouten dezelfde melding.
- Het schema, de CLI-hulp en de tekstcontrole gebruiken dezelfde grenzen. De modelinvoer wordt vóór de controle
  genormaliseerd. Een tekstweigering noemt het veld en de overtreden regel zonder de invoertekst. De Ahold-keten
  controleert het vastgelegde advies en de getoonde oordelen voor Claude en Codex op dezelfde analysevariant.
- `test_modelwitruimte_wordt_genormaliseerd_vastgelegd` controleert de opgeslagen these, aanname en onderbouwing.
  `test_modeltekstweigering_noemt_veld_en_regel` controleert de geweigerde aanname bij 2.001 tekens, lege tekst en
  een stuurteken. Ruff, mypy, de importcontrole en de shellsyntax zijn geslaagd. Er zijn lokaal geen tests gedraaid.

- R1-F1. De parser keurde de genormaliseerde auteurswaarde af voordat AIMM die kon vervangen. De dubbele
  tekstcontrole is uit de parser gehaald. De bestaande opslagroute controleert het advies nadat AIMM de auteur
  heeft ingevuld. Bij CLI-invoer controleert die route de aangeleverde auteur.
- `test_modelwitruimte_wordt_genormaliseerd_vastgelegd` geeft één spatie als modelauteur mee en controleert dat
  de door AIMM ingevulde auteur bij het advies wordt opgeslagen. Ruff en mypy zijn geslaagd voor de gewijzigde
  Python-bestanden. Er zijn lokaal geen tests gedraaid.
