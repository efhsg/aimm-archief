# Response Format

## Keuzes

- Voltooi geautoriseerd werk zonder dezelfde toestemming opnieuw te vragen.
- Ontbreekt een noodzakelijk productbesluit, stel één concrete vraag met een aanbeveling.
- Bied na afronding alleen een vervolgstap aan als die betekenisvol is en nog niet
  geautoriseerd. Een vervolgactie begint pas na een keuze in een volgende beurt.

## Gesloten vragen — custom-buttons syntax

Een gesloten vraag (keuze, ja/nee, bevestiging):

1. staat als **laatste regel** van de response, zonder tekst erna;
2. gebruikt slash-syntax voor 2-4 korte opties: `Optie1 / Optie2 / Optie3?`;
3. gebruikt bracket-syntax (`[A] Optie` op aparte regels) bij vijf opties of langere labels;
4. gebruikt het letterlijke `/<command>` als label als een optie een slash command start:
   `/review-changes / Stoppen?`, zonder backticks.

De PromptManager-parser accepteert maximaal vijf opties. Codex gebruikt keuzeregels in de
eindresponse en geen `AskUserQuestion`; Claude volgt zijn actuele tool-/buttonroute.

## Feitelijke terugkoppeling

Begin met de uitkomst, daarna het beslissende bewijs en een eventuele beperking
([execution-evidence.md](execution-evidence.md)).
