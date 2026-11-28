# Verslag bouw — rapport-lacunes

Basis: `0f7538e`. Spec: [spec.md](../spec.md). Bouwcommit: `05b4d64`.

## Wat er gebouwd is

### Resultaat 1 — koersbereik (F), p. 1

- `Evidence.close_range(waarde, begin, eind)` leest via de nieuwe opslagmethode
  `revisions_with_close` elke bronrevisie (normalisatieversie) van de levering die de
  vastgelegde slotkoers bevat. `close_extremes` kiest per revisie de laagste en hoogste slotkoers
  na `begin` tot en met `eind`. Bij gelijke uitersten wint de recentste handelsdag.
- Geen bereik (lacune) als P0 niet uit precies één EODHD-bron komt, als het venster leeg is of
  als revisies met dezelfde P0 verschillende uitersten geven. `rapport._lees` toetst ook of de
  notering van de levering bij het aandeel hoort (Securities).
- Venster: `koersvenster`, de 12 maanden tot en met de koersdatum van de run; de dag precies een
  jaar eerder valt erbuiten. `p0_waarde` is de bestaande P0-herleiding, nu als functie die ook
  `_p0_bronnen` gebruikt.
- P. 1 tekent lijn, uitersten met handelsdatum en bedrag op centen (afgerond vanuit de Decimal),
  en de bronmarkering van de P0-levering. Op p. 5 omvat het datumbereik van die levering ook de
  dagen van beide uitersten.

### Resultaat 2 — controlepunten (M), p. 2

- `_controlepunten` maakt twee rijen voor elke slotkoers: KOPEN op of onder K(q) en VERKOPEN
  boven K(houdgrens). Daarna volgt per zoneomslag van p. 1 een rij ‘bij een nieuwe analyse’
  met naam, aannametekst en zone.
- Een onbruikbare grens toont haar status met de eerste reden en het aantal overige
  (`Maat.kort`). Een bruikbare grens bij een modelzone zonder label toont de zonestatus.
- Zonder KOPEN-, VERKOPEN- of omslagrij blijft `[ontbreekt: controlepunten]` onder de
  statusregels staan.
- De volgtabel tekent kleiner dan in de skill: 10 eenheden, dus 7,5 pt na schaling. DREMPEL is
  de breedste kolom. Zo passen beide drempels en vier omslagen. Een tabel die niet past, geeft
  de bestaande weigering ‘Prijs en kwaliteit’ (HTTP 409).

### Resultaat 3 — omzetblootstelling en deeloordelen (O)

- Ze staan in `ONDERBOUWINGSVELDEN` en vallen onder dezelfde regels via `check_onderbouwing`.
  CLI-help en OpenAPI-typen zijn bijgewerkt. Een migratie is niet nodig: de jsonb-lijst
  beperkt veldnamen niet.
- P. 4 toont beide velden in de samenvatting, elk met de volledige tekst en bronmarkeringen.
  Een ontbrekend veld houdt zijn lacune. De samenvatting mag nu tot 110 pt hoog worden en
  zakt zo nodig naar 8,5 pt. De inhoud eronder schuift mee.

### Acceptatiescript

`scripts/verify-ahold-keten-live.sh`:

- **Stappentabel.** `rapport-lacunes` staat bij `r2rapport` en `tekstruimte`. De nieuwe stap
  `koersbereik` hangt af van `r2rapport`.
- **`koersbereik`.** Vergelijkt het bereik van het rapport exact (Decimal en datum) met de
  uitersten uit `evidence.price_observations` van de P0-revisies. Toetst datums, bedragen op
  centen en de markering `EODHD · <levering>` op p. 5. Voegt daarna tijdelijk revisie 32000
  van dezelfde levering toe, met dezelfde P0 en een lager laagste punt. Toetst dan de lacune,
  verwijdert de revisie en toetst dat het bereik terugkomt.
- **`r2-controle`.** Toetst op p. 2 de twee drempelrijen. Per omslag van p. 1 toetst het
  naam, aannametekst en zone ‘bij een nieuwe analyse’. Tesco ontbreekt in de volgtabel.
