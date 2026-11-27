# Bouwverslag — Nieuwe analyse en rapport vanuit Analyse

Analyse maakt nu zelf een nieuwe analyse: de aannames van een gekozen analyse op een toegelaten
snapshot, via de bestaande variantroute. Het rapport valt zonder onderbouwd advies terug op de
modelzone. Het tabblad Analyse volgt de opbouw van [design.md](../design.md).

Gebouwd vanuit `32cdd7756c1420b731bfc6a7431be28d1ef8031d`. De bevroren [spec](../spec.md) had
SHA-256 `d7b7fd767cf342929ded260849142dd380f385763a7d7fd395ed1c681d8af816`.

## Resultaten en bewijs

| Resultaat | Uitvoering en waargenomen bewijs |
|---|---|
| 1 · Nieuwe analyse | `POST /api/v1/securities/{id}/analyses` met `ouder_id` en `snapshot_id` (`application/nieuwe_analyse.py`). Eén transactie leest aandeel, ouder en snapshot. Ouder of snapshot van een ander aandeel geeft 404. De slotkoers op de peildatum moet uit een EODHD-levering komen waarvan Evidence de notering kent (`Evidence.snapshot_close_listings`, nieuw `delivery_listing` in de adapter), en die notering moet bij het aandeel horen (Securities). `GET …/analyses/snapshots` geeft alleen zulke snapshots; `GET …/snapshots` is ongewijzigd. `Runs.nieuwe_analyse` leidt de aannames af met de pure functie `analytics/snapshotvariant.py` en roept `Runs.maak` aan: dezelfde variantcontroles, rekenversie, invoerhash en opslag als `aimm analyse variant`. P0 en `opening.aandelen` verwijzen naar slotkoers en aandelenstand op de peildatum, met reden `Nieuwe analyse op snapshot <peildatum>`. Andere verwijzingen blijven staan; krijgen ze een andere waarde of bron, dan krijgen ze die reden. Weggelaten normen vult de bestaande `los_op` uit het actuele beslisprofiel (`bron: beslisprofiel`). De beurswaarde is f × P0 × openingsaandelen met de macht van tien f die bij de ouder binnen A.13 (`projection.controle`) aansluit op `uitkeringen.beurswaarde`. Die moet een positief getal zijn met bron, op de handelsdatum en in de valuta van ouder-P0. Bewaard worden bedrag, factor, beide herkomsten, handelsdatum en valuta van de nieuwe P0. Zonder grondslag of f: `status: niet van toepassing` met `oorzaak`. Weigeringen (422, begrip en reden, niets opgeslagen): ongeldige verwijzing (`los_op`), geen positieve P0 of aandelenstand, aandelenstand buiten factor 2 (grenzen inbegrepen), valuta afwijkend of onbekend, notering onherleidbaar of van een ander aandeel. |
| 2 · Rapport | `rapport._lees` geeft zonder aanbeveling, of als de nieuwste geen onderbouwing heeft, geen aanbeveling door. `schema8` neemt dan het zonelabel als advies, met herkomst M (`advice_provenance`, getekend als ‘ADVIES · M’ en ‘Advies X (M)’) en ‘advies volgens modelzone, geen aanbeveling’. Kans, risico en de andere oordelen tonen `[ontbreekt: …]`. Zonder zonelabel staat er ‘GEEN ADVIES’ met ‘geen advies: <status>: <eerste reden>’; `report/validate.py` kent dat label. ONVOLDOENDE BASIS (O) met onderbouwing blijft ongewijzigd. |
| 3 · Analyse | `security-analyses.tsx` toont drie kaarten: de gekozen analyse, Aanbeveling en beslissing, en Alle analyses. Zonder analyse staat ‘Nog geen analyse’. **Nieuwe analyse** is primair bij een toegelaten snapshot dat later is vastgelegd dan dat van de nieuwste analyse (`later_dan_nieuwste_analyse` uit de API) of bij een run onder v5. Anders is **Rapport maken** primair; die knop staat er alleen vanaf v5. Het paneel kiest snapshot en ‘Aannames van’. Een weigering staat als `alert` in het paneel. Na **Analyse maken** opent de variant met ‘Analyse nr. N gemaakt · tijdstip’. Uitkomst, prijsladder, kerncijfers en ‘Beslissend’ tonen opgeslagen waarden. Het scherm kiest alleen schaal en positie van de ladder. De samenvatting kreeg `snapshot_id`, `snapshot_vastgelegd`, `rekenversie` en `modelzone` voor de groepering en de keuzes. |

