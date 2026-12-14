# AIMM — Todo

**Datum:** 14 december 2026

**Doel:** AIMM geeft voor elk EU- en VS-aandeel automatisch een kwaliteits- en prijsoordeel dat
de controle (`/controleer-analyse`) overeind laat.

**Werkwijze:** analyse, controle, de zwaarste bevinding oplossen, opnieuw. Op deze lijst komt
alleen wat een oordeel kan veranderen (een bevinding Hoog of een stap die Erwin
kiest) en wat geheimen of data beschermt, want dat vindt geen controle. Hooguit zeven open regels, de bovenste eerst; een punt met een trigger hoort hier
niet, want de volgende controle vindt het terug. Afvinken pas als resultaat en controle bewijs
hebben; afgevinkte regels gaan bij de volgende opruiming naar het [archief](aimm_todo_archief.md),
waar ook de lijst tot 12 december staat. Specs op schijf (05, 06, 13 en verder) komen hier pas
als Erwin ze kiest.

**Laatste bevestigde release** op 14 december 2026 om 13.48 uur Nederlandse tijd was `dc3b5c0b`
(`artifacts/release-20261214T124717Z.log`).

## Open

De [ketenproef van run 550](../.ai/bugfix/.archive/ontbrekende-invoer-als-aanname/report.md) is afgekeurd.
Onderstaande bevindingen komen uit de review en [acceptatieproef 26779](http://localhost:8503/ai-chat/index?p=36&run=26779).

- [ ] **Advies bij afwijking van de modelzone.** Onderzoek waarom Rivian en JPMorgan na de analyse geen rapport kregen. Behoud de bronplicht en toets herstel van het advies.
- [ ] **Herstel van de analyse.** Reproduceer bij Realty Income waarom herstel het afwezige veld `markt` probeerde te verwijderen. Controleer dat een geldige correctie kan doorgaan.
- [ ] **Bron van kortlopende beleggingen.** Corrigeer bij een kwartaalopening het voorbehoud dat een aanname aan het snapshot toeschrijft. Controleer de herkomst in analyse en rapport.
- [ ] **Aanvullingen in de praktijk.** Alle zeven opgeslagen analyses hadden lege aanvullingen. Controleer welke gegevens ontbraken, welke de agent kreeg voorgelegd en of de stukken een schatting toelieten.
- [ ] **Leeg ESEF-register.** Controleer voor Siemens of de gebruiker met de overige bronnen verder kan en laat de proef dezelfde keuze volgen.