- **Tekstruimte.** De proefupload krijgt een derde passage. De grens- en Ahold-proef leggen
  zes velden vast, waarvan de twee nieuwe elk een eigen vindplaats hebben (publicatie passage
  2, upload passage 3). `r2-tekstruimte` volgt hun markering op p. 4 naar document, passage
  en revisie op p. 5.
- **Link.** De gemelde link heet ‘Rapport R2 (klik Rapport maken)’.

## Bewijs per eis

| Eis | Test |
|---|---|
| Koersbereik met koersen, gelijke uitersten, venstergrens, centen, markering | `test_rapport.py::test_koersbereik_geeft_de_uitersten_van_het_venster_met_de_recentste_gelijke_dag` |
| Lacune: andere uitersten per revisie, leeg venster, geen of twee EODHD-bronnen | `test_rapport.py::test_koersbereik_is_een_lacune_zonder_koersen_of_eenduidige_p0_bron` |
| Revisies tegen PostgreSQL (gelijk → bereik, verschillend → geen) | `test_evidence_integration.py::test_koersbereik_leest_alleen_een_eenduidige_revisie_van_de_p0_levering` |
| Twee drempels met omslag; overloop weigert met ‘Prijs en kwaliteit’ | `test_rapport.py::test_controlepunten_tonen_beide_modeldrempels_en_de_zoneomslag` |
| Grensstatus, zonestatus en de lacune bij alleen statusregels | `test_rapport.py::test_onbruikbare_grens_en_zone_zonder_label_geven_statusregels_met_lacune` |
| Beide velden geldig; leeg, te lang of zonder bron geweigerd | `test_rapport.py::test_onderbouwing_aanvaardt_beide_nieuwe_velden_en_weigert_leeg_of_zonder_bron` |
| P. 4 met tekst en vindplaats, of de lacune | `test_rapport.py::test_omzetblootstelling_en_deeloordelen_staan_op_p4_met_hun_vindplaats` |
| CLI: velden en citaten na herextractie ongewijzigd; bron van een ander effect geeft exit 1 | `test_onderbouwing_integration.py` (eerste test, uitgebreid) |
| HTTP: overlopende volgtabel geeft 409 zonder PDF, ‘Prijs en kwaliteit’ | `test_rapport_integration.py` (Ahold-HTTP-proef, uitgebreid) |

## Controles (waargenomen)

- `sh scripts/check.sh`: exit 0, ‘LAAG 1 GESLAAGD’, 636 unit-tests geslaagd.
- Integratie in Docker: `docker compose run --build --rm test pytest -m integration -n 3
  tests/test_evidence_integration.py tests/test_onderbouwing_integration.py
  tests/test_rapport_integration.py`: exit 0, 19 passed.
- `sh scripts/verify-f2.6.sh` (geselecteerd door `verify-select.sh`): op de bouwcommit exit 0,
  log `artifacts/verify-f2.6-20261128T035240Z.log`. De eerste poging liep vóór de commit en
  weigerde in stap 0 (‘commit eerst de werkboom’).
- Zwaarste lokale proef: naam van 80 tekens, zes velden van 300 tekens, vier boekjaren, een
  koersbereik, beide drempels en vier omslagen met de Ahold-aannameteksten. Uitkomst: vijf
  pagina's. De volgtabel eindigt op y = 1050 van de grens 1060. `pdftotext -bbox` (backendimage)
  vond geen overlap en geen woorden buiten het afdrukgebied.
- Droogproef van de nieuwe scriptcontroles op `pdftotext -raw` van een lokaal gerenderde PDF.
  `koersbereik-controle.py`, het volgtabelblok uit `r2-controle.py` en de zesveldenlus uit
  `r2-tekstruimte.py` slaagden. Alle ingebedde Python-blokken compileren; `sh -n` slaagt.
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` is niet gedraaid: live-data, in de
  acceptatieomgeving. De uitkomst is onbekend.

## Open punten

- In de live Ahold-run is het aantal zoneomslagen onbekend. Met vier omslagen en een lange
  waarderingsnoot op p. 2 kan de volgtabel ‘Prijs en kwaliteit’ weigeren. De lokale marge is
  10 eenheden.
- Een onbruikbare grens toont in de volgtabel de eerste reden met ‘(+n)’, niet alle redenen.
  Zo blijft een geblokkeerde run binnen de tabel. P. 1 toont de volledige redenen.
