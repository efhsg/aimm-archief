# F2.7 — Jaarverslagaansluiting Ahold: brononderzoek

**Uitvoering:** 7 november 2026. **Status:** vier groepen voor 2025/2024 onderzocht;
bronpakket onvolledig, leasehoofdsom onopgelost, eigenaaracceptatie en volledige
F2.7-acceptatie open. De drie andere groepen hebben een inhoudelijk onderbouwde
bronroute, geen algemene vrijgave van leveranciersvelden.

De inhoudelijke eigenaar is de
[canonical-validatie](../../../../project/aimm_canonical_validatie.md#jaarverslagaansluiting-7-november-2026).
De [specificatie](../spec.md), inclusief R-01/R-02, is gevolgd. Geen financiële
normalisatie, cataloguscode, database of andere productcode gewijzigd.

## Bronversies en bewaard bewijs

Bronpakket: `artifacts/f2-7-jaarverslagaansluiting/`, in de bestaande repositorymap,
buiten Git. Geen afzonderlijke tijdelijke worktree of wegwerpcontainer gebruikt.
De bestanden blijven daar beschikbaar voor Erwins inhoudelijke beoordeling;
externe back-up of andere duurzame kopie is in deze run niet aangetoond.

- [Bronregister](../../../../artifacts/f2-7-jaarverslagaansluiting/source-register.md): officiële URL's, titels, publicatiedata, fysieke/gedrukte pagina's, beschikbaarheid en lacunes.
- [Leveranciersmanifest](../../../../artifacts/f2-7-jaarverslagaansluiting/sources/manifest.json): bytehashes van de hergebruikte antwoorden en metadata.
- [Numerieke tabel](../../../../artifacts/f2-7-jaarverslagaansluiting/reconciliation.md) en [JSON-bewijsregels](../../../../artifacts/f2-7-jaarverslagaansluiting/reconciliation.json): 24 vergelijkingen, volledige ruwe JSON-paden en waarden, documentcomponenten, Decimal-uitkomsten en verschillen.
- [Bestandshashes](../../../../artifacts/f2-7-jaarverslagaansluiting/hashes.json): SHA-256 van de lokaal aanwezige bewijsbestanden; geen gefingeerde PDF-hashes.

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
De bronrevisie is dus begrensd tot bewaarde web-extracties. Zie bronregister en
`logs/access-limitations.log`; dit blokkeert afronding van het voorgeschreven bronpakket.

## Resultaten en controles

Identiteit is in de leverancierslevering en de officiële aandeleninformatie
gecontroleerd: AD.AS, NL0011794037, gewone aandelen Koninklijke Ahold Delhaize N.V.
Gerapporteerde geconsolideerde IFRS-EU-cijfers, EUR mln; geen parent-company-cijfers.
Boekjaar 2025: 2024-12-30–2025-12-28; 2024: 2024-01-01–2024-12-29.
Beide perioden omvatten 364 dagen/52 weken. Standen horen bij de echte einddatum.

| Groep | Inhoudelijk besluit | Nog open |
|---|---|---|
| D&A | 2025: passend leveranciersveld; 2024: gerapporteerd documenttotaal verkiezen boven afgeronde componentensom | Voltooien PDF-bewijs; geen algemene goedkeuring van kasstroom-D&A |
| Schuld | Bruto schuld zonder leases afleiden; totale leaseverplichtingen afzonderlijk. Korte schuld bevat leases, lange leningen niet | Voltooien PDF-bewijs en visuele controle; afrondingsverschillen zichtbaar behouden |
| Capex | Bruto kas-capex inclusief immaterieel sluit in beide jaren aan; teken expliciet omzetten vanuit negatieve documentkasstroom | Voltooien PDF-bewijs; geen bevestiging van kwartalen of een kas-splitsing per activacategorie |
| Leaseaflossingen | Geen bewezen afzonderlijke hoofdsom. Documentkasstroom en leveranciersaggregaat afgewezen als hoofdsom | Betaalde rente/hoofdsom afzonderlijk bewijzen; niet gelijkstellen aan renteaangroei |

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
**Voorwaarde:** PDF-originelen eerst vastzetten en visueel controleren; de huidige
extracthash is daarvoor niet voldoende. Uitkomst Erwin: **nog niet uitgevoerd**.

**2. Afwijzing/bronlacune: leasehoofdsom 2025.** Gebruik de bestaande regels
`2025-otherCashflowsFromFinancingActivities` en `2025-hoofdsom`, zonder bronbestanden
te wijzigen. Lees FS25 fysiek 51/gedrukt 259, Note 28, naast fysiek 7/gedrukt 215
en fysiek 50/gedrukt 258. Verwacht: het leveranciersaggregaat én de gecombineerde
documentkasstroom krijgen geen bevestigde hoofdsommapping. De aanwezige
renteaangroei bewijst geen betaalde rente. Zonder aanvullende bron blijft de
hoofdsom onbekend, geen nulwaarde. Deze dossiercontrole is geen geautomatiseerde
producttest. Uitkomst Erwin: **nog niet uitgevoerd**.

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
Geen onafhankelijke review of eigenaaracceptatie geclaimd. De
[todo](../../../../project/aimm_todo.md) blijft open op de inhoudelijke lacunes,
bronvoorwaarden en de overige F2.7-criteria.
