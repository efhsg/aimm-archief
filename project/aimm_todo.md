# AIMM — Todo

**Datum:** 12 december 2026

**Doel:** AIMM geeft voor elk EU- en VS-aandeel automatisch een kwaliteits- en prijsoordeel dat
de controle (`/controleer-analyse`) overeind laat.

**Werkwijze:** analyse, controle, de zwaarste bevinding oplossen, opnieuw. Op deze lijst komt
alleen wat een oordeel kan veranderen (een bevinding Hoog of Midden uit een controle, of een stap
die Erwin kiest) en wat geheimen of data beschermt, want dat vindt geen controle. Hooguit zeven open regels, de bovenste eerst; een punt met een trigger hoort hier
niet, want de volgende controle vindt het terug. Afvinken pas als resultaat en controle bewijs
hebben; afgevinkte regels gaan bij de volgende opruiming naar het [archief](aimm_todo_archief.md),
waar ook de lijst tot 12 december staat. Specs op schijf (05, 06, 13 en verder) komen hier pas
als Erwin ze kiest.

**Stand op `main` (12 december):** aimm-dev draait op `d249e44b`
(`artifacts/release-20261211T225614Z.log`). Migratie 0050, catalogusversie 26,
normalisatieversie 7, rekenversie 23, contractversie 3.0.

## Open

- [ ] **Controle ASML (M1): EV/EBITDA op één grondslag.** De twaalf maanden op de peildatum komen uit EODHD-kwartalen, die `_ttm_year_check` alleen naast de EODHD-jaarwaarde legt; bij ASML zijn beide US GAAP, terwijl band en verkoopmultiple op IFRS staan (nu 27,3× in plaats van circa 25,0×; gewogen IRR circa 13,5% in plaats van 11,5%). Oplossing: leg de EODHD-jaarwaarde naast de jaarwaarde volgens de bronvolgorde; wijkt die meer dan 0,5% af, herschaal de twaalf maanden met die verhouding en meld het (multiple op één grondslag, Koller, *Valuation*). [Verslag ASML](../artifacts/controle/ASML-2026-12-11/verslag.md) (lokaal)
- [ ] **Controle ASML (M3): kasconversie en rendement op kapitaal als rekenuitkomst.** De kwaliteitskant heeft geen vrije kasstroom tegenover nettowinst en geen rendement op geïnvesteerd kapitaal, terwijl het snapshot de posten heeft (ASML 2025: vrije kasstroom €11,1 mrd, 109% van de nettowinst). Herhaling van M4 uit de controle van 8 december; ROIC staat ook open in de [beoordeling door een beleggingsexpert](evaluaties/beleggingsexpert.md). [Verslag ASML](../artifacts/controle/ASML-2026-12-11/verslag.md) (lokaal)
- [ ] **Stap 4b — analyse alleen uit het snapshot.** `aanbevelingspassages`, de 300.000-grens en de extra zoekbeurt vervallen; adviesbronnen verwijzen naar snapshotwaarden met citaat. Na 4a. Daarmee vervalt ook het zoekpad van de aanbevelingsopdracht. [B4](evaluaties/documentketen.md#besluiten)
- [ ] **Kwartaalopening zonder werkkapitaalposten.** Na ‘Openingswerkkapitaal volgt de ratio’: laat de eis van vijf posten, de terugval op de jaarbalans en de lezersvraag voor werkkapitaalposten vervallen; kas en schuld volstaan voor een kwartaalopening. Wijzigt welke snapshots op een kwartaal openen. [Rapport run 471](../.ai/bugfix/.archive/opening-werkkapitaal-volgt-ratio/report.md)

## Veiligheid en dataverlies

- [ ] **Geen geheimen in `artifacts/`.** Twee bestanden in `artifacts/` bevatten een sleutelwaarde voor `AIMM_API_KEY` (`.verify-1b.env` en een `.env.example`; telling 12 december); de [beveiligingsregel](../.claude/rules/security.md) sluit dat uit. Laat de env-bestanden van wegwerpprojecten in `verify-lib.sh` een `mktemp`-bestand gebruiken, zoals `--acceptatie` al doet, en ruim de bestaande op. [Verslag](aimm_implementation_report_phase2.md#bugfix-live-proefdata-in-de-acceptatieomgeving-25-november-2026)
- [ ] **Herstel van een oudere dump.** Maak na hostverlies een dump van de direct voorafgaande uitgerolde schemaversie herstelbaar. De bestaande herstelroute eist dezelfde schemaversie. Specreview 293 staat open. [Spec](../.ai/features/.backlog/herstel-oudere-dump/spec.md)
