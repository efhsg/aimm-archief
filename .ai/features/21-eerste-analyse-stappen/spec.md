# Eerste analyse in stappen

**Doel** — Terwijl **Eerste analyse opstellen** loopt, ziet Erwin in Analyse welke stap loopt en welke klaar is,
zoals bij Inrichten; mislukt het, dan ziet hij de reden en één knop. Nu toont de kaart een uitgeschakelde knop
"Analyse opstellen…" en een klein label "bezig", zonder fase.

**Vereiste kwaliteit** — [ui.md](../../../.claude/rules/ui.md). Hergebruik de stappen van Inrichten
(`SetupSteps` in `frontend/src/components/dossier-setup.tsx`, klassen `.setup-steps` en `.step`) en `Badge`,
`Empty`, `StatusLine` en `formatDateTime`. Geen nieuwe API-velden, kleuren of lettergroottes.

## Resultaat

1. **Fase in de opdracht.** Een lopende eerste analyse noemt haar fase in het bestaande veld `reden`:
   "Marktgegevens aanvullen" vanaf de start (`eerste_analyse.start`), "Analyse opstellen" zodra de analysebeurt
   begint, ook als er niets aan te vullen viel. Bij `gereed` en `mislukt` blijft `reden` zoals nu.
2. **Eén stappencomponent.** De stappenlijst van Inrichten gaat naar `ui.tsx` als gedeelde component;
   Inrichten blijft er hetzelfde uitzien en werkt hetzelfde.
3. **Bezig.** De kaart (`security-analyses.tsx`, eerste analyse) toont kop "Eerste analyse wordt opgesteld" en
   twee stappen: 1 Marktgegevens aanvullen, 2 Analyse opstellen. Bij `reden` "Marktgegevens aanvullen" is stap 1
   `nu`; bij "Analyse opstellen" is stap 1 `klaar` en stap 2 `nu`; een andere of lege `reden` (oude opdracht) toont
   beide stappen zonder badge. Daaronder één statusregel (`StatusLine`, `role="status"`): "{reden} · poging
   gestart {tijdstip}. Je kunt deze pagina verlaten; de analyse verschijnt hier vanzelf." Geen knop.
   `scripts/invoerbehoud.mjs` vindt daarin "Marktgegevens aanvullen", zoals nu.
4. **Mislukt.** Kop "Eerste analyse mislukt", de reden als `alert` op kaartniveau, de primaire knop **Opnieuw
   opstellen** en "Poging gestart {tijdstip}". Geen stappen.
5. **Nog niet gestart.** Het bestaande lege blok (`Empty`): kop "Nog geen analyse", één zin met de peildatum
   van het nieuwste snapshot en de knop **Eerste analyse opstellen**; zonder snapshot de bestaande verwijzing
   naar Snapshots.
6. **Gereed.** Zoals nu: de run opent en de kaart verdwijnt.

## Buiten deze opdracht

Een tijdsduur, een eindtijd, een reden per begrip of per stap bij mislukken, en verdere API-wijzigingen.

## Meetbare acceptatie

- **Eenheidstest.** Een eerste analyse zonder ontbrekende marktbegrippen bewaart tijdens de analysebeurt `reden`
  "Analyse opstellen"; een direct gestarte opdracht heeft `reden` "Marktgegevens aanvullen".
- `sh scripts/check.sh` slaagt. Frontendtypen uit OpenAPI.
- **Ahold-ketenstap `eerstestappen`** (map `21-eerste-analyse-stappen`, alleen na de basis): zoals `eersteanalyse`,
  maar zonder `marktbegrippen`; geeft de acceptatie-API de AI-login terug en zet Ahold klaar met een snapshot
  zonder marktwaarden en zonder analyse.

## Beoordeelbare acceptatie

Op 375 en 1280 px, licht en donker, zijn bezig (beide fasen), mislukt en nog niet gestart te onderscheiden en
lijkt Analyse op de stappen van Inrichten. Inrichten ziet er hetzelfde uit als vóór de wijziging.

## Beschermde invarianten

- Start, herstel en opnieuw opstellen van de eerste analyse werken zoals nu; `gereed`- en `mislukt`-redenen blijven gelijk.
- Bestaande teksten die tests of scripts gebruiken, blijven letterlijk.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `eerstestappen` met zijn afhankelijkheden.
Erwin opent in de acceptatieomgeving Analyse van Ahold, klikt **Eerste analyse opstellen** en ziet stap 1,
daarna stap 2 en tot slot de run.