## Controles

- `sh scripts/check.sh`: exit 0, ‘LAAG 1 GESLAAGD’ (616 tests zonder database; log `artifacts/check.log`).
- `docker compose run --build --rm test pytest -m integration -n 0 tests/test_nieuwe_analyse_integration.py tests/test_rapport_integration.py tests/test_runopslag_integration.py tests/test_security_delete_integration.py tests/test_snapshot_http_integration.py`: 47 geslaagd, exit 0 (`artifacts/it-3.log`).
- Unit: `tests/test_nieuwe_analyse.py` (verwijzingen en redenen, f en ‘niet van toepassing’, zes weigeringen, precies factor 2) en `test_zonder_onderbouwd_advies_volgt_het_rapport_de_modelzone` in `tests/test_rapport.py`.
- Integratie `test_nieuwe_analyse_via_http`: toegelaten snapshotlijst, 401/403/415, 404 voor ouder en snapshot van een ander aandeel, vijf weigeringen zonder extra run (koers van een ander effect van dezelfde onderneming, onherleidbare notering, stuks tegen miljoenen, USD, onbekende valuta), precies factor 2 geeft 201 en herhaling 200 met dezelfde run-ID, `herhaal` nul verschillen, opgeslagen herkomst en redenen, actuele profielnorm met bron, beurswaarde binnen A.13 met metadata, ‘niet van toepassing’ met oorzaak, ouderrij en `GET …/snapshots` ongewijzigd. Na elke POST zijn aanbeveling en gekoppelde beslissing in het analysedetail gelijk. `getaddrinfo` is geblokkeerd tijdens elke POST.
- `test_rapport_toegang_weigeringen_en_pdf` toetst nu de PDF-terugval bij geen advies, bij `{}` en bij weggelaten onderbouwing naast een ouder onderbouwd advies. Per download zijn runrij, aanbevelingen en beslissingen gelijk en is het netwerk geblokkeerd.
- Browserproef in een wegwerpproject met echte API en gesimuleerde EODHD-import (`artifacts/proef-ui.sh`, niet gecommit; log `artifacts/proef-ui-nieuwe-analyse-20261127T011514Z.log`). Gekozen run v4: alleen **Nieuwe analyse** (primair) en de snapshotmelding. De weigering staat in het paneel. **Analyse maken** opent nr. 2 met statusregel; daarna is **Rapport maken** primair. De download `rapport-analyse-2.pdf` toont ‘Rapport van nr. 2 gemaakt’. `scrollWidth` is 1280 op 1280 px en 375 op 375 px, licht en donker.

## Acceptatiescript

`scripts/verify-ahold-keten-live.sh` heeft na ‘API en toon exact vergelijken’ (na het sluiten van
de leverancierstoegang) een stap ‘Nieuwe analyse via HTTP op een later snapshot’. De stap maakt een
proefouder: de Ahold-aannames met een omzetverwijzing en beurswaarde P0 × aandelen, met
rekenversie teruggezet naar 4. Het snapshot van vandaag krijgt een proefkopie met aandelenstand
× 1,05 en netto-omzet 2025 × 1,01. De stap POST twee keer en toetst via HTTP: ouder- en
snapshot-ID, herkomst en reden van P0 en aandelen, de opnieuw opgeloste omzet, behouden
handmatige waarden, P0, aandelen en beurswaarde binnen A.13 met factor en metadata, en de
PDF-download. Daarna geeft `aimm analyse herhaal` 0 verschillen. In `--keep`/`--acceptatie` meldt
het script de run-URL. Het script is live niet gedraaid (EODHD-abonnement en Claude-documentlezing);
`sh -n` gaf exit 0.

## Open punten

- `verify-f2.6` en `verify-invoerbehoud` uit `verify-select.sh` eisen een gecommitte werkboom; ze zijn niet gedraaid.
- Bij ‘niet van toepassing’ zegt `uitkeringsrendement.beurswaarde.redenen` ‘Beurswaarde: een positief bedrag is vereist.’ De rekenkern bepaalt die reden en is beschermd. De oorzaak staat daarom in `oorzaak` naast de status.
