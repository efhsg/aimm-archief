# Evaluatie fase 2 — Functionaliteit en gebruikersbehoeften

Onderdeel 1 van de [evaluatie van fase 2](../../opdrachten/evaluatie-fase-2.md).

**Beoordelaar:** Claude Code (Anthropic, Claude Opus 5.5), 13 november 2026.

**Getoetste versie:** `main` op `1a1c6841392bfa7278e5c16251c7a43c699cb76d`; `git status --short`
leeg bij de start. Afwijking van de opdracht: `origin/main` staat op `12ac8f9`. `1a1c684` loopt
één commit voor, met alleen de opdracht van deze evaluatie en de todo (`*.md`); de code is gelijk
aan `origin/main`. `aimm-dev` draait op `bfa31ff` (tweede doorloop van de
[afsluiting](../../aimm_implementation_report_phase2.md#tweede-doorloop-na-de-importknop)); daarna kwam
alleen Markdown.

**Werkwijze:** documentcontrole van MVP §2–§3, plan van aanpak §5, de afgevinkte fase-2-taken in de
todo met hun verslagen, de afsluiting van fase 2, en de code van de schermen
(`frontend/src/components/`), de HTTP-routes (`application/http.py`) en de CLI
(`application/cli.py`). Geen tests, verify-scripts of browserbezoek aan `aimm-dev`; niets
geschreven buiten dit bestand. Wat alleen op `aimm-dev` te zien is, staat hieronder als onbekend.

## Conclusie

Fase 2 levert wat het plan vraagt: Erwin kan op `aimm-dev` zelf een echt aandeel aanmaken, er
notities en documenten aan hangen, daarin zoeken, bedrijfsdata importeren en die met herkomst
controleren. Vrijwel alles is in de browser te bedienen; alleen kwartaalperioden en het herbouwen
van de zoektekst vragen nog de CLI. Voor dagelijks gebruik ontbreken vooral een zichtbare koers
en een korte weg van import naar kerncijfers. Daarnaast is meer gebouwd dan de behoefte nu vraagt:
een bevestigingsmodel met drie bronnen, ESEF met GLEIF, documenten vanaf een URL en koers-,
dividend- en splitsingsreeksen die nergens zichtbaar of in gebruik zijn.

## Per behoefte

Legenda: **browser** = Erwin kan het zelf op `aimm-dev`; **CLI** = alleen via de CLI;
**nog niet** = niet gebouwd.

| Behoefte (MVP §2, doel fase 2) | Stand | Waar | Wat ontbreekt voor dagelijks gebruik |
|---|---|---|---|
| Aandeel selecteren: onderneming, notering, valuta, aandelenklasse | browser | Aandelenlijst, Nieuw aandeel (EODHD-zoeken of handmatig), Gegevens (naam wijzigen) | Notering toevoegen na aanmaken, verwijderen van een effect, valutaconversie (F1) |
| Dossier met notities | browser | Notities: Tiptap, opmaak, bronverwijzing naar document en pagina, revisieconflict | Geen tekort voor fase 2 |
| Dossier met documenten | browser | Documenten: bestand of URL, brontype, extractie, lezer, verwijderen | Een extractie kan na procesuitval op `bezig` blijven staan (F5) |
| Zoeken | browser, herbouw via CLI | Zoekveld in Notities en in Documenten, per dossier; `aimm notities herbouw` | Zoeken over alle dossiers (F6) |
| Lokale bedrijfsdata met herkomst | browser | Bedrijfsdata: knop per dataset en "Alle bedrijfsdata importeren"; Bevestiging toont waarde, bron en vindplaats | Koersen, dividenden en splitsingen zijn geïmporteerd maar nergens te zien (F1) |
| Bevestiging, waarneming en keuze | browser, kwartalen via CLI | Bevestiging: boekjaar vastleggen uit ESEF, waarneming met document en pagina, keuze en intrekken | Kwartaalperioden alleen via `aimm kalender vastleggen --soort kwartaal` (F4) |
| Snapshot met volledigheid | browser | Snapshots: maken met peildatum, lijst en detail; Overzicht toont kerncijfers uit het laatste snapshot | Kerncijfers pas na kalender, bevestiging en snapshot; of Ahold op `aimm-dev` er een heeft is onbekend (F2) |
| Back-up | browser | Beheer: back-up maken, lijst, herstellen; dagelijks automatisch | Herstel alleen bij gelijke schemaversie. Zie F3 voor de afhandeling van de versie-informatie en de kopie buiten de host. |

Buiten fase 2 en dus terecht nog niet gebouwd: waardeanalyse, volledige analyse, aannames,
beslissing, herbeoordeling, forecast, rapport en chat (MVP §2, fasen 3–6).

## Bevindingen

### F1 — Koers en reeksen zijn geïmporteerd maar niet zichtbaar

- **Vindplaats:** `company-data.tsx` toont per dataset alleen ophaaltijd, uitkomst en aantal
  feiten. De route `GET /securities/{id}/listings/{listing_id}/company-data/{dataset}`
  (`application/http.py`, regel 1459) levert de inhoud, maar geen scherm gebruikt haar. Het
  overzicht (`dossier-overview.tsx`, `FIGURES`) toont vijf jaarbegrippen, geen koers. Todo
  regel 114: "De inhoud van reeksen (koersen, dividenden) als invoer voor de controle blijft open."
- **Wat er is:** op `aimm-dev` staan bij Ahold 1280 koersfeiten, 20 dividenden en 15 splitsingen.
- **Gevolg voor Erwin:** de centrale vraag van het MVP gaat over "deze koers". Het dossier toont
  geen laatste slotkoers met peildatum. Erwin moet de koers dus elders opzoeken.
- **Voorstel:** todo-regel. Toon in het overzicht de laatste slotkoers met peildatum en
  actualiteit uit de lokale `eod`-data, zonder leveranciersaanroep. Niet vóór opdracht 5; wel
  vóór of in opdracht 8, waar Ahold met opgeslagen invoer wordt doorgerekend.

### F2 — Van import naar kerncijfers zijn vier handelingen nodig

- **Vindplaats:** `dossier-overview.tsx` (`KeyFigures`, "Nog geen snapshot"),
  `fiscal-calendar.tsx`, `security-confirmation.tsx`, `security-snapshots.tsx`.
- **Wat er is:** na de import moet Erwin eerst per ESEF-jaar een boekjaarlabel bevestigen, dan
  in Bevestiging de verschillen afhandelen en daarna een snapshot maken. Pas dan toont het
  overzicht kerncijfers. De tweede doorloop legt de import vast, maar niet of Ahold een
  kalender, keuzes of een snapshot heeft; de EVI-gegevenscontrole van 12 november vond nog geen
  kalenderregels. Dat is voor `aimm-dev` dus onbekend.
- **Gevolg voor Erwin:** een dossier met 2413 waarnemingen kan toch een leeg overzicht tonen. De
  stappen zijn wel uitgelegd ("Te doen", links naar het juiste onderdeel), maar het boekjaarlabel
  moet hij zelf typen, terwijl ESEF het jaar al kent.
- **Voorstel:** besluit. Erwin doorloopt bij Ahold op `aimm-dev` eenmaal kalender, bevestiging en
  snapshot en noteert waar hij vastloopt. Daarna eventueel een kleine opdracht: het boekjaarlabel
  vooraf invullen uit de ESEF-periode. Vóór opdracht 5 alleen de doorloop zelf, omdat
  opdracht 8 een snapshot van Ahold nodig heeft.

### F3 — Herstel van een back-up werkt alleen binnen één schemaversie

- **Vindplaats:** [techstack → Back-up](../../aimm_techstack.md#back-up--vastgesteld): een back-up
  met een andere Alembic-versie wordt geweigerd. `backups-view.tsx` toont geen schemaversie per
  bestand. Alle back-ups staan in `/srv/aimm-backups` op dezelfde host.
- **Wat er is:** in fase 2 kwamen zestien migraties (`0003` tot en met `0018`). Na elke release met een migratie zijn alle eerdere
  back-ups via het menu niet meer te herstellen; dat blijkt pas bij de poging.
- **Gevolg voor Erwin:** nu de echte Ahold-data en notities er staan, is herstel naar een stand
  van vóór de laatste deploy alleen met de hand mogelijk. Bij schijfverlies van de host zijn
  database en back-ups samen weg.
- **Voorstel:** besluit, daarna eventueel een todo-regel. (a) Toon in het back-upscherm per
  bestand of het herstelbaar is. (b) Kies of een kopie buiten de host nodig is en hoe (handmatig
  of met een vaste map). Niet vóór opdracht 5; wel vóór de eerste analyses in fase 3 blijvende
  waarde krijgen.
- **Afhandeling:** Beheer toont per dump de passendheid bij de actuele databaseversie.
  Bij start en na een versieovergang maakt de dienst zo nodig een passende dump.
  [Techstack → Back-up](../../aimm_techstack.md#back-up--vastgesteld) legt de bewaarregel
  per soort vast. De [README](../../../README.md#kopie-buiten-de-host) beschrijft de
  uurlijkse Drive-spiegel en herstel op een vervangende host.

### F4 — Kwartaalperioden alleen via de CLI

- **Vindplaats:** `fiscal-calendar.tsx` bevestigt alleen ESEF-jaarperioden; kwartalen via
  `aimm kalender vastleggen --soort kwartaal` (`application/cli.py`, regel 126).
- **Gevolg voor Erwin:** EODHD-kwartaalcijfers zijn in Bevestiging niet te koppelen zonder CLI.
  Voor fase 3 is dat geen tekort: de rekenmethode werkt met jaren (MVP bijlage A.4).
- **Voorstel:** geen actie nu. Neem het op in de opdracht die als eerste kwartalen nodig heeft
  (vermoedelijk opdracht 13, SEC-XBRL voor Micron).

### F5 — Zoeken werkt per dossier en per soort

- **Vindplaats:** `GET /securities/{id}/notes/search?q=` en `GET /securities/{id}/passages?q=`
  (`application/http.py`, regels 2096 en 1870); twee zoekvelden in het dossier.
- **Gevolg voor Erwin:** met twee aandelen geen probleem. Bij meer dossiers kan hij niet vragen
  "waar schreef ik over leaseverplichtingen" over alle aandelen heen.
- **Voorstel:** geen actie nu; nice-to-have in de todo, met als trigger het vijfde dossier.

### F6 — Kleine tekorten bij de aandeelidentiteit

- **Vindplaats:** `security-create.tsx` (noteringen alleen bij aanmaken), `PATCH /securities/{id}`
  wijzigt alleen de naam (`RenameSecurityRequest`); geen route om een effect te verwijderen. De
  acceptatie van run 126 was ONVOLLEDIG door een ontbrekende notering op Euronext Brussel.
- **Gevolg voor Erwin:** een vergeten notering of een fout aangemaakt aandeel blijft staan. Met
  twee echte aandelen is dat nu zeldzaam. Valutaconversie (MVP §2, "expliciete conversie indien
  nodig") ontbreekt; Micron noteert in USD, Ahold rapporteert in EUR.
- **Voorstel:** todo-regel voor "notering toevoegen", met als trigger het eerste aandeel dat er
  een mist. Valutaconversie hoort bij de rekenkern (opdracht 6–8); geen eigen opdracht.

### F7 — Open punten die het dagelijks gebruik raken

- Extractie draait in het API-proces; na een herstart kan een document op `bezig` blijven staan
  (todo, opdracht 11). Gevolg: Erwin moet de extractie met de hand opnieuw starten.
- Spreker per transcriptpassage ontbreekt (todo, nice-to-have). Gevolg pas in fase 5.
- Notities zoeken herbouwen alleen via `aimm notities herbouw`; alleen nodig na een
  extractorwijziging. Geen gevolg voor dagelijks gebruik.
- **Voorstel:** geen nieuwe regel; de bestaande todo-regels dekken dit.

## Gebouwd zonder directe behoefte uit MVP of plan

Deze onderdelen zijn niet fout, maar gaan verder dan MVP §2 of de criteria F2.1–F2.9 vroegen. Ze
kosten onderhoud (zie `code.md`) en verklaren een deel van de omvang van fase 2.

| Onderdeel | Aanleiding | Oordeel |
|---|---|---|
| Koersen (5 jaar), dividenden en splitsingen importeren | F2.6-opdracht | Niet zichtbaar en nog niet gebruikt. Het MVP zegt "voeg datasets alleen toe wanneer de analyse ze nodig heeft". Pas nuttig met F1 of in fase 3 |
| Document toevoegen vanaf een URL (`WebSource`, `html_passages`, adresbeveiliging) | Eigen spec, run 114, acht reviewrondes | Niet gevraagd in F2.8 (tekst-PDF en aangeleverde tekst). Wel bruikbaar voor persberichten; houden, niet uitbreiden |
| Bevestiging met twee onafhankelijke bronnen en een boekjaarkalender | Besluit 8 en 9 van 11 november | Gaat verder dan F2.9 ("aanvullen, corrigeren, kiezen"). Waardevol tegen stille rekenfouten, maar het is de reden voor F2 hierboven |
| ESEF als leidende bron, met GLEIF-identiteit | Besluit 9, strategische intake | Niet in het plan van fase 2; levert wel de betrouwbaarste jaarcijfers. Houden |
| Dossieroverzicht met tegels en "Te doen" | UI-spec, run 122 | Geen MVP-eis, wel de weg voor Erwin door het dossier. Houden |
| Releasecontract, lus, acceptatieomgeving en tientallen verify-scripts | Ontwikkelproces | Geen gebruikersbehoefte. Beoordeling hoort bij `code.md` |

**Voorstel:** besluit. Leg voor fase 3 vast dat een nieuwe dataset of bron alleen komt als een
berekening in de methodeset hem nodig heeft. Dat past bij opdracht 5, die de gegevenslijst
bevestigt tegen de methode.

## Vijf voorstellen, in volgorde

1. **Besluit, vóór opdracht 5:** Erwin doorloopt bij Ahold op `aimm-dev` kalender, bevestiging en
   snapshot en meldt waar hij vastloopt (F2).
2. **Todo-regel, vóór opdracht 8:** laatste slotkoers met peildatum in het dossieroverzicht (F1).
3. **Afgehandeld in de back-uptaak:** passendheid per back-up tonen en de bestaande
   Drive-spiegel vastleggen (F3).
4. **Besluit bij opdracht 5:** geen nieuwe dataset of bron zonder berekening die hem nodig heeft
   (gebouwd zonder behoefte).
5. **Todo-regels met trigger:** notering toevoegen (F6), zoeken over dossiers (F5); kwartalen in de
   browser bij de eerste opdracht die ze nodig heeft (F4).
