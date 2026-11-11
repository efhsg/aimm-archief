# F2.7 — Jaarverslagaansluiting Ahold: brononderzoek

**Uitvoering:** 7 november 2026. **Status:** vier groepen voor 2025/2024 onderzocht.
Na het leasebesluit van 7 november hebben alle vier groepen een inhoudelijk
onderbouwde bronroute; voor leases is dat de betaling inclusief rente. Dat is geen
algemene vrijgave van leveranciersvelden. Het PDF-bronpakket en de visuele controle
zijn op 7 november afgerond. Erwin heeft op 7 november beide eigenaarcontroles
akkoord bevonden; de jaarverslagvoorwaarde is daarmee vervuld voor 2025/2024.
Open: volledige F2.7-acceptatie. De afzonderlijke leasehoofdsom (V*) blijft onopgelost.

De inhoudelijke eigenaar is de
[canonical-validatie](../../../../../project/aimm_canonical_validatie.md#jaarverslagaansluiting-7-november-2026).
De [specificatie](../spec.md) is gevolgd. Geen financiële
normalisatie, cataloguscode, database of andere productcode gewijzigd.

## Bronversies en bewaard bewijs

Bronpakket: `artifacts/f2-7-jaarverslagaansluiting/`, in de bestaande repositorymap,
buiten Git. Geen afzonderlijke tijdelijke worktree of wegwerpcontainer gebruikt.
De bestanden blijven daar beschikbaar voor Erwins inhoudelijke beoordeling;
externe back-up of andere duurzame kopie is in deze run niet aangetoond.

- [Bronregister](../../../../../artifacts/f2-7-jaarverslagaansluiting/source-register.md): officiële URL's, titels, publicatiedata, fysieke/gedrukte pagina's, beschikbaarheid en lacunes.
- [Leveranciersmanifest](../../../../../artifacts/f2-7-jaarverslagaansluiting/sources/manifest.json): bytehashes van de hergebruikte antwoorden en metadata.
- [Numerieke tabel](../../../../../artifacts/f2-7-jaarverslagaansluiting/reconciliation.md) en [JSON-bewijsregels](../../../../../artifacts/f2-7-jaarverslagaansluiting/reconciliation.json): 26 vergelijkingen (24 bij de eerste uitvoering, plus de leasebetalingen per jaar), volledige ruwe JSON-paden en waarden, documentcomponenten, Decimal-uitkomsten en verschillen.
- [Bestandshashes](../../../../../artifacts/f2-7-jaarverslagaansluiting/hashes.json): SHA-256 van de lokaal aanwezige bewijsbestanden; geen gefingeerde PDF-hashes.

Leverancier: oorspronkelijke AD.AS-fundamentals, ontvangen
`2026-11-02T21:17:32Z`, `UpdatedAt=2026-11-01`, SHA-256
`9aa9650ebedc141d4dd466857df581a7fea0be32f59b95a61c3c5be2482bbcd8`.
Geen Evidence-import-ID aanwezig. Origineel en kopie zijn bytegelijk.
Geen nieuwe EODHD-requests/API-calls; marginale importkosten €0. De beperkte
importroute was niet nodig. `aimm-dev` is niet benaderd.

Documenten: de officiële financiële en performance-hoofdstukken van Annual Report
2025 en 2024, via web-fetch gelezen op 7 november. Publicatiedata 25 februari 2026
en 26 februari 2025 zijn gecontroleerd bij het bedrijf. De exacte ophaaltijd staat
bij de laatste web-extracties; bij eerdere fragmenten is alleen de datum bekend.
PDF-bytes, originele PDF-SHA-256 en een geslaagde visuele inspectie ontbreken.
De bronrevisie was dus begrensd tot bewaarde web-extracties; zie bronregister en
`logs/access-limitations.log`. Dit is later op 7 november opgelost; zie
[PDF-bronpakket](#pdf-bronpakket--7-november-2026).

## Resultaten en controles

Identiteit is in de leverancierslevering en de officiële aandeleninformatie
gecontroleerd: AD.AS, NL0011794037, gewone aandelen Koninklijke Ahold Delhaize N.V.
Gerapporteerde geconsolideerde IFRS-EU-cijfers, EUR mln; geen parent-company-cijfers.
Boekjaar 2025: 2024-12-30–2025-12-28; 2024: 2024-01-01–2024-12-29.
Beide perioden omvatten 364 dagen/52 weken. Standen horen bij de echte einddatum.

| Groep | Inhoudelijk besluit | Nog open |
|---|---|---|
| D&A | `depreciationAndAmortization` inhoudelijk direct bruikbaar voor 2025/2024; afrondingsverschil 2024 zichtbaar, gepubliceerd documenttotaal leidend | Geen algemene goedkeuring van kasstroom-D&A |
| Schuld | Bruto schuld zonder leases afleiden; totale leaseverplichtingen afzonderlijk. Korte schuld bevat leases, lange leningen niet | Afrondingsverschillen zichtbaar behouden |
| Capex | Bruto kas-capex inclusief immaterieel sluit in beide jaren aan; teken expliciet omzetten vanuit negatieve documentkasstroom | Geen bevestiging van kwartalen of een kas-splitsing per activacategorie |
| Leasebetalingen | Betaling inclusief rente (V): documentkasstroompost 1.944/1.743, regels `2025-leasebetalingen` en `2024-leasebetalingen`. Afzonderlijke hoofdsom (V*): niet bewezen; documentkasstroom en leveranciersaggregaat afgewezen als hoofdsom | Voor V*: betaalde rente of hoofdsom afzonderlijk bewijzen; niet gelijkstellen aan renteaangroei |

De numerieke tabel maakt verschillen zichtbaar. Berekeningen gebruiken rechtstreeks
`Decimal` uit strings; vermenigvuldigen met een miljoen maakt een afgerond
documentcijfer niet nauwkeuriger. Toleranties komen uit het aantal afgeronde
componenten en de precisie op miljoenen, niet uit de gewenste uitkomst. Zij sluiten
een definitieverschil niet. Dezelfde 2024-bedragen zijn gericht vergeleken met de
oorspronkelijke 2024-noten; geen herwerking van de onderzochte totalen aangetroffen.

**Geldigheid:** uitsluitend de genoemde twee jaren, balansdatums, documentextracties
en oorspronkelijke leverancierslevering. Andere jaren, kwartalen, ondernemingen,
latere leverancierrevisies en het complete vijfjaars-/achtkwartaalbereik blijven
onbevestigd. `E→D`/`document_confirmed` zijn niet algemeen opgeheven. Een
financieel bruikbare bronroute is geen productimplementatie of eigenaaracceptatie.

## Uitvoeringsbewijs

Aanvang: `git status --short` gaf geen wijzigingen; HEAD
`ae2756d0d9668c6f501a3356e636a3f7ab32a4c2`. De bestaande gebruikerswerkboom is
behouden. `rg` bleek niet geïnstalleerd; gerichte `grep`/`find`-lezingen gebruikt.
De eerste login-shell gaf stream-fd-waarschuwingen; volgende shellcalls gebruikten
`login=false`. Geen bestaande bestanden onder `artifacts/eodhd-validatie/` veranderd.

| Handeling / commando | Exit / waarneming | Bewijs |
|---|---|---|
| Broninventarisatie en originele JSON/header/requestregistratie lezen | 0; levering aanwezig, geen jaarverslag-PDF aangetroffen | Bronregister; `logs/inventory.log` |
| `web_run` open/find op officiële financiële hoofdstukken | Leesbare pagina-/regeltekst ontvangen; geen shell-exitstatus | `extracts/*.json` |
| Volledige PDF via web-fetch; lokale `urllib.request.urlopen` | Fetchlimiet respectievelijk DNS-fout; geen geslaagde download | `logs/access-limitations.log` |
| `web_run` screenshot FS25 P24 en P49 | Alleen tekstmarkers, geen pixels ontvangen; visuele controle open | `extracts/screens1.json` |
| `python3 artifacts/f2-7-jaarverslagaansluiting/reconcile.py` | 0; 24 Decimal-vergelijkingen | `logs/reconcile.log` |
| `python3 artifacts/f2-7-jaarverslagaansluiting/verify_evidence.py` | 0; bewijsstructuur, 22 JSON-paden, 88 lokale links/ankers en scope gecontroleerd | `logs/verify-evidence.log` |
| `git diff --check` | 0; geen whitespacefouten | `logs/diff-check.log` |

Geen producttestruns: alleen bijgehouden Markdown en genegeerde onderzoeksbestanden
gewijzigd. Geen commit, push of deploy uitgevoerd. Geen beschermde paden gewijzigd.

## Voorbereide eigenaarcontroles

**1. Narekening: kas-capex 2025.** Gebruik bewijsregel
`2025-capitalExpenditures`. Open PR25 fysiek 20/gedrukt 56 en FS25 fysiek 7/gedrukt
215. Reken reguliere CapEx minus gebruiksrechtenaanpassingen plus overige kasbrug
na; draai het negatieve teken van de documentkasstroom om en schaal naar volle EUR.
Lees het volledige JSON-pad en de ruwe waarde uit de bewijsregel. Verwacht dezelfde
uitkomst en nul verschil. Controleer dat immaterieel is opgenomen en M&A,
desinvesteringen en niet-contante leases niet zijn vermengd.
**Voorwaarde:** PDF-originelen eerst vastzetten en visueel controleren. Vervuld op
7 november: gebruik `sources/pdf/PR25.pdf` en `sources/pdf/FS25.pdf`.
Uitkomst Erwin: **akkoord** (7 november 2026); dezelfde uitkomst, verschil 0.

**2. Afwijzing/bronlacune: leasehoofdsom 2025.** Gebruik de bestaande regels
`2025-otherCashflowsFromFinancingActivities` en `2025-hoofdsom`, zonder bronbestanden
te wijzigen. Lees FS25 fysiek 51/gedrukt 259, Note 28, naast fysiek 7/gedrukt 215
en fysiek 50/gedrukt 258. Verwacht: het leveranciersaggregaat én de gecombineerde
documentkasstroom krijgen geen bevestigde hoofdsommapping. De aanwezige
renteaangroei bewijst geen betaalde rente. Zonder aanvullende bron blijft de
hoofdsom onbekend, geen nulwaarde. Deze dossiercontrole is geen geautomatiseerde
producttest. Uitkomst Erwin: **akkoord** (7 november 2026); geen hoofdsommapping.

## Afsluitende controle

Uitgevoerd met exit 0: 24 bewijsregels, 22 volledige leverancierspaden, 88 lokale
Markdown-links/ankers, bytegelijkheid van vier leveranciers-/metadatabestanden,
hashregistratie, ontbrekende leasehoofdsommen als `null`, lege originele PDF-hashes
en de beperking tot vier Markdown-paden. Bronpakket is genegeerd door Git. Scan op
credential-URL-parameters en Bearer-waarden gaf geen treffers. `git diff --check`
eindigde met exit 0. Dit controleert de dossierconsistentie, niet ontbrekend bronbewijs.

Zelfcontrole: drie punten expliciet gemaakt vóór afronding — de directe
documentpost voor leasebetalingen bevat rente; afronding van schuldcomponenten mag
geen sluitpost opleveren; een hash van een extractie bewijst geen PDF-revisie.
Bij deze oorspronkelijke uitvoering was geen onafhankelijke review of eigenaaracceptatie vastgelegd. De
[todo](../../../../../project/aimm_todo.md) blijft open op de inhoudelijke lacunes,
bronvoorwaarden en de overige F2.7-criteria.

## Triage Claude-review — 7 november 2026

**Review:** Claude, aangeleverd door Erwin in deze sessie; “inhoudelijk in orde”
(PASS met open voorwaarden), t/m `6f5c8a2`. Actuele HEAD bij aanvang:
`6f5c8a237d11719fb70e417d604c4016817106f2`, branch `main`; werkboom schoon.
Review en HEAD zijn gelijk. `git merge-base main HEAD` gaf dezelfde SHA; geen
branchcommits boven main. De eerdere uitvoeringsgegevens hierboven blijven historie.

De [letterlijke review](../../../../../artifacts/f2-7-jaarverslagaansluiting/claude-review-6f5c8a2.md)
staat bij het onderzoeksdossier. Omdat zij numerieke leveranciersvergelijkingen
bevat, blijft zij buiten Git conform de beschermde invarianten van de specificatie.
De triage en afhandeling staan hieronder wel in Git.

**Punten:** 5 (vier bevindingen en de voorgestelde sluitroute) | **Afgewezen:** 0 |
**Geldig:** 2 (kritiek 0, hoog 0, middel 0, laag 2) | **Informatie:** 3.
**Status bij triage:** HERSTEL NODIG. Beide geldige documentatiepunten zijn hersteld;
productbesluit en bekende bronlacunes blijven open.

### Geldig en hersteld

1. **D&A 2024: ongelijke behandeling van afronding.** Bestand:
   [canonical-validatie, jaarverslagaansluiting](../../../../../project/aimm_canonical_validatie.md#jaarverslagaansluiting-7-november-2026).
   Soort / ernst / moeite: documentatiedefect / laag / S.
   De definitie is onderbouwd via Note 8 en Notes 11–14; het verschil van 1 mln
   past binnen de envelop van 2,5 mln. Herstel: uitsluitend
   `depreciationAndAmortization` in 2024 inhoudelijk direct bruikbaar verklaard,
   met zichtbaar verschil en voorkeur voor het gepubliceerde totaal. Eerder
   besluit als gedateerde historie behouden. Geen bewijs van de exacte
   leveranciersformule geclaimd, geen ruwe waarde gewijzigd, geen versoepeling
   voor de twee andere D&A-velden. Besluit verwerkt in de minimale lijst, de
   mappingtabel, dit verslag en de gegenereerde bewijsregels.
2. **Niet-herleidbare R-01/R-02-verwijzing.** Bestand: dit verslag, inleiding.
   Soort / ernst / moeite: documentatiedefect / laag / S.
   Er stond geen daadwerkelijke link naar `artifacts/spec-review/`; de precieze
   padclaim van de reviewer klopt dus niet. Het onderliggende punt is geldig:
   de losse review-ID's verklaren niets zonder hun bron. De overbodige frase is
   verwijderd; de bestaande link naar de actuele specificatie is voldoende.

Herstelvolgorde: D&A-besluit en afgeleid dossier consistent maken; losse review-ID's
verwijderen; links, gegevensbehoud en herstel-diff controleren.

### Informatie en bekende open punten

1. **Leasehoofdsom: productbesluit, geen nieuw defect.** De lacune was al vastgelegd
   in de canonical-validatie, de specificatie en de open F2.7-todo. De huidige
   opdracht vraagt uitdrukkelijk afzonderlijke hoofdsom. Een combinatie van rente
   en hoofdsom kan die niet stilzwijgend vervangen. Note 28 (FS25 fysiek 51,
   gedrukt 259; FS24 fysiek 53, gedrukt 308) bevestigt de combinatie en de
   afzonderlijke betaalde rente op leningen. De betaalde leaserente blijft onbekend;
   onvindbaarheid in alle openbare bronnen is niet bewezen.

   **Aanbevolen besluit voor Erwin:** definieer als verplicht begrip
   “betalingen op leaseverplichtingen, inclusief rente” en behoud afzonderlijke
   leasehoofdsom als V*: vereist voor berekeningen die juist die splitsing nodig
   hebben. Dit betreft de kasstroompost uit Note 28, niet het ruimere totaal uit
   Note 33. Kortlopende, laagwaardige en bepaalde variabele leases zitten al in
   operationele kasstromen. Het ruimere totaal nogmaals aftrekken zou dubbeltellen.
   Het combineren met de afzonderlijke post `Interest paid` telt bij de onderzochte
   Ahold-presentatie geen leaserente dubbel. Dit is nog geen goedgekeurd rekenmodel.
   Bronbewijs: `extracts/final-source-check.json` (2025 Notes 28/33) en
   `extracts/notes2025b.json` (oorspronkelijk 2024 Notes 28/33).

   **Nog niet doorgevoerd:** gewijzigde verplichting, catalogussleutel of
   acceptatie-eis. Na een besluit moeten canonical-validatie en de betrokken
   specificaties samen worden aangepast. Cataloguscode en financiële normalisatie
   vallen buiten deze documentatieopdracht. Onder de huidige afspraak blijft
   afzonderlijke hoofdsom verplicht en onopgelost. Volgende eigenaar: Erwin.

   **Besluit Erwin, 7 november 2026:** het aanbevolen besluit is genomen en vastgelegd
   in de [canonical-validatie](../../../../../project/aimm_canonical_validatie.md#jaarverslagaansluiting-7-november-2026).
   Betalingen inclusief rente zijn V, afzonderlijke hoofdsom is V*. De bovenstaande
   zin over de huidige afspraak is daarmee historie. De catalogus volgt in een
   aparte bouwopdracht.
2. **Committaal: feitelijke procesnotitie.** `git log` bevestigt de Engelse
   onderwerpen van `6f5c8a2` en `8d8ea60`, in strijd met
   [commits.md](../../../../../.claude/rules/commits.md). Geen geschiedenis herschreven.
   De push is door de reviewer gemeld; deze triage heeft geen remotecontrole
   uitgevoerd. Volgende uitvoerder gebruikt Nederlandse commitberichten.
   Geen commit, push of deploy in deze triage, conform de gebruikersopdracht.
3. **PDF-sluitroute: bestaande bronlacune, geen bewezen voltooiing** (inmiddels afgerond;
   zie [PDF-bronpakket](#pdf-bronpakket--7-november-2026)). Het eerdere
   log bevestigt fetchlimiet en DNS-fout, maar “eenvoudig op te lossen” is nog geen
   uitvoeringsbewijs. Deze triage heeft geen nieuwe download geprobeerd. Bewaar
   originelen, URL, publicatie-/ophaaltijd, SHA-256 en extractie; controleer de
   tabellen visueel. Let op: de huidige fysieke paginanummers horen bij losse
   hoofdstuk-PDF's. Bij gebruik van volledige jaarverslagen moeten bronrevisies en
   fysieke paginaverwijzingen opnieuw worden aangesloten, inclusief de vergelijkingen.
   Daarna blijven de twee eigenaarcontroles voor deze beperkte bronopdracht open;
   het leasebesluit is inmiddels genomen (zie punt 1). Volledige F2.7 heeft daarnaast de al geregistreerde
   product-/snapshotvoorwaarden; twee boekjaren bewijzen geen andere jaren of kwartalen.
   Volgende uitvoerder: agent met toegang tot de PDF-originelen; acceptatie: Erwin.

### Herstelbewijs en zelfcontrole

Commando's en exitstatussen staan in
`artifacts/f2-7-jaarverslagaansluiting/logs/triage-20261107.log`.

| Controle | Commando | Exit / uitkomst |
|---|---|---|
| Controleselectie | `sh scripts/verify-select.sh` | 0; noemt standaard `check.sh`, niet uitgevoerd vanwege de expliciete documentatie-uitzondering |
| Bewijsregels opnieuw genereren | `python3 artifacts/f2-7-jaarverslagaansluiting/reconcile.py` | 0; 24 regels; vergelijking vóór/na bevestigt uitsluitend gewijzigd besluit en verklaring van D&A 2024 |
| Dossier, hashes en verwijzingen | `python3 artifacts/f2-7-jaarverslagaansluiting/verify_evidence.py` | 0; 22 JSON-paden, 91 lokale links/ankers; vier bronbestanden bytegelijk aan originelen |
| Herstel-diff | `git diff --check` | 0; geen whitespacefouten |

Zelfcontrole op de herstel-diff: bedragen en ruwe bronnen behouden; gewijzigde
besluittekst consistent in lijst, toelichting, tabel en dossier; eerdere beslissing
als historie zichtbaar. Normaal geval: D&A-veld met onderbouwde definitie en
afrondingsverschil blijft bruikbaar. Afwijzingsgeval: geaggregeerde financieringskasstroom
blijft onbruikbaar als leasehoofdsom. PDF- en acceptatievoorwaarden blijven open.
Geen producttests: uitsluitend twee bijgehouden Markdown-bestanden en het genegeerde
onderzoeksdossier aangepast. Geen beschermde paden of leveranciersbronnen gewijzigd.
De bestaande spec- en todo-status vereisen geen wijziging: er is geen acceptatiepunt
gesloten en het leasebesluit valt onder de bestaande open voorwaarde. Dit gold bij de
triage; het besluit is daarna genomen en hieronder verwerkt.

## Verwerking leasebesluit — 7 november 2026

Het [besluit](../../../../../project/aimm_canonical_validatie.md#jaarverslagaansluiting-7-november-2026)
is doorgevoerd in de aansluitingstabel van de [specificatie](../spec.md), in dit
verslag en in het bewijsdossier. Het dossier heeft per jaar een zelfstandige
aansluiting `leasebetalingen` (catalogussleutel voorlopig
`leasebetalingen_inclusief_rente`; de definitieve sleutel volgt in de catalogusopdracht).

- Bron: kasstroompost `Repayment of lease liabilities`, 1.944 (2025) en 1.743 (2024),
  omgezet naar een positief bedrag. Note 28 bevestigt dat de post hoofdsom en rente
  samen bevat.
- Geen leverancierspost: EODHD levert geen afzonderlijk veld. Het aggregaat
  `otherCashflowsFromFinancingActivities` blijft afgewezen.
- Afgebakend: `Interest paid` (261/230) bevat geen leaserente, dus samen aftrekken
  telt niet dubbel. Het ruimere totaal uit Note 33 (2.001/1.808) wordt niet gebruikt.
- De mutatietabel in Note 28 (1.939/1.742) wijkt 5 respectievelijk 1 mln af. De
  kasstroompost is leidend; de verschillen blijven zichtbaar.
- Besluit in het dossier: `documentbron nodig`. De afzonderlijke hoofdsom blijft
  `onopgelost` (V*).

Commando's en exitstatussen staan in
`artifacts/f2-7-jaarverslagaansluiting/logs/leasebesluit-20261107.log`.
Geen producttests: alleen Markdown en het genegeerde onderzoeksdossier gewijzigd.

## PDF-bronpakket — 7 november 2026

Na akkoord van Erwin zijn de vier officiële hoofdstuk-PDF's gedownload van dezelfde
URL's (FS25, PR25, FS24, PR24; samen 10,8 MB). Ze staan buiten Git in
`artifacts/f2-7-jaarverslagaansluiting/sources/pdf/`, met responseheaders. SHA-256,
serverwijzigingsdatum en paginatal staan in het
[bronregister](../../../../../artifacts/f2-7-jaarverslagaansluiting/source-register.md#pdf-originelen-7-november-2026-aanvulling)
en in de documenten van `reconciliation.json`.

| Handeling / commando | Exit / uitkomst | Log |
|---|---|---|
| `curl -sSL` van de vier PDF's | 0 voor alle vier; 111, 28, 82 en 36 pagina's | `logs/pdf-download-20261107.log` |
| `python3 check_pdf.py` (pdftotext per pagina) | 0; 101 unieke locaties, 0 afwijkingen in bedrag en gedrukte pagina | `logs/pdf-bronpakket-20261107.log` |
| Visuele controle van gerenderde pagina's (`pdftoppm`, 110 dpi) | Alle gebruikte bedragen gelijk; FS25 7, 25, 26, 48, 50, 64; FS24 7, 27; PR25 17, 20; PR24 18 | `visual/` |
| `python3 reconcile.py` | 0; 26 regels, PDF-hashes ingevuld | `logs/pdf-bronpakket-20261107.log` |
| `python3 verify_evidence.py` | 0; 4 PDF-hashes gelijk aan het dossier | `logs/pdf-bronpakket-20261107.log` |

Uitkomsten:

- De eerste `check_pdf.py`-run vond 3 afwijkingen, alle in de nieuwe Note 33-component:
  die staat op FS25 fysiek 64 en FS24 fysiek 65, niet op 63/64. Gecorrigeerd; geen
  bedrag of besluit wijzigde. Alle andere paginaverwijzingen uit de web-extracties
  kloppen met de PDF's.
- De fysieke pagina's zijn definitief voor deze hoofdstuk-PDF's; volledige
  jaarverslagen zijn niet nodig.
- De server meldt voor alle vier bestanden een wijzigingsdatum van 5 maart 2026, na
  publicatie. De vastgelegde hash is de bronrevisie; de bedragen komen overeen met
  de eerdere extracties.
- Extra bevestigd: voetnoot 2 bij Note 28 noemt € 4 mln initiële directe kosten in
  de leasebetaling 2025. In 2024 blijft het verschil van 1 mln onverklaard. De
  debt-tabel (PR25) toont 3.301 voor kortlopende schuld met leases, de bron van het
  afrondingsverschil 6.430/6.429.

Open voor deze opdracht: de twee eigenaarcontroles van Erwin. Geen producttests:
alleen Markdown en het genegeerde onderzoeksdossier gewijzigd.

## Eigenaaracceptatie — 7 november 2026

Erwin heeft beide [voorbereide eigenaarcontroles](#voorbereide-eigenaarcontroles)
op de lokale PDF-originelen uitgevoerd en akkoord bevonden:

1. **Narekening kas-capex 2025:** 4.161 − 1.630 + 33 = 2.564; gelijk aan de
   kasstroompost en aan `capitalExpenditures` (`2564000000`); verschil 0.
2. **Afwijzing leasehoofdsom 2025:** geen bedrag krijgt de mapping leasehoofdsom;
   de hoofdsom blijft onbekend (V*), zonder nulwaarde.

Daarmee is de jaarverslagvoorwaarde uit de
[canonical-validatie](../../../../../project/aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur)
vervuld, uitsluitend voor boekjaren 2025 en 2024. Niet afgevinkt: andere jaren en
kwartalen, de catalogusaanpassing, normalisatie, snapshots en volledige F2.7-acceptatie.
`E→D` en `document_confirmed` worden niet algemeen opgeheven.
