# AIMM — Todo

**Datum:** 15 december 2026

**Doel:** AIMM geeft voor elk EU- en VS-aandeel automatisch een kwaliteits- en prijsoordeel dat
de controle (`/controleer-analyse`) overeind laat.

**Werkwijze:** analyse, controle, de zwaarste bevinding oplossen, opnieuw. Op deze lijst komt
alleen wat een oordeel kan veranderen (een bevinding Hoog of een stap die Erwin
kiest) en wat geheimen of data beschermt, want dat vindt geen controle. Hooguit zeven open regels, de bovenste eerst; een punt met een trigger hoort hier
niet, want de volgende controle vindt het terug. Afvinken pas als resultaat en controle bewijs
hebben; afgevinkte regels gaan bij de volgende opruiming naar het [archief](aimm_todo_archief.md),
waar ook de lijst tot 12 december staat. Specs op schijf (05, 06, 13 en verder) komen hier pas
als Erwin ze kiest.

**Laatste bevestigde release** op 14 december 2026 om 17.50 uur Nederlandse tijd was `c0aa032c`
(`artifacts/release-20261214T164953Z.log`).

## Open

- [ ] **Vijf onafhankelijke stappen.** Na afstemming met lus 559 in volgorde 08 → 09 → 07 → 10 → 14 uitvoeren. [Architectuurreview en proefset](evaluaties/vijf-stappen.md)

- [x] **Beleggingen en leases.** Onbekende SEC-beleggingen blijven open en een aantoonbaar exclusief EODHD-totaal krijgt de leases één keer erbij. [Hertoets van 17 aandelen](aimm_implementation_report.md#beleggingen-en-leases-14-december-2026). Klaar op de branch.

- [x] **Schatting uit bestaande bron.** De gemotiveerde Diageo-overname uit 2025 naar 2026 telt als herkenbare aanname mee; technisch gecontroleerd, review PASS en na opdracht `/merge-deploy` uitgerold (`c0aa032c`). [Rapport](../.ai/bugfix/.archive/schatting-uit-bestaande-bron/report.md)

De [proef van run 550](../.ai/bugfix/.archive/ontbrekende-invoer-als-aanname/report.md) is afgekeurd.
De eerste vijf bevindingen komen uit de review en [acceptatieproef 26779](http://localhost:8503/ai-chat/index?p=36&run=26779); het guidancepunt volgt uit de worktreecontrole van 14 december.

- [ ] **Advies bij afwijking van de modelzone.** Onderzoek waarom Rivian en JPMorgan na de analyse geen rapport kregen. Behoud de bronplicht en toets herstel van het advies.
- [ ] **Herstel van de analyse.** Reproduceer bij Realty Income waarom herstel het afwezige veld `markt` probeerde te verwijderen. Controleer dat een geldige correctie kan doorgaan.
- [ ] **Bron van kortlopende beleggingen.** Corrigeer bij een kwartaalopening het voorbehoud dat een aanname aan het snapshot toeschrijft. Controleer de herkomst in analyse en rapport.
- [x] **Ontbrekende invoer verantwoorden.** De agent geeft per gevraagd tekort een onderbouwde aanname met bron of legt uit waarom de waarde openblijft. Broncontrole technisch gecontroleerd en na opdracht `/merge-deploy` uitgerold op 14 december 2026 (`5480ec93`). [Rapport](../.ai/bugfix/.archive/ontbrekende-invoer-verantwoorden/report.md)
- [x] **Live-proeven verwijderen.** Ketenproef en live-proeven met wortel en al weg; review PASS, triage hersteld en na opdracht `/merge-deploy` uitgerold (`83de2840`). [Verslag](../.ai/features/.archive/live-proeven-verwijderen/implementation/report.md)
- [x] **AI-beurten op afroep en gemeten.** Een release start geen AI-beurt; elke AI-beurt legt tokens en kosten vast. Live in `aimm-dev` (`8240d0a1`); `aimm verbruik` werkt. [Rapport](../.ai/bugfix/.archive/ai-beurten-op-afroep-en-gemeten/report.md)
- [ ] **Documenten als laatste middel.** Alleen zoeken en lezen voor een verplicht gat dat ESEF, SEC en EODHD niet vullen. [Rapport](../.ai/bugfix/.archive/lezen-alleen-bij-gat/report.md)
- [ ] **Leeg ESEF-register.** Controleer voor Siemens of de gebruiker met de overige bronnen verder kan en laat de proef dezelfde keuze volgen.
- [ ] **Actuele, gedateerde guidance.** Onderzoek en herstel hoe oudere guidance blijft meetellen naast een nieuwer bericht zonder vooruitblik; behoud de verslagperiode bij het citaat in het snapshot en de analyse. De controle uit run 462 verdween in run 464; de bewaarde patch van run 461 geeft alleen de periode door. [Bevinding](evaluaties/guidance-actualiteit.md)
