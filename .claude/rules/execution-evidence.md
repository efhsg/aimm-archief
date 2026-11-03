# Uitvoeringsbewijs

Afgeleid van PromptManager `.claude/rules/execution-evidence.md` (`a5301a57`).
Weggelaten: run-, routerings- en modeldiagnose van PromptManager zelf.

Deze regel geldt bij uitspraken over controles, tests, builds, containers en
Git-acties.

## Eerst verifiëren

- Claim alleen wat je hebt waargenomen: commando, exitstatus en relevante output.
  Een geschreven test, workflow of commando is geen geslaagde uitvoering.
- Geef eerst de conclusie, daarna het beslissende bewijs met commando en logpad
  (`artifacts/`). Noem ontbrekende gegevens als onbekend; afwezig bewijs is geen
  bewijs van afwezigheid.
- Resultaten van Erwin tellen als bewijs wanneer versie, commando en uitkomst zijn
  vastgelegd.

## Correcties en actuele toestand

- Als de gebruiker een feitelijke conclusie betwist, controleer de bron opnieuw
  voordat je de eerdere conclusie verdedigt of een tweede reparatie voorstelt.
- Benoem kort welke uitspraak onjuist was en welk bewijs die corrigeert. Voer een
  al gevraagde reparatie door binnen de bestaande scope.
- Lees vóór uitspraken als gestaged, gecommit of gepusht de actuele Git-toestand.
  Controleer voor push ook het remote resultaat; een lokale commit bewijst geen push.
  Meld gestaged, gecommit en gepusht als afzonderlijk gecontroleerde toestanden.
