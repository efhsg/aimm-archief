# Analyse altijd bruikbaar

**Doel** — Elke nieuwe analyse, voor elk aandeel, levert een uitkomst en een rapport. Voorbehouden en tekorten zijn
zichtbaar, maar houden de uitkomst of het rapport niet tegen.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes): geen poorten, de agent bereikt het doel. Haal
weg wat blokkeert; voeg geen controle toe.

**Aanleiding.** Ahold op 2 december: twee eerste analyses geblokkeerd en geen rapport. (1) Elke beslissende lacune
zet koopgrens en modelzone op ‘geblokkeerd’ (`analytics/returns.py:249-254`); de agent noemde acht gewone
voorbehouden. (2) Een buffertekort in één scenario blokkeerde alles, en de agent hoorde dat niet: de opdracht stond
op ‘gereed’. (3) Het rapport weigerde: ‘Voorpagina: tekst te lang voor vast handoff-vak’ (`report/cover.py:99`).
Met dezelfde aannames, de lacunes als toelichting en een passende buffer gaf de analyse VERKOPEN met K(q) € 24,84.

## Resultaat

1. **Voorbehouden blokkeren niet.** Beslissende lacunes staan bij de uitkomst als toelichting; koopgrens, modelzone
   en afgeleide maten rekenen door. De lacunes blijven zichtbaar in Analyse en in het rapport. Dit wijzigt
   [MVP A.10](../../../../project/aimm_mvp.md#a10-persoonlijke-koopgrens-en-beslislogica) en de blokkadecontrole in
   [A.13](../../../../project/aimm_mvp.md#a13-op-te-slaan-uitvoer-en-aansluitcontroles) (besluit Erwin, 2 december 2026:
   geen poorten); werk beide mee bij.
2. **De agent hoort zijn uitkomst.** Is de modelzone van een eerste analyse niet bruikbaar, dan krijgt de agent de
   reden als terugkoppeling in de bestaande gerichte herstelbeurt (spec 23), binnen dezelfde drie beurten. Zijn doel
   is een bruikbare uitkomst, niet alleen een opgeslagen bestand. Lukt het niet, dan blijft de laatste run staan
   zoals nu.
3. **Het rapport komt er altijd.** Tekst die niet in een vast vak past, wordt ingekort; het rapport weigert daar
   niet meer op. Een geblokkeerde maat toont op de voorpagina alleen haar status, zoals Analyse sinds bugfix 06.

## Buiten deze opdracht

Rekenregels, de berekening van buffer en tekort, en de inhoud van de redenen.

## Meetbare acceptatie

- **Eenheidstests.** Een invoer met lacunes geeft een bruikbare koopgrens met de lacunes als redenen. Een eerste
  analyse met geblokkeerde modelzone krijgt één herstelbeurt met die reden.
- `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

Ahold geeft na **Eerste analyse opstellen** een uitkomst met modelzone en een rapport, zonder handwerk.

## Beschermde invarianten

- Opgeslagen runs blijven herhaalbaar, zo nodig via een nieuwe rekenversie; buiten punt 1 blijven de rekenregels gelijk.
- Eerste analyse leest alleen het snapshot.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` zet Ahold klaar via de stap `eersteanalyse`.
Erwin klikt **Eerste analyse opstellen** en daarna **Rapport maken**, en krijgt beide zonder blokkade.
